from wilder_worlds_core.record_copy import copy_records
import random
from integration.quarter_moon.clock import Calendar
from . import mentorship
from . import realm_generation_rules as rules

MARKER = "_ww_embers_realm_generation"


def advance(owner, game, rng=random):
    runtime = game._wilder_worlds_runtime
    mentorship.require(
        mentorship.OWNER in runtime.selected, "Echoes and Embers is unavailable"
    )
    mentorship.require(
        not getattr(game, MARKER, False), "Realm generation is already running"
    )
    selection = frozenset(runtime.selected)
    cats = mentorship.population(owner)
    mentorship.links(cats)
    clan = game.clan
    player = clan.your_cat
    mentorship.require(
        any(cat is player for cat in cats), "The realm observer identity changed"
    )
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    data = (player.history.beginning or {}).get("brook_df_encounter", {})
    mentorship.require(isinstance(data, dict), "The saved realm encounter needs review")
    processed = data.get("processed_moon")
    mentorship.require(
        processed is None or (type(processed) is int and 0 <= processed <= clan.age),
        "The saved realm processing date needs review",
    )
    mentorship.require(
        data.get("pending") is None or isinstance(data.get("pending"), dict),
        "The saved realm offer needs review",
    )
    if processed == clan.age:
        return False
    snapshots = [
        (
            cat,
            cat.joined_df,
            cat.df_join_moon,
            cat.faith,
            cat.df_mentor,
            cat.df_apprentices,
            list(cat.df_apprentices),
            cat.history.beginning,
            copy_records(cat.history.beginning),
        )
        for cat in cats
    ]
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    flag = switch_get_value(Switch.saved_clan)
    state = rng.getstate()
    native_state = random.getstate()

    def frame():
        current = mentorship.population(owner)
        mentorship.require(
            game.clan is clan
            and clan.your_cat is player
            and game._wilder_worlds_runtime is runtime
            and runtime.selected == selection
            and Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
            == clock
            and len(current) == len(cats)
            and all(a is b for a, b in zip(current, cats)),
            "The realm generation context changed",
        )

    setattr(game, MARKER, True)
    try:
        rules.dfr_month(owner, game, rng)
        frame()
        switch_set_value(Switch.saved_clan, False)
        frame()
        return True
    except BaseException:
        for (
            cat,
            joined,
            moon,
            faith,
            mentor,
            original,
            members,
            history,
            backup,
        ) in snapshots:
            cat.joined_df = joined
            cat.df_join_moon = moon
            cat.faith = faith
            cat.df_mentor = mentor
            original[:] = members
            cat.df_apprentices = original
            if isinstance(history, dict):
                history.clear()
                history.update(backup)
            cat.history.beginning = history
        rng.setstate(state)
        random.setstate(native_state)
        if game.clan is clan:
            switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, MARKER)


def after_turn(game):
    if mentorship.OWNER not in game._wilder_worlds_runtime.selected:
        return
    mentorship.require(
        getattr(game, "_ww_weekly_turn_processing", False),
        "Realm generation requires the native weekly scheduler",
    )
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    if clock.week != 0:
        return
    from scripts.cat.cats import Cat

    advance(Cat, game)
