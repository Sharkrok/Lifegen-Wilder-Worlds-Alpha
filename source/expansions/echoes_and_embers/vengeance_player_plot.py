from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault


def propose(state, player, target, game):
    mentorship.require(
        player is game.clan.your_cat and not state.get("pending_player_plot"),
        "The plot opportunity changed",
    )
    state["pending_player_plot"] = dict(
        id=state["trial_key"] + ":player-plot:" + str(game.clan.age),
        player_id=player.ID,
        victim_id=target.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        group=state["foreign_group"],
        role=str(target.status.rank),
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
        plan = state.get("pending_player_plot")
        if (
            state["stage"] == "infiltrating"
            and isinstance(plan, dict)
            and plan.get("player_id") == player.ID
        ):
            return (
                id(clan),
                id(player),
                "player_plot",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_plot"


def actors(state, owner):
    officials = [
        c
        for c in owner.all_cats_list
        if not c.dead and str(c.status.group_ID) == state["foreign_group"]
    ]
    leader = next((c for c in officials if str(c.status.rank) == "leader"), None)
    deputy = next((c for c in officials if str(c.status.rank) == "deputy"), None)
    return leader, deputy, officials


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    target: object
    stamps: tuple
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value, "The plot opportunity changed"
    )
    mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_plot"]
    mentorship.require(
        type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and plan.get("id") == value[3] + ":player-plot:" + str(plan["moon"])
        and isinstance(plan.get("victim_id"), str)
        and plan["victim_id"] != player.ID
        and plan.get("group") == state.get("foreign_group")
        and plan.get("role") in ("leader", "deputy"),
        "The saved plot opportunity needs review",
    )
    cached = state.get("pending_foreign_plot")
    mentorship.require(
        cached is None
        or isinstance(cached, dict)
        and cached.get("victim") == plan["victim_id"],
        "The saved plot names a different victim and needs review",
    )
    target, leader, deputy, eligible = context(state, player, plan, Cat, game)
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        target,
        tuple(
            encounters.actor_stamp(c, game) for c in (player, target, leader, deputy)
        ),
        eligible,
    )


def message(request, game):
    if not request.eligible:
        return "The circumstances of this plot have changed. You can leave it alone."
    return (
        f"You have an opportunity to secretly ambush {request.target.name}, the {request.plan['role']} of your adopted Clan. "
        "You may kill them or take one of their remaining lives. The attempt can fail, and discovery will lead to exile. "
        "No attempt has been made yet. Carry out the ambush, leave this opportunity alone, or close the window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_foreign as foreign

    mentorship.require(
        isinstance(request, Request) and choice in ("ambush", "wait"),
        "Choose whether to carry out this ambush",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The plot observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_plot_decisions", {}):
        return False
    value = token(game)
    mentorship.require(value is not None, "This plot opportunity is no longer pending")
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.target is request.target,
        "The plot opportunity changed; reopen it",
    )
    mentorship.require(
        choice == "wait" or current.eligible, "This plot is no longer available"
    )

    def operation(state, owner, game, rng, callback):
        if choice == "ambush":
            leader, deputy, officials = actors(state, owner)
            foreign.rules.resolve_plot(
                state,
                request.player,
                leader,
                deputy,
                officials,
                owner,
                game,
                rng,
                callback,
            )

            state = vengeance_assault.owned(
                request.player, request.trial_key, owner, game
            )
        else:
            from .vengeance_infiltration_handoff import cache_guard

            cache_guard(
                state,
                request.plan,
                owner,
                game,
                retire=True,
                reason="player_declined_plot",
            )
            state["last_moon"] = game.clan.age
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            victim_id=request.plan["victim_id"],
            choice=choice,
            moon=game.clan.age,
            player_approved=choice == "ambush",
            private_to_conspirators=True,
        )
        text = (
            f"{request.player.name} chooses to carry out the ambush against {request.target.name}."
            if choice == "ambush"
            else f"{request.player.name} leaves the proposed ambush alone."
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_plot_choice",
            text,
            details,
        )
        state.setdefault("player_plot_decisions", {})[request.plan["id"]] = deepcopy(
            details
        )
        del state["pending_player_plot"]
        return True

    return foreign.run(
        request.player,
        request.trial_key,
        Cat,
        game,
        rng,
        operation,
        record=record,
        allow_unavailable_plot=choice == "wait",
    )


def context(state, player, plan, owner, game):
    target = owner.all_cats.get(plan["victim_id"])
    leader, deputy, officials = actors(state, owner)
    support = leader.relationships.get(player.ID) if leader else None
    qualified = str(player.status.rank) == "deputy" or (
        str(player.status.rank) == "warrior"
        and player.moons >= 24
        and player.experience >= 40
        and bool(player.former_apprentices)
        and support
        and support.like >= 40
        and support.trust >= 40
        and support.respect >= 30
    )
    eligible = bool(
        target
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and str(player.status.group_ID) == plan["group"]
        and not target.dead
        and not target.faded
        and not spirit_loss.lost(target)
        and str(target.status.group_ID) == plan["group"]
        and str(target.status.rank) == plan["role"]
        and target is (leader if deputy is player else deputy)
        and qualified
        and not player.not_working()
        and game.clan.age - state.get("joined_moon", game.clan.age) >= 3
        and game.clan.age - state.get("plot_attempt_moon", -100) >= 3
        and plan["group"] in vclans.clans(game)
        and plan["group"] != state["home_group"]
    )
    return target, leader, deputy, eligible
