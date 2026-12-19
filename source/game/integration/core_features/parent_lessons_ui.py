from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import parent_lessons as host
KIT_LABELS = {'demo': 'Ask to see a leaf pounce', 'warmup': 'Watch a new leaf-toss pattern', 'self_account': 'Ask about the practice misses', 'prepare': 'Set paws and watch the leaf', 'try_leaf': 'Try the leaf pounce', 'explain': 'Ask for another explanation', 'tale': 'Tell the tale of your messy leap', 'crouch': 'Ask to learn a hunting crouch', 'recall': 'Remember the crouching lesson', 'balance': 'Try the low branch with help', 'tail': 'Play with their tail in the moss', 'twig': 'Show off a twig catch', 'reassure': 'Ask about feeling safe', 'stop': 'Rest after the stumble'}

class LessonWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.clan = game.clan
        self.player = game.clan.your_cat
        pair = host.roles(self.player, owner.the_cat)
        self.parent, self.kit = pair if pair else (self.player, owner.the_cat)
        self.uid = None
        self.page = 0
        self.error = ''
        self.widgets = []
        self.closed = False
        try:
            self.uid = host.pending(game, self.parent, self.kit)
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
        self.text((20, 10, 625, 40), 'A lesson with ' + str(self.kit.name if self.player is self.parent else self.parent.name))
        try:
            if self.uid:
                current = host.view(game, self.parent, self.kit, self.uid)
                s = current['session']
                self.closed = s['phase'] == 'closed'
                self.text((20, 55, 625, 40), 'Lesson ended' if self.closed else 'Leaf pounces: ' + str(s['attempts']) + ' of 3. Either family member can stop.')
                self.text((20, 95, 625, 235), current['text'] + ('\n\n' + self.error if self.error else ''))
                if not self.closed:
                    choices = list((KIT_LABELS if self.player is self.kit else host.ACTIONS).items())
                    pages = (len(choices) + 7) // 8
                    self.page %= pages
                    for i, (command, label) in enumerate(choices[self.page * 8:(self.page + 1) * 8]):
                        error = host.action_reason(game, self.parent, self.kit, s, command)
                        self.action((20 + i % 2 * 320, 345 + i // 2 * 38, 305, 32), label, command, not error, error)
                    self.action((20, 510, 305, 30), 'Previous choices', 'previous', pages > 1)
                    self.action((340, 510, 305, 30), 'More choices', 'next', pages > 1)
            else:
                self.text((20, 65, 625, 200), 'Spend a little time on a lesson by the nursery. Either family member can decline or stop. Leaf pounces and balancing are for kits aged three moons or older who can take part safely. Younger kits can play with a tail in the moss or enjoy a quiet talk. Use Save Game afterward to keep the memory.')
                error = host.reason(game, self.parent, self.kit)
                if not error:
                    self.proposal = host.review(game, self.parent, self.kit)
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
                raise ValueError('The active game changed. Reopen the family lesson.')
            if command == 'begin' and self.proposal:
                self.uid = host.begin(game, self.proposal)
            elif command == 'previous':
                self.page = max(0, self.page - 1)
            elif command == 'next':
                self.page += 1
            elif self.uid:
                host.advance(game, self.parent, self.kit, self.uid, command)
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.error = str(exc)
        self.draw()
        return True

    def kill(self):
        if self.uid and (not self.closed) and (game.clan is self.clan) and (game.clan.your_cat is self.player):
            try:
                host.advance(game, self.parent, self.kit, self.uid, 'end')
            except (ValueError, OSError, KeyError, TypeError, AttributeError):
                pass
        self.owner._ww_parent_lesson_window = None
        return super().kill()
