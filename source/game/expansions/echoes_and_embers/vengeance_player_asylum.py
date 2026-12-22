from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault

PLEAS = (
    "claims their old Clan framed them for opposing a cruel ruler",
    "claims they were exiled for protecting an innocent cat",
    "claims jealous officials invented the accusation to seize power",
    "claims the killing was self-defence and the witnesses were silenced",
)


def propose(state, player, clan, leader, game, rng):
    mentorship.require(
        player is game.clan.your_cat and not state.get("pending_player_asylum"),
        "The asylum proposal changed",
    )
    state["pending_player_asylum"] = dict(
        id=state["trial_key"] + ":player-asylum:" + str(game.clan.age),
        player_id=player.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        group=vclans.group(clan, game),
        clan_name=str(clan.name),
        leader_id=leader.ID,
        plea=rng.choice(PLEAS),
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
        plan = state.get("pending_player_asylum")
        if (
            state["stage"] == "seeking_asylum"
            and isinstance(plan, dict)
            and plan.get("player_id") == player.ID
        ):
            return (
                id(clan),
                id(player),
                "player_asylum",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_plea(value):
    return value is not None and len(value) > 2 and value[2] == "player_asylum"


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    destination: object
    leader: object
    stamps: tuple
    feelings: object
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_plea(value) and token(game) == value, "The asylum plea changed"
    )
    mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_asylum"]
    mentorship.require(
        type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and plan.get("id") == value[3] + ":player-asylum:" + str(plan["moon"])
        and isinstance(plan.get("group"), str)
        and plan["group"] != state["home_group"]
        and isinstance(plan.get("clan_name"), str)
        and isinstance(plan.get("leader_id"), str)
        and plan["leader_id"] != player.ID
        and plan.get("plea") in PLEAS,
        "The saved asylum proposal needs review",
    )
    matches = [
        clan
        for clan in vclans.destinations(state, game)
        if vclans.group(clan, game) == plan["group"]
    ]
    destination = matches[0] if len(matches) == 1 else None
    leader = Cat.all_cats.get(plan["leader_id"])
    eligible = bool(
        destination
        and leader
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and player.status.is_outsider
        and not leader.dead
        and not leader.faded
        and not spirit_loss.lost(leader)
        and str(leader.status.rank) == "leader"
        and str(leader.status.group_ID) == plan["group"]
    )
    rel = leader.relationships.get(player.ID) if leader is not None else None
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        destination,
        leader,
        (encounters.actor_stamp(player, game), encounters.actor_stamp(leader, game)),
        deepcopy(rel.to_dict()) if rel is not None else None,
        eligible,
    )


def message(request, game):
    if not request.eligible:
        return "The circumstances of this proposed plea have changed. You can leave it unasked."
    name = str(request.destination.name)
    name = name if name.endswith("Clan") else name + "Clan"
    return (
        f"You could ask {request.leader.name} of {name} for shelter. Proposed account: {request.player.name} "
        + request.plan["plea"]
        + ". No plea has been made yet. If accepted, you will join that Clan as a warrior. "
        "If refused, you will remain outside. You can make this plea, leave it unasked, or close this window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_asylum as asylum

    mentorship.require(
        isinstance(request, Request) and choice in ("ask", "wait"),
        "Choose whether to make this plea",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The asylum observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_asylum_decisions", {}):
        return False
    value = token(game)
    mentorship.require(value is not None, "This asylum plea is no longer pending")
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.feelings == request.feelings
        and current.destination is request.destination
        and current.leader is request.leader,
        "The asylum plea changed; reopen it",
    )
    mentorship.require(
        choice != "ask" or current.eligible, "This asylum plea is no longer available"
    )

    def operation(state, owner, game, rng, callback):
        if choice == "ask":
            asylum.rules.asylum_attempt(
                state,
                request.player,
                request.destination,
                request.leader,
                owner,
                game,
                rng,
                callback,
                lie=request.plan["plea"],
            )
            outcome = "accepted" if state["stage"] == "infiltrating" else "refused"
        else:
            outcome = "not_asked"
            state["last_moon"] = game.clan.age
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            group=request.plan["group"],
            leader_id=request.plan["leader_id"],
            plea=request.plan["plea"],
            choice=choice,
            outcome=outcome,
            moon=game.clan.age,
            player_approved=choice == "ask",
            private_to_conspirators=True,
        )
        text = (
            f"{request.player.name} chooses to make the proposed asylum plea."
            if choice == "ask"
            else f"{request.player.name} decides not to make the proposed asylum plea."
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_asylum_choice",
            text,
            details,
        )
        state.setdefault("player_asylum_decisions", {})[request.plan["id"]] = deepcopy(
            details
        )
        del state["pending_player_asylum"]
        return True

    return asylum.run(
        request.player, request.trial_key, Cat, game, rng, operation, record=record
    )
