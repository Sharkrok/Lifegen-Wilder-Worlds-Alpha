from . import vengeance_clans as vclans
from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from .vengeance_direct import emit
from . import vengeance_extra_rules as rules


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
    if state.get("pending_player_extra"):
        return False
    if state["stage"] not in (
        "recruiting",
        "seeking_asylum",
        "infiltrating",
        "foreign_leader",
    ):
        return False
    if villain.dead or vclans.local(villain, state) or villain.not_working():
        return False
    moon = game.clan.age
    last = state.get("extra_act_moon", state["started_moon"])
    checked = state.get("extra_checked_moon")
    mentorship.require(
        type(last) is int
        and 0 <= last <= moon
        and (checked is None or type(checked) is int and 0 <= checked <= moon),
        "The small revenge act dates need review",
    )
    if moon - last < 8 or checked == moon:
        return False
    return run(villain, trial_key, owner, game, rng, rules.vex_month, record=record)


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
    moon = game.clan.age
    supply = game.clan.herb_supply
    stores = supply._storage_groups
    collections = supply._collected_groups
    vclans.herb_bins(state, game)
    histories = [
        (cat, cat.history.beginning, deepcopy(cat.history.beginning)) for cat in cats
    ]
    mappings = [(cat, cat.relationships, dict(cat.relationships)) for cat in cats]
    objects = {id(rel): rel for cat in cats for rel in cat.relationships.values()}
    memo = {id(cat): cat for cat in cats}
    memo.update(objects)
    relations = [(rel, spirit_loss.object_state(rel, memo)) for rel in objects.values()]
    storage_maps = [(key, value, dict(value)) for key, value in stores.items()]
    bins = [
        (counts, list(counts)) for value in stores.values() for counts in value.values()
    ]
    collection_maps = [(key, value, dict(value)) for key, value in collections.items()]
    events = game.cur_events_list
    feed = list(events)
    flag = switch_get_value(Switch.saved_clan)
    supplied = rng.getstate()
    native = random.getstate()
    context = spirit_loss.frame(game)
    setattr(game, encounters.BUSY, True)
    try:
        callback = vclans.publisher(state, game, record)
        from .vengeance_succession import story_history

        with story_history(villain):
            result = operation(state, owner, game, rng, callback)
        state["extra_checked_moon"] = moon
        mentorship.require(
            spirit_loss.frame(game) == context, "The small revenge act context changed"
        )
        switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        for cat, original, value in histories:
            if isinstance(original, dict):
                original.clear()
                original.update(value)
            cat.history.beginning = original
        for rel, value in relations:
            spirit_loss.restore_object(rel, value)
        for cat, original, value in mappings:
            original.clear()
            original.update(value)
            cat.relationships = original
        for counts, value in bins:
            counts[:] = value
        stores.clear()
        for key, original, value in storage_maps:
            original.clear()
            original.update(value)
            stores[key] = original
        collections.clear()
        for key, original, value in collection_maps:
            original.clear()
            original.update(value)
            collections[key] = original
        supply._storage_groups = stores
        supply._collected_groups = collections
        events[:] = feed
        game.cur_events_list = events
        rng.setstate(supplied)
        random.setstate(native)
        if spirit_loss.frame(game) == context:
            switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, encounters.BUSY)
