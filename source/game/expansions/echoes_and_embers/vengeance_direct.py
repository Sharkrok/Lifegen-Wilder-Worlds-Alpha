from copy import deepcopy
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from . import vengeance_direct_rules as rules
from . import vengeance_clans as vclans

MARKER = "_ww_vengeance_direct_processing"
STARTED = "_ww_vengeance_direct_native_started"


def emit(game, cats, moon, clan, kind, text, details=None):
    from wilder_worlds_core.life_events import brook_record_life

    brook_record_life(cats, moon, clan, kind, text, details)
    if not (details or {}).get("private_to_conspirators"):
        from wilder_worlds_core.hearing_jurisdiction import current_group

        group = (details or {}).get("home_group", "1")
        if (
            current_group(game.clan.your_cat, game.clan) != group
            and game.clan.your_cat not in cats
        ):
            return
        from scripts.event_class import Single_Event

        game.cur_events_list.append(
            Single_Event(text, ["misc"], [cat.ID for cat in cats if cat is not None])
        )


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
        not getattr(game, MARKER, False),
        "Vengeance direct progression is already resolving",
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
    if (
        state["stage"] not in ("recruiting", "assault_ready")
        or game.clan.age <= state["last_moon"]
    ):
        return False
    from contextlib import ExitStack
    from functools import partial
    from wilder_worlds_core.population_transaction import creating

    with ExitStack() as stack:
        def find():
            stack.enter_context(creating(owner, game, rng))
            return meet_outsider(owner, rng)

        return run(
            villain, trial_key, owner, game, rng,
            partial(rules.brook_vengeance_campaign_month, find=find),
            record=record,
        )


def meet_outsider(owner, rng):
    from scripts.cat.cats import BACKSTORIES
    from scripts.cat.enums import CatSocial
    from scripts.cat.personality import Personality
    from scripts.events_module.consequences import create_new_cat
    from .vengeance_rules import REVENGE_TRAITS

    social = rng.choice((CatSocial.ROGUE, CatSocial.LONER))
    backgrounds = BACKSTORIES["backstory_categories"][f"current_{social.value}_backstories"]
    traits = sorted(REVENGE_TRAITS.intersection(Personality.trait_ranges["normal_traits"]))
    outsider, = create_new_cat(
        owner, moons=rng.randint(15, 120), outside=True,
        original_social=social, backstory=rng.choice(backgrounds),
        _ww_known_encounter=False,
    )
    outsider.personality = Personality(trait=rng.choice(traits))
    outsider.get_new_thought()
    return outsider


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
        not getattr(game, MARKER, False),
        "Vengeance direct progression is already resolving",
    )
    cats = mentorship.population(owner)
    state = vengeance_assault.owned(villain, trial_key, owner, game)
    mentorship.require(
        state["stage"] in ("recruiting", "assault_ready"),
        "The recruitment stage changed",
    )
    context = spirit_loss.frame(game)
    clan = game.clan
    history = [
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
            spirit_loss.frame(game) == context,
            "The vengeance progression context changed",
        )
        if (
            any(cat.history.beginning != before for cat, _, before in history)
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
            for cat, original, before in history:
                if isinstance(original, dict):
                    original.clear()
                    original.update(before)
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
