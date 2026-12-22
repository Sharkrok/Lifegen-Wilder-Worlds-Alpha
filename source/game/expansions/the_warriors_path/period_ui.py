from html import escape
from wilder_worlds_core import feature_ui as ui
from . import activities, time_slots


def allowed(category, *, dream=False):
    return ("night",) if category == "df" or dream else ("dawn", "daytime", "dusk")


def availability(screen, owner, game, value):

    from scripts.game_structure.game.switches import Switch, switch_get_value
    from wilder_worlds_core import patrol_authority

    category = switch_get_value(Switch.patrol_category)
    dream = (
        category == "date"
        and getattr(screen.patrol_obj, "_ww_dream_date", None) is not None
    )
    if value not in allowed(category, dream=dream):
        return "This kind of outing is not available at this time."
    people = tuple(screen.current_patrol)
    for cat in people:
        reason = time_slots.error(cat, value, game)
        if (
            not reason
            and category == "clangen"
            and time_slots.field_used(cat, value, game)
        ):
            reason = "That patrol time is already spent."
        if reason:
            return str(cat.name) + ": " + reason
    if game.clan.your_cat not in people:
        return ""
    if category == "date":
        if getattr(screen.patrol_obj, "_ww_dream_date", None) is not None:
            return ""
        return patrol_authority.date_error(owner, game, people, value)
    if category in ("lifegen", "clangen"):
        return patrol_authority.error(
            owner,
            game,
            people,
            screen.patrol_type,
            value,
            consent=False,
            personal=category == "lifegen",
        )
    return ""


def notice(screen, text):

    import pygame
    from pygame_gui.elements import UITextBox
    from scripts.ui.scale import ui_scale
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.theme import get_text_box_theme

    if not screen.current_patrol and "ww_danger_notice" in screen.elements:
        screen.elements["info"].hide()
        return
    screen.elements["info"].kill()
    screen.elements["info"] = UITextBox(
        escape(text),
        ui_scale(pygame.Rect(33, 96, 260, 64)),
        object_id=get_text_box_theme("#text_box_22_horizcenter"),
        manager=MANAGER,
    )


def period(screen, game):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    category = switch_get_value(Switch.patrol_category)
    if getattr(screen.patrol_obj, "_ww_week_activity", None) is not None:
        binding = screen.patrol_obj._ww_week_activity
        return activities.plan(game, binding["id"])["period"]
    selected = getattr(screen.patrol_obj, "_ww_activity_period", None)
    dream = (
        category == "date"
        and getattr(screen.patrol_obj, "_ww_dream_date", None) is not None
    )
    choices = allowed(category, dream=dream)
    if selected not in choices:
        from .activity_native import environment

        owner, _ = environment()
        preference = (
            ("night",) if category == "df" or dream else ("daytime", "dawn", "dusk")
        )
        selected = next(
            (
                value
                for value in preference
                if not availability(screen, owner, game, value)
            ),
            preference[0],
        )
        screen.patrol_obj._ww_activity_period = selected
    return selected


class TimeChoice:
    def __init__(self, screen, game, owner):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from scripts.game_structure.game.switches import (
            Switch,
            switch_set_value,
            switch_get_value,
        )

        self.screen, self.game, self.owner = screen, game, owner
        self.identity = (
            game.clan,
            game.clan.your_cat,
            activities.tick(game),
            tuple(screen.current_patrol),
            switch_get_value(Switch.patrol_category),
        )
        controller = self

        class ChoiceWindow(GameWindow):
            def kill(window):
                super().kill()
                switch_set_value(Switch.window_open, False)
                button = screen.elements.get("ww_time")
                if button is not None and button.alive():
                    ui.focus({button: ("time",)}, ("time",))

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

        self.window = ChoiceWindow(ui_scale(pygame.Rect(155, 140, 490, 405)))
        self.window.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.actions = {}
        ui.text(
            self.window,
            (20, 5, 440, 42),
            "<b>Choose a departure time</b>",
            heading=True,
        )
        ui.text(
            self.window,
            (20, 46, 440, 54),
            "Each cat can do one activity per time this week. Availability follows the cats you have selected.",
        )
        for index, value in enumerate(time_slots.PERIODS):
            reason = availability(screen, owner, game, value)
            label = time_slots.LABELS[value] + (
                ": unavailable" if reason else ": available"
            )
            button = ui.button(
                self.window,
                (20, 108 + index * 50, 440, 34),
                label,
                enabled=not reason,
                tooltip=reason or None,
            )
            self.actions[button] = ("period", value)
        button = ui.button(self.window, (20, 350, 150, 32), "Cancel")
        self.actions[button] = ("cancel",)

    def close(self):
        from scripts.game_structure.game.switches import Switch, switch_set_value

        self.window.kill()
        switch_set_value(Switch.window_open, False)

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.game.switches import Switch, switch_get_value

        if self.identity != (
            self.game.clan,
            self.game.clan.your_cat,
            activities.tick(self.game),
            tuple(self.screen.current_patrol),
            switch_get_value(Switch.patrol_category),
        ):
            self.close()
            return True
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            self.close()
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
        if action[0] == "period":
            if availability(self.screen, self.owner, self.game, action[1]):
                self.close()
                self.screen.update_button()
                return True
        self.close()
        if action[0] == "period":
            self.screen.patrol_obj._ww_activity_period = action[1]
            self.screen.selected_cat = None
            self.screen.update_cat_images_buttons()
            self.screen.update_button()
            button = self.screen.elements.get("ww_time")
            if button is not None:
                ui.focus({button: ("time",)}, ("time",))
        return True


def update(screen, owner, game):
    if screen.patrol_stage != "choose_cats":
        return
    selected = period(screen, game)
    bound = getattr(screen.patrol_obj, "_ww_week_activity", None)
    button = screen.elements.get("ww_time")
    if button is not None:
        button.kill()
    button = ui.button(
        None,
        (316, 420, 168, 30),
        "Time: " + time_slots.LABELS[selected],
        enabled=bound is None,
        tooltip="Choose a free time for the selected cats. Each cat can do one activity in each period per week.",
    )
    screen.elements["ww_time"] = button
    if bound is not None:
        return
    conflict = availability(screen, owner, game, selected)
    if conflict:
        screen.elements["patrol_start"].disable()
        notice(screen, conflict)


def selection(screen, owner, game):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    if getattr(screen.patrol_obj, "_ww_week_activity", None) is not None:
        return
    selected = period(screen, game)
    actor = game.clan.your_cat
    if switch_get_value(Switch.patrol_category) == "clangen":
        for cat in owner.all_cats.values():
            if cat is not actor and cat.ID not in game.patrolled:
                continue
            if cat is not actor and not cat.status.rank.is_allowed_to_patrol(cat):
                continue
            if (
                cat not in screen.current_patrol
                and cat not in screen.able_cats
                and str(cat.status.group_ID) == str(actor.status.group_ID)
                and activities.fit(cat, str(actor.status.group_ID), game)
                and not time_slots.field_used(cat, selected, game)
                and not activities.busy(cat, game, selected)
            ):
                screen.able_cats.append(cat)
