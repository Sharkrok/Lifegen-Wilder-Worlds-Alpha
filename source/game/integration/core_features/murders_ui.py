
from html import escape
import logging
import pygame
import pygame_gui
from scripts.game_structure import game
from scripts.cat.cats import Cat
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.icon import Icon
from wilder_worlds_core.hearing_jurisdiction import current_group
from .family_ui import button
from . import journal_ui
from .murders import cases, visible, killer_living
from .modal import restore_focus, resume_parents, suspend_parents


def open_ledger(owner, *, resume=None):
    if getattr(owner, '_ww_murders', None) is None:
        try:
            owner._ww_murders = MurderWindow(owner, resume=resume)
        except Exception:
            logging.getLogger(__name__).exception('The murder ledger could not be opened')
            owner._ww_murders = MurderLoadError(owner)


def close(owner):
    window = getattr(owner, '_ww_murders', None)
    if window is not None:
        window.kill()


class MurderWindow(GameWindow):
    per_page = 2
    def __init__(self, owner, *, resume=None):
        self.owner = owner
        histories = {}
        self.history_unavailable = False
        for cat in tuple(Cat.all_cats.values()):
            try:
                history = cat.history
                if history is not None:
                    histories[cat.ID] = history.murder
            except Exception:
                self.history_unavailable = True
                logging.getLogger(__name__).exception('A murder-ledger history could not be read')
        actor = game.clan.your_cat
        self.records = cases(histories, group=current_group(actor, game.clan))
        self.viewer = getattr(actor, 'ID', None)
        self.spoilers, self.category, self.page = False, 'All', 0
        self.life = None
        focus = None
        if resume is not None:
            self.spoilers, self.category, self.page, self.life, focus = resume
        self.widgets, self.filters, self.links = [], {}, {}


        self.suspended = suspend_parents(owner)
        try:
            super().__init__(ui_scale(pygame.Rect(60, 70, 680, 560)))
            self.draw()
            self.focus_control(focus)
        except Exception:
            try:
                if getattr(self,'window_element_container',None) is not None:GameWindow.kill(self)
            finally:resume_parents(self.suspended)
            raise

    def text(self, rect, value, small=False, *, centered=False):
        style = '#text_box_30_horizcenter' if centered else (
            '#text_box_22_horizleft' if small else '#text_box_30_horizleft')
        widget = UITextBoxTweaked(escape(value), ui_scale(pygame.Rect(rect)),
            object_id=style, manager=MANAGER, container=self)
        self.widgets.append(widget)

    def add_button(self, rect, value):
        widget = button(rect, value, self)
        self.widgets.append(widget)
        return widget

    def cat_button(self, rect, identifier, role, index):
        from scripts.events_module.text_adjust import shorten_text_to_fit
        from scripts.ui.elements.sprite_button import UISpriteButton
        cat = Cat.all_cats.get(identifier)
        name = str(cat.name) if cat is not None else 'Recorded cat #' + identifier
        widget = self.add_button((rect[0] + 60, rect[1], rect[2] - 60, 30),
                                 shorten_text_to_fit(role + ': ' + name, rect[2] - 80, 15))
        widget.set_tooltip(role + ': ' + name)
        if cat is not None and not cat.faded:
            self.links[widget] = identifier
            self.controls[('cat', index, role, identifier)] = widget
            sprite = UISpriteButton(ui_scale(pygame.Rect(rect[0], rect[1], 50, 50)), cat.sprite,
                                    cat_id=cat.ID, manager=MANAGER, container=self, tool_tip_text=name)
            self.widgets.extend((sprite.button, sprite.image))
            self.links[sprite.button] = identifier
        else:
            widget.disable()

    def draw(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.filters, self.links, self.controls = [], {}, {}, {}
        self.text((20, 10, 620, 40), 'Murder ledger - spoilers' if self.spoilers else 'Murder ledger - known cases')
        self.toggle = self.add_button((440, 55, 200, 30), 'Hide spoilers' if self.spoilers else 'Show spoilers')
        self.life_button = None
        if self.spoilers:
            self.life_button = self.add_button((20, 55, 260, 30),
                {None: 'All killers', 'living': 'Living killers', 'other': 'Deceased / unavailable'}[self.life])
            self.controls['life'] = self.life_button
        else:
            self.text((20, 55, 410, 35), 'Only cases known to your cat or Clan.', True)
        self.controls['spoilers'] = self.toggle
        categories = ('All', 'Clan-known', 'Unrevealed', 'Unknown') if self.spoilers else ('All', 'Clan-known')
        for index, label in enumerate(categories):
            widget = self.add_button((20 + index * 160, 95, 150, 30), label)
            self.filters[widget] = label
            self.controls[('filter', label)] = widget
            if label == self.category: widget.disable()
        self.rows = visible(self.records, self.viewer, spoilers=self.spoilers, category=self.category)
        if self.spoilers and self.life is not None:
            self.rows = tuple(row for row in self.rows if killer_living(Cat.all_cats.get(row.killer)) == (self.life == 'living'))
        pages = max(1, (len(self.rows) + self.per_page - 1) // self.per_page)
        self.page = max(0, min(self.page, pages - 1))
        for index, row in enumerate(self.rows[self.page * self.per_page:(self.page + 1) * self.per_page]):
            y = 140 + index * 135
            date = f'Moon {row.moon}' if row.moon is not None else 'Date not recorded'
            status = 'Known to the Clan' if row.clan_knows is True else 'Known to your cat'
            if self.spoilers and row.clan_knows is not True:
                killer = Cat.all_cats.get(row.killer)
                status = 'Discovery status unknown' if row.clan_knows is None else (
                    'Unknown to your Clan | Killer living' if killer_living(killer)
                    else 'Unknown to your Clan | Killer deceased or unavailable')
            self.text((20, y, 620, 30), date + ' | ' + status)
            self.cat_button((20, y + 30, 300, 50), row.victim, 'Victim', index)
            self.cat_button((340, y + 30, 300, 50), row.killer, 'Killer', index)
            if self.spoilers and row.aware:
                names = [str(Cat.all_cats[i].name) if i in Cat.all_cats else 'Recorded cat #' + i for i in row.aware]
                self.text((20, y + 85, 620, 40), 'Individuals who know: ' + ', '.join(names), True)
        if not self.rows:
            self.text((20, 155, 620, 80), 'No recorded cases match this view.')
        self.previous = self.page_button(257, -1, Icon.ARROW_LEFT, 'Previous page')
        self.next = self.page_button(389, 1, Icon.ARROW_RIGHT, 'Next page')
        self.text((297, 445, 86, 34), f'{self.page + 1} / {pages}', centered=True)
        self.controls['close'] = self.back_button
        if self.page == 0: self.previous.disable()
        if self.page + 1 == pages: self.next.disable()
        footer = 'Individual awareness does not mean the Clan knows. Dates come from saved history.'
        if self.history_unavailable:
            footer = 'Some history records could not be read. ' + footer
        self.text((20, 490, 620, 45), footer, True)

    def page_button(self, x, delta, icon, tooltip):
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(x, 445, 34, 34)), icon, get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id='@buttonstyles_icon', manager=MANAGER, container=self, tool_tip_text=tooltip,
        )
        self.widgets.append(widget)
        self.controls[('page', delta)] = widget
        return widget

    def focused_action(self):
        return next((action for action, widget in self.controls.items() if widget.is_focused), None)

    def focus_control(self, action):
        widget = self.controls.get(action)
        if widget is not None and widget.is_enabled:
            previous = self.controls.get(self.focused_action())
            if previous is not None:
                previous.unselect()
            restore_focus(widget)
            widget.select()

    def change_page(self, delta):
        self.page += delta
        self.draw()
        landing = delta if self.controls[('page', delta)].is_enabled else -delta
        self.focus_control(('page', landing))

    def handle_key(self, event):
        if not journal_ui.keyboard_enabled(event):
            return False
        if event.key == pygame.K_ESCAPE:
            self.kill()
            return True
        if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            delta = -1 if event.key == pygame.K_PAGEUP else 1
            if self.controls[('page', delta)].is_enabled:
                self.change_page(delta)
            return True
        order = [action for action, widget in self.controls.items() if widget.is_enabled]
        focus = self.focused_action()
        if event.key == pygame.K_TAB:
            direction = -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
            index = order.index(focus) if focus in order else (-1 if direction > 0 else 0)
            self.focus_control(order[(index + direction) % len(order)])
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and focus in order:
            if focus == 'close':
                self.kill()
            else:
                self.activate(self.controls[focus])
            return True
        return False

    def activate(self, widget):
        if widget is self.toggle:
            self.spoilers, self.category, self.page = not self.spoilers, 'All', 0
            self.life = None
            self.draw()
            self.focus_control('spoilers')
        elif widget is self.life_button:
            self.life, self.page = {None: 'living', 'living': 'other', 'other': None}[self.life], 0
            self.draw()
            self.focus_control('life')
        elif widget in self.filters:
            self.category, self.page = self.filters[widget], 0
            self.draw()
            self.focus_control(next(action for action, control in self.controls.items()
                                    if isinstance(action, tuple) and action[0] == 'filter' and control.is_enabled))
        elif widget in (self.previous, self.next):
            self.change_page(-1 if widget is self.previous else 1)
        elif widget in self.links:
            from scripts.game_structure.game.switches import Switch, switch_set_value
            from scripts.screens.enums import GameScreen
            root = self.owner
            while not hasattr(root, 'change_screen') and hasattr(root, 'owner'):
                root = root.owner
            if hasattr(root, 'change_screen'):
                game.last_screen_forProfile = root.name
                switch_set_value(Switch.cat, self.links[widget])
                root.change_screen(GameScreen.PROFILE)
        else:
            return False
        return True

    def process_event(self, event):
        if getattr(event, '_ww_clan_records_key', False):
            return True
        if event.type == pygame.KEYDOWN and self.handle_key(event):
            event._ww_clan_records_key = True
            return True
        if (event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element.is_enabled
                and self.activate(event.ui_element)):
            return True
        return super().process_event(event)

    def reading_state(self):
        return self.spoilers, self.category, self.page, self.life, self.focused_action()

    def kill(self):
        owner = getattr(self, 'owner', None)
        active = getattr(owner, '_ww_murders', None) is self
        if active:
            owner._ww_murders = None
        super().kill()
        resume_parents(getattr(self, 'suspended', ()))
        self.suspended = []
        if active:
            restore_focus(getattr(owner, 'ledger_button', None))


class MurderLoadError(GameWindow):

    def __init__(self,owner):
        self.owner=owner
        self.suspended=suspend_parents(owner)
        super().__init__(ui_scale(pygame.Rect(130,180,540,240)))
        self.message=pygame_gui.elements.UITextBox(
            'The murder ledger could not be displayed.<br><br>Close this window to return to Clan records. Details are in the game log.',
            ui_scale(pygame.Rect(20,30,490,150)),manager=MANAGER,container=self,
            object_id='#text_box_30_horizleft')

    def process_event(self, event):
        if getattr(event, '_ww_clan_records_key', False):
            return True
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                and journal_ui.keyboard_enabled(event)):
            self.kill()
            event._ww_clan_records_key = True
            return True
        return super().process_event(event)

    def kill(self):
        active = getattr(self.owner, '_ww_murders', None) is self
        if active:
            self.owner._ww_murders = None
        super().kill()
        resume_parents(self.suspended)
        self.suspended = []
        if active:
            restore_focus(getattr(self.owner, 'ledger_button', None))
