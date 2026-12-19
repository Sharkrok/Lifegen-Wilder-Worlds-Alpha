from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault
from .vengeance_player_plot import actors


def propose(state, player, kind, game):
    mentorship.require(
        player is game.clan.your_cat
        and kind in ("succession", "war")
        and not state.get("pending_player_office"),
        "The leadership opportunity changed",
    )
    foreign = next(
        c
        for c in vclans.destinations(state, game)
        if vclans.group(c, game) == state["foreign_group"]
    )
    state["pending_player_office"] = dict(
        id=state["trial_key"] + ":player-" + kind + ":" + str(game.clan.age),
        kind=kind,
        player_id=player.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        group=state["foreign_group"],
        clan_name=str(foreign.name),
        home_name=str(vclans.name(state, game)),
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
        plan = state.get("pending_player_office")
        if (
            state["stage"] in ("awaiting_foreign_succession", "foreign_leader")
            and isinstance(plan, dict)
            and plan.get("player_id") == player.ID
        ):
            return (
                id(clan),
                id(player),
                "player_office",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_office"


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    stamps: tuple
    war: dict
    relations: object
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value,
        "The leadership opportunity changed",
    )
    mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_office"]
    mentorship.require(
        plan.get("kind") in ("succession", "war")
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and plan.get("id")
        == value[3] + ":player-" + plan["kind"] + ":" + str(plan["moon"])
        and plan.get("group") == state.get("foreign_group")
        and isinstance(plan.get("clan_name"), str)
        and isinstance(plan.get("home_name"), str),
        "The saved leadership opportunity needs review",
    )
    leader, deputy, foreign, eligible = context(state, player, plan, Cat, game)
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        tuple(encounters.actor_stamp(c, game) for c in (player, leader, deputy)),
        dict(
            native=deepcopy(game.clan.war),
            neighbors=deepcopy(getattr(game.clan, "_ww_neighbor_wars", None)),
        ),
        vclans.diplomacy(state, game) if foreign else None,
        bool(eligible),
    )


def message(request, game):
    if not request.eligible:
        return "The circumstances of this leadership decision have changed. You can leave it for now."

    def clan(name):
        return name if name.endswith("Clan") else name + "Clan"

    name = clan(request.plan["clan_name"])
    home = clan(request.plan["home_name"])
    if request.plan["kind"] == "succession":
        return (
            f"The leadership of {name} is vacant. As deputy, you can accept the succession and prepare for your leadership journey next week. "
            "You and a medicine-cat escort must be fit to travel; receiving lives depends on reaching the sacred place and contact with StarClan. "
            "Accepting will not declare war. You will decide that separately after taking leadership. You can also wait until a later moon, or close this window to decide later."
        )
    return (
        f"As leader of {name}, you could declare war on {home}, the Clan that exiled you. "
        "Declaring war will turn relations hostile. If another war is already underway, this declaration will wait until that conflict clears. "
        "No war has been declared by this decision yet. Declare war, wait until a later moon, or close this window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_foreign as foreign

    mentorship.require(
        isinstance(request, Request) and choice in ("accept", "wait"),
        "Choose your leadership response",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The leadership observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_office_decisions", {}):
        return False
    value = token(game)
    mentorship.require(
        value is not None, "This leadership opportunity is no longer pending"
    )
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.war == request.war
        and current.relations == request.relations,
        "The leadership opportunity changed; reopen it",
    )
    mentorship.require(
        choice == "wait" or current.eligible,
        "This leadership decision is no longer available",
    )

    def operation(state, owner, game, rng, callback):
        kind = request.plan["kind"]
        if choice == "accept":
            if kind == "war":
                foreign.rules.vfp_declare_war(state, request.player, game, callback)
            state = vengeance_assault.owned(
                request.player, request.trial_key, owner, game
            )
        else:
            state["player_office_deferred_moon"] = game.clan.age
        state["last_moon"] = game.clan.age
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            kind=kind,
            choice=choice,
            moon=game.clan.age,
            player_approved=choice == "accept",
            private_to_conspirators=True,
        )
        text = (
            f"{request.player.name} accepts "
            + (
                "the succession and prepares for the leadership journey."
                if kind == "succession"
                else "the decision to declare war on their former Clan."
            )
            if choice == "accept"
            else f"{request.player.name} postpones the proposed "
            + ("succession." if kind == "succession" else "war declaration.")
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_office_choice",
            text,
            details,
        )
        state.setdefault("player_office_decisions", {})[request.plan["id"]] = deepcopy(
            details
        )
        del state["pending_player_office"]
        if choice == "accept" and kind == "succession":
            from .vengeance_succession import approve

            approve(state, request.player, game, decision=details)
        return True

    return foreign.run(
        request.player, request.trial_key, Cat, game, rng, operation, record=record
    )


def context(state, player, plan, owner, game):
    leader, deputy, officials = actors(state, owner)
    clans = [
        c
        for c in vclans.destinations(state, game)
        if vclans.group(c, game) == plan["group"]
    ]
    foreign = clans[0] if len(clans) == 1 else None
    eligible = bool(
        foreign
        and str(foreign.name) == plan["clan_name"]
        and str(vclans.name(state, game)) == plan["home_name"]
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and str(player.status.group_ID) == plan["group"]
    )
    if plan["kind"] == "succession":
        eligible = (
            eligible
            and state["stage"] == "awaiting_foreign_succession"
            and leader is None
            and deputy is player
        )
    else:
        eligible = (
            eligible
            and state["stage"] == "foreign_leader"
            and leader is player
            and state.get("war_declaration_moon") is None
        )
    return leader, deputy, foreign, bool(eligible)
