from .buttons import button
from html import escape
import pygame
import pygame_gui
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.windows.window_base_class import GameWindow
from .family import historical_reference_names
from .journal_ui import entry_pressed, keyboard_enabled

def attach(screen):
    screen.cat_elements['ww_family_details'] = button((325, 75, 150, 30), 'Family records')

def handle(screen, event):
    window = getattr(screen, '_ww_family_window', None)
    if event.type == pygame.KEYDOWN and window is not None and window.alive():
        window.process_event(event)
        return True
    if window is None and entry_pressed(event, screen.cat_elements.get('ww_family_details')):
        screen._ww_family_window = FamilyRecordsWindow(screen)
        return True
    return False

def close(screen):
    window = getattr(screen, '_ww_family_window', None)
    if window is not None:
        window.kill()

class FamilyRecordsWindow(GameWindow):

    def __init__(self, owner, *, resume=None):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game
        from .family_visibility import display_edges
        super().__init__(ui_scale(pygame.Rect(110, 100, 580, 500)))
        self.owner, self.cat = (owner, owner.the_cat)
        references = historical_reference_names(getattr(game.clan, '_ww_campaign', None))
        self.groups = family_groups(self.cat, Cat.all_cats, hidden=display_edges(Cat.all_cats), references=references, game=game, owner=Cat)
        self.group, self.page, self.keyboard_choice = resume if resume is not None else ('Ancestors', 0, None)
        self.widgets, self.tabs, self.links = ([], {}, {})
        self.draw()

    def display_state(self):
        return (self.group, self.page, self.keyboard_choice)

    def text(self, rect, text, *, bold=False):
        text = escape(text)
        widget = UITextBoxTweaked(f'<b>{text}</b>' if bold else text, ui_scale(pygame.Rect(rect)), object_id='#text_box_30_horizcenter', manager=MANAGER, container=self)
        self.widgets.append(widget)
        return widget

    def add_button(self, rect, text, tooltip=None):
        return self.styled_button(rect, text, ButtonStyles.SQUOVAL, tooltip)

    def styled_button(self, rect, text, style, tooltip=None):
        images = dict(get_button_dict(style, rect[2:]))
        images['selected'] = images['hovered']
        widget = UISurfaceImageButton(ui_scale(pygame.Rect(rect)), text, images, object_id=f'@buttonstyles_{style.value}', manager=MANAGER, container=self, tool_tip_text=tooltip)
        self.widgets.append(widget)
        return widget

    def icon_button(self, x, icon, tooltip, enabled):
        widget = self.styled_button((x, 369, 34, 34), icon, ButtonStyles.ICON, tooltip)
        if not enabled:
            widget.disable()
        return widget

    def draw(self):
        from scripts.events_module.text_adjust import shorten_text_to_fit
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.tabs, self.links = ([], {}, {})
        title = f'Family records - {self.cat.name}'
        label = shorten_text_to_fit(title, 485, 16, 'resources/fonts/NotoSans-Bold.ttf')
        heading = self.text((35, 12, 510, 42), label, bold=True)
        if label != title:
            heading.set_tooltip(escape(title))
        labels = {'Adoptive parents': 'Adoptive', 'Adopted kits': 'Adopted kits', 'Former mates': 'Former mates', 'Ancestors': 'Ancestors', 'Mentors': 'Mentors'}
        styles = (ButtonStyles.MENU_LEFT,) + (ButtonStyles.MENU_MIDDLE,) * 3 + (ButtonStyles.MENU_RIGHT,)
        size = (110, 30)
        for index, (key, style) in enumerate(zip(self.groups, styles)):
            widget = self.styled_button((15 + index * size[0], 61, *size), labels[key], style)
            self.tabs[widget] = key
            if key == self.group:
                widget.disable()
        rows = self.groups[self.group]
        self.pages = max(1, (len(rows) + 9) // 10)
        self.page = max(0, min(self.page, self.pages - 1))
        description = 'Biological ancestors, up to five generations.' if self.group == 'Ancestors' else self.group + ' recorded for this cat.'
        self.text((15, 102, 550, 45), description)
        visible = rows[self.page * 10:(self.page + 1) * 10]
        if not visible:
            self.text((15, 195, 550, 60), 'No records in this category.')
        for index, row in enumerate(visible):
            prefix = f'Gen {row.generation}: ' if row.generation else ''
            identity = prefix + row.name
            label = shorten_text_to_fit(identity, 230, 16, font_type='clangen')
            tooltip = identity + (' | Family reference; no profile available.' if row.reference_only else f' | ID {row.cat_id}')
            if getattr(row, 'identity_unknown', False):
                tooltip = identity + ' | Biological parent; their identity is not known to you.'
            widget = self.add_button((15 + index % 2 * 275, 154 + index // 2 * 40, 260, 30), label, escape(tooltip))
            _ww_unknown_parent_record(widget, row)
            if row.available:
                self.links[widget] = row.cat_id
            else:
                widget.disable()
        self.previous = self.icon_button(203, Icon.ARROW_LEFT, 'Previous page', self.page > 0)
        self.next = self.icon_button(343, Icon.ARROW_RIGHT, 'Next page', self.page + 1 < self.pages)
        self.text((247, 373, 86, 35), f'{self.page + 1} / {self.pages}')
        if self.links:
            note = 'Family references have no profile.' if any((row.reference_only for row in rows)) else 'Select a cat to view their family tree.'
            self.text((15, 430, 400, 45), note)
        elif visible:
            self.text((15, 430, 400, 45), 'No profiles available on this page.')
        self.close_button = self.add_button((435, 434, 125, 30), 'Close')
        self.focus_action(self.keyboard_choice)

    def change_page(self, delta):
        if 0 <= self.page + delta < self.pages:
            self.page += delta
            self.draw()

    def controls(self):
        relatives = {widget: ('relative', index, cat_id) for index, (widget, cat_id) in enumerate(self.links.items())}
        return self.tabs | relatives | {self.previous: -1, self.next: 1, self.close_button: 'Close'}

    def keyboard_controls(self):
        return {action: widget for widget, action in self.controls().items() if widget.is_enabled and widget.visible}

    def focus_action(self, action):
        controls = self.keyboard_controls()
        previous = controls.get(self.keyboard_choice)
        if previous is not None:
            previous.unselect()
        widget = controls.get(action) if game_setting_get('keybinds') else None
        self.keyboard_choice = action if widget is not None else None
        if widget is not None:
            MANAGER.set_focus_set(widget.get_focus_set())
            widget.select()

    def activate(self, action):
        if action == 'Close':
            self.kill()
        elif action in (-1, 1):
            self.change_page(action)
        elif isinstance(action, tuple):
            from scripts.cat.cats import Cat
            from scripts.game_structure.game.switches import switch_set_value, Switch
            identifier = action[-1]
            cat = Cat.all_cats.get(identifier)
            if cat is not None and (not cat.faded):
                self.kill()
                switch_set_value(Switch.cat, identifier)
                self.owner.exit_screen()
                self.owner.screen_switches()
        else:
            self.group, self.page = (action, 0)
            self.draw()

    def handle_key(self, event):
        if event.key == pygame.K_ESCAPE:
            self.kill()
            return True
        if not keyboard_enabled(event):
            return False
        if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.change_page(-1 if event.key == pygame.K_PAGEUP else 1)
            return True
        order = list(self.keyboard_controls())
        if event.key == pygame.K_TAB:
            direction = -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
            index = order.index(self.keyboard_choice) if self.keyboard_choice in order else -1 if direction == 1 else 0
            self.focus_action(order[(index + direction) % len(order)])
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.keyboard_choice in order:
            self.activate(self.keyboard_choice)
            return True
        return False

    def process_event(self, event):
        if getattr(event, '_ww_family_records_key', False):
            return True
        if event.type == pygame.KEYDOWN and self.handle_key(event):
            event._ww_family_records_key = True
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            action = self.controls().get(event.ui_element)
            if action is not None:
                if event.ui_element.is_enabled:
                    self.focus_action(None)
                    self.activate(action)
                return True
        return super().process_event(event)

    def kill(self):
        owner = getattr(self, 'owner', None)
        current = getattr(owner, '_ww_family_window', None) is self
        if current:
            owner._ww_family_window = None
        super().kill()
        if current and owner.the_cat is self.cat:
            entry = owner.cat_elements.get('ww_family_details')
            if entry is not None and entry.alive() and entry.visible and entry.is_enabled:
                MANAGER.set_focus_set(entry.get_focus_set())
from wilder_worlds_core.unknown_parents import family_groups, record_preview as _ww_unknown_parent_record
