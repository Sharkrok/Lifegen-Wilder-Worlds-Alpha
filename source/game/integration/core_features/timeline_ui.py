
from html import escape, unescape
import re
import pygame
import pygame_gui
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.screen_settings import MANAGER
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .journal_ui import entry_pressed, keyboard_enabled, open_journal, reading_position, restore_reading_position
from .timeline import milestones, birth_moon, periods

def residence_names(clan):
    names = {'1': str(clan.displayname) + 'Clan', '2': 'StarClan', '3': 'Unknown residence', '4': 'Dark Forest', '5': 'Rogue group', '6': 'Loner group', '7': 'Household', 'exiled': 'Exiled from ' + str(clan.displayname) + 'Clan'}
    names.update({str(other.group_ID): str(other.name) + 'Clan' for other in clan.all_other_clans})
    return names

def attach(profile):
    if profile.open_tab != 'history':
        return
    style = ButtonStyles.ICON_TAB_LEFT
    size = (82, 30)
    for field, y, label, tooltip in (
        ('sub_tab_3', 549, 'Timeline', 'Recorded milestones and twelve-moon periods'),
        ('sub_tab_4', 586, 'Gifts', 'Confirmed gifts given or received by this cat'),
    ):
        getattr(profile, field).kill()
        tab = UISurfaceImageButton(
            ui_scale(pygame.Rect((705, y), size)), label, get_button_dict(style, size),
            manager=MANAGER, object_id='@buttonstyles_icon_tab_left',
            text_layer_object_id='@clangen_16', tool_tip_text=tooltip,
        )
        setattr(profile, field, tab)


def handle(profile, event):
    if event.type == pygame.KEYDOWN:
        timeline = getattr(profile, '_ww_timeline', None)
        if timeline is not None and timeline.alive():

            timeline.process_event(event)
            return True
        journal = getattr(profile, '_ww_journal_window', None)
        if journal is not None and journal.alive():
            if event.key == pygame.K_ESCAPE:
                journal.kill()
            return True
    if profile.open_tab != 'history':
        return False
    if entry_pressed(event, profile.sub_tab_4):
        open_journal(profile, profile.the_cat.ID, category='Gifts', entry_field='sub_tab_4')
        return True
    if entry_pressed(event, profile.sub_tab_3) and getattr(profile, '_ww_timeline', None) is None:
        profile._ww_timeline = TimelineWindow(profile)
        return True
    return False


def close(profile):
    from .journal_ui import close as close_journal
    close_journal(profile)
    window = getattr(profile, '_ww_timeline', None)
    if window is not None:
        window.kill()

def format_text(row, cat, cats, clan, named_actors=None):

    from scripts.events_module.text_adjust import process_text
    from scripts.cat.pronouns import get_new_pronouns, get_default_pronouns
    import i18n
    pronouns = get_new_pronouns('default')[0]

    def actor(value, fallback):
        if value is None:
            return (fallback, pronouns)
        saved = (getattr(value, '_pronouns', None) or {}).get(i18n.config.get('locale'))
        chosen = get_default_pronouns()['0'] if value.faded else saved[0] if saved else get_new_pronouns(value.genderalign)[0]
        return (str(value.name), chosen)
    other = cats.get(row.involved)
    source = i18n.t('cat.afterlife.' + row.text) if row.category == 'Afterlife account' else row.text
    text = re.sub('<br\\s*/?>', '\n', source, flags=re.I)
    text = unescape(re.sub('<[^>]*>', '', text))
    text = text.replace('c_n', str(clan.displayname) + 'Clan')
    if not named_actors or 'y_c' not in named_actors:
        text = text.replace('{PRONOUN/y_c/subject/CAP}', 'The player at the time')
        text = text.replace('{PRONOUN/y_c/subject}', 'the player at the time')
    aliases = {'m_c': actor(cat, 'this cat'), 'r_c': actor(other, 'another cat'), 'mur_c': actor(other, 'another cat')}
    aliases.update({key: actor(value, 'another cat') for key, value in (named_actors or {}).items()})
    try:
        text = process_text(text, aliases, raise_exception=True)
    except (KeyError, IndexError, ValueError):
        return 'Recorded text could not be formatted. See Life events for the original account.'
    if re.search('\\{(?:PRONOUN|VERB|ADJ)/', text):
        return 'Recorded text needs unavailable participant information. See Life events for the original account.'
    return text

class TimelineWindow(GameWindow):

    def __init__(self, profile, *, resume=None):
        from scripts.game_structure import game
        super().__init__(ui_scale(pygame.Rect(70, 80, 660, 540)))
        self.owner, self.cat = (profile, profile.the_cat)
        self.birth = birth_moon(self.cat.history)
        viewer = getattr(game.clan, 'your_cat', None)
        self.rows = milestones(self.cat, self.cat.history, getattr(viewer, 'ID', None), residence_names(game.clan))
        self.periods = periods(self.rows, self.birth, game.clan.age)
        self.mode, self.period = ('All records', 0)
        self.keyboard_choice = None
        if resume is not None:
            self.mode, period, position, self.keyboard_choice = resume
            self.period = min(period, len(self.periods) - 1)
        self.widgets, self.tabs = ([], {})
        self.draw()
        if resume is not None:
            restore_reading_position(self.body, position)

    def reading_state(self):
        return self.mode, self.period, reading_position(self.body), self.keyboard_choice

    def text(self, rect, text, formatted=False, *, style='#text_box_30_horizleft'):
        widget = UITextBoxTweaked(text if formatted else escape(text), ui_scale(pygame.Rect(rect)), object_id=style, manager=MANAGER, container=self)
        self.widgets.append(widget)
        return widget

    def draw(self):
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.tabs = ([], {})
        title = f'Life timeline - {self.cat.name}'
        label = shorten_text_to_fit(title, 565, 16, 'resources/fonts/NotoSans-Bold.ttf')
        heading = self.text((35, 12, 590, 44), '<b>' + escape(label) + '</b>',
                            True, style='#text_box_30_horizcenter')
        if label != title:
            heading.set_tooltip(escape(title))
        size = (206, 30)
        for index, (mode, style) in enumerate((
            ('All records', ButtonStyles.MENU_LEFT),
            ('Moon periods', ButtonStyles.MENU_MIDDLE),
            ('Undated', ButtonStyles.MENU_RIGHT),
        )):
            widget = self.button((21 + index * size[0], 60, *size), mode, style)
            self.tabs[widget] = mode
            if mode == self.mode:
                widget.disable()
        rows = self.rows
        label = 'Recorded milestones in chronological order.'
        if self.mode == 'Moon periods':
            start, end = self.periods[self.period]
            rows = tuple((r for r in rows if r.moon is not None and start <= r.moon <= end))
            label = f'Clan moons {start}-{end}'
            if self.birth is not None:
                if (self.cat.history.beginning or {}).get('clan_born') is True:
                    label += f' | {start - self.birth}-{end - self.birth} moons since birth'
                else:
                    label += f' | Approx. age {start - self.birth}-{end - self.birth} moons'
        elif self.mode == 'Undated':
            rows = tuple((r for r in rows if r.moon is None))
            label = 'Dates were not recorded for these milestones.'
        self.text((20, 101, 620, 40), label)
        blocks = []
        for row in rows:
            date = f'Moon {row.moon}' if row.moon is not None else 'Undated'
            if row.week is not None:
                date += f', week {row.week+1}'
            text = format_text(row, self.cat, Cat.all_cats, game.clan)
            blocks.append('<b>' + escape(f'{date} - {row.category}') + '</b><br>' + escape(text).replace('\n', '<br>'))
        self.body = self.text((20, 140, 620, 285), '<br><br>'.join(blocks) or 'No milestones recorded in this view.', True)
        self.previous = self.button((243, 440, 34, 34), Icon.ARROW_LEFT, ButtonStyles.ICON, 'Previous period')
        self.next = self.button((383, 440, 34, 34), Icon.ARROW_RIGHT, ButtonStyles.ICON, 'Next period')
        if self.mode == 'Moon periods':
            self.text((287, 444, 86, 35), f'{self.period + 1} / {len(self.periods)}',
                      style='#text_box_30_horizcenter')
        if self.mode != 'Moon periods' or self.period == 0:
            self.previous.disable()
        if self.mode != 'Moon periods' or self.period + 1 == len(self.periods):
            self.next.disable()
        self.text((20, 482, 490, 45), 'Dates show only recorded moons and weeks.')
        self.close_button = self.button((520, 485, 120, 30), 'Close', ButtonStyles.SQUOVAL)
        self.focus_action(self.keyboard_choice)

    def button(self, rect, label, style, tooltip=None):
        images = dict(get_button_dict(style, rect[2:]))
        images['selected'] = images['hovered']
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)), label, images, object_id=f'@buttonstyles_{style.value}',
            manager=MANAGER, container=self, tool_tip_text=tooltip,
        )
        self.widgets.append(widget)
        return widget

    def change_period(self, delta):
        if self.mode == 'Moon periods' and 0 <= self.period + delta < len(self.periods):
            self.period += delta
            self.draw()

    def controls(self):
        return self.tabs | {self.previous: -1, self.next: 1, self.close_button: 'Close'}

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
            self.change_period(action)
        else:
            self.mode = action
            self.draw()

    def handle_key(self, event):
        if event.key == pygame.K_ESCAPE:
            self.kill()
            return True
        if not keyboard_enabled(event):
            return False
        if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.change_period(-1 if event.key == pygame.K_PAGEUP else 1)
            return True
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            rail = self.body.scroll_bar
            if rail is not None:
                direction = -1 if event.key == pygame.K_UP else 1
                target = rail.start_percentage + direction * rail.visible_percentage / 4
                rail.set_scroll_from_start_percentage(max(0, min(1 - rail.visible_percentage, target)))
            return True
        order = list(self.keyboard_controls())
        if event.key == pygame.K_TAB:
            direction = -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
            index = order.index(self.keyboard_choice) if self.keyboard_choice in order else (-1 if direction == 1 else 0)
            self.focus_action(order[(index + direction) % len(order)])
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.keyboard_choice in order:
            self.activate(self.keyboard_choice)
            return True
        return False

    def process_event(self, event):
        if getattr(event, '_ww_timeline_key', False):
            return True
        if event.type == pygame.KEYDOWN and self.handle_key(event):
            event._ww_timeline_key = True
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element in self.controls():
            element = event.ui_element
            if element.is_enabled:
                self.focus_action(None)
                self.activate(self.controls()[element])
            return True
        return super().process_event(event)

    def kill(self):
        owner = getattr(self, 'owner', None)
        current = getattr(owner, '_ww_timeline', None) is self
        if current:
            owner._ww_timeline = None
        super().kill()
        if current and owner.open_tab == 'history' and owner.the_cat is self.cat:
            entry = owner.sub_tab_3
            if entry.alive() and entry.visible and entry.is_enabled:
                MANAGER.set_focus_set(entry.get_focus_set())
