"""Existing relationship information beside native interaction controls."""
from html import escape
import pygame
import pygame_gui

from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.cat_relations.enums import RelType
from scripts.ui.elements.relation_status_fill_bar import UIRelationStatusFillBar
from scripts.ui.elements.relation_status_scale_bar import UIRelationStatusScaleBar
from .family_ui import button
from .feelings import pair, differences, LABELS, METRICS
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from .journal_ui import entry_pressed, keyboard_enabled, open_journal


def begin(screen, target):
    actors = (game.clan.your_cat, target)
    if target is None or actors[0] is None or actors[0] is target:
        close_window(screen)
        screen._ww_feelings_pair = None
        return
    old = getattr(screen, '_ww_feelings_pair', None)
    if old is None or old != actors:
        close_window(screen)
        screen._ww_feelings_pair = actors
        screen._ww_feelings_before = pair(*actors)


def attach(screen, target):
    begin(screen, target)
    old = getattr(screen, '_ww_feelings_button', None)
    if old is not None:
        old.kill()
    screen._ww_feelings_button = None
    if getattr(screen, '_ww_feelings_pair', None):
        screen._ww_feelings_button = button((455, 60, 155, 30), 'Feelings')


def handle(screen, event):
    window = getattr(screen, '_ww_feelings', None)
    if window is not None and window.alive():
        # Talk handles raw input before the UI manager receives it.
        if event.type == pygame.KEYDOWN:
            child = getattr(window, '_ww_journal_window', None)
            (child if child is not None and child.alive() else window).process_event(event)
            event._ww_feelings_key = True
        return True
    button = getattr(screen, '_ww_feelings_button', None)
    if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
            and button is not None and button.visible and button.is_enabled
            and button.get_abs_rect().collidepoint(event.pos)):
        return True
    if entry_pressed(event, button) and getattr(screen, '_ww_feelings_pair', None):
        screen._ww_feelings = FeelingsWindow(screen)
        return True
    return False


def capture_display_state(screen):
    window = getattr(screen, '_ww_feelings', None)
    if window is None or not window.alive():
        return None
    journal = getattr(window, '_ww_journal_window', None)
    reading = journal.reading_state() if journal is not None and journal.alive() else None
    return tuple(cat.ID for cat in window.actors), window.before, reading, window.keyboard_choice


def restore_display_state(screen, state):
    if state is None:
        return
    actors, before, reading, keyboard_choice = state
    pair = getattr(screen, '_ww_feelings_pair', None)
    if pair is None or tuple(cat.ID for cat in pair) != actors:
        return
    screen._ww_feelings_before = before
    screen._ww_feelings = window = FeelingsWindow(screen)
    window.focus_action(keyboard_choice)
    if reading is not None:
        from .journal_ui import JournalWindow
        window._ww_journal_window = JournalWindow(window, actors[1], category='Interactions',
                                                   resume=reading, entry_field='results_button')


def close_window(screen):
    window = getattr(screen, '_ww_feelings', None)
    if window is not None:
        window.kill()


def close(screen):
    close_window(screen)
    widget = getattr(screen, '_ww_feelings_button', None)
    if widget is not None:
        widget.kill()
    screen._ww_feelings_button = None
    screen._ww_feelings_pair = None


class FeelingsWindow(GameWindow):
    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(70, 90, 660, 520)))
        self.owner = owner
        self.actors = owner._ww_feelings_pair
        self.before = owner._ww_feelings_before
        self.widgets = []
        self.keyboard_choice = None
        self.refresh_button = self.action_button((130, 450, 160, 30), 'Refresh')
        self.results_button = self.action_button((330, 450, 180, 30), 'Action results')
        self.draw()

    def action_button(self, rect, label):
        images = dict(get_button_dict(ButtonStyles.SQUOVAL, rect[2:]))
        images['selected'] = images['hovered']
        return UISurfaceImageButton(ui_scale(pygame.Rect(rect)), label, images,
                                    object_id='@buttonstyles_squoval', manager=MANAGER, container=self)

    def focus_action(self, action):
        previous = getattr(self, self.keyboard_choice, None) if self.keyboard_choice else None
        if previous is not None:
            previous.unselect()
        self.keyboard_choice = action
        if action is not None:
            widget = getattr(self, action)
            MANAGER.set_focus_set(widget.get_focus_set())
            widget.select()

    def text(self, rect, text):
        widget = pygame_gui.elements.UITextBox(text, ui_scale(pygame.Rect(rect)),
            object_id='#text_box_30_horizleft', manager=MANAGER, container=self)
        self.widgets.append(widget)
        return widget

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.current = pair(*self.actors)
        self.text((20, 10, 620, 45), 'Feelings: romance 0 to 100; other feelings -100 to 100')
        for index, current in enumerate(self.current):
            source, target = self.actors if index == 0 else self.actors[::-1]
            x = 20 + index * 310
            delta = differences(current, self.before[index])
            note = '<br>New relationship record.' if current.values is not None and delta is None else ''
            source_name, target_name = str(source.name), str(target.name)
            from_name = shorten_text_to_fit(source_name, 270, 16, 'resources/fonts/NotoSans-Bold.ttf')
            to_name = shorten_text_to_fit('toward ' + target_name, 270, 16)
            heading = self.text((x, 65, 300, 70), '<b>' + escape(from_name)
                                + '</b><br>' + escape(to_name) + note)
            if from_name != source_name or to_name != 'toward ' + target_name:
                heading.set_tooltip(escape(f'{source_name} toward {target_name}'))
            if current.values is None:
                self.text((x, 140, 300, 65), 'No relationship record.')
            else:
                record = source.relationships[target.ID]
                for position, (label, value) in enumerate(zip(LABELS, current.values)):
                    change = ''
                    if delta is not None and delta[position]:
                        change = f' ({delta[position]:+g})'
                    y = 135 + position * 45
                    self.text((x, y, 300, 30), escape(f'{label}: {value:g}{change}'))
                    rect = ui_scale(pygame.Rect(x + 8, y + 30, 240, 10))
                    if METRICS[position] == 'romance':
                        bar = UIRelationStatusFillBar(rect, value, manager=MANAGER, container=self)
                    else:
                        _, tier = record.get_rel_type_attributes(RelType(METRICS[position]))
                        bar = UIRelationStatusScaleBar(rect, tier, scale_position=value,
                                                      manager=MANAGER, container=self)
                        # Native helper positions its pointer relative to an
                        # anchored row; this window uses absolute row positions.
                        bar.pointer.set_relative_position((rect.x + bar.pointer.relative_rect.x, rect.y))
                    self.widgets.append(bar)
        self.text((20, 375, 620, 65),
                  'Parentheses show net changes since selecting this cat.<br>'
                  'Acceptance and future outcomes are not predicted.')

    def process_event(self, event):
        if getattr(event, '_ww_feelings_key', False):
            return True
        child = getattr(self, '_ww_journal_window', None)
        if child is not None and child.alive():
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.kill()
                return True
            if event.key == pygame.K_TAB and keyboard_enabled(event):
                backwards = bool(getattr(event, 'mod', 0) & pygame.KMOD_SHIFT)
                order = ('refresh_button', 'results_button')
                current = next((i for i, field in enumerate(order) if getattr(self, field).is_focused), None)
                index = int(backwards) if current is None else 1 - current
                self.focus_action(order[index])
                return True
        if entry_pressed(event, self.results_button):
            self.focus_action('results_button')
            open_journal(self, self.actors[1].ID, category='Interactions', entry_field='results_button')
            return True
        if entry_pressed(event, self.refresh_button):
            self.focus_action('refresh_button')
            self.draw()
            return True
        return super().process_event(event)

    def kill(self):
        from .journal_ui import close
        close(self)
        owner = getattr(self, 'owner', None)
        current = getattr(owner, '_ww_feelings', None) is self
        if current:
            owner._ww_feelings = None
        super().kill()
        if current and owner._ww_feelings_pair == self.actors:
            entry = getattr(owner, '_ww_feelings_button', None)
            if entry is not None and entry.alive() and entry.visible and entry.is_enabled:
                MANAGER.set_focus_set(entry.get_focus_set())
