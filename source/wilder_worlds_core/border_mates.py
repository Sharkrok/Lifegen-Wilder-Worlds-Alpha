from .border_patrol_cast import CONTACT, adult, available
from .hearing_jurisdiction import current_group


CAPABILITY = "interwoven-fates.border-partner"
PARTNER = "partner"
FOREIGN = "foreign witness"
LOCAL = "local witness"


def _provider(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return (
        runtime.get(CAPABILITY)
        if runtime is not None and CAPABILITY in runtime.capabilities
        else _native_pair
    )


def _native_pair(first, second, _moon):
    if (
        min(first.moons, second.moons) < 14
        or second.ID not in first.mate
        or first.ID not in second.mate
        or not first.is_potential_mate(second, for_love_interest=True)
        or not second.is_potential_mate(first, for_love_interest=True)
    ):
        return False

    key = "|".join(sorted((first.ID, second.ID)))
    for cat in (first, second):
        bonds = (cat.history.beginning or {}).get("brook_cross_pairs", {})
        pair = bonds.get(key) if isinstance(bonds, dict) else None
        if pair is not None and (
            not isinstance(pair, dict)
            or pair.get("revealed") is not False
            or pair.get("stage") in ("united", "ended")
        ):
            return False
    return True


def choose(patrol, event, group, game, owner, away, draw):
    actor = patrol.patrol_leader
    world = game.clan
    provider = _provider(game)
    if actor is not world.your_cat or patrol.patrol_cats != [actor]:
        return {}
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if available(cat, group, owner, world, away) and provider(actor, cat, world.age)
    ]
    if not candidates:
        return {}
    partner = draw(candidates)
    home = current_group(actor, world)
    roles = {PARTNER: (partner,)}
    for role, clan in ((FOREIGN, group), (LOCAL, home)):
        witnesses = [
            cat
            for cat in owner.all_cats.values()
            if cat is not partner
            and cat is not actor
            and adult(cat)
            and available(cat, clan, owner, world, away)
        ]
        if witnesses:
            roles[role] = (partner, draw(witnesses))
    event._ww_border_actors = roles
    return {CONTACT: partner}


def check(patrol, group, game, owner, away):
    event = patrol.patrol_event
    actor = patrol.patrol_leader
    world = game.clan
    provider = _provider(game)
    roles = getattr(event, "_ww_border_actors", {})
    actual = event.chosen_lifegen_cats
    if (
        actor is not world.your_cat
        or patrol.patrol_cats != [actor]
        or group is None
        or len(actual) != 1
        or tuple(actual) != roles.get(PARTNER)
        or not available(actual[0], group, owner, world, away)
        or not provider(actor, actual[0], world.age)
    ):
        raise ValueError("The secret partner is no longer available at this border.")
    home = current_group(actor, world)
    event._ww_border_actors = {PARTNER: tuple(actual)}
    for role, clan in ((FOREIGN, group), (LOCAL, home)):
        cast = roles.get(role)
        if cast and available(cast[1], clan, owner, world, away) and adult(cast[1]):
            event._ww_border_actors[role] = cast
    return actual
