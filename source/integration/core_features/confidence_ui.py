from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import confidence as host, lesson_support as social_time

def pending(game, one, two):
    sessions = host.data(game)['sessions'].values()
    return next((s['uid'] for s in reversed(list(sessions)) if s['actor'] == str(one.ID) and s['target'] == str(two.ID) and (s['phase'] in ('awaiting', 'shared'))), None)

def access_reason(game, one, two):
    try:
        if pending(game, one, two):
            return ''
        error = social_time.reason(game, one, two, 'visit')
        if error:
            return error
        if not host.topics(game, one, two):
            return 'Spend time together first. You need a shared experience to talk about.'
        return ''
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return str(exc)

class ConfidenceWindow(GameWindow):

    def __init__(self, owner):
        self.owner = owner
        self.uid = None
        self.finished = False
        super().__init__(ui_scale(pygame.Rect(100, 50, 600, 590)))
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.clan = game.clan
        self.widgets = []
        self.error = ''
        self.index = 0
        self.feeling = 'worried'
        self.private = True
        self.touch = False
        self.listener_only = True
        self.first_thought = False
        self.context_kind = 'camp'
        try:
            self.uid = pending(game, self.one, self.two)
            self.topics = [] if self.uid else host.topics(game, self.one, self.two)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.topics = []
            self.error = str(exc)
        self.draw()

    def text(self, rect, value):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, value, scroll_height=None)

    def action(self, rect, label, command, enabled=True):
        widget = button(rect, label, self)
        self.widgets.append(widget)
        self.actions[widget] = command
        if not enabled:
            widget.disable()

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets = []
        self.actions = {}
        self.text((20, 10, 555, 45), 'Confide in ' + str(self.two.name))
        if self.uid:
            try:
                current = host.view(game, self.one, self.two, self.uid)
                session = current['session']
                label = 'Shared: ' if current['shared'] else 'Still private: '
                status = label + current['feeling'] + ' about your earlier ' + current['topic_label']
                if session.get('context', {}).get('kind') == 'walk' and session['context'].get('status') == 'returned':
                    status += ' — back in camp'
                self.text((20, 55, 555, 55), status)
                self.text((20, 110, 555, 280), current['text'] + ('\n\n' + self.error if self.error else ''))
                active = session['phase'] == 'awaiting'
                shared = session['phase'] == 'shared'
                commands = set(session['commands'])
                if active:
                    self.action((20, 405, 260, 32), 'Share the confidence', 'share')
                    self.action((300, 405, 260, 32), 'Take a moment', 'pause', 'pause' not in commands)
                    self.action((20, 445, 260, 32), 'Try to begin with a joke', 'joke', 'joke' not in commands)
                    if session.get('context', {}).get('status') == 'offered':
                        self.action((20, 485, 260, 32), 'Eat the offered mouse', 'eat')
                        self.action((300, 485, 260, 32), 'Keep talking instead', 'skip_food')
                elif shared:
                    self.action((20, 405, 260, 32), 'Talking helped', 'relief', 'relief' not in commands)
                    self.action((300, 405, 260, 32), 'Offer to listen next time', 'reciprocate', 'reciprocate' not in commands)
                    if session.get('context', {}).get('kind') == 'bedding' and session['context'].get('status') == 'paused':
                        self.action((20, 445, 540, 32), 'End talk and return to bedding', 'resume_bedding')
                self.finished = session['phase'] == 'closed'
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                self.error = str(exc)
        else:
            self.text((20, 55, 555, 65), 'Choose a recorded experience and how you feel about it. Asking starts the conversation; you choose whether to share afterward.')
            if self.topics:
                source = self.topics[self.index]
                stamp = host.source_stamp(source)
                unit = 'week' if stamp[0] == 'week' else 'moon'
                self.text((20, 125, 555, 55), f"Experience {self.index + 1} of {len(self.topics)}: {source['category']} — {unit} {stamp[1]}")
                self.action((20, 185, 260, 30), 'Previous experience', 'previous', len(self.topics) > 1)
                self.action((300, 185, 260, 30), 'Next experience', 'next', len(self.topics) > 1)
                for i, (key, label) in enumerate((('worried', 'Worried'), ('uncertain', 'Uncertain'), ('grateful', 'Grateful'), ('surprised', 'Surprised'))):
                    self.action((20 + i * 140, 230, 130, 30), '[' + label + ']' if self.feeling == key else label, 'feeling:' + key)
                self.action((20, 275, 540, 30), 'Find a quiet place: ' + ('Yes' if self.private else 'Talk here first'), 'privacy')
                if self.feeling == 'surprised' and host.role_news(source, self.one):
                    self.action((20, 315, 540, 30), 'They were the first cat I thought of: ' + ('Yes' if self.first_thought else 'No'), 'first_thought')
                else:
                    self.action((20, 315, 540, 30), 'Welcome a friendly shoulder bump: ' + ('Yes' if self.touch else 'No'), 'touch')
                self.action((20, 355, 540, 30), 'This friend is the only cat I want to tell: ' + ('Yes' if self.listener_only else 'No'), 'listener')
                from .confidence_contexts import KINDS, reason
                self.action((20, 405, 540, 30), 'Setting: ' + KINDS[self.context_kind], 'context')
                error = access_reason(game, self.one, self.two) or reason(game, self.one, self.two, self.context_kind)
                self.action((20, 445, 540, 35), 'Ask to talk', 'begin', not bool(error))
                if error:
                    self.error = error
            elif not self.error:
                self.error = 'You need an earlier shared experience and mutual friendship and trust.'
        if self.error and (not self.uid):
            self.text((20, 482, 555, 50), self.error)
        self.action((20, 540, 540, 32), 'Close' if self.finished or not self.uid else 'End the conversation', 'close')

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
            if game.clan is not self.clan:
                raise ValueError('The active Clan changed. Reopen the conversation.')
            if command.startswith('feeling:'):
                self.feeling = command.split(':', 1)[1]
            elif command == 'privacy':
                self.private = not self.private
            elif command == 'touch':
                self.touch = not self.touch
            elif command == 'listener':
                self.listener_only = not self.listener_only
            elif command == 'first_thought':
                self.first_thought = not self.first_thought
            elif command == 'context':
                from .confidence_contexts import KINDS
                kinds = list(KINDS)
                self.context_kind = kinds[(kinds.index(self.context_kind) + 1) % len(kinds)]
            elif command == 'previous':
                self.index = (self.index - 1) % len(self.topics)
            elif command == 'next':
                self.index = (self.index + 1) % len(self.topics)
            elif command == 'begin':
                source = self.topics[self.index]
                news = bool(host.role_news(source, self.one) and self.feeling == 'surprised')
                proposal = host.review(game, self.one, self.two, source['uid'], self.feeling, private=self.private, touch=self.touch if not news else False, listener_only=self.listener_only, first_thought=self.first_thought if news else False, context_kind=self.context_kind)
                self.uid = host.begin(game, proposal)
            elif self.uid:
                host.advance(game, self.one, self.two, self.uid, command)
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        if self.uid and (not self.finished) and (getattr(self, 'clan', None) is game.clan):
            try:
                host.advance(game, self.one, self.two, self.uid, 'finish')
            except (ValueError, OSError, KeyError, TypeError, AttributeError):
                pass
        self.owner._ww_confidence_window = None
        return super().kill()
