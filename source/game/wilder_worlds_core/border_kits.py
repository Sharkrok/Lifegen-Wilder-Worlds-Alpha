from copy import deepcopy

from .affectionate_gifts import public_parents
from .border_patrol_cast import adult, available, neighboring_group
from .clan_relations import FOUNDING_GROUP
from .hearing_jurisdiction import current_group
from .services import history_beginning, optional_callback, patrol_supporting_cats, rank


TRANSFER = "ww_transfer_border_kits"
ARRIVAL = "ww_border_kit_arrival"
ALIASES = ("r_c:0", "r_c:1", "r_c:2")


def available_kit(cat, group, owner, world, away):
    return (
        cat is not None
        and cat.ID in world.clan_cats
        and 2 <= cat.moons < 6
        and rank(cat) == "kitten"
        and available(cat, group, owner, world, away)
    )


def choose(group, owner, world, away, draw):
    kits, guards = [], []
    registered = set(world.clan_cats)
    for cat in owner.all_cats.values():
        if available(cat, group, owner, world, away):
            if cat.ID in registered and 2 <= cat.moons < 6 and rank(cat) == "kitten":
                kits.append(cat)
            elif adult(cat):
                guards.append(cat)
    if len(kits) < 2 or not guards:
        return {}
    first = draw(kits)
    first_parents = public_parents(first)
    companions = [cat for cat in kits if cat is not first]
    siblings = [cat for cat in companions if first_parents & public_parents(cat)]
    second = draw(siblings or companions)
    second_parents = public_parents(second)
    shared = [cat for cat in guards if cat.ID in first_parents & second_parents]
    family = [cat for cat in guards if cat.ID in first_parents | second_parents]
    return dict(
        zip(ALIASES, (first, second, draw(shared or family or guards)), strict=True)
    )


def checked(patrol, game, owner):
    world = game.clan
    group = neighboring_group(patrol, world)
    actual = patrol.patrol_event.chosen_lifegen_cats
    expected = patrol_supporting_cats(patrol.patrol_event._ww_location_actors)
    away = optional_callback(game, "native.camp.away_on_journey")
    if (
        group is None
        or len(actual) != 3
        or len(expected) != 3
        or any(a is not b for a, b in zip(actual, expected))
        or actual[0] is actual[1]
        or not all(available_kit(cat, group, owner, world, away) for cat in actual[:2])
        or not available(actual[2], group, owner, world, away)
        or not adult(actual[2])
    ):
        raise ValueError("The kits or their escort are no longer at this border.")
    return actual


def transfer(patrol, game, owner):

    world = game.clan
    first, second, _ = checked(patrol, game, owner)
    kits = (first, second)
    destination = current_group(patrol.patrol_leader, world)
    origin = str(first.status.group_ID)

    arrival = dict(
        origin=origin,
        group=destination,
        moon=world.age,
        members=[kit.ID for kit in kits],
        carer=patrol.patrol_leader.ID,
    )
    previous = [
        (
            kit,
            deepcopy(vars(kit.status)),
            deepcopy(kit.history.beginning),
            owner.outside_cats.get(kit.ID),
        )
        for kit in kits
    ]
    try:
        for kit in kits:
            kit.status.add_to_group(destination, age=kit.age)
            if current_group(kit, world) != destination or rank(kit) != "kitten":
                raise ValueError("The patrol could not bring both kits to its Clan.")
            if destination == FOUNDING_GROUP:
                owner.outside_cats.pop(kit.ID, None)
            else:
                owner.outside_cats[kit.ID] = kit
            history_beginning(kit)[ARRIVAL] = deepcopy(arrival)
    except BaseException:
        for kit, status, history, outside in previous:
            vars(kit.status).clear()
            vars(kit.status).update(status)
            kit.history.beginning = history
            if outside is None:
                owner.outside_cats.pop(kit.ID, None)
            else:
                owner.outside_cats[kit.ID] = outside
        raise
    return kits
