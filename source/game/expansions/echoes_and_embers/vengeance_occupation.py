from . import vengeance_clans as vclans
from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from . import vengeance_occupation_rules as rules
from .vengeance_direct import emit

MARKER = "_ww_vengeance_occupation_processing"
STARTED = "_ww_vengeance_occupation_native_started"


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
    mentorship.require(
        not getattr(game, MARKER, False), "The occupation step is already resolving"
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
    if state["stage"] != "occupation" or game.clan.age <= state["last_moon"]:
        return False
    if state.get("pending_player_aid"):
        return False
    return run(
        villain,
        trial_key,
        owner,
        game,
        rng,
        rules.brook_vengeance_occupation_month,
        record=record,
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
    mentorship.require(
        not getattr(game, MARKER, False), "The occupation step is already resolving"
    )
    cats = mentorship.population(owner)
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    mentorship.require(
        state["stage"] == "occupation"
        and vclans.officer(state, owner, game) is villain
        and not villain.dead,
        "The occupation leader changed",
    )
    mentorship.require(
        type(state.get("occupation_moon")) is int
        and 0 <= state["occupation_moon"] <= state["last_moon"],
        "The occupation start date needs review",
    )
    context = spirit_loss.frame(game)
    clan = game.clan
    histories = [
        (cat, cat.history.beginning, deepcopy(cat.history.beginning)) for cat in cats
    ]
    events = game.cur_events_list
    feed = list(events)
    flag = switch_get_value(Switch.saved_clan)
    source_rng = rng.getstate()
    native_rng = random.getstate()
    setattr(game, MARKER, True)
    setattr(game, STARTED, False)
    try:
        callback = vclans.publisher(state, game, record)
        from .vengeance_succession import story_history

        with story_history(villain):
            result = operation(state, owner, game, rng, callback)
        mentorship.require(
            spirit_loss.frame(game) == context, "The occupation world changed"
        )
        if (
            any(cat.history.beginning != value for cat, _, value in histories)
            or game.cur_events_list != feed
        ):
            switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        if (
            getattr(game, STARTED, False)
            or getattr(game, encounters.FAILED, None) is clan
        ):
            setattr(game, encounters.FAILED, clan)
        else:
            for cat, original, value in histories:
                if isinstance(original, dict):
                    original.clear()
                    original.update(value)
                cat.history.beginning = original
            events[:] = feed
            game.cur_events_list = events
            rng.setstate(source_rng)
            random.setstate(native_rng)
            if spirit_loss.frame(game) == context:
                switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, MARKER)
        delattr(game, STARTED)
