from copy import deepcopy
from . import mentorship, spirit_loss

FIELD = "pending_player_origin"
QUEUE = "pending_npc_origin"


def validate(state, plan, game):
    mentorship.require(
        isinstance(plan, dict)
        and plan.get("player_id") == state["villain_id"]
        and plan.get("trial_key") == state["trial_key"]
        and plan.get("id") == state["trial_key"] + ":player-origin"
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0
        and plan.get("rolled_route") in ("recruiting", "seeking_asylum"),
        "The preserved revenge origin needs review",
    )
    mentorship.require(
        not state.get("player_origin_decision")
        and not state["recruit_ids"]
        and not state["actions"]
        and not state["battles"],
        "The unanswered origin already has progress and needs review",
    )


def verdict(villain, state, game):
    from wilder_worlds_core import hearings
    from wilder_worlds_core.hearing_jurisdiction import case_group

    trial = hearings.read(villain, game.clan.age)
    if (
        trial is None
        or trial.get("stage") != "resolved"
        or trial.get("decision") != "exile"
        or trial.get("crime_key") != state["trial_key"]
        or case_group(trial) != state["home_group"]
    ):
        return None
    mentorship.require(
        type(trial.get("decision_moon")) is int
        and 0 <= trial["decision_moon"] <= game.clan.age,
        "The preserved exile date needs review",
    )
    if not villain.dead:
        if (
            hearings._crime_key(
                villain, game.clan.age, require_shunned=False, group=state["home_group"]
            )
            != state["trial_key"]
        ):
            return None
    return {
        k: deepcopy(trial[k])
        for k in ("crime_key", "stage", "decision", "decision_moon")
    }


def available(villain):
    return (
        not villain.dead
        and not villain.faded
        and not spirit_loss.lost(villain)
        and villain.status.is_outsider
    )


def prepare(state, plan, villain, owner, game):
    validate(state, plan, game)
    if state["stage"] != "awaiting_player_origin":
        return "stage_changed_needs_review"
    actual = verdict(villain, state, game)
    if actual is None or not available(villain):
        reason = (
            "origin_verdict_changed" if actual is None else "origin_actor_unavailable"
        )
        state.update(stage="ended", last_moon=game.clan.age, origin_end_reason=reason)
        return reason
    if plan["player_id"] == game.clan.your_cat.ID:
        return None
    mentorship.require(QUEUE not in state, "Another preserved origin needs review")
    state[QUEUE] = dict(
        id=plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
        verdict_snapshot=actual,
    )
    return "queued_npc_intent"


def complete(state, row, villain, owner, game):
    from .vengeance_handoff import finish

    mentorship.require(isinstance(row, dict), "The saved origin intent needs review")
    plan = row.get("proposal")
    validate(state, plan, game)
    mentorship.require(
        type(row.get("queued_moon")) is int
        and plan["moon"] <= row["queued_moon"] <= game.clan.age
        and row.get("id") == plan["id"] + ":handoff:" + str(plan.get("revision", 0))
        and state["stage"] == "awaiting_player_origin"
        and not state.get(FIELD),
        "The preserved origin context changed",
    )
    snapshot = row.get("verdict_snapshot")
    mentorship.require(
        isinstance(snapshot, dict)
        and set(snapshot) == {"crime_key", "stage", "decision", "decision_moon"}
        and snapshot["crime_key"] == state["trial_key"]
        and snapshot["stage"] == "resolved"
        and snapshot["decision"] == "exile"
        and type(snapshot["decision_moon"]) is int
        and 0 <= snapshot["decision_moon"] <= row["queued_moon"],
        "The preserved origin verdict needs review",
    )
    actual = verdict(villain, state, game)
    state.setdefault("origin_handoff_verdicts", {})[row["id"]] = deepcopy(snapshot)
    if actual != snapshot or not available(villain):
        reason = (
            "origin_verdict_changed"
            if actual != snapshot
            else "origin_actor_unavailable"
        )
        state.update(stage="ended", last_moon=game.clan.age, origin_end_reason=reason)
        finish(state, row, reason, game)
        return reason, False
    if villain is game.clan.your_cat:
        state[FIELD] = dict(
            plan, revision=plan.get("revision", 0) + 1, source_handoff_id=row["id"]
        )
        finish(state, row, "player_origin_consent_required", game)
        return "player_origin_consent_required", True
    state.update(stage=plan["rolled_route"], last_moon=game.clan.age)
    state["npc_origin_resume"] = dict(
        id=row["id"], rolled_route=plan["rolled_route"], moon=game.clan.age
    )
    finish(state, row, "npc_original_route_resumed", game)
    return "npc_original_route_resumed", False
