from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import repair as host

class RepairWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.clan = game.clan
        self.uid = None
        self.page = 0
        self.private = True
        self.widgets = []
        self.error = ''
        self.index = 0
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
        self.text((20, 10, 625, 40), 'Talk with ' + str(self.two.name))
        try:
            if self.uid:
                current = host.view(game, self.one, self.two, self.uid)
                session = current['session']
                self.closed = session['phase'] == 'closed'
                self.text((20, 55, 625, 40), 'Conversation ended' if self.closed else 'An apology does not require forgiveness. Either cat can leave.')
                self.text((20, 95, 625, 235), current['text'] + ('\n\n' + self.error if self.error else ''))
                if not self.closed:
                    choices = list(host.ACTIONS.items())
                    pages = max(1, (len(choices) + 7) // 8)
                    self.page %= pages
                    for index, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                        error = host.action_reason(game, self.one, self.two, session, command)
                        self.action((20 + index % 2 * 320, 345 + index // 2 * 38, 305, 32), label, command, not error, error)
                    self.action((20, 510, 305, 30), 'Previous choices', 'previous', pages > 1)
                    self.action((340, 510, 305, 30), 'More choices', 'next', pages > 1)
            else:
                causes = host.unresolved(host.data(game), self.one, self.two)
                self.text((20, 65, 625, 130), 'Ask to talk about an earlier disagreement. Your companion may decline, hear an apology, need more time, or forgive this incident. Use Save Game afterward to keep the conversation.')
                if causes:
                    self.index %= len(causes)
                    self.cause = causes[self.index][0]
                    row = game.clan._ww_journal.records[self.cause]
                    cause = causes[self.index][1]
                    source = host.data(game)['receipts']['events'][cause['event']]
                    stamp = source['clock']
                    label = 'turn dispute' if cause.get('kind') == 'turn_dispute' else 'insult'
                    self.action((20, 220, 625, 35), 'Discuss the ' + label + ' from ' + stamp[0] + ' ' + str(stamp[1]), 'cause', len(causes) > 1)
                    self.action((20, 270, 625, 35), 'Ask for a quiet corner' if self.private else 'Talk in the clearing', 'privacy')
                    error = host.reason(game, self.one, self.two, self.cause)
                    if not error:
                        self.proposal = host.review(game, self.one, self.two, self.cause, self.private)
                    self.action((20, 340, 625, 38), 'Ask to talk', 'begin', not error, error)
                    if error:
                        self.text((20, 405, 625, 110), error)
                    elif self.error:
                        self.text((20, 405, 625, 110), self.error)
                else:
                    self.text((20, 220, 625, 180), self.error or 'No recorded disagreement is available for this conversation.')
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 65, 625, 430), str(exc))
        self.action((20, 565, 625, 32), 'End the conversation' if self.uid and (not self.closed) else 'Close', 'close')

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
                raise ValueError('The active game changed. Reopen the conversation.')
            if command == 'cause':
                self.index += 1
            elif command == 'privacy':
                self.private = not self.private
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
        self.owner._ww_repair_window = None
        return super().kill()
