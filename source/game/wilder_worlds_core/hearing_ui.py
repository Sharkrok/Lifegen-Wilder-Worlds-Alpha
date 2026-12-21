from copy import deepcopy
from html import escape
import random
import pygame, pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.settings import game_setting_get
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.save_button import UISaveButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from . import hearings, hearing_evidence, claim_corrections, case_conversations, hearing_jurisdiction, hearing_view, native_hearings

def _button(container, rect, label, *, style=ButtonStyles.SQUOVAL, tooltip=None, keyboard=False):
    images = get_button_dict(style, rect[2:])
    if keyboard:
        images = dict(images, selected=images['hovered'])
    return UISurfaceImageButton(ui_scale(pygame.Rect(rect)), label, images, object_id=f'@buttonstyles_{style.value}', manager=MANAGER, container=container, tool_tip_text=tooltip)

def attach(screen):
    screen._ww_hearing_entry = _button(None, (550, 25, 150, 30), 'Hearings', tooltip='Review public cases, share testimony, and see council decisions.')

def exile_group(game):
    row = hearing_view.own_exile_case(game)
    return hearing_jurisdiction.case_group(row) if row is not None else None

def handle_exile_visit(screen, event, game):
    if exile_group(game) is None:
        return False
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.screens.enums import GameScreen
    if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is screen.back_button or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds')):
        screen.change_screen(GameScreen.CAMP)
    return True

def open_window(screen, game, identifier=None, *, on_close=None):
    worker = getattr(screen, 'events_thread', None)
    if worker is not None and worker.is_alive():
        return
    current = getattr(screen, '_ww_hearing_window', None)
    if current is not None:
        current.kill()
    screen._ww_hearing_window = HearingWindow(screen, game, identifier, on_close=on_close)
    return screen._ww_hearing_window

def handle(screen, event, game):
    window = getattr(screen, '_ww_hearing_window', None)
    if window is not None and window.alive():
        return True
    entry = getattr(screen, '_ww_hearing_entry', None)
    if entry is None or not entry.visible or (not entry.is_enabled):
        return False
    clicked = event.type == pygame_gui.UI_BUTTON_PRESSED and event.ui_element is entry
    activated = event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and game_setting_get('keybinds') and entry.is_focused
    if not (clicked or activated):
        return False
    if not getattr(game, '_gathering_island_scene', None):
        open_window(screen, game)
    return True

def close(screen):
    entry = getattr(screen, '_ww_hearing_entry', None)
    if entry is not None:
        screen._ww_hearing_entry = None
        entry.kill()
    current = getattr(screen, '_ww_hearing_window', None)
    if current is not None:
        current.kill()

def capture_display(screen, game):
    window = getattr(screen, '_ww_hearing_window', None)
    worker = getattr(screen, 'events_thread', None)
    if window is None or not window.alive() or window.clan is not game.clan or (window.actor is not game.clan.your_cat) or (window.tick != hearings._tick(game)) or (window.group != hearing_jurisdiction.current_group(window.actor, game.clan)) or (worker is not None and worker.is_alive()):
        return None
    scroll = {}
    for index, widget in enumerate(window.widgets):
        bar = getattr(widget, 'scroll_bar', None)
        if bar is not None:
            scroll[index] = (widget.html_text, bar.start_percentage)
    return dict(clan=window.clan, actor=window.actor, tick=window.tick, group=window.group, identifier=window.identifier, mode=window.mode, page=window.page, pages_by_view=window.pages_by_view.copy(), source=deepcopy(window.source), request=getattr(window, 'request', None), reply=getattr(window, 'reply', ''), confirmation=window.confirmation, notice=window.notice, scroll=scroll, on_close=window._on_close, focus=window.controls.get(window.keyboard_control))

def restore_display(screen, game, state):
    if state is None or state['clan'] is not game.clan or state['actor'] is not game.clan.your_cat or (state['tick'] != hearings._tick(game)) or (state['group'] != hearing_jurisdiction.current_group(state['actor'], game.clan)):
        return
    worker = getattr(screen, 'events_thread', None)
    if worker is not None and worker.is_alive():
        return
    screen._ww_hearing_window = HearingWindow(screen, game, state['identifier'], on_close=state['on_close'], display_state=state)

class HearingWindow(GameWindow):

    def __init__(self, host, game, identifier=None, *, on_close=None, display_state=None):
        self.host = host
        self.game = game
        self.clan = game.clan
        self.tick = hearings._tick(game)
        self.actor = self.clan.your_cat
        self.group = hearing_jurisdiction.current_group(self.actor, self.clan)
        self.identifier = identifier
        self.mode = 'case' if identifier else 'list'
        self.page = 0
        self.pages_by_view = {'list': 0, 'sources': 0, 'listeners': 0}
        self.widgets = []
        self.controls = {}
        self.source = None
        self.request = None
        self.reply = ''
        self.confirmation = None
        self.notice = ''
        self.keyboard_control = None
        self._on_close = on_close
        if display_state is not None:
            self.mode = display_state['mode']
            self.page = display_state['page']
            self.pages_by_view = display_state['pages_by_view']
            self.source = display_state['source']
            self.request = display_state.get('request')
            self.reply = display_state.get('reply', '')
            self.confirmation = display_state['confirmation']
            self.notice = display_state['notice']
        super().__init__(ui_scale(pygame.Rect(55, 65, 690, 565)))
        self.draw()
        if display_state is not None:
            for index, widget in enumerate(self.widgets):
                saved = display_state['scroll'].get(index)
                bar = getattr(widget, 'scroll_bar', None)
                if saved is not None and bar is not None and (widget.html_text == saved[0]):
                    bar.set_scroll_from_start_percentage(saved[1])
            if game_setting_get('keybinds'):
                self.restore_control(display_state.get('focus'))

    def text(self, rect, text, *, style='#text_box_30_horizleft', bold=False, people=None):
        html = escape(str(text)).replace('\n', '<br>')
        widget = UITextBoxTweaked(f'<b>{html}</b>' if bold else html, ui_scale(pygame.Rect(rect)), object_id=style, manager=MANAGER, container=self)
        if people is not None:
            from .name_cards import set_context
            set_context(widget, people)
        self.widgets.append(widget)
        return widget

    def button(self, rect, label, action, arg=None, **appearance):
        widget = _button(self, rect, label, keyboard=True, **appearance)
        self.widgets.append(widget)
        self.controls[widget] = (action, arg)
        return widget

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.controls = ([], {})
        self.keyboard_control = None
        self.pages = 1
        self.text((35, 12, 620, 38), 'Leadership challenge' if self.mode in ('leadership', 'challenge_preview', 'challenge_record') else 'Leader investigation' if self.mode.startswith('possession_') else 'Clan hearings', style='#text_box_30_horizcenter', bold=True)
        self.button((20, 510, 120, 30), 'Cases', 'list')
        self.save_control = getattr(self.host, 'save_button', None)
        if self.save_control is None:
            self.save_control = UISaveButton((150, 510), container=self)
            self.save_control.update_state()
            self.widgets.append(self.save_control)
            self.controls[self.save_control.unsaved_state] = ('save', None)
            save = self.save_control.unsaved_state
            save._selected_image = save.hovered_image
        else:
            self.button((150, 510, 120, 30), 'Save', 'save')
        if self.group is not None and self.mode not in ('sources', 'preview', 'confirm'):
            self.button((290, 510, 245, 30), 'Leadership', 'leadership')
        self.button((550, 510, 120, 30), 'Close', 'close')
        try:
            self.draw_view()
            from expansions.echoes_and_embers.possession_ui import entry as possession_entry
            possession_entry(self)
        except ValueError as error:
            self.text((20, 60, 650, 355), str(error))
        if self.notice:
            self.text((20, 459, 650, 43), self.notice)

    def draw_view(self):
        from expansions.echoes_and_embers import possession_ui
        if self.mode in possession_ui.MODES:
            possession_ui.draw(self)
            return
        from . import leadership_challenge_ui as challenge_ui
        if self.mode in challenge_ui.MODES:
            challenge_ui.draw(self)
            return
        from scripts.cat.cats import Cat
        from scripts.events_module.text_adjust import shorten_text_to_fit
        cat = Cat.all_cats.get(self.identifier)
        if self.mode == 'list':
            rows = hearing_view.cases(Cat, self.game)
            self.text((20, 53, 650, 62), 'Choose a case to read the testimony. The hearing starts when you choose Hold council review.' if rows else 'There are no cases for the council to hear.')
            for index, case in enumerate(self.page_rows(rows, 5)):
                name = str(case.name)
                label = shorten_text_to_fit(name, 580, 16, font_type='clangen')
                self.button((35, 122 + index * 52, 620, 30), label, 'case', str(case.ID), tooltip=escape(name) if label != name else None)
        elif not hearing_view.visible(cat, self.game):
            self.text((20, 60, 650, 300), 'This cat is no longer available. Return to Cases.')
        elif self.mode == 'case':
            scope = self.group
            if cat is self.actor and (scope is None or not hearings.public_crimes(cat, group=scope)):
                scope = None
            summary = hearing_view.summary(cat, self.clan.age, group=scope, fetch_cat=Cat.fetch_cat)
            actions = hearing_view.actions(cat, self.game)
            self.text((20, 55, 650, 255), str(cat.name) + '\n\n' + summary)
            labels = {'prepare': 'Hold council review', 'testimony': 'Your testimony', **hearing_view.LABELS}
            for index, action in enumerate(actions):
                self.button((25 + index % 2 * 325, 320 + index // 2 * 42, 315, 30), labels[action], 'action', action)
            index = len(actions)
            if next(case_conversations.listeners(cat, Cat, self.game, in_hearings=True), None):
                self.button((25 + index % 2 * 325, 320 + index // 2 * 42, 315, 30), 'Talk before the vote', 'listeners')
                index += 1
            if next(claim_corrections.hearing_rows(cat, Cat, self.game), None):
                x = 350 if index % 2 else 187
                y = 320 + index // 2 * 42
                self.button((x, y, 315, 30), 'Your earlier claims', 'claims')
        elif self.mode == 'listeners':
            rows = list(case_conversations.listeners(cat, Cat, self.game, in_hearings=True))
            self.text((25, 57, 630, 70), 'Who do you want to speak to? This stays between you. You can talk to one cat this week.' if rows else 'There’s no one here you can ask right now.')
            for index, (ticket, name, text) in enumerate(self.page_rows(rows, 5)):
                label = shorten_text_to_fit(name, 218, 16, font_type='clangen')
                self.button((25, 134 + index * 55, 244, 32), label, 'approach', ticket, tooltip=escape(name) if label != name else None)
                self.text((276, 128 + index * 55, 388, 54), text, people=case_conversations.participants(ticket, Cat))
            self.button((455, 415, 202, 32), 'Back to case', 'case', self.identifier)
        elif self.mode == 'request':
            people = case_conversations.participants(self.request, Cat)
            self.text((25, 55, 635, 82), case_conversations.prompt(self.request, Cat), people=people)
            for index, (stance, label, words) in enumerate(case_conversations.options(self.request, Cat)):
                self.button((25, 153 + index * 70, 193, 32), label, 'speak', stance)
                self.text((225, 135 + index * 70, 440, 69), f'“{words}”', people=people)
            self.button((205, 420, 280, 30), 'Choose another cat', 'listeners')
        elif self.mode == 'answer':
            from .feature_ui import portrait
            people = case_conversations.participants(self.request, Cat)
            for companion, x in zip(people[:2], (153, 377)):
                self.widgets.append(portrait(self, companion, x, 52, 137))
            self.text((36, 205, 612, 185), self.reply, people=people)
            self.button((190, 405, 310, 32), 'Back to case', 'case', self.identifier)
        elif self.mode == 'claims':
            rows = list(claim_corrections.hearing_rows(cat, Cat, self.game))
            if not rows:
                self.text((20, 62, 650, 110), 'You have no earlier claims here.')
            choices = []
            self.page = 0
            for victim, row, known in self.page_rows(rows, 1) if len(rows) > 1 else rows:
                details = claim_corrections.description(row, Cat)
                choices = list(claim_corrections.choices(victim, row, Cat, self.game, known))
                if choices:
                    key, label, reason = choices[0]
                    details += '\n\n' + reason
                    self.button((25, 356, 315, 32), label, 'correct', key)
                elif row['last'] == self.tick and (not row['claim'].get('corrections')):
                    details += '\n\nYou’ve already followed a lead this week.'
                self.text((25, 65, 630, 270), f'Your notes on {victim.name}’s death\n\n{details}\n\nThis stays between you and the cats who heard you. It won’t change the council’s evidence.')
            self.button((350 if choices else 187, 356, 315, 32), 'Back to case', 'case', self.identifier)
        elif self.mode == 'sources':
            rows = hearing_evidence.sources(self.actor, cat, self.clan.age, group=self.group)
            self.text((20, 53, 650, 68), 'Pick a memory to read in private. Choose Share with council when you’re ready to tell them.' if rows else 'You have no memories to share about this case.')
            for index, row in enumerate(self.page_rows(rows, 4)):
                excerpt = next((line.strip() for line in row['text'].splitlines() if line.strip()))
                label = shorten_text_to_fit(f"Moon {row['moon']} - {excerpt}", 580, 16, font_type='clangen')
                self.button((35, 130 + index * 56, 620, 30), label, 'preview', row)
            self.button((280, 510, 130, 30), 'Back to case', 'case', self.identifier)
        elif self.mode == 'preview':
            self.text((20, 55, 650, 260), 'Your account - moon ' + str(self.source['moon']) + '\n\n' + self.source['text'])
            self.text((20, 324, 650, 70), 'This is private until you share it. Then the full story becomes public. They’ll decide separately whether it was self-defence.')
            self.button((25, 403, 315, 30), 'Share with council', 'share', self.source['key'])
            self.button((350, 403, 315, 30), 'Keep private / Back', 'action', 'testimony')
        elif self.mode == 'confirm':
            self.text((20, 55, 650, 330), hearing_view.LABELS[self.confirmation] + '\n\n' + hearing_view.CONSEQUENCES[self.confirmation] + '\n\nConfirm this decision?')
            self.button((25, 403, 315, 30), 'Confirm decision', 'decide', self.confirmation)
            self.button((350, 403, 315, 30), 'Back to case', 'case', self.identifier)

    def page_rows(self, rows, size):
        self.pages = max(1, (len(rows) + size - 1) // size)
        self.page = min(self.pages_by_view[self.mode], self.pages - 1)
        self.pages_by_view[self.mode] = self.page
        previous = self.button((258, 415, 34, 34), Icon.ARROW_LEFT, 'page', -1, style=ButtonStyles.ICON, tooltip='Previous page')
        following = self.button((398, 415, 34, 34), Icon.ARROW_RIGHT, 'page', 1, style=ButtonStyles.ICON, tooltip='Next page')
        if self.page == 0:
            previous.disable()
        if self.page + 1 == self.pages:
            following.disable()
        self.text((302, 419, 86, 35), f'{self.page + 1} / {self.pages}', style='#text_box_30_horizcenter')
        return rows[self.page * size:(self.page + 1) * size]

    def changed(self):
        self.save_control.reset_save()
        for name in ('update_display_events_lists', 'update_events_display'):
            callback = getattr(self.host, name, None)
            if callback:
                callback()

    def act(self, action, arg):
        from scripts.cat.cats import Cat
        from scripts.event_class import Single_Event
        if action == 'close':
            self.kill()
            return
        if action == 'page' and (not 0 <= self.page + arg < self.pages):
            return
        worker = getattr(self.host, 'events_thread', None)
        if worker is not None and worker.is_alive():
            raise ValueError('Wait for the current turn to finish.')
        if self.game.clan is not self.clan or self.clan.your_cat is not self.actor or hearings._tick(self.game) != self.tick or (hearing_jurisdiction.current_group(self.actor, self.clan) != self.group):
            self.kill()
            raise ValueError('This hearing window belongs to an earlier Clan state. Reopen Hearings.')
        from .leadership_challenge_ui import act as challenge_act
        if challenge_act(self, action, arg):
            return
        from expansions.echoes_and_embers.possession_ui import act as possession_act
        if possession_act(self, action, arg):
            return
        if action == 'save':
            self.save_control.reset_save()
            self.save_control.save_game(self.host)
            from scripts.game_structure.game.switches import Switch, switch_get_value
            self.notice = 'Saved.' if switch_get_value(Switch.saved_clan) else 'The save did not complete.'
            self.draw()
            return
        if action == 'list':
            self.mode = 'list'
            self.notice = ''
        elif action == 'page':
            self.pages_by_view[self.mode] = self.page + arg
        elif action == 'case':
            if not hearing_view.visible(Cat.all_cats.get(arg), self.game):
                raise ValueError('This case is unavailable.')
            if self.identifier != arg:
                self.pages_by_view['sources'] = 0
            self.identifier = arg
            self.mode = 'case'
            self.request = None
            self.notice = ''
        elif action in ('listeners', 'approach', 'speak'):
            cat = Cat.all_cats.get(self.identifier)
            if action == 'listeners' and self.mode in ('case', 'request'):
                if self.mode == 'case':
                    self.pages_by_view['listeners'] = 0
                self.mode = 'listeners'
                self.request = None
            elif action == 'approach' and self.mode == 'listeners' and any((key == arg for key, _, _ in case_conversations.listeners(cat, Cat, self.game, in_hearings=True))):
                self.request = arg
                self.mode = 'request'
            elif action == 'speak' and self.mode == 'request':
                self.reply = case_conversations.speak(cat, self.request, arg, Cat, self.game, in_hearings=True)
                self.mode = 'answer'
                self.changed()
            else:
                raise ValueError('Choose a Clanmate who’s still here.')
            self.notice = ''
        elif action in ('claims', 'correct'):
            from . import clan_cases
            cat = Cat.all_cats.get(self.identifier)
            if not hearing_view.visible(cat, self.game):
                raise ValueError('This case is unavailable.')
            rows = list(claim_corrections.hearing_rows(cat, Cat, self.game))
            if action == 'claims' and self.mode == 'case' and rows:
                self.pages_by_view['claims'] = 0
                self.mode = 'claims'
                self.notice = ''
            elif action == 'correct' and self.mode == 'claims' and (0 <= self.page < len(rows)) and (arg == ('correct', rows[self.page][0].ID)):
                victim, row, _ = rows[self.page]
                clan_cases.act(victim, row, arg, Cat, self.game)
                self.changed()
                self.notice = ''
            else:
                raise ValueError('Open your earlier claims again.')
        elif action == 'preview':
            self.source = arg
            self.mode = 'preview'
            self.notice = ''
        elif action == 'action':
            cat = Cat.all_cats.get(self.identifier)
            if cat is None or arg not in hearing_view.actions(cat, self.game):
                raise ValueError('This hearing action is unavailable.')
            if arg == 'testimony':
                self.mode = 'sources'
                self.notice = ''
            elif arg == 'prepare':
                hearings.prepare(Cat, self.game, self.identifier, expected_clan=self.clan, expected_tick=self.tick, event_factory=Single_Event)
                self.changed()
                self.mode = 'case'
                self.notice = 'The council has voted. You still have the final say.'
            else:
                self.mode = 'confirm'
                self.confirmation = arg
                self.notice = ''
        elif action == 'share':
            if self.mode != 'preview' or not self.source or self.source['key'] != arg:
                raise ValueError('Preview this account before sharing it.')
            cat = Cat.all_cats.get(self.identifier)
            if not hearing_view.visible(cat, self.game):
                raise ValueError('This case is unavailable.')
            current = [s for s in hearing_evidence.sources(self.actor, cat, self.clan.age, group=self.group) if s['key'] == arg]
            if current != [self.source]:
                raise ValueError('The account changed. Preview it again before sharing.')
            hearing_evidence.disclose(Cat, self.game, self.identifier, arg, expected_clan=self.clan, expected_tick=self.tick, event_factory=Single_Event)
            self.changed()
            self.mode = 'case'
            self.notice = 'The council has heard your story. It’s now part of the public record.'
        elif action == 'decide':
            if self.mode != 'confirm' or self.confirmation != arg:
                raise ValueError('Review this decision before confirming it.')
            native_hearings.decide(Cat, self.game, self.identifier, arg, expected_clan=self.clan, expected_tick=self.tick, event_factory=Single_Event, rng=random)
            self.group = hearing_jurisdiction.current_group(self.actor, self.clan)
            self.changed()
            self.mode = 'case'
            self.notice = 'The decision has been recorded.'
        self.draw()

    def select_control(self, widget):
        if self.keyboard_control is not None:
            self.keyboard_control.unselect()
        self.keyboard_control = widget
        widget.select()
        MANAGER.set_focus_set(widget)

    def restore_control(self, action):
        for widget, route in self.controls.items():
            if route == action and widget.is_enabled and widget.visible:
                self.select_control(widget)
                break

    def move_focus(self, backwards):
        buttons = sorted((widget for widget in self.controls if widget.is_enabled and widget.visible), key=lambda widget: (widget.get_abs_rect().top, widget.get_abs_rect().left))
        if self.keyboard_control in buttons:
            index = buttons.index(self.keyboard_control) + (-1 if backwards else 1)
        else:
            index = -1 if backwards else 0
        if buttons:
            self.select_control(buttons[index % len(buttons)])

    def process_event(self, event):
        control = None
        keyboard = event.type == pygame.KEYDOWN and game_setting_get('keybinds')
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if keyboard:
                self.kill()
            return True
        if keyboard and (not event.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)):
            if event.key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
                self.move_focus(event.key == pygame.K_UP or (event.key == pygame.K_TAB and bool(event.mod & pygame.KMOD_SHIFT)))
                return True
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                widget = self.keyboard_control
                if widget is not None and widget.is_enabled and widget.visible and widget.is_focused:
                    control = self.controls[widget]
                else:
                    return True
            elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                direction = -1 if event.key == pygame.K_PAGEUP else 1
                if self.mode in ('list', 'sources', 'leadership', 'possession_list') or self.mode in ('claims', 'listeners'):
                    control = ('page', direction)
                else:
                    bar = next((widget.scroll_bar for widget in self.widgets if getattr(widget, 'scroll_bar', None) is not None), None)
                    if bar is not None and bar.visible:
                        bar.set_scroll_from_start_percentage(bar.start_percentage + direction * bar.visible_percentage)
                    return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            element = event.ui_element
            if element in self.controls and element.is_enabled:
                control = self.controls[element]
        if control is None:
            return super().process_event(event)
        from integration.quarter_moon.acute_boundary import world_lock
        view = (self.mode, self.identifier)
        focus = self.controls.get(self.keyboard_control) if keyboard else None
        try:
            with world_lock(self.game):
                self.act(*control)
        except ValueError as exc:
            if self.alive():
                self.notice = str(exc)
                self.draw()
        if focus is not None and self.alive() and ((self.mode, self.identifier) == view):
            self.restore_control(focus)
        return True

    def kill(self):
        callback, self._on_close = (self._on_close, None)
        was_open = getattr(self.host, '_ww_hearing_window', None) is self
        if was_open:
            self.host._ww_hearing_window = None
        super().kill()
        if callback is not None:
            callback()
        elif was_open and game_setting_get('keybinds'):
            entry = getattr(self.host, '_ww_hearing_entry', None)
            if entry is not None and entry.alive() and entry.visible and entry.is_enabled:
                entry.ui_manager.set_focus_set(entry)
