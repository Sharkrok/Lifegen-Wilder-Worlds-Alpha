from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import visits as host, visit_records as records, lesson_support as social_time

class VisitWindow(GameWindow):

    def __init__(self, owner, kit=False):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.clan = game.clan
        self.kit = kit
        self.uid = None if kit else records.open_session(game, self.one, self.two)
        self.place = 'camp'
        self.purpose = 'company'
        self.page = 0
        self.error = ''
        self.widgets = []
        self.result = None
        self.draw()

    def text(self, rect, value):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, value, scroll_height=None)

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
        self.closed = False
        self.proposal = None
        self.text((20, 10, 625, 40), ('Play in camp with ' if self.kit else 'Visit ') + str(self.two.name))
        try:
            if self.kit:
                if self.result:
                    self.text((20, 80, 625, 380), self.result['text'])
                else:
                    self.text((20, 65, 625, 110), 'Choose a quiet camp game. An available adult will supervise. Either kit may decline. Use Save Game afterward to keep the outcome.')
                    for index, (kind, label) in enumerate((('stone', 'Roll a smooth pebble'), ('branch', 'Try the low twig together'))):
                        error = records.kit_reason(game, self.one, self.two, kind)
                        self.action((20, 210 + index * 50, 625, 35), label, 'kit:' + kind, not error, error)
            elif self.uid:
                current = host.view(game, self.one, self.two, self.uid)
                session = current['session']
                self.closed = session['phase'] == 'closed'
                self.text((20, 55, 625, 40), 'Visit ended' if self.closed else 'You can leave whenever you choose. Use Save Game afterward to keep the outcome.')
                self.text((20, 95, 625, 235), current['text'] + ('\n\n' + self.error if self.error else ''))
                if not self.closed:
                    choices = list(host.ACTIONS.items()) if session['phase'] == 'active' else [('continue_story', 'Hear the rest of the story'), ('ready_leave', 'Get ready to leave')]
                    pages = max(1, (len(choices) + 7) // 8)
                    self.page %= pages
                    for index, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                        error = host.action_reason(game, self.one, self.two, session, command)
                        self.action((20 + index % 2 * 320, 345 + index // 2 * 38, 305, 32), label, command, not error, error)
                    self.action((20, 510, 305, 30), 'Previous choices', 'previous', pages > 1)
                    self.action((340, 510, 305, 30), 'More choices', 'next', pages > 1)
            else:
                conditions = host.camp.scene(game)
                self.text((20, 65, 625, 120), 'Ask to spend time together. Your companion may accept, decline or postpone. An accepted visit does not settle an old disagreement.\nConditions around camp: ' + conditions['weather'] + '. Use Save Game afterward to keep the outcome.')
                self.action((20, 215, 625, 35), 'Place: ' + records.PLACES[self.place], 'place')
                self.action((20, 265, 625, 35), 'Reason: ' + records.PURPOSES[self.purpose], 'purpose')
                error = host.reason(game, self.one, self.two, self.place, self.purpose)
                if not error:
                    self.proposal = host.review(game, self.one, self.two, self.place, self.purpose)
                self.action((20, 335, 625, 40), 'Ask to visit', 'begin', not error)
                if error:
                    self.text((20, 405, 625, 110), error)
                elif self.error:
                    self.text((20, 405, 625, 110), self.error)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 65, 625, 430), str(exc))
        self.action((20, 565, 625, 32), 'End the visit' if self.uid and (not self.closed) else 'Close', 'close')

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
            if game.clan is not self.clan or game.clan.your_cat is not self.one:
                raise ValueError('The active game changed. Reopen the visit.')
            if command == 'place':
                values = list(records.PLACES)
                self.place = values[(values.index(self.place) + 1) % len(values)]
            elif command == 'purpose':
                values = list(records.PURPOSES)
                self.purpose = values[(values.index(self.purpose) + 1) % len(values)]
            elif command == 'begin' and self.proposal:
                self.uid = host.begin(game, self.proposal)
            elif command.startswith('kit:'):
                self.result = records.kit_play(game, self.one, self.two, command.split(':', 1)[1])
            elif command == 'previous':
                self.page = max(0, self.page - 1)
            elif command == 'next':
                self.page += 1
            elif self.uid:
                host.advance(game, self.one, self.two, self.uid, command)
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        if self.uid and (not self.closed) and (self.clan is game.clan):
            try:
                host.advance(game, self.one, self.two, self.uid, 'end')
            except (ValueError, OSError, KeyError, TypeError, AttributeError):
                pass
        setattr(self.owner, '_ww_kit_play_window' if self.kit else '_ww_visit_window', None)
        return super().kill()
