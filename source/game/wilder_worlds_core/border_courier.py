from random import choice

from .border_greeting import clan_pair
from .border_patrol_cast import adult, available
from .hearing_jurisdiction import official
from .services import optional_callback, rank


EVENT = "lifegen_app8"
MENTOR = "r_c:0"
LEADER = "r_c:1"
RECIPIENT = "r_c:2"


def authored(event):
    constraints = getattr(event, "lifegen_cat_constraints", None) or {}
    return (
        getattr(event, "patrol_id", None) == EVENT
        and constraints.get(RECIPIENT, {}).get("ww_border_courier") is True
    )


def local_cast(patrol, game, owner, home, away):
    world = game.clan
    player = world.your_cat
    if (
        patrol.patrol_leader is not player
        or patrol.patrol_cats != [player]
        or rank(player) != "apprentice"
        or not available(player, home, owner, world, away)
    ):
        return None
    mentor = owner.all_cats.get(player.mentor)
    leader = official(owner, world, home, "leader")
    if (
        not available(mentor, home, owner, world, away)
        or not adult(mentor)
        or player.ID not in mentor.apprentice
        or not available(leader, home, owner, world, away)
    ):
        return None
    return mentor, leader


def choose_cast(patrol, event, game, owner):
    event._ww_courier_cast = ()
    if (pair := clan_pair(patrol, game, game.clan.your_cat)) is None:
        return {}
    home, neighbor = pair
    away = optional_callback(game, "native.camp.away_on_journey")
    local = local_cast(patrol, game, owner, home, away)
    if local is None:
        return {}
    recipients = [
        cat
        for cat in owner.all_cats.values()
        if available(cat, neighbor, owner, game.clan, away) and adult(cat)
    ]
    if not recipients:
        return {}
    event._ww_courier_cast = (*local, choice(recipients))
    return dict(zip((MENTOR, LEADER, RECIPIENT), event._ww_courier_cast))


def check(patrol, game, owner, path):
    event = patrol.patrol_event
    actual = event.chosen_lifegen_cats
    expected = event._ww_courier_cast
    if (
        len(actual) != 3
        or len(expected) != 3
        or any(a is not b for a, b in zip(actual, expected))
    ):
        raise ValueError("The courier outing cast has changed.")
    if path == "decline":
        return actual[:2]
    pair = clan_pair(patrol, game, game.clan.your_cat)
    away = optional_callback(game, "native.camp.away_on_journey")
    if (
        pair is not None
        and (local := local_cast(patrol, game, owner, pair[0], away)) is not None
    ):
        mentor, leader, recipient = actual
        if (
            local[0] is mentor
            and local[1] is leader
            and available(recipient, pair[1], owner, game.clan, away)
            and adult(recipient)
        ):
            return actual
    raise ValueError("A cat needed for the message delivery is no longer available.")
