from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import sibling_turns as host

class SiblingWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.clan = game.clan
        self.uid = None
        self.place = 'sun_patch'
        self.at_dawn = False
        self.page = 0
        self.error = ''
        self.widgets = []
        try:
            self.uid = host.pending(game, self.one, self.two)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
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
        self.proposal = None
        self.closed = False
        self.text((20, 10, 625, 40), 'Take turns with ' + str(self.two.name))
        try:
            if self.uid:
                current = host.view(game, self.one, self.two, self.uid)
                s = current['session']
                self.closed = s['phase'] == 'closed'
                self.text((20, 55, 625, 40), 'Activity ended' if self.closed else 'Round ' + str(s['round']) + ' of 3. Either sibling can end the activity.')
                self.text((20, 95, 625, 235), current['text'] + ('\n\n' + self.error if self.error else ''))
                if not self.closed:
                    choices = list(host.ACTIONS.items())
                    if s['phase'] == 'waiting':
                        choices = [('wait_dawn', host.ACTIONS['wait_dawn'])]
                    if s['phase'] == 'race_offer':
                        choices = [(k, host.ACTIONS[k]) for k in ('race', 'decline_race')]
                    pages = max(1, (len(choices) + 7) // 8)
                    self.page %= pages
                    for i, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                        error = host.action_reason(game, self.one, self.two, s, command)
                        self.action((20 + i % 2 * 320, 345 + i // 2 * 38, 305, 32), label, command, not error, error)
                    self.action((20, 510, 305, 30), 'Previous choices', 'previous', pages > 1)
                    self.action((340, 510, 305, 30), 'More choices', 'next', pages > 1)
            else:
                self.text((20, 65, 625, 130), 'Ask a sibling to take turns. They may decline. If they agree, they will go first. Decide whether to keep the agreed order, ask for a different turn, or cut ahead. Use Save Game afterward to keep the outcome.')
                self.action((20, 220, 625, 35), 'Place: ' + host.PLACES[self.place], 'place')
                self.action((20, 270, 625, 35), 'Meet at sunrise' if self.at_dawn else 'Begin now', 'time')
                error = host.reason(game, self.one, self.two, self.place)
                if not error:
                    self.proposal = host.review(game, self.one, self.two, self.place, self.at_dawn)
                self.action((20, 340, 625, 38), 'Ask to take turns', 'begin', not error, error)
                if error:
                    self.text((20, 405, 625, 110), error)
                elif self.error:
                    self.text((20, 405, 625, 110), self.error)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 65, 625, 430), str(exc))
        self.action((20, 565, 625, 32), 'End the activity' if self.uid and (not self.closed) else 'Close', 'close')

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
                raise ValueError('The active game changed. Reopen the activity.')
            if command == 'place':
                self.place = 'freshkill_queue' if self.place == 'sun_patch' else 'sun_patch'
            elif command == 'time':
                self.at_dawn = not self.at_dawn
            elif command == 'begin' and self.proposal:
                self.uid = host.begin(game, self.proposal)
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
        if self.uid and (not self.closed) and (game.clan is self.clan):
            try:
                host.advance(game, self.one, self.two, self.uid, 'end')
            except (ValueError, OSError, KeyError, TypeError, AttributeError):
                pass
        self.owner._ww_sibling_turn_window = None
        return super().kill()
