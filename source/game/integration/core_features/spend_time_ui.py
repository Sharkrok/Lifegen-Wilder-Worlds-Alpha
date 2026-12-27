
from functools import wraps
from html import escape

import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import Switch, switch_get_value
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core import camp_social_invites, mate_time

from . import camp_visit, camp_work, spend_time
from .buttons import button
from .journal_ui import reading_position, restore_reading_position
from .review_ui import Panel


def camp_refusal(invitation):
    try:
        return spend_time.journey_refusal(game, invitation)
    except ValueError as exc:
        return str(exc)


class SpendTime(Panel):
    def __init__(self, owner, invitation, *, result=None, practice=None, visit=None,
                 comfort=None, search=None, stones=None, walk=None, gathering=None,
                 submenu=None, error='', keyboard_choice=None):
        self.refusal = camp_refusal(invitation) if result is None and submenu != 'invitation' else ''
        self.start(owner, (130, 245, 540, 190) if self.refusal else (130, 70, 540, 560))
        self.invitation, self.result, self.error = invitation, result, error
        self.practice = None if self.refusal else practice
        self.visit = None if self.refusal else visit
        self.comfort = None if self.refusal else comfort
        self.search = None if self.refusal else search
        self.stones = None if self.refusal else stones
        self.walk = None if self.refusal else walk
        self.gathering = None if self.refusal else gathering
        self.submenu = None if self.refusal else submenu
        self.keyboard_choice = None if self.refusal else keyboard_choice
        self.draw()

    @property
    def reading_scroll(self):
        return self.reading.scroll_bar if self.reading is not None else None

    def add_button(self, rect, text, tooltip=None):
        from scripts.game_structure.screen_settings import MANAGER

        images = dict(get_button_dict(ButtonStyles.SQUOVAL, rect[2:]))

        images['selected'] = images['hovered']
        widget = UISurfaceImageButton(ui_scale(pygame.Rect(rect)), text, images,
                                      manager=MANAGER, container=self, object_id='@buttonstyles_squoval',
                                      tool_tip_text=tooltip)
        self.widgets.append(widget)
        return widget

    @property
    def active(self):
        return any(draft is not None for draft in (
            self.practice, self.visit, self.comfort, self.search, self.stones, self.walk, self.gathering))

    def draw(self):
        if (self.result is None and self.submenu != 'invitation'
                and not self.refusal and camp_refusal(self.invitation)):
            self.kill()
            self.owner._ww_spend_time_window = SpendTime(self.owner, self.invitation)
            return
        self.clear()
        self.actions = {}
        self.reading = None
        title = 'Spend Time'
        if self.submenu == 'invitation' and self.result is None:
            row = camp_social_invites.pending(self.invitation.actor, self.invitation.target, game)
            title = camp_social_invites.response_button(row) or 'Visit'
        self.heading((20, 12, 475, 36), f'{title} with {self.invitation.target.name}')
        if self.refusal:
            self.text((20, 58, 500, 62), self.refusal)
            self.done = self.add_button((190, 134, 160, 32), 'Close')
            self.draw_keyboard(120)
            return
        if self.result is not None:
            self.reading = self.text((20, 58, 500, 345), self.result + '\n\n'
                                     'Use Save Game to keep the outcome.')
        elif self.practice is not None:
            self.draw_practice()
        elif self.visit is not None:
            self.draw_visit()
        elif self.comfort is not None:
            self.draw_comfort()
        elif self.search is not None:
            self.draw_pool_search()
        elif self.stones is not None:
            self.draw_stones()
        elif self.walk is not None:
            self.draw_walk()
        elif self.gathering is not None:
            self.draw_gathering()
        elif self.submenu == 'chores':
            self.draw_chores()
        elif self.submenu == 'visits':
            self.add_choices({'camp_talk': 'Talk together in camp',
                              'long_visit': 'Visit their den or a quiet spot'}, 175, 62,
                             self.visit_reason, intro=((20, 58, 500, 94),
                             'Choose a conversation in camp, or ask to visit another place together. Either cat may decline.'))
        elif self.submenu == 'shared':
            self.add_choices({'outdoors': 'Outdoor activities', 'camp_activity': 'More camp activities',
                              'confidence': 'Confide in this friend', 'sibling_turns': 'Take turns with a sibling',
                              'repair': 'Talk about a disagreement'}, 158, 62, self.shared_reason, intro=(
                (20, 58, 500, 94), 'Choose an outing, a sibling activity or a recorded disagreement to discuss.'))
        elif self.submenu == 'outdoors':
            self.add_choices(camp_work.OUTDOOR_ACTIONS, 138, 62, intro=(
                (20, 55, 500, 75), 'Take a walk, look for a pool, or bring fresh prey back to camp.'))
        elif self.submenu == 'everyday':
            remaining = spend_time.quick_remaining(game, self.invitation)
            prompt = ('Share a small moment together.' if remaining is None else
                      f'Share a small moment together. You have {remaining} of 4 left this week.')
            self.add_choices(spend_time.QUICK_ACTIONS, 150, 57, self.entry_reason, intro=(
                (20, 55, 500, 75), prompt))
        elif self.submenu == 'invitation':
            row = camp_social_invites.pending(self.invitation.actor, self.invitation.target, game)
            prompt = row['words'] if row else 'That invitation has already passed.'
            choices = camp_social_invites.choices(row)
            top, step = (154, 58) if len(choices) > 5 else (175, 62)
            self.add_choices(choices, top, step, self.entry_reason, intro=(
                (20, 58, 500, 94), prompt))
        elif self.submenu == 'dates':
            self.add_choices(mate_time.options(game, self.invitation), 158, 62, self.entry_reason, intro=(
                (20, 58, 500, 94), 'Choose somewhere in your territory to spend time together. You can arrange one date each week.'))
        elif self.invitation.region:
            self.add_choices(spend_time.OUTSIDE_ACTIONS, 158, 62, self.entry_reason, intro=(
                (20, 58, 500, 94), f'You and {self.invitation.target.name} are in {self.invitation.region}. Ask to spend some time together.'))
            self.actions[self.add_button((20, 390, 500, 30), 'Everyday company')] = 'everyday'
        elif self.kit_pair():
            self.text((20, 58, 500, 94), 'Play together near the nursery with an available adult watching. Either kit can decline.')
            self.actions[self.add_button((20, 158, 500, 38), 'Play together in camp')] = 'kit_play'
        elif self.family_pair():
            self.text((20, 58, 500, 94), 'Share a short lesson by the nursery. Either family member can decline or stop.')
            self.actions[self.add_button((20, 158, 500, 38), 'Have a lesson together')] = 'family_lesson'
            if self.adoptive_pair():
                self.actions[self.add_button((20, 210, 500, 38), 'Talk about family')] = 'family_names'
        else:
            self.add_choices(spend_time.ACTIONS, 158, 62, self.entry_reason, intro=(
                (20, 58, 500, 94),
                'Choose a longer activity or spend a little time together. Either cat may decline.'))
            if self.mentor_pair():
                from .mentor_lessons import reason

                lesson = self.add_button((20, 346, 500, 30), 'Have a mentor lesson')
                self.actions[lesson] = 'mentor_lesson'
                refusal = reason(game, self.invitation.actor, self.invitation.target)
                if refusal:
                    lesson.disable()
                    lesson.set_tooltip(refusal)
            elif self.peer_pair():
                from .mentor_peers import reason

                entry = self.add_button((20, 346, 500, 30), 'Talk with a former mentor')
                self.actions[entry] = 'mentor_peer'
                refusal = reason(game, self.invitation.actor, self.invitation.target)
                if refusal:
                    entry.disable()
                    entry.set_tooltip(refusal)
            if self.adoptive_pair():
                self.actions[self.add_button((20, 390, 160, 30), 'Camp chores')] = 'chores'
                self.actions[self.add_button((190, 390, 160, 30), 'Activities')] = 'shared'
                self.actions[self.add_button((360, 390, 160, 30), 'Family words')] = 'family_names'
            else:
                self.actions[self.add_button((20, 390, 240, 30), 'Camp chores')] = 'chores'
                self.actions[self.add_button((280, 390, 240, 30), 'Shared activities')] = 'shared'
            extras = [('Everyday company', 'everyday')]
            if camp_social_invites.pending(self.invitation.actor, self.invitation.target, game):
                extras.insert(0, ('Their invitation', 'invitation'))
            if mate_time.dateable(self.invitation):
                extras.append(('Dates', 'dates'))
            width = 500 // len(extras)
            for index, (label, action) in enumerate(extras):
                self.actions[self.add_button((20 + index * width, 433, width - 6, 30), label)] = action
        if self.error and self.visit is None:
            self.text((20, 470, 500, 32), self.error, small=True)
        label = 'Close'
        if self.practice is not None:
            label = 'End hunt' if self.practice.action == 'mouse_hunt' else 'End practice'
        elif self.visit is not None:
            label = 'End visit'
        elif self.comfort is not None:
            label = 'Give them space'
        elif any(draft is not None for draft in (self.search, self.stones, self.walk, self.gathering)):
            label = 'Head back'
        elif self.submenu and self.result is None:
            label = 'Back'
        self.done = self.add_button((190, 507, 160, 32), label)
        self.draw_keyboard(491)

    def keyboard_controls(self):
        controls = {action: widget for widget, action in self.actions.items() if widget.is_enabled}
        controls['done'] = self.done
        return controls

    def draw_keyboard(self, y):
        if not game_setting_get('keybinds'):
            self.keyboard_choice = None
            return
        control = self.keyboard_controls().get(self.keyboard_choice)
        if control is not None:
            control.select()
        else:
            self.keyboard_choice = None
        if not self.error:
            text = 'Tab or arrows to move.\nEnter to choose.'
            if self.reading_scroll is not None:
                text = 'Tab or arrows. Enter.\nPgUp/PgDn to read.'
            self.text((359, y, 162, 50), text, small=True)

    def handle_key(self, event):
        if event.key == pygame.K_ESCAPE:
            self.activate_button(self.done)
            return
        controls = self.keyboard_controls()
        previous = controls.get(self.keyboard_choice)
        if event.key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
            backwards = event.key == pygame.K_UP or (
                event.key == pygame.K_TAB and getattr(event, 'mod', 0) & pygame.KMOD_SHIFT)
            order = tuple(controls)
            if previous is None:
                next_choice = order[-1 if backwards else 0]
            else:
                previous.unselect()
                next_choice = order[(order.index(self.keyboard_choice) + (-1 if backwards else 1)) % len(order)]
            self.keyboard_choice = next_choice
            controls[next_choice].select()
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and previous is not None:
            self.activate_button(previous)
        elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) and (bar := self.reading_scroll) is not None:
            direction = 1 if event.key == pygame.K_PAGEDOWN else -1
            bar.set_scroll_from_start_percentage(bar.start_percentage + direction * bar.visible_percentage)

    def add_choices(self, choices, first_y, step, availability=None, *, x=20, width=500, intro=None):
        reasons = {}
        for action in choices:
            try:
                reasons[action] = (availability(action) if availability
                                   else spend_time.reason(game, self.invitation, action))
            except ValueError as exc:
                reasons[action] = str(exc)
        shared_reason = ''
        if intro is not None:
            distinct = set(reasons.values())
            if len(distinct) == 1:
                shared_reason = distinct.pop()
            rect, prompt = intro
            self.text(rect, shared_reason or prompt)
        for index, (action, caption) in enumerate(choices.items()):
            reason = reasons[action]
            show_reason = bool(reason and not shared_reason)
            y = first_y + index * step
            choice = self.add_button((x, y, width, 30), caption, escape(reason) if show_reason else None)
            if reason:
                choice.disable()
            if show_reason:
                self.text((x, y + 31, width, 28), reason, small=True)
            self.actions[choice] = action

    def draw_chores(self):
        try:
            work = camp_work.CampWork.load(spend_time.state(game), self.invitation.stamp, self.invitation.group)
        except ValueError as exc:
            self.text((20, 58, 500, 100), str(exc))
            return
        self.add_choices(camp_work.ACTIONS, 132, 61, intro=(
            (20, 55, 500, 75), work.summary(self.invitation.stamp)))

    def draw_gathering(self):
        try:
            work = camp_work.CampWork.load(spend_time.state(game), self.invitation.stamp, self.invitation.group)
        except ValueError as exc:
            self.text((20, 58, 500, 100), str(exc))
            return
        self.text((20, 55, 500, 105),
                  f'Shared supplies - moss: {work.moss}, branches: {work.branches}\n'
                  'A den patch needs moss and a branch. Bedding only needs moss. '
                  'What should you bring back?')
        self.add_choices(camp_work.MATERIAL_ROUTES, 175, 62, lambda _: '')
        self.text((20, 300, 500, 65), 'Heading back early still uses this week’s invitation.', small=True)

    def draw_visit(self):
        text = self.error or self.visit.reply
        self.reading = self.text((20, 55, 500, 65), text)
        if self.reading_scroll is None:
            self.add_choices(self.visit.choices(), 122, 62, self.visit.reason)
        else:

            self.reading.kill()
            self.widgets.remove(self.reading)
            self.reading = self.text((20, 55, 214, 345), text)
            captions = self.visit.choices()
            if 'appreciate' in captions:
                captions['appreciate'] = 'Say you enjoy their company'
            self.add_choices(captions, 55, 67, self.visit.reason, x=250, width=270)
        self.text((20, 507, 166, 32), 'Choose twice to finish.', small=True)

    def draw_comfort(self):
        self.text((20, 55, 500, 85), camp_visit.greeting(self.invitation, resting=True))
        choices = {key: label for key, label in spend_time.SUPPORT_CHOICES.items()
                   if not self.comfort.reason(key)}
        self.add_choices(choices, 150, 62, self.comfort.reason)
        help_text = ('You can listen, sit quietly or give them space.' if self.comfort.wants_to_talk
                     else 'You can sit quietly or give them space to rest.')
        self.text((20, 300, 500, 65),
                  help_text + ' This uses your invitation for the week.', small=True)

    def draw_stones(self):
        if self.stones.stone is None:
            text = 'You settle on the dry bank together. A flat pebble and a round one lie within reach.'
            choices = camp_work.STONES
        else:
            text = ('The flat pebble feels light and even. Your companion shows you how to skim it low.'
                    if self.stones.stone == 'flat' else
                    'The round pebble feels heavier. Your companion crouches to see where it lands.')
            choices = camp_work.THROWS
        self.text((20, 58, 500, 85), text)
        self.add_choices(choices, 150, 62, lambda _: '')
        self.text((20, 300, 500, 65), 'Heading back early still uses this week’s invitation.', small=True)

    def draw_pool_search(self):
        self.text((20, 58, 500, 85),
                  'The trail winds into thick brush. Off to one side, you can hear water running over stones.')
        self.add_choices(camp_work.POOL_SEARCH_ROUTES, 150, 62, lambda _: '')
        self.text((20, 300, 500, 65), 'Heading back early still uses this week’s invitation.', small=True)

    def draw_walk(self):
        self.text((20, 58, 500, 85),
                  'Just outside camp, the path splits by a low bank of ferns. Your companion looks to you to choose.')
        self.add_choices(camp_work.WALK_ROUTES, 150, 62, lambda _: '')
        self.text((20, 300, 500, 65), 'Heading back early still uses this week’s invitation.', small=True)

    def draw_practice(self):
        practice = self.practice
        hunting = practice.action == 'mouse_hunt'
        title = 'Mouse hunt' if hunting else 'Hunting practice'
        self.text((20, 58, 500, 35), f'{title} - turn {practice.turns + 1} of {len(practice.signals)}')
        if practice.missed:
            self.text((20, 100, 500, 120),
                      'You miss your partner’s timing. You can try that turn once more.')
            retry = self.add_button((20, 235, 500, 30), 'Try again')
            self.actions[retry] = 'retry'
        else:
            cues = {
                'ready': 'Your partner crouches and gives the signal.',
                'moving': 'Your partner is still moving into position.',
                'watching': 'Your partner stays still and watches the grass. There is no signal yet.',
            }
            self.text((20, 100, 500, 120), cues[practice.signals[practice.turns]])
            wait = self.add_button((20, 235, 500, 30), 'Wait for the signal')
            pounce = self.add_button((20, 279, 500, 30), 'Pounce')
            self.actions.update({wait: 'wait', pounce: 'pounce'})
        if hunting:
            reward = 'Catch the mouse to add it to the fresh-kill pile. Ending the hunt uses this week’s invitation.'
        else:
            reward = ('Finish all three turns to gain 1 experience.'
                      if spend_time.practice_experience(self.invitation.actor)
                      else 'Your cat already has the maximum experience.')
            reward += ' Ending practice uses this week’s invitation.'
        self.text((20, 317, 500, 60), reward, small=True)

    def finish(self, action, **draft):
        self.result = spend_time.commit(game, self.invitation, action, **draft)
        self.clear_activity()

    def clear_activity(self):
        self.practice = self.visit = self.comfort = self.search = self.stones = self.walk = None
        self.gathering = None

    def end_activity(self):
        if self.practice is not None:
            self.finish(self.practice.action, practice=self.practice)
        elif self.visit is not None:
            self.finish('visit', visit=self.visit)
        elif self.search is not None:
            self.finish('explore_water', search=self.search)
        elif self.stones is not None:
            self.finish('skip_stones', stones=self.stones)
        elif self.walk is not None:
            self.finish('short_walk', walk=self.walk)
        elif self.gathering is not None:
            self.finish('gather', gathering=self.gathering)
        else:
            self.finish('comfort', comfort=self.comfort.choose('leave'))

    def act(self, action):
        if not self.invitation.current(game, self.owner.the_cat):
            raise ValueError('The cat or week changed. Reopen Spend Time.')
        if action not in camp_social_invites.ACTIONS:
            refusal = spend_time.journey_refusal(game, self.invitation)
            if refusal:
                raise ValueError(refusal)
        if action == 'visit':
            from .visit_records import open_session

            if open_session(game, self.invitation.actor, self.invitation.target):
                self.open_long_visit()
            else:
                self.submenu = 'visits'
            return
        if action == 'long_visit':
            self.open_long_visit()
            return
        if action == 'camp_activity':
            from .camp_activities_ui import ActivityWindow

            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_camp_activity_window = ActivityWindow(self.owner)
            return
        if action == 'confidence':
            from .confidence_ui import ConfidenceWindow

            refusal = self.shared_reason(action)
            if refusal:
                raise ValueError(refusal)
            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_confidence_window = ConfidenceWindow(self.owner)
            return
        if action == 'kit_play':
            from .kit_play_ui import KitPlayWindow

            if not self.kit_pair():
                raise ValueError('Choose two kits aged one to five moons.')
            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_kit_play_window = KitPlayWindow(self.owner)
            return
        if action in ('sibling_turns', 'repair'):
            refusal = self.shared_reason(action)
            if refusal:
                raise ValueError(refusal)
            if action == 'sibling_turns':
                from .sibling_turns_ui import SiblingWindow as Window
                field = '_ww_sibling_turn_window'
            else:
                from .repair_ui import RepairWindow as Window
                field = '_ww_repair_window'
            self.kill()
            self.owner._ww_spend_time_window = None
            setattr(self.owner, field, Window(self.owner))
            return
        if action == 'family_names':
            from .family_names_ui import FamilyNamesWindow

            if not self.adoptive_pair():
                raise ValueError('Choose recorded adoptive kin who can have this family conversation.')
            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_family_names_window = FamilyNamesWindow(self.owner)
            return
        if action == 'mentor_peer':
            from .mentor_peers_ui import PeerWindow

            if not self.peer_pair():
                raise ValueError('Choose a graduate and their recorded former mentor.')
            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_mentor_peer_window = PeerWindow(self.owner)
            return
        if action == 'mentor_lesson':
            from .mentor_lessons_ui import MentorWindow

            if not self.mentor_pair():
                raise ValueError('Choose the apprentice and their assigned mentor.')
            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_mentor_lesson_window = MentorWindow(self.owner)
            return
        if action == 'family_lesson':
            from .parent_lessons_ui import LessonWindow

            if not self.family_pair():
                raise ValueError('Choose a known parent and their kit.')
            self.kill()
            self.owner._ww_spend_time_window = None
            self.owner._ww_parent_lesson_window = LessonWindow(self.owner)
            return
        if action in ('chores', 'outdoors', 'shared', 'everyday', 'invitation', 'dates'):
            self.submenu = action
            return
        if self.practice is not None:
            if action == 'retry':
                self.practice = self.practice.retry()
                return
            next_turn = self.practice.take_turn(action)
            if next_turn.complete or next_turn.failed:
                self.finish(next_turn.action, practice=next_turn)
            else:
                self.practice = next_turn
            return
        if self.visit is not None:
            next_topic = self.visit.choose(action)
            if next_topic.complete:
                self.finish('visit', visit=next_topic)
            else:
                self.visit = next_topic
            return
        if self.comfort is not None:
            self.finish('comfort', comfort=self.comfort.choose(action))
            return
        if self.search is not None:
            self.finish('explore_water', search=self.search.choose(action))
            return
        if self.stones is not None:
            choice = self.stones.choose(action)
            if choice.complete:
                self.finish('skip_stones', stones=choice)
            else:
                self.stones = choice
            return
        if self.walk is not None:
            self.finish('short_walk', walk=self.walk.choose(action))
            return
        if self.gathering is not None:
            self.finish('gather', gathering=self.gathering, material_route=action)
            return
        if action in ('practice', 'mouse_hunt'):
            self.practice = spend_time.begin_hunt(game, self.invitation, action)
            if self.practice is not None:
                return
        elif action == 'camp_talk':
            self.visit = spend_time.begin_visit(game, self.invitation)
            if self.visit is not None:
                return
            self.finish('visit')
            return
        elif action == 'comfort':
            self.comfort = spend_time.begin_comfort(game, self.invitation)
            if self.comfort is not None:
                return
        elif action == 'explore_water':
            self.search = spend_time.begin_pool_search(game, self.invitation)
            if self.search is not None:
                return
        elif action == 'skip_stones':
            self.stones = spend_time.begin_stones(game, self.invitation)
            if self.stones is not None:
                return
        elif action == 'short_walk':
            self.walk = spend_time.begin_walk(game, self.invitation)
            if self.walk is not None:
                return
        elif action == 'gather':
            self.gathering = spend_time.begin_gathering(game, self.invitation)
            if self.gathering is not None:
                return
        self.result = spend_time.commit(game, self.invitation, action)
        if action in camp_social_invites.ACTIONS:
            mark_request(self.owner, None)

    def dismiss(self):
        if self.active:
            try:
                self.end_activity()
            except ValueError as exc:
                self.error = str(exc)
                self.clear_activity()
            self.draw()
            return
        self.kill()

    def activate_button(self, element):
        if element is self.done:
            self.keyboard_choice = None
            if self.active:
                self.dismiss()
            elif self.submenu and self.result is None:
                self.submenu = 'shared' if self.submenu == 'outdoors' else None
                self.error = ''
                self.draw()
            else:
                self.kill()
            return True
        if element is self.back_button:
            self.dismiss()
            return True
        if element in self.actions and element.is_enabled and self.result is None:
            self.keyboard_choice = None
            self.error = ''
            try:
                self.act(self.actions[element])
            except ValueError as exc:
                self.error = str(exc)
            if self.alive():
                self.draw()
            return True
        return False

    def process_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and self.activate_button(event.ui_element):
            return True
        return super().process_event(event)

    def family_pair(self):
        from .parent_lessons import roles

        return roles(self.invitation.actor, self.invitation.target)

    def mentor_pair(self):
        from .mentor_lessons import roles

        return roles(self.invitation.actor, self.invitation.target)

    def peer_pair(self):
        from .mentor_peers import roles

        return roles(self.invitation.actor, self.invitation.target)

    def adoptive_pair(self):
        from .family_names import roles, child_pair

        one, two = self.invitation.actor, self.invitation.target
        pair = roles(game, one, two)
        return pair if pair and (min(one.moons, two.moons) >= 6 or child_pair(game, *pair)) else None

    def kit_pair(self):
        from wilder_worlds_core.services import rank
        return all(1 <= cat.moons < 6 and rank(cat) == "kitten"
                   for cat in (self.invitation.actor, self.invitation.target))

    def shared_reason(self, action):
        one, two = self.invitation.actor, self.invitation.target
        if action == 'confidence':
            from .confidence_ui import access_reason
            return access_reason(game, one, two)
        if action in ('outdoors', 'camp_activity'):
            return ''
        if action == 'sibling_turns':
            from . import sibling_turns as host
            if host.pending(game, one, two):
                return ''
            reasons = [host.reason(game, one, two, place) for place in host.PLACES]
            return '' if '' in reasons else reasons[0]
        from . import repair as host
        return '' if host.pending(game, one, two) else host.reason(game, one, two)

    def entry_reason(self, action):
        if action == 'visit':
            return self.visit_reason('long_visit')
        return spend_time.reason(game, self.invitation, action)

    def visit_reason(self, action):
        if action == 'long_visit':
            from .visit_records import open_session
            if open_session(game, self.invitation.actor, self.invitation.target):
                return ''
        return spend_time.reason(game, self.invitation, 'visit')

    def open_long_visit(self):
        from .visits_ui import VisitWindow

        refusal = self.visit_reason('long_visit')
        if refusal:
            raise ValueError(refusal)
        self.kill()
        self.owner._ww_spend_time_window = None
        self.owner._ww_visit_window = VisitWindow(self.owner)


def close(screen):
    for name in ('_ww_spend_time_window', '_ww_parent_lesson_window', '_ww_mentor_lesson_window', '_ww_mentor_peer_window', '_ww_family_names_window', '_ww_family_names_button', '_ww_sibling_turn_window', '_ww_repair_window', '_ww_kit_play_window', '_ww_camp_activity_window', '_ww_confidence_window', '_ww_visit_window', '_ww_spend_time_button'):
        widget = getattr(screen, name, None)
        if widget is not None:
            if widget.alive():
                widget.kill()
            setattr(screen, name, None)


def mark_request(screen, action):
    """Use the same alert as unread Events, anchored to the visible profile control."""
    from scripts.game_structure import image_cache
    from scripts.game_structure.screen_settings import MANAGER

    elements = screen.profile_elements
    mark = elements.get('ww_request_mark')
    if action == 'Talk':
        button = elements.get('compact_talk_menu') or elements.get('talk')
    else:
        button = elements.get('ww_spend') if action == 'Spend Time' else None
    if button is None or not button.alive() or not button.visible:
        if mark is not None:
            elements.pop('ww_request_mark').kill()
        return
    if mark is None or not mark.alive():
        rect = ui_scale(pygame.Rect(0, 0, 4, 18))
        image = image_cache.load_image('resources/images/alert_mark.png')
        mark = pygame_gui.elements.UIImage(rect, pygame.transform.scale(image, rect.size), manager=MANAGER)
        elements['ww_request_mark'] = mark
    mark.request_action = action
    pos = (button.rect.centerx - mark.rect.width // 2, button.rect.top - mark.rect.height - 2)
    if mark.rect.topleft != pos:
        mark.set_position(pos)


def add_entry(screen):
    if getattr(game, '_echoes_profile_context', None) is not None:
        from .family_names import reason, roles

        target = getattr(screen, 'the_cat', None)
        player = game.clan.your_cat
        if (screen.open_tab == 'relations' and target is not None
                and min(player.moons, target.moons) >= 6 and roles(game, player, target)):
            entry = button((425, 558, 140, 32), 'Family words')
            screen._ww_family_names_button = entry
            refusal = reason(game, player, target)
            if refusal:
                entry.disable()
                entry.set_tooltip(refusal)
        return
    clan = game.clan
    target = screen.the_cat
    from wilder_worlds_core.outsider_regions import same_region

    if (clan is not None and target is not None
            and target is not clan.your_cat and (member(target, current_group(clan.your_cat, clan))
                                                    or same_region(clan.your_cat, target))
            and getattr(game, '_echoes_profile_context', None) is None):
        tip = 'Press S to open Spend Time.' if game_setting_get('keybinds') else None
        entry = screen.profile_elements.get('ww_spend')
        if entry is None or not entry.alive():
            entry = button((465, 106, 122, 32), 'Spend Time', tooltip=tip)
            screen.profile_elements['ww_spend'] = entry
        screen._ww_spend_time_button = entry
        action = None
        # Looking at a profile must not create relationships or use a turn.
        try:
            invitation = spend_time.Invitation(clan, clan.your_cat, target, spend_time.calendar(game))
            # A later assignment can block an outing while both cats are still here.
            action = camp_social_invites.response_button(camp_social_invites.pending(clan.your_cat, target, game))
            blocked = '' if action == 'Spend Time' else camp_refusal(invitation)
            if not blocked and not invitation.region and (not target.in_camp or not clan.your_cat.in_camp):
                blocked = "Spend Time is available when both cats are back at camp."
            if action == 'Spend Time':
                tip = "Choose Spend Time to answer this cat’s invitation."
        except ValueError as error:
            blocked = str(error)
        if blocked:
            entry.disable()
        else:
            entry.enable()
        entry.set_tooltip(blocked or tip or "")
        mark_request(screen, action)


def open_request(screen, action):
    row = camp_social_invites.pending(game.clan.your_cat, screen.the_cat, game)
    if camp_social_invites.response_button(row) != action:
        mark_request(screen, None)
        return False
    invitation = spend_time.Invitation.open(game, screen.the_cat)
    screen._ww_spend_time_window = SpendTime(screen, invitation, submenu='invitation')
    return True


def open_shortcut(event):
    if (event.type != pygame.KEYDOWN or event.key != pygame.K_s or not game_setting_get('keybinds')
            or getattr(event, 'mod', 0) & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)
            or switch_get_value(Switch.window_open)):
        return False
    from scripts.game_structure.screen_settings import MANAGER

    return not any(isinstance(widget, GameWindow) and widget.visible
                   for widget in MANAGER.get_sprite_group().sprites())


def install(owner):
    native_toggle = owner.toggle_relations_tab
    native_close = owner.close_current_tab
    native_build = owner.build_profile
    native_handle = owner.handle_event
    native_prepare = owner.display_change_prepare_rebuild
    native_rebuild = owner.display_change_rebuild

    @wraps(native_toggle)
    def toggle(screen):
        result = native_toggle(screen)
        add_entry(screen)
        return result

    @wraps(native_close)
    def close_tab(screen):
        entry = getattr(screen, '_ww_spend_time_button', None)
        screen._ww_spend_time_button = None
        close(screen)
        screen._ww_spend_time_button = entry
        return native_close(screen)

    @wraps(native_build)
    def build(screen):
        close(screen)
        result = native_build(screen)
        add_entry(screen)
        return result

    @wraps(native_handle)
    def handle(screen, event):
        for field in ('_ww_parent_lesson_window', '_ww_mentor_lesson_window', '_ww_mentor_peer_window', '_ww_family_names_window', '_ww_sibling_turn_window', '_ww_repair_window', '_ww_kit_play_window', '_ww_camp_activity_window', '_ww_confidence_window', '_ww_visit_window'):
            lesson = getattr(screen, field, None)
            if lesson is not None and lesson.alive():
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    lesson.kill()
                return None
        family_entry = getattr(screen, '_ww_family_names_button', None)
        if (family_entry is not None and family_entry.is_enabled and family_entry.visible
                and event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is family_entry):
            from .family_names_ui import FamilyNamesWindow

            screen._ww_family_names_window = FamilyNamesWindow(screen)
            return None
        window = getattr(screen, '_ww_spend_time_window', None)
        if window is not None and window.alive():
            if event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
                window.handle_key(event)
            return None
        mark = screen.profile_elements.get('ww_request_mark')
        talk = screen.profile_elements.get('talk')
        if (mark is not None and mark.request_action == 'Talk' and talk is not None and talk.visible
                and event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is talk):
            return open_request(screen, 'Talk')
        entry = getattr(screen, '_ww_spend_time_button', None)
        if (entry is not None and entry.is_enabled and entry.visible
                and ((event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is entry)
                     or open_shortcut(event))):
            try:
                add_entry(screen)
                if not entry.is_enabled:
                    return None
                invitation = spend_time.Invitation.open(game, screen.the_cat)
            except ValueError:

                return None
            row = camp_social_invites.pending(invitation.actor, invitation.target, game)
            menu = 'invitation' if camp_social_invites.response_button(row) == 'Spend Time' else None
            screen._ww_spend_time_window = SpendTime(screen, invitation, submenu=menu)
            return None
        return native_handle(screen, event)

    def prepare(screen, state):
        native_prepare(screen, state)
        window = getattr(screen, '_ww_spend_time_window', None)
        if window is not None and window.alive():
            position = reading_position(window.reading) if window.reading is not None else None
            state['ww_spend_time'] = (window.invitation, window.result, window.practice,
                                      window.visit, window.comfort, window.search, window.stones,
                                      window.walk, window.gathering, window.submenu, window.error,
                                      window.keyboard_choice, position)

    def rebuild(screen, state):
        native_rebuild(screen, state)
        saved = state.get('ww_spend_time')
        if saved is not None:
            (invitation, result, practice, visit, comfort, search, stones, walk, gathering,
             submenu, error, keyboard_choice, position) = saved
            if invitation.current(game, screen.the_cat):
                if getattr(screen, '_ww_spend_time_button', None) is not None:
                    window = SpendTime(screen, invitation, result=result, practice=practice, visit=visit,
                                       submenu=submenu, comfort=comfort, search=search, stones=stones,
                                       walk=walk, gathering=gathering, error=error,
                                       keyboard_choice=keyboard_choice)
                    screen._ww_spend_time_window = window
                    if position is not None and window.reading is not None:
                        restore_reading_position(window.reading, position)

    owner.toggle_relations_tab = toggle
    owner.close_current_tab = close_tab
    owner.build_profile = build
    owner.handle_event = handle
    owner.display_change_prepare_rebuild = prepare
    owner.display_change_rebuild = rebuild
