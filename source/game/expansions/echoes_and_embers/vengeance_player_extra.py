from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault


def propose(state, player, kind, locals, targets, herbs, stock, game, rng):
    mentorship.require(
        player is game.clan.your_cat and not state.get("pending_player_extra"),
        "The revenge opportunity changed",
    )
    plan = dict(
        id=state["trial_key"] + ":player-extra:" + str(game.clan.age),
        player_id=player.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        kind=kind,
    )
    if kind == "supplies":
        herb = rng.choice(herbs)
        plan.update(herb=herb, amount=min(stock[herb], rng.randint(1, 3)))
    else:
        target = rng.choice(targets)
        listener = rng.choice([c for c in locals if c is not target])
        plan.update(target=target.ID, listener=listener.ID)
    state["pending_player_extra"] = plan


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
        plan = state.get("pending_player_extra")
        if isinstance(plan, dict) and plan.get("player_id") == player.ID:
            return (
                id(clan),
                id(player),
                "player_extra",
                key,
                json.dumps(plan, sort_keys=True),
            )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_extra"


def environment(state, owner, game):
    locals = [
        c
        for c in owner.all_cats_list
        if not c.dead and vclans.local(c, state) and c.moons >= 12
    ]
    targets = [c for c in locals if str(c.ID) in state["grudge_ids"]]
    supply, stored, collected = vclans.herb_bins(state, game)
    stock = {
        herb: sum(stored.get(herb, [])) + collected.get(herb, 0)
        for herb in supply.base_herb_list
    }
    return locals, targets, stock


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    trial_key: str
    plan: dict
    participants: tuple
    stamps: tuple
    feelings: tuple
    stock: dict
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value,
        "The revenge opportunity changed",
    )
    mentorship.population(Cat)
    player = game.clan.your_cat
    state = vengeance_assault.owned(player, value[3], Cat, game)
    plan = state["pending_player_extra"]
    mentorship.require(
        type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan.get("trial_key") == value[3]
        and plan.get("id") == value[3] + ":player-extra:" + str(plan["moon"])
        and plan.get("kind") in ("supplies", "rumour"),
        "The saved revenge opportunity needs review",
    )
    participants, stock, eligible = context(state, player, plan, Cat, game)
    stamps = tuple(encounters.actor_stamp(c, game) for c in (player, *participants))
    feelings = []
    for c in participants:
        feelings.append(
            None
            if c is None
            else {k: deepcopy(v.to_dict()) for k, v in c.relationships.items()}
        )
    return Request(
        spirit_loss.frame(game),
        player,
        value[3],
        deepcopy(plan),
        participants,
        stamps,
        tuple(feelings),
        deepcopy(stock),
        bool(eligible),
    )


def message(request, game):
    if not request.eligible:
        return "The circumstances of this revenge opportunity have changed. You can leave it alone."
    if request.plan["kind"] == "supplies":
        return (
            f"You could try to steal {request.plan['amount']:g} bundles of {request.plan['herb'].replace('_', ' ')} from your former Clan. "
            "If you are caught, the herbs will be recovered and the witness will trust you less. If you escape notice, the herbs will go into your hidden stash. "
            "No theft has been attempted. Proceed, leave this opportunity alone, or close this window to decide later."
        )
    target, listener = request.participants
    return (
        f"You could spread an unsubstantiated story about {target.name} being disloyal, hoping to turn {listener.name} against them. "
        "They may believe it or refuse to judge their Clanmate. No rumour has been spread. Proceed, leave this opportunity alone, or close this window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_extra as extra

    mentorship.require(
        isinstance(request, Request) and choice in ("proceed", "wait"),
        "Choose your response to this opportunity",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The revenge observer changed",
    )
    state = vengeance_assault.owned(request.player, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_extra_decisions", {}):
        return False
    value = token(game)
    mentorship.require(
        value is not None, "This revenge opportunity is no longer pending"
    )
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.feelings == request.feelings
        and current.stock == request.stock,
        "The revenge opportunity changed; reopen it",
    )
    mentorship.require(
        choice == "wait" or current.eligible, "This opportunity is no longer available"
    )

    def operation(state, owner, game, rng, callback):
        if choice == "proceed":
            locals, targets, stock = environment(state, owner, game)
            extra.rules.perform(
                state,
                request.player,
                request.plan["kind"],
                locals,
                targets,
                stock,
                owner,
                game,
                rng,
                callback,
                selection=request.plan,
            )
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            kind=request.plan["kind"],
            choice=choice,
            moon=game.clan.age,
            player_approved=choice == "proceed",
            private_to_conspirators=True,
        )
        text = str(request.player.name) + (
            " chooses to act on the proposed revenge opportunity."
            if choice == "proceed"
            else " leaves the proposed revenge opportunity alone."
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_extra_choice",
            text,
            details,
        )
        state.setdefault("player_extra_decisions", {})[request.plan["id"]] = deepcopy(
            details
        )
        del state["pending_player_extra"]
        return True

    return extra.run(
        request.player, request.trial_key, Cat, game, rng, operation, record=record
    )


def context(state, player, plan, owner, game):
    locals, targets, stock = environment(state, owner, game)
    eligible = bool(
        state["stage"]
        in ("recruiting", "seeking_asylum", "infiltrating", "foreign_leader")
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
        and not vclans.local(player, state)
        and not player.not_working()
        and game.clan.age - state.get("extra_act_moon", state["started_moon"]) >= 8
    )
    if plan["kind"] == "supplies":
        mentorship.require(
            plan.get("herb") in stock
            and type(plan.get("amount")) in (int, float)
            and 0 < plan["amount"] <= 3,
            "The saved theft amount needs review",
        )
        eligible = eligible and stock[plan["herb"]] >= max(2, plan["amount"])
        participants = tuple(locals)
    else:
        mentorship.require(
            isinstance(plan.get("target"), str)
            and isinstance(plan.get("listener"), str)
            and plan["target"] != plan["listener"],
            "The saved rumour participants need review",
        )
        target = owner.all_cats.get(plan["target"])
        listener = owner.all_cats.get(plan["listener"])
        eligible = eligible and target in targets and listener in locals
        participants = (target, listener)
    eligible = eligible and all(
        c is not None and not c.faded and not spirit_loss.lost(c) for c in participants
    )
    return participants, stock, bool(eligible)
