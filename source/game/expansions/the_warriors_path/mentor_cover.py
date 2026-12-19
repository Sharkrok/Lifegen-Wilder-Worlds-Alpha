from copy import deepcopy

from wilder_worlds_core import social_news
from wilder_worlds_core.hearing_jurisdiction import current_group, member, official
from wilder_worlds_core.services import rank
from . import activities, time_slots

KEY = "mentor_cover"
HOLD = "mentor_cover_hold"
FIELDS = {
    "schema",
    "tick",
    "group",
    "pupil",
    "mentor",
    "supervisor",
    "issuer",
    "issuer_role",
    "episodes",
    "names",
    "seal",
}


def episodes(cat):
    result = {}
    for kind, rows in (("illness", cat.illnesses), ("injury", cat.injuries)):
        for name, row in rows.items():
            if kind == "injury" and not cat.not_working():
                continue
            onset = row.get("ww_weekly_recovery", {}).get("recovery", {}).get("onset")
            if onset is None:
                onset = (row.get("moon_start") or 0) * 4
            result[kind + "|" + name] = onset
    return result


def shape(row):
    hold = row.get(HOLD)
    if hold is not None:
        if (
            not isinstance(hold, dict)
            or set(hold)
            != {"schema", "issuer", "role", "pupil", "group", "tick", "seal"}
            or type(hold.get("schema")) is not int
            or hold["schema"] != 1
            or not isinstance(hold.get("issuer"), str)
            or not hold["issuer"]
            or hold.get("role") not in ("leader", "deputy")
            or hold.get("pupil") != row["leader"]
            or hold.get("group") != row["group"]
            or type(hold.get("tick")) is not int
            or hold["tick"] != row["tick"]
            or hold.get("seal")
            != social_news.seal(
                {key: value for key, value in hold.items() if key != "seal"}
            )
        ):
            raise activities.ActivityError(
                "The saved decision to end temporary supervision needs review."
            )
    covers = row.get(KEY, {})
    if not isinstance(covers, dict):
        raise activities.ActivityError("The temporary mentor record needs review.")
    for pupil, source in covers.items():
        if (
            not isinstance(pupil, str)
            or not isinstance(source, dict)
            or set(source) != FIELDS
            or type(source.get("schema")) is not int
            or source["schema"] != 1
            or type(source.get("tick")) is not int
            or source["tick"] != row["tick"]
            or source.get("group") != row["group"]
            or source.get("pupil") != pupil
            or source.get("issuer_role") not in ("leader", "deputy")
            or any(
                not isinstance(source.get(key), str) or not source[key]
                for key in ("mentor", "supervisor", "issuer")
            )
            or len({pupil, source["mentor"], source["supervisor"]}) != 3
            or pupil not in row["participants"]
            or source["supervisor"] not in row["participants"]
            or row["mentors"].get(pupil) != source["supervisor"]
            or not isinstance(source.get("episodes"), dict)
            or not source["episodes"]
            or any(
                not isinstance(name, str)
                or type(onset) is not int
                or not 0 <= onset <= source["tick"]
                for name, onset in source["episodes"].items()
            )
            or not isinstance(source.get("names"), dict)
            or set(source["names"])
            != {pupil, source["mentor"], source["supervisor"], source["issuer"]}
            or any(
                not isinstance(name, str) or not name
                for name in source["names"].values()
            )
            or source.get("seal")
            != social_news.seal(
                {key: value for key, value in source.items() if key != "seal"}
            )
        ):
            raise activities.ActivityError(
                "A saved temporary mentor authorization needs review. Its original data was preserved."
            )


def prune(row):
    if KEY not in row:
        return
    row[KEY] = {
        identifier: source
        for identifier, source in row[KEY].items()
        if identifier in row["participants"]
        and row["mentors"].get(identifier) == source["supervisor"]
    }
    if not row[KEY]:
        row.pop(KEY)


def recovering(mentor, group, game):
    return (
        member(mentor, group)
        and rank(mentor) in activities.WARRIORS
        and getattr(mentor, "in_camp", False)
        and not activities._away(mentor, game)
        and not mentor.status.is_lost(group)
        and not mentor.status.is_exiled(group)
        and not activities.fit(mentor, group, game)
        and bool(episodes(mentor))
    )


def live_for(row, pupil, owner, game):
    source = row.get(KEY, {}).get(pupil.ID)
    if source is None:
        return False
    mentor = owner.all_cats.get(source["mentor"])
    supervisor = owner.all_cats.get(source["supervisor"])
    issuer = owner.all_cats.get(source["issuer"])
    group = row["group"]
    if (
        row["tick"] != activities.tick(game)
        or pupil.mentor != source["mentor"]
        or rank(pupil) != "apprentice"
        or not recovering(mentor, group, game)
        or not member(issuer, group)
        or rank(issuer) not in ("leader", "deputy")
        or not activities.fit(supervisor, group, game)
        or not (
            rank(supervisor) in activities.WARRIORS
            or row["kind"] == "med"
            and rank(supervisor) == "medicine cat"
        )
        or supervisor.ID not in row["participants"]
    ):
        return False
    active = episodes(mentor)
    return any(active.get(name) == onset for name, onset in source["episodes"].items())


def authority(owner, game):
    player = game.clan.your_cat
    group = current_group(player, game.clan)
    return next(
        (
            role
            for role in ("leader", "deputy")
            if official(owner, game.clan, group, role) is player
        ),
        None,
    )


def issuer(owner, game, group):

    for role in ("deputy", "leader"):
        cat = official(owner, game.clan, group, role)
        if activities.fit(cat, group, game):
            return cat, role
    return None, None


def can_edit(row, owner, game, pupil=None):
    if row.get("progress_review_order"):
        return False
    role = authority(owner, game)
    if (
        role is None
        or row["group"] != current_group(game.clan.your_cat, game.clan)
        or row["status"] != "planned"
    ):
        return False
    covers = row.get(KEY, {})
    relevant = [covers[pupil]] if pupil in covers else list(covers.values())
    return role == "leader" or (
        row.get(HOLD, {}).get("role") != "leader"
        and not any(source["issuer_role"] == "leader" for source in relevant)
    )


def orphan(row, pupil, owner, game, *, allow_hold=False):
    mentor = owner.all_cats.get(pupil.mentor)
    return (
        (allow_hold or not row.get(HOLD))
        and row["status"] == "planned"
        and row["kind"] == "camp"
        and row["participants"] == [pupil.ID]
        and rank(pupil) == "apprentice"
        and activities.fit(pupil, row["group"], game)
        and recovering(mentor, row["group"], game)
    )


def pupils(row, owner, game):
    if row.get(KEY):
        return [owner.all_cats[i] for i in row[KEY] if i in owner.all_cats]
    pupil = owner.all_cats.get(row["leader"])
    return (
        [pupil]
        if pupil is not None and orphan(row, pupil, owner, game, allow_hold=True)
        else []
    )


def _check_due(game, supervisor, pupil):
    from .training_checks import due

    return due(game, supervisor, pupil, prior_teacher=True)


def choices(value, pupil, owner, game, drills, *, exclude=None):
    group = current_group(pupil, game.clan)
    result = []
    if not activities.fit(pupil, group, game) or not recovering(
        owner.all_cats.get(pupil.mentor), group, game
    ):
        return result
    excluded = {exclude} if exclude else set()

    def occupied(person, period):
        return any(
            row["id"] not in excluded
            and time_slots.reserved(row)
            and person.ID in row["participants"]
            and row["period"] == period
            for row in value["plans"] + value.get("personal_outings", [])
        )

    for supervisor in owner.all_cats.values():
        medical = rank(supervisor) == "medicine cat"
        if (
            supervisor is pupil
            or supervisor.ID == pupil.mentor
            or not (rank(supervisor) in activities.WARRIORS or medical)
            or not activities.fit(supervisor, group, game)
            or supervisor.moons < 12
            or supervisor.experience
            < getattr(supervisor, "experience_levels_range", {}).get(
                "prepared", (51, 110)
            )[0]
        ):
            continue
        existing = [
            row
            for row in value["plans"]
            if row["status"] == "planned"
            and row["leader"] == supervisor.ID
            and row["group"] == group
            and row["kind"]
            in (("med",) if medical else ("training", "hunting", "border"))
            and (
                row["focus"] != "training progress check"
                or _check_due(game, supervisor, pupil)
            )
            and (medical or row["mentors"])
            and (len(row["participants"]) < 6 or pupil.ID in row["participants"])
            and activities.live(row, owner, game)
            and not occupied(pupil, row["period"])
            and not time_slots.field_used(pupil, row["period"], game)
        ]
        if existing:
            row = sorted(
                existing,
                key=lambda row: (time_slots.PERIODS.index(row["period"]), row["id"]),
            )[0]
            result.append(
                dict(
                    supervisor=supervisor.ID,
                    join=row["id"],
                    period=row["period"],
                    kind=row["kind"],
                    focus=row["focus"],
                )
            )
            continue

        if medical:
            continue
        rng = activities._rng(game, group + "|cover|" + pupil.ID, [supervisor, pupil])
        kind, focus = activities._decide(supervisor, [pupil], drills, rng, game=game)
        if kind == "camp":
            kind, focus = "hunting", "hunting practice"
        preferred = time_slots.mentor_period(supervisor, kind, rng)
        period = next(
            (
                period
                for period in dict.fromkeys((preferred, "daytime", "dawn", "dusk"))
                if period != "night"
                and not occupied(supervisor, period)
                and not occupied(pupil, period)
                and not time_slots.field_used(supervisor, period, game)
                and not time_slots.field_used(pupil, period, game)
            ),
            None,
        )
        if period is not None:
            result.append(
                dict(
                    supervisor=supervisor.ID,
                    join=None,
                    period=period,
                    kind=kind,
                    focus=focus,
                )
            )

    def score(choice):
        cat = owner.all_cats[choice["supervisor"]]
        edge = cat.relationships.get(pupil.ID)
        return (
            rank(cat) == "medicine cat",
            -getattr(edge, "trust", 0) - getattr(edge, "like", 0),
            -cat.experience,
            cat.ID,
        )

    return sorted(result, key=score)


def describe(row):
    lines = []
    for source in row.get(KEY, {}).values():
        names = source["names"]
        lines.append(
            names[source["issuer"]]
            + " arranged for "
            + names[source["supervisor"]]
            + " to supervise "
            + names[source["pupil"]]
            + " for this outing while "
            + names[source["mentor"]]
            + " recovers. "
            + names[source["mentor"]]
            + " remains the assigned mentor."
        )
        if row["kind"] == "med":
            lines.append(
                names[source["pupil"]]
                + " is helping gather herbs while continuing their warrior apprenticeship."
            )
    return " ".join(lines)


def medical_helper(row, pupil, owner):
    source = row.get(KEY, {}).get(pupil.ID)
    supervisor = (
        owner.all_cats.get(source["supervisor"]) if source is not None else None
    )
    return (
        row["kind"] == "med"
        and rank(pupil) == "apprentice"
        and supervisor is not None
        and rank(supervisor) == "medicine cat"
        and row["mentors"].get(pupil.ID) == supervisor.ID
    )


def apply(value, source, pupil, choice, officer, role, owner, game):
    updated = deepcopy(value)
    old = next(row for row in updated["plans"] if row["id"] == source["id"])
    mentor = owner.all_cats[pupil.mentor]
    supervisor = owner.all_cats[choice["supervisor"]]
    if source.get(KEY):
        activities._revise_assignment(
            old,
            owner,
            participants=[i for i in old["participants"] if i != pupil.ID],
            mentors={
                i: mentor for i, mentor in old["mentors"].items() if i != pupil.ID
            },
        )
        old["reason"] = (
            describe(old) or "The temporary supervision was changed before departure."
        )
        if len(old["participants"]) == 1 and choice["join"] != source["id"]:
            old.update(
                status="cancelled",
                reason="The temporary supervision was replaced before departure.",
            )
    else:
        old.update(
            status="cancelled",
            reason="An official arranged temporary supervision for this outing.",
        )
    if choice["join"]:
        target = next(row for row in updated["plans"] if row["id"] == choice["join"])
        activities._revise_assignment(
            target,
            owner,
            participants=[*target["participants"], pupil.ID],
            mentors={**target["mentors"], pupil.ID: supervisor.ID},
            names={**target["names"], pupil.ID: str(pupil.name)},
        )
    else:
        target = activities._plan(
            game,
            source["group"],
            supervisor,
            [supervisor, pupil],
            choice["kind"],
            choice["focus"],
            choice["period"],
        )
        target["id"] = (
            "mentor_cover|"
            + str(value["tick"])
            + "|"
            + pupil.ID
            + "|"
            + supervisor.ID
            + "|"
            + str(len(updated["plans"]))
        )
        target["mentors"] = {pupil.ID: supervisor.ID}
        updated["plans"].append(target)
    names = {cat.ID: str(cat.name) for cat in (pupil, mentor, supervisor, officer)}
    stamp = dict(
        schema=1,
        tick=value["tick"],
        group=source["group"],
        pupil=pupil.ID,
        mentor=mentor.ID,
        supervisor=supervisor.ID,
        issuer=officer.ID,
        issuer_role=role,
        episodes=episodes(mentor),
        names=names,
    )
    stamp["seal"] = social_news.seal(stamp)
    target.setdefault(KEY, {})[pupil.ID] = stamp
    target["requests"][pupil.ID] = dict(
        status="approved",
        mentor=mentor.ID,
        revision=target["revision"],
        authorities=list(dict.fromkeys([officer.ID, supervisor.ID])),
        text=describe(target),
    )
    target["reason"] = describe(target)
    shape(target)
    time_slots.validate(updated)
    return updated, target


def suggest(value, owner, game, drills):
    if authority(owner, game) is not None:
        return value, False
    updated = deepcopy(value)
    changed = False
    for old in list(updated["plans"]):
        people = pupils(old, owner, game)
        if old.get(KEY) or old.get(HOLD) or len(people) != 1:
            continue
        pupil = people[0]
        officer, role = issuer(owner, game, old["group"])
        if officer is None:
            continue
        available = choices(updated, pupil, owner, game, drills, exclude=old["id"])
        if not available:
            continue
        updated, _ = apply(
            updated, old, pupil, available[0], officer, role, owner, game
        )
        changed = True
    return (updated, True) if changed else (value, False)


def commit(owner, game, identifier, revision, pupil_id, selected):
    row = activities.plan(game, identifier, revision)
    pupil = owner.all_cats.get(pupil_id)
    if pupil not in pupils(row, owner, game) or not can_edit(
        row, owner, game, pupil_id
    ):
        raise activities.ActivityError(
            "This temporary mentor arrangement is no longer available to change."
        )
    from .activity_native import drills

    options = choices(
        activities.current(game),
        pupil,
        owner,
        game,
        [label for label, _ in drills(game)],
        exclude=row["id"],
    )
    if selected not in options:
        raise activities.ActivityError(
            "The chosen supervisor or time changed. Review the available cover again."
        )
    from wilder_worlds_core.leadership_journey import savepoint
    import random

    with savepoint(owner, game, random):
        value, target = apply(
            activities.current(game),
            row,
            pupil,
            selected,
            game.clan.your_cat,
            authority(owner, game),
            owner,
            game,
        )
        activities._write(game, value)
        activities.read(game)
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
    return target["id"], describe(target)


def revoke(owner, game, identifier, revision, pupil_id):
    row = activities.plan(game, identifier, revision)
    if pupil_id not in row.get(KEY, {}) or not can_edit(row, owner, game, pupil_id):
        raise activities.ActivityError(
            "Only an authorized Clan official can end this temporary arrangement."
        )
    pupil = owner.all_cats[pupil_id]
    from wilder_worlds_core.leadership_journey import savepoint
    import random

    with savepoint(owner, game, random):
        value = deepcopy(activities.current(game))
        target = next(item for item in value["plans"] if item["id"] == identifier)
        activities._revise_assignment(
            target,
            owner,
            participants=[i for i in target["participants"] if i != pupil_id],
            mentors={
                i: mentor for i, mentor in target["mentors"].items() if i != pupil_id
            },
        )
        target["reason"] = (
            describe(target) or "The temporary supervision was ended before departure."
        )
        if target["participants"] == [target["leader"]]:
            target["status"] = "cancelled"
        resting = bool(pupil.illnesses or pupil.not_working())
        returned = activities._plan(
            game,
            row["group"],
            pupil,
            [pupil],
            "rest" if resting else "camp",
            "rest and recovery" if resting else "camp duties",
            row["period"],
            reason=str(game.clan.your_cat.name)
            + " ended this temporary arrangement before departure.",
        )
        returned.update(
            id="mentor_cover_return|"
            + str(value["tick"])
            + "|"
            + pupil_id
            + "|"
            + str(len(value["plans"])),
            mentors={},
            decided_by=str(pupil.mentor or pupil.ID),
        )
        hold = dict(
            schema=1,
            issuer=game.clan.your_cat.ID,
            role=authority(owner, game),
            pupil=pupil.ID,
            group=row["group"],
            tick=value["tick"],
        )
        hold["seal"] = social_news.seal(hold)
        returned[HOLD] = hold
        value["plans"].append(returned)
        time_slots.validate(value)
        activities._write(game, value)
        activities.read(game)
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
    return returned["id"], returned["reason"]
