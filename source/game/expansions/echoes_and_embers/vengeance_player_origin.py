from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault


def propose(cat, state, game):
    if (
        cat is not game.clan.your_cat
        or state is None
        or state["stage"] not in ("recruiting", "seeking_asylum")
        or state.get("player_origin_decision")
    ):
        return False
    state["pending_player_origin"] = dict(
        id=state["trial_key"] + ":player-origin",
        player_id=cat.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        rolled_route=state["stage"],
    )
    state["stage"] = "awaiting_player_origin"
    return True


def token(game):
    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    player = clan.your_cat
    registry = vengeance_origin.registry(player, clan.age)
    if registry is None:
        return None
    for key, state in sorted(registry["campaigns"].items()):
        plan = state.get("pending_player_origin")
        if (
            state["stage"] == "awaiting_player_origin"
            and isinstance(plan, dict)
            and plan.get("player_id") == player.ID
        ):
            return (
                id(clan),
                id(player),
                "player_origin",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_origin(value):
    return value is not None and len(value) > 2 and value[2] == "player_origin"


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    stamp: tuple
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat
    from wilder_worlds_core import hearings

    encounters.ensure(game)
    mentorship.require(
        is_origin(value) and token(game) == value, "The revenge decision changed"
    )
    mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_origin"]
    mentorship.require(
        plan.get("id") == value[3] + ":player-origin"
        and plan.get("trial_key") == value[3]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("rolled_route") in ("recruiting", "seeking_asylum"),
        "The saved revenge origin needs review",
    )
    from .vengeance_origin_handoff import verdict

    mentorship.require(
        verdict(player, state, game) is not None,
        "The exile verdict or public evidence changed",
    )
    eligible = (
        not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and player.status.is_outsider
    )
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        encounters.actor_stamp(player, game),
        bool(eligible),
    )


def message(request, game):
    if not request.eligible:
        return "Your circumstances have changed since this exile. You can let this revenge plan go."
    state = vengeance_origin.registry(request.player, game.clan.age)["campaigns"][
        request.trial_key
    ]
    return (
        f"After your exile from {vclans.name(state, game)}Clan, you have a choice. You could gather allies against your former Clan, "
        "seek shelter with another Clan, or leave revenge behind. No revenge plan has begun. "
        "Choosing a route does not recruit anyone, move you, or begin an attack. You can close this window to decide later."
    )


def commit(request, choice, game, *, record=None):
    from scripts.cat.cats import Cat
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .vengeance_direct import emit

    encounters.ensure(game)
    mentorship.require(
        isinstance(request, Request) and choice in ("allies", "shelter", "let_go"),
        "Choose how to respond to your exile",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The revenge observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if (state.get("player_origin_decision") or {}).get("id") == request.plan["id"]:
        return False
    value = token(game)
    mentorship.require(value is not None, "This revenge choice is no longer pending")
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan and current.stamp == request.stamp,
        "The revenge decision changed; reopen it",
    )
    mentorship.require(
        choice == "let_go" or current.eligible,
        "This revenge route is no longer available",
    )
    original = request.player.history.beginning
    backup = deepcopy(original)
    events = game.cur_events_list
    feed = list(events)
    native = random.getstate()
    flag = switch_get_value(Switch.saved_clan)
    setattr(game, encounters.BUSY, True)
    try:
        stage = {
            "allies": "recruiting",
            "shelter": "seeking_asylum",
            "let_go": "abandoned",
        }[choice]
        text = {
            "allies": f"{request.player.name} decides to seek allies against their former Clan after exile.",
            "shelter": f"{request.player.name} decides to seek shelter with another Clan after exile.",
            "let_go": f"{request.player.name} decides not to pursue revenge after exile.",
        }[choice]
        details = dict(
            id=request.plan["id"],
            choice=choice,
            moon=game.clan.age,
            player_id=request.player.ID,
            player_approved=True,
            private_to_conspirators=True,
        )
        if record is None:
            emit(
                game,
                [request.player],
                game.clan.age,
                vclans.name(state, game),
                "vengeance_player_origin",
                text,
                details,
            )
        else:
            record(
                [request.player],
                game.clan.age,
                vclans.name(state, game),
                "vengeance_player_origin",
                text,
                details,
            )
        state.update(
            stage=stage,
            last_moon=game.clan.age,
            player_origin_decision=deepcopy(details),
        )
        del state["pending_player_origin"]
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        if isinstance(original, dict):
            original.clear()
            original.update(backup)
        request.player.history.beginning = original
        events[:] = feed
        game.cur_events_list = events
        random.setstate(native)
        switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, encounters.BUSY)
