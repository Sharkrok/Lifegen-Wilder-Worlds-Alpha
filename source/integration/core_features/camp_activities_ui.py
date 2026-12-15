from html import escape
import pygame, pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from . import camp_activities as host, lesson_support as social_time

class ActivityWindow(GameWindow):

    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(65, 35, 670, 620)))
        self.owner = owner
        self.one, self.two = (game.clan.your_cat, owner.the_cat)
        self.clan = game.clan
        self.stamp = social_time.clock(game)
        self.widgets = []
        self.page = 0
        self.selected = 'gather'
        self.message = ''
        self.finished = False
        from . import sibling_turns
        try:
            if sibling_turns.pending(game, self.one, self.two):
                self.selected = 'sibling_turns'
                self.page = 2
            from . import mentor_lessons
            pair = mentor_lessons.roles(self.one, self.two)
            if pair and mentor_lessons.pending(game, *pair):
                self.selected = 'mentor_lesson'
                self.page = 2
            from . import mentor_peers
            pair = mentor_peers.roles(self.one, self.two)
            if pair and mentor_peers.pending(game, *pair):
                self.selected = 'former_mentor'
                self.page = 2
            from . import family_names
            pair = family_names.roles(game, self.one, self.two)
            if pair and family_names.pending(game, *pair):
                self.selected = 'family_names'
                self.page = 2
        except (ValueError, KeyError, TypeError, AttributeError):
            pass
        self.draw()

    def entries(self):
        return dict(host.ACTIONS, sibling_turns='Take turns with a sibling', mentor_lesson='Have a mentor lesson', former_mentor='Talk with a former mentor', family_names='Talk about adoptive family')

    def text(self, rect, value):
        from integration.core_features.activity_widgets import text as _ww_activity_text
        return _ww_activity_text(self, rect, value, scroll_height=None)

    def action(self, rect, label, command, enabled=True):
        item = button(rect, label, self)
        self.widgets.append(item)
        self.actions[item] = command
        if not enabled:
            item.disable()

    def draw(self):
        for item in self.widgets:
            item.kill()
        self.widgets = []
        self.actions = {}
        self.proposal = None
        self.text((20, 10, 625, 40), 'Shared activities with ' + str(self.two.name))
        try:
            value = host.data(game)
            conditions = host.scene(game)
            supplies = value['materials']
            self.text((20, 50, 625, 70), f"Camp supplies: {supplies['moss']} moss, {supplies['branches']} branches, {supplies['leaves']} leaf bundles.\nConditions for this activity: {conditions['weather']}. Use Save Game afterward to keep the outcome.")
            if self.finished:
                self.text((20, 135, 625, 345), self.message)
            else:
                entries = list(self.entries().items())
                pages = (len(entries) + 7) // 8
                for i, (key, label) in enumerate(entries[self.page * 8:(self.page + 1) * 8]):
                    self.action((20 + i % 2 * 320, 135 + i // 2 * 43, 305, 32), '[' + label + ']' if key == self.selected else label, 'select:' + key)
                self.action((20, 315, 305, 30), 'Previous page', 'previous', pages > 1)
                self.action((340, 315, 305, 30), 'Next page', 'next', pages > 1)
                if self.selected == 'sibling_turns':
                    from . import sibling_turns
                    error = '' if sibling_turns.pending(game, self.one, self.two) else sibling_turns.reason(game, self.one, self.two, 'freshkill_queue')
                    if not error:
                        self.proposal = 'sibling_turns'
                elif self.selected == 'mentor_lesson':
                    from . import mentor_lessons
                    pair = mentor_lessons.roles(self.one, self.two)
                    error = '' if pair and mentor_lessons.pending(game, *pair) else mentor_lessons.reason(game, self.one, self.two)
                    if not error:
                        self.proposal = 'mentor_lesson'
                elif self.selected == 'former_mentor':
                    from . import mentor_peers
                    error = mentor_peers.reason(game, self.one, self.two)
                    if not error:
                        self.proposal = 'former_mentor'
                elif self.selected == 'family_names':
                    from . import family_names
                    error = family_names.reason(game, self.one, self.two)
                    if not error:
                        self.proposal = 'family_names'
                else:
                    error = host.reason(game, self.one, self.two, self.selected)
                    if not error:
                        self.proposal = host.review(game, self.one, self.two, self.selected)
                details = self.entries()[self.selected] + '\n' + (error or 'They may accept or decline. Unfinished tasks do not earn a completion reward.')
                if self.selected in ('mouse_hunt', 'fish'):
                    details += '\nA catch is not guaranteed. A successful catch belongs to the catcher until shared.'
                if self.message:
                    details += '\n' + self.message
                self.text((20, 365, 625, 110), details)
                self.action((20, 490, 625, 35), 'Ask to do this activity', 'begin', self.proposal is not None)
                self.action((20, 535, 625, 30), 'Spend time without a specific task', 'generic')
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            self.text((20, 135, 625, 345), str(exc))
        self.action((20, 580, 625, 30), 'Close', 'close')

    def process_event(self, event):
        if super().process_event(event):
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS or event.ui_element not in self.actions:
            return False
        command = self.actions[event.ui_element]
        if command == 'close':
            self.kill()
            return True
        try:
            if game.clan is not self.clan or social_time.clock(game) != self.stamp:
                raise ValueError('The active game changed. Reopen Shared activities.')
            if command.startswith('select:'):
                self.selected = command.split(':', 1)[1]
            elif command == 'previous':
                self.page = (self.page - 1) % ((len(self.entries()) + 7) // 8)
            elif command == 'next':
                self.page = (self.page + 1) % ((len(self.entries()) + 7) // 8)
            elif command == 'begin' and self.proposal:
                if self.proposal == 'sibling_turns':
                    from .sibling_turns_ui import SiblingWindow
                    owner = self.owner
                    self.kill()
                    owner._ww_sibling_turn_window = SiblingWindow(owner)
                    return True
                if self.proposal == 'mentor_lesson':
                    from .mentor_lessons_ui import MentorWindow
                    owner = self.owner
                    self.kill()
                    owner._ww_mentor_lesson_window = MentorWindow(owner)
                    return True
                if self.proposal == 'former_mentor':
                    from .mentor_peers_ui import PeerWindow
                    owner = self.owner
                    self.kill()
                    owner._ww_mentor_peer_window = PeerWindow(owner)
                    return True
                if self.proposal == 'family_names':
                    from .family_names_ui import FamilyNamesWindow
                    owner = self.owner
                    self.kill()
                    owner._ww_family_names_window = FamilyNamesWindow(owner)
                    return True
                self.message = host.commit(game, self.proposal)['text']
                self.finished = True
            elif command == 'generic':
                from .spend_time_ui import SpendTime
                from .spend_time import Invitation
                owner = self.owner
                self.kill()
                owner._ww_spend_time_window = SpendTime(owner, Invitation.open(game, self.two))
                return True
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
            self.message = str(exc)
        self.draw()
        return True

    def kill(self):
        self.owner._ww_camp_activity_window = None
        return super().kill()
