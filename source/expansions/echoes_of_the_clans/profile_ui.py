from .selection import _guard, tick
from .conversation import available

READ_BUTTONS = (
    "previous_cat_button",
    "next_cat_button",
    "back_button",
    "backstory_tab_button",
    "conditions_tab_button",
    "relations_tab_button",
    "personal_tab_button",
)


def context(game):
    saved = getattr(game, "_echoes_profile_context", None)
    if saved is None:
        return None
    from scripts.cat.cats import Cat

    report = _guard(Cat, game, saved["id"], saved["clan"], saved["tick"])
    if report.get("phase") != "active":
        raise ValueError("This Gathering profile visit has ended")
    return report


def open_profile(game, screen, scene, identifier):
    from .native_ui import _remember_active_views, gs_close, gv_ids
    from scripts.cat.cats import Cat
    from scripts.screens.enums import GameScreen
    from scripts.game_structure.game.switches import Switch, switch_set_value

    report = scene["report"]
    if identifier not in gv_ids(report) or Cat.fetch_cat(identifier) is None:
        raise ValueError("Only attending cats can be visited at this Gathering")
    focus = scene.get("keyboard_focus")
    game._echoes_profile_context = dict(
        id=report["id"],
        clan=game.clan,
        tick=tick(game),
        view=scene["view"],
        view_states=_remember_active_views(scene),
        roster_focus=identifier if focus == ("roster_buttons", identifier) else None,
    )
    gs_close(game)
    switch_set_value(Switch.cat, identifier)
    screen.change_screen(GameScreen.PROFILE)


def buttons(screen, game):
    report = context(game)
    if report is None:
        return
    from scripts.cat.cats import Cat
    from .roster_groups import ALL, attendees

    visit = game._echoes_profile_context
    # Keep the arrows in the list the player opened, even when two Clans
    # have the same name. Other views can browse the whole Gathering.
    group = ALL
    if visit["view"] == "delegates":
        group = visit["view_states"]["delegates"]["roster_group"]
    ids = [
        row["id"]
        for rows in attendees(report, Cat, group).values()
        for row in rows
        if Cat.fetch_cat(row["id"]) is not None
    ]
    cat = getattr(screen, "the_cat", None)
    if cat is None or str(cat.ID) not in ids:
        raise ValueError("This profile is outside the Gathering")
    n = ids.index(str(cat.ID))
    screen.previous_cat = ids[(n - 1) % len(ids)]
    screen.next_cat = ids[(n + 1) % len(ids)]
    for key in ("previous_cat_button", "next_cat_button"):
        button = getattr(screen, key, None)
        if button:
            button.enable() if len(ids) > 1 else button.disable()
    for action in ("talk", "flirt", "insult"):
        button = screen.profile_elements.get(action)
        if button:
            button.enable() if available(
                report, game.clan.your_cat, cat, action
            ) else button.disable()
    from .medical_lessons import attach

    lesson = getattr(screen, "_echoes_medical_lesson", None)
    if lesson is not None and not lesson.current():
        lesson.close()
        screen._echoes_medical_lesson = None
    screen._echoes_medical_button = attach(screen, game, report)

    from pygame_gui.elements import UIButton

    allowed = [getattr(screen, key, None) for key in READ_BUTTONS]
    allowed += [
        screen.profile_elements.get(action)
        for action in ("talk", "flirt", "insult", "favourite_button")
    ]
    allowed += [getattr(screen, "_echoes_conversation_ok", None)]
    allowed += [getattr(screen, "_echoes_medical_button", None)]
    for button in list(vars(screen).values()) + list(screen.profile_elements.values()):
        if isinstance(button, UIButton) and not any(button is item for item in allowed):
            button.disable()


def close(screen):
    lesson = getattr(screen, "_echoes_medical_lesson", None)
    if lesson is not None:
        lesson.close()
    screen._echoes_medical_lesson = None
    screen._echoes_medical_button = None
    window = getattr(screen, "_echoes_conversation", None)
    if window and window.alive():
        window.kill()
    screen._echoes_conversation = None
    screen._echoes_conversation_ok = None
    screen._echoes_conversation_body = None
    screen._echoes_conversation_row = None


def show_conversation(screen, row):
    from html import escape
    from .native_ui import gv_button, gv_text, gv_window

    close(screen)
    window = gv_window((170, 210, 460, 260), "At the Gathering", dismissible=True)
    screen._echoes_conversation = window
    screen._echoes_conversation_row = row
    screen._echoes_conversation_body = gv_text(
        window, (15, 45, 430, 135), escape(row["text"])
    )
    screen._echoes_conversation_ok = gv_button(window, (155, 188, 150, 30), "Continue")


def capture_display(screen, game):
    visit = getattr(game, "_echoes_profile_context", None)
    if visit is None:
        return None
    state = dict(
        visit=visit,
        cat=screen.the_cat.ID,
        tab=screen.open_tab,
        subtab=screen.open_sub_tab,
    )
    window = getattr(screen, "_echoes_conversation", None)
    if window is not None and window.alive():
        scrollbar = screen._echoes_conversation_body.scroll_bar
        state["conversation"] = screen._echoes_conversation_row
        state["scroll"] = scrollbar.start_percentage if scrollbar is not None else 0
    lesson = getattr(screen, "_echoes_medical_lesson", None)
    if lesson is not None and lesson.current():
        state["medical_lesson"] = lesson.save()
    return state


def restore_display(screen, game, state):
    if state is None or state["visit"] is not getattr(
        game, "_echoes_profile_context", None
    ):
        return
    if state["cat"] != screen.the_cat.ID:
        return
    report = context(game)
    tab = state["tab"]
    if tab == "history":
        screen.open_sub_tab = state["subtab"]
        screen.toggle_history_tab(sub_tab_switch=True)
    elif tab in ("relations", "conditions", "personal") and screen.open_tab != tab:
        getattr(screen, f"toggle_{tab}_tab")()
    row = state.get("conversation")
    if row is not None and any(
        item is row for item in report.get("player_interactions", ())
    ):
        show_conversation(screen, row)
        scrollbar = screen._echoes_conversation_body.scroll_bar
        if scrollbar is not None:
            scrollbar.set_scroll_from_start_percentage(state["scroll"])
    if "medical_lesson" in state:
        from .medical_lessons import Lesson

        screen._echoes_medical_lesson = Lesson(
            screen, game, report, state["medical_lesson"]
        )


def _return_to_gathering(screen, game):
    from scripts.screens.enums import GameScreen

    close(screen)
    game._echoes_profile_context["returning"] = True
    screen.change_screen(GameScreen.EVENTS)


def handle(screen, event, game):
    report = context(game)
    if report is None:
        return False
    import pygame
    import pygame_gui
    from scripts.game_structure.game.settings import game_setting_get

    lesson = getattr(screen, "_echoes_medical_lesson", None)
    if lesson is not None and lesson.window.alive():
        return lesson.event(event)

    escape = (
        event.type == pygame.KEYDOWN
        and event.key == pygame.K_ESCAPE
        and game_setting_get("keybinds")
    )
    window = getattr(screen, "_echoes_conversation", None)
    if window is not None and window.alive():
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element is screen._echoes_conversation_ok
        ):
            close(screen)
        elif escape:
            close(screen)
        return True
    if escape:
        _return_to_gathering(screen, game)
        return True
    if event.type not in (
        pygame_gui.UI_BUTTON_START_PRESS,
        pygame_gui.UI_BUTTON_PRESSED,
    ):
        return False
    element = event.ui_element
    if element is getattr(screen, "_echoes_medical_button", None):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            from .medical_lessons import Lesson

            screen._echoes_medical_lesson = Lesson(screen, game, report)
        return True
    if element is getattr(screen, "back_button", None):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            _return_to_gathering(screen, game)
        return True
    for action in ("talk", "flirt", "insult"):
        if element is screen.profile_elements.get(action):
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                from .native_ui import service

                row = service(
                    game, "converse", report["id"], str(screen.the_cat.ID), action
                )
                if row:
                    show_conversation(screen, row)
                buttons(screen, game)
            return True
    if element is screen.profile_elements.get("favourite_button"):
        return False

    return not any(element is getattr(screen, key, None) for key in READ_BUTTONS)
