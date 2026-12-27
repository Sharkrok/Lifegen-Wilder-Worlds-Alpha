from functools import wraps
from wilder_worlds_core import feature_ui as ui
from . import activities, activity_native


def pending(game):
    value = activities.current(game)
    return (
        next(
            (
                row
                for row in value["plans"]
                if row["kind"] == "meeting"
                and row["status"] == "active"
                and row["leader"] == game.clan.your_cat.ID
            ),
            None,
        )
        if value
        else None
    )


def open_window(screen, owner, game, row):
    old = getattr(screen, "_ww_meeting_window", None)
    if old is not None and old.window.alive():
        return old
    old = getattr(screen, "_ww_activity_window", None)
    if old is not None and old.window.alive():
        old.close(focus=False)
    view = MeetingWindow(screen, owner, game, row)
    screen._ww_meeting_window = view
    return view


class MeetingWindow:
    def __init__(self, screen, owner, game, row):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.screen, self.owner, self.game = screen, owner, game
        self.identifier, self.revision = row["id"], row["revision"]
        self.widgets = []
        self.actions = {}
        self.notice = ""
        self.confirm = False
        self.identity = (game.clan, game.clan.your_cat, activities.tick(game))
        controller = self

        class PrivateVisit(GameWindow):
            def kill(window):
                alive = window.alive()
                super().kill()
                if alive:
                    switch_set_value(Switch.window_open, False)
                    from .activity_ui import refresh_entry

                    refresh_entry(
                        screen,
                        "camp" if hasattr(screen, "cats_in_camp") else "events",
                        owner,
                        game,
                    )

            def process_event(window, event):
                from scripts.game_structure.game.settings import game_setting_get

                if (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and game_setting_get("keybinds")
                ):
                    controller.close()
                    return True
                return super().process_event(event)

        self.window = PrivateVisit(ui_scale(pygame.Rect(40, 25, 720, 650)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.draw()

    def close(self):
        self.window.kill()

    def text(self, rect, text, **kwargs):
        value = ui.text(self.window, rect, text, **kwargs)
        self.widgets.append(value)
        return value

    def button(self, rect, label, action):
        value = ui.button(self.window, rect, label)
        self.widgets.append(value)
        self.actions[value] = action
        return value

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.actions = {}
        row = activities.plan(self.game, self.identifier)
        saved = activities.meeting_provider(self.game, "session")(row)
        from expansions.interwoven_fates import visit_scene_ui
        visit_scene_ui.draw(self, row, saved)

    def handle(self, event):
        import pygame, pygame_gui

        if self.identity != (
            self.game.clan,
            self.game.clan.your_cat,
            activities.tick(self.game),
        ):
            self.close()
            return True
        from scripts.game_structure.game.settings import game_setting_get

        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.close()
            return True
        if ui.page_details(event, self.details):
            return True
        action = ui.keyboard(event, self.actions)
        control = getattr(event, "ui_element", None)
        if action is None:
            if (
                event.type != pygame_gui.UI_BUTTON_START_PRESS
                or control not in self.actions
                or not control.is_enabled
            ):
                return True
            action = self.actions[control]
        try:
            if action[0] == "close":
                self.close()
                return True
            if action[0] == "menu":
                self.topics = action[1]
            elif action[0] == "end":
                self.confirm = True
            elif action[0] == "keep":
                self.confirm = False
            elif action[0] == "choose":
                activity_native.meeting_action(
                    self.game,
                    self.owner,
                    self.identifier,
                    self.revision,
                    action[1],
                    self.session_revision,
                )
                self.confirm = False
                self.topics = None
                self.notice = ""
                self.screen.save_button.reset_save()
        except ValueError as error:
            self.notice = str(error)
        self.draw()
        return True


def install(cls):
    if cls.__dict__.get("_ww_meeting_ui", False):
        return
    handle, exit_screen = cls.handle_event, cls.exit_screen

    @wraps(handle)
    def events(screen, event):
        view = getattr(screen, "_ww_meeting_window", None)
        if view is not None and view.window.alive():
            return view.handle(event)
        return handle(screen, event)

    @wraps(exit_screen)
    def leave(screen, *args, **kwargs):
        view = getattr(screen, "_ww_meeting_window", None)
        if view is not None and view.window.alive():
            view.close()
        screen._ww_meeting_window = None
        return exit_screen(screen, *args, **kwargs)

    cls.handle_event, cls.exit_screen = events, leave
    cls._ww_meeting_ui = True
