from . import vengeance_clans as vclans
from copy import deepcopy
from . import mentorship, spirit_loss, encounters, vengeance_assault

FIELDS = ("pending_player_influence", "pending_player_plot")
QUEUE = "pending_npc_infiltration"


def validate(state, plan, field, game):
    kind = "influence" if field == FIELDS[0] else "plot"
    mentorship.require(
        field in FIELDS
        and isinstance(plan, dict)
        and plan.get("player_id") == state["villain_id"]
        and plan.get("trial_key") == state["trial_key"]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and type(plan.get("revision", 0)) is int
        and plan.get("revision", 0) >= 0
        and plan.get("id")
        == state["trial_key"] + ":player-" + kind + ":" + str(plan["moon"])
        and isinstance(plan.get("group"), str)
        and plan["group"] == state.get("foreign_group")
        and plan.get("role") in ("leader", "deputy"),
        "The preserved infiltration proposal needs review",
    )
    target = plan.get("official_id" if field == FIELDS[0] else "victim_id")
    mentorship.require(
        isinstance(target, str) and target != state["villain_id"],
        "The preserved target identity needs review",
    )
    if field == FIELDS[0]:
        mentorship.require(
            isinstance(plan.get("clan_name"), str), "The saved Clan name needs review"
        )


def context(state, plan, field, villain, owner, game):
    from . import vengeance_player_influence as influence, vengeance_player_plot as plot

    matches = [
        c
        for c in vclans.destinations(state, game)
        if vclans.group(c, game) == plan["group"]
    ]
    mentorship.require(
        len(matches) <= 1, "The infiltration Clan identity is duplicated"
    )
    if field == FIELDS[0]:
        target, eligible = influence.context(state, villain, plan, owner, game)
    else:
        target, leader, deputy, eligible = plot.context(
            state, villain, plan, owner, game
        )
    return target, bool(matches and eligible)


def cache_guard(state, plan, owner, game, *, retire=False, reason="target_unavailable"):
    from . import vengeance_foreign as foreign

    cached = state.get("pending_foreign_plot")
    if cached is None:
        return
    villain = owner.all_cats.get(state["villain_id"])
    foreign.validate_pending(state, villain, owner, game, allow_unavailable=True)
    mentorship.require(
        cached["victim"] == plan["victim_id"],
        "The cached plot names a different victim",
    )
    target = owner.all_cats.get(cached["victim"])
    if target and cached["id"] in (target.history.beginning or {}).get(
        "brook_foreign_plot_results", {}
    ):
        setattr(game, encounters.FAILED, game.clan)
        raise RuntimeError(
            "The saved plot already has applied consequences. Reload the last save before continuing."
        )
    if retire:
        state.setdefault("superseded_foreign_plots", []).append(
            dict(plan=deepcopy(cached), reason=reason, moon=game.clan.age)
        )
        del state["pending_foreign_plot"]


def prepare(state, field, plan, villain, owner, game):
    validate(state, plan, field, game)
    if state["stage"] != "infiltrating":
        return None, "stage_changed_needs_review"
    if field == FIELDS[1]:
        cache_guard(state, plan, owner, game)
    target, eligible = context(state, plan, field, villain, owner, game)
    if not eligible:
        if field == FIELDS[1]:
            cache_guard(state, plan, owner, game, retire=True)
        return None, "infiltration_no_longer_available"
    if plan["player_id"] == game.clan.your_cat.ID:
        fresh = dict(plan)
        if field == FIELDS[0]:
            fresh["clan_name"] = str(
                next(
                    c
                    for c in vclans.destinations(state, game)
                    if vclans.group(c, game) == plan["group"]
                ).name
            )
        return (fresh, "infiltration_name_changed") if fresh != plan else (None, None)
    mentorship.require(
        QUEUE not in state, "Another preserved infiltration intent needs review"
    )
    state[QUEUE] = dict(
        id=plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
        source_field=field,
        proposal=deepcopy(plan),
        queued_moon=game.clan.age,
    )
    return None, "queued_npc_intent"


def advance(villain, key, owner, game, rng, *, record=None):
    from . import (
        vengeance_asylum as asylum,
        vengeance_foreign as foreign,
        vengeance_player_plot as plot,
    )
    from .vengeance_handoff import finish

    state = vengeance_assault.owned(villain, key, owner, game)
    row = state.get(QUEUE)
    if row is None:
        return False
    mentorship.require(
        isinstance(row, dict) and row.get("source_field") in FIELDS,
        "The saved infiltration handoff needs review",
    )
    field = row["source_field"]
    plan = row.get("proposal")
    validate(state, plan, field, game)
    mentorship.require(
        type(row.get("queued_moon")) is int
        and plan["moon"] <= row["queued_moon"] <= game.clan.age
        and row.get("id") == plan["id"] + ":handoff:" + str(plan.get("revision", 0))
        and state["stage"] == "infiltrating",
        "The preserved infiltration context changed",
    )
    mentorship.require(
        not any(state.get(f) for f in FIELDS),
        "Another infiltration choice needs review",
    )
    if field == FIELDS[1]:
        cache_guard(state, plan, owner, game)

    def operation(state, owner, game, rng, callback):
        row = state.pop(QUEUE)
        plan = row["proposal"]
        if row["id"] in state.get("npc_handoff_results", {}):
            return True
        target, eligible = context(state, plan, field, villain, owner, game)
        if not eligible:
            if field == FIELDS[1]:
                cache_guard(state, plan, owner, game, retire=True)
            finish(state, row, "infiltration_no_longer_available", game)
            return True
        if villain is game.clan.your_cat:
            fresh = dict(
                plan, revision=plan.get("revision", 0) + 1, source_handoff_id=row["id"]
            )
            if field == FIELDS[0]:
                fresh["clan_name"] = str(
                    next(
                        c
                        for c in vclans.destinations(state, game)
                        if vclans.group(c, game) == plan["group"]
                    ).name
                )
            state[field] = fresh
            state["last_moon"] = game.clan.age
            finish(state, row, "player_consent_required", game)
            return True
        if field == FIELDS[0]:
            officials = [
                c
                for c in owner.all_cats_list
                if c is not villain
                and not c.dead
                and str(c.status.group_ID) == plan["group"]
                and str(c.status.rank) in ("leader", "deputy")
            ]
            asylum.rules.influence_attempt(
                state, villain, target, officials, owner, game, rng, callback
            )
        else:
            leader, deputy, officials = plot.actors(state, owner)
            foreign.rules.resolve_plot(
                state, villain, leader, deputy, officials, owner, game, rng, callback
            )
        state = vengeance_assault.owned(villain, key, owner, game)
        finish(state, row, "npc_infiltration_resolved", game)
        return True

    controller = asylum if field == FIELDS[0] else foreign
    return controller.run(villain, key, owner, game, rng, operation, record=record)
