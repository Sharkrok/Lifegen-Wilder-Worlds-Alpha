
from html import escape
from types import SimpleNamespace
import pygame
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.settings import game_setting_get
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from .buttons import button
from .modal import restore_focus
from . import journal


FOCUSED_RECORD = 'journal_focused_record'


def reading_position(body):
    rail = body.scroll_bar
    if rail is None or rail.visible_percentage >= 1:
        return 0
    return rail.start_percentage / (1 - rail.visible_percentage)


def restore_reading_position(body, position):
    rail = body.scroll_bar
    if rail is not None:
        rail.set_scroll_from_start_percentage(position * (1 - rail.visible_percentage))


def keyboard_enabled(event):
    modifiers = getattr(event, 'mod', 0)
    return (game_setting_get('keybinds')
            and not modifiers & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI))


def entry_pressed(event, entry):
    if entry is None or not (entry.alive() and entry.visible and entry.is_enabled):
        return False
    if event.type == pygame_gui.UI_BUTTON_START_PRESS:
        return event.ui_element is entry
    return (event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and entry.is_focused and keyboard_enabled(event))


def capture_display(owner):
    window = getattr(owner, '_ww_journal_window', None)
    if window is None or not window.alive():
        return None
    category = 'Gifts' if window.gift_only else 'All'
    return window.clan, window.cat_id, category, window.focus_uid, window.reading_state(), window.entry_field


def restore_display(owner, state):
    if state is None:
        return
    from scripts.game_structure import game

    clan, cat_id, category, focus_uid, reading, entry_field = state
    worker = getattr(owner, 'events_thread', None)
    if clan is game.clan and not (worker is not None and worker.is_alive()):
        owner._ww_journal_window = JournalWindow(
            owner, cat_id, category=category, focus_uid=focus_uid, resume=reading, entry_field=entry_field,
        )


def open_journal(owner, cat_id=None, category='All', *, entry_field=None):
    thread = getattr(owner, 'events_thread', None)
    if thread is not None and thread.is_alive():
        return
    if getattr(owner, '_ww_journal_window', None) is None:
        owner._ww_journal_window = JournalWindow(owner, cat_id, category=category, entry_field=entry_field)

def close(owner):
    window = getattr(owner, '_ww_journal_window', None)
    if window is not None:
        window.kill()

def attach_profile(screen):
    screen.profile_elements['ww_journal'] = button(
        (25, 138, 105, 30), 'Journal', tooltip='Read the Clan journal'
    )


def profile_handle(screen, event):
    if not entry_pressed(event, screen.profile_elements.get('ww_journal')):
        return False
    # The main Journal includes the whole Clan. Only Gifts filters by cat.
    open_journal(screen, entry_field='ww_journal')
    return True


def health_entry(record):
    change = record.get('health_change')
    if not isinstance(change, dict):
        return None
    before, after = change.get('before'), change.get('after')
    condition = after or before
    if not isinstance(condition, dict) or not condition.get('name'):
        return None
    # The name in the entry belongs to that week, even if the cat has
    # since earned a new one.
    name, separator, _ = record['text'].partition(': ')
    if not separator:
        return None
    from .health import nursery_entry
    entry = nursery_entry(name, before, after)
    if entry:
        return entry
    label = condition['name']
    if after is None:
        return 'Health update', f"{name}'s health record no longer lists \"{label}\"."
    if not isinstance(after, dict):
        return None
    severity = after.get('severity')
    if not before:
        detail = f" ({severity})" if severity else ""
        return 'New health entry', f"{name} - {label}{detail}"
    if isinstance(before, dict) and before.get('severity') and severity and before['severity'] != severity:
        return 'Health update', f"{name} - {label} changed from {before['severity']} to {severity}."
    return 'Health update', f"{name}'s entry for {label} was updated."


def render_record(record, clan):
    if set(record.get('types', [])) & {'interaction_result', 'patrol_result', 'deputy_appointment', 'appearance_edit', 'body_edit', 'accessory_edit', 'personal_edit', 'kit_creation', 'revival', 'revival_reconciliation', 'legacy_queue_edit', 'legacy_queue_cancel', 'legacy_queue_repair', 'interaction_repair'}:
        return record['text']
    from .timeline import Milestone
    from .timeline_ui import format_text
    actors = {identifier: SimpleNamespace(name=data['name'], _pronouns=data.get('pronouns', {}), genderalign=data.get('genderalign', 'default'), faded=False) for identifier, data in record.get('actors', {}).items()}
    aliases = {key: actors.get(identifier) for key, identifier in record.get('roles', {}).items()}
    main = actors.get(record.get('roles', {}).get('m_c'))
    row = Milestone(record['moon'], record['category'], record['text'], record.get('roles', {}).get('r_c'))
    historical_clan = SimpleNamespace(displayname=record.get('clan_displayname', clan.displayname))
    return format_text(row, main, actors, historical_clan, aliases)

class JournalWindow(GameWindow):

    def __init__(self, owner, cat_id=None, category='All', focus_uid=None, *, resume=None, entry_field=None):
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        super().__init__(ui_scale(pygame.Rect(55, 75, 690, 545)))
        self.owner, self.clan, self.cat_id = (owner, game.clan, str(cat_id) if cat_id is not None else None)
        self.entry_field = entry_field
        cat = Cat.all_cats.get(self.cat_id)
        player = self.clan.your_cat
        clan_name = f'{self.clan.displayname}Clan'
        if player is not None and not player.dead and player.status.group.is_any_clan_group():
            clan_name = player.status.get_group_heading_text()
        self.title = f'Journal - {cat.name if cat is not None else clan_name}'
        self.filter, self.page = (category, 0)
        self.highlight = None
        self.gift_only = category == 'Gifts'
        if self.gift_only and cat is not None:
            self.title = f'Gifts - {cat.name}'
        self.focus_uid, self.focus_pending = (focus_uid, resume is None and bool(focus_uid))
        self.widgets, self.tabs = ([], {})
        if resume is not None:
            self.filter, self.page, position, self.highlight = resume
        self.draw()
        if resume is not None:
            restore_reading_position(self.body, position)

    def reading_state(self):
        return self.filter, self.page, reading_position(self.body), self.highlight

    def text(self, rect, text, rich=False, style='#text_box_30_horizleft'):
        widget = UITextBoxTweaked(text if rich else escape(text), ui_scale(pygame.Rect(rect)), object_id=style, manager=MANAGER, container=self)
        self.widgets.append(widget)
        return widget

    def category_button(self, rect, label, style):
        images = dict(get_button_dict(style, rect[2:]))
        images['selected'] = images['hovered']
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)), label, images, object_id=f'@buttonstyles_{style.value}',
            manager=MANAGER, container=self,
        )
        self.widgets.append(widget)
        return widget

    def draw(self):
        from scripts.game_structure import game
        for widget in self.widgets:
            widget.kill()
        self.widgets, self.tabs = ([], {})
        label = shorten_text_to_fit(self.title, 595, 16, 'resources/fonts/NotoSans-Bold.ttf')
        title = self.text((35, 12, 620, 44), '<b>' + escape(label) + '</b>',
                          True, '#text_box_30_horizcenter')
        if label != self.title:
            title.set_tooltip(escape(self.title))
        if not self.gift_only:
            categories = ('All', 'Changes', 'Other clans', 'Interactions', 'Patrols', 'Deputies')
            styles = (ButtonStyles.MENU_LEFT,) + (ButtonStyles.MENU_MIDDLE,) * 4 + (ButtonStyles.MENU_RIGHT,)
            size = (108, 30)
            for index, (category, style) in enumerate(zip(categories, styles)):
                widget = self.category_button((20 + index * size[0], 60, *size), category, style)
                self.tabs[widget] = category
                if category == self.filter:
                    widget.disable()
        self.rows = journal.view(game, self.cat_id, self.filter)
        reveal_focus = self.focus_pending
        if reveal_focus:
            self.page = next((i // 20 for i, row in enumerate(self.rows) if row['uid'] == self.focus_uid), 0)
            self.focus_pending = False
        pages = max(1, (len(self.rows) + 19) // 20)
        self.page = max(0, min(self.page, pages - 1))
        self.pages = pages
        state = getattr(self.clan, '_ww_journal', None)
        status = state.error or state.save_error if state is not None else ''
        noun = 'record' if len(self.rows) == 1 else 'records'
        top = 55 if self.gift_only else 100
        self.text((20, top, 650, 45), status or f'{len(self.rows)} {noun} | Newest first')
        from scripts.cat.cats import Cat
        from wilder_worlds_core.name_mentions import journal_text

        blocks = []
        for row in self.rows[self.page * 20:(self.page + 1) * 20]:
            date = journal.date_label(row).replace('Observed at Moon ', 'Noted in Moon ', 1)
            entry = health_entry(row)
            category, text = entry or (row['category'], render_record(row, self.clan))
            selected = (f'<effect id="{FOCUSED_RECORD}">Selected record</effect><br>'
                        if row['uid'] == self.focus_uid else '')
            blocks.append(selected + '<b>' + escape(date + ' - ' + category) + '</b><br>' + journal_text(row, text, Cat.all_cats).replace('\n', '<br>'))
        empty = 'No deputy appointments recorded yet.' if self.filter == 'Deputies' else 'No confirmed gift exchanges recorded for this cat yet.' if self.gift_only else 'No events recorded in this view yet.'
        self.body = self.text((20, top + 50, 650, 385 - top), '<br><br>'.join(blocks) or empty, True)
        if reveal_focus:
            self.reveal_focused_record()
        self.previous = self.page_button(258, Icon.ARROW_LEFT, 'Previous page', self.page > 0)
        self.next = self.page_button(398, Icon.ARROW_RIGHT, 'Next page', self.page + 1 < pages)
        self.text((302, 449, 86, 35), f'{self.page + 1} / {pages}', style='#text_box_30_horizcenter')
        if self.body.scroll_bar is not None and game_setting_get('keybinds'):
            self.text((20, 481, 280, 56), 'PgUp/PgDn to turn the page.', True,
                      '#text_box_22_horizleft')
        else:
            self.text((20, 490, 280, 45), 'Dates show when the Clan heard.')
        self.health_button = self.category_button((300, 490, 155, 30), 'Health records', ButtonStyles.SQUOVAL)
        self.close_button = button((535, 490, 110, 30), 'Close', self)
        self.widgets.append(self.close_button)
        if self.gift_only:
            self.health_button.hide()
        elif self.filter == 'Health':
            self.health_button.disable()
        if self.highlight is not None:
            self.category_controls()[self.highlight].select()

    def reveal_focused_record(self):
        rail = self.body.scroll_bar
        if rail is None:
            return
        layout = self.body.text_box_layout
        for row in layout.layout_rows:
            if any(getattr(chunk, 'effect_id', None) == FOCUSED_RECORD for chunk in row.items):
                target = row.y / layout.layout_rect.height
                rail.set_scroll_from_start_percentage(min(target, 1 - rail.visible_percentage))
                return

    def page_button(self, x, icon, tooltip, enabled):
        size = (34, 34)
        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect((x, 445), size)), icon, get_button_dict(ButtonStyles.ICON, size),
            object_id='@buttonstyles_icon', manager=MANAGER, container=self, tool_tip_text=tooltip,
        )
        if not enabled:
            widget.disable()
        self.widgets.append(widget)
        return widget

    def change_page(self, delta):
        if 0 <= self.page + delta < self.pages:
            self.page += delta
            self.draw()

    def read_page(self, delta):
        rail = self.body.scroll_bar
        if rail is not None:
            current = rail.start_percentage
            end = 1 - rail.visible_percentage
            target = max(0, min(end, current + delta * rail.visible_percentage))
            if abs(target - current) > .0001:
                rail.set_scroll_from_start_percentage(target)
                return
        previous = self.page
        self.change_page(delta)
        if delta < 0 and self.page != previous:
            restore_reading_position(self.body, 1)

    def category_controls(self):
        return {**{label: widget for widget, label in self.tabs.items()}, 'Health': self.health_button}

    def choose_category(self, category):
        self.filter, self.page, self.highlight = category, 0, None
        self.draw()

    def move_highlight(self, delta):
        controls = self.category_controls()
        order = tuple(controls)
        current = self.highlight or self.filter
        if self.highlight is not None:
            controls[current].unselect()
        self.highlight = order[(order.index(current) + delta) % len(order)]
        if self.highlight == self.filter:
            self.highlight = None
        else:
            controls[self.highlight].select()

    def process_event(self, event):
        if getattr(event, '_ww_feelings_key', False):
            return True
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.kill()
                return True
            if not keyboard_enabled(event):
                return super().process_event(event)
            if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
                self.read_page(-1 if event.key == pygame.K_PAGEUP else 1)
                return True
            if not self.gift_only:
                if event.key in (pygame.K_UP, pygame.K_DOWN):
                    self.move_highlight(-1 if event.key == pygame.K_UP else 1)
                    return True
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.highlight is not None:
                    self.choose_category(self.highlight)
                    return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            element = event.ui_element
            if element is self.close_button:
                self.kill()
                return True
            if element is self.health_button and element.is_enabled and element.visible:
                self.choose_category('Health')
                return True
            if element in self.tabs and element.is_enabled:
                self.choose_category(self.tabs[element])
                return True
            if element in (self.previous, self.next):
                self.change_page(-1 if element is self.previous else 1)
                return True
        return super().process_event(event)

    def kill(self):
        owner = getattr(self, 'owner', None)
        current = getattr(owner, '_ww_journal_window', None) is self
        if current:
            owner._ww_journal_window = None
        super().kill()
        if current and self.entry_field:
            entry = getattr(owner, self.entry_field, None)
            if entry is None:
                entry = getattr(owner, 'elements', {}).get(self.entry_field)
            if entry is None:
                entry = getattr(owner, 'profile_elements', {}).get(self.entry_field)
            restore_focus(entry)
