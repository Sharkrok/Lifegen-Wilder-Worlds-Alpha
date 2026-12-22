from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from .vengeance_rules import vengeance_recruits
from .vengeance_assault_rules import brook_vengeance_snapshot
from .vengeance_direct import emit


def refusals(state, moon):
    rows = state.get("recruit_refusals", {})
    mentorship.require(
        isinstance(rows, dict)
        and all(
            isinstance(k, str) and type(v) is int and 0 <= v <= moon
            for k, v in rows.items()
        ),
        "The saved recruitment refusals need review",
    )
    return rows


def propose(state, villain, recruit, game):
    if recruit is not game.clan.your_cat:
        return False
    mentorship.require(
        not state.get("pending_player_recruitment"),
        "A recruitment choice is already pending",
    )
    state["pending_player_recruitment"] = dict(
        id=state["trial_key"]
        + ":recruit:"
        + str(game.clan.age)
        + ":"
        + str(recruit.ID),
        kind="recruitment",
        villain_id=str(villain.ID),
        player_id=str(recruit.ID),
        trial_key=state["trial_key"],
        moon=game.clan.age,
    )
    state["last_moon"] = game.clan.age
    return True


@dataclass(frozen=True)
class Request:
    context: tuple
    villain: object
    player: object
    trial_key: str
    plan: dict
    recruits: tuple
    stamps: tuple
    eligible: bool


def capture(villain, trial_key, owner, game):
    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    cats = mentorship.population(owner)
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    plan = state.get("pending_player_recruitment")
    if plan is None:
        return None
    player = game.clan.your_cat
    mentorship.require(
        state["stage"] == "recruiting"
        and isinstance(plan, dict)
        and plan.get("kind") == "recruitment"
        and plan.get("villain_id") == str(villain.ID)
        and plan.get("trial_key") == trial_key
        and plan.get("player_id") == str(player.ID)
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("id")
        == trial_key + ":recruit:" + str(plan["moon"]) + ":" + str(player.ID),
        "The saved recruitment offer changed",
    )
    groups = {"1", *[str(clan.group_ID) for clan in game.clan.all_other_clans]}
    eligible = not villain.dead and not villain.faded and not spirit_loss.lost(villain)
    eligible = (
        eligible
        and any(
            c["id"] == str(player.ID)
            for c in vengeance_recruits(
                [brook_vengeance_snapshot(cat) for cat in cats], groups, villain.ID
            )
        )
        and not player.faded
        and not spirit_loss.lost(player)
    )
    return Request(
        spirit_loss.frame(game),
        villain,
        player,
        trial_key,
        deepcopy(plan),
        tuple(state["recruit_ids"]),
        (encounters.actor_stamp(villain, game), encounters.actor_stamp(player, game)),
        bool(eligible),
    )


def commit(request, choice, owner, game, *, record=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    mentorship.require(
        isinstance(request, Request) and choice in ("join", "refuse"),
        "Choose the alliance response again",
    )
    encounters.ensure(game)
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The recruitment observer changed",
    )
    state = vengeance_assault.owned(request.villain, request.trial_key, owner, game)
    if request.plan["id"] in state.get("recruit_decisions", {}):
        return False
    current = capture(request.villain, request.trial_key, owner, game)
    mentorship.require(
        current is not None
        and current.plan == request.plan
        and current.recruits == request.recruits
        and current.stamps == request.stamps,
        "The recruitment offer changed; reopen it",
    )
    mentorship.require(
        choice != "join" or current.eligible,
        "This alliance offer is no longer available",
    )
    histories = [
        (cat, cat.history.beginning, deepcopy(cat.history.beginning))
        for cat in (request.villain, request.player)
    ]
    events = game.cur_events_list
    feed = list(events)
    native = random.getstate()
    flag = switch_get_value(Switch.saved_clan)
    setattr(game, encounters.BUSY, True)
    try:
        if choice == "join":
            mentorship.require(
                request.player.ID not in state["recruit_ids"],
                "This alliance is already recorded",
            )
            state["recruit_ids"].append(request.player.ID)
            state["actions"].append(
                dict(
                    moon=game.clan.age,
                    kind="recruit",
                    id=request.player.ID,
                    player_approved=True,
                )
            )
            text = f"{request.player.name} agrees to join {request.villain.name} in their planned overthrow."
        else:
            state.setdefault("recruit_refusals", {})[request.player.ID] = game.clan.age
            text = f"{request.player.name} refuses {request.villain.name}'s proposed alliance."
        details = dict(
            campaign_trial=request.trial_key,
            recruit_id=request.player.ID,
            decision=choice,
            player_approved=choice == "join",
            offer_id=request.plan["id"],
            private_to_conspirators=True,
        )
        if record is None:
            emit(
                game,
                [request.villain, request.player],
                game.clan.age,
                vclans.name(state, game),
                "vengeance_recruitment_choice",
                text,
                details,
            )
        else:
            record(
                [request.villain, request.player],
                game.clan.age,
                vclans.name(state, game),
                "vengeance_recruitment_choice",
                text,
                details,
            )
        state.setdefault("recruit_decisions", {})[request.plan["id"]] = deepcopy(
            details
        )
        del state["pending_player_recruitment"]
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        for cat, original, value in histories:
            if isinstance(original, dict):
                original.clear()
                original.update(value)
            cat.history.beginning = original
        events[:] = feed
        game.cur_events_list = events
        random.setstate(native)
        switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, encounters.BUSY)
