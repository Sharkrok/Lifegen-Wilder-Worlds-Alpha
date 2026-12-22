def deliver(first, second, participants):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected:
        return False
    from . import records

    state = records.read(Cat.all_cats_list, str(game.clan.name), game.clan.age)
    gift = (state["active"] or {}).get("gift") or {}
    if gift.get("kind") != "truthsense" or gift.get("ended") is not None:
        return False
    participants = list(participants)
    records.require(
        all(
            cat is None or Cat.all_cats.get(cat.ID) is cat
            for cat in [first, second, *participants]
        ),
        "The witnessed conversation identity changed",
    )

    observer = next(
        (
            cat
            for cat in (first, second)
            if cat is not None and str(cat.ID) == gift.get("cat")
        ),
        None,
    )
    if observer is None:
        return False
    subjects = list(
        {
            str(cat.ID): cat
            for cat in [first, second, *participants]
            if cat is not None and cat is not observer
        }.values()
    )
    if not subjects:
        return False
    import random
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .journey_controller import run

    return run(
        Cat,
        game,
        state,
        random,
        selected=runtime.selected,
        event_factory=Single_Event,
        get_saved=lambda: switch_get_value(Switch.saved_clan),
        set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
        action="encounter",
        observer_id=str(observer.ID),
        subject_ids=[str(cat.ID) for cat in subjects],
    )
