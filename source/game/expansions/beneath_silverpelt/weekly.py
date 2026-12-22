from integration.quarter_moon.clock import Calendar
from . import records
from .turn_context import scheduled


def process(owner, game, rng, *, event_factory, get_saved, set_saved, inheritance=None):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected:
        return False
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    if not clock.moon_boundary:
        return False
    state = records.read(owner.all_cats_list, str(game.clan.name), clock.moon)
    if state["processed_moon"] == clock.moon:
        return False
    with scheduled(game) as token:
        if state["active"] is not None:
            from .journey_controller import run

            return run(
                owner,
                game,
                state,
                rng,
                selected=runtime.selected,
                event_factory=event_factory,
                get_saved=get_saved,
                set_saved=set_saved,
                inheritance=inheritance,
                turn_token=token,
            )
        from .scheduling import monthly_offer
        from .controller import commit

        proposal = monthly_offer(owner, game, state, rng, selected=runtime.selected)
        if proposal is None:
            return False
        return commit(
            owner,
            game,
            proposal,
            rng,
            selected=runtime.selected,
            event_factory=event_factory,
            get_saved=get_saved,
            set_saved=set_saved,
            turn_token=token,
        )


def after_turn(game):
    import random
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    result = process(
        Cat,
        game,
        random,
        event_factory=Single_Event,
        get_saved=lambda: switch_get_value(Switch.saved_clan),
        set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
    )
    if result:
        from integration.quarter_moon.native_health import advance_health

        advance_health(game, [])
    from .false_signs import advance

    schemes = advance(Cat, game, random)
    return result or schemes
