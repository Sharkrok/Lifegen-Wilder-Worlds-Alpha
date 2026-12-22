from . import vengeance_clans as vclans
from copy import deepcopy
from . import mentorship, vengeance_assault

FIELD = "pending_player_office"
QUEUE = "pending_npc_office"


def validate(state, plan, game):
    mentorship.require(
        isinstance(plan, dict)
        and plan.get("player_id") == state["villain_id"]
        and plan.get("trial_key") == state["trial_key"]
        and plan.get("kind") in ("succession", "war")
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0
        and plan.get("id")
        == state["trial_key"] + ":player-" + plan["kind"] + ":" + str(plan["moon"])
        and isinstance(plan.get("group"), str)
        and plan["group"] == state.get("foreign_group")
        and isinstance(plan.get("clan_name"), str)
        and isinstance(plan.get("home_name"), str),
        "The preserved leadership proposal needs review",
    )


def refreshed(state, plan, villain, owner, game):
    from . import vengeance_player_office as office

    clans = [
        c
        for c in vclans.destinations(state, game)
        if vclans.group(c, game) == plan["group"]
    ]
    mentorship.require(len(clans) <= 1, "The leadership Clan identity is duplicated")
    if not clans:
        return dict(plan), False
    fresh = dict(
        plan, clan_name=str(clans[0].name), home_name=str(vclans.name(state, game))
    )
    return fresh, office.context(state, villain, fresh, owner, game)[-1]


def prepare(state, plan, villain, owner, game):
    validate(state, plan, game)
    expected = (
        "awaiting_foreign_succession"
        if plan["kind"] == "succession"
        else "foreign_leader"
    )
    if state["stage"] != expected:
        return None, "stage_changed_needs_review"
    fresh, eligible = refreshed(state, plan, villain, owner, game)
    if not eligible:
        return None, "leadership_no_longer_available"
    if plan["player_id"] == game.clan.your_cat.ID:
        return (fresh, "leadership_names_changed") if fresh != plan else (None, None)
    mentorship.require(
        QUEUE not in state, "Another preserved leadership intent needs review"
    )
    state[QUEUE] = dict(
        id=plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
    )
    return None, "queued_npc_intent"


def advance(villain, key, owner, game, rng, *, record=None):
    from . import vengeance_foreign as foreign
    from .vengeance_handoff import finish

    state = vengeance_assault.owned(villain, key, owner, game)
    row = state.get(QUEUE)
    if row is None:
        return False
    mentorship.require(
        isinstance(row, dict), "The saved leadership intent needs review"
    )
    plan = row.get("proposal")
    validate(state, plan, game)
    expected = (
        "awaiting_foreign_succession"
        if plan["kind"] == "succession"
        else "foreign_leader"
    )
    mentorship.require(
        type(row.get("queued_moon")) is int
        and plan["moon"] <= row["queued_moon"] <= game.clan.age
        and row.get("id") == plan["id"] + ":handoff:" + str(plan.get("revision", 0))
        and state["stage"] == expected,
        "The preserved leadership context changed",
    )
    mentorship.require(not state.get(FIELD), "Another leadership choice needs review")

    def operation(state, owner, game, rng, callback):
        row = state.pop(QUEUE)
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        fresh, eligible = refreshed(state, plan, villain, owner, game)
        if not eligible:
            finish(state, row, "leadership_no_longer_available", game)
            return True
        if villain is game.clan.your_cat:
            state[FIELD] = dict(
                fresh, revision=plan.get("revision", 0) + 1, source_handoff_id=row["id"]
            )
            state["last_moon"] = game.clan.age
            finish(state, row, "player_consent_required", game)
            return True
        if plan["kind"] == "succession":
            foreign.rules.succeed(
                state, villain, owner, game, callback, declare=False, rng=rng
            )
        else:
            foreign.rules.vfp_declare_war(state, villain, game, callback)
        state = vengeance_assault.owned(villain, key, owner, game)
        state["last_moon"] = game.clan.age
        finish(state, row, "npc_" + plan["kind"] + "_resolved", game)
        return True

    return foreign.run(villain, key, owner, game, rng, operation, record=record)
