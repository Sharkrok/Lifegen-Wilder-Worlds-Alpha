from functools import wraps
from html import escape

from . import feature_ui as ui, patrol_authority as rules


def period(screen):
    return getattr(screen.patrol_obj, "_ww_activity_period", None) or "daytime"


def assigned(screen):
    return getattr(screen.patrol_obj, "_ww_week_activity", None) is not None


def notice(screen, text):
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale
    import pygame

    old = screen.elements.get("info")
    if old is not None:
        old.kill()
    screen.elements["info"] = UITextBoxTweaked(
        escape(text),
        ui_scale(pygame.Rect(40, 95, 240, 80)),
        manager=MANAGER,
        object_id="#text_box_22_horizcenter",
        pre_parsing_enabled=False,
    )


def show(screen, text):
    import pygame
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.game_structure.game.switches import Switch, switch_set_value

    old = getattr(screen, "_ww_outing_replies", None)
    if old is not None and old.alive():
        old.kill()

    class RepliesWindow(GameWindow):
        def kill(window):
            super().kill()
            switch_set_value(Switch.window_open, False)
            button = screen.elements.get("patrol_start")
            if button is not None and button.alive():
                ui.focus({button: ("return",)}, ("return",))

    window = RepliesWindow(ui_scale(pygame.Rect(140, 135, 520, 420)))
    window.set_blocking(True)
    switch_set_value(Switch.window_open, True)
    ui.text(window, (20, 8, 470, 42), "<b>Outing invitations</b>", heading=True)
    ui.text(window, (20, 55, 470, 270), escape(text))
    window._ww_close = ui.button(window, (170, 350, 160, 32), "Back to patrols")
    screen._ww_outing_replies = window


def before_start(screen, owner, game):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    category = switch_get_value(Switch.patrol_category)
    personal = rules.personal_category(game, category)
    if (
        (category != "clangen" and not personal)
        or assigned(screen)
        or category == "date"
        and getattr(screen.patrol_obj, "_ww_dream_date", None) is not None
    ):
        return True
    cats, kind, selected = (
        tuple(screen.current_patrol),
        screen.patrol_type,
        period(screen),
    )
    if personal and category == "date":
        reason = rules.date_error(owner, game, cats, selected, allow_npc=True)
        if reason:
            show(screen, reason)
        return not bool(reason)
    reason = rules.error(
        owner, game, cats, kind, selected, consent=False, personal=personal
    )
    if reason:
        show(screen, reason)
        return False
    if rules.dispatch(owner, game, cats, personal=personal) or kind == "training":
        return True
    answers = rules.replies(game, cats, kind, selected, personal=personal)
    if any(row is None for row in answers):
        answers, changed = rules.invite(
            owner, game, cats, kind, selected, personal=personal
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        screen.update_button()
        text = "\n\n".join(row["text"] for row in answers)
        text += (
            "\n\nEveryone agrees. Begin the outing when you are ready."
            if all(row["status"] == "approved" for row in answers)
            else "\n\nChoose willing companions, or try a different free time."
        )
        show(screen, text)
        return False
    if reason := rules.error(owner, game, cats, kind, selected, personal=personal):
        show(screen, "\n\n".join(row["text"] for row in answers) + "\n\n" + reason)
        return False
    return True


def install_screen(cls, owner, game):
    if cls.__dict__.get("_ww_patrol_authority_ui", False):
        return
    from scripts.game_structure.game.switches import Switch, switch_get_value

    update, choose, handle, exiting = (
        cls.update_button,
        cls.handle_choose_cats_events,
        cls.handle_event,
        cls.exit_screen,
    )

    @wraps(update)
    def updated(screen):
        result = update(screen)
        if screen.patrol_stage != "choose_cats" or assigned(screen):
            return result
        category = switch_get_value(Switch.patrol_category)
        personal = rules.personal_category(game, category)
        if (
            category == "date"
            and getattr(screen.patrol_obj, "_ww_dream_date", None) is not None
        ):
            return result
        if category != "clangen" and not personal:
            screen.elements["patrol_start"].set_text("Go on patrol")
            return result
        if personal and category == "date":
            reason = rules.date_error(
                owner,
                game,
                tuple(screen.current_patrol),
                period(screen),
                allow_npc=True,
            )
            screen.elements["patrol_start"].set_text(
                "Go on date"
                if game.clan.your_cat in screen.current_patrol
                else "Start date"
            )
            if reason:
                screen.elements["patrol_start"].disable()
                notice(screen, reason)
            return result
        reason = rules.error(
            owner,
            game,
            tuple(screen.current_patrol),
            screen.patrol_type,
            period(screen),
            consent=False,
            personal=personal,
        )
        if reason:
            screen.elements["patrol_start"].disable()
            notice(screen, reason)
        elif (
            not rules.dispatch(owner, game, screen.current_patrol, personal=personal)
        ) and screen.patrol_type != "training":
            answers = rules.replies(
                game,
                screen.current_patrol,
                screen.patrol_type,
                period(screen),
                personal=personal,
            )
            label = (
                "Ask companions"
                if any(row is None for row in answers)
                else "Review replies"
                if any(row["status"] == "declined" for row in answers)
                else "Go on outing"
            )
            screen.elements["patrol_start"].set_text(label)
            notice(
                screen,
                "Free-time outing: you attend, and your companions must agree. Assigned work comes first.",
            )
        else:
            screen.elements["patrol_start"].set_text("Go on patrol")
        return result

    @wraps(choose)
    def choosing(screen, event):
        import pygame_gui

        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and getattr(event, "ui_element", None)
            is screen.elements.get("patrol_start")
            and not before_start(screen, owner, game)
        ):
            return
        return choose(screen, event)

    @wraps(handle)
    def handling(screen, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        window = getattr(screen, "_ww_outing_replies", None)
        if window is not None and window.alive():
            action = ui.keyboard(event, {window._ww_close: ("close",)})
            if (
                action
                or event.type == pygame_gui.UI_BUTTON_START_PRESS
                and getattr(event, "ui_element", None) is window._ww_close
                or event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                window.kill()
            return
        return handle(screen, event)

    @wraps(exiting)
    def exit_screen(screen):
        window = getattr(screen, "_ww_outing_replies", None)
        if window is not None and window.alive():
            window.kill()
        screen._ww_outing_replies = None
        return exiting(screen)

    cls.update_button, cls.handle_choose_cats_events = updated, choosing
    cls.handle_event, cls.exit_screen = handling, exit_screen
    cls._ww_patrol_authority_ui = True
