
from dataclasses import dataclass
from html import escape
from pathlib import Path
from textwrap import wrap

import pygame
import pygame_gui

from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from . import notes_import_runtime as runtime
from .buttons import button
from .journal_ui import reading_position, restore_reading_position
from .modal import resume_parents, suspend_parents
from .record_widgets import RecordWidgets


CURRENT_EMPTY = 'Current native notes\n\nRead a transfer to compare.'
INCOMING_EMPTY = 'Companion notes\n\nRead a transfer to compare.'
NOTE_STYLE = '#text_box_26_horizleft_pad_10_14'


def plain(text):
    return escape(text).replace('\n', '<br>')


def note_body(window, rect, text):
    body = UITextBoxTweaked(plain(text), ui_scale(pygame.Rect(rect)), line_spacing=1,
                          object_id=NOTE_STYLE, manager=MANAGER, container=window)
    window.widgets.append(body)
    return body


def heading(window, rect, text, *, small=False):
    fitted = shorten_text_to_fit(text, rect[2] - 24, 12 if small else 16)
    widget = window.text(rect, fitted, small)
    if fitted != text:
        widget.set_tooltip('<br>'.join(escape(line) for line in wrap(text, width=40)))


def panel_state(panels):
    return tuple((widget.html_text, reading_position(widget)) for widget in panels)


def restore_panels(panels, state):
    for widget, (content, position) in zip(panels, state, strict=True):
        if widget.html_text != content:
            widget.set_text(content)
        restore_reading_position(widget, position)


@dataclass(frozen=True)
class NotesDisplay:
    clan: object
    cat: object
    source: str
    source_focus: tuple[int, tuple[int, int]] | None
    append: bool
    proposal: runtime.Review | None
    panels: tuple
    confirmation: tuple | None


def attach(profile):
    old = getattr(profile, '_ww_notes_import_entry', None)
    if old is not None:
        old.kill()
        profile._ww_notes_import_entry = None
    if profile.open_tab == 'history' and profile.open_sub_tab == 'user notes':
        entry = button((166, 658, 104, 30), 'Import notes',
                       tooltip='Review a Companion notes transfer for this cat ID.')
        profile._ww_notes_import_entry = entry
        if profile.editing_notes or profile.the_cat.faded:
            entry.disable()


def close(profile):
    for field in ('_ww_notes_import_window', '_ww_notes_import_entry'):
        widget = getattr(profile, field, None)
        if widget is not None:
            widget.kill()
            setattr(profile, field, None)


def handle(profile, event):
    window = getattr(profile, '_ww_notes_import_window', None)
    if window is not None and window.alive():
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'):
            child = window._ww_review
            (child if child is not None and child.alive() else window).kill()
        return True

    entry = getattr(profile, '_ww_notes_import_entry', None)
    if (event.type == pygame_gui.UI_BUTTON_START_PRESS and entry is not None
            and event.ui_element is entry and entry.is_enabled):
        profile._ww_notes_import_window = NotesImport(profile)
        return True
    return False


def capture_display(profile):
    window = getattr(profile, '_ww_notes_import_window', None)
    if window is None or not window.alive():
        return None
    child = window._ww_review
    confirmation = panel_state((child.body, child.message)) if child is not None and child.alive() else None
    entry = window.source
    focus = (entry.edit_position, tuple(entry.select_range)) if confirmation is None and entry.is_focused else None
    return NotesDisplay(window.clan, window.cat, entry.get_text(), focus, window.append, window.proposal,
                        panel_state((window.current, window.imported, window.message)), confirmation)


def restore_display(profile, state):
    if (state is None or game.clan is not state.clan or profile.the_cat is not state.cat
            or profile.editing_notes or state.cat.faded):
        return
    profile.open_sub_tab = 'user notes'
    profile.toggle_history_tab(sub_tab_switch=True)
    profile._ww_notes_import_window = NotesImport(profile, resume=state)


class NotesImport(GameWindow):
    text = RecordWidgets.text
    add_button = RecordWidgets.add_button

    def __init__(self, owner, *, resume=None):
        super().__init__(ui_scale(pygame.Rect(80, 65, 640, 560)))
        self.owner, self.cat, self.clan = owner, owner.the_cat, game.clan
        self.widgets = []
        self._ww_review = None
        self._closing = False
        self.proposal = resume.proposal if resume is not None else None
        self.append = resume.append if resume is not None else False
        heading(self, (20, 10, 590, 40), f'Import Companion notes - {self.cat.name}')
        heading(self, (20, 50, 590, 30), f'{self.clan.displayname} / cat ID {self.cat.ID}', small=True)
        from scripts.housekeeping.datadir import get_save_dir

        source = Path(get_save_dir()).parent / 'companion-transfers' / f'{self.clan.name}-notes.json'
        self.source = pygame_gui.elements.UITextEntryLine(
            ui_scale(pygame.Rect(20, 85, 590, 30)), manager=MANAGER, container=self,
        )
        self.source.set_text(resume.source if resume is not None else str(source))
        self.read = self.add_button((20, 130, 155, 30), 'Read transfer')
        self.combine = self.add_button((195, 130, 215, 30), 'Append: on' if self.append else 'Append: off')
        self.current = note_body(self, (20, 175, 285, 235), CURRENT_EMPTY)
        self.imported = note_body(self, (325, 175, 285, 235), INCOMING_EMPTY)
        self.message = self.text((20, 425, 590, 65),
                                 'Select a Clan-bound notes transfer. Existing notes are preserved.', True)
        self.review = self.add_button((120, 505, 180, 30), 'Review import')
        self.review.disable()
        self.back = self.add_button((355, 505, 120, 30), 'Back')
        if resume is not None:
            restore_panels((self.current, self.imported, self.message), resume.panels)
            self.enable_review()
            if resume.confirmation is not None and self.review.is_enabled:
                child = self._ww_review = NotesConfirm(self, self.proposal)
                restore_panels((child.body, child.message), resume.confirmation)
            elif resume.source_focus is not None:
                position, selection = resume.source_focus
                self.source.ui_manager.set_focus_set(self.source)
                self.source.edit_position = position
                self.source.select_range = list(selection)
                self.source.redraw()

    def enable_review(self):
        if self.proposal is not None and self.proposal.after is not None and self.proposal.status != 'Already present':
            self.review.enable()

    def clear_preview(self, message):
        self.proposal = None
        self.review.disable()
        self.current.set_text(plain(CURRENT_EMPTY))
        self.imported.set_text(plain(INCOMING_EMPTY))
        self.message.set_text(plain(message))

    def load(self):
        try:
            if game.clan is not self.clan or self.owner.the_cat is not self.cat or self.owner.editing_notes:
                raise ValueError('The selected cat or notes editor changed. Reopen import.')
            proposal = runtime.prepare(game, self.cat, self.source.get_text(), self.append)
        except ValueError as exc:
            self.clear_preview(str(exc))
            return
        self.proposal = proposal
        self.review.disable()
        self.current.set_text(plain('Current native notes\n\n' + (proposal.before or 'No notes saved.')))
        self.imported.set_text(plain('Companion notes\n\n' + proposal.row['text']))
        self.message.set_text(plain(proposal.status + '. Confirming saves the notes immediately.'))
        self.enable_review()

    def process_event(self, event):
        if self._ww_review is not None:
            return False
        if event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED and event.ui_element is self.source:
            self.clear_preview('Read the transfer to refresh the comparison.')
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return super().process_event(event)
        if event.ui_element is self.back:
            self.kill()
            return True
        if event.ui_element is self.read:
            self.load()
            return True
        if event.ui_element is self.combine:
            self.append = not self.append
            self.combine.set_text('Append: on' if self.append else 'Append: off')
            self.load()
            return True
        if event.ui_element is self.review and self.review.is_enabled:
            self.load()
            if self.review.is_enabled:
                self._ww_review = NotesConfirm(self, self.proposal)
            return True
        return super().process_event(event)

    def kill(self):
        self._closing = True
        if self._ww_review is not None:
            self._ww_review.kill()
        if getattr(self.owner, '_ww_notes_import_window', None) is self:
            self.owner._ww_notes_import_window = None
        super().kill()


class NotesConfirm(GameWindow):
    text = RecordWidgets.text
    add_button = RecordWidgets.add_button

    def __init__(self, owner, proposal):
        self.suspended = suspend_parents(owner)
        try:
            super().__init__(ui_scale(pygame.Rect(95, 80, 610, 530)))
        except Exception:
            resume_parents(self.suspended)
            raise
        self.owner, self.proposal = owner, proposal
        self.widgets = []
        heading(self, (20, 10, 565, 40), f'Review notes - {proposal.cat.name}')
        self.body = note_body(self, (20, 60, 565, 325), proposal.after)
        destination = ('Existing notes stay above the imported section.' if proposal.status == 'Append'
                       else 'User Notes will show this text.')
        self.message = self.text((20, 400, 565, 55), 'These notes save immediately. ' + destination, True)
        self.apply = self.add_button((100, 465, 180, 30), 'Import notes')
        self.back = self.add_button((335, 465, 145, 30), 'Back')

    def process_event(self, event):
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return super().process_event(event)
        if event.ui_element is self.back:
            self.kill()
            return True
        if event.ui_element is self.apply:
            profile = self.owner.owner
            try:
                if profile.the_cat is not self.proposal.cat or profile.editing_notes:
                    raise ValueError('The native notes editor changed. Review again.')
                runtime.apply(game, self.proposal)
            except ValueError as exc:
                self.message.set_text(plain(str(exc)))
                return True
            self.owner.kill()
            profile.load_user_notes()
            profile.update_disabled_buttons_and_text()
            return True
        return super().process_event(event)

    def kill(self):
        if self.owner._ww_review is self:
            self.owner._ww_review = None
        super().kill()
        if not self.owner._closing:
            resume_parents(self.suspended)
        self.suspended = []
