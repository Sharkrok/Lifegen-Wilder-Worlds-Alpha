from . import vengeance_clans as vclans
from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from .vengeance_direct import emit
from . import vengeance_foreign_rules as rules
from . import vengeance_asylum_rules as asylum_rules

STARTED = "_ww_vengeance_foreign_native_started"


def advance(villain, trial_key, owner, game, rng=random, *, record=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    cats = mentorship.population(owner)
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    from .vengeance_pending import reconcile

    if reconcile(villain, trial_key, owner, game)["changed"]:
        return True
    from .vengeance_pending_order import dispatch

    pending_result = dispatch(villain, trial_key, owner, game, rng, record=record)
    if pending_result is not None:
        return pending_result
    if state["stage"] not in (
        "seeking_asylum",
        "infiltrating",
        "awaiting_foreign_succession",
        "foreign_leader",
    ):
        return False
    from .vengeance_succession import ready

    if (
        state["stage"] != "foreign_leader"
        and game.clan.age <= state["last_moon"]
        and not ready(state, game)
    ):
        return False
    return run(
        villain,
        trial_key,
        owner,
        game,
        rng,
        lambda state, owner, game, rng, record: rules.vfp_month(
            state, owner, game, rng, record, asylum_rules.va_month
        ),
        record=record,
    )


def run(
    villain,
    trial_key,
    owner,
    game,
    rng,
    operation,
    *,
    record=None,
    allow_unavailable_plot=False,
):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    cats = mentorship.population(owner)
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    mentorship.require(
        state["stage"]
        in (
            "seeking_asylum",
            "infiltrating",
            "awaiting_foreign_succession",
            "foreign_leader",
        ),
        "The foreign story stage changed",
    )
    refusals = state.get("asylum_refusals", {})
    mentorship.require(
        isinstance(refusals, dict)
        and all(
            isinstance(k, str) and type(v) is int and 0 <= v <= game.clan.age
            for k, v in refusals.items()
        ),
        "The asylum refusal dates need review",
    )
    if state["stage"] in (
        "infiltrating",
        "awaiting_foreign_succession",
        "foreign_leader",
    ):
        mentorship.require(
            isinstance(state.get("foreign_group"), str)
            and type(state.get("joined_moon")) is int
            and state["started_moon"] <= state["joined_moon"] <= state["last_moon"],
            "The foreign admission record needs review",
        )
    for clan in vclans.clans(game).values():
        officials = [
            cat
            for cat in cats
            if not cat.dead
            and str(cat.status.group_ID) == vclans.group(clan, game)
            and str(cat.status.rank) in ("leader", "deputy")
        ]
        for rank in ("leader", "deputy"):
            mentorship.require(
                sum(str(cat.status.rank) == rank for cat in officials) <= 1,
                "The foreign Clan offices need review",
            )
        mentorship.require(
            all(not cat.faded and not spirit_loss.lost(cat) for cat in officials),
            "A foreign official is unavailable",
        )
    validate_pending(
        state, villain, owner, game, allow_unavailable=allow_unavailable_plot
    )
    clan = game.clan
    context = spirit_loss.frame(game)
    clan_graph = vclans.clan_graph(game)
    war = clan.war
    war_before = deepcopy(war)
    diplomacy = [(other, other.relations) for other in clan.all_other_clans]
    histories = [
        (cat, cat.history.beginning, deepcopy(cat.history.beginning)) for cat in cats
    ]
    mappings = [(cat, cat.relationships, dict(cat.relationships)) for cat in cats]
    objects = {id(rel): rel for cat in cats for rel in cat.relationships.values()}
    memo = {id(cat): cat for cat in cats}
    memo.update(objects)
    relations = [(rel, spirit_loss.object_state(rel, memo)) for rel in objects.values()]
    events = game.cur_events_list
    feed = list(events)
    flag = switch_get_value(Switch.saved_clan)
    supplied = rng.getstate()
    native = random.getstate()
    setattr(game, encounters.BUSY, True)
    setattr(game, STARTED, False)
    try:
        callback = vclans.publisher(state, game, record)
        from .vengeance_succession import story_history

        with story_history(villain):
            result = operation(state, owner, game, rng, callback)
        mentorship.require(
            spirit_loss.frame(game) == context, "The asylum context changed"
        )
        changed = (
            any(cat.history.beginning != value for cat, _, value in histories)
            or game.cur_events_list != feed
            or clan.war != war_before
            or any(other.relations != value for other, value in diplomacy)
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        return bool(result or changed)
    except BaseException:
        if getattr(game, STARTED, False) or getattr(
            game, "_ww_vengeance_asylum_native_started", False
        ):
            setattr(game, encounters.FAILED, clan)
        else:
            clan_graph.restore()
            for cat, original, value in histories:
                if isinstance(original, dict):
                    original.clear()
                    original.update(value)
                cat.history.beginning = original
            war.clear()
            war.update(war_before)
            clan.war = war
            for other, value in diplomacy:
                other.relations = value
            for rel, value in relations:
                spirit_loss.restore_object(rel, value)
            for cat, original, value in mappings:
                original.clear()
                original.update(value)
                cat.relationships = original
            events[:] = feed
            game.cur_events_list = events
            rng.setstate(supplied)
            random.setstate(native)
            if spirit_loss.frame(game) == context:
                switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, encounters.BUSY)
        delattr(game, STARTED)
        if hasattr(game, "_ww_vengeance_asylum_native_started"):
            delattr(game, "_ww_vengeance_asylum_native_started")


def validate_pending(state, villain, owner, game, *, allow_unavailable=False):
    plan = state.get("pending_foreign_plot")
    if plan is None:
        return
    mentorship.require(
        isinstance(plan, dict)
        and isinstance(plan.get("id"), str)
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and plan["id"] == state["trial_key"] + ":foreign_plot:" + str(plan["moon"])
        and type(plan.get("success")) is bool
        and type(plan.get("discovered")) is bool
        and isinstance(plan.get("victim"), str)
        and plan["victim"] != villain.ID,
        "The saved foreign plot needs review",
    )
    target = owner.all_cats.get(plan["victim"])
    mentorship.require(
        target is not None
        and (
            allow_unavailable
            or not target.faded
            and not spirit_loss.lost(target)
            and (
                target.dead or str(target.status.group_ID) == state.get("foreign_group")
            )
        ),
        "The foreign plot victim changed",
    )
    ledger = (target.history.beginning or {}).get("brook_foreign_plot_results", {})
    mentorship.require(
        isinstance(ledger, dict), "The foreign plot receipts need review"
    )
    if plan["id"] in ledger:
        row = ledger[plan["id"]]
        mentorship.require(
            isinstance(row, dict)
            and row.get("victim_id") == target.ID
            and row.get("attacker_id") == villain.ID
            and row.get("moon") == plan["moon"]
            and row.get("success") is plan["success"]
            and type(row.get("dead")) is bool,
            "The foreign plot receipt conflicts with its plan",
        )


def grant_leadership(cat, owner, game, *, rng=random):
    from wilder_worlds_core import leadership_journey as journey
    from wilder_worlds_core.role_management import _promote_leader
    from .vengeance_succession import story_history

    group = str(cat.status.group_ID)
    setattr(game, STARTED, True)

    def commit():
        mentorship.require(
            _promote_leader(cat, group, owner, game),
            "The adopted Clan could not appoint its waiting successor",
        )

    with journey.savepoint(owner, game, rng), story_history(cat):
        return journey.attempt(cat, group, owner, game, commit, rng=rng)


def apply_plot(target, cat, plan, owner, game):
    from wilder_worlds_core.leader_lives import counter

    before = counter(target, game).remaining if target.status.is_leader else None
    mentorship.require(
        before is None or type(before) is int and 0 <= before <= 9,
        "Foreign leader lives need review",
    )
    if plan["success"]:
        setattr(game, STARTED, True)
        if before is not None:
            counter(target, game).remaining = max(0, before - 1)
        survives = before is not None and counter(target, game).remaining > 0
        text = (
            f"{target.name} loses a life in a concealed ambush by {cat.name}, but revives."
            if survives
            else f"{target.name} was killed by {cat.name} during a concealed bid for power."
        )
        target.history.add_death(text, other_cat=cat)
        target.die()
        mentorship.require(
            bool(target.dead) == (not survives),
            "The foreign plot death did not complete as planned",
        )
        cat.history.add_murder(cat.ID, target)
    if target.history.beginning is None:
        target.history.beginning = {}
    target.history.beginning.setdefault("brook_foreign_plot_results", {})[
        plan["id"]
    ] = {
        "success": plan["success"],
        "dead": bool(target.dead),
        "before_lives": before,
        "after_lives": counter(target, game).remaining
        if before is not None and not target.dead
        else 0
        if before is not None
        else None,
        "victim_id": target.ID,
        "attacker_id": cat.ID,
        "moon": plan["moon"],
    }
