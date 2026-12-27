from functools import wraps
from .clock import Calendar
from .milestones import senior_start
from . import apprenticeship


def path_due(cat, weekly):
    if not apprenticeship.in_clan(cat) or cat.status.is_shunned():
        return False
    from scripts.cat.enums import CatRank

    if cat.status.rank != CatRank.KITTEN or cat.moons < 5:
        return False
    if not weekly:
        return cat.moons == 5
    age = Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None))
    return age.moon == 5 and age.week == 3 or age.moon >= 6


def retirement_due(cat, weekly):
    if (
        not weekly
        or cat.moons < 0
        or cat.dead
        or not cat.status.alive_in_player_clan
        or cat.status.is_shunned()
    ):
        return False
    from scripts.cat.enums import CatRank

    if cat.status.rank == CatRank.ELDER:
        return False
    age = Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None))
    return age.moon == senior_start() - 1 and age.week == 3


def stamp(game):
    cat = game.clan.your_cat
    return (
        id(game.clan),
        cat.ID,
        getattr(cat.status, "group_ID", None),
        cat.moons,
        repr(getattr(cat, "_ww_weekly_age", None)),
        repr(getattr(game.clan, "_ww_weekly_clock", None)),
    )


def active_choice(screen):
    window = getattr(screen, "_ww_event_choice", None)
    return window if window is not None and window.alive() else None


def attach(screen, window, event, game, handler, buttons, accepted):
    screen._ww_event_choice = window
    token = dict(stamp=stamp(game), window=window, used=False)
    screen._ww_pending_milestone = token
    original = window.process_event

    @wraps(original)
    def answer(incoming):
        if token["used"] or not window.alive():
            return
        if stamp(game) != token["stamp"]:
            token["used"] = True
            if getattr(screen, "_ww_pending_milestone", None) is token:
                screen._ww_pending_milestone = None
            window.kill()
            return
        import pygame_gui

        element = getattr(incoming, "ui_element", None)
        valid = (
            incoming.type == pygame_gui.UI_BUTTON_START_PRESS
            and element is not None
            and any(element is getattr(window, name, None) for name in buttons)
        )
        result = original(incoming)
        if token["used"]:
            return result
        if not window.alive():
            token["used"] = True
            if getattr(screen, "_ww_pending_milestone", None) is token:
                screen._ww_pending_milestone = None
            if valid and stamp(game) == token["stamp"] and accepted():
                handler(screen, event)
        return result

    window.process_event = answer
    return window


def install(owner, game):
    if getattr(owner, "_ww_milestone_choices", False):
        return
    original = owner.handle_event

    @wraps(original)
    def handle(screen, event):
        import pygame_gui

        if (
            event.type != pygame_gui.UI_BUTTON_PRESSED
            or getattr(event, "ui_element", None) is not screen.timeskip_button
        ):
            return original(screen, event)
        if active_choice(screen) is not None:
            return
        thread = getattr(screen, "events_thread", None)
        if thread is not None and thread.is_alive():
            return original(screen, event)
        if getattr(game, "_ww_weekly_release", None) is not None:
            from .production import ensure_active

            ensure_active(game)
        pending = getattr(screen, "_ww_pending_milestone", None)
        if pending and not pending["used"] and pending["window"].alive():
            return
        screen._ww_pending_milestone = None
        cat = game.clan.your_cat
        weekly = getattr(game, "_ww_weekly_loop_enabled", False)
        before_advance = getattr(screen, "_before_time_advance", None)
        if before_advance is not None and not cat.dead:
            if screen.display_change_blocked or getattr(game, "_gathering_island_scene", None):
                return
            from scripts.game_structure.game.switches import Switch, switch_get_value

            if switch_get_value(Switch.window_open) or before_advance():
                return
            # Leaving a Gathering posts another skip. Let the waiting window
            # use this week before the worker replaces its events.
            if switch_get_value(Switch.windows_dict):
                return
        if cat.moons >= 4 and apprenticeship.in_clan(cat):
            from scripts.cat.cats import Cat

            birthday = path_due(cat, weekly)
            clock = Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            )
            conversation = (
                apprenticeship.discussion_due(cat, Cat.all_cats, clock.tick, game=game)
                if weekly and not birthday
                else None
            )
            early = None
            if weekly and not birthday and conversation is None and apprenticeship.rank(cat) == "kitten":
                from wilder_worlds_core.early_training import offer
                early = offer(cat, Cat.all_cats, game)
            if (
                birthday or conversation is not None or early
            ) and not apprenticeship.player_away(game):
                from .apprenticeship_ui import ApprenticeshipWindow

                window = ApprenticeshipWindow(
                    conversation=None if birthday else conversation, early=early
                )
                return attach(
                    screen,
                    window,
                    event,
                    game,
                    handle,
                    (
                        "primary_button",
                        "interest_button",
                        "warrior_button",
                        "later_button",
                    ),
                    lambda: window.confirmed,
                )
        if retirement_due(cat, weekly):
            from scripts.game_structure.game.switches import Switch, switch_get_value

            if not switch_get_value(Switch.retire) and not switch_get_value(
                Switch.retire_reject
            ):
                from scripts.ui.windows.retire_prompt import RetireWindow

                window = RetireWindow("events screen")
                return attach(
                    screen,
                    window,
                    event,
                    game,
                    handle,
                    ("begin_anew_button", "mediator_button"),
                    lambda: bool(
                        switch_get_value(Switch.retire)
                        or switch_get_value(Switch.retire_reject)
                    ),
                )
        return original(screen, event)

    owner.handle_event = handle
    owner._ww_milestone_choices = True
