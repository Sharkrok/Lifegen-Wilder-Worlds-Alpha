import i18n
from wilder_worlds_core.save_labels import catalogue as _ww_save_catalogue, label as _ww_save_label, details as _ww_save_details
import logging
from math import ceil
import ujson
import pygame
import pygame_gui
from pygame_gui.core import ObjectID
from pygame_gui.elements import UIImage
# for lifegen
import os
import ujson
from scripts.housekeeping.datadir import get_save_dir
from ..cat.enums import CatRank
import scripts.game_structure.screen_settings
from scripts.clan import Clan
from scripts.game_structure import game
from scripts.housekeeping.datadir import get_save_dir
from ..ui.elements.image_button import UIImageButton
from ..ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.windows.delete_check import CheckDeletionWindow
from ..ui.theme import get_text_box_theme
from ..ui.scale import ui_scale, ui_scale_dimensions, ui_scale_offset, ui_scale_value
from .Screens import Screens
from .enums import GameScreen
from .screens_core.screens_core import rebuild_top_menu_buttons, rebuild_core
from ..game_structure.game.save_load import read_clans
from ..game_structure.game.settings import game_setting_get
from ..game_structure.game.switches import Switch, switch_set_value
from ..game_structure.screen_settings import MANAGER
from ..ui.generate_button import get_button_dict, ButtonStyles
from ..ui.icon import Icon
logger = logging.getLogger(__name__)

class SwitchClanScreen(Screens):
    

    """
    TODO: DOCS
    """
    def handle_event(self, event):
        
        """
        TODO: DOCS
        """
        if self._ww_delete_confirmation is not None and self._ww_delete_confirmation.alive():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'):
                self._ww_delete_confirmation.kill()
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            self.mute_button_pressed(event)
            if event.ui_element == self.main_menu:
                self.change_screen(GameScreen.START)
            elif event.ui_element == self.next_page_button:
                self.page += 1
                self.update_page()
            elif event.ui_element == self.previous_page_button:
                self.page -= 1
                self.update_page()
            else:
                if event.ui_element in self.delete_buttons[self.page]:
                    index = self.delete_buttons[self.page].index(event.ui_element)
                    self.open_delete_confirmation(self.clan_name[self.page][index])
                    return
                if event.ui_element in self.clan_buttons[self.page]:
                    index = self.clan_buttons[self.page].index(event.ui_element)
                    self.change_screen(GameScreen.START)
                    Clan.switch_clans(self.clan_name[self.page][index], False)
                    # rebuild to update menu scheme differences between game modes
                    rebuild_core()
        elif event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
            if event.key == pygame.K_ESCAPE:
                self.change_screen(GameScreen.START)

    def exit_screen(self):
        
        """
        TODO: DOCS
        """
        if self._ww_delete_confirmation is not None and self._ww_delete_confirmation.alive():
            self._ww_delete_confirmation.kill()
        self._ww_delete_confirmation = None
        self.main_menu.kill()
        del self.main_menu
        self.current_clan.kill()
        del self.current_clan
        self.clans_frame.kill()
        del self.clans_frame
        # del self.screen  # No need to keep that in memory.
        for page in self.your_cat_buttons:
            for button in page:
                button.kill()
                del button  # pylint: disable=modified-iterating-list
        for page in self.clan_buttons:
            for button in page:
                button.kill()
                del button  # pylint: disable=modified-iterating-list
        for page in self.delete_buttons:
            for button in page:
                button.kill()
                del button  # pylint: disable=modified-iterating-list
        self.next_page_button.kill()
        del self.next_page_button
        self.previous_page_button.kill()
        del self.previous_page_button
        self.page_number.kill()
        del self.page_number
        self.clan_buttons = [[]]
        self.delete_buttons = [[]]
        self.clan_name = [[]]
        self.your_cat_buttons = [[]]

    def screen_switches(self):
        
        """
        TODO: DOCS
        """
        super().screen_switches()
        self.set_bg('default', 'mainmenu_bg')
        self.show_mute_buttons()
        self.screen = pygame.transform.scale(pygame.image.load('resources/images/clan_saves_frame.png').convert_alpha(), ui_scale_dimensions((220, 368)))
        self.main_menu = UISurfaceImageButton(ui_scale(pygame.Rect((25, 25), (153, 30))), 'buttons.main_menu', get_button_dict(ButtonStyles.SQUOVAL, (153, 30)), manager=MANAGER, object_id='@buttonstyles_squoval', starting_height=1)
        self.current_clan = pygame_gui.elements.UITextBox('screens.switch_clan.current_clan', ui_scale(pygame.Rect((0, 90), (600, 80))), object_id=get_text_box_theme('#text_box_30_horizcenter'), manager=MANAGER, anchors={'centerx': 'centerx'}, text_kwargs={'clan': game.clan.displayname if game.clan else '', 'clan_id': game.clan.name if game.clan else '', 'count': 1 if game.clan else 0})
        self._ww_delete_confirmation = None
        self._ww_delete_identity = None
        self.clan_list = read_clans() or []
        switch_set_value(Switch.clan_list, self.clan_list)
        self._ww_save_labels = _ww_save_catalogue(get_save_dir(), self.clan_list)
        self.clan_buttons = [[]]
        self.clan_name = [[]]
        self.clan_display_names = [[]]
        self.delete_buttons = [[]]
        self.your_cat_buttons = [[]]
        # cursed math o clock!
        # i am exceedingly sorry for this abomination
        core_frame_dimensions = 375 - 49
        core = ceil(ui_scale_value(core_frame_dimensions) / 8) * 8
        item_height = core / 8
        clan_frame_height = core + ui_scale_value(49)
        self.clans_frame = UIImage(pygame.Rect(ui_scale_offset((0, 151)), (ui_scale_value(220), clan_frame_height)), self.screen, anchors={'centerx': 'centerx'}, starting_height=0)
        self.clans_frame.disable()
        for clan in self.clan_list:
            if game.clan is not None and clan == game.clan.name:
                continue
            if len(self.clan_buttons[-1]) == 8:
                self.clan_buttons.append([])
                self.clan_name.append([])
                self.clan_display_names.append([])
                self.delete_buttons.append([])
                self.your_cat_buttons.append([])
            clan_age = 0
            you = None
            try:
                # LIFEGEN: grabbing mc names for QOL display -------------------
                clan_json_path = f'{get_save_dir()}/{clan}clan.json'
                if os.path.exists(clan_json_path):
                    with open(clan_json_path, 'r') as read_file:
                        clan_json = ujson.loads(read_file.read())
                        you = clan_json['your_cat']
                        clan_age = clan_json['clanage']
            except:
                pass
            clan_cats_json_path = f'{get_save_dir()}/{clan}/clan_cats.json'
            your_name = ''
            try:
                if os.path.exists(clan_cats_json_path):
                    with open(clan_cats_json_path, 'r') as read_file:
                        clan_cats_json = ujson.loads(read_file.read())
                    for item in clan_cats_json:
                        if item['ID'] == you:
                            # if theres a better way to do this Keep it to yourself
                            if isinstance(item['status'], dict):
                                rank = item['status']['group_history'][-1]['rank']
                            else:
                                rank = item['status']
                            if rank in [CatRank.KITTEN, CatRank.NEWBORN]:
                                suffix = 'kit'
                            elif rank in [CatRank.APPRENTICE, CatRank.QUEENS_APPRENTICE, CatRank.MEDIATOR_APPRENTICE, CatRank.MEDICINE_APPRENTICE]:
                                suffix = 'paw'
                            elif rank == CatRank.LEADER:
                                suffix = 'star'
                            else:
                                suffix = item['name_suffix']
                            your_name = item['name_prefix'] + suffix
                            break
            except Exception as e:
                print('Error finding save information:', e)
            # ---------------------------------------------------------------------
            self.clan_name[-1].append(clan)
            save = self._ww_save_labels[clan]
            self.clan_display_names[-1].append(save['name'])
            label = _ww_save_label(i18n.t('general.clan', name=save['name']), save)
            self.clan_buttons[-1].append(UISurfaceImageButton(pygame.Rect((0, 0) if len(self.clan_buttons[-1]) % 8 != 0 else ui_scale_offset((0, 190)), (ui_scale_value(200), item_height)), '', get_button_dict(ButtonStyles.DROPDOWN, (200, item_height / scripts.game_structure.screen_settings.screen_scale)), text_kwargs={}, object_id=ObjectID('#text_box_34_horizcenter_vertcenter', '#dark'), manager=MANAGER, anchors={'centerx': 'centerx', 'top_target': self.clan_buttons[-1][-1]} if len(self.clan_buttons[-1]) % 8 != 0 else {'centerx': 'centerx'}))
            self.set_save_button_label(self.clan_buttons[-1][-1], label)
            if your_name != '' and clan_age != '':
                tooltext = f'<b>{your_name}</b><br>Clan age: {clan_age} moons'
            else:
                print("Can't find info for", clan + 'Clan')
                tooltext = None
            tooltext = (tooltext + '<br>' if tooltext else '') + _ww_save_details(clan, self._ww_save_labels[clan])
            self.your_cat_buttons[-1].append(UIImageButton(pygame.Rect((ui_scale_value(513), -0.59 * (item_height + ui_scale_value(22))), ui_scale_dimensions((34, 34))), '', object_id='#help_button', manager=MANAGER, starting_height=2, tool_tip_text=tooltext if tooltext else None, anchors={'top_target': self.clan_buttons[-1][-1]}))
            # welcome to another bit of jank that I am embarrassed to put my name to!
            self.delete_buttons[-1].append(UIImageButton(pygame.Rect((ui_scale_value(470), -0.5 * (item_height + ui_scale_value(22))), ui_scale_dimensions((22, 22))), '', object_id='#exit_window_button', manager=MANAGER, starting_height=2, anchors={'top_target': self.clan_buttons[-1][-1]}))
        self.next_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((456, 540), (34, 34))), Icon.ARROW_RIGHT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', manager=MANAGER)
        self.previous_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((310, 540), (34, 34))), Icon.ARROW_LEFT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon')
        self.page_number = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((0, 540), (110, 35))), object_id=get_text_box_theme('#text_box_30_horizcenter'), manager=MANAGER, anchors={'left': 'left', 'right': 'right', 'left_target': self.previous_page_button, 'right_target': self.next_page_button})
        self.page = 0
        self.update_page()

    def set_save_button_label(self, button, label):
        # The delete control starts 70 native pixels to the right of row center.
        width = ui_scale_value(132)
        if button.font.size(label)[0] > width:
            low, high = 0, len(label)
            while low < high:
                mid = (low + high + 1) // 2
                if button.font.size(label[:mid] + '...')[0] <= width:
                    low = mid
                else:
                    high = mid - 1
            label = label[:low] + '...'
        button.set_text(label)

    def open_delete_confirmation(self, clan_id):
        save = self._ww_save_labels[clan_id]
        name = save['name']
        label = _ww_save_label(i18n.t('general.clan', name=name), save) if save['tag'] else None
        self._ww_delete_identity = self.delete_confirmation_identity(clan_id)
        self._ww_delete_confirmation = CheckDeletionWindow(self.change_screen, clan_id, name, display_label=label)

    def delete_confirmation_identity(self, clan_id):
        try:
            folder = os.stat(os.path.join(get_save_dir(), clan_id), follow_symlinks=False)
        except OSError:
            return None
        return (folder.st_dev, folder.st_ino, folder.st_ctime_ns, folder.st_mtime_ns, self._ww_save_labels[clan_id].copy())

    def display_change_prepare_rebuild(self, state):
        state['save_page'] = self.page
        rows = self.clan_name[self.page]
        state['save_anchor'] = rows[0] if rows else None
        window = self._ww_delete_confirmation
        if window is not None and window.alive():
            state['delete_target'] = window.clan_name
            state['delete_identity'] = self._ww_delete_identity

    def display_change_rebuild(self, state):
        self.screen_switches()
        page_by_save = {clan_id: index for index, rows in enumerate(self.clan_name) for clan_id in rows}
        fallback = min(state['save_page'], len(self.clan_name) - 1)
        self.page = page_by_save.get(state['save_anchor'], fallback)
        target = state.get('delete_target')
        identity = state.get('delete_identity')
        restore_prompt = (
            target in page_by_save and identity is not None
            and identity == self.delete_confirmation_identity(target)
        )
        if restore_prompt:
            self.page = page_by_save[target]
        self.update_page()
        if restore_prompt:
            self.open_delete_confirmation(target)

    def update_page(self):
        
        """
        TODO: DOCS
        """
        if self.page == 0:
            self.previous_page_button.disable()
        else:
            self.previous_page_button.enable()
        if self.page >= len(self.clan_buttons) - 1:
            self.next_page_button.disable()
        else:
            self.next_page_button.enable()
        self.page_number.set_text(f'Page {self.page + 1} of {len(self.clan_buttons)}')
        for page in self.clan_buttons:
            for button in page:
                button.hide()
        for page in self.delete_buttons:
            for button in page:
                button.hide()
        # LG
        for page in self.your_cat_buttons:
            for button in page:
                button.hide()
        # ---
        for button in self.clan_buttons[self.page]:
            button.show()
        for button in self.delete_buttons[self.page]:
            button.show()
        # LG
        for button in self.your_cat_buttons[self.page]:
            button.show()

    # ---
    def on_use(self):
        
        """
        TODO: DOCS
        """
        super().on_use()

from wilder_worlds_core.save_selector_ui import install as _ww_saved_clan_cards
_ww_saved_clan_cards(SwitchClanScreen,game)
