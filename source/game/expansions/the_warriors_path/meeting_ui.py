from functools import wraps
from html import escape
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
        context = saved["context"]
        partner = self.owner.all_cats[context["partner"]]
        self.revision = row["revision"]
        self.session_revision = saved["revision"]
        self.button((530, 9, 150, 32), "Save", ("save",))
        ui.visit_scene(self, row, saved, partner)
        panel = ui.panel(self.window, (20, 168, 660, 230))
        self.widgets.append(panel)
        if saved["phase"] == "approach":
            guard = self.owner.all_cats.get(context["guard"])
            body = ui.leaving_camp(partner, guard)
            self.button((20, 418, 660, 34), "Leave quietly", ("choose", "quiet"))
            if guard is not None:
                self.button((20, 460, 660, 34), "Speak to the guard", ("choose", "ask"))
            if context["can_dismiss"]:
                self.button(
                    (20, 502, 660, 34),
                    "Order the guard to bed early",
                    ("choose", "dismiss"),
                )
        elif saved["phase"] == "conversation":
            scene = saved["scene"]
            body = (
                (escape(saved["departure"]) + "<br><br>" if not saved.get("exchange") else "")
                + escape(scene["prompt"].format(partner=str(partner.name))).replace("\n", "<br>")
            )
            for index, answer in enumerate(scene["replies"]):
                self.button(
                    (20, 420 + index * 44, 660, 36),
                    answer["label"].strip("“”").replace("’", "'"),
                    ("choose", answer["id"]),
                )
        else:
            body = escape(saved["result"]).replace("\n", "<br>")
        if self.confirm and saved["phase"] != "completed":
            leaving = saved["phase"] == "conversation"
            body = ("Head home now?<br><br>You’ll remember what you’ve said so far. This time is already spent."
                    if leaving else "Turn back before you meet?<br><br>You won’t get this time back.")
            for control, action in self.actions.items():
                if action[0] == "choose":
                    control.hide()
            self.button((20, 420, 320, 36), "Head home" if leaving else "Turn back", ("choose", "end"))
            self.button((360, 420, 320, 36), "Continue the visit", ("keep",))
        if self.notice:
            body += "<br><br>" + escape(self.notice)
        self.details = ui.text(panel, (14, 8, 630, 212), body)
        kits = (saved.get("scene") or {}).get("kit_ids")
        if kits:
            from wilder_worlds_core.name_cards import set_context

            litter = [self.owner.all_cats[key] for key in kits if key in self.owner.all_cats]
            set_context(self.details, [partner, *litter], whole=False)
        self.widgets.append(self.details)
        if saved["phase"] != "completed":
            self.button((225, 595, 280, 32), "End visit early", ("end",))
        self.button((20, 595, 180, 32), "Weekly plans", ("plans",))
        self.button((530, 595, 150, 32), "Close", ("close",))
        ui.focus(self.actions, None, fallback=("close",))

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
            if action[0] == "save":
                from scripts.game_structure.game.switches import (
                    Switch,
                    switch_get_value,
                )

                self.screen.save_button.save_game(self.screen)
                self.notice = (
                    "Visit progress saved."
                    if switch_get_value(Switch.saved_clan)
                    else "The save did not complete. Check the save message."
                )
            elif action[0] == "plans":
                self.close()
                from .activity_ui import WeeklyActivities

                view = WeeklyActivities(self.screen, self.owner, self.game)
                view.meetings = True
                view.period = "night"
                view.selected = self.identifier
                view.draw()
                self.screen._ww_activity_window = view
                return True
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
