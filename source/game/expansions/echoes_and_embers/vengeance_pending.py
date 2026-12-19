from . import vengeance_clans as vclans
from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault

MARKER = "_ww_vengeance_pending_review"
STAGES = {
    "pending_player_asylum_response": ("seeking_asylum",),
    "pending_player_origin": ("awaiting_player_origin",),
    "pending_player_recruitment": ("recruiting",),
    "pending_player_recruiter": ("recruiting",),
    "pending_player_asylum": ("seeking_asylum",),
    "pending_player_influence": ("infiltrating",),
    "pending_player_plot": ("infiltrating",),
    "pending_player_office": ("awaiting_foreign_succession", "foreign_leader"),
    "pending_player_extra": (
        "recruiting",
        "seeking_asylum",
        "infiltrating",
        "foreign_leader",
    ),
    "pending_player_assault": ("assault_ready",),
    "pending_player_aid": ("occupation",),
}


def audit(owner, game):
    rows = []
    player = game.clan.your_cat
    for villain in mentorship.population(owner):
        registry = vengeance_origin.registry(villain, game.clan.age)
        if registry is None:
            continue
        for key, state in sorted(registry["campaigns"].items()):
            for field, stages in STAGES.items():
                plan = state.get(field)
                if plan is None:
                    continue
                mentorship.require(
                    isinstance(plan, dict) and isinstance(plan.get("player_id"), str),
                    "The pending choice needs review",
                )
                actor = owner.all_cats.get(plan["player_id"])
                status = (
                    "needs_handoff"
                    if plan["player_id"] != player.ID
                    else "wrong_stage"
                    if state["stage"] not in stages
                    else "unavailable_actor"
                    if actor is None
                    or actor.dead
                    or actor.faded
                    or spirit_loss.lost(actor)
                    else "current_player"
                )
                rows.append(
                    dict(
                        villain_id=villain.ID,
                        trial_key=key,
                        field=field,
                        player_id=plan["player_id"],
                        status=status,
                    )
                )
            pending_families = state.get("pending_escape_choices", {})
            mentorship.require(
                isinstance(pending_families, dict),
                "The pending family choices need review",
            )
            for escape_key, plan in sorted(pending_families.items()):
                mentorship.require(
                    isinstance(plan, dict), "The pending family choice needs review"
                )
                rows.append(
                    dict(
                        villain_id=villain.ID,
                        trial_key=key,
                        field="pending_escape_choices",
                        proposal_id=escape_key,
                        player_id=plan.get("control_id"),
                        status="current_player"
                        if plan.get("control_id") == player.ID
                        else "npc_continuation_queued"
                        if plan.get("control_id") is None
                        else "needs_handoff",
                    )
                )
            for field in (
                "pending_npc_assault",
                "pending_npc_aid",
                "pending_npc_recruitment",
                "pending_npc_asylum",
                "pending_npc_infiltration",
                "pending_npc_office",
                "pending_npc_extra",
                "pending_npc_origin",
            ):
                queued = state.get(field)
                if queued is None:
                    continue
                mentorship.require(
                    isinstance(queued, dict)
                    and isinstance(queued.get("proposal"), dict),
                    "The NPC intent needs review",
                )
                rows.append(
                    dict(
                        villain_id=villain.ID,
                        trial_key=key,
                        field=field,
                        player_id=queued["proposal"].get("player_id"),
                        status="npc_continuation_queued",
                        proposal_id=queued["proposal"].get("id"),
                    )
                )
    return rows


def membership(previous, current):
    mentorship.require(
        isinstance(previous, list)
        and all(isinstance(i, str) for i in previous)
        and len(previous) == len(set(previous)),
        "The saved participant list needs review",
    )
    return list(previous) if set(previous) == set(current) else current


def no_applied_receipts(state, prefix, owner, game):
    from .vengeance_casualties import KEY

    applied = prefix in state.get("applied_battles", [])
    for cat in owner.all_cats_list:
        ledger = (cat.history.beginning or {}).get(KEY, {})
        mentorship.require(
            isinstance(ledger, dict), "The saved casualty receipts need review"
        )
        applied = applied or any(
            key == prefix or key.startswith(prefix + ":") for key in ledger
        )
    if applied:
        setattr(game, encounters.FAILED, game.clan)
        raise RuntimeError(
            "The saved battle already has applied consequences. Reload the last save before continuing."
        )


def retire_assault_cache(state, owner, game, reason):
    plan = state.get("pending_battle")
    if plan is None:
        return
    mentorship.require(
        isinstance(plan, dict)
        and type(plan.get("moon")) is int
        and type(plan.get("attacker_won")) is bool,
        "The saved battle plan needs review",
    )
    no_applied_receipts(state, vengeance_assault.battle_key(state, plan), owner, game)
    state.setdefault("superseded_battle_plans", []).append(
        dict(plan=deepcopy(plan), reason=reason, moon=game.clan.age)
    )
    del state["pending_battle"]


def retire_aid_cache(state, row, owner, game, reason):
    prefix = (
        "aid:"
        + state["trial_key"]
        + ":"
        + str(row["moon"])
        + ":"
        + row["destination_group"]
    )
    if row.get("trip"):
        from .vengeance_aid_travel import identity

        prefix = "aid:" + identity(state, row)
    no_applied_receipts(state, prefix, owner, game)
    if "battle" in row:
        state.setdefault("superseded_aid_contexts", []).append(
            dict(
                request_moon=row["moon"],
                destination_group=row["destination_group"],
                battle=deepcopy(row["battle"]),
                reason=reason,
                moon=game.clan.age,
            )
        )
        del row["battle"]


def reconcile(villain, trial_key, owner, game, *, record=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .vengeance_direct import emit

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.require(
        not getattr(game, MARKER, False), "Pending decisions are already being reviewed"
    )
    cats = mentorship.population(owner)
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    fields = [
        f
        for f in (
            "pending_npc_origin",
            "pending_player_origin",
            "pending_player_assault",
            "pending_player_aid",
            "pending_player_recruitment",
            "pending_player_recruiter",
            "pending_player_asylum",
            "pending_player_asylum_response",
            "pending_player_influence",
            "pending_player_plot",
            "pending_player_office",
            "pending_player_extra",
        )
        if f in state
    ]
    if state.get("pending_escape_choices"):
        fields.insert(0, "__family_escapes__")
    if "pending_npc_infiltration" in state:
        fields.insert(0, "pending_npc_infiltration")
    elif state.get("pending_foreign_plot") and "pending_player_plot" not in state:
        fields.insert(0, "__foreign_plot_cache__")
    ending = ending_reason(villain, state, game, owner)
    if not fields and ending is None:
        return dict(changed=False, issues=[])
    histories = [(c, c.history.beginning, deepcopy(c.history.beginning)) for c in cats]
    events = game.cur_events_list
    feed = list(events)
    native = random.getstate()
    flag = switch_get_value(Switch.saved_clan)
    frame = spirit_loss.frame(game)
    issues = []
    changed = False
    setattr(game, MARKER, True)
    setattr(game, encounters.BUSY, True)

    def publish(field, old, reason, replacement=None, *, notify=True):
        nonlocal changed
        state.setdefault("retired_player_choices", []).append(
            dict(field=field, proposal=deepcopy(old), reason=reason, moon=game.clan.age)
        )
        if replacement is None:
            del state[field]
        else:
            revision = old.get("revision", 0)
            mentorship.require(
                type(revision) is int and revision >= 0,
                "The pending revision needs review",
            )
            replacement.update(revision=revision + 1, reviewed_moon=game.clan.age)
            state[field] = replacement
        recipients = [game.clan.your_cat] if notify else []
        details = dict(
            field=field,
            proposal_id=old.get("id"),
            reason=reason,
            private_to_conspirators=True,
        )
        if record is None:
            emit(
                game,
                recipients,
                game.clan.age,
                vclans.name(state, game),
                "vengeance_choice_context_changed",
                "The circumstances of a pending vengeance decision changed.",
                details,
            )
        else:
            record(
                recipients,
                game.clan.age,
                vclans.name(state, game),
                "vengeance_choice_context_changed",
                "The circumstances of a pending vengeance decision changed.",
                details,
            )
        changed = True

    try:
        if ending is not None:
            close_story(state, villain, owner, game, ending, record)
            mentorship.require(
                spirit_loss.frame(game) == frame, "The story closure context changed"
            )
            switch_set_value(Switch.saved_clan, False)
            return dict(changed=True, issues=[])
        for field in fields:
            if field in ("pending_npc_infiltration", "__foreign_plot_cache__"):
                from . import (
                    vengeance_infiltration_handoff as handoff,
                    vengeance_player_plot as plot,
                )

                if field == "pending_npc_infiltration":
                    row = state[field]
                    mentorship.require(
                        isinstance(row, dict)
                        and row.get("source_field") in handoff.FIELDS,
                        "The saved infiltration handoff needs review",
                    )
                    source = row["source_field"]
                    plan = row.get("proposal")
                    handoff.validate(state, plan, source, game)
                    mentorship.require(
                        type(row.get("queued_moon")) is int
                        and plan["moon"] <= row["queued_moon"] <= game.clan.age
                        and row.get("id")
                        == plan["id"] + ":handoff:" + str(plan.get("revision", 0)),
                        "The retained infiltration chronology needs review",
                    )
                    if source == handoff.FIELDS[1]:
                        handoff.cache_guard(state, plan, owner, game)
                    _, eligible = handoff.context(
                        state, plan, source, villain, owner, game
                    )
                    if state["stage"] == "infiltrating" and eligible:
                        continue
                    if source == handoff.FIELDS[1]:
                        handoff.cache_guard(state, plan, owner, game, retire=True)
                    publish(
                        field,
                        row,
                        "infiltration_no_longer_available",
                        notify=plan["player_id"] == game.clan.your_cat.ID,
                    )
                    state["last_moon"] = game.clan.age
                else:
                    cached = state["pending_foreign_plot"]
                    mentorship.require(
                        isinstance(cached, dict)
                        and isinstance(cached.get("victim"), str),
                        "The cached plot needs review",
                    )
                    plan = dict(victim_id=cached["victim"])
                    handoff.cache_guard(state, plan, owner, game)
                    leader, deputy, _ = plot.actors(state, owner)
                    target = leader if deputy is villain else deputy
                    eligible = (
                        state["stage"] == "infiltrating"
                        and target is not None
                        and target.ID == cached["victim"]
                        and not target.faded
                        and not spirit_loss.lost(target)
                    )
                    if eligible:
                        continue
                    handoff.cache_guard(state, plan, owner, game, retire=True)
                    state["last_moon"] = game.clan.age
                    changed = True
                continue
            if field == "__family_escapes__":
                from .vengeance_escape_lifecycle import reconcile as reconcile_escapes

                changed = (
                    reconcile_escapes(state, villain, owner, game, record) or changed
                )
                continue
            if field == "pending_npc_origin":
                from .vengeance_origin_handoff import complete as complete_origin

                row = state[field]
                reason, notify = complete_origin(state, row, villain, owner, game)
                publish(field, row["proposal"], reason, notify=notify)
                continue
            plan = state[field]
            mentorship.require(
                isinstance(plan, dict) and isinstance(plan.get("player_id"), str),
                "The saved pending decision needs review",
            )
            if field == "pending_player_origin":
                from .vengeance_origin_handoff import prepare as prepare_origin

                reason = prepare_origin(state, plan, villain, owner, game)
                if reason is None:
                    continue
                if reason == "stage_changed_needs_review":
                    issues.append(dict(field=field, reason=reason))
                    continue
                if reason == "queued_npc_intent":
                    state.setdefault("control_handoffs", []).append(
                        dict(
                            field=field,
                            proposal_id=plan.get("id"),
                            revision=plan.get("revision", 0),
                            from_player_id=plan["player_id"],
                            to_player_id=game.clan.your_cat.ID,
                            moon=game.clan.age,
                            disposition=reason,
                        )
                    )
                publish(
                    field,
                    plan,
                    reason,
                    notify=plan["player_id"] == game.clan.your_cat.ID,
                )
                continue
            if field == "pending_player_extra":
                from .vengeance_extra_handoff import prepare as prepare_extra

                fresh, reason = prepare_extra(state, plan, villain, owner, game)
                if reason is None:
                    continue
                if reason == "queued_npc_intent":
                    state.setdefault("control_handoffs", []).append(
                        dict(
                            field=field,
                            proposal_id=plan.get("id"),
                            revision=plan.get("revision", 0),
                            from_player_id=plan["player_id"],
                            to_player_id=game.clan.your_cat.ID,
                            moon=game.clan.age,
                            disposition=reason,
                        )
                    )
                publish(
                    field,
                    plan,
                    reason,
                    fresh,
                    notify=plan["player_id"] == game.clan.your_cat.ID,
                )
                continue
            if field == "pending_player_office":
                from .vengeance_office_handoff import prepare as prepare_office

                fresh, reason = prepare_office(state, plan, villain, owner, game)
                if reason is None:
                    continue
                if reason == "stage_changed_needs_review":
                    issues.append(dict(field=field, reason=reason))
                    continue
                if reason == "queued_npc_intent":
                    state.setdefault("control_handoffs", []).append(
                        dict(
                            field=field,
                            proposal_id=plan.get("id"),
                            revision=plan.get("revision", 0),
                            from_player_id=plan["player_id"],
                            to_player_id=game.clan.your_cat.ID,
                            moon=game.clan.age,
                            disposition=reason,
                        )
                    )
                publish(
                    field,
                    plan,
                    reason,
                    fresh,
                    notify=plan["player_id"] == game.clan.your_cat.ID,
                )
                continue
            if field in ("pending_player_influence", "pending_player_plot"):
                from .vengeance_infiltration_handoff import (
                    prepare as prepare_infiltration,
                )

                fresh, reason = prepare_infiltration(
                    state, field, plan, villain, owner, game
                )
                if reason is None:
                    continue
                if reason == "stage_changed_needs_review":
                    issues.append(dict(field=field, reason=reason))
                    continue
                if reason == "queued_npc_intent":
                    state.setdefault("control_handoffs", []).append(
                        dict(
                            field=field,
                            proposal_id=plan.get("id"),
                            revision=plan.get("revision", 0),
                            from_player_id=plan["player_id"],
                            to_player_id=game.clan.your_cat.ID,
                            moon=game.clan.age,
                            disposition=reason,
                        )
                    )
                publish(
                    field,
                    plan,
                    reason,
                    fresh,
                    notify=plan["player_id"] == game.clan.your_cat.ID,
                )
                continue
            if field in ("pending_player_asylum", "pending_player_asylum_response"):
                from .vengeance_asylum_handoff import prepare as prepare_asylum

                fresh, reason = prepare_asylum(state, field, plan, villain, owner, game)
                if reason is None:
                    continue
                if reason == "stage_changed_needs_review":
                    issues.append(dict(field=field, reason=reason))
                    continue
                if reason == "queued_npc_intent":
                    state.setdefault("control_handoffs", []).append(
                        dict(
                            field=field,
                            proposal_id=plan.get("id"),
                            revision=plan.get("revision", 0),
                            from_player_id=plan["player_id"],
                            to_player_id=game.clan.your_cat.ID,
                            moon=game.clan.age,
                            disposition=reason,
                        )
                    )
                publish(
                    field,
                    plan,
                    reason,
                    fresh,
                    notify=plan["player_id"] == game.clan.your_cat.ID,
                )
                continue
            if field in ("pending_player_recruitment", "pending_player_recruiter"):
                from .vengeance_recruitment_handoff import (
                    prepare as prepare_recruitment,
                )

                reason = prepare_recruitment(state, field, plan, villain, owner, game)
                if reason is None:
                    continue
                if reason == "stage_changed_needs_review":
                    issues.append(dict(field=field, reason=reason))
                    continue
                if reason == "queued_npc_intent":
                    state.setdefault("control_handoffs", []).append(
                        dict(
                            field=field,
                            proposal_id=plan.get("id"),
                            revision=plan.get("revision", 0),
                            from_player_id=plan["player_id"],
                            to_player_id=game.clan.your_cat.ID,
                            moon=game.clan.age,
                            disposition=reason,
                        )
                    )
                publish(
                    field,
                    plan,
                    reason,
                    notify=plan["player_id"] == game.clan.your_cat.ID,
                )
                continue
            from .vengeance_handoff import validate_plan

            validate_plan(state, plan, field, game)
            if plan["player_id"] != game.clan.your_cat.ID:
                from .vengeance_handoff import prepare

                fresh, reason = prepare(state, field, plan, villain, owner, game)
                if reason == "stage_changed_needs_review":
                    issues.append(dict(field=field, reason=reason))
                    continue
                state.setdefault("control_handoffs", []).append(
                    dict(
                        field=field,
                        proposal_id=plan.get("id"),
                        revision=plan.get("revision", 0),
                        from_player_id=plan["player_id"],
                        to_player_id=game.clan.your_cat.ID,
                        moon=game.clan.age,
                        disposition=reason,
                    )
                )
                publish(field, plan, reason, fresh, notify=fresh is not None)
                continue
            player = game.clan.your_cat
            if field == "pending_player_assault":
                from .vengeance_player_assault import sides

                if state["stage"] != "assault_ready":
                    issues.append(
                        dict(field=field, reason="stage_changed_needs_review")
                    )
                    continue
                attackers, defenders = sides(state, owner, game)
                available = (
                    not player.dead
                    and not player.faded
                    and not spirit_loss.lost(player)
                    and any(c["id"] == player.ID for c in attackers)
                )
                if not available:
                    retire_assault_cache(state, owner, game, "player_unavailable")
                    publish(field, plan, "player_unavailable")
                    continue
                if player is villain and vclans.local(player, state):
                    retire_assault_cache(state, owner, game, "owner_returned_home")
                    publish(field, plan, "owner_returned_home")
                    state.update(stage="ended", last_moon=game.clan.age)
                    continue
                if len(attackers) < 2 or not defenders:
                    retire_assault_cache(state, owner, game, "insufficient_forces")
                    publish(field, plan, "insufficient_forces")
                    state.update(stage="defeated", last_moon=game.clan.age)
                    continue
                fresh = dict(
                    plan,
                    attackers=membership(
                        plan["attackers"], [c["id"] for c in attackers]
                    ),
                    defenders=membership(
                        plan["defenders"], [c["id"] for c in defenders]
                    ),
                    clan_name=str(vclans.name(state, game)),
                )
                if fresh != plan:
                    retire_assault_cache(state, owner, game, "assault_context_changed")
                    publish(field, plan, "assault_context_changed", fresh)
            else:
                from .vengeance_player_aid import request_for, parties

                mentorship.require(
                    plan.get("kind") in ("petition", "response", "march", "battle"),
                    "The pending aid kind needs review",
                )
                if (
                    state["stage"] != "occupation"
                    or vclans.officer(state, owner, game) is not villain
                    or villain.dead
                ):
                    publish(field, plan, "occupation_ended")
                    continue
                matches = [
                    c
                    for c in vclans.destinations(state, game)
                    if vclans.group(c, game) == plan.get("destination_group")
                ]
                mentorship.require(
                    len(matches) <= 1, "The neighboring Clan identity is duplicated"
                )
                destination = matches[0] if matches else None
                if destination is None:
                    publish(field, plan, "destination_unavailable")
                    continue
                fresh = dict(plan, destination_name=str(destination.name))
                unavailable = player.dead or player.faded or spirit_loss.lost(player)
                if plan["kind"] == "petition":
                    from .vengeance_aid_travel import can_depart

                    eligible = (
                        not unavailable
                        and player.ID == plan["petitioner_id"]
                        and can_depart(player, state, owner, game)
                        and player.moons >= 6
                    )
                    eligible = (
                        eligible
                        and player.ID
                        not in {state["villain_id"], *state["recruit_ids"]}
                        and str(player.personality.trait).lower()
                        in ("compassionate", "righteous", "loyal")
                    )
                    if not eligible or any(
                        r["petitioner_id"] == player.ID
                        for r in state.get("aid_requests", [])
                    ):
                        publish(field, plan, "petition_no_longer_available")
                        continue
                else:
                    row = request_for(state, plan)
                    if row is None or row["stage"] != "pending":
                        publish(field, plan, "aid_request_no_longer_pending")
                        continue
                    petitioner = owner.all_cats.get(plan["petitioner_id"])
                    if (
                        petitioner is None
                        or petitioner.dead
                        or petitioner.faded
                        or spirit_loss.lost(petitioner)
                    ):
                        retire_aid_cache(
                            state, row, owner, game, "petitioner_unavailable"
                        )
                        publish(field, plan, "petitioner_unavailable")
                        continue
                    if plan["kind"] == "response":
                        leaders = [
                            c
                            for c in cats
                            if not c.dead
                            and str(c.status.group_ID) == plan["destination_group"]
                            and str(c.status.rank) == "leader"
                        ]
                        from .vengeance_aid_travel import audience

                        if (
                            unavailable
                            or leaders != [player]
                            or "accepted" in row
                            or not audience(state, row, owner, game)
                            or not player.in_camp
                            or player.not_working()
                        ):
                            publish(field, plan, "leader_response_no_longer_available")
                            continue
                    elif plan["kind"] == "march":
                        from . import vengeance_relief_travel as force

                        if (
                            unavailable
                            or row.get("accepted") is not True
                            or not force.offer(state, row, player, owner, game)
                        ):
                            publish(field, plan, "relief_travel_no_longer_available")
                            continue
                        fresh.update(
                            force_id=row["force"]["id"],
                            force_roster=list(row["force"]["roster"]),
                        )
                    else:
                        if row.get("accepted") is not True:
                            publish(field, plan, "relief_not_accepted")
                            continue
                        loyal, occupiers = parties(
                            state, owner, destination, game, request=row
                        )
                        if unavailable or player not in loyal:
                            retire_aid_cache(
                                state, row, owner, game, "player_unavailable"
                            )
                            publish(field, plan, "player_unavailable")
                            continue
                        if not loyal or not occupiers:
                            retire_aid_cache(
                                state, row, owner, game, "relief_forces_unavailable"
                            )
                            publish(field, plan, "relief_forces_unavailable")
                            row["stage"] = "cancelled"
                            continue
                        fresh.update(
                            loyal=membership(plan["loyal"], [c.ID for c in loyal]),
                            occupiers=membership(
                                plan["occupiers"], [c.ID for c in occupiers]
                            ),
                        )
                        if fresh != plan:
                            retire_aid_cache(
                                state, row, owner, game, "relief_context_changed"
                            )
                if fresh != plan:
                    publish(field, plan, "aid_context_changed", fresh)
        mentorship.require(
            spirit_loss.frame(game) == frame,
            "The pending-choice context changed during review",
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        return dict(changed=changed, issues=issues)
    except BaseException:
        for cat, original, value in histories:
            if isinstance(original, dict):
                original.clear()
                original.update(value)
            cat.history.beginning = original
        events[:] = feed
        game.cur_events_list = events
        random.setstate(native)
        if spirit_loss.frame(game) == frame:
            switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, MARKER)
        delattr(game, encounters.BUSY)


CLOSED_STAGES = frozenset(("abandoned", "ended", "defeated", "exposed", "liberated"))


def ending_reason(villain, state, game, owner):
    stage = state["stage"]
    if stage in CLOSED_STAGES:
        return (
            "story_already_closed"
            if any(key.startswith("pending_") and value for key, value in state.items())
            else None
        )
    if villain.dead or villain.faded or spirit_loss.lost(villain):
        return "owner_unavailable"
    if stage == "occupation":
        if vclans.officer(state, owner, game) is not villain or not vclans.local(
            villain, state
        ):
            return "occupation_ended"
    elif stage in ("infiltrating", "awaiting_foreign_succession", "foreign_leader"):
        if str(villain.status.group_ID) != state.get("foreign_group"):
            return "adopted_clan_left"
        if stage == "foreign_leader" and str(villain.status.rank) != "leader":
            return "foreign_office_lost"
    elif stage in (
        "recruiting",
        "assault_ready",
        "seeking_asylum",
        "awaiting_player_origin",
    ):
        if vclans.local(villain, state):
            return "owner_returned_home"
    return None


def close_story(state, villain, owner, game, reason, record):

    from .vengeance_direct import emit

    proposals = {
        key: deepcopy(value)
        for key, value in state.items()
        if key.startswith("pending_")
    }
    mentorship.require(
        all(isinstance(value, dict) for value in proposals.values()),
        "The closing story proposals need review",
    )
    families = state.get("pending_escape_choices", {})
    from .vengeance_escape_lifecycle import inspect

    for key, plan in families.items():
        inspect(state, key, plan, owner, game)
    retire_assault_cache(state, owner, game, reason)
    requests = state.get("aid_requests", [])
    mentorship.require(
        isinstance(requests, list), "The closing aid requests need review"
    )
    for row in requests:
        mentorship.require(
            isinstance(row, dict)
            and row.get("stage")
            in (
                "travelling",
                "pending",
                "cancelled",
                "refused",
                "liberated",
                "defeated",
            )
            and isinstance(row.get("destination_group"), str)
            and isinstance(row.get("petitioner_id"), str)
            and type(row.get("moon")) is int
            and 0 <= row["moon"] <= game.clan.age,
            "The closing aid request needs review",
        )
        if row["stage"] == "pending":
            retire_aid_cache(state, row, owner, game, reason)
    plot = state.get("pending_foreign_plot")
    if plot is not None:
        mentorship.require(
            isinstance(plot.get("id"), str) and isinstance(plot.get("victim"), str),
            "The closing plot needs review",
        )
        target = owner.all_cats.get(plot["victim"])
        ledger = (
            (target.history.beginning or {}).get("brook_foreign_plot_results", {})
            if target
            else {}
        )
        mentorship.require(
            isinstance(ledger, dict), "The closing plot receipts need review"
        )
        if plot["id"] in ledger:
            setattr(game, encounters.FAILED, game.clan)
            raise RuntimeError(
                "The saved plot already has applied consequences. Reload the last save before continuing."
            )
    from integration.quarter_moon.clock import Calendar

    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    closure = dict(
        reason=reason,
        previous_stage=state["stage"],
        moon=game.clan.age,
        tick=clock.tick,
        proposals=proposals,
        pending_aid_requests=deepcopy(
            [row for row in requests if row["stage"] == "pending"]
        ),
    )
    if "war_pending" in state:
        closure["previous_war_pending"] = state["war_pending"]
        state["war_pending"] = False
    state.setdefault("lifecycle_closures", []).append(closure)
    for key in proposals:
        state.pop(key, None)
    for row in requests:
        if row["stage"] in ("travelling", "pending"):
            row.update(stage="cancelled", cancelled_reason=reason)
            from .vengeance_aid_travel import returning

            returning(state, row, game, reason=reason)
        from .vengeance_relief_travel import returning as return_force

        return_force(state, row, game, reason=reason)
    if state["stage"] not in CLOSED_STAGES:
        state["stage"] = "ended"
    state["last_moon"] = game.clan.age
    state.pop("controller_hold", None)
    player = game.clan.your_cat
    notify = villain is player or any(
        value.get("player_id") == player.ID
        or isinstance(value.get("proposal"), dict)
        and value["proposal"].get("player_id") == player.ID
        or key == "pending_escape_choices"
        and any(
            isinstance(plan, dict) and plan.get("control_id") == player.ID
            for plan in value.values()
        )
        for key, value in proposals.items()
    )
    if notify:
        callback = (
            (lambda *args, **kwargs: emit(game, *args, **kwargs))
            if record is None
            else record
        )
        callback(
            [player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_story_ended",
            "The circumstances of this vengeance story have ended its unfinished decisions.",
            dict(
                reason=reason,
                trial_key=state["trial_key"],
                private_to_conspirators=True,
            ),
        )
