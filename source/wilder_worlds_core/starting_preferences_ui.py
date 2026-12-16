from copy import deepcopy
from functools import wraps
from . import starting_preferences as policy, feature_ui as ui

STAGES = frozenset(
    ("name clan", "choose leader", "choose name", "choose camp", "choose symbol")
)


def normal():
    from scripts.game_structure.game.switches import Switch, switch_get_value

    return not switch_get_value(Switch.customise_new_life)


def static(widget):
    from .name_cards import set_context

    set_context(widget, False)
    return widget


class StartingPreferences:
    def __init__(self, screen, game):
        import pygame, pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.checkbox import UICheckbox
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.screen, self.game = screen, game
        self.extra = policy.additional(game)
        height = 490 if self.extra else 330
        self.window = GameWindow(
            ui_scale(pygame.Rect(100, (700 - height) // 2, 600, height))
        )
        original = self.window.kill

        def kill():
            original()
            if getattr(screen, "_ww_play_window", None) is self:
                screen._ww_play_window = None
            entry = screen.elements.get("ww_play_settings")
            if entry is not None and entry.alive():
                MANAGER.set_focus_set(entry.get_focus_set())

        self.window.kill = kill
        static(
            ui.text(
                self.window,
                (28, 10, 540, 42),
                "<b>Play settings</b>",
                heading=True,
                centered=True,
            )
        )
        static(ui.text(self.window, (28, 58, 540, 34), "For this new Clan"))
        values = screen._ww_play_preferences
        self.toggle = UICheckbox(
            (30, 100),
            container=self.window,
            manager=MANAGER,
            check=values[policy.ENABLED],
        )
        static(ui.text(self.window, (76, 99, 460, 34), "Easier relationships"))
        static(
            ui.text(
                self.window,
                (76, 137, 460, 55),
                "Increase positive relationship gains. Negative losses stay the same.",
            )
        )
        self.slider = pygame_gui.elements.UIHorizontalSlider(
            ui_scale(pygame.Rect(78, 205, 300, 24)),
            start_value=policy.STRENGTHS.index(values[policy.MULTIPLIER]),
            value_range=(0, 2),
            click_increment=1,
            manager=MANAGER,
            container=self.window,
        )
        self.slider.use_integers = True
        self.multiplier = static(
            ui.text(
                self.window, (395, 194, 110, 36), str(values[policy.MULTIPLIER]) + "×"
            )
        )
        self.slider.enable() if values[policy.ENABLED] else self.slider.disable()
        self.actions = {self.toggle: ("easier",), self.slider: ("strength",)}
        self.extra_controls = {}
        for index, spec in enumerate(self.extra):
            y = 272 + index * 105
            control = UICheckbox(
                (30, y),
                container=self.window,
                manager=MANAGER,
                check=bool(spec["get"]()),
            )
            static(ui.text(self.window, (76, y - 1, 460, 34), ui.safe(spec["label"])))
            static(
                ui.text(
                    self.window, (76, y + 37, 460, 65), ui.safe(spec["description"])
                )
            )
            self.actions[control] = ("extra", index)
            self.extra_controls[control] = spec
        self.back = static(
            ui.button(self.window, (205, height - 50, 190, 32), "Back to setup")
        )
        self.actions[self.back] = ("close",)

    def close(self):
        if self.window.alive():
            self.window.kill()

    def strength(self, value):
        index = max(0, min(2, int(float(value) + 0.5)))
        self.screen._ww_play_preferences[policy.MULTIPLIER] = policy.STRENGTHS[index]
        self.slider.set_current_value(index)
        self.multiplier.set_text(str(policy.STRENGTHS[index]) + "×")

    def choose(self, action):
        if action == ("close",):
            self.close()
            return
        if action == ("easier",):
            values = self.screen._ww_play_preferences
            values[policy.ENABLED] = not values[policy.ENABLED]
            self.toggle.check() if values[policy.ENABLED] else self.toggle.uncheck()
            self.slider.enable() if values[policy.ENABLED] else self.slider.disable()
        elif action[0] == "extra":
            control = next(
                control for control, value in self.actions.items() if value == action
            )
            spec = self.extra_controls[control]
            value = not bool(spec["get"]())
            spec["set"](value)
            control.check() if bool(spec["get"]()) else control.uncheck()

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if not normal() or self.screen.sub_screen not in STAGES:
            self.close()
            return True
        if event.type == pygame.KEYDOWN and game_setting_get("keybinds"):
            if event.key == pygame.K_ESCAPE:
                self.close()
                return True
            if (
                self.slider.is_focused
                and event.key in (pygame.K_LEFT, pygame.K_RIGHT)
                and self.slider.is_enabled
            ):
                index = policy.STRENGTHS.index(
                    self.screen._ww_play_preferences[policy.MULTIPLIER]
                )
                self.strength(index + (-1 if event.key == pygame.K_LEFT else 1))
                return True
            action = ui.keyboard(event, self.actions)
            if action is None and event.key == pygame.K_SPACE:
                action = ui.focused(self.actions)
            if action is not None and action != ("strength",):
                self.choose(action)
            return True
        if (
            event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED
            and event.ui_element is self.slider
        ):
            if self.slider.is_enabled:
                self.strength(event.value)
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element is self.window.back_button:
                self.close()
            elif event.ui_element in self.actions:
                self.choose(self.actions[event.ui_element])
        return True


def _keep_custom_cat(cls):
    customize = cls.handle_customize_cat_event
    name_cat = cls.handle_choose_name_event

    @wraps(customize)
    def edit_cat(screen, event):
        next_step = event.ui_element is screen.elements.get("next_step")
        preview, skill = screen.custom_cat, screen.skill
        result = customize(screen, event)
        if next_step and screen.sub_screen == "choose name":
            # The preview has all the poses. The newborn on the name page
            # only has the choices that made it into the finished pelt.
            screen._ww_editor = (screen.your_cat, preview, skill)
            typed = getattr(screen, "_ww_kit_name", None)
            if typed is not None:
                screen.elements["name_entry"].set_text(typed)
        elif screen.sub_screen == "choose leader":
            screen._ww_editor = screen._ww_kit_name = None
        return result

    @wraps(name_cat)
    def name(screen, event):
        draft = getattr(screen, "_ww_editor", None)
        if (
            not draft or draft[0] is not screen.your_cat
            or event.ui_element is not screen.elements.get("previous_step")
        ):
            return name_cat(screen, event)
        kitten, screen.custom_cat, screen.skill = draft
        screen._ww_kit_name = screen.elements["name_entry"].get_text()
        screen._ww_editor = screen.your_cat = None
        # Next creates a fresh newborn. Retire only this unfinished copy.
        if kitten.all_cats.get(kitten.ID) is kitten:
            del kitten.all_cats[kitten.ID]
            kitten.all_cats_list[:] = [cat for cat in kitten.all_cats_list if cat is not kitten]
        screen.sub_screen = "customize cat"
        screen.update_custom_cat_pages()
        screen.update_disabled_buttons()

    cls.handle_customize_cat_event = edit_cat
    cls.handle_choose_name_event = name


def install(cls, game):
    if cls.__dict__.get("_ww_starting_preferences", False):
        return
    _keep_custom_cat(cls)
    start, event, clear, leave = (
        cls.screen_switches,
        cls.handle_event,
        cls.clear_all_page,
        cls.exit_screen,
    )
    prepare, rebuild = cls.display_change_prepare_rebuild, cls.display_change_rebuild

    def close(screen):
        view = getattr(screen, "_ww_play_window", None)
        if view is not None:
            view.close()
        screen._ww_play_window = None

    @wraps(start)
    def switch(screen, *args, **kwargs):
        close(screen)
        draft = kwargs.get("draft")
        if not draft:
            screen._ww_editor = screen._ww_kit_name = None
        screen._ww_play_preferences = (
            deepcopy(draft["fields"].get("_ww_play_preferences", policy.defaults()))
            if draft
            else policy.defaults()
        )
        return start(screen, *args, **kwargs)

    def attach(native):
        @wraps(native)
        def page(screen, *args, **kwargs):
            result = native(screen, *args, **kwargs)
            if normal() and screen.sub_screen in STAGES:
                screen.elements["ww_play_settings"] = static(
                    ui.button(
                        None,
                        (
                            610,
                            635 if screen.sub_screen == "name clan" else 645,
                            160,
                            30,
                        ),
                        "Play settings",
                    )
                )
            return result

        return page

    for name in (
        "open_name_clan",
        "open_choose_leader",
        "open_name_cat",
        "open_choose_background",
        "open_choose_symbol",
    ):
        setattr(cls, name, attach(getattr(cls, name)))

    @wraps(event)
    def handle(screen, ev):
        from integration.core_features.journal_ui import entry_pressed

        view = getattr(screen, "_ww_play_window", None)
        if view is not None and view.window.alive():
            return view.handle(ev)
        if normal() and entry_pressed(ev, screen.elements.get("ww_play_settings")):
            screen._ww_play_window = StartingPreferences(screen, game)
            return
        return event(screen, ev)

    @wraps(clear)
    def clear_page(screen, *args, **kwargs):
        close(screen)
        return clear(screen, *args, **kwargs)

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        close(screen)
        screen._ww_editor = screen._ww_kit_name = None
        return leave(screen, *args, **kwargs)

    @wraps(prepare)
    def capture(screen, state):
        opened = getattr(screen, "_ww_play_window", None)
        state["ww_play_settings_open"] = opened is not None and opened.window.alive()
        close(screen)
        result = prepare(screen, state)
        if "clan_draft" in state:
            state["clan_draft"]["fields"]["_ww_play_preferences"] = policy.checked(
                screen._ww_play_preferences
            )
        return result

    @wraps(rebuild)
    def restore(screen, state):
        result = rebuild(screen, state)
        if (
            state.get("ww_play_settings_open")
            and normal()
            and screen.sub_screen in STAGES
        ):
            screen._ww_play_window = StartingPreferences(screen, game)
        return result

    cls.screen_switches, cls.handle_event, cls.clear_all_page, cls.exit_screen = (
        switch,
        handle,
        clear_page,
        exit_screen,
    )
    cls.display_change_prepare_rebuild, cls.display_change_rebuild = capture, restore
    cls._ww_starting_preferences = True
