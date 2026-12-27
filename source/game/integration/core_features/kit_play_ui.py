from html import escape
import pygame
import pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import kit_play as host
from dialogue import nursery_games as games

class KitPlayWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner, self.clan = (owner, game.clan)
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.picking = self.stamp = None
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
            note = ("You’ve used Spend Time this week." if self.result["accepted"]
                    else "You can still ask another kit to play this week.")
            self.text((20, 80, 625, 380), self.result["text"] + "\n\n" + note)
        elif self.picking:
            if self.picking == "leaf":
                draw = games.leaf_draw(game, self.one, self.two, self.stamp)
                prompt = games.clue(self.two, draw) + " Which paw do you pick?"
                labels = ("Left paw", "Right paw")
            else:
                prompt = "You pat a scrap of moss into a ball. Do you want to work together or try to get it past " + str(self.two.name) + "?"
                labels = ("Pass it back and forth", "Fake a pass")
            self.text((20, 85, 625, 140), prompt)
            for i, (move, label) in enumerate(zip(games.MOVES[self.picking], labels)):
                self.action((20, 235 + i * 55, 625, 35), label, move)
            self.action((20, 365, 625, 35), "Choose another game", "back")
        else:
            try:
                blocked = host.kit_reason(game, self.one, self.two)
                twig = blocked or host.kit_reason(game, self.one, self.two, "branch")
            except (ValueError, OSError) as exc:
                blocked = twig = str(exc)
            self.text((20, 65, 625, 110), blocked or (
                "An adult will watch over you. Playing uses Spend Time for this week. "
                "If your friend would rather rest, you can still ask another kit."))
            self.action((20, 175, 625, 35), "Roll a smooth pebble", "stone", blocked)
            self.action((20, 230, 625, 35), "Try the low twig together", "branch", twig)
            self.action((20, 285, 625, 35), "Play moss-ball", "moss", blocked)
            self.action((20, 340, 625, 35), "Guess where the leaf is", "leaf", blocked)
            if twig and not blocked:
                self.text((20, 387, 625, 74), twig)
        if self.error:
            self.text((20, 465, 625, 90), self.error)
        self.action((20, 565, 625, 32), 'Close', 'close')

    def process_event(self, event):
        if super().process_event(event):
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS or event.ui_element not in self.actions:
            return False
        command = self.actions[event.ui_element]
        if not event.ui_element.is_enabled:
            return True
        if command == 'close':
            self.kill()
            return True
        self.error = ''
        try:
            if game.clan is not self.clan or game.clan.your_cat is not self.one:
                raise ValueError('The active game changed. Reopen the game with your companion.')
            if command == "back":
                self.picking = None
            elif command in games.MOVES:
                if reason := host.kit_reason(game, self.one, self.two, command):
                    raise ValueError(reason)
                self.stamp = host.social.clock(game)
                if host.social.willing(self.one, self.two, "kit_play", list(self.stamp), game.clan.name):
                    self.picking = command
                else:
                    # A refusal is recorded before showing a clue or an invitation to play.
                    self.result = host.kit_play(game, self.one, self.two, command)
            elif self.picking:
                if self.stamp != host.social.clock(game):
                    self.picking = None
                    raise ValueError("The week has changed. Choose your game again.")
                self.result = host.kit_play(game, self.one, self.two, self.picking, move=command)
            else:
                self.result = host.kit_play(game, self.one, self.two, command)
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        self.owner._ww_kit_play_window = None
        return super().kill()
