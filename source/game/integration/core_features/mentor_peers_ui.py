from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import mentor_peers as host, lesson_support as social
TEACHER_LABELS = {'advice': 'Offer to discuss a decision', 'own_decision': 'Offer the graduate their own decision', 'permission_habit': 'Share a moment about old habits', 'nervous_learner_advice': 'Offer advice about their apprentice'}
GRADUATE_LABELS = {'returning_advice': 'Hear their thoughts about your advice requests', 'paw_joke': 'Share a joke about old lessons', 'step_back': 'Ask them to step back', 'past_harshness': 'Ask to discuss their past harshness', 'still_proud': 'Hear what they are proud of'}

class PeerWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.clan = game.clan
        self.player = game.clan.your_cat
        self.stamp = social.clock(game)
        self.teacher, self.graduate = host.roles(self.player, owner.the_cat) or (self.player, owner.the_cat)
        self.uid = None
        self.page = 0
        self.error = ''
        self.widgets = []
        self.detaching = False
        try:
            self.uid = host.pending(game, self.teacher, self.graduate)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()

    def text(self, rect, text):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, text, scroll_height=235)

    def action(self, rect, label, command, reason=''):
        widget = button(rect, label, self)
        self.widgets.append(widget)
        self.actions[widget] = command
        if reason:
            widget.disable()
            widget.set_tooltip(reason)

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.actions = {}
        self.text((20, 10, 625, 40), 'Former mentor: ' + str(self.teacher.name) + ' and ' + str(self.graduate.name))
        try:
            if self.uid:
                value = host.data(game)
                s = value['sessions'][self.uid]
                saved = social.state(game)
                self.text((20, 55, 625, 40), 'Talk as Clanmates. Use Save Game afterward to keep the conversation.')
                self.text((20, 95, 625, 235), '\n\n'.join((saved.records[key]['text'] for key in s['rows'])) + ('\n\n' + self.error if self.error else ''))
                choices = list(host.ACTIONS.items()) if s['phase'] == 'talking' else [('begin_patrol', host.ACTIONS['begin_patrol'])] if s.get('patrol', {}).get('status') in ('prepared', 'opened') else []
                labels = TEACHER_LABELS if self.player is self.teacher else GRADUATE_LABELS
                pages = max(1, (len(choices) + 7) // 8)
                self.page %= pages
                for i, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                    error = host.action_reason(game, self.teacher, self.graduate, s, command)
                    self.action((20 + i % 2 * 320, 345 + i // 2 * 38, 305, 32), labels.get(command, label), command, error)
                if pages > 1:
                    self.action((20, 510, 305, 30), 'Previous choices', 'previous')
                    self.action((340, 510, 305, 30), 'More choices', 'next')
            else:
                self.text((20, 65, 625, 205), 'Talk with a former mentor after the warrior ceremony. Advice is offered, not required. A graduate can choose their own route, and either cat can leave a difficult conversation for another time. For a shared hunt, the graduate chooses an available hunting location. Confirm that choice in the Patrol menu before setting out. Use Save Game afterward to keep the outcome.')
                error = host.reason(game, self.teacher, self.graduate)
                self.action((20, 310, 625, 38), 'Ask to talk as Clanmates', 'begin', error)
                if error or self.error:
                    self.text((20, 380, 625, 130), error or self.error)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 65, 625, 430), str(exc))
        self.action((20, 565, 625, 32), 'Close', 'dismiss')

    def process_event(self, event):
        if super().process_event(event):
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS or event.ui_element not in self.actions:
            return False
        command = self.actions[event.ui_element]
        if command == 'dismiss':
            self.kill()
            return True
        self.error = ''
        try:
            if game.clan is not self.clan or game.clan.your_cat is not self.player or social.clock(game) != self.stamp:
                raise ValueError('The active game changed. Reopen the conversation.')
            if command == 'begin':
                self.uid = host.begin(game, self.teacher, self.graduate)
            elif command == 'previous':
                self.page = max(0, self.page - 1)
            elif command == 'next':
                self.page += 1
            elif command == 'begin_patrol' and self.uid:
                from .mentor_peer_patrol import request
                from scripts.screens.enums import GameScreen
                request(game, self.teacher, self.graduate, self.uid)
                self.detaching = True
                owner = self.owner
                self.kill()
                owner.change_screen(GameScreen.PATROL)
                return True
            elif self.uid:
                host.advance(game, self.teacher, self.graduate, self.uid, command)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        if self.uid and (not self.detaching) and (game.clan is self.clan) and (game.clan.your_cat is self.player):
            try:
                s = host.data(game)['sessions'][self.uid]
                if s['phase'] == 'talking':
                    host.advance(game, self.teacher, self.graduate, self.uid, 'close')
            except (ValueError, KeyError, TypeError, AttributeError, OSError):
                pass
        self.owner._ww_mentor_peer_window = None
        return super().kill()
