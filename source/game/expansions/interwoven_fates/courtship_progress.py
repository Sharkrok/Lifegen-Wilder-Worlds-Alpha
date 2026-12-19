from copy import deepcopy
from math import isfinite
from . import courtship, cross_clan_records as records
from .joining_trials import _draw
from .courtship_scenes import (
    MEETINGS,
    ENCOUNTERS,
    MEETING_EFFECTS,
    ENCOUNTER_EFFECTS,
    GATHERING_ENCOUNTER,
)
from .courtship_scenes import admitted, wording

FIRST_ENCOUNTER_CHANCE = 0.06


def _moon(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid courtship moon")
    return value


def _flags(*values):
    if any(type(value) is not bool for value in values):
        raise ValueError("Unsupported courtship permission")


def _opinions(values):
    if not isinstance(values, (list, tuple)) or len(values) != 2:
        raise ValueError("Courtship requires two directed opinions")
    for row in values:
        if not isinstance(row, dict) or set(row) != {
            "like",
            "trust",
            "comfort",
            "romance",
        }:
            raise ValueError("Unsupported courtship opinion fields")
        if any(
            type(value) not in (int, float)
            or not isfinite(value)
            or not -100 <= value <= 100
            for value in row.values()
        ):
            raise ValueError("Unsupported courtship opinion")


def _pair(pair, first, second, moon):
    _moon(moon)
    records.validate(pair, first, second)
    for key in ("since", "processed_moon", "last_meeting_moon"):
        if key in pair and (type(pair[key]) is not int or not 0 <= pair[key] <= moon):
            raise ValueError("Saved courtship date needs review")
    meetings = pair.get("meetings", 0)
    if type(meetings) is not int or meetings < 0:
        raise ValueError("Saved courtship count needs review")


def meeting_chance(pair, opinions, moon, *, available, at_war):
    _moon(moon)
    _opinions(opinions)
    _flags(at_war)
    if not isinstance(available, (list, tuple)) or len(available) != 2:
        raise ValueError("Courtship requires both availability decisions")
    _flags(*available)
    if not all(available):
        return 0.0
    if not all(
        (row["like"] >= 15 and row["trust"] >= 10)
        or (row["romance"] >= 20 and row["trust"] >= 0)
        for row in opinions
    ):
        return 0.0
    previous = pair.get("last_meeting_moon")
    if previous is not None and (
        type(previous) is not int or not 0 <= previous <= moon
    ):
        raise ValueError("Saved meeting date needs review")
    chance = 0.12
    if previous is not None and moon - previous < 2:
        chance *= 0.25
    if at_war:
        chance *= 0.25
    return chance


def _permission(first, second, allow_affair):
    _flags(allow_affair)
    return (
        second.ID in first.mate
        and first.ID in second.mate
        or not any(
            identifier != other.ID
            for cat, other in ((first, second), (second, first))
            for identifier in cat.mate
        )
        or allow_affair
    )


def encounter_opportunity(beginning, moon, rng):

    _moon(moon)
    if beginning is not None and not isinstance(beginning, dict):
        raise ValueError("Unsupported encounter history")
    old = (beginning or {}).get("brook_cross_encounter_checked_moon")
    if "brook_cross_encounter_checked_moon" in (beginning or {}) and old is None:
        raise ValueError("Saved encounter date is empty")
    if old is not None and (type(old) is not int or not 0 <= old <= moon):
        raise ValueError("Saved encounter date needs review")
    if old == moon:
        return dict(status="already_checked", opportunity=False)
    updated = deepcopy(beginning) if beginning is not None else {}
    updated["brook_cross_encounter_checked_moon"] = moon
    return dict(
        status="checked",
        opportunity=_draw(rng) < FIRST_ENCOUNTER_CHANCE,
        beginning=updated,
    )


def _affection_gains(rng, affection):
    if not affection:
        return (0, 0)
    values = tuple(rng.randint(15, 25) for _ in range(2))
    if any(type(value) is not int or not 15 <= value <= 25 for value in values):
        raise ValueError("Invalid courtship affection draw")
    return tuple(value * 3 for value in values)


def _boost(opinions, effects, romance):

    result = [deepcopy(row) for row in opinions]
    for row, attraction in zip(result, romance):
        for name, delta, baseline in zip(
            ("like", "trust", "comfort"), effects, (18, 12, 12)
        ):
            gain = max(baseline, delta * 3) if delta > 0 else delta
            row[name] = min(100, row[name] + gain)
        if attraction:
            row["romance"] = min(100, row["romance"] + attraction)
    return result


def meeting(
    pair,
    first,
    second,
    opinions,
    moon,
    *,
    available,
    at_war,
    allow_affair,
    rng,
    environment=None,
):

    _pair(pair, first, second, moon)
    _opinions(opinions)
    _flags(at_war, allow_affair)
    if pair.get("processed_moon") == moon:
        return dict(status="already_processed")
    contexts = admitted(
        MEETINGS,
        environment,
        familiar=pair.get("last_meeting_moon") is not None
        or pair.get("meetings", 0) > 0,
    )
    updated = deepcopy(pair)
    updated["processed_moon"] = moon
    if first.dead or second.dead:
        updated["stage"] = "ended"
        return dict(status="ended", pair=updated)
    if not courtship.valid(first, second):
        return dict(status="unavailable", pair=updated)
    chance = meeting_chance(pair, opinions, moon, available=available, at_war=at_war)

    if _draw(rng) >= chance:
        return dict(status="no_meeting", pair=updated)
    affection = (
        _permission(first, second, allow_affair)
        and courtship.valid(first, second, romance=True)
        and _draw(rng)
        < (
            0.12
            if first.gender == second.gender and pair["stage"] == "friends"
            else 0.35
        )
    )
    romance = _affection_gains(rng, affection)
    updated["last_meeting_moon"] = moon
    updated["meetings"] = updated.get("meetings", 0) + 1
    choices = [
        value for value in contexts if value != updated.get("last_meeting_context")
    ]
    context = rng.choice(choices)
    if context not in choices:
        raise ValueError("Invalid courtship scene draw")
    changes = _boost(opinions, MEETING_EFFECTS[context], romance)
    if updated["stage"] == "friends" and all(row["romance"] >= 20 for row in changes):
        updated["stage"] = "secret_meetings"
    updated["last_meeting_context"] = context
    secret = updated["stage"] != "friends" and not updated["revealed"]
    return dict(
        status="meeting",
        pair=updated,
        opinions=changes,
        affection=affection,
        scene=context,
        context=wording(context),
        secret=secret,
        discovery_required=secret,
    )


def promise_decision(pair, first, second, opinions, *, allow_affair, rng):

    _opinions(opinions)
    _flags(allow_affair)
    if (
        not _permission(first, second, allow_affair)
        or pair["stage"] == "secret_mates"
        or min(first.moons, second.moons) < 14
        or not all(
            row["romance"] >= 55 and row["like"] >= 35 and row["trust"] >= 25
            for row in opinions
        )
    ):
        return False
    selected = _draw(rng) < 0.30
    return selected and courtship.valid(first, second, romance=True)


def encounter_interest(first, second, opinions):

    _opinions(opinions)
    if any(row["like"] < 0 or row["trust"] < 0 for row in opinions):
        return False
    personalities = [getattr(cat, "personality", None) for cat in (first, second)]
    similar = all(personalities) and personalities[0].trait == personalities[1].trait
    sociable = all(getattr(value, "sociability", 0) >= 10 for value in personalities)
    familiar = all(row["like"] >= 10 for row in opinions)
    return bool(similar or sociable or familiar)


def encounter(
    first,
    second,
    opinions,
    moon,
    *,
    at_war,
    allow_affair,
    rng,
    attended_gathering=False,
    environment=None,
):

    _moon(moon)
    _flags(at_war, allow_affair, attended_gathering)
    contexts = admitted(
        ENCOUNTERS
        if attended_gathering and not at_war
        else tuple(value for value in ENCOUNTERS if value != GATHERING_ENCOUNTER),
        environment,
    )
    if not courtship.valid(first, second) or not encounter_interest(
        first, second, opinions
    ):
        return dict(status="ineligible")
    affection = (
        _permission(first, second, allow_affair)
        and courtship.valid(first, second, romance=True)
        and _draw(rng) < (0.12 if first.gender == second.gender else 0.35)
    )
    romance = _affection_gains(rng, affection)
    context = rng.choice(contexts)
    if context not in contexts:
        raise ValueError("Invalid first-encounter scene draw")
    changes = _boost(opinions, ENCOUNTER_EFFECTS[context], romance)
    pair = courtship.new_acquaintance(first, second, moon)
    pair["last_meeting_moon"] = moon
    return dict(
        status="encounter",
        pair=pair,
        opinions=changes,
        affection=affection,
        scene=context,
        context=wording(context),
    )
