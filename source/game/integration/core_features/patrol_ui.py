
from html import escape
import logging
import pygame
import pygame_gui

from scripts.game_structure import constants, game
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import Switch, switch_get_value
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.scale import ui_scale, ui_scale_value
from scripts.ui.windows.window_base_class import GameWindow
from wilder_worlds_core.services import optional_callback
from .buttons import button
from .modal import restore_focus
from .patrol_info import weighted_ranges


def attach(screen):
    from .patrol_choice_ui import attach as attach_choices
    attach_choices(screen)
    screen.elements['ww_patrol_info'] = button((550, 530, 172, 30), 'Patrol chances')
    from .patrol_danger_ui import encounter
    encounter(screen)


def close(screen):
    from .journal_ui import close as close_journal
    close_journal(screen)
    window = getattr(screen, '_ww_sign_window', None)
    if window is not None:
        window.kill()
    for name in ('_ww_patrol_info', '_ww_rel_detail'):
        window = getattr(screen, name, None)
        if window is not None:
            window.kill()


def finish(screen):
    close(screen)
    from .patrol_danger_ui import clear
    clear(screen)
    widget = screen.elements.pop('ww_patrol_info', None)
    if widget is not None:
        widget.kill()


def attach_result(screen):
    uid = getattr(screen.patrol_obj, '_ww_patrol_record', None)
    if getattr(screen, '_ww_choices_reviewed', False):
        from .patrol_choice_ui import show_result_choice
        journal = getattr(game.clan, '_ww_journal', None)
        record = journal.records.get(uid, {}) if journal is not None else {}
        rect = show_result_choice(screen, record.get('patrol', {}).get('choice'))
        details = screen.elements.get('rel_detail')
        if details is not None:

            details.set_relative_position((rect.left - ui_scale_value(50), details.relative_rect.y))
    if uid:
        screen.elements['not_proceed'].hide()
        screen.elements['ww_patrol_record'] = button((550, 465, 172, 30), 'Patrol record')
        signs = optional_callback(game, 'native.training.sign')
        if signs:
            signs(screen)


def capture_display(screen):
    from .journal_ui import capture_display as capture_journal, reading_position

    chances = getattr(screen, '_ww_patrol_info', None)
    if chances is not None and chances.alive():
        reading = chances.ranges, chances.body.html_text, reading_position(chances.body)
        return screen.patrol_obj, 'chances', reading
    details = getattr(screen, '_ww_rel_detail', None)
    if details is not None and details.alive():
        reaction = details.window_element.get('clan_reaction')
        position = reading_position(reaction) if reaction is not None else 0
        return screen.patrol_obj, 'relationships', (details.current_page, position)
    reading = capture_journal(screen)
    if reading is not None:
        return screen.patrol_obj, 'journal', reading
    return None


def restore_display(screen, state):
    if state is None:
        return
    from .journal_ui import restore_display as restore_journal

    patrol, kind, reading = state
    if screen.patrol_obj is not patrol:
        return
    if kind == 'chances' and screen.patrol_stage == 'patrol_events':
        screen._ww_patrol_info = PatrolInfoWindow(screen, resume=reading)
    elif kind == 'journal' and screen.patrol_stage == 'patrol_complete':
        restore_journal(screen, reading)
    elif kind == 'relationships' and screen.patrol_stage == 'patrol_complete' and screen.rel_results:
        from scripts.ui.windows.rel_change_details import RelChangeDetailWindow
        from .journal_ui import restore_reading_position

        page, position = reading
        details = screen._ww_rel_detail = RelChangeDetailWindow(screen.rel_results, owner=screen, page=page)
        reaction = details.window_element.get('clan_reaction')
        if reaction is not None:
            restore_reading_position(reaction, position)


def handle(screen, event):
    from .journal_ui import JournalWindow, entry_pressed

    if getattr(screen, '_ww_sign_window', None) is not None:
        return True
    sign = screen.elements.get('ww_sign')
    if (sign is not None and sign.visible and sign.is_enabled and entry_pressed(event, sign)):
        open_sign = optional_callback(game, 'native.training.open-sign')
        if open_sign:
            open_sign(screen)
        return True

    details = getattr(screen, '_ww_rel_detail', None)
    if details is not None and details.alive():
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'):
            details.kill()
        return True
    if event.type == pygame.KEYDOWN and (
            getattr(screen, '_ww_patrol_info', None) is not None
            or getattr(screen, '_ww_journal_window', None) is not None):

        return True
    if (screen.patrol_stage == 'patrol_complete'
            and entry_pressed(event, screen.elements.get('ww_patrol_record'))
            and getattr(screen.patrol_obj, '_ww_patrol_record', None)):
        if getattr(screen, '_ww_journal_window', None) is None:
            screen._ww_journal_window = JournalWindow(screen, category='Patrols',
                focus_uid=screen.patrol_obj._ww_patrol_record, entry_field='ww_patrol_record')
        return True
    if event.type == pygame_gui.UI_BUTTON_START_PRESS and getattr(screen, 'patrol_stage', None) == 'patrol_events':
        decisions = [screen.elements[key] for key in ('proceed', 'not_proceed', 'antagonize') if key in screen.elements]
        if event.ui_element in decisions:
            thread = getattr(screen, 'proceed_patrol_thread', None)
            if thread is not None and thread.is_alive():
                return True
            from .patrol_choice_ui import capture
            if not capture(screen, event.ui_element):
                return True
            finish(screen)
    trigger = screen.elements.get('ww_patrol_info')
    if entry_pressed(event, trigger):
        thread = getattr(screen, 'proceed_patrol_thread', None)
        if getattr(screen, 'patrol_stage', None) != 'patrol_events' or thread is not None and thread.is_alive():
            return True
        if getattr(screen, '_ww_patrol_info', None) is None:
            screen._ww_patrol_info = PatrolInfoWindow(screen)
        return True
    return False


class PatrolInfoWindow(GameWindow):
    def __init__(self, owner, *, resume=None):
        super().__init__(ui_scale(pygame.Rect(60, 80, 680, 540)))
        self.owner = owner
        if resume is None:
            content = self._chance_text()
        else:
            self.ranges, content, position = resume
        self.title = UITextBoxTweaked('<b>Patrol chances</b>',
            ui_scale(pygame.Rect(42, 12, 596, 44)), object_id='#text_box_30_horizcenter', manager=MANAGER, container=self)
        self.body = UITextBoxTweaked(content,
            ui_scale(pygame.Rect(20, 65, 640, 320)), object_id='#text_box_30_horizleft', manager=MANAGER, container=self)
        self.footer = UITextBoxTweaked(
            'Danger bars rate potential harm from eligible event outcomes and patrol type; their 0–100 scores are not percentages. '
            'Success/failure odds above use native weights and team adjustments. Opening either view makes no roll.',
            ui_scale(pygame.Rect(20, 395, 640, 95)), object_id='#text_box_30_horizleft', manager=MANAGER, container=self)
        self.close_button = button((270, 497, 140, 30), 'Close', self)
        if resume is not None:
            from .journal_ui import restore_reading_position
            restore_reading_position(self.body, position)

    def _chance_text(self):
        patrol = self.owner.patrol_obj
        category = switch_get_value(Switch.patrol_category)
        blocks = []
        try:
            forced = constants.CONFIG['patrol_generation']['debug_ensure_patrol_outcome']
            self.ranges = weighted_ranges(patrol, category, forced)
            if type(forced) is bool:
                blocks.append('<b>The game configuration forces ' + ('success.' if forced else 'failure.') + '</b>')
            for row in self.ranges:
                from .patrol_choices import action_label
                label = action_label(patrol.patrol_event, row.action)
                chance, failure = f'{row.weighted:.1f}%', f'{100-row.weighted:.1f}%'
                blocks.append('<b>' + escape(label + ': success ' + chance + '; failure ' + failure) + '</b><br>'
                    + escape(f'Eligible outcomes: {row.eligible[0]} success / {row.eligible[1]} failure. '
                             f'Reachable pairs: {row.pairs}.'))
                if row.minimum != row.maximum:
                    blocks.append(escape(f'Individual outcome-pair chances range from {row.minimum:.1f}% to {row.maximum:.1f}%.'))
            if self.ranges:
                context = self.ranges[0].context
                lesson = context.get('lesson')
                if lesson:
                    blocks.append(escape('This lesson follows ' + lesson['learner_name'] + ' with '
                        + lesson['mentor_name'] + ' guiding them. The pupil’s practice and the mentor’s relevant skill '
                        'affect this exercise; the mentor’s overall experience does not replace the pupil’s practice.'))
                    blocks.extend(escape(row['name'] + f': {row["change"] * 100:+.1f} percentage points.')
                        for row in lesson['components'] if row['change'])
                    blocks.append('The exercise starts at a 60% chance of success. After adjustments, the chance '
                        'stays between 20% and 95%. The displayed chance includes rounding for the game’s roll. '
                        'Other pupils receive their own results. An unsuccessful attempt or watching a demonstration '
                        'still gives learning progress.')
                else:
                    blocks.append(escape(f"Calculation team: {context['size']} cats; {context['total_experience']:g} total experience. "
                                    f"Difficulty divisor: {context['difficulty']:g}."))
                if lesson:
                    pass
                elif category == 'date':
                    blocks.append('Date patrols use their own relationship calculation and random adjustment. '
                                  'These replace experience and skill adjustments for the success roll.')
                else:
                    blocks.append(escape(f"Base threshold {context['base']:g}; experience adds {context['experience']:g}; "
                                         f"threshold after the experience cap: {context['after_experience']:g}."))
                    for row in self.ranges:
                        cases = (('Team adjustments', row.low_members),) if row.low_members == row.high_members else (
                            ('Lowest case', row.low_members), ('Highest case', row.high_members))
                        for title, members in cases:
                            lines = [escape(f"{member['name']}: {member['change']:+g}") for member in members]
                            blocks.append('<b>' + escape(action_label(patrol.patrol_event, row.action) + ' - ' + title) + '</b><br>'
                                          + '<br>'.join(lines))
                    blocks.append('Team adjustments combine native skill, trait and personality-cluster matches. '
                                  'Thresholds are compared with a roll from 0 to 119; threshold points are not percentages.')
            else:
                blocks.append('No complete success/failure pair is available for this event.')
            if category != 'clangen' and getattr(patrol, 'lifegen_cat_constraints', None):
                blocks.append('Native filtering can add cats for this event. The calculation follows those '
                              'team changes on a private projection.')
        except Exception:
            self.ranges = ()
            logging.getLogger(__name__).exception('Patrol information unavailable')
            blocks = ['This patrol could not be evaluated. Its native controls remain available.']
        return '<br><br>'.join(blocks)

    def process_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is self.close_button:
            self.kill()
            return True
        if event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
            if event.key == pygame.K_ESCAPE:
                self.kill()
                return True
            if event.key in (pygame.K_HOME, pygame.K_END, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                bar = self.body.scroll_bar
                if bar is not None and bar.visible_percentage < 1:
                    end = 1 - bar.visible_percentage
                    position = {
                        pygame.K_HOME: 0,
                        pygame.K_END: end,
                        pygame.K_PAGEUP: bar.start_percentage - bar.visible_percentage,
                        pygame.K_PAGEDOWN: bar.start_percentage + bar.visible_percentage,
                    }[event.key]
                    bar.set_scroll_from_start_percentage(max(0, min(end, position)))
                return True
        return super().process_event(event)

    def kill(self):
        owner = getattr(self, 'owner', None)
        active = getattr(owner, '_ww_patrol_info', None) is self
        if active:
            owner._ww_patrol_info = None
        super().kill()
        if active:
            restore_focus(owner.elements.get('ww_patrol_info'))
