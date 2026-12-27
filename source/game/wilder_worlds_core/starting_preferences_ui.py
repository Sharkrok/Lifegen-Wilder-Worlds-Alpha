from copy import deepcopy
from functools import wraps
from . import starting_preferences as policy, feature_ui as ui, name_generation, warrior_code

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


LITTERMATES = ((None, "Random", 92), (0, "None", 68), *((i, str(i), 40) for i in range(1, 5)))


def littermate_title(count):
    label = next(label for value, label, _ in LITTERMATES if value == count)
    return f"Littermates ({label})"


def littermate_buttons(screen):
    from .initial_parentage import STARTING_CHOICES

    screen.elements["ww_background_title"] = static(
        ui.text(None, (487, 529, 184, 32), "Background", centered=True)
    )
    screen.elements["ww_background"] = static(
        ui.button(None, (487, 565, 184, 34), STARTING_CHOICES[screen._ww_background][0],
                  tooltip="Choose your family background in the Clan.")
    )
    screen.elements["ww_litter_title"] = static(
        ui.text(None, (130, 529, 345, 32), littermate_title(screen._ww_littermates), centered=True)
    )
    x = 130
    for count, label, width in LITTERMATES:
        screen.elements[f"ww_litter_{count}"] = static(
            ui.button(None, (x, 565, width, 34), label, enabled=count != screen._ww_littermates)
        )
        x += width + 5


class BackgroundPicker:
    def __init__(self, screen):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow
        from .initial_parentage import STARTING_CHOICES

        self.screen = screen
        height = 114 + 46 * len(STARTING_CHOICES)
        self.window = GameWindow(ui_scale(pygame.Rect(89, (700 - height) // 2, 622, height)))
        original = self.window.kill

        def kill():
            original()
            screen._ww_background_picker = None
            entry = screen.elements.get("ww_background")
            if entry is not None and entry.alive():
                MANAGER.set_focus_set(entry.get_focus_set())

        self.window.kill = kill
        self.actions = {}
        static(ui.text(self.window, (35, 10, 550, 40), "<b>Choose your background</b>",
                       heading=True, centered=True))
        static(ui.text(self.window, (22, 50, 565, 32), "Choose where you grew up and who raised you", centered=True))
        y = 86
        for choice, (label, _, _, description) in STARTING_CHOICES.items():
            button = ui.button(self.window, (22, y, 188, 36), label,
                               selected=choice == screen._ww_background)
            self.actions[button] = choice
            static(ui.text(self.window, (221, y - 1, 365, 39), description))
            y += 46

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.cat.enums import CatSocial
        from .initial_parentage import STARTING_CHOICES

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element is self.window.back_button:
                self.window.kill()
                return
            choice = self.actions.get(event.ui_element)
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.window.kill()
            return
        else:
            choice = ui.keyboard(event, self.actions)
        if choice is None:
            return
        screen = self.screen
        screen._ww_background = choice
        home = CatSocial(STARTING_CHOICES[choice][1])
        self.window.kill()
        if home != screen.social:
            name = screen.elements["name_entry"].get_text()
            screen.social = home
            screen.selected_camp_tab = 1
            screen.open_name_cat()
            screen.elements["name_entry"].set_text(name)
        else:
            screen.elements["ww_background"].set_text(STARTING_CHOICES[choice][0])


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
            ui.button(self.window, (310, height - 50, 190, 32), "Back to setup")
        )
        self.actions[self.back] = ("close",)
        code = static(ui.button(self.window, (100, height - 50, 190, 32), "Warrior Code"))
        self.actions[code] = ("code",)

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
        if action == ("code",):
            self.close()
            self.screen._ww_play_window = CodePicker(self.screen, self.game)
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


def marking_conflict(pelt):
    from scripts.cat.pelts import Pelt

    white = getattr(pelt, "white_patches", None)
    if not getattr(pelt, "points", None) or white in (None, "None"):
        return None
    if white == "FULLWHITE":
        return "A fully white coat covers the points on the face, paws and tail."
    if white in Pelt.high_white or white in Pelt.mostly_white:
        return "These white patches can hide much of the point coloring on the face, paws and tail."
    return None


class MarkingChoice:
    def __init__(self, screen, reason, proceed):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.screen = screen
        self.pelt = screen.custom_cat.pelt
        self.proceed = proceed
        self.window = GameWindow(ui_scale(pygame.Rect(155, 226, 490, 248)))
        static(ui.text(self.window, (14, 9, 446, 34), "White patches and points", heading=True, centered=True))
        static(ui.text(self.window, (25, 51, 424, 78),
                       reason + " You can try either marking on its own before you decide.", centered=True))
        self.actions = {}
        for index, (label, action) in enumerate((
            ("Keep points", "white_patches"), ("Keep white patches", "points"),
            ("Back to editing", "back"), ("Continue with both", "both"),
        )):
            self.actions[ui.button(self.window, (22 + 222 * (index % 2), 137 + 41 * (index // 2), 210, 34), label)] = action

    def handle(self, event):
        import pygame, pygame_gui

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            action = "back"
        elif event.type == pygame_gui.UI_BUTTON_START_PRESS:
            action = self.actions.get(event.ui_element)
        else:
            return
        if not action:
            return
        self.window.kill()
        screen = self.screen
        screen._ww_marking_choice = None
        if screen.sub_screen != "customize cat" or self.pelt is not screen.custom_cat.pelt:
            return
        if action == "both":
            return self.proceed()
        if action != "back":
            setattr(self.pelt, action, None)
            screen.update_custom_cat_pages()
            screen.update_sprite()
            screen.update_disabled_buttons()


class CodePicker:
    """Edit only the creation draft. A fresh setup always starts with all rules."""

    def __init__(self, screen, game):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.screen, self.game = screen, game
        self.window = GameWindow(ui_scale(pygame.Rect(40, 30, 720, 640)))
        self.page = 0
        self.actions = {}
        self.rows = []
        static(ui.text(self.window, (25, 10, 650, 40), "<b>Warrior Code</b>",
                       heading=True, centered=True))
        static(ui.text(self.window, (28, 55, 660, 34),
                       "Choose the rules all Clans will follow in this game."))
        for x, label, action in ((28, "Classic", "classic"), (150, "Revised", "revised"),
                                 (272, "All rules", "all"), (394, "Clear", "clear"),
                                 (516, "Play settings", "back")):
            control = static(ui.button(self.window, (x, 575, 162 if action == "back" else 116, 34), label))
            self.actions[control] = action
        self.draw()

    def draw(self):
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.checkbox import UICheckbox

        for item in self.rows:
            self.actions.pop(item, None)
            item.kill()
        self.rows.clear()
        chosen = self.screen.ww_warrior_code
        start = self.page * 6
        for index, key in enumerate(tuple(warrior_code.RULES)[start:start + 6]):
            title, words, _ = warrior_code.RULES[key]
            y = 94 + index * 70
            check = UICheckbox((30, y + 4), container=self.window, manager=MANAGER, check=key in chosen)
            self.actions[check] = key
            self.rows.extend((check, static(ui.text(self.window, (76, y, 608, 68),
                                                    f"<b>{ui.safe(title)}</b>   {ui.safe(words)}"))))
        for x, label, action in ((28, "Previous", -1), (526, "Next", 1)):
            control = static(ui.button(self.window, (x, 518, 152, 32), label))
            if not 0 <= (self.page + action) * 6 < len(warrior_code.RULES):
                control.disable()
            self.rows.append(control)
            self.actions[control] = action
        total = len(warrior_code.RULES)
        label = f"{self.page + 1} / {(total + 5) // 6}     {len(chosen)} rules selected"
        self.rows.append(static(ui.text(self.window, (182, 518, 342, 34), label, centered=True)))

    def close(self):
        if self.window.alive():
            self.window.kill()
        if self.screen._ww_play_window is self:
            self.screen._ww_play_window = None

    def choose(self, action):
        if action == "back":
            self.close()
            self.screen._ww_play_window = StartingPreferences(self.screen, self.game)
            return
        chosen = self.screen.ww_warrior_code
        if isinstance(action, int):
            if not 0 <= (self.page + action) * 6 < len(warrior_code.RULES):
                return
            self.page += action
        elif action in warrior_code.PRESETS:
            chosen[:] = warrior_code.PRESETS[action]
        elif action in warrior_code.RULES:
            chosen.remove(action) if action in chosen else chosen.append(action)
        self.draw()

    def handle(self, event):
        import pygame, pygame_gui

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element is self.window.back_button:
                self.close()
            elif event.ui_element in self.actions:
                self.choose(self.actions[event.ui_element])
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.choose("back")
            else:
                action = ui.keyboard(event, self.actions)
                if action is not None:
                    self.choose(action)
        return True


def _keep_custom_cat(cls):
    customize = cls.handle_customize_cat_event
    name_cat = cls.handle_choose_name_event

    @wraps(customize)
    def edit_cat(screen, event):
        next_step = event.ui_element is screen.elements.get("next_step")
        preview, skill = screen.custom_cat, screen.skill
        if next_step and (reason := marking_conflict(preview.pelt)):
            screen._ww_marking_choice = MarkingChoice(screen, reason, lambda: finish(screen, event, next_step, preview, skill))
            return
        return finish(screen, event, next_step, preview, skill)

    def finish(screen, event, next_step, preview, skill):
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
    from . import neighbor_setup

    check_name = cls.name_entry_error

    @wraps(check_name)
    def name_error(screen, name):
        error = check_name(screen, name)
        if not error and screen.sub_screen == "name clan":
            if any(key and key.casefold() == neighbor_setup.prefix(name).casefold()
                   for key, _ in neighbor_setup.active(screen)):
                return "A neighboring Clan already has that name."
        return error

    cls.name_entry_error = name_error
    _keep_custom_cat(cls)
    start, event, clear, leave = (
        cls.screen_switches,
        cls.handle_event,
        cls.clear_all_page,
        cls.exit_screen,
    )
    prepare, rebuild = cls.display_change_prepare_rebuild, cls.display_change_rebuild

    def close(screen):
        other = getattr(screen, "_ww_customize", None)
        if other and other.alive():
            other.kill()
        screen._ww_customize = None
        decision = getattr(screen, "_ww_marking_choice", None)
        if decision and decision.window.alive():
            decision.window.kill()
        screen._ww_marking_choice = None
        names = getattr(screen, "_ww_name_editor", None)
        if names is not None and names.alive():
            names.kill()
        screen._ww_name_editor = None
        backgrounds = getattr(screen, "_ww_background_picker", None)
        if backgrounds is not None and backgrounds.window.alive():
            backgrounds.window.kill()
        picker = getattr(screen, "_ww_color_picker", None)
        if picker is not None and picker.alive():
            picker.kill()
        screen._ww_color_picker = None
        view = getattr(screen, "_ww_play_window", None)
        if view is not None:
            view.close()
        screen._ww_play_window = None

    @wraps(start)
    def switch(screen, *args, **kwargs):
        close(screen)
        draft = kwargs.get("draft")
        from .initial_parentage import starting_choice
        from scripts.cat.enums import CatSocial

        if draft and normal() and draft["fields"].get("social") != CatSocial.CLANCAT:
            draft = dict(draft, fields=dict(draft["fields"], social=CatSocial.CLANCAT, selected_camp_tab=1))
            kwargs["draft"] = draft

        screen.ww_warrior_code = list(draft["fields"].get("ww_warrior_code", warrior_code.RULES) if draft else warrior_code.RULES)
        screen._ww_background = starting_choice(draft["fields"].get("_ww_background")) if draft else "random"
        screen._ww_littermates = draft["fields"].get("_ww_littermates") if draft else None
        screen._ww_names = deepcopy(draft["fields"].get("_ww_names", {})) if draft else {}
        screen._ww_total = draft["fields"].get("_ww_total", 4) if draft else 4
        screen._ww_neighbors = deepcopy(draft["fields"].get("_ww_neighbors", [])) if draft else []
        screen._ww_clan_color = draft["fields"].get("_ww_clan_color") if draft else None
        if not draft:
            screen._ww_editor = screen._ww_kit_name = None
        screen._ww_play_preferences = (
            deepcopy(draft["fields"].get("_ww_play_preferences", policy.defaults()))
            if draft
            else policy.defaults()
        )
        return name_generation.during_setup(start)(screen, *args, **kwargs)

    def attach(native):
        @wraps(native)
        def page(screen, *args, **kwargs):
            if normal() and native.__name__ in ("open_name_cat", "open_choose_background"):
                from scripts.cat.enums import CatSocial
                from .initial_parentage import STARTING_CHOICES, starting_choice

                screen._ww_background = starting_choice(screen._ww_background)
                home = CatSocial(STARTING_CHOICES[screen._ww_background][1])
                if screen.social != home:
                    screen.social = home
                    screen.selected_camp_tab = 1
            result = native(screen, *args, **kwargs)
            if normal() and screen.sub_screen in STAGES:
                if screen.sub_screen == "choose name":
                    littermate_buttons(screen)
                if screen.sub_screen == "name clan":
                    neighbor_setup.setup_row(screen, static)
                    screen.elements["ww_color"] = static(ui.button(
                        None, (610, 595, 160, 30),
                        "Edit Clan color" if screen._ww_clan_color is not None else "Clan color",
                    ))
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

    @name_generation.during_setup
    @wraps(event)
    def handle(screen, ev):
        from integration.core_features.journal_ui import entry_pressed

        decision = getattr(screen, "_ww_marking_choice", None)
        if decision and decision.window.alive():
            return decision.handle(ev)
        backgrounds = getattr(screen, "_ww_background_picker", None)
        names = getattr(screen, "_ww_name_editor", None)
        if names is not None and names.alive():
            return
        if backgrounds is not None and backgrounds.window.alive():
            return backgrounds.handle(ev)
        view = getattr(screen, "_ww_play_window", None)
        if view is not None and view.window.alive():
            return view.handle(ev)
        picker = getattr(screen, "_ww_color_picker", None)
        if picker is not None and picker.alive():
            return
        if screen.sub_screen == "choose name" and "ww_litter_title" in screen.elements:
            if entry_pressed(ev, screen.elements["ww_background"]):
                screen._ww_background_picker = BackgroundPicker(screen)
                return
            for count, _, _ in LITTERMATES:
                button = screen.elements[f"ww_litter_{count}"]
                if entry_pressed(ev, button):
                    screen.elements[f"ww_litter_{screen._ww_littermates}"].enable()
                    screen._ww_littermates = count
                    button.disable()
                    screen.elements["ww_litter_title"].set_text(littermate_title(count))
                    return
        other = getattr(screen, "_ww_customize", None)
        if other and other.alive():
            return
        if screen.sub_screen == "name clan" and "ww_customize" in screen.elements:
            if entry_pressed(ev, screen.elements["ww_customize"]):
                screen._ww_customize = neighbor_setup.editor(screen)
                return
            for count in neighbor_setup.TOTALS:
                if entry_pressed(ev, screen.elements[f"ww_total_{count}"]):
                    screen.elements[f"ww_total_{screen._ww_total}"].enable()
                    screen._ww_total = count
                    screen.elements[f"ww_total_{count}"].disable()
                    screen.elements["error"].hide()
                    return
        if normal() and entry_pressed(ev, screen.elements.get("ww_color")):
            from .clan_colors import editor
            screen._ww_color_picker = editor(screen, starting=True)
            return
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
            state["clan_draft"]["fields"]["ww_warrior_code"] = list(screen.ww_warrior_code)
            state["clan_draft"]["fields"]["_ww_background"] = screen._ww_background
            state["clan_draft"]["fields"]["_ww_littermates"] = screen._ww_littermates
            state["clan_draft"]["fields"]["_ww_names"] = deepcopy(screen._ww_names)
            state["clan_draft"]["fields"]["_ww_total"] = screen._ww_total
            state["clan_draft"]["fields"]["_ww_neighbors"] = deepcopy(screen._ww_neighbors)
            state["clan_draft"]["fields"]["_ww_clan_color"] = screen._ww_clan_color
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
    cls.save_clan = name_generation.during_setup(cls.save_clan)
    cls._ww_starting_preferences = True
