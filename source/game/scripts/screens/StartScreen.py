# pylint: disable=line-too-long
"""

This file contains:
  The start screen,
  The switch clan screen,
  The settings screen,
  And the statistics screen.



"""  # pylint: enable=line-too-long

import os
import platform
import subprocess
import traceback
import random
from html import escape

import pygame
import pygame_gui
from pygame_gui.core import ObjectID

from scripts.cat.cats import Cat
from scripts.game_structure import image_cache, game, constants
from scripts.game_structure.game.settings import game_settings_load, game_setting_get
from ..ui.elements.image_button import UIImageButton
from ..ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.windows.changelog import ChangelogWindow
from scripts.ui.windows.save_error import is_open as _ww_save_error_open
from wilder_worlds_core.manual_save import reload_before_continue
from scripts.housekeeping.datadir import open_data_dir, open_url
from ..housekeeping.quit_game import quit_game
from ..ui.scale import ui_scale, ui_scale_dimensions
from .Screens import Screens
from .enums import GameScreen
from ..game_structure.screen_settings import MANAGER
from ..game_structure.game.switches import switch_get_value, Switch
from ..housekeeping.datadir import get_cache_dir
from ..housekeeping.version import get_version_info
from ..ui.generate_button import get_button_dict, ButtonStyles



class StartScreen(Screens):
    

    """
    TODO: DOCS
    """
    def __init__(self, name=None):
        super().__init__(name)
        self.warning_label = None
        self.social_buttons = {}
        self.error_open = False

    def choose_random_menu(self, folder_path):
        """This will choose a random menu to display from the menus folder."""
        files = os.listdir(folder_path)
        png_files = [file for file in files if file.endswith('.png')]

        if png_files:
            chosen_file = random.choice(png_files)
            return "resources/menus/" + chosen_file
        else:
            return "resources/images/menu.png"

    def handle_event(self, event):
        """This is where events that occur on this page are handled.
        For the pygame_gui rewrite, button presses are also handled here."""
        if event.type == pygame_gui.UI_TEXT_BOX_LINK_CLICKED:
            if event.link_target.startswith("https://"):
                import webbrowser
                webbrowser.open(event.link_target)
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            self.mute_button_pressed(event)
            screens = {
                self.continue_button: GameScreen.CAMP,
                self.switch_clan_button: GameScreen.SWITCH_CLAN,
                self.new_clan_button: GameScreen.MAKE_CLAN,
                self.settings_button: GameScreen.SETTINGS,
            }
            if event.ui_element in screens and not self.error_open:
                target = screens[event.ui_element]
                if target != GameScreen.CAMP or not reload_before_continue(game):
                    self.change_screen(target)
            elif event.ui_element == self.open_data_directory_button:
                open_data_dir()
                return
            elif event.ui_element == self.closebtn:
                self.error_box.kill()
                self.error_label.kill()
                self.error_gethelp.kill()
                self.closebtn.kill()
                self.open_data_directory_button.kill()
                self.error_open = False
            elif event.ui_element == self.quit:
                quit_game(savesettings=False, clearevents=False)
            elif event.ui_element == self.social_buttons["discord_button"]:
                open_url('https://discord.gg/26ccZuJUK')
            elif event.ui_element == self.social_buttons["tumblr_button"]:
                open_url("https://officialclangen.tumblr.com/")
            elif event.ui_element == self.social_buttons["twitter_button"]:
                open_url("https://twitter.com/OfficialClangen")
        elif event.type == pygame.KEYDOWN and game_setting_get("keybinds"):
            if (
                event.key == pygame.K_RETURN or event.key == pygame.K_SPACE
            ) and self.continue_button.is_enabled and not reload_before_continue(game):
                self.change_screen(GameScreen.CAMP)

    
    
    
    
    

    # def on_use(self):
    #     """
    #     TODO: DOCS
    #     """
    #     super().on_use()
    def exit_screen(self):
        
        
        """
        TODO: DOCS
        """
        # Button murder time.
        self.continue_button.kill()
        self.switch_clan_button.kill()
        self.new_clan_button.kill()
        self.settings_button.kill()
        self.error_label.kill()
        self.warning_label.kill()
        self.quit.kill()
        self.closebtn.kill()
        self.warning_label_background.kill()
        for btn in self.social_buttons:
            self.social_buttons[btn].kill()

    def reload_errors(self):
        if switch_get_value(Switch.error_message):
            self.continue_button.disable()
            error_text = "screens.start.error_text"
            traceback_text = ""
            if switch_get_value(Switch.traceback):
                print("Traceback:")
                print(switch_get_value(Switch.traceback))
                traceback_text = "<br><br>" + escape(
                    "".join(
                        traceback.format_exception(
                            switch_get_value(Switch.traceback),
                            switch_get_value(Switch.traceback),
                            switch_get_value(Switch.traceback).__traceback__,
                        )
                    )
                )  # pylint: disable=line-too-long
            from wilder_worlds_core.player_controls import load_error_message
            readable = load_error_message(switch_get_value(Switch.error_message), switch_get_value(Switch.traceback))
            self.error_label.set_text(
                error_text,
                text_kwargs={
                    "error": escape(readable),
                    Switch.traceback: traceback_text,
                },
            )
            self.error_box.show()
            self.error_label.show()
            self.error_gethelp.show()
            self.open_data_directory_button.show()

            if get_version_info().is_sandboxed:
                self.open_data_directory_button.hide()

            self.closebtn.show()

            self.error_open = True
        else:
            if game.clan is not None:
                self.continue_button.enable()
            self.error_box.hide()
            self.error_label.hide()
            self.error_gethelp.hide()
            self.open_data_directory_button.hide()

            if get_version_info().is_sandboxed:
                self.open_data_directory_button.hide()

            self.closebtn.hide()

            self.error_open = False

    def screen_switches(self):
        

        """
        TODO: DOCS
        """
        super().screen_switches()
        if game.event_editing:
            game.event_editing = False

        # LG
        bg = pygame.image.load(self.choose_random_menu("resources/menus")).convert()

        if game_setting_get("dark mode"):
            bg.fill(
                constants.CONFIG["theme"]["fullscreen_background"]["dark"][
                    "mainmenu_tint"
                ],
                bg.get_rect(),
                pygame.BLEND_MULT,
            )
        self.add_bgs(
            {"mainmenu_bg": bg},
        )
        self.set_bg("mainmenu_bg")

        # Make those unslightly menu button hide away
        self.hide_menu_buttons()
        Screens.show_mute_buttons()

        # Create buttons

        self.continue_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((70, 310), (200, 30))),
            "buttons.continue",
            image_dict=get_button_dict(ButtonStyles.MAINMENU, (200, 30)),
            object_id="@buttonstyles_mainmenu",
            manager=MANAGER,
        )
        self.switch_clan_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((70, 15), (200, 30))),
            "buttons.switch_clan",
            image_dict=get_button_dict(ButtonStyles.MAINMENU, (200, 30)),
            object_id="@buttonstyles_mainmenu",
            manager=MANAGER,
            anchors={"top_target": self.continue_button},
        )
        self.new_clan_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((70, 15), (200, 30))),
            "buttons.new_clan",
            image_dict=get_button_dict(ButtonStyles.MAINMENU, (200, 30)),
            object_id="@buttonstyles_mainmenu",
            manager=MANAGER,
            anchors={"top_target": self.switch_clan_button},
        )
        self.settings_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((70, 15), (200, 30))),
            "buttons.settings_info",
            image_dict=get_button_dict(ButtonStyles.MAINMENU, (200, 30)),
            object_id="@buttonstyles_mainmenu",
            manager=MANAGER,
            anchors={"top_target": self.new_clan_button},
        )
        self.quit = UISurfaceImageButton(
            ui_scale(pygame.Rect((70, 15), (200, 30))),
            "buttons.quit",
            image_dict=get_button_dict(ButtonStyles.MAINMENU, (200, 30)),
            object_id="@buttonstyles_mainmenu",
            manager=MANAGER,
            anchors={"top_target": self.settings_button},
        )
        self.social_buttons["twitter_button"] = UIImageButton(
            ui_scale(pygame.Rect((12, 647), (40, 40))),
            "",
            object_id="#twitter_button",
            manager=MANAGER,
            tool_tip_text="screens.start.tooltip_twitter",
        )
        self.social_buttons["tumblr_button"] = UIImageButton(
            ui_scale(pygame.Rect((5, 647), (40, 40))),
            "",
            object_id="#tumblr_button",
            manager=MANAGER,
            tool_tip_text="screens.start.tooltip_tumblr",
            anchors={"left_target": self.social_buttons["twitter_button"]},
        )

        self.social_buttons["discord_button"] = UIImageButton(
            ui_scale(pygame.Rect((7, 647), (40, 40))),
            "",
            object_id="#discord_button",
            manager=MANAGER,
            tool_tip_text="screens.start.tooltip_discord",
            anchors={"left_target": self.social_buttons["tumblr_button"]},
        )
        errorimg = image_cache.load_image(
            "resources/images/errormsg.png"
        ).convert_alpha()

        self.error_box = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((130, 150), (590, 400))),
            pygame.transform.scale(errorimg, ui_scale_dimensions((590, 400))),
            manager=MANAGER,
        )

        self.error_box.disable()

        self.error_label = pygame_gui.elements.UITextBox(
            "",
            ui_scale(pygame.Rect((137, 185), (385, 360))),
            object_id="#text_box_22_horizleft",
            starting_height=1,
            manager=MANAGER,
        )

        self.error_gethelp = pygame_gui.elements.UITextBox(
            'Having trouble opening your Clan? Share the error and a screenshot in the <a href="https://discord.gg/26ccZuJUK">Wilder Worlds Discord</a>.',  # pylint: disable=line-too-long
            ui_scale(pygame.Rect((527, 215), (175, 300))),
            object_id="#text_box_22_horizleft",
            starting_height=3,
            manager=MANAGER,
        )

        self.open_data_directory_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((527, 511), (178, 30))),
            "buttons.open_data_directory",
            get_button_dict(ButtonStyles.SQUOVAL, (178, 30)),
            object_id="@buttonstyles_squoval",
            manager=MANAGER,
            # Layer 2 and repositioned so hover affect works.
            starting_height=2,
            tool_tip_text="Opens the data directory. "
            "This is where save files "
            "and logs are stored.",
        )

        self.closebtn = UIImageButton(
            ui_scale(pygame.Rect((693, 215), (22, 22))),
            "",
            # Hover affect works, and now allows it to be clicked more easily.
            starting_height=2,
            object_id="#exit_window_button",
            manager=MANAGER,
        )

        self.error_box.hide()
        self.error_label.hide()
        self.error_gethelp.hide()
        self.open_data_directory_button.hide()
        self.closebtn.hide()

        if game_setting_get("show_changelog") and not _ww_save_error_open():
            show_changelog = True
            lastCommit = "0000000000000000000000000000000000000000"
            if os.path.exists(f"{get_cache_dir()}/changelog_popup_shown"):
                with open(
                    f"{get_cache_dir()}/changelog_popup_shown", encoding="utf-8"
                ) as read_file:
                    lastCommit = read_file.readline()
                    if lastCommit == 'WW-ALPHA-0.1.10-HF1-2026.12.22':
                        # LG
                        # commented out bc it no worky
                        # if show_popup:
                        #     UpdateAvailableWindow(show_checkbox=True)
                        show_changelog = False

            # if update_available:
            #     self.update_button.visible = 1
            if show_changelog:
                ChangelogWindow()
                with open(
                    f"{get_cache_dir()}/changelog_popup_shown", "w", encoding="utf-8"
                ) as write_file:
                    write_file.write('WW-ALPHA-0.1.10-HF1-2026.12.22')

        self.warning_label_background = UISurfaceImageButton(
            ui_scale(pygame.Rect((50, 601), (700, 32))),
            "",
            get_button_dict(ButtonStyles.ROUNDED_RECT, (700, 32)),
            object_id="@buttonstyles_rounded_rect",
            manager=MANAGER
        )
        self.warning_label_background.disable()
        self.warning_label = pygame_gui.elements.UITextBox(
            "Warning: this game includes descriptions of gore, violence, murder, kit death, and animal abuse",
            ui_scale(pygame.Rect((0, 600), (800, 40))),
            object_id=ObjectID("#text_box_30_horizcenter", "#dark"),
            manager=MANAGER,
            anchors={
                "left": "left",
                "right": "right",
            },
        )
        self.warning_label.text_horiz_alignment = "center"
        self.warning_label.rebuild()

        if game.clan is not None and switch_get_value(Switch.error_message) == "":
            self.continue_button.enable()
        else:
            self.continue_button.disable()

        saved_clans = switch_get_value(Switch.clan_list) or []
        if saved_clans and (game.clan is None or any(name != game.clan.name for name in saved_clans)):
            self.switch_clan_button.enable()
        else:
            self.switch_clan_button.disable()

        self.reload_errors()

        if game.clan is not None:
            key_copy = tuple(Cat.all_cats.keys())
            for x in key_copy:
                if x not in game.clan.clan_cats:
                    game.clan.remove_cat(x)

        # LOAD settings
        game_settings_load()

from wilder_worlds_core.feature_routes import install as _install_feature_routes
_install_feature_routes('start-screen.extensions', StartScreen)

from integration.core_features.lifegen_import_ui import install_start as install_import
install_import(StartScreen, allow_lifegen_import=False)

from integration.core_features.menu_native import install as _ww_core_menu_layout
_ww_core_menu_layout(StartScreen)

from integration.core_features.menu_artwork import install as _ww_menu_artwork
_ww_menu_artwork(StartScreen)

from wilder_worlds_core.player_guide import install as _ww_player_guide
_ww_player_guide(StartScreen, main=True)
