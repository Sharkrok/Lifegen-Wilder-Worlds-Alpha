from contextlib import contextmanager
from html import escape, unescape
import random

from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .leadership_journey import savepoint
from .life_events import brook_record_life
from .sneaking import present
from .twoleg_food import tick
from . import origin_departures as departures

EVENT = "gen_death_curious_any1"
EVENTS = departures.EVENTS
KEY = "ww_origin_search"
MAX_WEEKS = 96


def read(cat, game):
    row = (cat.history.beginning or {}).get(KEY) if cat is not None else None
    if row is None:
        return None
    keys = {
        "schema",
        "group",
        "started",
        "due",
        "stage",
        "finished",
        "searches",
        "family",
    }
    now = tick(game)
    if isinstance(row, dict) and row.get("schema") == 2:
        keys.add("departure")
    if (
        not isinstance(row, dict)
        or set(row) != keys
        or type(row["schema"]) is not int
        or row["schema"] not in (1, 2)
        or row["group"] not in groups(game.clan)
        or any(type(row[k]) is not int for k in ("started", "due"))
        or not 0 <= row["started"] <= now
        or not row["started"] < row["due"] <= row["started"] + MAX_WEEKS
        or row["stage"] not in ("lost", "returned", "died", "cancelled")
        or (row["stage"] == "lost") != (row["finished"] is None)
        or row["finished"] is not None
        and (
            type(row["finished"]) is not int
            or not row["started"] <= row["finished"] <= now
        )
        or not isinstance(row["family"], list)
        or len(row["family"]) != len(set(row["family"]))
        or any(not isinstance(i, str) or not i for i in row["family"])
        or not isinstance(row["searches"], list)
    ):
        raise ValueError("The saved origin-search journey needs review")
    if row["schema"] == 2:
        source = row["departure"]
        if (
            not departures.valid(source)
            or source["actor"] != cat.ID
            or source["world"] != str(game.clan.name)
            or source["group"] != row["group"]
            or source["tick"] != row["started"]
            or source["short"]
            and row["stage"] == "lost"
        ):
            raise ValueError(
                "The saved origin-search departure needs review; its original record has been preserved."
            )
    previous = row["started"] - 1
    for search in row["searches"]:
        if (
            not isinstance(search, dict)
            or set(search) != {"tick", "success"}
            or type(search["tick"]) is not int
            or not previous < search["tick"] <= now
            or type(search["success"]) is not bool
        ):
            raise ValueError("The saved origin-search attempts need review")
        previous = search["tick"]
    return row


def active(cat, game):
    row = read(cat, game)
    return row is not None and row["stage"] == "lost" and not cat.dead


@contextmanager
def changing(owner, game, rng):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    native_stream = random.getstate()
    saved = switch_get_value(Switch.saved_clan)
    outside = dict(owner.outside_cats)
    try:
        with savepoint(owner, game, rng):
            yield
            switch_set_value(Switch.saved_clan, False)
    except BaseException:
        owner.outside_cats.clear()
        owner.outside_cats.update(outside)
        random.setstate(native_stream)
        switch_set_value(Switch.saved_clan, saved)
        raise


def _event(game, text, cats, *, types="misc", announcement=None):
    from scripts.event_class import Single_Event

    row = read(cats[0], game)
    group = row["group"]
    if announcement is not None:
        from . import neighbor_life

        world = neighbor_life.read(game.clan)
        neighbor_life._event(
            world,
            tick(game),
            "origin_return" if row["stage"] == "returned" else "origin_departure",
            [group],
            cats,
            unescape(announcement),
            public=True,
        )
        neighbor_life.write(game.clan, world)
    viewer = game.clan.your_cat
    from scripts.cat.cats import Cat
    from .recovery_moments import present as present_in_camp

    if viewer in cats or (
        current_group(viewer, game.clan) == group and present_in_camp(viewer, Cat, game)
    ):
        game.cur_events_list.append(Single_Event(text, types, [cat.ID for cat in cats]))


def allowed(event, cat, owner, game):
    if event.event_id not in EVENTS:
        return True
    from .origin_choices import read as choice

    return (
        departures.reviewed(event)
        and present(cat, owner, game)
        and not cat.not_working()
        and read(cat, game) is None
        and choice(cat) is None
    )


def start(cat, event, owner, game, rng, *, decision=None):

    from .origin_choices import authorized

    if (
        event not in EVENTS
        or read(cat, game) is not None
        or not present(cat, owner, game)
        or cat.not_working()
    ):
        raise ValueError("This cat cannot begin an origin-search journey now.")
    if cat is game.clan.your_cat and not authorized(cat, decision, game):
        raise ValueError("The player must choose whether to begin this journey.")
    group = current_group(cat, game.clan)
    now = tick(game)
    short = (
        event == departures.LEADER
        or cat is not game.clan.your_cat
        and rng.random() < 0.25
    )
    source = departures.prepare(
        cat, event, owner, game, rng, short=short, decision=decision
    )
    row = dict(
        schema=2,
        group=group,
        started=now,
        due=now + (1 if source["short"] else rng.randint(1, MAX_WEEKS)),
        stage="returned" if source["short"] else "lost",
        finished=now if source["short"] else None,
        searches=[],
        family=[],
        departure=source,
    )
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = row
    if source["short"]:
        text = departures.short_text(cat, source)
        brook_record_life(
            [cat],
            now // 4,
            groups(game.clan)[group].name,
            "Origin-search return",
            text,
            dict(ww_tick=now, home_group=group, departure=source),
            key=f"origin_return|{now}|{cat.ID}",
            recipients=[cat.ID],
            observers=[cat.ID],
        )
        _event(
            game,
            escape(text),
            [cat],
            types=["misc", "health"] if source["incident"] else "misc",
        )
        return row
    from scripts.cat.enums import CatSocial, CatThought

    cat.status.become_lost(new_social_status=CatSocial.LONER)
    cat.in_camp = False
    for identifier in list(cat.apprentice):
        pupil = owner.all_cats.get(identifier)
        if pupil is not None:
            pupil.update_mentor()
    cat.update_mentor()
    cat.get_new_thought(CatThought.ON_LOST)
    public = f"{escape(str(cat.name))} has not returned to camp. No one yet knows where they have gone."
    private = f"{escape(str(cat.name))} left the Clan to search for their origins and has not returned."
    brook_record_life(
        [cat],
        now // 4,
        groups(game.clan)[group].name,
        "Origin-search departure",
        private,
        dict(ww_tick=now, home_group=group, departure=source),
        key=f"origin_departure|{now}|{cat.ID}",
        recipients=[cat.ID],
        observers=[cat.ID],
    )
    _event(game, public, [cat], announcement=public)
    return row


def execute(event, game, owner, native, *args, rng=random, **kwargs):
    if event.event_id not in EVENTS:
        return native(*args, **kwargs)
    cat = event.main_cat
    residence = kwargs.get("injury_residence")
    if (
        not allowed(event, cat, owner, game)
        or residence is not None
        and not residence.present(cat)
    ):
        return None
    if cat is game.clan.your_cat:
        from .origin_choices import offer

        offer(cat, event.event_id, owner, game)
        return None
    with changing(owner, game, rng):
        start(cat, event.event_id, owner, game, rng)
    return None


def _outside_relative(cat, group, owner):
    return (
        cat is not None
        and owner.all_cats.get(cat.ID) is cat
        and not cat.dead
        and not cat.faded
        and cat.status.is_outsider
        and not cat.status.is_exiled(group)
    )


def family(subject, owner, game, rng):

    if rng.random() >= 0.35:
        return [], []
    group = read(subject, game)["group"]
    possible = {}
    for field in ("parent1", "parent2"):
        identifier = getattr(subject, field)
        parent = owner.all_cats.get(identifier)
        if (
            _outside_relative(parent, group, owner)
            and current_group(parent, game.clan) is None
        ):
            possible[field] = parent

    plans = list(possible)
    if len(possible) == 2:
        plans.append("both")
    parent_ids = {
        value for value in (subject.parent1, subject.parent2) if value is not None
    }
    known = [
        cat
        for cat in owner.all_cats.values()
        if cat is not subject
        and cat.ID not in parent_ids
        and _outside_relative(cat, group, owner)
        and current_group(cat, game.clan) is None
        and parent_ids.intersection((cat.parent1, cat.parent2))
    ]
    if known:
        plans.append("siblings")
    if not plans:
        return [], []
    plan = rng.choice(plans)
    joining, labels = [], []
    fields = (
        list(possible)
        if plan == "both"
        else [plan]
        if plan in ("parent1", "parent2")
        else []
    )
    for field in fields:
        parent = possible[field]
        if parent not in joining:
            joining.append(parent)
            gender = str(parent.genderalign).lower()
            labels.append(
                "mother"
                if gender.endswith("female")
                else "father"
                if gender.endswith("male")
                else "parent"
            )
    if plan == "siblings":
        siblings = rng.sample(known, min(len(known), 2))
        joining.extend(siblings)
        labels.extend(["sibling"] * len(siblings))
    return joining, labels


def _join(cat, group, owner, game):
    if cat.status.is_former_clancat:
        cat.status.add_to_group(group, age=cat.age)
    else:
        from scripts.cat.enums import CatStanding

        cat.status._modify_group(
            new_rank=cat.status.get_rank_from_age(cat.age, disable_random=True),
            standing_with_past_group=CatStanding.KNOWN,
            new_group_ID=group,
        )
    cat.name.status = cat.status.rank
    home = groups(game.clan)[group]
    cat.clan = str(getattr(home, "displayname", None) or home.name)
    game.clan.add_cat(cat)
    if group == "1":
        game.clan.add_to_clan(cat)
        owner.outside_cats.pop(cat.ID, None)
    else:
        owner.outside_cats[cat.ID] = cat
    cat.create_relationships_new_cat()
    cat.update_mentor()
    cat.in_camp = True


def dependents(subject, relatives, labels, group, owner):

    people, roles = list(relatives), list(labels)
    seen = {subject.ID, *(cat.ID for cat in people)}
    pending = [subject, *people]
    for parent in pending:
        for identifier in parent.get_children():
            child = owner.all_cats.get(identifier)
            if (
                child is None
                or child.ID in seen
                or not _outside_relative(child, group, owner)
                or child.moons >= 12
                or not (
                    child.status.group_ID == parent.status.group_ID
                    or child.status.is_lost(group)
                )
            ):
                continue
            seen.add(child.ID)
            people.append(child)
            pending.append(child)
            roles.append(
                "kit"
                if parent is subject
                else "sibling"
                if parent.ID in (subject.parent1, subject.parent2)
                else "young relative"
            )
    return people, roles


def finish(cat, game, owner, *, searched=False, rng=random):
    if not active(cat, game):
        return False
    original = read(cat, game)
    if not cat.status.is_lost(original["group"]):
        return False
    from .transfer_transaction import moving

    with moving(game, owner, rng=rng), changing(owner, game, rng):
        row = read(cat, game)
        group = row["group"]
        now = tick(game)
        relatives, labels = family(cat, owner, game, rng)
        relatives, labels = dependents(cat, relatives, labels, row["group"], owner)
        for person in (cat, *relatives):
            _join(person, group, owner, game)
        name = escape(str(cat.name))
        text = (
            f"A search patrol finds {name}, who returns to the Clan."
            if searched
            else f"{name} returns to the Clan after a long absence."
        )
        if now - row["started"] < 4 and not searched:
            text = f"{name} returns to the Clan after searching beyond the territory."
        if cat.injuries or cat.illnesses:
            text += " They still need care and return to the medicine den."
        else:
            text += " They are travel-worn, but glad to be home."
        before = (cat.personality.trait, cat.personality.get_facet_string())
        if rng.random() < 0.35:
            cat.personality.facet_wobble(facet_max=4)
        after = (cat.personality.trait, cat.personality.get_facet_string())
        if after != before:
            text += " Their time away has changed their outlook."
        if relatives:
            named = [
                f"{escape(str(person.name))}, their {label}"
                for person, label in zip(relatives, labels)
            ]
            listed = (
                named[0]
                if len(named) == 1
                else "; ".join(named[:-1]) + "; and " + named[-1]
            )
            text += f" They return with family: {listed}. These family members will make their home in the Clan."
            for person in relatives:
                for first, second in ((cat, person), (person, cat)):
                    relation = first.create_one_relationship(second)
                    for field, amount in (("like", 20), ("trust", 10), ("comfort", 15)):
                        setattr(relation, field, getattr(relation, field) + amount)
                    relation.log.append(text)
        row.update(stage="returned", finished=now, family=[c.ID for c in relatives])
        from .family_reunions import capture as remember_family_introduction

        remember_family_introduction(cat, relatives, labels, owner, game)
        participants = [cat, *relatives]
        brook_record_life(
            participants,
            now // 4,
            groups(game.clan)[group].name,
            "Origin-search return",
            text,
            dict(
                ww_tick=now,
                home_group=group,
                departure_tick=row["started"],
                searched=searched,
                family_ids=row["family"],
                family_roles=labels,
                personality_before=before,
                personality_after=after,
            ),
            key=f"origin_return|{row['started']}|{cat.ID}",
            recipients=[c.ID for c in participants],
            observers=[c.ID for c in participants],
        )
        summary = f"{name} has returned to the Clan."
        if relatives:
            summary += (
                " They brought family home: "
                + "; ".join(
                    f"{escape(str(person.name))}, their {label}"
                    for person, label in zip(relatives, labels)
                )
                + "."
            )
        _event(game, text, participants, announcement=summary)
    return True


def search(cat, group, success, game, owner, *, rng=random):
    if not active(cat, game) or read(cat, game)["group"] != group:
        return False
    now = tick(game)
    row = read(cat, game)
    if row["searches"] and row["searches"][-1]["tick"] == now:
        return True
    with changing(owner, game, rng):
        row["searches"].append(dict(tick=now, success=success))
        if success:
            finish(cat, game, owner, searched=True, rng=rng)
        else:
            _event(
                game,
                f"The search patrol has not found {escape(str(cat.name))}. They remain missing.",
                [cat],
            )
    return True


def advance(game, owner, *, rng=random):
    for cat in list(owner.all_cats.values()):
        row = read(cat, game)
        if row is None or row["stage"] != "lost":
            continue
        now = tick(game)
        if cat.dead or not cat.status.is_lost(row["group"]):
            with changing(owner, game, rng):
                row.update(stage="died" if cat.dead else "cancelled", finished=now)
        elif now >= row["due"]:
            finish(cat, game, owner, rng=rng)
    from .parent_encounters import advance as family_meetings

    family_meetings(game, owner, rng)
