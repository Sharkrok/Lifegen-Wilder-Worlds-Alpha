

from html import escape

import pygame
import pygame_gui

from scripts.cat.cats import Cat
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.game_structure.game.switches import Switch, switch_set_value
from scripts.game_structure.screen_settings import MANAGER
from scripts.screens.enums import GameScreen
from scripts.ui.elements.sprite_button import UISpriteButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.icon import Icon
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow
from integration.quarter_moon.events_ui import clan_age_parts
from wilder_worlds_core import player_clan
from wilder_worlds_core.hearing_jurisdiction import member, official

from .clan_records import area_rankings, other_clan_records, residence_groups, residence_labels
from .family_ui import button
from . import journal_ui
from .modal import restore_focus, resume_parents, suspend_parents


def attach(screen):
    screen._ww_clan_button = button((605, 120, 150, 30), 'Clan records')
    screen._ww_stats_button = button((45, 120, 150, 30), 'Clan stats')


def handle(screen, event):
    if getattr(event, '_ww_clan_records_key', False):
        return True
    if getattr(screen, '_ww_clan_window', None) is not None:
        return True
    stats = journal_ui.entry_pressed(event, getattr(screen, '_ww_stats_button', None))
    if stats or journal_ui.entry_pressed(event, getattr(screen, '_ww_clan_button', None)):
        screen._ww_clan_window = ClanRecordsWindow(screen, stats=stats)
        if event.type == pygame.KEYDOWN:
            event._ww_clan_records_key = True
        return True
    return False


def close(screen):
    window = getattr(screen, '_ww_clan_window', None)
    if window is not None:
        window.kill()
    if getattr(screen, '_ww_stats_button', None) is not None:
        screen._ww_stats_button.kill()
        screen._ww_stats_button = None
    entry = getattr(screen, '_ww_clan_button', None)
    if entry is not None:
        entry.kill()
        screen._ww_clan_button = None


def capture_display(screen):
    window = getattr(screen, '_ww_clan_window', None)
    if window is None or not window.alive():
        return None
    return window.clan, window.player, window.reading_state()


def restore_display(screen, state):
    if state is not None and state[0] is game.clan and state[1] is game.clan.your_cat:
        screen._ww_clan_window = ClanRecordsWindow(screen, resume=state[2])


class RecordsWindow(GameWindow):


    def __init__(self, rect):
        self.widgets = []
        self.actions = {}
        self.tabs = {}
        self.page = 0
        self.pages = 1
        super().__init__(ui_scale(pygame.Rect(rect)))

    def clear_view(self):
        for widget in self.widgets:
            widget.kill()
        self.widgets.clear()
        self.actions.clear()

    def text(self, rect, value, *, style='#text_box_30_horizleft', rich=False):
        body = UITextBoxTweaked(value if rich else escape(str(value)).replace('\n', '<br>'),
                                ui_scale(pygame.Rect(rect)), object_id=style,
                                manager=MANAGER, container=self)
        self.widgets.append(body)
        return body

    def control(self, rect, label, action, *, tooltip=None, enabled=True):
        widget = button(rect, label, self, tooltip)
        self.widgets.append(widget)
        self.actions[widget] = action
        if not enabled:
            widget.disable()
        return widget

    def tab_bar(self, names, selected, select, width):
        styles = (ButtonStyles.MENU_LEFT, *(ButtonStyles.MENU_MIDDLE for _ in names[1:-1]),
                  ButtonStyles.MENU_RIGHT)
        self.tabs = {}
        for index, (name, style) in enumerate(zip(names, styles)):
            size = (width, 30)
            widget = UISurfaceImageButton(
                ui_scale(pygame.Rect((20 + width * index, 56), size)), name, get_button_dict(style, size),
                object_id=f'@buttonstyles_{style.value}', manager=MANAGER, container=self,
            )
            self.widgets.append(widget)
            self.tabs[name] = widget
            self.actions[widget] = lambda key=name: select(key)
            if name == selected:
                widget.disable()

    def visible_rows(self, rows, per_page, y):
        self.pages = max(1, (len(rows) + per_page - 1) // per_page)
        self.page = min(self.page, self.pages - 1)
        middle = self.logical_width // 2
        for x, icon, tooltip, delta in ((middle - 83, Icon.ARROW_LEFT, 'Previous page', -1),
                                        (middle + 49, Icon.ARROW_RIGHT, 'Next page', 1)):
            size = (34, 34)
            widget = UISurfaceImageButton(
                ui_scale(pygame.Rect((x, y), size)), icon, get_button_dict(ButtonStyles.ICON, size),
                object_id='@buttonstyles_icon', manager=MANAGER, container=self, tool_tip_text=tooltip,
            )
            self.widgets.append(widget)
            self.actions[widget] = lambda change=delta: self.turn_page(change)
            if not 0 <= self.page + delta < self.pages:
                widget.disable()
        self.text((middle - 43, y, 86, 34), f'{self.page + 1} / {self.pages}',
                  style='#text_box_30_horizcenter')
        return rows[self.page * per_page:(self.page + 1) * per_page]

    def turn_page(self, delta):
        if 0 <= self.page + delta < self.pages:
            self.page += delta
            self.draw()

    def read_page(self, delta):
        self.turn_page(delta)

    def scroll_report_or_turn_page(self, delta):
        rail = self.body.scroll_bar
        if rail is not None and rail.visible_percentage < 1:
            end = 1 - rail.visible_percentage
            target = max(0, min(end, rail.start_percentage + delta * rail.visible_percentage))
            if abs(target - rail.start_percentage) > .0001:
                rail.set_scroll_from_start_percentage(target)
                return
        previous = self.page
        self.turn_page(delta)
        if delta < 0 and self.page != previous:
            journal_ui.restore_reading_position(self.body, 1)

    def handle_key(self, event):
        if not journal_ui.keyboard_enabled(event):
            return False
        if event.key == pygame.K_ESCAPE:
            self.kill()
            return True
        if event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.read_page(-1 if event.key == pygame.K_PAGEUP else 1)
            return True
        if self.tabs and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            names = tuple(self.tabs)
            current = next(i for i, name in enumerate(names) if not self.tabs[name].is_enabled)
            step = -1 if event.key == pygame.K_LEFT else 1
            self.actions[self.tabs[names[(current + step) % len(names)]]]()
            return True
        if event.key in (pygame.K_TAB, pygame.K_RETURN, pygame.K_KP_ENTER):
            controls = [widget for widget in self.actions if widget.visible and widget.is_enabled]
            if not controls:
                return False
            focused = next((widget for widget in controls if widget.is_focused), None)
            if event.key == pygame.K_TAB:
                direction = -1 if getattr(event, 'mod', 0) & pygame.KMOD_SHIFT else 1
                index = controls.index(focused) if focused is not None else (-1 if direction > 0 else 0)
                if focused is not None:
                    focused.unselect()
                widget = controls[(index + direction) % len(controls)]
                restore_focus(widget)
                widget.select()
                return True
            if focused is not None:
                self.actions[focused]()
                return True
        return False

    def process_event(self, event):
        if getattr(event, '_ww_clan_records_key', False):
            return True
        if not self.visible:
            return False
        if event.type == pygame.KEYDOWN and self.handle_key(event):
            event._ww_clan_records_key = True
            return True
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element in self.actions:
            if event.ui_element.is_enabled:
                self.actions[event.ui_element]()
            return True
        return super().process_event(event)


class ClanRecordsWindow(RecordsWindow):
    logical_width = 720

    def __init__(self, owner, *, resume=None, stats=False):
        self.entry = '_ww_stats_button' if stats else '_ww_clan_button'
        self.owner, self.clan, self.player = owner, game.clan, game.clan.your_cat
        self.group, self.residence = player_clan.current(self.clan)
        self.resident_groups = residence_groups(Cat.all_cats, self.player)
        self.labels = residence_labels(self.clan)
        self.areas = sorted(self.resident_groups,
                            key=lambda key: (key != self.group, self.area_name(key).casefold()))
        self.area, self.mode, self.measure = 0, 'Clan stats' if stats else 'Overview', 'Experience'
        self.rankings = {}
        self.other_records = other_clan_records(self.clan)
        super().__init__((40, 70, self.logical_width, 555))
        if resume:
            self.mode, self.area, self.measure, self.page, position, child = resume
            self.area = min(self.area, max(0, len(self.areas) - 1))
        self.draw()
        if resume:
            if self.body is not None:
                journal_ui.restore_reading_position(self.body, position)
            if child:
                kind, state = child
                if kind == 'journal':
                    self._ww_journal_window = RecordsJournal(self, resume=state[-1])
                elif kind == 'history':
                    record = next((row for row in self.other_records if row['group'] == state[0]), None)
                    if record is not None:
                        self.open_history(record, resume=state[1:])
                elif kind == 'murder':
                    from .murders_ui import open_ledger
                    open_ledger(self, resume=state)
                elif kind == 'murder_error':
                    from .murders_ui import MurderLoadError
                    self._ww_murders = MurderLoadError(self)
                elif kind == 'expedition':
                    self.open_expedition_history(resume=state)

    def area_name(self, key):
        return self.labels.get(key, 'Unaffiliated ' + key.removeprefix('unassigned-'))

    def reading_state(self):
        child = None
        if (state := journal_ui.capture_display(self)) is not None:
            child = ('journal', state)
        elif (history := getattr(self, '_ww_other_history', None)) is not None:
            child = ('history', history.reading_state())
        elif (ledger := getattr(self, '_ww_murders', None)) is not None:
            child = ('murder', ledger.reading_state()) if hasattr(ledger, 'reading_state') else ('murder_error', None)
        elif (archive := getattr(self, '_ww_expedition_history', None)) is not None:
            child = ('expedition', archive.reading_state())
        position = journal_ui.reading_position(self.body) if self.body is not None else 0
        return self.mode, self.area, self.measure, self.page, position, child

    def choose_mode(self, mode):
        if mode != self.mode:
            self.mode, self.page = mode, 0
            self.draw()

    def choose_area(self, delta):
        self.area += delta
        self.page = 0
        self.draw()

    def choose_measure(self, measure):
        self.measure, self.page = measure, 0
        self.draw()

    def open_profile(self, identifier):
        cat = Cat.all_cats.get(identifier)
        if cat is None or cat.faded:
            return
        switch_set_value(Switch.cat, identifier)
        game.last_screen_forProfile = self.owner.name
        self.owner.change_screen(GameScreen.PROFILE)
        self.kill()

    def cat_link(self, rect, identifier, name, *, details=None):
        label = shorten_text_to_fit(name, rect[2] - 20, 16, font_type='clangen')
        cat = Cat.all_cats.get(identifier)
        return self.control(rect, label, lambda: self.open_profile(identifier),
                            tooltip=details or (name if label != name else None),
                            enabled=cat is not None and not cat.faded)

    def open_history(self, record, *, resume=None):
        from .other_clan_ui import open_history
        open_history(self, record, resume=resume)

    def open_journal(self):
        self._ww_journal_window = RecordsJournal(self)

    def open_ledger(self):
        from .murders_ui import open_ledger
        open_ledger(self)

    def has_expedition_history(self):
        selected = getattr(getattr(game, '_wilder_worlds_runtime', None), 'selected', ())
        return 'beyond-the-borders' in selected and self.group is not None

    def open_expedition_history(self, *, resume=None):
        if self.has_expedition_history() and getattr(self, '_ww_expedition_history', None) is None:
            from .expedition_history_ui import ExpeditionHistory
            self._ww_expedition_history = ExpeditionHistory(self, resume=resume)

    def draw(self):
        self.clear_view()
        self.body = None
        self.pages = 1
        title = 'Clan records'
        if self.residence is not None:
            title += ' - ' + self.area_name(self.group)
        heading = shorten_text_to_fit(title, 640, 20)
        heading_box = self.text((20, 11, 680, 38), f'<b>{escape(heading)}</b>',
                                style='#text_box_30_horizcenter', rich=True)
        if heading != title:
            heading_box.set_tooltip(escape(title))
        self.tab_bar(('Overview', 'Clan stats', 'Residents', 'Rankings', 'Other clans'),
                     self.mode, self.choose_mode, 136)
        if self.mode == 'Clan stats':
            self.draw_stats()
        elif self.mode == 'Overview':
            self.draw_overview()
        elif self.mode == 'Other clans':
            self.draw_other_clans()
        elif self.areas:
            self.draw_area()
        else:
            self.text((20, 117, 680, 50), 'There are no recorded cats.')
        self.journal_button = self.control((565, 496, 135, 30), 'Journal', self.open_journal)

    def draw_stats(self):
        from scripts.screens.ClanSettingsScreen import clan_totals
        from wilder_worlds_core import feature_ui as ui

        from scripts.clan_package.settings import get_clan_setting

        totals = clan_totals()
        show_queens = (get_clan_setting("queen role", default=False)
                       or int(totals["queens"]) or int(totals["queensapps"]))
        sections = (
            ("Clan life", (("Living cats", "living"), ("Warriors", "warriors"),
                           ("Apprentices", "apps"), ("Elders", "elders"), ("Kits", "kits"))),
            ("Other roles", (("Medicine cats", "medcats"), ("Medicine apprentices", "medcatapps"),
                             ("Mediators", "mediators"), ("Mediator apprentices", "mediatorapps"),
                             ("Queens", "queens"), ("Queen’s apprentices", "queensapps"))),
            ("Afterlife", (("StarClan", "starclan"), ("Dark Forest", "darkforest"),
                           ("Unknown residence", "unknownresidence"), ("Faded cats", "faded"))),
        )
        for i, (heading, pairs) in enumerate(sections):
            panel = ui.inset(self, (20 + 230 * i, 120, 220, 318), fill="#d1c4ab")
            self.widgets.append(panel)
            ui.text(panel, (6, 12, 208, 35), f"<b>{heading}</b>", centered=True)
            for j, (label, key) in enumerate(pairs):
                if key in ("queens", "queensapps") and not show_queens:
                    continue
                y = 58 + j * 40
                ui.text(panel, (6, y, 177, 39), label)
                ui.text(panel, (182, y, 36, 35), f"<b>{totals[key]}</b>", centered=True)
        self.control((20, 496, 170, 30), "Achievements", self.achievements)

    def achievements(self):
        self.kill()
        self.owner.change_screen(GameScreen.ACHIEVEMENTS)

    def draw_overview(self):
        rows = []
        if self.group is not None:
            living = [cat for cat in Cat.all_cats.values() if cat.moons >= 0 and member(cat, self.group)]
            age, fraction = clan_age_parts(self.clan, Cat.all_cats)
            rows.append(f'Clan age {age}{fraction} | {len(living)} living Clan members')
            for rank in ('leader', 'deputy'):
                cat = official(Cat, self.clan, self.group, rank)
                rows.append(f'{rank.capitalize()}: {cat.name if cat is not None else "None recorded"}')
            medics = ', '.join(str(cat.name) for cat in living if cat.status.rank.is_any_medicine_rank())
            rows.append('Medicine cats and apprentices: ' + (medics or 'None recorded'))
        rows.append(f'Total recorded cats: {sum(map(len, self.resident_groups.values()))}')
        rows.extend(f'{self.area_name(key)}: {len(self.resident_groups[key])}' for key in self.areas)
        self.body = self.text((20, 111, 680, 360), '\n\n'.join(rows))
        self.ledger_button = self.control((20, 496, 170, 30), 'Murder Ledger', self.open_ledger)
        if self.has_expedition_history():
            self.expedition_history_button = self.control(
                (255, 496, 200, 30), 'Expedition reports', self.open_expedition_history,
                tooltip='Read expedition reports for your Clan.',
            )

    def draw_area(self):
        key = self.areas[self.area]
        members = self.resident_groups[key]
        self.area_previous = self.control((20, 105, 120, 30), 'Previous area',
                                         lambda: self.choose_area(-1), enabled=self.area > 0)
        self.area_next = self.control((580, 105, 120, 30), 'Next area', lambda: self.choose_area(1),
                                     enabled=self.area + 1 < len(self.areas))
        label = f'{self.area_name(key)} | {len(members)} recorded cats'
        self.text((148, 105, 424, 45), label, style='#text_box_30_horizcenter')
        if self.mode == 'Residents':
            for index, cat in enumerate(self.visible_rows(members, 8, 419)):
                x, y = 20 + index % 2 * 345, 151 + index // 2 * 64
                details = f'{cat.name} | {cat.status.rank} | {cat.moons} moons'
                if not cat.faded:
                    sprite = UISpriteButton(ui_scale(pygame.Rect(x, y, 50, 50)), cat.sprite,
                                            cat_id=cat.ID, manager=MANAGER, container=self,
                                            tool_tip_text=str(cat.name))
                    self.widgets.extend((sprite.button, sprite.image))
                    self.actions[sprite.button] = lambda identifier=cat.ID: self.open_profile(identifier)
                self.cat_link((x + 55, y + 1, 265, 30), cat.ID, str(cat.name), details=details)
                self.text((x + 55, y + 32, 265, 28), f'{cat.status.rank} | {cat.moons} moons',
                          style='#text_box_22_horizleft')
            return
        if key not in self.rankings:
            self.rankings[key] = area_rankings(members)
        rankings = self.rankings[key]
        self.measures = {}
        for index, measure in enumerate(rankings):
            self.measures[measure] = self.control((20 + index % 4 * 171, 148 + index // 4 * 37, 160, 30),
                measure, lambda selected=measure: self.choose_measure(selected), enabled=measure != self.measure)
        rows = rankings[self.measure]
        if not rows:
            self.text((20, 232, 680, 55), 'No matching records in this area.')
        for index, row in enumerate(self.visible_rows(rows, 3, 419)):
            y = 228 + index * 59
            self.cat_link((20, y, 210, 30), row.cat_id, row.name)
            self.text((240, y, 460, 51), row.detail)
        if self.measure in ('Respect', 'Like', 'Trust', 'Dislike'):
            self.text((20, 468, 515, 50), 'Rankings use recorded opinions within this area.',
                      style='#text_box_22_horizleft')

    def draw_other_clans(self):
        self.clan_links = {}
        for index, record in enumerate(self.visible_rows(self.other_records, 4, 419)):
            y = 111 + index * 74
            name = record['name']
            label = shorten_text_to_fit(name, 188, 16, font_type='clangen')
            widget = self.control((20, y, 210, 30), label, lambda row=record: self.open_history(row),
                                  tooltip=f'View recorded mentions of {name}')
            self.clan_links[widget] = record
            detail = f"{record['standing'].capitalize()} ({record['relations']})"
            duration = record['war_duration']
            if duration is not None:
                detail += ' | ' + ('At war' if duration == 0 else
                                   f"At war for {duration} {'moon' if duration == 1 else 'moons'}")
            detail += '\n' + ', '.join(record['temperament'])
            self.text((242, y, 458, 62), detail)
        if not self.other_records:
            self.text((20, 111, 680, 60), 'No other Clans are recorded for this Clan.')

    def kill(self):
        from .murders_ui import close as close_ledger
        from .other_clan_ui import close as close_history
        close_ledger(self)
        close_history(self)
        journal_ui.close(self)
        if (archive := getattr(self, '_ww_expedition_history', None)) is not None:
            archive.kill()
        active = getattr(self.owner, '_ww_clan_window', None) is self
        if active:
            self.owner._ww_clan_window = None
        super().kill()
        if active:
            restore_focus(getattr(self.owner, self.entry, None))


class RecordsJournal(journal_ui.JournalWindow):
    def __init__(self, owner, *, resume=None):
        self.suspended = suspend_parents(owner)
        try:
            super().__init__(owner, resume=resume)
        except Exception:
            if getattr(self, 'window_element_container', None) is not None:
                GameWindow.kill(self)
            resume_parents(self.suspended)
            raise

    def kill(self):
        active = getattr(self.owner, '_ww_journal_window', None) is self
        super().kill()
        resume_parents(self.suspended)
        self.suspended = []
        if active:
            restore_focus(self.owner.journal_button)
