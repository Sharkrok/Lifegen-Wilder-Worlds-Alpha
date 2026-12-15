from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault

FIELDS = ("pending_player_asylum", "pending_player_asylum_response")
QUEUE = "pending_npc_asylum"


def validate(state, plan, field, game):
    from .vengeance_player_asylum import PLEAS

    mentorship.require(
        field in FIELDS
        and isinstance(plan, dict)
        and isinstance(plan.get("player_id"), str)
        and plan.get("trial_key") == state["trial_key"]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0
        and isinstance(plan.get("group"), str)
        and plan["group"] != state["home_group"]
        and isinstance(plan.get("clan_name"), str)
        and isinstance(plan.get("leader_id"), str)
        and plan["leader_id"] != state["villain_id"]
        and plan.get("plea") in PLEAS,
        "The preserved asylum proposal needs review",
    )
    if field == FIELDS[0]:
        mentorship.require(
            plan["player_id"] == state["villain_id"]
            and plan.get("id")
            == state["trial_key"] + ":player-asylum:" + str(plan["moon"]),
            "The preserved asylum requester changed",
        )
    else:
        mentorship.require(
            plan["player_id"] == plan["leader_id"]
            and plan.get("requester_id") == state["villain_id"]
            and plan.get("id")
            == state["trial_key"]
            + ":asylum-response:"
            + str(plan["moon"])
            + ":"
            + plan["leader_id"],
            "The preserved asylum response changed",
        )


def actors(state, plan, villain, owner, game):
    matches = [
        c
        for c in vclans.destinations(state, game)
        if vclans.group(c, game) == plan["group"]
    ]
    mentorship.require(len(matches) <= 1, "The asylum destination is duplicated")
    clan = matches[0] if matches else None
    leader = owner.all_cats.get(plan["leader_id"])
    alive = lambda c: (
        c is not None and not c.dead and not c.faded and not spirit_loss.lost(c)
    )
    leaders = [
        c
        for c in owner.all_cats_list
        if not c.dead
        and str(c.status.group_ID) == plan["group"]
        and str(c.status.rank) == "leader"
    ]
    valid = bool(
        clan
        and alive(villain)
        and villain.status.is_outsider
        and alive(leader)
        and leaders == [leader]
    )
    return clan, leader, valid


def prepare(state, field, plan, villain, owner, game):
    validate(state, plan, field, game)
    if state["stage"] != "seeking_asylum":
        return None, "stage_changed_needs_review"
    clan, leader, valid = actors(state, plan, villain, owner, game)
    if not valid:
        return None, "asylum_no_longer_available"
    if plan["player_id"] == game.clan.your_cat.ID:
        fresh = dict(plan, clan_name=str(clan.name))
        return (fresh, "asylum_name_changed") if fresh != plan else (None, None)
    mentorship.require(
        QUEUE not in state, "Another preserved asylum intent needs review"
    )
    state[QUEUE] = dict(
        id=plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        source_field=field,
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
    )
    return None, "queued_npc_intent"


def propose_response(state, requester, clan, leader, game, plea):
    mentorship.require(
        leader is game.clan.your_cat and not state.get(FIELDS[1]),
        "The asylum recipient changed",
    )
    state[FIELDS[1]] = dict(
        id=state["trial_key"]
        + ":asylum-response:"
        + str(game.clan.age)
        + ":"
        + leader.ID,
        player_id=leader.ID,
        requester_id=requester.ID,
        trial_key=state["trial_key"],
        moon=game.clan.age,
        group=vclans.group(clan, game),
        clan_name=str(clan.name),
        leader_id=leader.ID,
        plea=plea,
    )
    state["last_moon"] = game.clan.age


def advance(villain, key, owner, game, rng, *, record=None):
    from . import vengeance_asylum as asylum
    from .vengeance_handoff import finish, renewed

    state = vengeance_assault.owned(villain, key, owner, game)
    row = state.get(QUEUE)
    if row is None:
        return False
    mentorship.require(
        isinstance(row, dict) and row.get("source_field") in FIELDS,
        "The saved asylum intent needs review",
    )
    plan = row.get("proposal")
    validate(state, plan, row["source_field"], game)
    mentorship.require(
        type(row.get("queued_moon")) is int
        and plan["moon"] <= row["queued_moon"] <= game.clan.age
        and row.get("id") == plan["id"] + ":handoff:" + str(plan.get("revision", 0))
        and state["stage"] == "seeking_asylum",
        "The preserved asylum context changed",
    )
    mentorship.require(
        not any(state.get(f) for f in FIELDS), "Another asylum choice needs review"
    )

    def operation(state, owner, game, rng, callback):
        row = state.pop(QUEUE)
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        clan, leader, valid = actors(state, plan, villain, owner, game)
        if not valid:
            finish(state, row, "asylum_no_longer_available", game)
            return True
        if row["source_field"] == FIELDS[0] and game.clan.your_cat is villain:
            state[FIELDS[0]] = dict(
                plan,
                revision=plan.get("revision", 0) + 1,
                source_handoff_id=row["id"],
                clan_name=str(clan.name),
            )
            state["last_moon"] = game.clan.age
            finish(state, row, "player_plea_required", game)
            return True
        if row["source_field"] == FIELDS[1] and leader is game.clan.your_cat:
            state[FIELDS[1]] = dict(
                plan,
                revision=plan.get("revision", 0) + 1,
                source_handoff_id=row["id"],
                clan_name=str(clan.name),
            )
            state["last_moon"] = game.clan.age
            finish(state, row, "player_response_required", game)
            return True
        asylum.rules.asylum_attempt(
            state, villain, clan, leader, owner, game, rng, callback, lie=plan["plea"]
        )
        state = vengeance_assault.owned(villain, key, owner, game)
        renewed(state, FIELDS[1], row)
        finish(
            state,
            row,
            "player_response_required" if FIELDS[1] in state else "npc_asylum_resolved",
            game,
        )
        return True

    return asylum.run(villain, key, owner, game, rng, operation, record=record)


def token(game):
    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    from scripts.cat.cats import Cat

    player = clan.your_cat
    for villain in mentorship.population(Cat):
        registry = vengeance_origin.registry(villain, clan.age)
        if registry is None:
            continue
        for key, state in sorted(registry["campaigns"].items()):
            plan = state.get(FIELDS[1])
            if (
                state["stage"] == "seeking_asylum"
                and isinstance(plan, dict)
                and plan.get("player_id") == player.ID
            ):
                return (
                    id(clan),
                    id(player),
                    "asylum_response",
                    villain.ID,
                    key,
                    json.dumps(plan, sort_keys=True),
                )
    return None


def is_response(value):
    return value is not None and len(value) > 2 and value[2] == "asylum_response"


@dataclass(frozen=True)
class Request:
    context: tuple
    villain: object
    player: object
    trial_key: str
    plan: dict
    destination: object
    stamps: tuple
    feelings: object
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_response(value) and token(game) == value, "The asylum response changed"
    )
    villain = Cat.all_cats.get(value[3])
    state = vengeance_assault.owned(villain, value[4], Cat, game)
    plan = state[FIELDS[1]]
    validate(state, plan, FIELDS[1], game)
    clan, leader, valid = actors(state, plan, villain, Cat, game)
    rel = leader.relationships.get(villain.ID) if leader else None
    return Request(
        spirit_loss.frame(game),
        villain,
        game.clan.your_cat,
        value[4],
        deepcopy(plan),
        clan,
        (encounters.actor_stamp(villain, game), encounters.actor_stamp(leader, game)),
        deepcopy(rel.to_dict()) if rel else None,
        valid and leader is game.clan.your_cat,
    )


def message(request, game):
    if not request.eligible:
        return "The circumstances of this asylum request changed. Close this window and review it again."
    name = request.plan["clan_name"]
    name = name if name.endswith("Clan") else name + "Clan"
    return (
        f"{request.villain.name} asks you for shelter in {name} and {request.plan['plea']}. "
        "You can admit them as a warrior or refuse the request. No admission has happened yet. "
        "Close this window to leave your answer pending."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_asylum as asylum

    mentorship.require(
        isinstance(request, Request) and choice in ("accept", "refuse"),
        "Choose whether to grant shelter",
    )
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The asylum responder changed",
    )
    state = vengeance_assault.owned(request.villain, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_asylum_response_decisions", {}):
        return False
    value = token(game)
    mentorship.require(value is not None, "This asylum response is no longer pending")
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.feelings == request.feelings
        and current.destination is request.destination
        and current.eligible,
        "The asylum response changed; reopen it",
    )

    def operation(state, owner, game, rng, callback):
        asylum.rules.asylum_attempt(
            state,
            request.villain,
            request.destination,
            request.player,
            owner,
            game,
            rng,
            callback,
            lie=request.plan["plea"],
            answer=choice == "accept",
        )
        details = dict(
            id=request.plan["id"],
            player_id=request.player.ID,
            requester_id=request.villain.ID,
            group=request.plan["group"],
            leader_id=request.plan["leader_id"],
            plea=request.plan["plea"],
            choice=choice,
            moon=game.clan.age,
            player_approved=True,
            private_to_conspirators=True,
        )
        callback(
            [request.player, request.villain],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_asylum_response",
            f"{request.player.name} "
            + ("grants" if choice == "accept" else "refuses")
            + f" {request.villain.name} shelter.",
            details,
        )
        state.setdefault("player_asylum_response_decisions", {})[request.plan["id"]] = (
            deepcopy(details)
        )
        del state[FIELDS[1]]
        return True

    return asylum.run(
        request.villain, request.trial_key, Cat, game, rng, operation, record=record
    )
