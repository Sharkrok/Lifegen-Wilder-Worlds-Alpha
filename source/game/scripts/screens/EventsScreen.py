from expansions.echoes_and_embers import encounter_ui as _ww_embers_encounter_ui
from expansions.echoes_of_the_clans import native_ui as _ww_gathering_ui
from wilder_worlds_core import hearing_ui as _ww_hearing_ui
from integration.quarter_moon.events_ui import install as _ww_week_install_events_ui
from math import ceil
from typing import Dict
import i18n
import pygame
import pygame_gui
from scripts.cat.cats import Cat
from scripts import events
from scripts.events import Single_Event
from scripts.game_structure import image_cache, constants
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value, switch_set_dict_value
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.modified_scrolling_container import UIModifiedScrollingContainer
from scripts.ui.elements.id_image_button import IDImageButton
from scripts.ui.elements.cat_button import CatButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.sprite_button import UISpriteButton
from scripts.screens.screens_core.screens_core import rebuild_moon_n_season_indicator
from scripts.ui.elements.save_button import UISaveButton
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.windows.game_over import GameOverWindow
from scripts.screens.Screens import Screens
from scripts.screens.enums import GameScreen
from scripts.ui.generate_box import BoxStyles, get_box
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.icon import Icon
from scripts.clan_package.clan_symbols import clan_symbol_sprite
from scripts.ui.theme import get_text_box_theme
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.ui.scale import ui_scale, ui_scale_dimensions, ui_scale_value, ui_scale_offset
# LG
from scripts.cat.enums import CatRank
import random
from scripts.ui.windows.death_window import DeathScreen
from scripts.ui.windows.pick_path import PickPath
from scripts.ui.windows.choose_deputy import ChooseDeputyWindow
from scripts.clan_package.get_clan_cats import get_living_clan_cat_count

class EventsScreen(Screens):
    current_display = 'all events'
    selected_display = 'all events'
    current_page = 1
    current_page_amount = 0
    page_chunks = []
    all_events = ''
    ceremony_events = ''
    birth_death_events = ''
    relation_events = ''
    health_events = ''
    other_clans_events = ''
    misc_events = ''
    display_text = '<center>See which events are currently happening in the Clan.</center>'
    display_events = []
    tabs = ['all events', 'patrols', 'gatherings', 'ceremonies', 'births & deaths', 'relationships', 'health', 'other clans', 'miscellaneous']

    def __init__(self, name):
        super().__init__(name)
        self.events_thread = None
        self.event_screen_container = None
        self.clan_info = {}
        self.timeskip_button = None
        self.full_event_display_container = None
        self.events_frame = None
        self.event_buttons = {}
        self.page_control = {}
        self.alert = {}
        self.event_display = None
        self.event_display_containers = []
        self.event_display_boxes = []
        self.cat_profile_buttons = []
        self.involved_cat_container = None
        self.involved_cat_buttons = []
        # LIFEGEN -----------------------
        self.fave_filter_elements = {}
        self.selected_fave_filter = []
        self.you = None
        self.death_button = None
        self.filters_open = False
        self.faith_toggle = False
        self.faith_toggle_button = None
        # i dont wanna split them into different dicts or anything
        self.all_filters = ['yourcat_filter', 'fave_group_1', 'fave_group_2', 'fave_group_3', 'yourcat_filter_selected', 'fave_group_1_selected', 'fave_group_2_selected', 'fave_group_3_selected']
        self.selected_filters = ['yourcat_filter_selected', 'fave_group_1_selected', 'fave_group_2_selected', 'fave_group_3_selected']
        self.unselected_filters = ['yourcat_filter', 'fave_group_1', 'fave_group_2', 'fave_group_3']
        self.faves_1 = []
        self.faves_2 = []
        self.faves_3 = []
        # -------------------------------
        # Stores the involved cat button that currently has its cat profile buttons open
        self.open_involved_cat_button = None
        self.first_opened = False

    @property
    def display_change_blocked(self):
        if _ww_active_event_choice(self) is not None:
            return True
        worker = self.events_thread
        return worker is not None and (worker.is_alive() or self.work_done.get(worker.name, False))

    def _before_time_advance(self):
        return _ww_gathering_ui.before_skip(self, game)

    def _pause_for_calendar(self):
        from integration.quarter_moon.events_ui import pause_for_calendar
        return pause_for_calendar(self, game)

    def _begin_time_advance(self):
        from wilder_worlds_core.origin_choices import refresh as origin_choice
        if origin_choice(self, game, force=True):
            return
        from wilder_worlds_core.outsider_encounters import refresh as outsider_choice
        if outsider_choice(self, game, force=True):
            return
        from wilder_worlds_core.outsider_greetings import refresh as greeting_choice
        if greeting_choice(self, game, force=True):
            return
        from wilder_worlds_core.twoleg_food_ui import refresh as food_choice
        if food_choice(self, game, force=True):
            return
        from wilder_worlds_core.mate_declaration_ui import refresh
        if refresh(self, game, force=True):
            return
        if game.clan.your_cat.dead and self._before_time_advance():
            return
        self.timeskip_button.disable()
        self.events_thread = self.loading_screen_start_work(events.one_moon)
        self.save_button.reset_save()

    def handle_event(self, event):
        if _ww_childhood_ui.handle(self, event):
            return
        choice = _ww_active_event_choice(self)
        if choice is not None:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                choice.process_event(event)
            return
        if self.display_change_blocked:
            return
        game_over = getattr(self, '_ww_game_over', None)
        if game_over is not None and game_over.alive():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'):
                game_over.kill()
            return
        if _ww_embers_encounter_ui.handle(self, event, game):
            return
        if _ww_gathering_ui.handle(self, event, game):
            return
        if _ww_hearing_ui.handle(self, event, game):
            return
        # ON HOVER
        if event.type == pygame_gui.UI_BUTTON_ON_HOVERED:
            element = event.ui_element
            if element in self.event_buttons.values():
                for ele in self.event_buttons:
                    if self.event_buttons[ele] == element:
                        x_pos = int(self.alert[ele].get_relative_rect()[0] - 10)
                        y_pos = self.alert[ele].get_relative_rect()[1]
                        self.alert[ele].set_relative_position((x_pos, y_pos))
        # ON UNHOVER
        elif event.type == pygame_gui.UI_BUTTON_ON_UNHOVERED:
            element = event.ui_element
            if element in self.event_buttons.values():
                for ele in self.event_buttons:
                    if self.event_buttons[ele] == element:
                        x_pos = int(self.alert[ele].get_relative_rect()[0] + 10)
                        y_pos = self.alert[ele].get_relative_rect()[1]
                        self.alert[ele].set_relative_position((x_pos, y_pos))
        # ON START BUTTON PRESS
        elif event.type == pygame_gui.UI_BUTTON_START_PRESS:  # this happens on start press to prevent alert movement
            element = event.ui_element
            if element in self.event_buttons.values():
                for ele, val in self.event_buttons.items():
                    if val == element:
                        self.handle_tab_switch(ele)
                        break
            self.mute_button_pressed(event)
        # ON FULL BUTTON PRESS
        elif event.type == pygame_gui.UI_BUTTON_PRESSED:  # everything else on button press to prevent blinking
            element = event.ui_element
            if element == self.timeskip_button:
                # ensure we can't run the same timeskip multiple times
                if self.events_thread is not None and self.events_thread.is_alive():
                    return
                if game.clan.your_cat.dead and game.clan.your_cat.ID in game.just_died and (not switch_get_value(Switch.continue_after_death)):
                    DeathScreen('events screen')
                    return
                elif _ww_manual_deputy.offer_manual(Cat, game):
                    self._ww_event_choice = ChooseDeputyWindow('events screen', on_skip=self._begin_time_advance)
                else:
                    # rebuild_moon_n_season_indicator(change_moon=True, visible=True)
                    self._begin_time_advance()
            elif self.death_button and event.ui_element == self.death_button:
                DeathScreen('events screen')
                return
            elif element == self.you:
                switch_set_value(Switch.cat, game.clan.your_cat.ID)
                self.change_screen(GameScreen.PROFILE)
            elif element == getattr(self, "ww_role_button", None):
                self.ww_event_role = (self.ww_event_role + 1) % len(self.ww_role_labels)
                self.ww_role_button.set_text(self.ww_role_labels[self.ww_event_role])
                self.update_events_display()
            elif element == self.faith_toggle_button:
                if self.faith_toggle is True:
                    self.faith_toggle = False
                else:
                    self.faith_toggle = True
                self.update_events_display()
                self.update_display_events_lists()
            elif 'cat_icon' in self.fave_filter_elements and element == self.fave_filter_elements['cat_icon']:
                if self.filters_open is True:
                    self.filters_open = False
                else:
                    self.filters_open = True
                self.place_fave_filters()
            elif (filter_key := next((key for key, button in self.fave_filter_elements.items() if key != 'cat_icon' and element is button), None)) is not None:
                key = filter_key.removesuffix('_selected')
                if filter_key == key:
                    self.selected_fave_filter.append(key)
                else:
                    self.selected_fave_filter.remove(key)
                switch_set_dict_value(Switch.saved_page_positions, 'all events', 1)
                switch_set_dict_value(Switch.saved_scroll_positions, 'all events', 0)
                self.handle_tab_switch('all events', is_rescale=True)
            elif event.ui_element == self.save_button.unsaved_state:
                self.save_button.save_game(current_screen=self)
            elif element in self.page_control.values():
                if element == self.page_control['first']:
                    self.current_page = 1
                elif element == self.page_control['previous']:
                    self.current_page -= 1
                elif element == self.page_control['next']:
                    self.current_page += 1
                elif element == self.page_control['last']:
                    self.current_page = self.current_page_amount
                self.update_events_display(is_page_update=True)
            elif element in self.involved_cat_buttons:
                self.make_cat_buttons(element)
            elif element in self.cat_profile_buttons:
                game._ww_event_profile_return = self.open_involved_cat_button._ww_event
                self.save_scroll_and_page_position()
                switch_set_value(Switch.cat, element.cat_id)
                self.change_screen(GameScreen.PROFILE)
            else:
                self.save_scroll_and_page_position()
                self.menu_button_pressed(event)
        # KEYBIND CONTROLS
        elif game_setting_get('keybinds'):
            # ON PRESSING A KEY
            if event.type == pygame.KEYDOWN:
                from wilder_worlds_core.player_controls import controls
                action = controls(event)
                if action in ("previous_page", "next_page"):
                    step = -1 if action == "previous_page" else 1
                    page = max(1, min(self.current_page_amount, self.current_page + step))
                    if page != self.current_page:
                        self.current_page = page
                        self.update_events_display(is_page_update=True)
                    return
                # LEFT ARROW
                if event.key == pygame.K_LEFT:
                    self.change_screen(GameScreen.PATROL)
                # RIGHT ARROW
                elif event.key == pygame.K_RIGHT:
                    self.change_screen(GameScreen.CAMP)
                # DOWN AND UP ARROW
                elif action in ("previous_tab", "next_tab"):
                    self.handle_tab_select(pygame.K_UP if action == "previous_tab" else pygame.K_DOWN)
                # RETURN
                elif action == "open_tab":
                    self.handle_tab_switch(self.selected_display)
                # SPACE
                elif action == "save":
                    self.save_button.save_game(current_screen=self)

    def save_scroll_and_page_position(self):
        """
        Adds current event display vert scroll bar position to switches.saved_scroll_positions dict and adds current page to switches.saved_page_positions dict

        """
        bar = self.event_display.vert_scroll_bar
        position = bar.start_percentage if bar is not None and bar.visible else 0
        switch_set_dict_value(Switch.saved_scroll_positions, self.current_display, position)
        switch_set_dict_value(Switch.saved_page_positions, self.current_display, self.current_page)

    def handle_tab_select(self, event):
        # find next tab based on current tab
        current_index = self.tabs.index(self.selected_display)
        if event == pygame.K_DOWN:
            next_index = current_index + 1
            wrap_index = 0
        else:
            next_index = current_index - 1
            wrap_index = -1
        # unselect the currently selected display
        # unless it matches the current display, we don't want to mess with the state of that button
        if self.current_display != self.selected_display:
            self.event_buttons[self.selected_display].unselect()
            x_pos = int(self.alert[self.selected_display].get_relative_rect()[0] + 10)
            y_pos = self.alert[self.selected_display].get_relative_rect()[1]
            self.alert[self.selected_display].set_relative_position((x_pos, y_pos))
        # find the new selected display
        try:
            self.selected_display = self.tabs[next_index]
        except IndexError:
            self.selected_display = self.tabs[wrap_index]
        # select the new selected display
        # unless it matches the current display, we don't want to mess with the state of that button
        if self.current_display != self.selected_display:
            self.event_buttons[self.selected_display].select()
            x_pos = int(self.alert[self.selected_display].get_relative_rect()[0] - 10)
            y_pos = self.alert[self.selected_display].get_relative_rect()[1]
            self.alert[self.selected_display].set_relative_position((x_pos, y_pos))

    def handle_tab_switch(self, display_type, is_rescale=False, *, expanded_event=None):
        """
        saves current tab scroll position, removes alert, and then switches to the new tab
        """
        if not is_rescale:
            self.save_scroll_and_page_position()
        self.current_display = display_type
        self.update_list_buttons()
        if display_type == 'all events':
            self.display_events = self.all_events
        elif display_type == 'ceremonies':
            self.display_events = self.ceremony_events
        elif display_type == 'births & deaths':
            self.display_events = self.birth_death_events
        elif display_type == 'relationships':
            self.display_events = self.relation_events
        elif display_type == 'health':
            self.display_events = self.health_events
        elif display_type == 'other clans':
            self.display_events = self.other_clans_events
        elif display_type == 'miscellaneous':
            self.display_events = self.misc_events
        elif display_type == 'gatherings':
            self.display_events = self.gathering_events
            self._ww_read_gatherings = self._ww_gathering_keys
        self.alert[display_type].hide()
        self.place_fave_filters()
        self.update_events_display(expanded_event=expanded_event)
        self.update_display_events_lists()

    def screen_switches(self, *, gathering_display_state=None):
        self._ww_declaration_deferred = False
        self._ww_declaration_window = None
        super().screen_switches()
        # On first open, update display events list
        self.show_mute_buttons()
        if not self.first_opened:
            self.first_opened = True
            self.update_display_events_lists()
            self.display_events = self.all_events
        self.event_screen_container = pygame_gui.core.UIContainer(ui_scale(pygame.Rect((0, 0), (800, 700))), starting_height=1, manager=MANAGER)
        self.clan_info['symbol'] = _ww_hub_ui.emblem(game.clan, clan_symbol_sprite, MANAGER)
        # LG
        self.you = _ww_hub_ui.portrait(game.clan.your_cat, self.clan_info['symbol'], MANAGER)
        if game.clan.your_cat.moons < 0:
            self.you.hide()
        self.clan_info['heading'] = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((240, 100), (305, -1))), object_id=get_text_box_theme('#text_box_30_horizcenter'), starting_height=1, container=self.event_screen_container, manager=MANAGER)
        self.clan_info['season'] = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((230, 162), (325, -1))), object_id=get_text_box_theme('#text_box_30_horizcenter'), starting_height=1, container=self.event_screen_container, manager=MANAGER, text_kwargs={'season': i18n.t(f'general.{game.clan.current_season}')})
        self.clan_info['age'] = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((240, 132), (305, -1))), object_id=get_text_box_theme('#text_box_30_horizcenter'), starting_height=1, container=self.event_screen_container, manager=MANAGER, text_kwargs={'count': game.clan.age})
        self.timeskip_button = UISurfaceImageButton(ui_scale(pygame.Rect((248, 223), (180, 30))), 'screens.events.timeskip_button', get_button_dict(ButtonStyles.SQUOVAL, (180, 30)), object_id='@buttonstyles_squoval', starting_height=1, container=self.event_screen_container, manager=MANAGER, sound_id='timeskip')
        self.save_button = UISaveButton(position=(438, 223), container=self.event_screen_container)
        self.create_favorite_filters()
        if self.faith_toggle is True:
            icon = Icon.CAT_HEAD
        else:
            icon = Icon.STARCLAN
        self.faith_toggle_button = UISurfaceImageButton(ui_scale(pygame.Rect((30, 466), (25, 25))), icon, get_button_dict(ButtonStyles.ICON, (25, 25)), tool_tip_text='Switch between relationship and faith news', object_id='@buttonstyles_icon', starting_height=1, container=self.event_screen_container, manager=MANAGER)
        if self.current_display != 'relationships':
            self.faith_toggle_button.hide()
        self.death_button = UIImageButton(ui_scale(pygame.Rect((700, 218), (34, 34))), '', object_id='#warrior', tool_tip_text='Revive', manager=MANAGER)
        self.death_button.hide()
        if switch_get_value(Switch.continue_after_death):
            self.death_button.show()
        self.full_event_display_container = pygame_gui.core.UIContainer(ui_scale(pygame.Rect((45, 266), (700, 700))), starting_height=1, container=self.event_screen_container, manager=MANAGER)
        self.events_frame = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((161, 0), (534, 370))), get_box(BoxStyles.FRAME, (534, 370)), starting_height=8, container=self.full_event_display_container, manager=MANAGER)
        self.ww_event_role = getattr(self, "ww_event_role", 0)
        self.ww_role_labels = ("Any role", "Kits", "Apprentices", "Warriors", "Medicine", "Leaders", "Elders")
        self.ww_role_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((610, 640), (128, 32))), self.ww_role_labels[self.ww_event_role],
            get_button_dict(ButtonStyles.SQUOVAL, (128, 32)), object_id="@buttonstyles_squoval",
            container=self.event_screen_container, manager=MANAGER,
            tool_tip_text="Filter events by the current roles of cats named in them. Click to cycle.")
        y_pos = 0
        for event_type in self.tabs:
            self.event_buttons[f'{event_type}'] = UISurfaceImageButton(ui_scale(pygame.Rect((16, 19 + y_pos), (150, 30))), event_type.capitalize() if event_type in ('patrols', 'gatherings') else f'screens.events.{event_type}', get_button_dict(ButtonStyles.VERTICAL_TAB, (150, 30)), object_id='@buttonstyles_vertical_tab', starting_height=1, container=self.full_event_display_container, manager=MANAGER, anchors={'right_target': self.events_frame})
            if event_type:
                self.alert[f'{event_type}'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((10, 24 + y_pos), (4, 22))), pygame.transform.scale(image_cache.load_image('resources/images/alert_mark.png'), ui_scale_dimensions((4, 22))), container=self.full_event_display_container, object_id=f"alert_mark_{event_type.replace(' ', '_')}", manager=MANAGER, visible=False)
            y_pos += 39
        self.place_fave_filters()
        self.event_buttons[self.current_display].disable()
        self.make_event_scrolling_container()
        self.open_involved_cat_button = None
        self.update_display_events_lists()
        expanded_event = getattr(game, '_ww_event_profile_return', None)
        game._ww_event_profile_return = None
        if game.last_screen_forupdate != GameScreen.PROFILE or game.last_screen_forProfile != self.name:
            expanded_event = None
        self.update_events_display(expanded_event=expanded_event)
        self.set_disabled_menu_buttons(['events'])
        self.update_heading_text(game.clan.your_cat.status.get_group_heading_text())
        self.show_menu_buttons()
        _ww_gathering_ui.recover(self, game, display_state=gathering_display_state)
        _ww_embers_encounter_ui.attach(self, game)
        _ww_childhood_ui.attach(self, 'events')

    def reset_page_buttons(self, is_page_update=False):
        """
        Resets page button and page counter states
        :param is_page_update: Set True if page buttons do not need to be recreated.
        """
        if self.page_control and (not is_page_update):
            for ele in self.page_control.values():
                ele.kill()
            self.page_control.clear()
        if self.current_page_amount == 1:
            return
        if not is_page_update:
            x_pos = 4
            self.page_control['first'] = UISurfaceImageButton(ui_scale(pygame.Rect((255, x_pos), (34, 34))), Icon.ARROW_DOUBLELEFT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=1, container=self.event_screen_container, anchors={'top_target': self.events_frame}, manager=MANAGER)
            self.page_control['previous'] = UISurfaceImageButton(ui_scale(pygame.Rect((2, x_pos), (34, 34))), Icon.ARROW_LEFT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=1, container=self.event_screen_container, anchors={'top_target': self.events_frame, 'left_target': self.page_control['first']}, manager=MANAGER)
            self.page_control['number'] = pygame_gui.elements.UITextBox(f'{self.current_page}/{self.current_page_amount}', ui_scale(pygame.Rect((10, x_pos + 2), (-1, -1))), starting_height=1, container=self.event_screen_container, object_id=get_text_box_theme('#text_box_30_horizleft') if not game_setting_get('dark mode') else '#text_box_30_horizleft_light', anchors={'top_target': self.events_frame, 'left_target': self.page_control['previous']}, manager=MANAGER)
            self.page_control['next'] = UISurfaceImageButton(ui_scale(pygame.Rect((10, x_pos), (34, 34))), Icon.ARROW_RIGHT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=2, container=self.event_screen_container, anchors={'top_target': self.events_frame, 'left_target': self.page_control['number']}, manager=MANAGER)
            self.page_control['last'] = UISurfaceImageButton(ui_scale(pygame.Rect((2, x_pos), (34, 34))), Icon.ARROW_DOUBLERIGHT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=1, container=self.event_screen_container, anchors={'top_target': self.events_frame, 'left_target': self.page_control['next']}, manager=MANAGER)
        self.page_control['number'].set_text(f'{self.current_page}/{self.current_page_amount}')
        self.page_control['first'].enable()
        self.page_control['previous'].enable()
        self.page_control['next'].enable()
        self.page_control['last'].enable()
        if self.current_page == 1:
            self.page_control['first'].disable()
            self.page_control['previous'].disable()
        elif self.current_page == self.current_page_amount:
            self.page_control['next'].disable()
            self.page_control['last'].disable()

    def display_change_save(self) -> Dict:
        self.save_scroll_and_page_position()
        variable_dict = super().display_change_save()
        variable_dict['current_display'] = self.current_display
        variable_dict['filters_open'] = self.filters_open
        variable_dict['selected_fave_filter'] = self.selected_fave_filter.copy()
        variable_dict['embers_encounter'] = _ww_embers_encounter_ui.display_state(self)
        if self.open_involved_cat_button is not None:
            variable_dict['expanded_event'] = self.open_involved_cat_button._ww_event
        return variable_dict

    def display_change_load(self, variable_dict: Dict):
        variable_dict = variable_dict.copy()
        expanded_event = variable_dict.pop('expanded_event', None)
        embers_state = variable_dict.pop('embers_encounter', None)
        super().display_change_load(variable_dict)
        for key, value in variable_dict.items():
            try:
                setattr(self, key, value)
            except KeyError:
                continue
        self.handle_tab_switch(self.current_display, is_rescale=True, expanded_event=expanded_event)
        MANAGER.update(1)
        _ww_embers_encounter_ui.restore_display(self, game, embers_state)

    def make_event_scrolling_container(self):
        """
        kills and recreates the self.event_display container
        """
        if self.event_display:
            self.event_display.kill()
        rect = pygame.Rect(ui_scale_offset((211, 275)), (self.events_frame.rect[2] + ui_scale_value(13), self.events_frame.rect[3] - ui_scale_value(19)))
        self.event_display = UIModifiedScrollingContainer(rect, starting_height=1, manager=MANAGER, allow_scroll_y=True)
        self.events_frame.join_focus_sets(self.event_display)

    def make_cat_buttons(self, button_pressed):
        """Makes the buttons that take you to the profile."""
        previous = self.open_involved_cat_button
        self.open_involved_cat_button = None
        if self.involved_cat_container is not None:
            self.involved_cat_container.kill()
            self.involved_cat_container = None
        self.cat_profile_buttons = []
        if previous is not None and previous.alive():
            panel = previous.parent_element
            width, height = panel.get_relative_rect().size
            panel.set_dimensions((width, height - self._ww_involved_cat_extra_height))
        if previous is button_pressed:
            self._ww_refresh_involved_cat_scroll()
            return
        cats = [cat for identifier in button_pressed.ids if (cat := Cat.fetch_cat(identifier)) is not None]
        if not cats:
            self._ww_refresh_involved_cat_scroll()
            return
        self.open_involved_cat_button = button_pressed
        panel = button_pressed.parent_element
        columns, button_width, row_step = (3, 120, 38)
        grid_width = 455
        rows = (len(cats) + columns - 1) // columns
        grid_height = 36 + (rows - 1) * row_step
        self._ww_involved_cat_extra_height = ui_scale_value(grid_height) - ui_scale_value(36)
        if self._ww_involved_cat_extra_height:
            width, height = panel.get_relative_rect().size
            panel.set_dimensions((width, height + self._ww_involved_cat_extra_height))
        rect = ui_scale(pygame.Rect(0, 0, grid_width, grid_height))
        rect.topleft = (ui_scale_value(5), -button_pressed.get_relative_rect().height)
        self.involved_cat_container = UIModifiedScrollingContainer(rect, container=panel, manager=MANAGER, starting_height=3, should_grow_automatically=False, anchors={'top_target': button_pressed})
        for index, cat in enumerate(cats):
            row, column = divmod(index, columns)
            x = column * (button_width + 5)
            if len(cats) <= 2:
                x += grid_width - len(cats) * (button_width + 5) + 5
            name = str(cat.name)
            label = shorten_text_to_fit(name, 80, 13, 'clangen')
            control = CatButton(ui_scale(pygame.Rect(x, row * row_step, button_width, 34)), text=label, cat_id=cat.ID, container=self.involved_cat_container, object_id='#events_cat_profile_button', starting_height=1, manager=MANAGER, tool_tip_text=name if label != name else None)
            self.cat_profile_buttons.append(control)
        self._ww_refresh_involved_cat_scroll()

    def exit_screen(self):
        self.clan_info['symbol'].kill()
        _ww_childhood_ui.detach(self)
        choice = _ww_active_event_choice(self)
        if choice is not None:
            choice.kill()
        self._ww_event_choice = None
        self._ww_pending_milestone = None
        game_over = getattr(self, '_ww_game_over', None)
        if game_over is not None and game_over.alive():
            game_over.kill()
        self._ww_game_over = None
        _ww_embers_encounter_ui.close(self)
        _ww_gathering_ui.gs_close(game)
        _ww_hearing_ui.close(self)
        self.event_display.kill()
        self.event_screen_container.kill()
        if self.you:
            self.you.kill()
        if self.death_button:
            self.death_button.kill()
        for ele in self.fave_filter_elements:
            self.fave_filter_elements[ele].kill()
        self.fave_filter_elements = {}

    def create_favorite_filters(self):
        self.fave_filter_elements['cat_icon'] = UIImageButton(ui_scale(pygame.Rect((30, 287), (25, 25))), '', object_id='#faves_dropdown', container=self.event_screen_container, manager=MANAGER)
        height = 32
        choices = [('yourcat_filter', 'yourcat_filter', 287 - height, None)]
        # dont ask me whats going on with the math here ^^ idfk
        # page number
        choices.extend(((f'fave_group_{level}', f'fave_filter_{level}', 287 + height * level - 5, _ww_favorites.COLORS[level - 1].capitalize()) for level in _ww_favorites.LEVELS))
        open_filters = self.current_display == 'all events' and self.filters_open
        for key, theme, y, tooltip in choices:
            for selected in (False, True):
                suffix = '_selected' if selected else ''
                self.fave_filter_elements[key + suffix] = UIImageButton(ui_scale(pygame.Rect((30, y), (25, height))), '', object_id='#' + theme + suffix, tool_tip_text=tooltip, manager=MANAGER, container=self.event_screen_container, visible=int(open_filters and selected == (key in self.selected_fave_filter)))
        if self.current_display != 'all events':
            self.fave_filter_elements['cat_icon'].hide()

    def place_fave_filters(self):
        for button in self.fave_filter_elements.values():
            button.kill()
        self.fave_filter_elements.clear()
        self.create_favorite_filters()
        self.update_display_events_lists()
        self.update_events_display()

    def update_display_events_lists(self):
        """
        Categorize events from game.cur_events_list into display categories for screen
        """
        from wilder_worlds_core.afterlife_notices import repair
        repair(game.cur_events_list, Cat)
        from wilder_worlds_core.leader_event_privacy import visible_event as _ww_visible_leader_news
        _ww_leader_visible = [e for e in game.cur_events_list if _ww_visible_leader_news(e, game)]
        '\n        Categorize events from game.cur_events_list into display categories for screen\n        '
        from wilder_worlds_core.leader_event_deaths import misleading_outsider_notice
        from expansions.interwoven_fates.event_visibility import visible_event
        viewer = game.clan.your_cat
        visible_to_player = [event for event in _ww_leader_visible if visible_event(event, viewer)]
        visible_to_player = _ww_hub_reports.local_feed(self, game, Cat, visible_to_player)
        self._ww_local_events = visible_to_player
        visible = [event for event in visible_to_player if not misleading_outsider_notice(event)]
        self.all_events = [x for x in visible if 'interaction' not in x.types and ('faith' not in x.types or 'ww_faith_viewer' in getattr(x, '_ww_event_unknown_fields', {}))]
        # LIFEGEN: changing all events based on fave filters
        if self.selected_fave_filter:
            levels = {level for level in _ww_favorites.LEVELS if f'fave_group_{level}' in self.selected_fave_filter}
            cats = {cat.ID for cat in Cat.all_cats_list if cat.favourite in levels}
            if 'yourcat_filter' in self.selected_fave_filter:
                cats.add(game.clan.your_cat.ID)
            self.all_events = [event for event in self.all_events if cats.intersection(event.cats_involved)]
        self.event_display_type = self.current_display
        self.ceremony_events = [x for x in visible_to_player if 'ceremony' in x.types and x.text]
        # ----------------------------------------------------------------
        self.birth_death_events = [x for x in visible if 'birth_death' in x.types and x.text]
        self.relation_events = [x for x in visible_to_player if 'relation' in x.types and x.text]
        self.health_events = [x for x in visible_to_player if 'health' in x.types and x.text]
        self.other_clans_events = [x for x in visible_to_player if 'other_clans' in x.types]
        self.misc_events = [x for x in visible_to_player if 'misc' in x.types and x.text]
        _ww_hub_reports.categorize(self, game, Cat)

    def update_events_display(self, is_page_update=False, *, expanded_event=None):
        """
        Kills and recreates the event display, updates the clan info, sets the event display scroll position if it was
        previously saved
        :param is_page_update: Set to True if we don't need to recreate the page buttons
        """
        if not game.clan.your_cat:
            print('Are you playing a normal ClanGen save? Switch to a LifeGen save or create a new cat!')
            print('Choosing random cat to play...')
            game.clan.your_cat = random.choice(Cat.all_cats_list)
            print('Chose ' + str(game.clan.your_cat.name))
        # UPDATE CLAN INFO
        # self.clan_info["season"].set_text(f"Current season: {game.clan.current_season}")
        self.clan_info['heading'].set_text(str(game.clan.your_cat.name))
        self.clan_info['season'].set_text(f'Season: {game.clan.current_season} - Clan Age: {game.clan.age}')
        if game.clan.your_cat.moons == -1:
            self.clan_info['age'].set_text('Your age: Unborn')
        elif game.clan.your_cat.moons != 1:
            self.clan_info['age'].set_text(f'Your age: {game.clan.your_cat.moons} moons')
        elif game.clan.your_cat.moons == 1:
            self.clan_info['age'].set_text(f'Your age: {game.clan.your_cat.moons} moon')
        category_map = {'all events': self.all_events, 'ceremonies': self.ceremony_events, 'births & deaths': self.birth_death_events, 'relationships': self.relation_events, 'health': self.health_events, 'other clans': self.other_clans_events, 'miscellaneous': self.misc_events, 'patrols': self.patrol_events, 'gatherings': self.gathering_events}
        if self.current_display in category_map:
            self.display_events = category_map[self.current_display]
        if self.current_display == 'relationships':
            if self.faith_toggle is True:
                self.display_events = [x for x in self._ww_local_events if 'faith' in x.types]
            else:
                self.display_events = [x for x in self._ww_local_events if x.text and ('interaction' in x.types or 'relation' in x.types)]
        if getattr(self, "ww_event_role", 0):
            role_sets = (
                (), ("newborn", "kitten"),
                ("apprentice", "medicine cat apprentice", "mediator apprentice", "queen's apprentice", "queen apprentice"),
                ("warrior",), ("medicine cat", "medicine cat apprentice"),
                ("leader", "deputy"), ("elder",),
            )
            selected = role_sets[self.ww_event_role]
            from wilder_worlds_core.services import rank
            self.display_events = [event for event in self.display_events if any(
                identifier in Cat.all_cats and rank(Cat.all_cats[identifier]) in selected
                for identifier in event.cats_involved or ())]
        # SET UP PAGES
        if not is_page_update:
            self.current_page_amount = int(ceil(len(self.display_events) / constants.EVENTS_PER_PAGE)) if len(self.display_events) else 1
            saved_page = switch_get_value(Switch.saved_page_positions).get(self.current_display, 1)
            self.current_page = max(1, min(saved_page, self.current_page_amount))
            if self.current_page != saved_page:
                switch_set_dict_value(Switch.saved_scroll_positions, self.current_display, 0)
            self.page_chunks = [self.display_events[x:x + constants.EVENTS_PER_PAGE] for x in range(0, len(self.display_events), constants.EVENTS_PER_PAGE)]
        else:
            switch_set_dict_value(Switch.saved_scroll_positions, self.current_display, 0)
        self.reset_page_buttons(is_page_update=is_page_update)
        self.make_event_scrolling_container()
        for ele in self.event_display_containers:
            ele.kill()
        self.event_display_containers = []
        for ele in self.event_display_boxes:
            ele.kill()
        self.event_display_boxes = []
        for ele in self.cat_profile_buttons:
            ele.kill()
        self.cat_profile_buttons = []
        for ele in self.involved_cat_buttons:
            ele.kill()
        self.involved_cat_buttons = []
        self.open_involved_cat_button = None
        self.involved_cat_container = None
        # Stop if Clan is new, so that events from previously loaded Clan don't show up
        if game.clan.age == 0 and (not (getattr(game, '_ww_weekly_loop_enabled', False) and getattr(game.clan, '_ww_weekly_clock', {}).get('week', 0) > 0)):
            return
        if not self.display_events:
            return
        # and faith toggle button
        if self.faith_toggle is True:
            icon = Icon.CAT_HEAD
        else:
            icon = Icon.STARCLAN
        self.faith_toggle_button.kill()
        del self.faith_toggle_button
        self.faith_toggle_button = UISurfaceImageButton(ui_scale(pygame.Rect((30, 466), (25, 25))), icon, get_button_dict(ButtonStyles.ICON, (25, 25)), tool_tip_text='Switch between relationship and faith news', object_id='@buttonstyles_icon', starting_height=1, container=self.event_screen_container, manager=MANAGER)
        if self.current_display != 'relationships':
            self.faith_toggle_button.hide()
        else:
            self.faith_toggle_button.show()
        # -----------------------------------------------------------
        default_rect = pygame.Rect(ui_scale_offset((5, 0)), (self.event_display.get_relative_rect()[2] - ui_scale_value(10) - self.event_display.scroll_bar_width, ui_scale_value(300)))
        catbutton_rect = ui_scale(pygame.Rect((0, 0), (34, 34)))
        catbutton_rect.topright = ui_scale_offset((-10, 5))
        anchor = {'top': 'top'}
        default_color = pygame.Color(constants.CONFIG['theme'][('dark' if game_setting_get('dark mode') else 'light') + '_mode_background'])
        alternate_color = pygame.Color(87, 76, 55) if game_setting_get('dark mode') else pygame.Color(167, 148, 111)
        expanded_button = None
        for i, event_object in enumerate(self.page_chunks[self.current_page - 1]):
            if not isinstance(event_object.text, str):
                print(f'Incorrectly Formatted Event: {event_object.text}, {type(event_object)}')
                self.display_events.remove(event_object)
                continue
            display_element_container = pygame_gui.elements.UIPanel(default_rect, 5, MANAGER, container=self.event_display, element_id='event_panel', object_id='#dark' if game_setting_get('dark mode') else None, margins={'top': 0, 'bottom': 0, 'left': 0, 'right': 0}, anchors=anchor)
            self.event_display_containers.append(display_element_container)
            display_element_container.background_colour = alternate_color if i % 2 else default_color
            display_element_container.rebuild()
            # TEXT BOX
            notice = event_object.text
            words = notice.lower()
            heading = None
            if 'ceremony' in event_object.types:
                heading = 'Ceremony'
            elif 'birth_death' in event_object.types:
                heading = 'Births and deaths'
                if any(term in words for term in ('expecting kits', 'pregnant', 'expecting a litter')):
                    heading = 'Pregnancy news'
            elif 'relation' in event_object.types:
                if any(term in words for term in ('broke up', 'no longer mates', 'have separated')):
                    heading = 'Separation'
                elif any(term in words for term in ('became mates', 'become mates')):
                    heading = 'New mates'
                elif 'affair' in words:
                    heading = 'Relationship news'
                elif 'confess' in words or 'reject' in words:
                    heading = 'Courtship'
            if heading:
                notice = '<b>' + heading + '</b><br>' + notice
            display_element_event = pygame_gui.elements.UITextBox(notice, ui_scale(pygame.Rect((0, 0), (509, -1))), object_id=get_text_box_theme('#text_box_30_horizleft'), starting_height=1, container=display_element_container, manager=MANAGER, text_kwargs=getattr(event_object, 'cat_dict'), anchors={'left': 'left', 'right': 'right'})
            _ww_name_cards.set_context(display_element_event, (Cat.all_cats[i] for i in event_object.cats_involved if i in Cat.all_cats), whole=False, heard=getattr(event_object, '_ww_heard_names', None))
            self.event_display_boxes.append(display_element_event)
            if event_object.cats_involved:
                involved_cat_button = IDImageButton(catbutton_rect, Icon.CAT_HEAD, get_button_dict(ButtonStyles.ICON, (34, 34)), ids=event_object.cats_involved, layer_starting_height=3, object_id='@buttonstyles_icon', parent_element=display_element_container, container=display_element_container, manager=MANAGER, anchors={'right': 'right', 'top_target': display_element_event})
                self.involved_cat_buttons.append(involved_cat_button)
                involved_cat_button._ww_event = event_object
                if expanded_event is event_object:
                    expanded_button = involved_cat_button
            display_element_container.set_dimensions((default_rect[2], display_element_event.get_relative_rect()[3] + (involved_cat_button.get_relative_rect()[3] + ui_scale_value(10)) if event_object.cats_involved else display_element_event.get_relative_rect()[3]))
            anchor = {'top_target': display_element_container}
        del catbutton_rect
        # this HAS TO UPDATE before saved scroll position can be set
        self.event_display.scrollable_container.update(1)
        _ww_hub_reports.patrol_alert(self, game.clan.your_cat, self.page_chunks[self.current_page - 1])
        # don't ask me why we have to redefine these dimensions, we just do
        # otherwise the scroll position save will break
        self.event_display.set_dimensions((self.event_display.get_relative_rect()[2], self.event_display.get_relative_rect()[3]))
        if expanded_button is not None:
            self.make_cat_buttons(expanded_button)
        bar = self.event_display.vert_scroll_bar
        # set saved scroll position
        position = switch_get_value(Switch.saved_scroll_positions).get(self.current_display)
        if position and bar is not None and bar.visible:
            bar.set_scroll_from_start_percentage(position)
        if self.you:
            self.you.kill()
        game.clan.your_cat.pelt.rebuild_sprite = True
        if game.clan.your_cat.moons != -1:
            self.you = _ww_hub_ui.portrait(game.clan.your_cat, self.clan_info['symbol'], MANAGER)
        if game.clan.your_cat.dead and game.clan.your_cat.ID not in game.just_died and (game.clan.your_cat.moons >= 0):
            self.death_button.show()
        else:
            self.death_button.hide()

    def update_list_buttons(self):
        """
        re-enable all event tab buttons, then disable the currently selected tab
        """
        for ele in self.event_buttons:
            self.event_buttons[ele].enable()
        self.event_buttons[self.current_display].disable()

    def on_use(self):
        super().on_use()
        from wilder_worlds_core.manual_save import ReloadRequired
        try:
            self.loading_screen_on_use(self.events_thread, self.timeskip_done)
        except ReloadRequired as exc:
            name = self.events_thread.name
            self.work_done.pop(name, None)
            loading = self.loading_window.pop(name, None)
            if loading is not None:
                loading.kill()
            self.events_thread = None
            switch_set_value(Switch.windows_dict, [])
            switch_set_value(Switch.window_open, False)
            self.save_button.return_to_menu_after_failure(self, exc)
            return
        if getattr(game, '_gathering_island_scene', None):
            return
        _ww_embers_encounter_ui.refresh(self, game)
        from wilder_worlds_core.mate_declaration_ui import refresh
        refresh(self, game)
        from wilder_worlds_core.twoleg_food_ui import refresh as food_choice
        food_choice(self, game)
        from wilder_worlds_core.outsider_greetings import refresh as greeting_choice
        greeting_choice(self, game)
        from wilder_worlds_core.origin_choices import refresh as origin_choice
        origin_choice(self, game)
        from wilder_worlds_core.outsider_encounters import refresh as outsider_choice
        outsider_choice(self, game)

    def timeskip_done(self):
        """Various sorting and other tasks that must be done with the timeskip is over."""
        rebuild_moon_n_season_indicator(change_moon=True, visible=True)
        # update audio to use new season ambiance
        try:
            game.audio.check(should_fade_out=True)
        except AttributeError:
            pass
        switch_set_value(Switch.saved_scroll_positions, {})
        switch_set_value(Switch.saved_page_positions, {})
        if get_living_clan_cat_count(Cat) == 0:
            self._ww_game_over = GameOverWindow(GameScreen.EVENTS)
        self.update_display_events_lists()
        self.current_display = 'all events'
        self.event_buttons['all events'].disable()
        for tab in self.event_buttons:
            if tab != 'all events':
                self.event_buttons[tab].enable()
        if not self.all_events:
            self.all_events.append(Single_Event(i18n.t('screens.events.no_events')))
        self.display_events = self.all_events
        if self.ceremony_events:
            self.alert['ceremonies'].show()
        else:
            self.alert['ceremonies'].hide()
        if self.birth_death_events:
            self.alert['births & deaths'].show()
        else:
            self.alert['births & deaths'].hide()
        if self.relation_events:
            self.alert['relationships'].show()
        else:
            self.alert['relationships'].hide()
        if self.health_events:
            self.alert['health'].show()
        else:
            self.alert['health'].hide()
        if self.other_clans_events:
            self.alert['other clans'].show()
        else:
            self.alert['other clans'].hide()
        if self.misc_events:
            self.alert['miscellaneous'].show()
        else:
            self.alert['miscellaneous'].hide()
        # resets the alerts' x position to make sure they don't shift places over multiple moons.
        for item in self.alert.values():
            item.set_relative_position((10, item.get_relative_rect()[1]))
        self.update_events_display()
        self.timeskip_button.enable()
        _ww_childhood_ui.attach(self, 'events')

    def display_change_prepare_rebuild(self, state):
        _ww_childhood_ui.prepare(self, state)
        state['gathering_display'] = _ww_gathering_ui.capture_display(self, game)
        state['hearing_display'] = _ww_hearing_ui.capture_display(self, game)
        game_over = getattr(self, '_ww_game_over', None)
        state['game_over'] = game_over is not None and game_over.alive()

    def display_change_rebuild(self, state):
        self.screen_switches(gathering_display_state=state.get('gathering_display'))
        _ww_hearing_ui.restore_display(self, game, state.get('hearing_display'))
        if state.get('game_over') and get_living_clan_cat_count(Cat) == 0:
            self._ww_game_over = GameOverWindow(GameScreen.EVENTS)
        _ww_childhood_ui.restore(self, state)

    def _ww_refresh_involved_cat_scroll(self):
        display = self.event_display
        content = display.scrollable_container
        content.update(0)
        viewport = display.get_relative_rect()
        content_top = content.get_abs_rect().top
        content_height = max((panel.get_abs_rect().bottom for panel in self.event_display_containers)) - content_top
        display.set_scrollable_area_dimensions((viewport.width, max(viewport.height, content_height)))
_ww_week_install_events_ui(EventsScreen, game)
from integration.quarter_moon.milestone_choices import active_choice as _ww_active_event_choice
from integration.quarter_moon.milestone_choices import install as _ww_core_milestone_install
_ww_core_milestone_install(EventsScreen, game)
from wilder_worlds_core import favorites as _ww_favorites
from expansions.a_thousand_moons.ceremony_memorial_ui import install as _ww_ceremony_memorial_ui
_ww_ceremony_memorial_ui(EventsScreen, game)
from expansions.the_warriors_path.activity_ui import install as _ww_week_activity_ui
_ww_week_activity_ui(EventsScreen, 'events')
from expansions.echoes_of_the_clans.feed_ui import install as _ww_gathering_feed_controls
_ww_gathering_feed_controls(EventsScreen, Cat, game)
from wilder_worlds_core import deputy_appointments as _ww_manual_deputy
from wilder_worlds_core import childhood_ui as _ww_childhood_ui
from wilder_worlds_core import hub_reports as _ww_hub_reports
from wilder_worlds_core import hub_ui as _ww_hub_ui
from wilder_worlds_core import name_cards as _ww_name_cards

from wilder_worlds_core.player_guide import install as _ww_player_guide
_ww_player_guide(EventsScreen, main=False)

from expansions.echoes_and_embers.first_dream_ui import install as _ww_first_dream
_ww_first_dream(EventsScreen, game)

# Original LifeGen notes for source that has since changed.
# lifegen continue after death button
# Draw and disable the correct menu buttons.
# LG EDIT
# ---
# we don't need any page controls if there's only one page
# Text will be filled in later
# How much to increase the panel box size by in order to fit the catbuttons
# determine whether we need a scrollbar
# Check if the button you pressed doesn't have its cat profile buttons currently displayed.
# if it does, clear the cat profile buttons
# now check if the involved cat display is already open somewhere
# if so, shrink that back to original size
# If it doesn't have its buttons displayed, set the current open involved_cat_button to the pressed button,
# clear all other buttons, and open the cat profile buttons.
# if a scrollbar is required, update the container to be bigge enough
# true if we need a scrollbar, false otherwise
# make the cat profiles
# Shorten name if needed
# Shorten name if needed
# event display isn't put in the screen container due to lag issues
# fave filters
