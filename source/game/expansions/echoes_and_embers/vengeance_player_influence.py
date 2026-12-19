from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault


def propose(state, player, official, game):
    mentorship.require(
        player is game.clan.your_cat and not state.get("pending_player_influence"),
        "The influence opportunity changed",
    )
    clan = vclans.clans(game)[state["foreign_group"]]
    state["pending_player_influence"] = dict(
        id=state["trial_key"] + ":player-influence:" + str(game.clan.age),
        player_id=player.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        group=state["foreign_group"],
        clan_name=str(clan.name),
        official_id=official.ID,
        role=str(official.status.rank),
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
        plan = state.get("pending_player_influence")
        if (
            state["stage"] == "infiltrating"
            and isinstance(plan, dict)
            and plan.get("player_id") == player.ID
        ):
            return (
                id(clan),
                id(player),
                "player_influence",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_influence"


def courtship_available(player, official):
    return (
        player.moons >= 15
        and official.moons >= 15
        and not player.is_related(official, cousin_allowed=False)
        and abs(player.moons - official.moons) <= 40
        and not player.mate
        and not official.mate
    )


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    official: object
    stamps: tuple
    feelings: tuple
    eligible: bool
    courtable: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value,
        "The influence opportunity changed",
    )
    mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_influence"]
    mentorship.require(
        type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and plan.get("id") == value[3] + ":player-influence:" + str(plan["moon"])
        and plan.get("group") == state.get("foreign_group")
        and isinstance(plan.get("clan_name"), str)
        and isinstance(plan.get("official_id"), str)
        and plan["official_id"] != player.ID
        and plan.get("role") in ("leader", "deputy"),
        "The saved influence opportunity needs review",
    )
    official, eligible = context(state, player, plan, Cat, game)
    feelings = []
    for first, second in ((official, player), (player, official)):
        rel = (
            first.relationships.get(second.ID)
            if first is not None and second is not None
            else None
        )
        feelings.append(deepcopy(rel.to_dict()) if rel is not None else None)
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        official,
        (encounters.actor_stamp(player, game), encounters.actor_stamp(official, game)),
        tuple(feelings),
        eligible,
        bool(eligible and courtship_available(player, official)),
    )


def message(request, game):
    if not request.eligible:
        return "The circumstances of this influence opportunity have changed. You can leave it alone."
    name = request.plan["clan_name"]
    name = name if name.endswith("Clan") else name + "Clan"
    text = (
        f"You could try to win {request.official.name}, {request.plan['role']} of {name}, over. "
        "Offering service is a non-romantic approach through difficult duties. Courting is an intentional romantic approach. "
        "They may respond warmly or rebuff you. Strong support may lead to a vacant deputy appointment. "
        "You have not approached them yet. Choose an approach, leave this opportunity alone, or close this window to decide later."
    )
    if not request.courtable:
        text += " Courtship is unavailable under the current family and relationship circumstances."
    return text


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_asylum as asylum

    mentorship.require(
        isinstance(request, Request) and choice in ("service", "court", "wait"),
        "Choose your approach to this official",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The influence observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_influence_decisions", {}):
        return False
    value = token(game)
    mentorship.require(
        value is not None, "This influence opportunity is no longer pending"
    )
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.feelings == request.feelings
        and current.official is request.official
        and current.courtable == request.courtable,
        "The influence opportunity changed; reopen it",
    )
    mentorship.require(
        choice == "wait" or current.eligible, "This official is no longer available"
    )
    mentorship.require(
        choice != "court" or current.courtable,
        "Courtship is not available between these cats",
    )

    def operation(state, owner, game, rng, callback):
        if choice != "wait":
            officials = [
                c
                for c in owner.all_cats_list
                if c is not request.player
                and not c.dead
                and str(c.status.group_ID) == request.plan["group"]
                and str(c.status.rank) in ("leader", "deputy")
            ]
            asylum.rules.influence_attempt(
                state,
                request.player,
                request.official,
                officials,
                owner,
                game,
                rng,
                callback,
                romantic=choice == "court",
            )
        else:
            state["last_moon"] = game.clan.age
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            official_id=request.plan["official_id"],
            group=request.plan["group"],
            choice=choice,
            moon=game.clan.age,
            player_approved=choice != "wait",
            private_to_conspirators=True,
        )
        text = (
            f"{request.player.name} chooses to approach {request.official.name} through "
            + ("courtship." if choice == "court" else "service.")
            if choice != "wait"
            else f"{request.player.name} leaves the proposed influence opportunity alone."
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_influence_choice",
            text,
            details,
        )
        state.setdefault("player_influence_decisions", {})[request.plan["id"]] = (
            deepcopy(details)
        )
        del state["pending_player_influence"]
        return True

    return asylum.run(
        request.player, request.trial_key, Cat, game, rng, operation, record=record
    )


def context(state, player, plan, owner, game):
    official = owner.all_cats.get(plan["official_id"])
    eligible = bool(
        official
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and str(player.status.group_ID) == plan["group"]
        and not official.dead
        and not official.faded
        and not spirit_loss.lost(official)
        and str(official.status.group_ID) == plan["group"]
        and str(official.status.rank) == plan["role"]
        and plan["group"] in vclans.clans(game)
        and plan["group"] != state["home_group"]
    )
    return official, eligible
