from . import vengeance_clans as vclans
from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from .vengeance_direct import emit
from . import vengeance_aid_rules as rules

STARTED = "_ww_vengeance_aid_native_started"


def validate_battle(state, request, loyal, occupiers, official, owner, game):
    from .vengeance_relief_travel import ready, commander

    mentorship.require(
        ready(state, request, game)
        and commander(state, request, owner, game, allowed=loyal) is not None,
        "The relief party has not arrived",
    )
    plan = request["battle"]
    items = plan.get("casualties") if isinstance(plan, dict) else None
    mentorship.require(
        isinstance(plan, dict)
        and type(plan.get("attacker_won")) is bool
        and isinstance(items, list),
        "The saved relief battle needs review",
    )
    expected = {str(cat.ID): "attacker" for cat in loyal}
    expected.update({str(cat.ID): "defender" for cat in occupiers})
    seen = set()
    for item in items:
        mentorship.require(
            isinstance(item, dict)
            and isinstance(item.get("id"), str)
            and item["id"] not in seen
            and expected.get(item["id"]) == item.get("side")
            and item.get("outcome") in ("fatal", "severe_injury", "unhurt"),
            "The relief battle participants changed",
        )
        seen.add(item["id"])
        cat = owner.fetch_cat(item["id"])
        mentorship.require(
            cat is not None
            and not cat.dead
            and not cat.faded
            and not spirit_loss.lost(cat),
            "A relief battle participant is unavailable",
        )
    mentorship.require(seen == set(expected), "The relief battle participants changed")
    leader, deputy = vclans.offices(state, owner, game)
    mentorship.require(
        leader is owner.fetch_cat(state["villain_id"])
        and (
            deputy is None
            or (
                owner.fetch_cat(deputy.ID) is deputy
                and str(deputy.status.rank) == "deputy"
                and expected.get(deputy.ID) in (
                    None, "defender" if deputy.ID in state["recruit_ids"] else "attacker"
                )
            )
        ),
        "The occupied Clan leadership changed",
    )


def begin_native(state, request, loyal, occupiers, official, owner, game):
    validate_battle(state, request, loyal, occupiers, official, owner, game)
    setattr(game, STARTED, True)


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
    if state["stage"] != "occupation":
        return False
    mentorship.require(
        vclans.officer(state, owner, game) is villain and not villain.dead,
        "The occupation leader changed",
    )
    if state.get("pending_player_aid"):
        return False
    return run(
        villain, trial_key, owner, game, rng, rules.brook_vengeance_aid, record=record
    )


def run(villain, trial_key, owner, game, rng, operation, *, record=None):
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
        state["stage"] == "occupation"
        and vclans.officer(state, owner, game) is villain
        and not villain.dead,
        "The occupation leader changed",
    )
    requests = state.get("aid_requests", [])
    mentorship.require(isinstance(requests, list), "The saved aid requests need review")
    keys = set()
    for row in requests:
        mentorship.require(
            isinstance(row, dict)
            and isinstance(row.get("petitioner_id"), str)
            and isinstance(row.get("destination_group"), str)
            and type(row.get("moon")) is int
            and 0 <= row["moon"] <= game.clan.age
            and row.get("stage")
            in (
                "travelling",
                "pending",
                "cancelled",
                "refused",
                "liberated",
                "defeated",
            )
            and ("accepted" not in row or type(row["accepted"]) is bool),
            "The saved aid request needs review",
        )
        from .vengeance_aid_travel import inspect

        inspect(state, row, game)
        key = (row["moon"], row["destination_group"], row["petitioner_id"])
        mentorship.require(
            key not in keys, "The saved aid request identity is duplicated"
        )
        keys.add(key)
    if not any(row["stage"] == "pending" for row in requests):
        return False
    clan = game.clan
    context = spirit_loss.frame(game)
    clan_graph = vclans.clan_graph(game)
    from .vengeance_aid_social import savepoint

    social_graph, social_mappings = savepoint(state, owner, game)
    histories = [
        (cat, cat.history.beginning, deepcopy(cat.history.beginning)) for cat in cats
    ]
    relations = [(other, other.relations) for other in clan.all_other_clans]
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
            operation(state, owner, game, rng, callback)
        mentorship.require(
            spirit_loss.frame(game) == context, "The relief battle context changed"
        )
        changed = (
            any(cat.history.beginning != value for cat, _, value in histories)
            or any(c.relations != v for c, v in relations)
            or game.cur_events_list != feed
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        return changed
    except BaseException:
        if getattr(game, STARTED, False):
            setattr(game, encounters.FAILED, clan)
        else:
            clan_graph.restore()
            social_graph.restore()
            for actor, mapping in social_mappings:
                actor.relationships = mapping
            for cat, original, value in histories:
                if isinstance(original, dict):
                    original.clear()
                    original.update(value)
                cat.history.beginning = original
            for other, value in relations:
                other.relations = value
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
