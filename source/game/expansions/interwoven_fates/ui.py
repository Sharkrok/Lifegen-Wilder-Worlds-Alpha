from html import escape
from . import qpr, native as host


def player_cat(game):
    from scripts.cat.cats import Cat

    actor = game.clan.your_cat
    return actor if hasattr(actor, "ID") else Cat.fetch_cat(actor)


class QPRWindow:
    def __init__(self, target, *, resume=None):
        self.open_window(
            target, (100, 80, 600, 510), "Queerplatonic partnerships", resume=resume
        )

    def open_window(self, target, rect, title, *, resume):
        import pygame
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.widgets, self.actions = [], {}
        self.keyboard_focus = None
        self.message = resume["message"] if resume is not None else ""
        window = GameWindow(ui_scale(pygame.Rect(rect)))
        self.bind_window(target, window)
        UITextBoxTweaked(
            title,
            ui_scale(pygame.Rect(44, 8, rect[2] - 88, 30)),
            object_id="#text_box_34_horizcenter",
            container=window,
        )
        self.draw()
        if resume is not None and self.window.alive():
            from integration.core_features.journal_ui import restore_reading_position
            from scripts.game_structure.game.settings import game_setting_get

            restore_reading_position(self.body_text, resume["reading_position"])
            if (
                game_setting_get("keybinds")
                and self.focus_context() == resume["keyboard_context"]
            ):
                self.focus_action(resume["keyboard_focus"])

    def capture_display(self):
        from integration.core_features.journal_ui import reading_position

        return {
            "message": self.message,
            "reading_position": reading_position(self.body_text),
            "keyboard_focus": self.keyboard_focus,
            "keyboard_context": self.focus_context(),
        }

    def focus_context(self):
        return self.decision_link

    def bind_window(self, target, window):
        from scripts.game_structure import game

        self.window, self.target = window, target
        self.actor, self.clan = player_cat(game), game.clan
        self.runtime, self.started_tick = game._wilder_worlds_runtime, host.tick(game)
        window.set_blocking(True)
        native_update = window.update

        def update(time_delta):
            if self.admit_frame():
                return native_update(time_delta)

        window.update = update

    def context_is_current(self):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        try:
            return (
                game.clan is self.clan
                and host.available(game)
                and game._wilder_worlds_runtime is self.runtime
                and self.actor is not None
                and player_cat(game) is self.actor
                and Cat.all_cats.get(str(self.actor.ID)) is self.actor
                and Cat.all_cats.get(str(self.target.ID)) is self.target
                and host.tick(game) == self.started_tick
            )
        except (TypeError, ValueError):
            return False

    def admit_frame(self):
        if not self.window.alive():
            return False
        if self.context_is_current():
            return True
        self.close()
        return False

    def button(self, rect, label, action):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.generate_button import get_button_dict, ButtonStyles
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton

        images = dict(get_button_dict(ButtonStyles.SQUOVAL, rect[2:]))

        images["selected"] = images["hovered"]
        button = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            label,
            images,
            manager=MANAGER,
            container=self.window,
            object_id="@buttonstyles_squoval",
        )
        self.widgets.append(button)
        self.actions[button] = action
        return button

    def draw(self):
        if not self.admit_frame():
            return
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.keyboard_focus = self.decision_link = None
        actor, enabled, moon = self.actor, host.enabled(), game.clan.age
        lines = [
            "A committed queerplatonic bond. It does not require romance, change mates, or initiate pregnancy.",
            "",
        ]
        if actor is None:
            lines.append("No main character is available.")
        else:
            try:
                partners = []
                links = qpr.read(actor)["partners"]
                self.decision_link = links.get(str(self.target.ID))
                for key, link in links.items():
                    if link["status"] == "active":
                        cat = Cat.fetch_cat(key)
                        partners.append(
                            str(cat.name) if cat else "Unrecorded cat " + key
                        )
                lines += [
                    "Your recorded QPR partners: " + (", ".join(partners) or "None"),
                    "",
                ]
                if str(actor.ID) == str(self.target.ID):
                    lines.append(
                        "Open another adult cat’s profile to propose a QPR or manage your bond."
                    )
                else:
                    current = qpr.state(actor, self.target, enabled=enabled)
                    lines += [
                        str(actor.name) + " and " + str(self.target.name),
                        "Status: " + current,
                        "",
                    ]
                    qpr.eligible(
                        actor, self.target, enabled=enabled, related=host.related
                    )
                    if current == "active":
                        self.button((175, 375, 220, 30), "End QPR", "end")
                    elif current == "pending":
                        if self.decision_link["proposer"] == str(self.target.ID):
                            self.button((55, 375, 220, 30), "Accept QPR", "accept")
                            self.button((295, 375, 220, 30), "Decline QPR", "decline")
                        else:
                            lines.append("This proposal is awaiting their answer.")
                    else:
                        lines.append(
                            "The other cat may accept or decline. Their willingness uses mutual friendship, trust and comfort; attraction is not required."
                        )
                        link = self.decision_link
                        if (
                            host.remaining(game, actor, self.target) > 0
                            or link
                            and moon - link["moon"] < 8
                        ):
                            lines.append("Give each other time before asking again.")
                        else:
                            self.button((175, 375, 220, 30), "Propose QPR", "offer")
            except qpr.QPRError as error:
                lines.append(str(error))
        self.draw_text(lines, 320)
        self.button((175, 420, 220, 30), "Close", "close")
        self.draw_keyboard_hint(459)

    def draw_text(self, lines, height, *, top=42):
        import pygame
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        if self.message:
            lines = [*lines, "", self.message] if lines else [self.message]
        self.body_text = UITextBoxTweaked(
            escape("\n".join(lines)).replace("\n", "<br>"),
            ui_scale(pygame.Rect(15, top, 550, height)),
            object_id="#text_box_30_horizleft",
            container=self.window,
        )
        self.widgets.append(self.body_text)

    def draw_keyboard_hint(self, y):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        if game_setting_get("keybinds"):
            hint = "Tab or arrows to move. Enter to choose."
            if self.body_text.scroll_bar is not None:
                hint += " PgUp/PgDn to read."
            self.widgets.append(
                UITextBoxTweaked(
                    hint,
                    ui_scale(pygame.Rect(15, y, 550, 38)),
                    object_id="#text_box_22_horizcenter",
                    container=self.window,
                )
            )

    def focus_action(self, action):
        for button, choice in self.actions.items():
            if choice == self.keyboard_focus:
                button.unselect()
        self.keyboard_focus = None
        for button, choice in self.actions.items():
            if choice == action and button.is_enabled and button.visible:
                button.select()
                self.keyboard_focus = action
                break

    def handle_key(self, event):
        import pygame

        key = event.key
        order = [
            action
            for button, action in self.actions.items()
            if button.is_enabled and button.visible
        ]
        if (
            key
            in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT)
            and order
        ):
            backwards = key in (pygame.K_UP, pygame.K_LEFT) or (
                key == pygame.K_TAB and getattr(event, "mod", 0) & pygame.KMOD_SHIFT
            )
            if self.keyboard_focus in order:
                index = order.index(self.keyboard_focus) + (-1 if backwards else 1)
            else:
                index = -1 if backwards else 0
            self.focus_action(order[index % len(order)])
        elif (
            key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.keyboard_focus in order
        ):
            return self.activate(self.keyboard_focus)
        elif (
            key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN)
            and (bar := self.body_text.scroll_bar) is not None
        ):
            direction = 1 if key == pygame.K_PAGEDOWN else -1
            bar.set_scroll_from_start_percentage(
                bar.start_percentage + direction * bar.visible_percentage
            )
        return True

    def handle(self, event):
        if not self.admit_frame():
            return True
        import pygame
        import pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if event.type == pygame_gui.UI_WINDOW_CLOSE and event.ui_element == self.window:
            self.close()
            return True
        if event.type == pygame.KEYDOWN and game_setting_get("keybinds"):
            return self.handle_key(event)
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element in self.actions
            and event.ui_element.is_enabled
        ):
            return self.activate(self.actions[event.ui_element])
        return False

    def activate(self, action):
        if action == "close":
            self.close()
            return True
        from scripts.game_structure import game

        try:
            self.message = host.choose(
                game,
                self.actor,
                self.target,
                action,
                expected_clan=self.clan,
                expected_tick=self.started_tick,
            )
            from scripts.game_structure.game.switches import Switch, switch_set_value

            switch_set_value(Switch.saved_clan, False)
        except (qpr.QPRError, OSError) as error:
            self.message = str(error)
        self.draw()
        return True

    def close(self):
        self.actions.clear()
        self.widgets.clear()
        if self.window.alive():
            self.window.kill()


def install_profile(owner):
    if getattr(owner, "_ww_qpr_installed", False):
        raise RuntimeError("Interwoven Profile controls are already installed")
    native_build = owner.build_profile
    native_clear = owner.clear_profile
    native_toggle = owner.toggle_relations_tab
    native_close_tab = owner.close_current_tab
    native_handle = owner.handle_event
    native_on_use = owner.on_use
    native_prepare = getattr(owner, "display_change_prepare_rebuild", None)
    native_rebuild = getattr(owner, "display_change_rebuild", None)
    entries = (
        (
            "_ww_qpr_button",
            "_ww_qpr_window",
            "QPR partnership",
            "Propose or manage a consensual queerplatonic partnership.",
        ),
        (
            "_ww_joining_button",
            "_ww_joining_window",
            "Cross-Clan Bonds",
            "Review this bond, joining trials, or a private witness choice.",
        ),
        (
            "_ww_parentage_button",
            "_ww_parentage_window",
            "Family secrets",
            "Answer questions about your kits or look back on a family secret.",
        ),
    )

    def clear(self):
        for button_key, window_key, _, _ in entries:
            popup = getattr(self, window_key, None)
            if popup is not None:
                popup.close()
            button = getattr(self, button_key, None)
            if button is not None:
                button.kill()
            setattr(self, window_key, None)
            setattr(self, button_key, None)

    def refresh(self):
        from scripts.game_structure import game

        if (
            self.open_tab != "relations"
            or getattr(game, "_echoes_profile_context", None) is not None
        ):
            return
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import ButtonStyles, get_button_dict
        from scripts.ui.scale import ui_scale
        from .joining_ui import available_on_profile

        choices = []
        if host.enabled():
            choices.append(entries[0])
        if available_on_profile(self.the_cat, game):
            choices.append(entries[1])
        from .parentage_ui import available_on_profile as parentage_available

        if parentage_available(self.the_cat, game):
            choices.append(entries[2])
        size = (172, 30)
        for index, (button_key, _, label, tooltip) in enumerate(choices):
            y = 489 + index * 36
            button = UISurfaceImageButton(
                ui_scale(pygame.Rect((235, y), size)),
                label,
                get_button_dict(ButtonStyles.SQUOVAL, size),
                object_id="@buttonstyles_squoval",
                starting_height=2,
                manager=MANAGER,
                tool_tip_text=tooltip,
            )
            setattr(self, button_key, button)

    def clear_profile(self):
        clear(self)
        return native_clear(self)

    def build(self):
        clear(self)
        result = native_build(self)
        refresh(self)
        return result

    def toggle(self):
        result = native_toggle(self)
        refresh(self)
        return result

    def close_tab(self):
        clear(self)
        return native_close_tab(self)

    def refresh_after_bond_change(self):
        popup = getattr(self, "_ww_joining_window", None)
        if popup is None or popup.window.alive() or not (popup.transferred or popup.bond_changed):
            return
        self.close_current_tab()
        self.clear_profile()
        self.build_profile()
        self.set_cat_location_bg(self.the_cat)
        self.toggle_relations_tab()
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.screen_settings import MANAGER

        if game_setting_get("keybinds") and self.open_tab == "relations":
            MANAGER.set_focus_set(self.relations_tab_button.get_focus_set())

    def finish_dialog(self):
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.screen_settings import MANAGER

        refresh_after_bond_change(self)
        for button_key, window_key, _, _ in entries:
            popup = getattr(self, window_key, None)
            if popup is None or popup.window.alive():
                continue
            setattr(self, window_key, None)
            button = getattr(self, button_key, None)
            if (
                game_setting_get("keybinds")
                and self.open_tab == "relations"
                and popup.target is self.the_cat
                and button is not None
                and button.is_enabled
            ):
                MANAGER.set_focus_set(button)

    def on_use(self):
        finish_dialog(self)
        return native_on_use(self)

    def handle(self, event):
        import pygame
        import pygame_gui
        from scripts.game_structure import game
        from scripts.game_structure.game.settings import game_setting_get
        from .joining_ui import JoiningWindow
        from .parentage_ui import ParentageWindow

        finish_dialog(self)
        for _, window_key, _, _ in entries:
            popup = getattr(self, window_key, None)
            if popup is not None and popup.window.alive():
                if (
                    event.type == pygame.KEYDOWN
                    and event.key == pygame.K_ESCAPE
                    and game_setting_get("keybinds")
                ):
                    popup.close()
                else:
                    popup.handle(event)
                finish_dialog(self)
                return

        click = event.type == pygame_gui.UI_BUTTON_START_PRESS
        confirm = (
            event.type == pygame.KEYDOWN
            and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and game_setting_get("keybinds")
        )
        if (
            self.open_tab == "relations"
            and getattr(game, "_echoes_profile_context", None) is None
            and (click or confirm)
        ):
            for (button_key, window_key, _, _), window_type in zip(
                entries, (QPRWindow, JoiningWindow, ParentageWindow)
            ):
                button = getattr(self, button_key, None)
                if (
                    button is not None
                    and button.is_enabled
                    and (event.ui_element is button if click else button.is_focused)
                ):
                    setattr(self, window_key, window_type(self.the_cat))
                    return
        return native_handle(self, event)

    def prepare_display(self, state):
        from scripts.game_structure.game.settings import game_setting_get

        finish_dialog(self)
        native_prepare(self, state)
        for button_key, window_key, _, _ in entries:
            popup = getattr(self, window_key, None)
            if popup is not None and popup.admit_frame():
                state["ww_interwoven_dialog"] = (
                    button_key,
                    window_key,
                    popup,
                    popup.capture_display(),
                )
                return
        if self.open_tab == "relations" and game_setting_get("keybinds"):
            for button_key, _, _, _ in entries:
                button = getattr(self, button_key, None)
                if button is not None and button.is_focused:
                    state["ww_interwoven_focus"] = button_key, self.the_cat
                    return

    def rebuild_display(self, state):
        from scripts.game_structure import game
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.screen_settings import MANAGER

        native_rebuild(self, state)
        retained = state.get("ww_interwoven_dialog")
        if getattr(game, "_echoes_profile_context", None) is not None:
            return
        if retained is None:
            focused = state.get("ww_interwoven_focus")
            if (
                focused is not None
                and self.the_cat is focused[1]
                and game_setting_get("keybinds")
            ):
                if self.open_tab != "relations":
                    self.toggle_relations_tab()
                button = getattr(self, focused[0], None)
                if button is not None and button.is_enabled:
                    MANAGER.set_focus_set(button)
            return
        button_key, window_key, popup, view = retained
        if self.the_cat is not popup.target or not popup.context_is_current():
            return
        if self.open_tab != "relations":
            self.toggle_relations_tab()
        button = getattr(self, button_key, None)
        if button is not None and button.is_enabled:
            setattr(self, window_key, type(popup)(self.the_cat, resume=view))

    owner.build_profile = build
    owner.clear_profile = clear_profile
    owner.toggle_relations_tab = toggle
    owner.close_current_tab = close_tab
    owner.handle_event = handle
    owner.on_use = on_use
    if native_prepare is not None and native_rebuild is not None:
        owner.display_change_prepare_rebuild = prepare_display
        owner.display_change_rebuild = rebuild_display
    owner._ww_qpr_installed = True
