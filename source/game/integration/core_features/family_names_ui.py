from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import family_names as host, lesson_support as social
TARGET_LABELS = {'welcome': 'Hear their welcome', 'origins': 'Ask where you came from', 'feelings': 'Talk about how you feel', 'unknown_history': 'Ask what they remember', 'offer_name': 'Choose what to call them', 'try_name': 'Try saying it', 'mother': 'Tell them who you call Mother', 'nest': 'Make a nest together', 'settle': 'Share their nest?', 'return_nest': 'Go back to the nest', 'give_spot': 'Hear their offer', 'quiet_family': 'Call them family?', 'origin_touch': 'Ask for comfort', 'call_stranger': 'Hear their angry reply', 'stranger_regret': 'Ask why they said it', 'plan_gathering': 'Plan an introduction', 'gathering_introduce': 'Introduce them'}

class FamilyNamesWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.clan = game.clan
        self.player = game.clan.your_cat
        self.stamp = social.clock(game)
        self.one, self.two = host.roles(game, self.player, owner.the_cat) or (self.player, owner.the_cat)
        self.uid = None
        self.page = 0
        self.error = ''
        self.widgets = []
        self.word = 'family'
        self.mother = None
        self.detaching = False
        self.pending_response = None
        try:
            self.uid = host.pending(game, self.one, self.two)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()

    def text(self, rect, text):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, text, scroll_height=215)

    def action(self, rect, label, command, reason=''):
        w = button(rect, label, self)
        self.widgets.append(w)
        self.actions[w] = command
        if reason:
            w.disable()
            w.set_tooltip(reason)

    def request_action(self, command, answers=None, *, word=None, mother=None, questioner=None):
        answers = {} if answers is None else dict(answers)
        session = host.data(game)['sessions'][self.uid]
        reason = host.action_reason(game, self.one, self.two, session, command)
        if reason:
            raise ValueError(reason)
        word = self.word if word is None else word
        mother = self.mother if mother is None else mother
        asked_cat = host.questioner_for(game, self.one, self.two, command, questioner)
        question = host.player_responses.question(game, self.one, self.two, command, answers, questioner=asked_cat)
        if question is not None:
            self.pending_response = dict(command=command, answers=answers, word=word, mother=mother, questioner=asked_cat.ID if asked_cat is not None else None)
            return
        host.advance(game, self.one, self.two, self.uid, command, word=word, mother=mother, responses=answers, questioner=asked_cat.ID if asked_cat is not None else None)
        self.pending_response = None

    def draw_response(self, session):
        pending = self.pending_response
        reason = host.action_reason(game, self.one, self.two, session, pending['command'])
        if reason:
            self.pending_response = None
            raise ValueError(reason)
        asked_cat = host.questioner_for(game, self.one, self.two, pending['command'], pending['questioner'])
        question = host.player_responses.question(game, self.one, self.two, pending['command'], pending['answers'], questioner=asked_cat)
        if question is None:
            raise ValueError('Review the family choice again before continuing.')
        self.text((20, 310, 625, 54), question['prompt'])
        for index, (value, label) in enumerate(question['choices']):
            self.action((20, 375 + index * 42, 625, 34), label, 'response:' + value)
        self.action((20, 515, 625, 32), 'Back to the conversation', 'response_cancel')

    def draw(self):
        for w in self.widgets:
            w.kill()
        self.widgets = []
        self.actions = {}
        self.word_menu = None
        self.mother_menu = None
        self.mother_choices = {}
        self.text((20, 10, 625, 40), 'Family time with ' + str(self.one.name) + ' and ' + str(self.two.name))
        try:
            if self.uid:
                s = host.data(game)['sessions'][self.uid]
                saved = social.state(game)
                self.text((20, 50, 625, 40), 'Save your Clan afterward to keep this conversation.')
                self.text((20, 90, 625, 215), '\n\n'.join((saved.records[k]['text'] for k in s['rows'])) + ('\n\n' + self.error if self.error else ''))
                if self.pending_response is not None:
                    self.draw_response(s)
                    self.action((20, 565, 625, 32), 'Close', 'dismiss')
                    return
                kind = host.relation(game, self.one, self.two)['kind']
                words = ['family', 'name'] + (['parent', 'mother', 'father'] if kind == 'parent' else ['sibling'])
                if self.word not in words:
                    self.word = words[0]
                available = dict(host.available_actions(game, self.one, self.two))
                if 'offer_name' in available:
                    self.word_menu = pygame_gui.elements.UIDropDownMenu(words, self.word, ui_scale(pygame.Rect(20, 310, 305, 30)), manager=MANAGER, container=self)
                    self.widgets.append(self.word_menu)
                    self.word_menu.set_tooltip('Pick a word to try. Choose “name” to use their own name.')
                self.mother_choices = {str(c.name) + ' (#' + str(c.ID) + ')': str(c.ID) for c in host.mothers(game, self.one, self.two)}
                if self.mother_choices and 'mother' in available:
                    if self.mother not in self.mother_choices.values():
                        self.mother = next(iter(self.mother_choices.values()))
                    selected = next((k for k, v in self.mother_choices.items() if v == self.mother))
                    self.mother_menu = pygame_gui.elements.UIDropDownMenu(list(self.mother_choices), selected, ui_scale(pygame.Rect(340, 310, 305, 30)), manager=MANAGER, container=self)
                    self.widgets.append(self.mother_menu)
                    self.mother_menu.set_tooltip('Choose the parent they already call Mother.')
                choices = host.available_actions(game, self.one, self.two) if s['phase'] == 'talking' else []
                if host.meeting(game):
                    choices = [(k, host.ACTIONS[k]) for k in ('gathering_introduce', 'close')] if choices else []
                pages = max(1, (len(choices) + 7) // 8)
                self.page %= pages
                for i, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                    error = host.action_reason(game, self.one, self.two, s, command)
                    label = TARGET_LABELS.get(command, label) if self.player is self.two else label
                    if host.child_pair(game, self.one, self.two):
                        label = host.childhood.label(command, label, self.two, self.player)
                    self.action((20 + i % 2 * 320, 350 + i // 2 * 38, 305, 32), label, command, error)
                if pages > 1:
                    self.action((20, 515, 305, 30), 'Previous choices', 'previous')
                    self.action((340, 515, 305, 30), 'More choices', 'next')
            else:
                self.text((20, 65, 625, 210), host.childhood.introduction(host, game, self.one, self.two))
                error = host.reason(game, self.one, self.two)
                self.action((20, 310, 625, 38), 'Ask to talk about family', 'begin', error)
                if error or self.error:
                    self.text((20, 380, 625, 130), error or self.error)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 65, 625, 430), str(exc))
        self.action((20, 565, 625, 32), 'Close', 'dismiss')

    def process_event(self, event):
        if super().process_event(event):
            return True
        if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if event.ui_element is self.word_menu:
                self.word = event.text
                return True
            if event.ui_element is self.mother_menu:
                self.mother = self.mother_choices[event.text]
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
                raise ValueError('The active game changed. Reopen the family conversation.')
            if command == 'begin':
                self.uid = host.begin(game, self.one, self.two)
            elif command == 'previous':
                self.page = max(0, self.page - 1)
            elif command == 'next':
                self.page += 1
            elif command == 'response_cancel':
                self.pending_response = None
            elif command.startswith('response:'):
                pending = self.pending_response
                if pending is None:
                    raise ValueError('Choose a family action before answering.')
                asked_cat = host.questioner_for(game, self.one, self.two, pending['command'], pending['questioner'])
                question = host.player_responses.question(game, self.one, self.two, pending['command'], pending['answers'], questioner=asked_cat)
                if question is None:
                    raise ValueError('That response has already been completed.')
                answers = dict(pending['answers'])
                answers[question['key']] = command.split(':', 1)[1]
                self.request_action(pending['command'], answers, word=pending['word'], mother=pending['mother'], questioner=pending['questioner'])
            elif self.uid:
                self.request_action(command)
        except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        if self.uid and (not self.detaching) and (game.clan is self.clan) and (game.clan.your_cat is self.player):
            try:
                if host.data(game)['sessions'][self.uid]['phase'] == 'talking':
                    host.advance(game, self.one, self.two, self.uid, 'close')
            except (ValueError, KeyError, TypeError, AttributeError, OSError):
                pass
        self.owner._ww_family_names_window = None
        return super().kill()
