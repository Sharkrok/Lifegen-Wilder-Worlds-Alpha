from html import escape
import pygame, pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.settings import game_setting_get
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from .remembrance import entries


def button(container, rect, label, *, style=ButtonStyles.SQUOVAL, tooltip=None):
    images = get_button_dict(style, rect[2:]).copy()
    if container is not None:
        images["selected"] = images["hovered"]
    return UISurfaceImageButton(
        ui_scale(pygame.Rect(rect)),
        label,
        images,
        manager=MANAGER,
        container=container,
        object_id=f"@buttonstyles_{style.value}",
        tool_tip_text=tooltip,
    )


def close(profile):
    for name in (
        "_ww_remembrance_window",
        "_ww_remembrance_entry",
        "_ww_life_window",
        "_ww_life_entry",
    ):
        widget = getattr(profile, name, None)
        if widget is not None:
            setattr(profile, name, None)
            widget.kill()


def attach(profile, game):
    if (
        profile.open_tab != "history"
        or "a-thousand-moons" not in game._wilder_worlds_runtime.selected
    ):
        return
    old = getattr(profile, "_ww_remembrance_entry", None)
    if old is not None:
        old.kill()

    profile._ww_remembrance_entry = button(None, (371, 658, 108, 30), "Remembrance")
    old = getattr(profile, "_ww_life_entry", None)
    if old is not None:
        old.kill()
    profile._ww_life_entry = button(None, (274, 658, 93, 30), "Life stories")


def handle(profile, event, game):
    if getattr(event, "_ww_remembrance_handled", False):
        return True
    for name in ("_ww_life_window", "_ww_remembrance_window"):
        window = getattr(profile, name, None)
        if window is not None and window.alive():
            if event.type == pygame.KEYDOWN:
                window.process_event(event)
            return True
    if profile.open_tab != "history":
        return False
    keyboard = (
        event.type == pygame.KEYDOWN
        and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        and game_setting_get("keybinds")
        and not event.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)
    )
    pressed = event.type == pygame_gui.UI_BUTTON_START_PRESS
    if not (pressed or keyboard):
        return False

    from .life_history_ui import LifeHistoryWindow

    for kind in (RemembranceWindow, LifeHistoryWindow):
        entry = getattr(profile, kind.profile_entry, None)
        if entry is None or not (entry.alive() and entry.visible and entry.is_enabled):
            continue
        if (pressed and event.ui_element is entry) or (keyboard and entry.is_focused):
            setattr(profile, kind.profile_window, kind(profile, game))
            return True
    return False


def view_context(profile, game):
    from integration.quarter_moon.clock import Calendar

    clan = game.clan
    try:
        clock = (
            Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
            if clan is not None
            else None
        )
    except (ValueError, TypeError):
        clock = None
    return (
        clan,
        getattr(clan, "your_cat", None),
        game._wilder_worlds_runtime,
        profile.the_cat,
        clock,
    )


def capture_display(profile):
    from integration.core_features.journal_ui import reading_position

    for name in ("_ww_remembrance_window", "_ww_life_window"):
        window = getattr(profile, name, None)
        if window is not None and window.admit_context():
            return (
                window._view_context,
                profile.open_sub_tab,
                name,
                window.page,
                getattr(window, "category", None),
                reading_position(window.body),
                window.keyboard_choice,
            )
    return None


def restore_display(profile, game, state):
    if state is None:
        return
    context, sub_tab, name, page, category, position, keyboard_choice = state
    if context != view_context(profile, game):
        return
    from integration.core_features.journal_ui import restore_reading_position

    profile.open_sub_tab = sub_tab
    profile.toggle_history_tab(sub_tab_switch=True)
    if name == "_ww_life_window":
        from .life_history_ui import LifeHistoryWindow

        window = LifeHistoryWindow(profile, game, category=category, page=page)
    else:
        window = RemembranceWindow(profile, game, page=page)
    setattr(profile, name, window)
    restore_reading_position(window.body, position)
    window.focus_action(keyboard_choice)


class RemembranceWindow(GameWindow):
    page_size = 3
    profile_entry = "_ww_remembrance_entry"
    profile_window = "_ww_remembrance_window"

    def __init__(self, profile, game, *, page=0):
        from scripts.cat.cats import Cat
        from integration.quarter_moon.clock import Calendar

        self.host = profile
        self.cat = profile.the_cat
        self.page = page
        self.widgets = []
        self.controls = {}
        self.notice = ""
        self.filters = {}
        self.keyboard_choice = None
        self.capture_context(game)
        now = Calendar.load(
            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
        ).tick
        if "echoes-of-the-clans" in game._wilder_worlds_runtime.selected:
            from expansions.echoes_of_the_clans.death_news import known_memory

            known = lambda recipient, row: known_memory(recipient, row, Cat, game)
        else:
            from wilder_worlds_core.death_knowledge import known_memory

            known = lambda recipient, row: (
                recipient is self.cat or known_memory(recipient, row, Cat, game)
            )
        try:
            self.rows = entries(self.cat, game.clan.your_cat, now, known_loss=known)
        except (ValueError, TypeError, KeyError):
            self.rows = ()
            self.notice = "This history needs review before it can be shown."
        super().__init__(ui_scale(pygame.Rect(55, 65, 690, 565)))
        self.draw()

    def capture_context(self, game):
        self._context_game = game
        self._view_context = view_context(self.host, game)

    def admit_context(self):
        if not self.alive():
            return False
        if self._view_context != view_context(self.host, self._context_game):
            self.kill()
            return False
        return True

    def update(self, time_delta):
        if not self.admit_context():
            return
        return super().update(time_delta)

    def text(self, rect, value, *, centered=False, escaped_html=False):
        from wilder_worlds_core.name_mentions import bound

        html = value if escaped_html else escape(str(value)).replace("\n", "<br>")
        html = bound(html, {})
        widget = pygame_gui.elements.UITextBox(
            html,
            ui_scale(pygame.Rect(rect)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizcenter"
            if centered
            else "#text_box_30_horizleft",
        )
        self.widgets.append(widget)
        return widget

    def title(self, label):
        from scripts.events_module.text_adjust import shorten_text_to_fit
        from wilder_worlds_core.name_cards import environment
        from wilder_worlds_core.name_mentions import bound, recorded_catalog

        name = shorten_text_to_fit(
            str(self.cat.name), 420, 16, font_type="resources/fonts/NotoSans-Bold.ttf"
        )
        _, cats = environment()
        names = recorded_catalog(
            [dict(id=str(self.cat.ID), name=name)], cats, involved=[str(self.cat.ID)]
        )
        title = bound(escape(name), names) + " - " + escape(label)
        self.text(
            (35, 8, 620, 40), "<b>" + title + "</b>", centered=True, escaped_html=True
        )

    def page_count(self):
        return max(1, (len(self.rows) + self.page_size - 1) // self.page_size)

    def pagination(self):
        from scripts.ui.icon import Icon

        pages = self.page_count()
        self.text((295, 475, 100, 34), f"{self.page + 1} / {pages}", centered=True)
        arrows = (
            (255, Icon.ARROW_LEFT, -1, self.page > 0, "Previous page"),
            (401, Icon.ARROW_RIGHT, 1, self.page + 1 < pages, "Next page"),
        )
        for x, icon, delta, enabled, tooltip in arrows:
            widget = button(
                self, (x, 475, 34, 34), icon, style=ButtonStyles.ICON, tooltip=tooltip
            )
            self.widgets.append(widget)
            self.controls[widget] = delta
            if not enabled:
                widget.disable()
        hints = []
        if game_setting_get("keybinds"):
            if self.keyboard_controls():
                hints.append("Tab / Enter choose.")
            if self.body.scroll_bar is not None:
                hints.append("Up / Down scroll.")
            if pages > 1:
                hints.append("PgUp / PgDn change page.")
        hints.append("Esc closes.")
        self.text((20, 517, 630, 34), " ".join(hints), centered=True)
        self.focus_action(self.keyboard_choice)

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.controls = {}
        self.page = min(self.page, self.page_count() - 1)
        self.title("Remembrance")
        self.text(
            (20, 54, 630, 84),
            "Dates show when grief began. Known losses with a recorded name can inspire a Memorial name in the Personal tab.",
        )
        first = self.page * self.page_size
        visible = self.rows[first : first + self.page_size]
        from wilder_worlds_core.name_cards import environment

        _, cats = environment()
        body = "<br><br>".join(row.html(cats) for row in visible)
        self.body = self.text(
            (20, 142, 630, 316),
            body
            or escape(self.notice or "No remembered losses are available to view."),
            escaped_html=True,
        )
        self.pagination()

    def keyboard_controls(self):
        return {
            action: widget
            for widget, action in (self.filters | self.controls).items()
            if widget.is_enabled and widget.visible
        }

    def focus_action(self, action):
        controls = self.keyboard_controls()
        previous = controls.get(self.keyboard_choice)
        if previous is not None:
            previous.unselect()
        widget = controls.get(action) if game_setting_get("keybinds") else None
        self.keyboard_choice = action if widget is not None else None
        if widget is not None:
            MANAGER.set_focus_set(widget.get_focus_set())
            widget.select()

    def activate(self, action):
        if isinstance(action, str):
            self.category = action
            self.page = 0
        else:
            page = self.page + action
            if not 0 <= page < self.page_count():
                return
            self.page = page
        self.draw()

    def handle_key(self, event):
        key = event.key
        if key == pygame.K_ESCAPE:
            self.kill()
            return True
        modifiers = getattr(event, "mod", 0)
        if not game_setting_get("keybinds") or modifiers & (
            pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI
        ):
            return False
        if key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.activate(-1 if key == pygame.K_PAGEUP else 1)
            return True
        if key in (pygame.K_UP, pygame.K_DOWN):
            rail = self.body.scroll_bar
            if rail is not None:
                direction = -1 if key == pygame.K_UP else 1
                target = rail.start_percentage + direction * rail.visible_percentage / 4
                rail.set_scroll_from_start_percentage(
                    max(0, min(1 - rail.visible_percentage, target))
                )
            return True
        controls = self.keyboard_controls()
        if key == pygame.K_TAB and controls:
            order = list(controls)
            backwards = bool(modifiers & pygame.KMOD_SHIFT)
            if self.keyboard_choice in controls:
                index = order.index(self.keyboard_choice) + (-1 if backwards else 1)
            else:
                index = -1 if backwards else 0
            self.focus_action(order[index % len(order)])
            return True
        if (
            key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and self.keyboard_choice in controls
        ):
            self.activate(self.keyboard_choice)
            return True
        return False

    def process_event(self, event):
        if not self.admit_context() or getattr(event, "_ww_remembrance_handled", False):
            return True
        if event.type == pygame.KEYDOWN and self.handle_key(event):
            event._ww_remembrance_handled = True
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            widget = getattr(event, "ui_element", None)
            action = (self.filters | self.controls).get(widget)
            if action is not None:
                if widget.is_enabled:
                    self.focus_action(None)
                    self.activate(action)
                return True
        return super().process_event(event)

    def kill(self):
        current = getattr(self.host, self.profile_window, None) is self
        if current:
            setattr(self.host, self.profile_window, None)
        super().kill()
        if (
            current
            and self.host.open_tab == "history"
            and self._view_context == view_context(self.host, self._context_game)
        ):
            entry = getattr(self.host, self.profile_entry, None)
            if (
                entry is not None
                and entry.alive()
                and entry.visible
                and entry.is_enabled
            ):
                MANAGER.set_focus_set(entry.get_focus_set())
