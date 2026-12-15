from copy import deepcopy
from . import mentorship, spirit_loss, vengeance_assault

FIELDS = ("pending_player_recruitment", "pending_player_recruiter")
QUEUE = "pending_npc_recruitment"


def target_id(plan, field):
    return plan["player_id"] if field == FIELDS[0] else plan["recruit_id"]


def validate(state, plan, field, game):
    mentorship.require(
        field in FIELDS
        and isinstance(plan, dict)
        and isinstance(plan.get("player_id"), str)
        and plan.get("trial_key") == state["trial_key"]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0,
        "The preserved recruitment proposal needs review",
    )
    if field == FIELDS[0]:
        mentorship.require(
            plan.get("kind") == "recruitment"
            and plan.get("villain_id") == state["villain_id"]
            and plan.get("id")
            == state["trial_key"]
            + ":recruit:"
            + str(plan["moon"])
            + ":"
            + plan["player_id"]
            and plan["player_id"] != state["villain_id"],
            "The preserved alliance offer identity changed",
        )
    else:
        mentorship.require(
            plan["player_id"] == state["villain_id"]
            and isinstance(plan.get("recruit_id"), str)
            and plan["recruit_id"] != state["villain_id"]
            and plan.get("id")
            == state["trial_key"]
            + ":player-recruiter:"
            + str(plan["moon"])
            + ":"
            + plan["recruit_id"],
            "The preserved recruiting opportunity identity changed",
        )


def eligible(state, villain, target, owner, game):
    from .vengeance_rules import vengeance_recruits
    from .vengeance_assault_rules import brook_vengeance_snapshot
    from .vengeance_recruitment import refusals

    available = lambda cat: (
        cat is not None and not cat.dead and not cat.faded and not spirit_loss.lost(cat)
    )
    if not available(villain) or not available(target):
        return False
    groups = {"1", *[str(c.group_ID) for c in game.clan.all_other_clans]}
    candidates = {
        c["id"]
        for c in vengeance_recruits(
            [brook_vengeance_snapshot(c) for c in owner.all_cats_list],
            groups,
            villain.ID,
        )
    }
    return (
        target.ID in candidates
        and target.ID not in state["recruit_ids"]
        and target.ID not in refusals(state, game.clan.age)
    )


def prepare(state, field, plan, villain, owner, game):
    validate(state, plan, field, game)
    if state["stage"] != "recruiting":
        return "stage_changed_needs_review"
    if not eligible(
        state, villain, owner.all_cats.get(target_id(plan, field)), owner, game
    ):
        return "recruitment_no_longer_available"
    if plan["player_id"] == game.clan.your_cat.ID:
        return None
    mentorship.require(QUEUE not in state, "Another preserved recruitment needs review")
    state[QUEUE] = dict(
        id=plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        source_field=field,
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
    )
    return "queued_npc_intent"


def advance(villain, key, owner, game, rng, *, record=None):
    from . import (
        vengeance_direct as direct,
        vengeance_recruitment as offer,
        vengeance_player_recruiter as recruiter,
    )
    from .vengeance_handoff import finish, renewed

    state = vengeance_assault.owned(villain, key, owner, game)
    row = state.get(QUEUE)
    if row is None:
        return False
    mentorship.require(
        isinstance(row, dict) and row.get("source_field") in FIELDS,
        "The saved recruitment handoff needs review",
    )
    plan = row.get("proposal")
    validate(state, plan, row["source_field"], game)
    mentorship.require(
        type(row.get("queued_moon")) is int
        and plan["moon"] <= row["queued_moon"] <= game.clan.age
        and row.get("id") == plan["id"] + ":handoff:" + str(plan.get("revision", 0))
        and state["stage"] == "recruiting",
        "The preserved recruitment context changed",
    )
    mentorship.require(
        not any(state.get(f) for f in FIELDS), "Another recruitment choice needs review"
    )

    def operation(state, owner, game, rng, callback):
        row = state.pop(QUEUE)
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        target = owner.all_cats.get(target_id(plan, row["source_field"]))
        if not eligible(state, villain, target, owner, game):
            finish(state, row, "recruitment_no_longer_available", game)
            return True
        if game.clan.your_cat is villain:
            recruiter.propose(state, villain, target, game)
            renewed(state, FIELDS[1], row)
            finish(state, row, "player_recruiter_consent_required", game)
            return True
        if game.clan.your_cat is target:
            offer.propose(state, villain, target, game)
            renewed(state, FIELDS[0], row)
            finish(state, row, "player_recruit_consent_required", game)
            return True
        direct.rules.recruit_attempt(state, villain, target, game, callback)
        state["last_moon"] = game.clan.age
        finish(state, row, "npc_recruitment_resolved", game)
        return True

    return direct.run(villain, key, owner, game, rng, operation, record=record)
