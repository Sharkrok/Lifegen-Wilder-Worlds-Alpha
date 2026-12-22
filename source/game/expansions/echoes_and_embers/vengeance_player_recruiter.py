from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault
from .vengeance_rules import vengeance_recruits
from .vengeance_assault_rules import brook_vengeance_snapshot


def propose(state, player, recruit, game):
    mentorship.require(
        player is game.clan.your_cat and not state.get("pending_player_recruiter"),
        "The recruiting opportunity changed",
    )
    state["pending_player_recruiter"] = dict(
        id=state["trial_key"]
        + ":player-recruiter:"
        + str(game.clan.age)
        + ":"
        + recruit.ID,
        player_id=player.ID,
        recruit_id=recruit.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
    )
    state["last_moon"] = game.clan.age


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
        plan = state.get("pending_player_recruiter")
        if (
            state["stage"] == "recruiting"
            and isinstance(plan, dict)
            and plan.get("player_id") == player.ID
        ):
            return (
                id(clan),
                id(player),
                "player_recruiter",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_recruiter"


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    recruit: object
    recruits: tuple
    stamps: tuple
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat
    from .vengeance_recruitment import refusals

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value,
        "The recruiting opportunity changed",
    )
    cats = mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_recruiter"]
    mentorship.require(
        type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and isinstance(plan.get("recruit_id"), str)
        and plan["recruit_id"] != player.ID
        and plan.get("id")
        == value[3]
        + ":player-recruiter:"
        + str(plan["moon"])
        + ":"
        + plan["recruit_id"],
        "The saved recruiting opportunity needs review",
    )
    recruit = Cat.all_cats.get(plan["recruit_id"])
    groups = {"1", *[str(c.group_ID) for c in game.clan.all_other_clans]}
    candidates = {
        c["id"]
        for c in vengeance_recruits(
            [brook_vengeance_snapshot(c) for c in cats], groups, player.ID
        )
    }
    eligible = bool(
        recruit
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and recruit.ID in candidates
        and not recruit.faded
        and not spirit_loss.lost(recruit)
        and recruit.ID not in state["recruit_ids"]
        and recruit.ID not in refusals(state, game.clan.age)
    )
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        recruit,
        tuple(state["recruit_ids"]),
        (encounters.actor_stamp(player, game), encounters.actor_stamp(recruit, game)),
        eligible,
    )


def message(request, game):
    if not request.eligible:
        return "This cat is no longer available for the proposed alliance. You can leave the opportunity alone."
    return (
        f"You could approach {request.recruit.name} with promises of power and a new home, asking them to join your planned overthrow. "
        "Approaching them will add them to your allies under the existing recruitment rules. It will not move them into a Clan or start an attack. "
        "No approach has been made yet. Leave this opportunity alone, or close the window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_direct as direct

    mentorship.require(
        isinstance(request, Request) and choice in ("approach", "wait"),
        "Choose whether to approach this cat",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The recruiting observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_recruiter_decisions", {}):
        return False
    value = token(game)
    mentorship.require(
        value is not None, "This recruiting opportunity is no longer pending"
    )
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.recruits == request.recruits
        and current.recruit is request.recruit,
        "The recruiting opportunity changed; reopen it",
    )
    mentorship.require(
        choice == "wait" or current.eligible, "This cat is no longer available"
    )

    def operation(state, owner, game, rng, callback):
        if choice == "approach":
            direct.rules.recruit_attempt(
                state, request.player, request.recruit, game, callback
            )
        state["last_moon"] = game.clan.age
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            recruit_id=request.plan["recruit_id"],
            choice=choice,
            moon=game.clan.age,
            player_approved=choice == "approach",
            private_to_conspirators=True,
        )
        text = (
            f"{request.player.name} chooses to approach {request.recruit.name} about their planned overthrow."
            if choice == "approach"
            else f"{request.player.name} leaves the proposed recruitment opportunity alone."
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_recruiter_choice",
            text,
            details,
        )
        state.setdefault("player_recruiter_decisions", {})[request.plan["id"]] = (
            deepcopy(details)
        )
        del state["pending_player_recruiter"]
        return True

    return direct.run(
        request.player, request.trial_key, Cat, game, rng, operation, record=record
    )
