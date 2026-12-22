from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault
from .vengeance_assault_rules import brook_vengeance_snapshot


def sides(state, owner, game):
    roster = [c for c in owner.all_cats_list if not c.dead and vclans.on_site(c, game)]
    groups = {"1", *[str(c.group_ID) for c in game.clan.all_other_clans]}
    snapshot = {str(c.ID): brook_vengeance_snapshot(c) for c in roster}
    attackers = [
        snapshot[i]
        for i in [state["villain_id"], *state["recruit_ids"]]
        if i in snapshot
        and (i == state["villain_id"] or snapshot[i]["group"] not in groups)
    ]
    defenders = [
        c
        for c in snapshot.values()
        if c["group"] == state["home_group"] and c["moons"] >= 6
    ]
    return attackers, defenders


def propose(state, villain, attackers, defenders, game):
    player = game.clan.your_cat
    mentorship.require(
        any(c["id"] == player.ID for c in attackers)
        and not state.get("pending_player_assault"),
        "The assault opportunity changed",
    )
    state["pending_player_assault"] = dict(
        id=state["trial_key"] + ":player-assault:" + str(game.clan.age),
        player_id=player.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        attackers=[c["id"] for c in attackers],
        defenders=[c["id"] for c in defenders],
        clan_name=str(vclans.name(state, game)),
        villain_id=villain.ID,
        role="leader" if player is villain else "ally",
    )
    state["last_moon"] = game.clan.age


def token(game):
    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    from scripts.cat.cats import Cat

    player = clan.your_cat
    for villain in sorted(Cat.all_cats_list, key=lambda c: (c is not player, c.ID)):
        registry = vengeance_origin.registry(villain, clan.age)
        if registry is None:
            continue
        for key, state in sorted(registry["campaigns"].items()):
            plan = state.get("pending_player_assault")
            if (
                state["stage"] == "assault_ready"
                and isinstance(plan, dict)
                and plan.get("player_id") == player.ID
            ):
                return (
                    id(clan),
                    id(player),
                    "player_assault",
                    key,
                    json.dumps(plan, sort_keys=True),
                    villain.ID,
                )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_assault"


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    villain: object
    trial_key: str
    plan: dict
    population: tuple
    stamps: tuple
    offices: tuple
    battle: object
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value,
        "The assault opportunity changed",
    )
    cats = mentorship.population(Cat)
    player = game.clan.your_cat
    villain = Cat.all_cats[value[5]]
    state = vengeance_assault.owned(villain, value[3], Cat, game)
    plan = state["pending_player_assault"]
    mentorship.require(
        type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and plan.get("id") == value[3] + ":player-assault:" + str(plan["moon"])
        and isinstance(plan.get("clan_name"), str)
        and all(
            isinstance(plan.get(k), list)
            and all(isinstance(i, str) for i in plan[k])
            and len(plan[k]) == len(set(plan[k]))
            for k in ("attackers", "defenders")
        ),
        "The saved assault opportunity needs review",
    )
    mentorship.require(
        plan.get("villain_id", villain.ID) == villain.ID
        and plan.get("role", "leader") == ("leader" if player is villain else "ally"),
        "The saved assault role changed",
    )
    attackers, defenders = sides(state, Cat, game)
    ids = {c["id"] for c in [*attackers, *defenders]}
    eligible = bool(
        not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and len(attackers) >= 2
        and defenders
        and {c["id"] for c in attackers} == set(plan["attackers"])
        and {c["id"] for c in defenders} == set(plan["defenders"])
        and player.ID in {c["id"] for c in attackers}
        and str(vclans.name(state, game)) == plan["clan_name"]
        and all(not c.faded and not spirit_loss.lost(c) for c in cats if c.ID in ids)
    )
    return Request(
        spirit_loss.frame(game),
        player,
        villain,
        value[3],
        deepcopy(plan),
        cats,
        tuple(encounters.actor_stamp(c, game) for c in cats),
        vclans.stamp(state, Cat, game),
        deepcopy(state.get("pending_battle")),
        eligible,
    )


def message(request, game):
    if not request.eligible:
        return "The forces or circumstances of this assault have changed. You can postpone it."
    name = request.plan["clan_name"]
    name = name if name.endswith("Clan") else name + "Clan"
    if request.player is not request.villain:
        return (
            f"{request.villain.name} is preparing to lead {len(request.plan['attackers'])} attackers against {name}. "
            "You can join the assault or sit this battle out while remaining an ally. The other attackers may still fight without you. "
            "Joining risks injury or death, and victory may install you as deputy. Sitting out excludes you from the fighting and any deputy appointment from this assault. "
            "No attack has begun. Choose, or close this window to decide later."
        )
    return (
        f"You could lead {len(request.plan['attackers'])} attackers against {name}, where {len(request.plan['defenders'])} defenders can resist you. "
        "Cats on either side may be wounded or killed. Victory will seize leadership and install one of your allies as deputy; the former officials may be exiled or killed. "
        "No attack has begun. Launch the assault, postpone it until a later moon, or close this window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_direct as direct

    mentorship.require(
        isinstance(request, Request) and choice in ("launch", "wait", "decline"),
        "Choose whether to launch this assault",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The assault observer changed",
    )
    state = vengeance_assault.owned(request.villain, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_assault_decisions", {}):
        return False
    value = token(game)
    mentorship.require(
        value is not None, "This assault opportunity is no longer pending"
    )
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.offices == request.offices
        and current.battle == request.battle
        and len(current.population) == len(request.population)
        and all(a is b for a, b in zip(current.population, request.population)),
        "The assault opportunity changed; reopen it",
    )
    mentorship.require(
        (request.player is request.villain and choice in ("launch", "wait"))
        or (request.player is not request.villain and choice in ("launch", "decline")),
        "The assault response changed",
    )
    mentorship.require(
        choice == "wait" or current.eligible, "This assault is no longer available"
    )

    def operation(state, owner, game, rng, callback):
        if choice in ("launch", "decline"):
            attackers, defenders = sides(state, owner, game)
            if choice == "decline":
                cached = state.get("pending_battle")
                if cached is not None:
                    vengeance_assault.validate(state, cached, owner, game)
                    mentorship.require(
                        vengeance_assault.battle_key(state, cached)
                        not in state.get("applied_battles", []),
                        "This battle has already begun",
                    )
                    state.setdefault("superseded_battle_plans", []).append(
                        dict(
                            plan=deepcopy(cached),
                            reason="player_sits_out",
                            player_id=request.player.ID,
                            moon=game.clan.age,
                        )
                    )
                    del state["pending_battle"]
                attackers = [c for c in attackers if c["id"] != request.player.ID]
            if len(attackers) < 2 or not defenders:
                state.update(stage="defeated", last_moon=game.clan.age)
            else:
                mentorship.require(
                    direct.rules.assault_step(
                        state, attackers, defenders, owner, game, rng, callback
                    ),
                    "The assault did not finish",
                )
            state = vengeance_assault.owned(
                request.villain, request.trial_key, owner, game
            )
        state["last_moon"] = game.clan.age
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            choice=choice,
            moon=game.clan.age,
            player_approved=choice == "launch",
            private_to_conspirators=True,
        )
        text = str(request.player.name) + (
            " chooses to join the planned overthrow."
            if choice == "launch" and request.player is not request.villain
            else " chooses to launch the planned overthrow."
            if choice == "launch"
            else " sits out this assault while remaining an ally."
            if choice == "decline"
            else " postpones the planned overthrow."
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_assault_choice",
            text,
            details,
        )
        state.setdefault("player_assault_decisions", {})[request.plan["id"]] = deepcopy(
            details
        )
        del state["pending_player_assault"]
        return True

    return direct.run(
        request.villain, request.trial_key, Cat, game, rng, operation, record=record
    )
