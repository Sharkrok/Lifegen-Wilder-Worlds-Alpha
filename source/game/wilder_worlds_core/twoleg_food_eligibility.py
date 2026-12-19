from functools import wraps
from html import unescape
import random
import re

EVENT = "multi_misc_any_scandalous1"
PERMIT = "_ww_twoleg_food_permit"
GOALS = frozenset(("kittypet", "become_kittypet", "twolegplace"))
WISE = frozenset(("wise", "careful", "responsible", "thoughtful", "cautious", "calm"))
CARELESS = frozenset(
    ("oblivious", "careless", "reckless", "foolish", "impulsive", "childish")
)


def strong_intent(cat, moon):
    beginning = cat.history.beginning
    if not isinstance(beginning, dict):
        return False
    intent = beginning.get("brook_player_intent", {})
    if isinstance(intent, dict):
        if any(
            field in intent and (type(intent[field]) is not int or intent[field] != 1)
            for field in ("schema", "version")
        ):
            return False
        if intent.get("active") is False or intent.get("status") in (
            "cancelled",
            "abandoned",
            "ended",
        ):
            return False
        if intent.get("confirmed") is True:
            when = intent.get("moon", moon)
            goal = intent.get("goal", intent.get("kind", intent.get("destination", "")))
            return (
                type(when) is int and 0 <= when <= moon and str(goal).lower() in GOALS
            )
    rows = beginning.get("brook_life_events", ())
    if not isinstance(rows, (list, tuple)):
        return False
    for row in reversed(rows):
        if (
            not isinstance(row, dict)
            or type(row.get("moon")) is not int
            or not 0 <= moon - row["moon"] <= 3
        ):
            continue
        identifiers = row.get("involved")
        if identifiers is not None and (
            not isinstance(identifiers, list) or cat.ID not in identifiers
        ):
            continue
        names = {str(cat.name)}
        for participant in (
            row.get("participants", ())
            if isinstance(row.get("participants", ()), (list, tuple))
            else ()
        ):
            if (
                isinstance(participant, dict)
                and participant.get("id") == cat.ID
                and isinstance(participant.get("name"), str)
            ):
                names.add(participant["name"])

        subject = "(?:" + "|".join(re.escape(name) for name in sorted(names)) + ")"
        if re.search(
            "^"
            + subject
            + r" (?:seriously considers? becoming|plans? to become|decides? to become|intends? to become) (?:a )?kittypet(?:[.!]|$)",
            unescape(str(row.get("text", ""))),
            re.I,
        ):
            return True
    return False


def chance(cat, moon):
    if strong_intent(cat, moon):
        return 0.8
    trait = str(cat.personality.trait).lower()
    if trait in WISE or cat.experience >= 200:
        return 0.0
    if trait in CARELESS:
        return 0.8
    if "apprentice" in str(cat.status.rank):
        return 0.7
    return 0.15


def stamp(cat, game):
    from .twoleg_food import tick

    return (
        id(game.clan),
        id(cat),
        str(cat.status.group_ID),
        tick(game),
        str(cat.personality.trait),
        cat.experience,
        chance(cat, game.clan.age),
    )


def accept(event, cat, game):
    current = stamp(cat, game)
    permit = getattr(event, PERMIT, None)
    if event is not None and hasattr(event, PERMIT):
        delattr(event, PERMIT)
    return current[-1] > 0 and (permit == current or random.random() < current[-1])


def filter_events(native, game):
    @wraps(native)
    def filtered(
        possible_events,
        main_cat,
        random_cat,
        other_clan,
        sub_types=None,
        allowed_events=None,
        excluded_events=None,
        ignore_subtyping=False,
        reduction_avoidance_chance=1,
        **kwargs,
    ):
        excluded = excluded_events
        while True:
            event, actor = native(
                possible_events,
                main_cat,
                random_cat,
                other_clan,
                sub_types,
                allowed_events,
                excluded,
                ignore_subtyping,
                reduction_avoidance_chance,
                **kwargs,
            )
            if event is None or event.event_id != EVENT:
                return event, actor
            if hasattr(event, PERMIT):
                delattr(event, PERMIT)
            current = stamp(main_cat, game)
            if current[-1] > 0 and random.random() < current[-1]:
                setattr(event, PERMIT, current)
                return event, actor
            if excluded and event.event_id in excluded:
                return None, random_cat
            excluded = [*(excluded or ()), event.event_id]

    return filtered
