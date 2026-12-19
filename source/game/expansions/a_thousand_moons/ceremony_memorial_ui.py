from functools import wraps
from html import escape
import pygame
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.settings import game_setting_get
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.icon import Icon
from scripts.ui.generate_button import ButtonStyles
from .remembrance_ui import button
from . import ceremony_memorials as memories


def frame(game):
    cat = game.clan.your_cat
    return (
        game.clan,
        cat,
        game._wilder_worlds_runtime,
        memories.clock(game),
        cat.name.prefix,
        cat.name.suffix,
    )


class MemorialCeremonyWindow(GameWindow):
    page_size = 4

    def __init__(self, host, game):
        self.host, self.game, self.cat = host, game, game.clan.your_cat
        self.context = frame(game)
        self.page = 0
        self.widgets, self.actions = [], {}
        self.focused_action = None
        self.notice = ""
        GameWindow.__init__(
            self,
            ui_scale(pygame.Rect(105, 100, 590, 470)),
            click_outside_to_close=False,
        )
        self.draw()

    def current(self):
        return self.alive() and frame(self.game) == self.context

    def text(self, rect, value, *, title=False):
        widget = UITextBoxTweaked(
            value,
            ui_scale(pygame.Rect(rect)),
            container=self,
            manager=MANAGER,
            object_id="#text_box_30_horizcenter" if title else "#text_box_30_horizleft",
        )
        self.widgets.append(widget)
        return widget

    def control(self, rect, label, action, tooltip=None, *, style=ButtonStyles.SQUOVAL):
        widget = button(self, rect, label, tooltip=tooltip, style=style)
        self.widgets.append(widget)
        self.actions[widget] = action
        return widget

    def draw(self):
        from scripts.cat.cats import Cat
        from scripts.events_module.text_adjust import shorten_text_to_fit

        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.text((25, 14, 530, 42), "<b>Your warrior name</b>", title=True)
        try:
            rows = memories.options(self.cat, self.game, Cat)
            book = memories.read(self.cat, memories.clock(self.game))
            ceremony = book["ceremony"]
            default = str(self.cat.name)
        except (ValueError, TypeError, KeyError, AttributeError):
            rows, default = [], str(self.cat.name)
            self.notice = "These warrior-name memories need review before your ceremony can continue."
        self.text(
            (25, 61, 530, 95),
            escape(
                self.notice
                or "You can honor someone close whom you lost during your apprenticeship. "
                "Choose a suffix from their name, or keep the name chosen for you."
            ),
        )
        pages = max(1, (len(rows) + self.page_size - 1) // self.page_size)
        self.page = max(0, min(self.page, pages - 1))
        for index, row in enumerate(
            rows[self.page * self.page_size : (self.page + 1) * self.page_size]
        ):
            name = self.cat.name.prefix + row["suffix"]
            tooltip = name + " — in memory of " + row["name"] + " (" + row["tie"] + ")"
            label = shorten_text_to_fit(name, 480, 16, "clangen")
            self.control(
                (30, 165 + index * 43, 520, 30),
                label,
                ("choose", row["episode"], row["part"]),
                tooltip,
            )
        if not rows and not self.notice:
            self.text(
                (30, 172, 520, 120),
                "No remembered losses are currently available for this choice. "
                "You can keep the name chosen for you.",
            )
        previous = self.control(
            (185, 345, 30, 30),
            Icon.ARROW_LEFT,
            ("page", -1),
            "Previous page",
            style=ButtonStyles.ICON,
        )
        following = self.control(
            (365, 345, 30, 30),
            Icon.ARROW_RIGHT,
            ("page", 1),
            "Next page",
            style=ButtonStyles.ICON,
        )
        self.text((240, 343, 110, 40), f"{self.page + 1} / {pages}", title=True)
        if not self.page:
            previous.disable()
        if self.page + 1 == pages:
            following.disable()
        label = "Keep " + shorten_text_to_fit(default, 360, 16, "clangen")
        normal = self.control(
            (75, 404, 430, 30),
            label,
            ("keep",),
            "Keep the name chosen for your ceremony: " + default,
        )
        if self.notice:
            normal.disable()

    def answer(self, action):
        if not self.current():
            self.kill()
            return
        if action[0] == "page":
            self.page += action[1]
            self.focused_action = None
            self.draw()
            return
        from integration.quarter_moon.acute_boundary import world_lock
        from scripts.cat.cats import Cat
        import scripts.events as events

        lock = world_lock(self.game)
        if not lock.acquire(blocking=False):
            self.notice = "Wait for the current turn before choosing your warrior name."
            self.draw()
            return
        try:
            if not self.current():
                self.kill()
                return
            choice = (action[1], action[2]) if action[0] == "choose" else None
            if not memories.confirm(
                self.cat, choice, self.game, Cat, events.generate_ceremony
            ):
                self.notice = "The available memories changed. Close and reopen your warrior-name choice."
                self.draw()
                return
            self.kill()
            self.host.update_display_events_lists()
            self.host.update_events_display()
        except (ValueError, TypeError, KeyError, AttributeError):
            self.notice = "These warrior-name memories need review before your ceremony can continue."
            self.draw()
        finally:
            lock.release()

    def update(self, time_delta):
        if not self.current():
            self.kill()
            return
        return super().update(time_delta)

    def process_event(self, event):
        if event.type == pygame.KEYDOWN:
            if getattr(event, "_ww_memorial_ceremony_handled", None) is self:
                return True
            event._ww_memorial_ceremony_handled = self
        if not self.current():
            self.kill()
            return True
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element in self.actions
        ):
            widget = event.ui_element
            if widget.alive() and widget.visible and widget.is_enabled:
                self.answer(self.actions[widget])
            return True
        if event.type == pygame.KEYDOWN and game_setting_get("keybinds"):
            if event.key == pygame.K_ESCAPE:
                self.kill()
                return True
            enabled = [
                widget
                for widget in self.actions
                if widget.alive() and widget.visible and widget.is_enabled
            ]
            if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB) and enabled:
                current = next(
                    (
                        i
                        for i, widget in enumerate(enabled)
                        if self.actions[widget] == self.focused_action
                    ),
                    -1,
                )
                direction = (
                    -1
                    if event.key == pygame.K_UP
                    or event.key == pygame.K_TAB
                    and event.mod & pygame.KMOD_SHIFT
                    else 1
                )
                selected = enabled[(current + direction) % len(enabled)]
                self.focused_action = self.actions[selected]
                MANAGER.set_focus_set(selected.get_focus_set())
                selected.focus()
                return True
            if (
                event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                and self.focused_action is not None
            ):
                self.answer(self.focused_action)
                return True
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                action = ("page", -1 if event.key == pygame.K_PAGEUP else 1)
                if any(
                    self.actions[widget] == action and widget.is_enabled
                    for widget in enabled
                ):
                    self.answer(action)
                return True
        return super().process_event(event)


def install(owner, game):
    if getattr(owner, "_ww_ceremony_memorials", False):
        raise RuntimeError("Warrior-name ceremony UI is already installed")
    native_use, native_handle, native_enter = (
        owner.on_use,
        owner.handle_event,
        owner.screen_switches,
    )

    def available():
        try:
            return memories.pending(game.clan.your_cat, game)
        except (ValueError, TypeError, KeyError, AttributeError):
            return False

    def open_choice(screen):
        from integration.quarter_moon.milestone_choices import active_choice

        if active_choice(screen) is not None or not available():
            return
        screen._ww_memorial_prompted = True
        screen._ww_event_choice = MemorialCeremonyWindow(screen, game)

    @wraps(native_use)
    def use(screen):
        result = native_use(screen)
        worker = getattr(screen, "events_thread", None)
        if (worker is None or not worker.is_alive()) and not getattr(
            screen, "_ww_memorial_prompted", False
        ):
            open_choice(screen)
        return result

    @wraps(native_enter)
    def enter(screen, *args, **kwargs):
        screen._ww_memorial_prompted = False
        return native_enter(screen, *args, **kwargs)

    @wraps(native_handle)
    def handle(screen, event):
        if (
            event.type == pygame_gui.UI_BUTTON_PRESSED
            and getattr(event, "ui_element", None) is screen.timeskip_button
            and available()
        ):
            open_choice(screen)
            return
        window = getattr(screen, "_ww_event_choice", None)
        if (
            isinstance(window, MemorialCeremonyWindow)
            and window.alive()
            and event.type == pygame.KEYDOWN
        ):
            window.process_event(event)
            return
        return native_handle(screen, event)

    owner.on_use, owner.handle_event, owner.screen_switches = use, handle, enter
    owner._ww_ceremony_memorials = True
