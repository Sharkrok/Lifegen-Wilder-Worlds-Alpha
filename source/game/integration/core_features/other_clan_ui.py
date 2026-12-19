

from html import escape

from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.ui.windows.window_base_class import GameWindow

from . import journal, journal_ui
from .clan_ui import RecordsWindow
from .modal import restore_focus, resume_parents, suspend_parents
from .other_clan_history import mentions


def open_history(owner, record, *, resume=None):
    if getattr(owner, '_ww_other_history', None) is None:
        owner._ww_other_history = OtherClanHistory(owner, record, resume=resume)


def close(owner):
    window = getattr(owner, '_ww_other_history', None)
    if window is not None:
        window.kill()


class OtherClanHistory(RecordsWindow):
    logical_width = 680

    def __init__(self, owner, record, *, resume=None):
        self.owner, self.record = owner, record
        self.mode = 'All mentions'
        self.suspended = suspend_parents(owner)
        try:
            super().__init__((60, 70, self.logical_width, 555))
            if resume is not None:
                self.mode, self.page, position = resume
            self.draw()
            if resume is not None:
                journal_ui.restore_reading_position(self.body, position)
        except Exception:
            if getattr(self, 'window_element_container', None) is not None:
                GameWindow.kill(self)
            resume_parents(self.suspended)
            raise

    def reading_state(self):
        return self.record['group'], self.mode, self.page, journal_ui.reading_position(self.body)

    def choose_mode(self, mode):
        if mode != self.mode:
            self.mode, self.page = mode, 0
            self.draw()

    def draw(self):
        self.clear_view()
        name = self.record['name']
        heading = f'{name} records'
        label = shorten_text_to_fit(heading, 590, 16, 'resources/fonts/NotoSans-Bold.ttf')
        title = self.text((30, 11, 610, 38), f'<b>{escape(label)}</b>',
                          style='#text_box_30_horizcenter', rich=True)
        if label != heading:
            title.set_tooltip(escape(heading))
        self.tab_bar(('All mentions', 'Conflict mentions', 'Recent mentions'), self.mode, self.choose_mode, 212)
        summary = f"Current standing: {self.record['standing']} ({self.record['relations']})"
        duration = self.record['war_duration']
        if duration is not None:
            summary += ' | ' + ('At war' if duration == 0 else
                                f"At war for {duration} {'moon' if duration == 1 else 'moons'}")
        self.text((20, 100, 640, 38), summary)
        cutoff = max(0, game.clan.age - 12) if self.mode == 'Recent mentions' else None
        self.rows = mentions(journal.view(game), name, conflict=self.mode == 'Conflict mentions', since=cutoff)
        label = f'{len(self.rows)} recorded mentions'
        if cutoff is not None:
            label += f' | Since Moon {cutoff}'
        self.text((20, 136, 640, 32), label, style='#text_box_22_horizleft')
        blocks = []
        for row in self.visible_rows(self.rows, 2, 455):
            heading = journal.date_label(row) + ' - ' + row['category']
            text = escape(journal_ui.render_record(row, game.clan)).replace('\n', '<br>')
            blocks.append('<b>' + escape(heading) + '</b><br>' + text)
        self.body = self.text((20, 172, 640, 265),
                              '<br><br>'.join(blocks) or 'No matching records are available.', rich=True)
        state = getattr(game.clan, '_ww_journal', None)
        notice = (state.error or state.save_error) if state is not None else ''
        if not notice and self.mode == 'Conflict mentions':
            notice = 'Conflict mentions can include rumors and peace talks.'
        if notice:
            self.text((20, 503, 640, 35), notice, style='#text_box_22_horizleft')

    def read_page(self, delta):
        self.scroll_report_or_turn_page(delta)

    def kill(self):
        active = getattr(self.owner, '_ww_other_history', None) is self
        if active:
            self.owner._ww_other_history = None
        super().kill()
        resume_parents(self.suspended)
        self.suspended = []
        if active:
            group = self.record['group']
            restore_focus(next((control for control, record in self.owner.clan_links.items()
                                if record['group'] == group), None))
