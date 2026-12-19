from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import mentor_lessons as host
PUPIL_LABELS = {'demo': 'Ask for a demonstration', 'together': 'Ask to try side by side', 'worry': 'Share a worry', 'worry_demo': 'Ask to see the paw placement', 'tail_cue': 'Ask for a tail cue for balance', 'movement_question': 'Discuss the moving target', 'repeat': 'Prepare another attempt', 'quiet_place': 'Ask to practise somewhere quiet', 'weather': 'Ask about the bending branches', 'climb_request': 'Ask about another climb', 'risk': 'Ask when you should turn back', 'shout': 'Ask for a stronger instruction', 'press': 'Hear the answer to your warning', 'demand': 'Ask for a stricter correction', 'injured_command': 'Ask what to do about the sore paw', 'quiet_retry': 'Ask them to lower their voice', 'boundary': 'Say how the lesson feels', 'break': 'Ask for a break', 'leave': 'Leave the lesson', 'den_talk': 'Hear the invitation by your den', 'apology': 'Ask about the harsh instruction', 'hunt_plan': 'Plan a hunt with your mentor', 'public_stance': 'Hear a public stance correction', 'public_objection': 'Object to the public correction', 'compare_peer': 'Hear a comparison to a peer', 'comparison_objection': 'Object to the comparison', 'intervention': 'Hear a patrolmate speak up', 'peer_help': 'Help a younger apprentice', 'pile_avoidance': 'Avoid your mentor at the pile', 'trust_own_way': 'Ask to try your own way', 'trust_why': 'Ask why the lesson matters', 'trust_route': 'Ask to lead the final stretch', 'trust_morning_reset': "Return after a night's rest", 'trust_assessment_worry': 'Share assessment worries', 'trust_own_error': 'Discuss the demonstration error', 'trust_peer_offer': 'Offer to help a younger cat', 'trust_footing': 'Discuss the corrected footing', 'trust_confidence': 'Ask to speak without a lecture', 'trust_waited_retry': 'Ask to finish before advice', 'trust_advice': 'Choose whether to ask for advice', 'trust_familiar_trail': 'Lead the familiar practice trail', 'trust_interrupt_objection': 'Object to the interruptions', 'trust_privacy': 'Discuss privacy for mistakes'}

class MentorWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.clan = game.clan
        self.player = game.clan.your_cat
        self.teacher, self.pupil = host.roles(self.player, owner.the_cat) or (self.player, owner.the_cat)
        self.uid = None
        self.page = 0
        self.error = ''
        self.widgets = []
        self.closed = False
        try:
            self.uid = host.pending(game, self.teacher, self.pupil)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()

    def text(self, rect, value):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, value, scroll_height=235)

    def action(self, rect, label, command, enabled=True, tooltip=''):
        widget = button(rect, label, self)
        self.widgets.append(widget)
        self.actions[widget] = command
        if not enabled:
            widget.disable()
        if tooltip:
            widget.set_tooltip(tooltip)

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.actions = {}
        self.proposal = None
        self.closed = False
        self.text((20, 10, 625, 40), 'Mentor lesson: ' + str(self.teacher.name) + ' and ' + str(self.pupil.name))
        try:
            if self.uid:
                current = host.view(game, self.teacher, self.pupil, self.uid)
                s = current['session']
                self.closed = s['phase'] == 'closed'
                self.text((20, 55, 625, 40), 'Lesson ended' if self.closed else 'Discussing the earlier lesson. Either cat can ask for space.' if s.get('ww_discussion_only') else 'Turn attempts: ' + str(s['attempts']) + ' of 3. Either cat can stop.')
                self.text((20, 95, 625, 235), current['text'] + ('\n\n' + self.error if self.error else ''))
                from .mentor_contexts import can_reopen
                if not self.closed or can_reopen(game, s):
                    choices = [('begin_patrol', host.ACTIONS['begin_patrol'])] if self.closed else list(host.ACTIONS.items())
                    if self.player is self.pupil:
                        choices = [(key, PUPIL_LABELS.get(key, label)) for key, label in choices]
                    if s['phase'] == 'awaiting_reply':
                        choices = [(key, host.ACTIONS[key]) for key in host.REPLIES]
                    choices = _ww_mentor_menu_choices(host, game, self.teacher, self.pupil, s, choices)
                    pages = max(1, (len(choices) + 7) // 8)
                    self.page %= pages
                    for i, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                        error = host.action_reason(game, self.teacher, self.pupil, s, command)
                        self.action((20 + i % 2 * 320, 345 + i // 2 * 38, 305, 32), label, command, not error, error)
                    self.action((20, 510, 305, 30), 'Previous choices', 'previous', pages > 1)
                    self.action((340, 510, 305, 30), 'More choices', 'next', pages > 1)
            else:
                self.text((20, 65, 625, 190), 'Ask for a lesson with the currently assigned mentor or apprentice. Either can decline or stop. Practise a turn, discuss what went wrong, or take a break. A request for space must be respected, and an apology does not require forgiveness. Use Save Game afterward to keep the lesson history.')
                error = host.reason(game, self.teacher, self.pupil)
                if not error:
                    self.proposal = host.review(game, self.teacher, self.pupil)
                self.action((20, 310, 625, 38), 'Ask for a lesson together', 'begin', not error, error)
                if error or self.error:
                    self.text((20, 380, 625, 130), error or self.error)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 65, 625, 430), str(exc))
        self.action((20, 565, 625, 32), 'End the lesson' if self.uid and (not self.closed) else 'Close', 'close')

    def process_event(self, event):
        if super().process_event(event):
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS or event.ui_element not in self.actions:
            return False
        command = self.actions[event.ui_element]
        if command == 'close':
            self.kill()
            return True
        self.error = ''
        try:
            if game.clan is not self.clan or game.clan.your_cat is not self.player:
                raise ValueError('The active game changed. Reopen the mentor lesson.')
            if command == 'begin' and self.proposal:
                self.uid = host.begin(game, self.proposal)
            elif command == 'previous':
                self.page = max(0, self.page - 1)
            elif command == 'next':
                self.page += 1
            elif command == 'begin_patrol' and self.uid:
                from .mentor_patrol_route import request
                from scripts.screens.enums import GameScreen
                host.advance(game, self.teacher, self.pupil, self.uid, command)
                request(game, self.teacher, self.pupil, self.uid)
                owner = self.owner
                self.closed = True
                self.kill()
                owner.change_screen(GameScreen.PATROL)
                return True
            elif self.uid:
                host.advance(game, self.teacher, self.pupil, self.uid, command)
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        if self.uid and (not self.closed) and (game.clan is self.clan) and (game.clan.your_cat is self.player):
            try:
                host.advance(game, self.teacher, self.pupil, self.uid, 'end')
            except (ValueError, OSError, KeyError, TypeError, AttributeError):
                pass
        self.owner._ww_mentor_lesson_window = None
        return super().kill()

from wilder_worlds_core.mentor_lesson_menu import choices as _ww_mentor_menu_choices
from wilder_worlds_core.mentor_lesson_schedule import install_ui as _ww_reserved_mentor_ui
_ww_reserved_mentor_ui(MentorWindow, host)
PUPIL_LABELS['trust_morning_reset'] = 'Ask to discuss a fresh start later'
