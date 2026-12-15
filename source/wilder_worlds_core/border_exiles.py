from copy import deepcopy

from .affectionate_gifts import public_parents
from .border_kits import ARRIVAL
from .border_patrol_cast import CONTACT, neighboring_group
from .clan_relations import FOUNDING_GROUP
from .hearing_jurisdiction import current_group, official, shunned
from .services import history_beginning, optional_callback, rank


WELCOME = "ww_welcome_border_exile"
EXILE = "exile"
ALONE = "exile alone"
FAMILY = "exile family"
ADMIT = "admit exile"
ADMIT_FAMILY = "admit exile family"


def present(cat, group, owner, away):
    return (
        owner.all_cats.get(cat.ID) is cat
        and not cat.dead
        and not getattr(cat, "faded", False)
        and not getattr(cat, "example", False)
        and cat.status.is_outsider
        and cat.status.is_near(group)
        and (away is None or not away(cat))
    )


def eligible(cat, origin, home, owner, away):
    return (
        cat.moons >= 12
        and present(cat, origin, owner, away)
        and cat.status.is_exiled(origin)
        and not cat.status.is_exiled(home)
    )


def children(cat, owner):

    return [
        kit
        for kit in owner.all_cats.values()
        if 0 <= kit.moons < 6
        and not kit.dead
        and not getattr(kit, "faded", False)
        and cat.ID in public_parents(kit)
    ]


def allowed_kit(kit, origin, home, owner, away):
    return (
        present(kit, origin, owner, away)
        and not kit.status.is_exiled(home)
        and not kit.status.is_lost(origin)
    )


def cast_roles(cat, origin, home, game, owner, away):
    world = game.clan
    dependents = [kit for kit in children(cat, owner) if kit.status.is_outsider]
    roles = {EXILE: (cat,)}
    leader = official(owner, world, home, "leader")
    admits = (
        leader is not None
        and not leader.not_working()
        and not shunned(leader, home)
        and (away is None or not away(leader))
    )
    if not dependents:
        roles[ALONE] = roles[EXILE]
        if admits:
            roles[ADMIT] = roles[ALONE]
    elif all(allowed_kit(kit, origin, home, owner, away) for kit in dependents):
        roles[FAMILY] = (cat, *dependents)
        if admits:
            roles[ADMIT_FAMILY] = roles[FAMILY]
    return roles


def choose(patrol, event, origin, game, owner, away, draw):
    home = current_group(patrol.patrol_leader, game.clan)
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if eligible(cat, origin, home, owner, away)
    ]
    if not candidates:
        return {}
    cat = draw(candidates)
    event._ww_border_actors = cast_roles(cat, origin, home, game, owner, away)
    return {CONTACT: cat}


def check(patrol, origin, game, owner, away):
    event = patrol.patrol_event
    actual = event.chosen_lifegen_cats
    home = current_group(patrol.patrol_leader, game.clan)
    if (
        origin is None
        or len(actual) != 1
        or tuple(actual) != event._ww_border_actors.get(EXILE)
        or not eligible(actual[0], origin, home, owner, away)
    ):
        raise ValueError("The exile is no longer available at this border.")
    previous = event._ww_border_actors
    current = cast_roles(actual[0], origin, home, game, owner, away)
    event._ww_border_actors = {
        role: cats for role, cats in current.items() if previous.get(role) == cats
    }
    return actual


def welcome(patrol, game, owner):

    world = game.clan
    origin = neighboring_group(patrol, world)
    home = current_group(patrol.patrol_leader, world)
    away = optional_callback(game, "native.camp.away_on_journey")
    actual = tuple(patrol.chosen_lifegen_cats)
    role = ADMIT if len(actual) == 1 else ADMIT_FAMILY
    if (
        origin is None
        or not actual
        or not eligible(actual[0], origin, home, owner, away)
        or cast_roles(actual[0], origin, home, game, owner, away).get(role) != actual
    ):
        raise ValueError(
            "The receiving Clan or the exile’s family changed before the welcome."
        )
    parent, *kits = actual
    arrival = dict(
        origin=origin,
        group=home,
        moon=world.age,
        members=[kit.ID for kit in kits],
        carer=parent.ID,
        raising=True,
    )
    previous = [
        (
            cat,
            deepcopy(vars(cat.status)),
            deepcopy(cat.history.beginning),
            owner.outside_cats.get(cat.ID),
        )
        for cat in actual
    ]
    roster = world.clan_cats.copy()
    try:
        for cat in actual:
            cat.status.add_to_group(home, age=cat.age)
            if (
                current_group(cat, world) != home
                or not parent.status.is_exiled(origin)
                or cat is not parent
                and rank(cat) not in ("newborn", "kitten")
            ):
                raise ValueError(
                    "The patrol could not bring the original cats into its Clan."
                )
            world.add_cat(cat)
            if home == FOUNDING_GROUP:
                owner.outside_cats.pop(cat.ID, None)
            else:
                owner.outside_cats[cat.ID] = cat
            if cat is not parent:
                history_beginning(cat)[ARRIVAL] = deepcopy(arrival)
    except BaseException:
        world.clan_cats[:] = roster
        for cat, status, history, outside in previous:
            vars(cat.status).clear()
            vars(cat.status).update(status)
            cat.history.beginning = history
            if outside is None:
                owner.outside_cats.pop(cat.ID, None)
            else:
                owner.outside_cats[cat.ID] = outside
        raise
    if home == FOUNDING_GROUP and rank(parent) == "medicine cat":
        world.new_medicine_cat(parent)
    return actual
