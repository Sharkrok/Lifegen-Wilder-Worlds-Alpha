from html import escape
import pygame
import pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import kit_play as host

class KitPlayWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner, self.clan = (owner, game.clan)
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.widgets, self.result, self.error = ([], None, '')
        self.draw()

    def text(self, rect, text):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, text, scroll_height=None)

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
        self.widgets, self.actions = ([], {})
        self.text((20, 10, 625, 40), 'Play in camp with ' + str(self.two.name))
        if self.result:
            self.text((20, 80, 625, 380), self.result['text'] + '\n\nUse Save Game to keep the outcome.')
        else:
            self.text((20, 65, 625, 110), 'Choose a quiet camp game. An available adult will supervise. Either kit may decline. Use Save Game afterward to keep the outcome.')
            for index, (kind, label) in enumerate((('stone', 'Roll a smooth pebble'), ('branch', 'Try the low twig together'))):
                try:
                    reason = host.kit_reason(game, self.one, self.two, kind)
                except (ValueError, OSError) as exc:
                    reason = str(exc)
                self.action((20, 210 + index * 50, 625, 35), label, kind, reason)
            if self.error:
                self.text((20, 360, 625, 120), self.error)
        self.action((20, 565, 625, 32), 'Close', 'close')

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
                raise ValueError('The active game changed. Reopen the game with your companion.')
            self.result = host.kit_play(game, self.one, self.two, command)
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        self.owner._ww_kit_play_window = None
        return super().kill()
