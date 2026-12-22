from functools import wraps
from html import escape
from math import ceil

from . import feed_attendance as records
from .state import read
from .territorial import patrol_digest


def _position(bar):
    return bar.start_percentage if bar is not None and bar.visible else 0


def _restore(bar, position):
    if bar is not None and bar.visible:
        bar.set_scroll_from_start_percentage(position)


class GatheringFeed:
    def __init__(self, screen, owner, game, saved=None):
        self.screen, self.owner, self.game = screen, owner, game
        self.display = screen.current_display
        self.container = screen.event_display
        self.frame = game.clan, game.clan.your_cat, game._wilder_worlds_runtime
        self.controls, self.members, self.rows = {}, {}, {}
        self.strip, self.opened = None, None
        self.patrol_buttons, self.panes = {}, {}
        self.draw(saved)

    def current(self):
        return self.frame == (
            self.game.clan,
            self.game.clan.your_cat,
            self.game._wilder_worlds_runtime,
        )

    def save(self):
        return dict(
            frame=self.frame,
            opened=self.opened,
            display=self.display,
            patrol_pages={
                key: _position(pane.scroll_bar) for key, pane in self.panes.items()
            },
            vertical=_position(self.container.vert_scroll_bar),
            horizontal=_position(self.strip.horiz_scroll_bar) if self.strip else 0,
        )

    def close(self):
        if self.strip is not None:
            self.strip.kill()
        for control in (*self.controls, *self.patrol_buttons, *self.panes.values()):
            control.kill()
        self.patrol_buttons.clear()
        self.panes.clear()
        self.controls, self.members = {}, {}
        self.strip = None

    def refresh(self):
        if self.screen.event_display_containers:
            self.screen._ww_refresh_involved_cat_scroll()

    def symbol(self, report, group):
        import pygame
        from scripts.cat.sprites.load_sprites import sprites
        from scripts.ui.generate_button import get_button_dict, ButtonStyles
        from wilder_worlds_core.clan_relations import groups

        frames = dict(get_button_dict(ButtonStyles.ICON, (34, 34)))
        source = report["logos"][group]
        if not source:
            clan = groups(self.game.clan).get(group)
            source = getattr(clan, "chosen_symbol", None) if clan is not None else None
        if not source:
            return frames, report["labels"][group][:2]
        try:
            icon = sprites.get_symbol(source, force_light=True)
        except KeyError:
            return frames, report["labels"][group][:2]
        # The button face stays dark even with the light theme.
        icon = icon.copy()
        icon.fill((255, 239, 196, 0), special_flags=pygame.BLEND_RGB_MAX)
        for state, frame in list(frames.items()):
            frame = frame.copy()
            size = (
                round(frame.get_width() * 26 / 34),
                round(frame.get_height() * 26 / 34),
            )
            glyph = pygame.transform.scale(icon, size)
            frame.blit(glyph, glyph.get_rect(center=frame.get_rect().center))
            frames[state] = frame
        return frames, ""

    def patrol_button(self, report, panel, y):
        import pygame
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import ButtonStyles, get_button_dict
        from scripts.ui.scale import ui_scale_value

        _, lines = patrol_digest(self.game, report)
        if not lines:
            return y
        button = UISurfaceImageButton(
            pygame.Rect(ui_scale_value(10), y, ui_scale_value(210), ui_scale_value(32)),
            "Show patrol reports",
            dict(get_button_dict(ButtonStyles.SQUOVAL, (210, 32))),
            container=panel,
            parent_element=panel,
            object_id="@buttonstyles_squoval",
            starting_height=3,
        )
        self.patrol_buttons[button] = report["id"], lines
        return button.get_relative_rect().bottom + ui_scale_value(5)

    def toggle_patrols(self, button):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale_value

        identifier, lines = self.patrol_buttons[button]
        event, report, panel, _ = self.rows[identifier]
        if identifier in self.panes:
            self.panes.pop(identifier).kill()
            button.set_text("Show patrol reports")
        elif records.report_for_event(self.game, event) is report:
            width = panel.get_relative_rect().width - ui_scale_value(20)
            self.panes[identifier] = UITextBoxTweaked(
                "<br><br>".join(lines).replace("\n", "<br>"),
                pygame.Rect(ui_scale_value(10), 0, width, ui_scale_value(200)),
                manager=MANAGER,
                container=panel,
                object_id="#text_box_30_horizleft",
                pre_parsing_enabled=False,
            )
            button.set_text("Hide patrol reports")
        self.layout(identifier)
        if identifier in self.panes:
            self.reveal(self.panes[identifier])

    def reveal(self, element):
        # Opening a report near the bottom can put every line below the
        # visible area. Scroll just far enough to show the new content.
        viewport = self.container.get_abs_rect()
        rect = element.get_abs_rect()
        if rect.bottom > viewport.bottom:
            content = self.container.scrollable_container.get_abs_rect()
            margin = 6
            position = (rect.bottom + margin - content.top - viewport.height) / content.height
            _restore(self.container.vert_scroll_bar, position)

    def layout(self, identifier):
        from scripts.ui.scale import ui_scale_value

        # The roster and patrol reports can be open at the same time.
        _, _, panel, icons_y = self.rows[identifier]
        y = icons_y + ui_scale_value(39)
        if self.opened and self.opened[0] == identifier:
            y = self.strip.get_relative_rect().bottom + ui_scale_value(5)
        pane = self.panes.get(identifier)
        if pane is not None:
            pane.set_relative_position((ui_scale_value(10), y))
            y = pane.get_relative_rect().bottom + ui_scale_value(5)
        panel.set_dimensions((panel.get_relative_rect().width, y))
        self.refresh()

    def draw(self, saved):
        import pygame
        from scripts.ui.scale import ui_scale_value
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton

        screen = self.screen
        try:
            value = read(self.game)
            reports, error = value.get("reports", []) if value else [], ""
        except ValueError as exc:
            reports, error = [], str(exc)
        chunks = screen.page_chunks
        events = (
            chunks[screen.current_page - 1]
            if chunks and 0 < screen.current_page <= len(chunks)
            else []
        )
        for event, panel, box in zip(
            events, screen.event_display_containers, screen.event_display_boxes
        ):
            report = None
            try:
                identifier = records.identity(event)
                report = (
                    records.report_for_event(self.game, event, reports=reports)
                    if not error
                    else None
                )
            except ValueError as exc:
                identifier = True
            if report is None and identifier is None:
                continue
            for head in list(screen.involved_cat_buttons):
                if head.parent_element is panel:
                    head.kill()
                    screen.involved_cat_buttons.remove(head)
            text = event.text

            text = text.replace(records.INSTRUCTION + "<br><br>", "").replace(
                "<br><br>" + records.INSTRUCTION, ""
            )
            footer = (
                records.INSTRUCTION + " Select it again to close the list."
                if report
                else "Attendance is unavailable for this report."
            )
            box.set_text(text.rstrip() + "<br><br>" + escape(footer))
            y = box.get_relative_rect().bottom + ui_scale_value(5)
            if report is None:
                panel.set_dimensions((panel.get_relative_rect().width, y))
                continue
            identifier = report["id"]
            y = self.patrol_button(report, panel, y)
            self.rows[identifier] = event, report, panel, y
            for index, group in enumerate(report["labels"]):
                frames, label = self.symbol(report, group)
                control = UISurfaceImageButton(
                    pygame.Rect(
                        ui_scale_value(10 + index * 40),
                        y,
                        ui_scale_value(34),
                        ui_scale_value(34),
                    ),
                    label,
                    frames,
                    container=panel,
                    parent_element=panel,
                    object_id="@buttonstyles_icon",
                    starting_height=3,
                    tool_tip_text=report["labels"][group] + ": show attendees",
                )
                self.controls[control] = identifier, group
            panel.set_dimensions(
                (panel.get_relative_rect().width, y + ui_scale_value(39))
            )
        self.refresh()
        if not saved or saved["frame"] != self.frame or saved["display"] != self.display:
            return
        pages = saved.get("patrol_pages", {})
        for button, (identifier, _) in self.patrol_buttons.items():
            if identifier in pages:
                self.toggle_patrols(button)
                if identifier in self.panes:
                    _restore(self.panes[identifier].scroll_bar, pages[identifier])
        if (
            saved["opened"]
            and saved["opened"][0] in self.rows
            and saved["opened"][1] in self.rows[saved["opened"][0]][1]["attendance"]
        ):
            self.expand(tuple(saved["opened"]))
            _restore(self.strip.horiz_scroll_bar, saved["horizontal"])

    def collapse(self):
        if self.strip is not None:
            self.strip.kill()
        opened = self.opened
        self.strip, self.opened = None, None
        for control in self.controls:
            control.enable()
        self.members = {}
        if opened:
            self.layout(opened[0])

    def expand(self, key):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale_value
        from scripts.ui.elements.modified_scrolling_container import (
            UIModifiedScrollingContainer,
        )
        from scripts.ui.elements.cat_button import CatButton
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked

        if self.opened is not None:
            if self.opened == key:
                self.collapse()
            return
        event, report, panel, icons_y = self.rows[key[0]]
        current = records.report_for_event(self.game, event)
        if current is not report or key[1] not in report["attendance"]:
            return
        previous = self.screen.open_involved_cat_button
        if previous is not None:
            self.screen.make_cat_buttons(previous)
        self.opened = key
        for control, roster in self.controls.items():
            if roster != key:
                control.disable()
        y = icons_y + ui_scale_value(38)
        width = panel.get_relative_rect().width - ui_scale_value(20)
        self.strip = UIModifiedScrollingContainer(
            pygame.Rect(ui_scale_value(10), y, width, ui_scale_value(54)),
            container=panel,
            manager=MANAGER,
            starting_height=3,
            allow_scroll_x=True,
            allow_scroll_y=False,
            should_grow_automatically=False,
        )
        x, height = 0, ui_scale_value(34)
        for row in report["attendance"][key[1]]:
            available = self.owner.all_cats.get(row["id"])
            label = row["name"]
            tooltip = label + " — " + row["role"] + " at this Gathering"
            if available is None or getattr(available, "faded", False):
                tooltip += ". Profile unavailable."
            button = CatButton(
                pygame.Rect(x, 0, ui_scale_value(120), height),
                label,
                cat_id=row["id"],
                container=self.strip,
                manager=MANAGER,
                object_id="#events_cat_profile_button",
                tool_tip_text=tooltip,
            )
            measured = max(
                button.get_relative_rect().width,
                ceil(button.font.get_rect(label).width) + ui_scale_value(30),
            )
            button.set_dimensions((measured, height))
            button.rebuild_from_changed_theme_data()
            button.mask = None
            x += measured + ui_scale_value(5)
            self.members[button] = row["id"]
            if available is None or getattr(available, "faded", False):
                button.disable()
        if not report["attendance"][key[1]]:
            UITextBoxTweaked(
                "No delegates attended.",
                pygame.Rect(0, 0, width, height),
                container=self.strip,
                manager=MANAGER,
                object_id="#text_box_30_horizleft",
            )
        self.strip.set_scrollable_area_dimensions(
            (max(width, x + ui_scale_value(20)), height)
        )
        strip_height = ui_scale_value(54) if x + ui_scale_value(20) > width else height
        self.strip.set_dimensions((width, strip_height))
        self.layout(key[0])
        self.reveal(self.strip)

    def handle(self, event):
        import pygame_gui
        from scripts.screens.enums import GameScreen
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )

        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return False
        control = getattr(event, "ui_element", None)
        if (
            control not in self.controls
            and control not in self.members
            and control not in self.patrol_buttons
        ):
            return False
        worker = getattr(self.screen, "events_thread", None)
        if (
            not self.current()
            or switch_get_value(Switch.window_open)
            or worker
            and worker.is_alive()
        ):
            return True
        if control in self.patrol_buttons:
            if control.is_enabled:
                self.toggle_patrols(control)
            return True
        if control in self.controls:
            if control.is_enabled:
                self.expand(self.controls[control])
            return True
        identifier = self.members[control]
        if not control.is_enabled or self.owner.all_cats.get(identifier) is None:
            return True
        if (
            self.opened is None
            or records.report_for_event(self.game, self.rows[self.opened[0]][0]) is None
        ):
            return True
        self.screen.save_scroll_and_page_position()
        self.game._ww_gathering_feed_return = self.save()
        switch_set_value(Switch.cat, identifier)
        self.screen.change_screen(GameScreen.PROFILE)
        return True


def install(cls, owner, game):
    if cls.__dict__.get("_ww_gathering_feed_installed", False):
        return
    original_update, original_handle = cls.update_events_display, cls.handle_event
    original_enter, original_exit, original_cats = (
        cls.screen_switches,
        cls.exit_screen,
        cls.make_cat_buttons,
    )

    @wraps(original_update)
    def update(screen, *args, **kwargs):
        old = getattr(screen, "_ww_gathering_feed", None)
        saved = getattr(screen, "_ww_gathering_feed_restore", None)
        if old is not None:
            if saved is None:
                saved = old.save()
            old.close()
        screen._ww_gathering_feed = None
        result = original_update(screen, *args, **kwargs)
        position = _position(screen.event_display.vert_scroll_bar)
        feed = screen._ww_gathering_feed = GatheringFeed(screen, owner, game, saved)
        # The roster adds height. The shorter, collapsed feed can scroll only
        # part of the way back to a report near the bottom of the page.
        if saved and (feed.opened is not None or feed.panes):
            position = saved.get("vertical", position)
        _restore(screen.event_display.vert_scroll_bar, position)
        return result

    @wraps(original_cats)
    def cats(screen, *args, **kwargs):
        feed = getattr(screen, "_ww_gathering_feed", None)
        if feed is not None and feed.opened is not None:
            feed.collapse()
        return original_cats(screen, *args, **kwargs)

    @wraps(original_enter)
    def enter(screen, *args, **kwargs):
        from scripts.screens.enums import GameScreen

        saved = getattr(game, "_ww_gathering_feed_return", None)
        game._ww_gathering_feed_return = None
        if (
            saved
            and game.last_screen_forupdate == GameScreen.PROFILE
            and game.last_screen_forProfile == screen.name
        ):
            # Events builds the list twice on the way back from a profile.
            # Keep the player's place until both passes have finished.
            screen._ww_gathering_feed_restore = saved
            try:
                return original_enter(screen, *args, **kwargs)
            finally:
                screen._ww_gathering_feed_restore = None
        return original_enter(screen, *args, **kwargs)

    @wraps(original_handle)
    def handle(screen, event):
        feed = getattr(screen, "_ww_gathering_feed", None)
        if feed is not None and feed.handle(event):
            return
        return original_handle(screen, event)

    @wraps(original_exit)
    def exit_screen(screen, *args, **kwargs):
        feed = getattr(screen, "_ww_gathering_feed", None)
        if feed is not None:
            feed.close()
        screen._ww_gathering_feed = None
        return original_exit(screen, *args, **kwargs)

    cls.update_events_display, cls.make_cat_buttons = update, cats
    cls.screen_switches, cls.handle_event, cls.exit_screen = enter, handle, exit_screen
    prepare, rebuild = cls.display_change_prepare_rebuild, cls.display_change_rebuild

    @wraps(prepare)
    def prepare_display(screen, state):
        feed = getattr(screen, "_ww_gathering_feed", None)
        if feed is not None and feed.current():
            state["gathering_feed"] = feed.save()
        return prepare(screen, state)

    @wraps(rebuild)
    def rebuild_display(screen, state):
        screen._ww_gathering_feed_restore = state.pop("gathering_feed", None)
        try:
            return rebuild(screen, state)
        finally:
            screen._ww_gathering_feed_restore = None

    cls.display_change_prepare_rebuild, cls.display_change_rebuild = (
        prepare_display,
        rebuild_display,
    )
    cls._ww_gathering_feed_installed = True
