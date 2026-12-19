from copy import deepcopy
from . import mentorship, vengeance_assault

FIELD = "pending_player_extra"
QUEUE = "pending_npc_extra"


def validate(state, plan, game):
    mentorship.require(
        isinstance(plan, dict)
        and plan.get("player_id") == state["villain_id"]
        and plan.get("trial_key") == state["trial_key"]
        and plan.get("kind") in ("supplies", "rumour")
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0
        and plan.get("id") == state["trial_key"] + ":player-extra:" + str(plan["moon"]),
        "The preserved small-act proposal needs review",
    )


def prepare(state, plan, villain, owner, game):
    from . import vengeance_player_extra as choice

    validate(state, plan, game)
    participants, stock, eligible = choice.context(state, villain, plan, owner, game)
    if not eligible:
        return None, "small_act_no_longer_available"
    if plan["player_id"] == game.clan.your_cat.ID:
        return None, None
    mentorship.require(QUEUE not in state, "Another preserved small act needs review")
    state[QUEUE] = dict(
        id=plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
    )
    return None, "queued_npc_intent"


def advance(villain, key, owner, game, rng, *, record=None):
    from . import vengeance_extra as extra, vengeance_player_extra as choice
    from .vengeance_handoff import finish

    state = vengeance_assault.owned(villain, key, owner, game)
    row = state.get(QUEUE)
    if row is None:
        return False
    mentorship.require(isinstance(row, dict), "The saved small-act intent needs review")
    plan = row.get("proposal")
    validate(state, plan, game)
    mentorship.require(
        type(row.get("queued_moon")) is int
        and plan["moon"] <= row["queued_moon"] <= game.clan.age
        and row.get("id") == plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        "The preserved small-act context changed",
    )
    mentorship.require(not state.get(FIELD), "Another small-act choice needs review")

    def operation(state, owner, game, rng, callback):
        row = state.pop(QUEUE)
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        participants, stock, eligible = choice.context(
            state, villain, plan, owner, game
        )
        if not eligible:
            finish(state, row, "small_act_no_longer_available", game)
            return True
        if villain is game.clan.your_cat:
            state[FIELD] = dict(
                plan, revision=plan.get("revision", 0) + 1, source_handoff_id=row["id"]
            )
            finish(state, row, "player_consent_required", game)
            return True
        locals, targets, stock = choice.environment(state, owner, game)
        extra.rules.perform(
            state,
            villain,
            plan["kind"],
            locals,
            targets,
            stock,
            owner,
            game,
            rng,
            callback,
            selection=plan,
        )
        state = vengeance_assault.owned(villain, key, owner, game)
        finish(state, row, "npc_small_act_resolved", game)
        return True

    return extra.run(villain, key, owner, game, rng, operation, record=record)
