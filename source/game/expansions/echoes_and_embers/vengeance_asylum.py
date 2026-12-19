from . import vengeance_clans as vclans
from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from .vengeance_direct import emit
from . import vengeance_asylum_rules as rules

STARTED = "_ww_vengeance_asylum_native_started"


def advance(villain, trial_key, owner, game, rng=random, *, record=None):
    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    from .vengeance_pending import reconcile

    if reconcile(villain, trial_key, owner, game)["changed"]:
        return True
    from .vengeance_pending_order import dispatch

    pending_result = dispatch(villain, trial_key, owner, game, rng, record=record)
    if pending_result is not None:
        return pending_result
    if (
        state["stage"] not in ("seeking_asylum", "infiltrating")
        or game.clan.age <= state["last_moon"]
    ):
        return False
    return run(villain, trial_key, owner, game, rng, rules.va_month, record=record)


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
        state["stage"] in ("seeking_asylum", "infiltrating"), "The asylum stage changed"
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
    if state["stage"] == "infiltrating":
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
    clan = game.clan
    context = spirit_loss.frame(game)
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
        if (
            any(cat.history.beginning != value for cat, _, value in histories)
            or game.cur_events_list != feed
        ):
            switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        if getattr(game, STARTED, False):
            setattr(game, encounters.FAILED, clan)
        else:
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
