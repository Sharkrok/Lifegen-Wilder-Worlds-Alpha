
from html import escape

from scripts.cat.cats import Cat
from scripts.game_structure import game
from scripts.ui.windows.window_base_class import GameWindow

from integration.quarter_moon.clock import WEEKS_PER_MOON
from . import expedition_history, journal_ui
from .clan_ui import RecordsWindow
from .modal import restore_focus, resume_parents, suspend_parents


def date(tick):
    moon, week = divmod(tick, WEEKS_PER_MOON)
    return f'Moon {moon}, week {week + 1}'


def report_text(row):
    origins = {'patrol': 'by a border patrol', 'outing': 'during a border outing'}
    origin = origins.get(row.get('origin'))
    source = (f"Reported {origin} in {date(row['tick'])}." if origin else
              f"Reported at the Gathering in Moon {row['tick'] // WEEKS_PER_MOON}.")
    parts = [source, row['location'], row['objective'], *row['facts']]
    if row['external_result'] is not None:
        parts.append(row['external_result'])
    elif not row['attempts']:
        parts.append('The report expired without a recorded departure.' if row['expired']
                     else 'No expedition departure was recorded.')
    for attempt in row['attempts']:
        departure = f"Departed in {date(attempt['started'])}."
        if 'leader' in attempt:
            departure = f"{attempt['leader']} led the patrol in {date(attempt['started'])}. "
            departure += 'Patrol members: ' + ', '.join(attempt['party']) + '.'
        if attempt.get('delegate'):
            departure += f" Neighboring Clan delegate: {attempt['delegate']}."
        if attempt.get('objective') and attempt['objective'] + '.' != row['objective']:
            departure = attempt['objective'] + '. ' + departure
        parts.append(departure)
        result = attempt['result']
        if result is None:
            parts.append('No return was recorded.')
        else:
            parts.append(f"Returned in {date(result['tick'])}. {result['text']}")
            if result.get('status') == 'follow_up':
                parts.append('The patrol reported that more work was needed.')
    return '<b>' + escape(row['title']) + '</b><br><br>' + '<br><br>'.join(
        escape(part).replace('\n', '<br>') for part in parts
    )


class ExpeditionHistory(RecordsWindow):
    logical_width = 680

    def __init__(self, owner, *, resume=None):
        self.owner = owner
        self.rows, self.notice = expedition_history.clan_reports(game, Cat.all_cats.get)
        self.suspended = suspend_parents(owner)
        try:
            super().__init__((60, 70, self.logical_width, 555))
            if resume is not None:
                self.page, position = resume
            self.draw()
            if resume is not None:
                journal_ui.restore_reading_position(self.body, position)
        except Exception:
            if getattr(self, 'window_element_container', None) is not None:
                GameWindow.kill(self)
            resume_parents(self.suspended)
            raise

    def reading_state(self):
        return self.page, journal_ui.reading_position(self.body)

    def read_page(self, delta):
        self.scroll_report_or_turn_page(delta)

    def draw(self):
        self.clear_view()
        self.text((20, 11, 640, 38), '<b>Expedition reports</b>',
                  style='#text_box_30_horizcenter', rich=True)
        selected = self.visible_rows(self.rows, 1, 496) if len(self.rows) > 1 else self.rows
        body = report_text(selected[0]) if selected else 'There are no recorded public expedition reports.'
        if self.notice:
            note = escape(self.notice).replace('\n', '<br>')
            body = body + '<br><br>' + note if selected else note
        self.body = self.text((20, 65, 640, 415), body, rich=True)
        self.control((20, 496, 115, 30), 'buttons.back', self.kill)

    def kill(self):
        active = getattr(self.owner, '_ww_expedition_history', None) is self
        if active:
            self.owner._ww_expedition_history = None
        super().kill()
        resume_parents(self.suspended)
        self.suspended = []
        if active:
            restore_focus(self.owner.expedition_history_button)
