from copy import deepcopy
from math import isfinite
from .cross_clan_records import pair_key


def valid(first, second, *, romance=False):
    if first is second or str(first.ID) == str(second.ID):
        return False
    for cat in (first, second):
        beginning = cat.history.beginning
        if beginning is not None and not isinstance(beginning, dict):
            raise ValueError("Saved courtship history needs review")
        if (
            cat.dead
            or cat.faded
            or cat.status.is_outsider
            or cat.moons < (12 if romance else 6)
            or (beginning or {}).get("brook_soul_lost")
        ):
            return False
    if str(first.status.group_ID) == str(second.status.group_ID):
        return False
    return (
        not romance
        or first.is_potential_mate(second, for_love_interest=True)
        and second.is_potential_mate(first, for_love_interest=True)
    )


def can_promise(pair, first, second):

    if (
        pair["stage"] not in ("friends", "secret_meetings")
        or pair.get("trials") is not None
    ):
        return False
    if not valid(first, second, romance=True) or min(first.moons, second.moons) < 14:
        return False

    if second.ID in first.mate or first.ID in second.mate:
        return False
    for actor, other in ((first, second), (second, first)):
        relationship = actor.relationships.get(other.ID)
        if relationship is None:
            return False
        for value in (relationship.romance, relationship.trust):
            if type(value) not in (int, float) or not isfinite(value):
                raise ValueError("Saved courtship relationship needs review")
        if relationship.romance < 35 or relationship.trust < 20:
            return False
    return True


def new_acquaintance(first, second, moon):
    return dict(
        key=pair_key(first, second),
        cats=[first.ID, second.ID],
        groups=[str(first.status.group_ID), str(second.status.group_ID)],
        since=moon,
        stage="friends",
        revealed=False,
        meetings=0,
        revision=0,
        kit_ids=[],
    )


def player_bond(pair, first, second, moon):

    if pair is not None and (
        pair["stage"] not in ("friends", "secret_meetings")
        or pair.get("trials") is not None
    ):
        return pair
    if (
        second.ID not in first.mate
        or first.ID not in second.mate
        or not valid(first, second, romance=True)
    ):
        return pair
    updated = (
        deepcopy(pair) if pair is not None else new_acquaintance(first, second, moon)
    )
    updated["stage"] = "secret_mates"
    return updated


def border_partner(first, second, moon):

    from .cross_clan_records import PairError, find

    try:
        pair = player_bond(find(first, second), first, second, moon)
    except PairError:
        return False
    return (
        pair is not None
        and pair["stage"] == "secret_mates"
        and not pair["revealed"]
        and not pair.get("stay_separate")
        and set(pair["groups"])
        == {str(first.status.group_ID), str(second.status.group_ID)}
        and min(first.moons, second.moons) >= 14
        and valid(first, second, romance=True)
    )
