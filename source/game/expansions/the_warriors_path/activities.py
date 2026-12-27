from copy import deepcopy
from hashlib import sha256
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank
from .duty import tick_duty_active
from . import activity_weather, time_slots

KEY = "ww_warrior_weekly_activities"
KINDS = frozenset(("training", "hunting", "border", "med", "camp", "rest", "meeting"))
STATES = frozenset(("planned", "active", "completed", "cancelled"))
WARRIORS = frozenset(("warrior", "deputy", "leader"))
OWN_ABSENCE = "native.camp.absence.weekly_activities"


class ActivityError(ValueError):
    pass


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def apprentice(cat):
    return rank(cat) == "apprentice" or rank(cat).endswith(" apprentice")


def journal(game):
    value = getattr(game.clan, "_ww_journal", None)
    if (
        value is None
        or not isinstance(value.extra, dict)
        or getattr(value, "error", "")
    ):
        raise ActivityError(
            "The weekly activity record is unavailable. Reload your last save."
        )
    return value


def check_field_site(row):
    site = row.get("field_site")
    if site is None:
        return
    if (
        not isinstance(site, dict)
        or set(site)
        != {
            "schema",
            "group",
            "id",
            "category",
            "biome",
            "water_body",
            "significant_water",
        }
        or type(site["schema"]) is not int
        or site["schema"] != 1
        or site["group"] != row["group"]
        or any(
            not isinstance(site[key], str) or not site[key]
            for key in ("id", "category", "biome")
        )
        or site["water_body"] is not None
        and not isinstance(site["water_body"], str)
        or type(site["significant_water"]) is not bool
        or not isinstance(row.get("destination"), dict)
        or row["destination"].get("id") != site["id"]
    ):
        raise ActivityError(
            "A saved field destination needs review. Its original record has been preserved."
        )


def _check_plan(row, week):
    if (
        not isinstance(row, dict)
        or type(row.get("tick")) is not int
        or row.get("tick") != week
        or type(row.get("revision")) is not int
        or row["revision"] < 0
        or row.get("kind") not in KINDS
        or row.get("status") not in STATES
        or any(
            not isinstance(row.get(k), str) or not row[k]
            for k in ("id", "group", "leader", "decided_by", "period", "focus")
        )
        or not isinstance(row.get("participants"), list)
        or not row["participants"]
        or any(not isinstance(i, str) or not i for i in row["participants"])
        or len(set(row["participants"])) != len(row["participants"])
        or row["leader"] not in row["participants"]
        or not isinstance(row.get("mentors"), dict)
        or any(
            not isinstance(a, str) or not isinstance(m, str)
            for a, m in row["mentors"].items()
        )
        or not set(row["mentors"]) <= set(row["participants"])
        or not isinstance(row.get("requests"), dict)
    ):
        raise ActivityError(
            "A saved weekly activity needs review. Its original record has been preserved."
        )
    border = row.get("border_context")
    if border is not None and (
        not isinstance(border, dict)
        or set(border) != {"group", "target", "participants", "source"}
        or row["kind"] != "border"
        or border["group"] != row["group"]
        or not isinstance(border["target"], str)
        or not border["target"]
        or border["target"] == row["group"]
        or border["participants"] != row["participants"]
        or not isinstance(border["source"], str)
        or not border["source"]
        or border["source"] != row.get("native_patrol", row.get("source_id"))
    ):
        raise ActivityError(
            "A saved border destination needs review. Its original record has been preserved."
        )
    check_field_site(row)
    if "assessment_transit" in row:
        from .assessment_passing_party import validate_transit

        validate_transit(row)
    if "mentor_lesson" in row:
        from .mentor_field_route import shape

        shape(row)
    if "mentor_cover" in row or "mentor_cover_hold" in row:
        from .mentor_cover import shape

        shape(row)
    if "progress_review_order" in row or "progress_review_orders" in row:
        from .progress_orders import shape

        shape(row)
    order = row.get("report_order")
    if order is not None and (
        not isinstance(order, dict)
        or set(order) != {"source", "site", "group", "issuer", "planner"}
        or any(not isinstance(value, str) or not value for value in order.values())
        or order["group"] != row["group"]
        or row["kind"] != "border"
        or row.get("destination", {}).get("id") != order["site"]
        or order["planner"] != row["decided_by"]
        or row.get("planning_order", {}).get("issuer") != order["issuer"]
    ):
        raise ActivityError(
            "A saved report follow-up needs review. Its original record has been preserved."
        )
    if "conflict_context" in row:
        from wilder_worlds_core.field_conflict import validate

        try:
            validate(row["conflict_context"], row["group"], row["tick"])
        except ValueError as error:
            raise ActivityError(str(error)) from error
    for identifier, request in row["requests"].items():
        if (
            not isinstance(identifier, str)
            or not isinstance(request, dict)
            or request.get("status") not in ("approved", "declined")
            or not isinstance(request.get("text"), str)
            or request.get("revision") != row["revision"]
            or request.get("mentor") is not None
            and not isinstance(request["mentor"], str)
        ):
            raise ActivityError(
                "A saved invitation needs review. Its original record has been preserved."
            )


def read(game):

    from wilder_worlds_core.read_queries import guarded

    return guarded(
        game,
        "the-warriors-path.schedule",
        lambda: journal(game).extra.get(KEY),
        lambda value: validate_read(game, value),
    )


def validate_read(game, value):

    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or type(value.get("tick")) is not int
        or not 0 <= value["tick"] <= tick(game)
        or not isinstance(value.get("plans"), list)
        or not isinstance(value.get("previous", []), list)
    ):
        raise ActivityError(
            "The saved weekly schedule needs review. Its original record has been preserved."
        )
    if not isinstance(value.get("personal_outings", []), list) or not isinstance(
        value.get("previous_personal", []), list
    ):
        raise ActivityError("The saved personal timetable needs review.")
    seen = set()
    for row in value["plans"]:
        _check_plan(row, value["tick"])
        if row["id"] in seen:
            raise ActivityError("Two weekly activities have the same identity.")
        seen.add(row["id"])
    for row in value.get("personal_outings", []):
        time_slots.check_personal(row, value["tick"])
    time_slots.validate(value)
    for row in value.get("previous", []):
        if (
            not isinstance(row, dict)
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] < value["tick"]
        ):
            raise ActivityError("An earlier weekly activity needs review.")
        _check_plan(row, row["tick"])
    for row in value.get("previous_personal", []):
        if type(row.get("tick")) is not int or not 0 <= row["tick"] < value["tick"]:
            raise ActivityError("An earlier personal activity needs review.")
        time_slots.check_personal(row, row["tick"])
    return value


def _write(game, value):
    book = journal(game)
    from .assessment_passing_party import check_transition

    check_transition(book.extra.get(KEY), value)
    book.extra[KEY] = value
    book.dirty = True


def meeting_provider(game, action):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "interwoven-fates.weekly-meeting-" + action
    return (
        runtime.get(key)
        if runtime is not None and key in runtime.capabilities
        else None
    )


def _meeting_plans(value, owner, game):
    provider = meeting_provider(game, "options")
    offers = provider(owner, game) if provider is not None else []
    updated = deepcopy(value)
    actor = game.clan.your_cat
    for offer in offers:
        other = owner.all_cats.get(offer["partner"])
        if other is None:
            continue
        for period in offer["periods"]:
            identifier = f"weekly_meeting|{tick(game)}|{actor.ID}|{other.ID}|{period}"
            old = next(
                (row for row in updated["plans"] if row["id"] == identifier), None
            )
            if old is not None:
                if (
                    not time_slots.reserved(old)
                    and old.get("bond_revision") != offer["revision"]
                ):
                    old.update(
                        bond_revision=offer["revision"], revision=old["revision"] + 1
                    )
                continue
            row = _plan(
                game,
                current_group(actor, game.clan),
                actor,
                [actor, other],
                "meeting",
                "private meeting with " + str(other.name),
                period,
            )
            row.update(
                id=identifier,
                optional=True,
                private=True,
                mentors={},
                partner=other.ID,
                bond_revision=offer["revision"],
            )
            updated["plans"].append(row)
    return (updated, True) if updated != value else (value, False)


def _weather_plans(value, game):
    adjusted = [
        None
        if "assessment_transit" in row and row["status"] in ("planned", "active")
        else activity_weather.adjust(row, game)
        for row in value["plans"]
    ]
    if not any(row is not None for row in adjusted):
        return value, False
    updated = deepcopy(value)
    updated["plans"] = [
        new if new is not None else old for old, new in zip(updated["plans"], adjusted)
    ]
    time_slots.after_weather(updated, game)
    for row in updated["plans"]:
        _check_plan(row, updated["tick"])
    return updated, True


def _away(cat, game):
    callbacks = getattr(game, "_ww_optional_callbacks", {})
    return any(
        callback(cat)
        for name, callback in callbacks.items()
        if name != OWN_ABSENCE
        and (
            name == "native.camp.away_on_journey"
            or name.startswith("native.camp.absence.")
        )
    )


def away_at_ceremony(cat, game):
    """A later duty reserves a time slot, but the cat can still be named as a mentor."""
    return _away(cat, game) or presence_assignment(cat, game)[0]


def outing_age_error(cat):
    from wilder_worlds_core.early_training import training_age

    if not training_age(cat):
        return "You must be at least six moons old or have begun an early apprenticeship to join an outing."
    if rank(cat) in ("newborn", "kitten"):
        return "Kits remain in camp until their apprentice ceremony."
    return ""


def fit(cat, group, game, *, allow_duty=False):
    return (
        cat is not None
        and member(cat, group)
        and not getattr(cat, "faded", False)
        and getattr(cat, "in_camp", True)
        and not outing_age_error(cat)
        and not cat.illnesses
        and not cat.not_working()
        and not _away(cat, game)
        and not cat.status.is_shunned(group)
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and (allow_duty or not tick_duty_active(cat, game))
    )


def _rng(game, group, people):
    seed = "|".join(
        (game.clan.name, str(tick(game)), group, *sorted(cat.ID for cat in people))
    )
    return random.Random(int.from_bytes(sha256(seed.encode("utf-8")).digest(), "big"))


def _plan(game, group, leader, people, kind, focus, period, *, reason=""):
    return dict(
        id=f"weekly_activity|{tick(game)}|{group}|{leader.ID}",
        tick=tick(game),
        revision=0,
        group=group,
        leader=leader.ID,
        decided_by=leader.ID,
        participants=[cat.ID for cat in people],
        names={cat.ID: str(cat.name) for cat in people},
        mentors={
            cat.ID: str(cat.mentor) for cat in people if apprentice(cat) and cat.mentor
        },
        kind=kind,
        focus=focus,
        period=period,
        status="planned",
        requests={},
        reason=reason,
    )


def outing_label(row):
    focus, period = row["focus"], row["period"]
    return (
        focus
        if focus.casefold().startswith(period.casefold() + " ")
        else period + " " + focus
    )


def _decide(mentor, apps, drills, rng, *, game=None):
    if rank(mentor) == "medicine cat":
        return (
            "camp" if len(apps) > 5 else rng.choice(("med", "med", "camp"))
        ), "herb gathering and practical medicine"
    if rank(mentor) not in WARRIORS:
        return "camp", "supervised Clan duties"
    if game is not None and "Climbing" in drills:
        from .climbing import reason

        if reason(game, mentor, [mentor, *apps]) is not None:
            drills = tuple(label for label in drills if label != "Climbing")
    if game is not None:
        from .practice_requests import preferred

        promised = preferred(mentor, apps, game, drills)
        if promised:
            return "training", promised
    kinds = ["training", "training", "training", "hunting", "hunting", "border", "camp"]
    trait = str(mentor.personality.trait)
    if trait in ("strict", "disciplined", "fierce", "bloodthirsty"):
        kinds += ["training", "border"]
    if trait in ("careful", "patient", "thoughtful") and any(
        cat.moons < 8 for cat in apps
    ):
        kinds += ["training", "camp"]
    for pupil in apps:
        goal = (
            (pupil.history.beginning or {})
            .get("brook_warrior_assessment", {})
            .get("progress_goal", {})
        )
        if mentor.ID != goal.get("assessor", goal.get("mentor")) and game is not None:
            from .assessment_reports import known_goal

            goal = known_goal(mentor, pupil, game) or {}
        if mentor.ID != goal.get("assessor", goal.get("mentor")):
            continue
        if goal.get("goal") in ("quiet_stalk", "independent_hunt"):
            kinds += ["hunting", "hunting"]
        elif goal.get("goal") == "route_instructions":
            kinds += ["border"]
    if game is not None:
        from .mentor_conference import planning_weights

        kinds += planning_weights(mentor, apps, game)
    kind = "training" if len(apps) > 5 else rng.choice(kinds)
    if kind == "training" and not drills:
        kind = "camp"
    return kind, rng.choice(drills) if kind == "training" else {
        "hunting": "hunting practice",
        "border": "border patrol",
        "camp": "supervised Clan duties",
    }[kind]


def _mentor_role(app, mentor):
    if mentor is None or apprentice(mentor):
        return False
    return (
        rank(mentor) in WARRIORS
        if rank(app) == "apprentice"
        else rank(mentor)
        == {"queen's apprentice": "queen"}.get(
            rank(app), rank(app).removesuffix(" apprentice")
        )
    )


def _current_requests(row, owner):

    answers = {}
    for old in [*row.get("assignment_changes", ()), row]:
        if any(
            old.get(key) != row[key] for key in ("leader", "kind", "focus", "period")
        ):
            continue
        for identifier, answer in old.get("requests", {}).items():
            cat = owner.all_cats.get(identifier)
            mentor = (
                str(cat.mentor)
                if row["kind"] != "meeting"
                and cat is not None
                and apprentice(cat)
                and cat.mentor
                else None
            )
            if (
                cat is not None
                and answer.get("mentor") == mentor
                and (
                    answer.get("status") != "approved"
                    or identifier in row["participants"]
                    or answer.get("departed")
                )
            ):
                answers[identifier] = dict(answer, revision=row["revision"])
    return answers


def _revise_assignment(row, owner, **updates):
    history = row.setdefault("assignment_changes", [])
    history.append(
        deepcopy(
            {key: value for key, value in row.items() if key != "assignment_changes"}
        )
    )
    if any(
        key in updates and updates[key] != row.get(key)
        for key in ("participants", "leader", "mentors")
    ):
        from .progress_orders import retire

        retire(row)
    row.update(updates, revision=row["revision"] + 1)
    if "mentor_cover" in row:
        from .mentor_cover import prune

        prune(row)
    row["requests"] = (
        _current_requests(row, owner) if row["status"] == "planned" else {}
    )


def _reassign_plans(value, owner, game, drills, group):

    changed = set()
    fixed_cancel = set()
    for row in value["plans"]:
        if row["status"] != "planned" or row["group"] != group:
            continue
        if "mentor_lesson" in row:
            from .mentor_field_route import party_current

            if not party_current(row, owner, game):
                fixed_cancel.add(row["id"])
            continue
        bindings = row["mentors"]
        if row["kind"] in ("camp", "rest") and row["participants"] == [row["leader"]]:
            bindings = {
                row["leader"]: None
                if row["decided_by"] == row["leader"]
                else row["decided_by"]
            }
        for identifier, mentor in bindings.items():
            cat = owner.all_cats.get(identifier)
            if cat is not None and identifier in row.get("mentor_cover", {}):
                from .mentor_cover import live_for

                if not live_for(row, cat, owner, game):
                    changed.add(identifier)
                continue
            if (
                cat is not None
                and apprentice(cat)
                and (str(cat.mentor) if cat.mentor else None) != mentor
            ):
                changed.add(identifier)
            elif (
                cat is not None
                and apprentice(cat)
                and row["kind"] not in ("camp", "rest")
            ):
                from .mentor_cover import recovering

                if recovering(owner.all_cats.get(mentor), group, game):
                    changed.add(identifier)
    stale_answers = any(
        row["status"] == "planned"
        and row["group"] == group
        and _current_requests(row, owner) != row["requests"]
        for row in value["plans"]
    )
    if not changed and not stale_answers and not fixed_cancel:
        return value, False
    updated = deepcopy(value)
    plans = updated["plans"]
    reason = "Mentor assignments changed before this outing began."
    for row in plans:
        if row["status"] != "planned" or row["group"] != group:
            continue
        if "mentor_lesson" in row:
            if (
                row["id"] in fixed_cancel
                or _current_requests(row, owner) != row["requests"]
            ):
                from .mentor_field_route import unavailable_reason

                _revise_assignment(
                    row,
                    owner,
                    status="cancelled",
                    reason=unavailable_reason(row, owner),
                )
            continue
        departing = changed.intersection(row["participants"])
        if departing:
            people = [i for i in row["participants"] if i not in departing]
            mentors = {i: m for i, m in row["mentors"].items() if i not in departing}
            if (
                row["leader"] in departing
                or people == [row["leader"]]
                or row["kind"] == "training"
                and not mentors
            ):
                _revise_assignment(row, owner, status="cancelled", reason=reason)
            else:
                _revise_assignment(
                    row, owner, participants=people, mentors=mentors, reason=reason
                )
        elif _current_requests(row, owner) != row["requests"]:
            _revise_assignment(row, owner)

    def append(row):
        identities = {old["id"] for old in plans}
        base = row["id"]
        index = 1
        while row["id"] in identities:
            row["id"] = base + "|assignment|" + str(index)
            index += 1
        plans.append(row)

    for identifier in sorted(changed):
        app = owner.all_cats[identifier]
        mentor = owner.all_cats.get(app.mentor)
        completed_training = any(
            row["status"] == "completed"
            and row["kind"] == "training"
            and app.ID in row["participants"]
            for row in plans
        )
        occupied = next(
            (
                row
                for row in plans
                if row["status"] in ("planned", "active")
                and mentor is not None
                and mentor.ID in row["participants"]
            ),
            None,
        )
        ready = (
            fit(app, group, game)
            and fit(mentor, group, game)
            and _mentor_role(app, mentor)
            and not {app.ID, mentor.ID}.intersection(getattr(game, "patrolled", ()))
        )
        target = (
            occupied
            if (
                ready
                and occupied is not None
                and occupied["status"] == "planned"
                and "mentor_lesson" not in occupied
                and occupied["leader"] == mentor.ID
                and live(occupied, owner, game)
            )
            else None
        )
        if ready and mentor is game.clan.your_cat and not occupied and not completed_training:
            # A transfer doesn't give us permission to choose the player's next lesson.
            continue
        if ready and mentor is game.clan.your_cat:
            target = None
            ready = False
        if ready and occupied is None:
            old = next(
                (
                    row
                    for row in reversed(plans)
                    if row["leader"] == mentor.ID
                    and row["group"] == group
                    and row["decided_by"] == mentor.ID
                    and row["mentors"]
                ),
                None,
            )
            if old is not None:
                kind, focus, period = old["kind"], old["focus"], old["period"]
            else:
                kind, focus = _decide(
                    mentor, [app], drills, _rng(game, group, [mentor]), game=game
                )
                period = time_slots.mentor_period(
                    mentor, kind, _rng(game, group, [mentor])
                )
            if kind == "training" and completed_training:
                ready = False
            elif (
                old is not None
                and old["status"] == "cancelled"
                and old.get("reason") == reason
            ):
                target = old
                _revise_assignment(
                    target,
                    owner,
                    status="planned",
                    participants=[mentor.ID],
                    mentors={},
                    reason=str(mentor.name) + " has updated their apprentice group.",
                )
            else:
                target = _plan(game, group, mentor, [mentor], kind, focus, period)
                append(target)
        if (
            target is not None
            and not (target["kind"] == "training" and completed_training)
            and (
                target["kind"] in ("training", "camp", "rest")
                or len(target["participants"]) < 6
            )
        ):
            _revise_assignment(
                target,
                owner,
                participants=target["participants"] + [app.ID],
                mentors={**target["mentors"], app.ID: mentor.ID},
                names={**target.get("names", {}), app.ID: str(app.name)},
                reason=str(mentor.name) + " has updated their apprentice group.",
            )
            continue

        recovering = bool(app.illnesses or app.not_working())
        period = next(
            (
                period
                for period in ("daytime", "dusk", "dawn")
                if not any(
                    app.ID in old["participants"]
                    and old["period"] == period
                    and time_slots.reserved(old)
                    for old in plans
                )
            ),
            None,
        )
        row = _plan(
            game,
            group,
            app,
            [app],
            "rest" if recovering else "camp",
            "rest and recovery" if recovering else "camp duties",
            period or "daytime",
            reason=(
                str(mentor.name) + " is unavailable to take another outing this week."
                if mentor is not None
                else "A new mentor must be assigned before an outing."
            ),
        )
        row.update(mentors={}, decided_by=str(app.mentor or app.ID))
        if period is None:
            row.update(
                status="cancelled",
                reason="The available duty periods have already been spent. Your new mentor will plan next week.",
            )
        if (
            not member(app, group)
            or not getattr(app, "in_camp", True)
            or _away(app, game)
            or app.status.is_lost(group)
            or app.status.is_exiled(group)
        ):
            row.update(
                status="cancelled",
                reason="This apprentice is away and cannot take a new camp assignment.",
            )
        append(row)
    for row in plans:
        _check_plan(row, updated["tick"])
    time_slots.validate(updated)
    return updated, True


def ensure(owner, game, drills):

    current, migrated = time_slots.upgrade(read(game), game)
    if migrated:
        _write(game, current)
    group = current_group(game.clan.your_cat, game.clan)
    if (
        current is not None
        and current["tick"] == tick(game)
        and group
        in current.get("scheduled_groups", {row["group"] for row in current["plans"]})
    ):
        from .patrol_planning import schedule

        from .mentor_activities import release_automatic

        current, released = release_automatic(current, game)
        current, switched = schedule(current, owner, game, group)
        value, changed = _reassign_plans(current, owner, game, drills, group)
        changed = changed or switched or released
        from .mentor_cover import suggest as suggest_cover

        value, cover_changed = suggest_cover(value, owner, game, drills)
        changed = changed or cover_changed
        value, weather_changed = _weather_plans(value, game)
        changed = changed or weather_changed
        from .camp_watch import ensure as ensure_watch

        value, watch_changed = ensure_watch(value, owner, game)
        changed = changed or watch_changed
        value, meeting_changed = _meeting_plans(value, owner, game)
        changed = changed or meeting_changed
        if changed:
            _write(game, value)
        return value, changed
    same_week = current is not None and current["tick"] == tick(game)
    if (
        current is not None
        and not same_week
        and any(row["status"] in ("planned", "active") for row in current["plans"])
    ):
        raise ActivityError(
            "Finish the earlier week’s activities before creating a new schedule."
        )
    drills = tuple(drills)
    if not drills or any(not isinstance(label, str) or not label for label in drills):
        raise ActivityError("The training exercises are unavailable.")
    plans = []

    for group in (group,) if group in groups(game.clan) else ():
        population = sorted(
            (cat for cat in owner.all_cats.values() if member(cat, group)),
            key=lambda cat: cat.ID,
        )
        rng, used, pairs = _rng(game, group, population), set(), {}
        for app in population:
            if not apprentice(app):
                continue
            mentor = owner.all_cats.get(app.mentor)
            if (
                fit(app, group, game)
                and fit(mentor, group, game)
                and not apprentice(mentor)
                and not {app.ID, mentor.ID}.intersection(getattr(game, "patrolled", ()))
                and _mentor_role(app, mentor)
            ):
                pairs.setdefault(mentor.ID, []).append(app)
            else:
                recovering = bool(app.illnesses or app.not_working())
                row = _plan(
                    game,
                    group,
                    app,
                    [app],
                    "rest" if recovering else "camp",
                    "rest and recovery" if recovering else "camp duties",
                    "daytime",
                    reason="The assigned mentor is unavailable or this week’s outing has already been spent."
                    if fit(app, group, game)
                    else "Recovery or existing duties take priority.",
                )
                row["mentors"] = {}
                row["decided_by"] = str(app.mentor or app.ID)
                if (
                    not getattr(app, "in_camp", True)
                    or _away(app, game)
                    or app.status.is_lost(group)
                    or app.status.is_exiled(group)
                ):
                    row.update(
                        status="cancelled",
                        reason="This apprentice is away and cannot take a new camp assignment.",
                    )
                plans.append(row)
                used.add(app.ID)
        for identifier, apps in pairs.items():
            mentor = owner.all_cats[identifier]
            if mentor is game.clan.your_cat:
                used.add(identifier)
                continue
            kind, focus = _decide(mentor, apps, drills, rng, game=game)
            from .training_checks import scheduled, FOCUS

            if kind == "hunting" and scheduled(game, mentor, apps):
                focus = FOCUS
            period = time_slots.mentor_period(mentor, kind, rng)
            plans.append(
                _plan(game, group, mentor, [mentor, *apps], kind, focus, period)
            )
            used.update((identifier, *(cat.ID for cat in apps)))
        medics = [
            cat
            for cat in population
            if rank(cat) == "medicine cat"
            and cat.ID not in used
            and fit(cat, group, game)
            and cat.ID not in getattr(game, "patrolled", ())
        ]
        if medics:
            leader = max(medics, key=lambda cat: (cat.experience, cat.ID))
            plans.append(
                _plan(game, group, leader, [leader], "med", "herb gathering", "daytime")
            )
    retained = deepcopy(current["plans"]) if same_week else []
    for row in retained:
        if row["group"] != group and row["status"] in ("planned", "active"):
            row.update(
                status="cancelled",
                reason="The MC changed Clans. These duties continue through that Clan’s own reports.",
            )
    value = dict(
        current or {},
        schema=1,
        slots_version=1,
        legacy_completed_ids=current.get("legacy_completed_ids", [])
        if same_week
        else [],
        watch_reviewed_groups=current.get("watch_reviewed_groups", [])
        if same_week
        else [],
        tick=tick(game),
        personal_outings=current.get("personal_outings", []) if same_week else [],
        previous_personal=current.get("previous_personal", [])
        if same_week
        else deepcopy(current.get("personal_outings", []))
        if current
        else [],
        plans=retained + plans,
        scheduled_groups=list(
            dict.fromkeys(
                (
                    current.get(
                        "scheduled_groups", [row["group"] for row in current["plans"]]
                    )
                    if same_week
                    else []
                )
                + ([group] if group else [])
            )
        ),
        previous=current.get("previous", [])
        if same_week
        else deepcopy(current["plans"])
        if current
        else [],
    )

    from .mentor_cover import suggest as suggest_cover

    value, _ = suggest_cover(value, owner, game, drills)
    from .patrol_planning import schedule

    value, _ = schedule(value, owner, game, group, new_week=True)

    for row in plans:
        _check_plan(row, value["tick"])
    value, _ = _weather_plans(value, game)
    from .camp_watch import ensure as ensure_watch

    value, _ = ensure_watch(value, owner, game)
    from .day_plans import social_plans

    social_plans(value, owner, game, group)
    value, _ = _meeting_plans(value, owner, game)
    _write(game, value)
    read(game)
    return value, True


def current(game):
    value = read(game)
    return value if value is not None and value["tick"] == tick(game) else None


def completed_outing(
    cat,
    mentor,
    game,
    *,
    tracking=False,
    kinds=None,
    focuses=None,
    allow_joined=False,
    border_target=None,
):

    value = read(game)
    needs_mentor = kinds is None or apprentice(cat)
    if (
        value is None
        or needs_mentor
        and not allow_joined
        and str(cat.mentor) != mentor.ID
    ):
        return None
    now = tick(game)
    recent = [(False, row) for row in value.get("previous", []) + value["plans"]]
    recent += [
        (True, row)
        for row in value.get("previous_personal", [])
        + value.get("personal_outings", [])
    ]
    recent.sort(
        key=lambda item: (
            item[1]["tick"],
            time_slots.PERIODS.index(item[1]["period"])
            if item[1]["period"] in time_slots.PERIODS
            else -1,
        )
    )
    for personal, row in reversed(recent):
        if personal:
            if (
                needs_mentor
                or row.get("receipt_version") != 1
                or row.get("native_patrol") != row.get("source_id")
            ):
                continue
            from wilder_worlds_core.ground_conditions import evidence as ground_evidence

            if ground_evidence("habitat", cat, game, row) is None:
                continue
        if (
            not 0 <= now - row["tick"] <= 1
            or row["status"] != "completed"
            or row["group"] != current_group(cat, game.clan)
            or needs_mentor
            and not allow_joined
            and (row["leader"] != mentor.ID or row["mentors"].get(cat.ID) != mentor.ID)
            or not {cat.ID, mentor.ID} <= set(row["participants"])
            or not isinstance(row.get("summary"), str)
        ):
            continue
        if needs_mentor and allow_joined:
            assigned = str(cat.mentor) if cat.mentor else None
            if assigned is None or row["mentors"].get(cat.ID) != assigned:
                continue
            joined = row["leader"] != assigned or mentor.ID != assigned
            if joined and (
                assigned not in row["participants"] or cat is game.clan.your_cat
            ):
                answer = row["requests"].get(cat.ID, {})
                authorities = answer.get("authorities")
                if (
                    answer.get("status") != "approved"
                    or answer.get("mentor") != assigned
                    or answer.get("revision") != row["revision"]
                    or not isinstance(authorities, list)
                    or any(
                        not isinstance(identifier, str) or not identifier
                        for identifier in authorities
                    )
                    or not {assigned, row["leader"]} <= set(authorities)
                ):
                    continue
        if tracking and row["kind"] != "hunting":
            continue
        if kinds is not None and row["kind"] not in kinds:
            continue
        if focuses is not None and (
            row["kind"] != "training" or row["focus"] not in focuses
        ):
            continue
        allowed_kinds = (
            ("training", "hunting", "border", "med")
            if kinds is not None
            else ("training", "hunting", "border")
        )
        if row["kind"] not in allowed_kinds:
            continue
        if row["kind"] != "training" and (
            row.get("response") != "proceed" or not row.get("native_patrol")
        ):
            continue
        if border_target is not None and (
            row["kind"] != "border"
            or (row.get("border_context") or {}).get("target") != border_target
        ):
            continue
        evidence = {
            key: deepcopy(row.get(key))
            for key in (
                "id",
                "tick",
                "group",
                "leader",
                "participants",
                "kind",
                "focus",
                "native_patrol",
                "period",
            )
        }
        if row.get("destination") is not None:
            evidence["destination"] = deepcopy(row["destination"])
        if row.get("field_site") is not None:
            evidence["field_site"] = deepcopy(row["field_site"])
        if row.get("border_context") is not None:
            evidence["border_context"] = deepcopy(row["border_context"])
        if "ground_conditions" in row:
            evidence["ground_conditions"] = deepcopy(row["ground_conditions"])
        if "heat_conditions" in row:
            evidence["heat_conditions"] = deepcopy(row["heat_conditions"])
        if "conflict_context" in row:
            evidence["conflict_context"] = deepcopy(row["conflict_context"])
        if allow_joined:
            evidence["mentors"] = deepcopy(row["mentors"])
            evidence["requests"] = deepcopy(row["requests"])
        return evidence
    return None


def completed_camp_work(cat, partner, game):

    value = read(game)
    if value is None:
        return None
    now = tick(game)
    for row in reversed(value.get("previous", []) + value["plans"]):
        if (
            not 0 <= now - row["tick"] <= 1
            or row["status"] != "completed"
            or row["kind"] != "camp"
            or row["group"] != current_group(cat, game.clan)
            or cat.ID not in row["participants"]
            or partner is not None
            and partner.ID not in row["participants"]
            or not isinstance(row.get("summary"), str)
        ):
            continue
        return {
            key: deepcopy(row[key])
            for key in (
                "id",
                "tick",
                "group",
                "leader",
                "participants",
                "mentors",
                "kind",
                "focus",
                "ground_conditions",
            )
            if key in row
        }
    return None


def assigned(cat, game, period=None):
    value = current(game)
    matches = (
        [
            row
            for row in value["plans"]
            if time_slots.reserved(row)
            and cat.ID in row["participants"]
            and (period is None or row["period"] == period)
        ]
        if value
        else []
    )
    return next(
        (row for row in matches if row["status"] in ("planned", "active")),
        matches[-1] if matches else None,
    )


def presence_assignment(cat, game):

    value = current(game)
    if value is None:
        return False, None
    for row in value["plans"] + value.get("personal_outings", []):
        if (
            cat.ID in row["participants"]
            and (
                row["status"] == "active"
                or row["status"] == "planned"
                and "assessment_transit" in row
            )
            and row["kind"] not in ("camp", "rest")
            and not (
                row["kind"] == "meeting"
                and row.get("meeting_session", {}).get("phase") == "approach"
            )
        ):
            return True, None
    matches = [
        row
        for row in value["plans"]
        if time_slots.reserved(row) and cat.ID in row["participants"]
    ]
    return False, next(
        (row for row in matches if row["status"] in ("planned", "active")),
        matches[-1] if matches else None,
    )


def busy(cat, game, period=None):

    value = current(game)
    if value is None:
        return False
    if any(
        "assessment_transit" in row
        and row["status"] in ("planned", "active")
        and cat.ID in row["participants"]
        for row in value["plans"]
    ):
        return True
    appointments = [
        row
        for row in value.get("personal_outings", [])
        if row["kind"] == "assessment"
        and cat.ID in row["participants"]
        and (period is None or row["period"] == period)
    ]
    if any(
        row["status"] == "active" or period is not None and row["status"] == "completed"
        for row in appointments
    ):
        return True
    matches = [
        row
        for row in value["plans"]
        if time_slots.reserved(row)
        and cat.ID in row["participants"]
        and (period is None or row["period"] == period)
    ]
    row = next(
        (row for row in matches if row["status"] in ("planned", "active")),
        matches[-1] if matches else None,
    )
    if period is not None and row is not None and row["status"] == "completed":
        return True
    change = activity_weather.restriction(row, game) if row is not None else None
    return (
        row is not None
        and row["status"] in ("planned", "active")
        and not (change and change["action"] == "cancel")
    )


def active_outside(game):

    value = read(game)
    now = tick(game)
    return (
        frozenset(
            ident
            for row in value["plans"] + value.get("personal_outings", [])
            if row["tick"] == now
            and (
                row["status"] == "active"
                or row["status"] == "planned"
                and "assessment_transit" in row
            )
            and row["kind"] not in ("camp", "rest")
            and not (
                row["kind"] == "meeting"
                and row.get("meeting_session", {}).get("phase") == "approach"
            )
            for ident in row["participants"]
        )
        if value is not None
        else frozenset()
    )


def plan(game, identifier, revision=None):
    value = current(game)
    row = (
        next((row for row in value["plans"] if row["id"] == identifier), None)
        if value
        else None
    )
    if row is None or revision is not None and row["revision"] != revision:
        raise ActivityError("That outing changed. Review this week’s plans again.")
    return row


def departure_conflict(row, owner, game, *, check_field_time=True):

    if row["status"] != "planned":
        return ""
    from wilder_worlds_core.read_queries import scope

    with scope(game):
        for identifier in row["participants"]:
            cat = owner.all_cats.get(identifier)
            name = (
                str(cat.name)
                if cat is not None
                else row.get("names", {}).get(identifier, "A selected cat")
            )
            if cat is None:
                return name + " is no longer available."
            conflict = time_slots.error(cat, row["period"], game, exclude=row["id"])
            if conflict:
                return name + ": " + conflict
            if (
                check_field_time
                and row["kind"] not in ("camp", "rest", "meeting")
                and time_slots.field_used(cat, row["period"], game)
            ):
                return name + " has already spent this patrol time."
        return ""


def live(row, owner, game, *, allow_unsafe_lesson=False, check_field_time=True):
    if row["tick"] != tick(game):
        return False
    if activity_weather.departure_error(row, game):
        return False
    if departure_conflict(row, owner, game, check_field_time=check_field_time):
        return False
    if not allow_unsafe_lesson and row["kind"] == "training":
        from .climbing import problem

        if problem(row, owner, game) is not None:
            return False
    if row["kind"] == "meeting":
        return (
            meeting_provider(game, "available")(owner, game, row)
            if meeting_provider(game, "available")
            else False
        )
    people = [owner.all_cats.get(identifier) for identifier in row["participants"]]
    if row.get("companions"):
        from .day_plans import SOCIAL

        return (len(people) == 2 and row["focus"] in SOCIAL
                and all(fit(cat, row["group"], game) for cat in people))
    if row["kind"] in ("camp", "rest"):
        return all(cat is not None and member(cat, row["group"]) for cat in people)

    def supervised(identifier, mentor):
        cat = owner.all_cats.get(identifier)
        if cat is None:
            return False
        if identifier in row.get("mentor_cover", {}):
            from .mentor_cover import live_for

            return live_for(row, cat, owner, game)
        return str(cat.mentor) == mentor and fit(
            owner.all_cats.get(mentor), row["group"], game
        )

    return all(
        fit(cat, row["group"], game, allow_duty=row["kind"] == "med") for cat in people
    ) and all(
        supervised(identifier, mentor) for identifier, mentor in row["mentors"].items()
    )


def training_pairs(owner, game):
    value = current(game)
    group = current_group(game.clan.your_cat, game.clan)
    result = []
    for row in value["plans"] if value else ():
        if (
            row["kind"] != "training"
            or row["status"] not in ("planned", "active")
            or row["group"] != group
            or not live(row, owner, game)
        ):
            continue
        mentor = owner.all_cats[row["leader"]]
        result.extend(
            (owner.all_cats.get(row["mentors"].get(i), mentor), owner.all_cats[i])
            for i in row["participants"]
            if i != mentor.ID and apprentice(owner.all_cats[i])
        )
    result.sort(
        key=lambda pair: (game.clan.your_cat not in pair, pair[0].ID, pair[1].ID)
    )
    return result


def _score(first, second):
    edge = first.relationships.get(second.ID)
    return (getattr(edge, "like", 0) + getattr(edge, "trust", 0)) / 2


def request_error(owner, game, row):
    player = game.clan.your_cat
    if "assessment_transit" in row and row["status"] in ("planned", "active"):
        return "This herb group has already departed. Arrange another outing after they return."
    if "mentor_lesson" in row and player.ID not in row["participants"]:
        return "This mentor outing already has an agreed group. Arrange another outing to join different cats."
    if (
        row.get("focus") == "training progress check"
        and player.ID not in row["participants"]
    ):
        return "This review is reserved for the assigned supervisor and apprentices. Its results can be reported after their return."
    weather = activity_weather.departure_error(row, game)
    if weather:
        return weather
    if (
        row["status"] != "planned"
        or row["kind"] in ("camp", "rest")
        or not live(row, owner, game)
    ):
        return "This group is no longer available to join."
    age_error = outing_age_error(player)
    if age_error:
        return age_error
    if not fit(player, row["group"], game, allow_duty=row["kind"] == "med"):
        return "Your recovery or existing duties take priority. You cannot join this outing now."
    if current_group(player, game.clan) != row["group"]:
        return "This outing belongs to another Clan."
    if row["kind"] == "meeting" and any(
        item["id"] != row["id"]
        and item["kind"] == "meeting"
        and item.get("partner") == row["partner"]
        and time_slots.reserved(item)
        for item in current(game)["plans"]
    ):
        return "You already planned a private meeting with this cat this week."
    existing = assigned(player, game, row["period"])
    if row["kind"] == "meeting" and existing is not None and existing.get("camp_watch"):
        return "You are assigned to the camp watch at this time. Arrange another free time."
    if player.ID not in row["participants"] and len(row["participants"]) >= 6:
        return "This group is already full."
    if any(
        item["status"] == "active" for item in time_slots.appointments(player, game)
    ):
        return "Finish your current outing before asking to join another group."
    if (
        existing is not None
        and existing is not row
        and existing["status"] == "planned"
        and existing["leader"] == player.ID
        and not (
            existing["kind"] in ("camp", "rest")
            and existing["participants"] == [player.ID]
        )
    ):
        return "You are already leading another group this week."
    conflict = time_slots.error(player, row["period"], game, exclude=row["id"])
    if conflict and not (
        existing is not None
        and existing is not row
        and existing["status"] == "planned"
        and not existing.get("optional")
    ):
        return conflict
    if (
        row["kind"] != "meeting"
        and apprentice(player)
        and not fit(owner.all_cats.get(player.mentor), row["group"], game)
    ):
        from .mentor_cover import live_for

        if player.ID not in row["participants"] or not live_for(
            row, player, owner, game
        ):
            return "Your assigned mentor must be available, or a Clan official must arrange temporary supervision for this outing."
    return ""


def request(owner, game, identifier, revision, *, rng=None):

    row = plan(game, identifier, revision)
    player = game.clan.your_cat
    weather = activity_weather.departure_error(row, game)
    if weather:
        raise ActivityError(weather)
    previous = row["requests"].get(player.ID)
    if previous is not None and (
        previous["status"] == "declined" or player.ID in row["participants"]
    ):
        return previous, False
    error = request_error(owner, game, row)
    if error:
        raise ActivityError(error)
    if row["kind"] == "meeting":
        answer = dict(
            status="approved",
            text="You’ve set aside dusk for the visit." if row["period"] == "dusk" else "You’ve set aside tonight for the visit.",
            mentor=None,
            revision=row["revision"],
            authorities=[],
        )
        value = deepcopy(current(game))
        next(item for item in value["plans"] if item["id"] == identifier)["requests"][
            player.ID
        ] = answer
        _write(game, value)
        read(game)
        from wilder_worlds_core.event_records import finish_prompt

        finish_prompt(game, player.ID, row["tick"], f"visit:{row['partner']}",
                      f"You set aside time to see {owner.all_cats[row['partner']].name} at {row['period']}.")
        return answer, True
    existing = assigned(player, game, row["period"])
    mentor = owner.all_cats.get(player.mentor) if apprentice(player) else None
    leader = owner.all_cats[row["leader"]]
    decision = _current_requests(
        dict(row, participants=[*row["participants"], player.ID]), owner
    ).get(player.ID)
    if decision is not None:
        decision.pop("departed", None)
    if decision is None:
        rng = rng or _rng(game, row["id"] + "|" + player.ID, [player, leader])
        approvals = []
        for authority in dict.fromkeys(
            cat.ID for cat in (mentor, leader) if cat is not None
        ):
            cat = owner.all_cats[authority]
            if player.ID in row["participants"] or cat is player:
                passed = True
            else:
                chance = 0.72 + _score(cat, player) / 250
                if cat is mentor:
                    chance -= (
                        0.2
                        if str(cat.personality.trait)
                        in ("strict", "careful", "disciplined")
                        else 0.05
                    )
                    chance -= (
                        0.15 if player.moons < 8 and row["kind"] == "border" else 0
                    )
                passed = rng.random() < max(0.1, min(0.95, chance))
            approvals.append((cat, passed))
            if not passed:
                break
        passed = all(answer for _, answer in approvals)
        if not passed:
            refuser = approvals[-1][0]
            if existing is not None and existing["status"] in ("planned", "active"):
                text = f"{refuser.name} asks you to keep to your assigned duties this week."
            elif refuser is mentor:
                text = f"{refuser.name} wants you to sit this one out. “Let’s practise together first.”"
            else:
                text = f"{refuser.name} shakes their head. “I’ve already picked my patrol for this outing.”"
        elif leader is player:
            text = "You’re leading this outing." if len(row["participants"]) > 1 else "You’re going on your own."
        elif leader is mentor:
            text = f"“Come on, then,” {mentor.name} calls. “Stay close to me.”"
        elif mentor is not None:
            text = f"Your mentor, {mentor.name}, nods. {leader.name} beckons you over."
        else:
            text = f"{leader.name} makes room for you in the patrol."
        decision = dict(
            status="approved" if passed else "declined",
            text=text,
            mentor=mentor.ID if mentor else None,
            revision=row["revision"],
            authorities=[cat.ID for cat, _ in approvals],
        )
    passed = decision["status"] == "approved"

    value = deepcopy(current(game))
    updated = next(r for r in value["plans"] if r["id"] == identifier)
    updated["requests"][player.ID] = decision
    if passed and player.ID not in updated["participants"]:
        if (
            existing is not None
            and existing is not row
            and existing["status"] in ("planned", "active")
        ):
            former = next(r for r in value["plans"] if r["id"] == existing["id"])
            if former["kind"] in ("camp", "rest") and former["participants"] == [
                player.ID
            ]:
                former.update(
                    status="cancelled",
                    reason="The assigned cat joined another approved group.",
                )
            else:
                former["participants"].remove(player.ID)
                former["mentors"].pop(player.ID, None)
                if player.ID in former["requests"]:
                    former["requests"][player.ID]["departed"] = True
                if former["kind"] == "training" and not former["mentors"]:
                    former.update(
                        status="cancelled",
                        reason="The apprentice joined another approved group.",
                    )
        updated["participants"].append(player.ID)
        updated.setdefault("names", {})[player.ID] = str(player.name)
        if mentor is not None:
            updated["mentors"][player.ID] = mentor.ID
    _write(game, value)
    read(game)
    return decision, True


def withdraw(owner, game, identifier, revision):

    row = plan(game, identifier, revision)
    player = game.clan.your_cat
    if (
        ("mentor_lesson" in row or row.get("arranged"))
        and row["status"] == "planned"
        and time_slots.reserved(row)
        and player.ID in row["participants"]
    ):
        value = deepcopy(current(game))
        updated = next(item for item in value["plans"] if item["id"] == identifier)
        _revise_assignment(
            updated,
            owner,
            status="cancelled",
            reason=str(player.name)
            + " asked to cancel the extra outing before the agreed group departed.",
        )
        _write(game, value)
        read(game)
        return updated
    if (
        row["status"] != "planned"
        or not time_slots.reserved(row)
        or player.ID not in row["participants"]
        or apprentice(player)
        and row["kind"] != "meeting"
        or row["kind"] != "meeting"
        and row["leader"] == player.ID
    ):
        raise ActivityError("Only an unstarted voluntary plan can be cancelled here.")
    value = deepcopy(current(game))
    updated = next(item for item in value["plans"] if item["id"] == identifier)
    if row["kind"] == "meeting":
        updated["requests"] = {}
    else:
        updated["participants"].remove(player.ID)
        updated["requests"][player.ID] = dict(
            updated["requests"][player.ID],
            status="declined",
            text="You chose to leave this group before it departed.",
        )
    _write(game, value)
    read(game)
    return updated


def change_own_plan(owner, game, identifier, revision, kind, focus, period=None):
    row = plan(game, identifier, revision)
    if "mentor_lesson" in row:
        raise ActivityError(
            "Cancel this extra outing before arranging a different mentor group or lesson."
        )
    if row.get("progress_review_order"):
        raise ActivityError(
            "An officer requested this training review. Ask the leader or deputy to withdraw it before changing the group’s plan."
        )
    player = game.clan.your_cat
    from .mentor_cover import live_for as covered, describe as cover_description

    authorized = {
        identifier
        for identifier in row.get("mentor_cover", {})
        if identifier in owner.all_cats
        and covered(row, owner.all_cats[identifier], owner, game)
    }
    if (
        row["leader"] != player.ID
        or row["status"] != "planned"
        or kind not in KINDS
        or kind == "rest"
        or not isinstance(focus, str)
        or not focus
        or not live(row, owner, game, allow_unsafe_lesson=True)
        or any(i != player.ID and i not in authorized for i in row["requests"])
    ):
        raise ActivityError(
            "Only the group’s mentor can change uncommitted plans for their own apprentices."
        )
    if not row["mentors"] or any(
        mentor != player.ID for mentor in row["mentors"].values()
    ):
        raise ActivityError("Choose your own apprentice group.")
    if kind in ("hunting", "border") and (
        rank(player) not in WARRIORS or len(row["participants"]) > 6
    ):
        raise ActivityError("This group cannot take that patrol.")
    if kind == "training" and rank(player) not in WARRIORS:
        raise ActivityError("Warrior training needs a warrior mentor.")
    if kind == "med" and rank(player) != "medicine cat":
        raise ActivityError("Herb gathering needs a medicine mentor.")
    period = period or row["period"]
    if period not in ("dawn", "daytime") or period == "dawn" and kind != "training":
        raise ActivityError("Choose daytime duties or an early training session.")
    for participant in row["participants"]:
        conflict = time_slots.error(
            owner.all_cats[participant], period, game, exclude=row["id"]
        )
        if conflict:
            raise ActivityError(conflict)
    value = deepcopy(current(game))
    updated = next(r for r in value["plans"] if r["id"] == identifier)
    updated.update(
        kind=kind, focus=focus, period=period, revision=row["revision"] + 1, requests={}
    )
    from .climbing import problem

    if blocked := problem(updated, owner, game):
        raise ActivityError(blocked)
    for identifier in authorized:
        answer = deepcopy(row["requests"].get(identifier, {}))
        if answer.get("status") == "approved":
            answer.update(revision=updated["revision"], text=cover_description(updated))
            updated["requests"][identifier] = answer
    weather = activity_weather.adjust(updated, game)
    if weather is not None:
        updated.update(weather)
    _write(game, value)
    return updated
