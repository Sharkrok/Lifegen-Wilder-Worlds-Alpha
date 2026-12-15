from random import choice

from .border_patrol_cast import adult, available, neighboring_group
from .hearing_jurisdiction import current_group
from .services import optional_callback, patrol_supporting_cats, rank


EVENT = "gen_bord_otherclanapp"
STORY = "fst_bord_risingclanref_neutral_lorelocked1"
ALLIED_STORY = "fst_bord_risingclanref_allies_lorelocked1"
STORIES = {STORY, ALLIED_STORY}
PEER = "r_c:0"
ESCORT = "r_c:1"
FRIEND = "r_c:2"


def authored(event):
    constraints = getattr(event, "lifegen_cat_constraints", None) or {}
    return (
        getattr(event, "patrol_id", None) in STORIES | {EVENT}
        and constraints.get(PEER, {}).get("ww_border_apprentice") is True
    )


def apprentice_neighbor(patrol, world):
    neighbor = neighboring_group(patrol, world)
    if neighbor is None or not patrol.patrol_apprentices:
        return None
    apprentice = patrol.patrol_apprentices[0]
    if (
        apprentice not in patrol.patrol_cats
        or rank(apprentice) != "apprentice"
        or current_group(apprentice, world)
        != current_group(patrol.patrol_leader, world)
    ):
        return None
    return neighbor


def friends(first, second):
    return all(
        str(getattr(cat.relationships.get(other.ID), "like_tier", None))
        in ("enjoys", "cherishes")
        for cat, other in ((first, second), (second, first))
    )


def choose_cast(patrol, event, game, owner):
    world = game.clan
    group = apprentice_neighbor(patrol, world)
    if group is None:
        return {}
    away = optional_callback(game, "native.camp.away_on_journey")
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if available(cat, group, owner, world, away)
    ]
    apprentices = [
        cat for cat in candidates if rank(cat) == "apprentice" and cat.moons >= 6
    ]
    adults = [cat for cat in candidates if adult(cat)]
    if not apprentices or not adults:
        return {}
    peer = choice(apprentices)
    escort = next(
        (cat for cat in adults if cat.ID == peer.mentor and peer.ID in cat.apprentice),
        None,
    )
    if escort is None:
        escort = choice(adults)
    cast = {PEER: peer, ESCORT: escort}
    if event.patrol_id == EVENT and patrol.random_cat is not None:
        known = [cat for cat in [peer, *adults] if friends(patrol.random_cat, cat)]
        if known:
            cast[FRIEND] = choice(known)
    event._ww_location_actors = cast
    return cast


def check(patrol, game, owner):
    event = patrol.patrol_event
    group = apprentice_neighbor(patrol, game.clan)
    cast = getattr(event, "_ww_location_actors", {})
    expected = patrol_supporting_cats(cast)
    actual = event.chosen_lifegen_cats
    away = optional_callback(game, "native.camp.away_on_journey")
    if (
        group is None
        or not {PEER, ESCORT} <= cast.keys()
        or len(expected) != len(actual)
        or any(a is not b for a, b in zip(expected, actual))
        or any(not available(cat, group, owner, game.clan, away) for cat in expected)
        or rank(cast[PEER]) != "apprentice"
        or cast[PEER].moons < 6
        or not adult(cast[ESCORT])
    ):
        raise ValueError("The cats at this border are no longer available.")


def permits(patrol, outcome):
    if not authored(patrol.patrol_event) or FRIEND not in outcome.text:
        return True
    friend = patrol.patrol_event._ww_location_actors.get(FRIEND)
    return (
        friend is not None
        and patrol.random_cat is not None
        and friends(patrol.random_cat, friend)
    )


def outcome_cast(outcome, cats):
    if FRIEND not in outcome.text:
        return cats[:2]
    return cats
