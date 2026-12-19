from pathlib import Path
from integration.quarter_moon.clock import Calendar
from .save_policy import FILENAME, read_policy


def issues(cats, *, save_directory=None, current_tick=None):
    found = []
    if save_directory is None:
        found.append(
            dict(field="lifespan.policy", issue="missing_isolated_save_directory")
        )
    else:
        try:
            if read_policy(Path(save_directory) / FILENAME) is None:
                found.append(
                    dict(field="lifespan.policy", issue="missing_current_policy")
                )
        except (ValueError, OSError, TypeError):
            found.append(dict(field="lifespan.policy", issue="unsupported_policy"))
    for cat in cats:

        def bad(field):
            found.append(dict(cat=str(cat.ID), field=field))

        if type(cat.moons) is not int or cat.moons < -1:
            bad("moons")
        clock = getattr(cat, "_ww_weekly_age", None)
        if clock is not None:
            try:
                Calendar.load(cat.moons, clock)
            except (ValueError, TypeError):
                bad("ww_quarter_moon_age")
        beginning = cat.history.beginning
        if beginning is None:
            continue
        if not isinstance(beginning, dict):
            bad("history.beginning")
            continue
        from .grief_history import KEY, review

        if KEY in beginning:
            try:
                review(beginning[KEY], current_tick=current_tick)
            except (ValueError, TypeError, KeyError):
                bad("history.beginning." + KEY)
        from .ceremony_memorials import KEY as name_memories, decode as review_names

        if name_memories in beginning:
            try:
                review_names(beginning[name_memories], str(cat.ID), current_tick)
            except (ValueError, TypeError, KeyError):
                bad("history.beginning." + name_memories)
        from .death_vigils import KEY as vigils, review as review_vigils

        if vigils in beginning:
            try:
                review_vigils(beginning[vigils], str(cat.ID), current_tick)
            except (ValueError, TypeError, KeyError):
                bad("history.beginning." + vigils)
        from .grouped_grief import KEY as shared_grief, review as review_shared_grief

        if shared_grief in beginning:
            try:
                review_shared_grief(beginning[shared_grief], str(cat.ID), current_tick)
            except (ValueError, TypeError, KeyError):
                bad("history.beginning." + shared_grief)
        if "brook_life_events" not in beginning:
            continue
        events = beginning["brook_life_events"]
        if not isinstance(events, list):
            bad("history.beginning.brook_life_events")
            continue
        for index, event in enumerate(events):
            prefix = "history.beginning.brook_life_events." + str(index)
            if not isinstance(event, dict):
                bad(prefix)
                continue
            if type(event.get("moon")) is not int or event["moon"] < 0:
                bad(prefix + ".moon")
            if not isinstance(event.get("text"), str):
                bad(prefix + ".text")
            if "kind" in event and not isinstance(event["kind"], str):
                bad(prefix + ".kind")
            if "details" in event and not isinstance(event["details"], dict):
                bad(prefix + ".details")
    return found
