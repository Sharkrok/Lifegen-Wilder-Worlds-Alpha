from contextlib import contextmanager
from copy import deepcopy
from html import escape
import random
import sys

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.services import optional_callback

KEY = "ww_parentage_covers"
LESSONS = "ww_milk_lessons"
TOPIC = "remedy:milk_drying"
STAGES = {"planned", "hidden", "exposed", "cancelled", "failed"}


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def present(cat, owner, game):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.dead
        or cat.faded
        or cat.status.is_outsider
        or current_group(cat, game.clan) is None
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return not (away is not None and away(cat))


def plans(cat):
    value = (cat.history.beginning or {}).get(KEY, {"version": 1, "plans": {}})
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or not isinstance(value.get("plans"), dict)
    ):
        raise ValueError("Saved staged-parentage plans need review.")
    for key, row in value["plans"].items():
        if (
            not isinstance(key, str)
            or not isinstance(row, dict)
            or row.get("key") != key
            or row.get("mother_id") != cat.ID
            or type(row.get("version")) is not int
            or row["version"] != 1
            or not all(
                isinstance(row.get(name), str) and row[name]
                for name in ("father_id", "caregiver_id", "world", "group")
            )
            or len({row["mother_id"], row["father_id"], row["caregiver_id"]}) != 3
            or type(row.get("onset")) is not int
            or row["onset"] < 0
            or row.get("stage") not in STAGES
            or not isinstance(row.get("findings"), dict)
            or not isinstance(row.get("kit_ids"), list)
        ):
            raise ValueError("Saved staged-parentage identities need review.")
    return value


def save(mother, plan):
    value = deepcopy(plans(mother))
    value["plans"][plan["key"]] = deepcopy(plan)
    if mother.history.beginning is None:
        mother.history.beginning = {}
    mother.history.beginning[KEY] = value


def find(mother, key):
    row = plans(mother)["plans"].get(key)
    return deepcopy(row) if row is not None else None


def lesson_book(cat):
    row = (cat.history.beginning or {}).get(LESSONS, {"version": 1, "attempts": {}})
    if (
        not isinstance(row, dict)
        or type(row.get("version")) is not int
        or row["version"] != 1
        or not isinstance(row.get("attempts"), dict)
    ):
        raise ValueError("Saved milk-herb lessons need review.")
    for moon, attempt in row["attempts"].items():
        if (
            not isinstance(moon, str)
            or not moon.isdecimal()
            or not isinstance(attempt, dict)
            or type(attempt.get("success")) is not bool
            or not all(
                isinstance(attempt.get(name), str)
                for name in ("teacher", "learner", "plan")
            )
        ):
            raise ValueError("Saved milk-herb instruction needs review.")
    return row


def knows(cat, moon):
    from wilder_worlds_core.personal_knowledge import KEY as knowledge_key

    book = (cat.history.beginning or {}).get(knowledge_key, {})
    if (
        not isinstance(book, dict)
        or type(book.get("version", 1)) is not int
        or book.get("version", 1) != 1
        or not isinstance(book.get("known", {}), dict)
    ):
        raise ValueError("Personal remedy knowledge needs review.")
    row = book.get("known", {}).get(TOPIC)
    if row is not None:
        if not isinstance(row, dict) or not isinstance(row.get("sources"), dict):
            raise ValueError("Personal milk-herb knowledge needs review.")
        learned = row.get("learned_moon")
        if row["sources"] and (
            learned is None or type(learned) is int and 0 <= learned <= moon
        ):
            return True

    legacy = (cat.history.beginning or {}).get("brook_milk_herb_knowledge", {})
    if (
        isinstance(legacy, dict)
        and legacy.get("learned") is True
        and not {"version", "schema"} & legacy.keys()
    ):
        learned = legacy.get("learned_moon")
        if learned is None or type(learned) is int and 0 <= learned <= moon:
            return True
    return str(cat.status.rank) == "medicine cat" or any(
        str(row.get("rank")) == "medicine cat" for row in cat.status.group_history
    )


def bond(first, second, *, strong=True):
    like, trust = (70, 70) if strong else (40, 60)
    return all(
        getattr(actor.relationships.get(other.ID), "like", 0) >= like
        and getattr(actor.relationships.get(other.ID), "trust", 0) >= trust
        for actor, other in ((first, second), (second, first))
    )


def helpers(first, second, owner):
    from wilder_worlds_core.affectionate_gifts import public_parents

    if bond(first, second):
        return True
    if not bond(first, second, strong=False):
        return False
    mates = second.ID in first.mate and first.ID in second.mate
    if mates:
        return True

    def ancestors(cat):
        known, pending = {cat.ID}, list(public_parents(cat))
        while pending:
            identifier = pending.pop()
            if identifier in known:
                continue
            known.add(identifier)
            parent = owner.all_cats.get(identifier)
            if parent is not None:
                pending.extend(public_parents(parent) - known)
        return known

    return bool(ancestors(first) & ancestors(second))


def secret_pair(first, second, game):
    from . import cross_clan_records as records

    if current_group(first, game.clan) != current_group(second, game.clan):
        pair = records.find(first, second)
        return bool(
            pair
            and not pair["revealed"]
            and pair["stage"] in ("secret_meetings", "secret_mates")
            and pair["since"] <= game.clan.age - 2
            and pair.get("meetings", 0) >= 2
        )
    if second.ID in first.mate and first.ID in second.mate:
        return False
    for cat, other in ((first, second), (second, first)):
        row = (
            (cat.history.beginning or {}).get("brook_affair_partners", {}).get(other.ID)
        )
        if (
            isinstance(row, dict)
            and row.get("discovered") is False
            and type(row.get("tick")) is int
            and 0 <= row["tick"] <= tick(game) - 8
        ):
            return True
        if type(row) is int and 0 <= row <= game.clan.age - 2:
            return True
    return False


def nursing(carer, owner, game, group):
    return (
        present(carer, owner, game)
        and current_group(carer, game.clan) == group
        and carer.gender == "female"
        and carer.moons >= 15
        and any(
            not kit.dead
            and not kit.faded
            and 0 <= kit.moons < 3
            and carer.ID in (kit.parent1, kit.parent2)
            and current_group(kit, game.clan) == group
            for kit in owner.all_cats.values()
        )
    )


def emit(
    owner, game, actors, kind, text, details, *, observers, public=False, linked=None
):
    from scripts.event_class import Single_Event
    from wilder_worlds_core.life_events import brook_record_life

    unique = {cat.ID: cat for cat in actors if cat is not None}
    if any(owner.all_cats.get(key) is not cat for key, cat in unique.items()):
        raise ValueError("A staged-parentage participant changed.")
    ids = [cat.ID for cat in observers]
    details = dict(details, private=not public, ww_tick=tick(game))
    brook_record_life(
        list(unique.values()),
        game.clan.age,
        game.clan.name,
        kind,
        text,
        details,
        recipients=ids,
        observers=ids,
    )
    viewer = game.clan.your_cat
    visible = (
        (current_group(viewer, game.clan) == details.get("group"))
        if public
        else viewer.ID in ids
    )
    if visible:
        links = list(unique) if linked is None else list(linked)
        if not set(links) <= set(unique):
            raise ValueError("A staged-parentage event link changed.")
        game.cur_events_list.append(Single_Event(text, ["relation", "misc"], links))


def name(cat):
    return escape(str(cat.name))


@contextmanager
def atomic(owner, game, rng):
    graph = Graph()
    graph.object(game.clan)
    graph.visit(game.cur_events_list)
    for cat in owner.all_cats.values():
        graph.object(cat)
        graph.object(cat.history)
        graph.object(getattr(cat, "inheritance", None))
        for relation in cat.relationships.values():
            graph.object(relation)
    inheritance = sys.modules.get("scripts.cat_relations.inheritance")
    if inheritance is not None and hasattr(inheritance, "Inheritance"):
        registry = inheritance.Inheritance.all_inheritances
        graph.visit(registry)
        for value in registry.values():
            graph.object(value)
    state, native_state = rng.getstate(), random.getstate()
    switches = sys.modules.get("scripts.game_structure.game.switches")
    saved = None
    if (
        switches is not None
        and hasattr(switches, "Switch")
        and hasattr(switches.Switch, "saved_clan")
    ):
        saved = switches.switch_get_value(switches.Switch.saved_clan)
    try:
        yield
    except BaseException:
        graph.restore()
        rng.setstate(state)
        random.setstate(native_state)
        if saved is not None:
            switches.switch_set_value(switches.Switch.saved_clan, saved)
        raise
