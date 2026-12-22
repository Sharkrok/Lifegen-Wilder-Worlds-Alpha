from functools import lru_cache
from html import escape
from math import ceil
from unicodedata import combining, normalize

from integration.quarter_moon.clock import Calendar
from integration.core_features.journal_ui import (
    reading_position,
    restore_reading_position,
)
from . import records, interpretations
from .archive import render, date_label
from .knowledge_sharing import residence


TABS = ("current", "archive", "actions")


@lru_cache(maxsize=2)
def choice_glyph_face(filename):
    from pygame import freetype

    return freetype.Font("resources/fonts/" + filename, 16)


def missing_choice_glyphs(filename, text):

    return choice_glyph_face(filename).get_metrics(normalize("NFD", text)).count(None)


def fit_choice(text, font, width):
    if font.size(text)[0] <= width:
        return text
    low, high = 0, len(text) - 1
    while low < high:
        middle = (low + high + 1) // 2
        if font.size(text[:middle] + "...")[0] <= width:
            low = middle
        else:
            high = middle - 1
    while low and combining(text[low]):
        low -= 1
    return text[:low] + "..."


class ProphecyJournal:
    def __init__(
        self, owner, game, *, review=None, execute=None, share=None, personal=False
    ):
        self.owner, self.game, self.review = owner, game, review
        self.execute = execute
        self.share = share
        self.pending_share = None
        self.knowledge_return = None
        self.requests = {}
        self.party_draft = None
        self.clan, self.player, self.leader = (
            game.clan,
            game.clan.your_cat,
            getattr(game.clan, "leader", None),
        )
        self.runtime = game._wilder_worlds_runtime
        self.selected = self.runtime.selected
        if interpretations.SILVERPELT not in self.selected:
            raise ValueError("Prophecies are not selected")
        self.clock = Calendar.load(
            self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
        )
        self.personal = personal
        self.residence = residence(self.clan, self.player)
        self.mode, self.page, self.notice = (
            ("knowledge" if personal else "current"),
            0,
            "",
        )
        self.open_window()

    def open_window(self):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        self.widgets, self.actions = [], {}
        self.window = GameWindow(ui_scale(pygame.Rect(40, 35, 720, 625)))
        original = self.window.process_event
        self.window.process_event = lambda event: (
            True if self.handle(event) else original(event)
        )
        self.draw()

    def same_frame(self):
        try:
            return (
                self.game.clan is self.clan
                and self.clan.your_cat is self.player
                and residence(self.clan, self.player) == self.residence
                and (self.personal or getattr(self.clan, "leader", None) is self.leader)
                and self.game._wilder_worlds_runtime is self.runtime
                and self.runtime.selected == self.selected
                and Calendar.load(
                    self.clan.age, getattr(self.clan, "_ww_weekly_clock", None)
                )
                == self.clock
            )
        except ValueError:
            return False

    def close(self):
        self.actions.clear()
        self.requests.clear()
        if self.window.alive():
            self.window.kill()

    def capture_display(self):
        choices = {
            rect: (
                labels,
                list(widget.selected_list),
                widget.vert_scroll_bar.start_percentage
                if widget.vert_scroll_bar is not None
                else 0,
            )
            for rect, (labels, widget) in self.choice_lists.items()
        }
        return (
            reading_position(self.body) if self.body is not None else None,
            choices,
            self.keyboard_focus,
        )

    def restore_display(self, state):
        self.open_window()
        self.restore_reading(state)

    def restore_reading(self, state):
        body_scroll, choices, focus = state
        if body_scroll is not None and self.body is not None:
            restore_reading_position(self.body, body_scroll)
        self.restore_controls(choices, focus)

    def restore_controls(self, choices, focus):
        for rect, (labels, widget) in self.choice_lists.items():
            previous = choices.get(rect)
            if previous is not None and previous[0] == labels:
                _, selected, scroll = previous
                widget.set_selected_list(selected)
                widget.show_selections()
                if (
                    widget.vert_scroll_bar is not None
                    and widget.vert_scroll_bar.visible
                ):
                    widget.vert_scroll_bar.set_scroll_from_start_percentage(scroll)
                    widget.update(0)
        from scripts.game_structure.game.settings import game_setting_get

        if (
            focus is not None
            and game_setting_get("keybinds")
            and any(focus in group for group in self.keyboard_groups())
        ):
            self.highlight(focus)

    def button(self, rect, text, action, *, enabled=True, style=None, tooltip=None):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import get_button_dict, ButtonStyles

        style = style or ButtonStyles.SQUOVAL
        images = get_button_dict(style, rect[2:])
        if style == ButtonStyles.SQUOVAL:
            images = dict(images, selected=images["hovered"])
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            text,
            images,
            manager=MANAGER,
            container=self.window,
            object_id=f"@buttonstyles_{style.value}",
            tool_tip_text=tooltip,
        )
        if enabled:
            self.actions[widget] = action
        else:
            widget.disable()
        self.widgets.append(widget)
        return widget

    def text(self, rect, html, *, centered=False):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        widget = UITextBoxTweaked(
            html,
            ui_scale(pygame.Rect(rect)),
            manager=MANAGER,
            container=self.window,
            object_id="#text_box_30_horizcenter"
            if centered
            else "#text_box_30_horizleft",
        )
        self.widgets.append(widget)
        return widget

    def selection(self, rect, labels, *, multi=False, selected=()):
        import pygame
        from pygame_gui.core import UIContainer
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.scrolling_button_list import UIScrollingButtonList
        from scripts.ui.scale import ui_scale_value

        class JournalChoices(UIScrollingButtonList):
            keyboard_row = None

            def show_selections(self):
                for label, button in self.buttons.items():
                    text = (
                        "[Selected] " + label if label in self.selected_list else label
                    )
                    theme, ids = button.ui_theme, button.combined_element_ids
                    font = theme.get_font(ids)
                    if (
                        not text.isascii()
                        and theme.get_font_info(ids)["name"] == "clangen"
                        and missing_choice_glyphs("NotoSans-Medium.ttf", text)
                        < missing_choice_glyphs("clangen.ttf", text)
                    ):
                        font = theme.get_font_dictionary().find_font(
                            font.get_point_size(), "notosans"
                        )
                    if button.font is not font:
                        button.font = font
                        button.rebuild()
                    fitted = fit_choice(
                        text, font, button.rect.width - ui_scale_value(20)
                    )
                    button.set_text(fitted)
                    button.set_tooltip(escape(text) if fitted != text else None)

            def update(self, time_delta):
                previous = tuple(self.selected_list)
                super().update(time_delta)
                if tuple(self.selected_list) != previous:
                    self.show_selections()
                if self.keyboard_row is not None:
                    button = self.buttons[self.keyboard_row]
                    if not button.pressed:
                        button._set_active()

            def get_multi_selection(self):
                return list(self.selected_list)

            def get_single_selection(self):
                return self.selected_list[0] if self.selected_list else None

        widget = JournalChoices(
            pygame.Rect(rect),
            list(labels),
            (rect[2] - 24, 30),
            multiple_choice=multi,
            offset_scroll=False,
            starting_selection=list(selected),
            manager=MANAGER,
            container=self.window,
        )
        if widget.buttons:
            last_row = next(reversed(widget.buttons.values())).get_abs_rect()
            top = widget.scrollable_container.get_abs_rect().top
            height = last_row.bottom - top
            if height > widget.relative_rect.height:
                track = max(1, widget.vert_scroll_bar.scrollable_height - 1)
                padding = ceil(height / track) + 1
                UIContainer(
                    pygame.Rect(0, height, 1, padding),
                    manager=MANAGER,
                    container=widget,
                )
                height += padding
            widget.set_scrollable_area_dimensions(
                (
                    last_row.width,
                    max(widget.relative_rect.height, height),
                )
            )
        widget.show_selections()
        self.choice_lists[rect] = (dict(labels), widget)
        self.widgets.append(widget)
        return widget

    def draw(self):
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.ui.generate_button import ButtonStyles
        from scripts.ui.icon import Icon

        if not self.same_frame():
            self.close()
            return
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.actions = [], {}
        self.body, self.choice_lists = None, {}
        self.party_list = None
        self.keyboard_focus = None
        if game_setting_get("keybinds"):
            self.text(
                (20, 582, 650, 34),
                "Tab: move focus. Up/Down: highlight. Enter: choose. PgUp/PgDn: read.",
            )
        if self.personal:
            self.text((30, 5, 660, 34), "<b>What you know</b>", centered=True)
            self.button(
                (20, 43, 325, 30),
                "Discoveries",
                "knowledge",
                enabled=self.mode not in ("knowledge", "share-confirm"),
                style=ButtonStyles.MENU_LEFT,
            )
            self.button(
                (345, 43, 325, 30),
                "Private family plans",
                "intrigues",
                enabled=self.mode != "intrigues",
                style=ButtonStyles.MENU_RIGHT,
            )
        else:
            self.text((30, 5, 660, 34), "<b>Prophecies and journeys</b>", centered=True)
            tabs = (
                ("current", "Current signs", ButtonStyles.MENU_LEFT),
                ("archive", "Past prophecies", ButtonStyles.MENU_MIDDLE),
                ("actions", "Journey and gifts", ButtonStyles.MENU_RIGHT),
            )
            for index, (mode, label, style) in enumerate(tabs):
                self.button(
                    (20 + index * 220, 43, 220, 30),
                    label,
                    mode,
                    enabled=self.mode != mode,
                    style=style,
                )
        self.button((550, 540, 120, 35), "Close", "close")
        self.review_button = None
        try:
            self.snapshot = records.read(
                self.owner.all_cats_list, str(self.clan.name), self.clock.moon
            )
            if self.mode == "actions":
                from .journal_actions import draw

                draw(self)
                return
            if self.personal:
                if self.mode == "intrigues":
                    from .false_signs_ui import draw as knowledge_controls
                else:
                    from .knowledge_sharing_ui import draw as knowledge_controls
                knowledge_controls(self)
                return
            elif self.mode == "current":
                active = self.snapshot["active"]
                lines = []
                if active:
                    stages = dict(
                        calling="An unanswered call",
                        preparing="Preparing",
                        outward="On the journey",
                        trial="Facing the trial",
                        returning="Returning home",
                        watching="Watching the signs",
                    )
                    lines += [
                        "<b>" + escape(active["quest"]["title"]) + "</b>",
                        escape(active["quest"]["omen"]),
                        stages[active["stage"]],
                    ]
                    readings = interpretations.read(
                        self.owner, self.game, self.snapshot, selected=self.selected
                    )
                    for row in readings:
                        lines += [
                            "<b>"
                            + escape(row["name"])
                            + "</b> - "
                            + date_label(row["moon"], row.get("ww_tick")),
                            "“" + escape(row["text"]) + "”",
                        ]
                    if not readings:
                        lines.append(
                            "You haven’t asked the healers about this part of the prophecy yet."
                        )
                    saved = active.get("interpretations", {})
                    missing = any(
                        str(cat.ID) + "|" + active["stage"] not in saved
                        for cat in interpretations.readers(self.owner, self.game)
                    )
                else:
                    lines = [
                        "No prophecy is unfolding right now. Look under Past prophecies for earlier dreams."
                    ]
                    missing = False
                self.review_button = self.button(
                    (20, 540, 200, 35), "Ask the healers", "review", enabled=missing
                )
                body = "<br><br>".join(lines)
            else:
                arcs = list(reversed(self.snapshot["completed"]))
                self.page = min(self.page, max(0, len(arcs) - 1))
                body = (
                    render(
                        arcs[self.page],
                        fetch=self.owner.fetch_cat,
                        viewer=self.player.ID,
                    )
                    if arcs
                    else "No past prophecies have been recorded."
                )
                self.button(
                    (270, 540, 34, 34),
                    Icon.ARROW_LEFT,
                    "previous",
                    enabled=self.page > 0,
                    style=ButtonStyles.ICON,
                    tooltip="Previous page",
                )
                self.text(
                    (310, 540, 100, 34),
                    f"{self.page + 1} / {max(1, len(arcs))}",
                    centered=True,
                )
                self.button(
                    (414, 540, 34, 34),
                    Icon.ARROW_RIGHT,
                    "next",
                    enabled=self.page + 1 < len(arcs),
                    style=ButtonStyles.ICON,
                    tooltip="Next page",
                )
            if self.notice:
                body = escape(self.notice) + "<br><br>" + body
            self.body = self.text((20, 91, 650, 424), body)
        except (ValueError, KeyError, TypeError):
            self.body = self.text(
                (20, 91, 650, 424),
                "This prophecy record needs review before it can be shown or changed.",
            )

    def keyboard_groups(self):
        buttons = {
            action: button
            for button, action in self.actions.items()
            if button.is_enabled
        }
        tabs = {action: buttons[action] for action in TABS if action in buttons}
        controls = sorted(
            (
                (action, button)
                for action, button in buttons.items()
                if action not in TABS
            ),
            key=lambda item: item[1].get_relative_rect().topleft[::-1],
        )
        groups = [tabs]
        groups.extend(
            {
                (rect, label): button
                for label, button in widget.buttons.items()
                if button.is_enabled
            }
            for rect, (_, widget) in self.choice_lists.items()
        )
        groups.append(dict(controls))
        return [group for group in groups if group]

    def highlight(self, focus, *, reveal=False):
        buttons = {
            key: button
            for group in self.keyboard_groups()
            for key, button in group.items()
        }
        previous = self.keyboard_focus
        if previous is not None:
            buttons[previous].unselect()
            if isinstance(previous, tuple):
                self.choice_lists[previous[0]][1].keyboard_row = None
        self.keyboard_focus = focus
        button = buttons[focus]
        button.select()
        if isinstance(focus, tuple):
            rect, label = focus
            widget = self.choice_lists[rect][1]
            widget.keyboard_row = label
            if reveal:
                self.reveal_row(widget, button)

    @staticmethod
    def reveal_row(widget, button):
        viewport = widget.get_abs_rect()
        bounds = button.get_abs_rect()
        if viewport.contains(bounds):
            return True
        bar = widget.vert_scroll_bar
        if bar is not None and bar.visible:
            content = widget.scrollable_container.get_abs_rect()

            position = (
                bounds.centery - content.top - viewport.height / 2
            ) / content.height
            if position > 0.5:
                position += (
                    viewport.height / content.height
                    - bar.sliding_button.rect.height / bar.scrollable_height
                )
            bar.set_scroll_from_start_percentage(position)
            widget.update(0)
        return False

    def handle_key(self, event):
        import pygame

        key = event.key
        if key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            if self.body is not None and (bar := self.body.scroll_bar) is not None:
                direction = 1 if key == pygame.K_PAGEDOWN else -1
                bar.set_scroll_from_start_percentage(
                    bar.start_percentage + direction * bar.visible_percentage
                )
            return True
        groups = self.keyboard_groups()
        focus = self.keyboard_focus
        if key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
            backwards = key == pygame.K_UP or (
                key == pygame.K_TAB and getattr(event, "mod", 0) & pygame.KMOD_SHIFT
            )
            direction = -1 if backwards else 1
            if focus is None:
                group = groups[-1 if backwards else 0]
                target = tuple(group)[-1 if backwards else 0]
            else:
                index = next(i for i, group in enumerate(groups) if focus in group)
                if key == pygame.K_TAB:
                    group = groups[(index + direction) % len(groups)]
                    target = next(iter(group))
                else:
                    rows = tuple(groups[index])
                    target = rows[(rows.index(focus) + direction) % len(rows)]
            self.highlight(target, reveal=True)
            return True
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if isinstance(focus, tuple):
                rect, label = focus
                widget = self.choice_lists[rect][1]
                if self.reveal_row(widget, widget.buttons[label]):
                    selected = list(widget.selected_list)
                    if label in selected:
                        selected.remove(label)
                    elif widget.multiple_choice:
                        selected.append(label)
                    else:
                        selected = [label]
                    widget.set_selected_list(selected)
                    widget.show_selections()
            elif focus is not None:
                self.activate(focus)
            return True
        return False

    def handle(self, event):
        import pygame, pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if getattr(event, "_ww_personal_knowledge_key", False):
            return True
        if not self.window.alive():
            return False
        escape_pressed = (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        )
        if escape_pressed and self.mode == "share-confirm":
            return self.activate("share:cancel")
        if (
            event.type == pygame_gui.UI_WINDOW_CLOSE
            and getattr(event, "ui_element", None) is self.window
            or event.type == pygame_gui.UI_BUTTON_START_PRESS
            and getattr(event, "ui_element", None)
            is getattr(self.window, "back_button", None)
            or escape_pressed
        ):
            self.close()
            return True
        if event.type == pygame.KEYDOWN and game_setting_get("keybinds"):
            if not self.same_frame():
                self.close()
                return True
            return self.handle_key(event)
        if event.type != pygame_gui.UI_BUTTON_PRESSED:
            return False
        action = self.actions.get(getattr(event, "ui_element", None))
        return self.activate(action) if action is not None else False

    def activate(self, action):
        if not self.same_frame():
            self.close()
            return True
        if action == "close":
            self.close()
            return True
        retry_display = None
        knowledge_display = None
        party = self.party_list
        if self.mode == "actions" and party is not None:
            labels = party.get_multi_selection()
            self.party_draft = (
                self.snapshot["active"]["id"],
                tuple(
                    self.party_labels[label]
                    for label in labels
                    if label in self.party_labels
                ),
            )
            if action in ("do:accept", "do:cautious"):
                retry_display = self.capture_display()[1:]
        if action in TABS or self.personal and action in ("knowledge", "intrigues"):
            self.mode, self.page = action, 0
            self.notice = ""
        elif action == "previous":
            self.page -= 1
        elif action == "next":
            self.page += 1
        elif action == "review":
            if getattr(self.game, "_ww_weekly_turn_processing", False):
                self.notice = "Wait for the weekly turn to finish."
                self.draw()
                return True
            try:
                now = records.read(
                    self.owner.all_cats_list, str(self.clan.name), self.clock.moon
                )
                if now != self.snapshot:
                    self.notice = "There’s been news since you opened the journal. Check the signs and ask again."
                else:
                    self.review(self.snapshot)
                    self.notice = ""
            except (ValueError, RuntimeError):
                self.notice = "The journal couldn’t save the healers’ answers. Check your save before continuing."
        elif self.personal and action.startswith("scheme:"):
            from .false_signs_ui import handle as scheme_action

            try:
                scheme_action(self, action)
            except (ValueError, RuntimeError) as error:
                self.notice = str(error)
        elif action.startswith("share:"):
            from .knowledge_sharing_ui import handle as sharing_action

            knowledge_display = sharing_action(self, action[6:])
        elif action.startswith("do:"):
            from .journal_actions import handle

            handle(self, action[3:])
        self.draw()
        if knowledge_display is not None and self.window.alive():
            self.restore_reading(knowledge_display)
        if retry_display is not None and self.notice:
            self.restore_controls(*retry_display)
        return True
