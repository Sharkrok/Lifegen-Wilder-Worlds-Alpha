import i18n
import pygame
import pygame_gui

from scripts.ui.elements.save_button import UISaveButton
from scripts.game_structure.game.switches import (
    switch_get_value,
    Switch,
    switch_set_value,
)
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.screens.enums import GameScreen
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.windows.window_base_class import GameWindow
from scripts.housekeeping.quit_game import quit_game
from scripts.ui.scale import ui_scale


class SaveCheckWindow(GameWindow):
    _open_prompt = None

    @classmethod
    def active(cls):
        window = cls._open_prompt
        return window if window is not None and window.alive() else None

    def __init__(self, last_screen, is_main_menu, mm_btn):
        super().__init__(
            ui_scale(pygame.Rect((250, 200), (300, 200))),
        )

        self.last_screen = last_screen
        self.isMainMenu = is_main_menu
        self.mm_btn = mm_btn
        # adding a variable for starting_height to make sure that this menu is always on top
        top_stack_menu_layer_height = 10000
        if self.isMainMenu:
            self.main_menu_button = UISurfaceImageButton(
                ui_scale(pygame.Rect((0, 155), (152, 30))),
                i18n.t("buttons.main_menu_lower"),
                get_button_dict(ButtonStyles.SQUOVAL, (152, 30)),
                manager=MANAGER,
                object_id="@buttonstyles_squoval",
                starting_height=top_stack_menu_layer_height,
                container=self,
                anchors={"centerx": "centerx"},
            )
        else:
            self.main_menu_button = UISurfaceImageButton(
                ui_scale(pygame.Rect((0, 155), (152, 30))),
                "buttons.quit_game",
                get_button_dict(ButtonStyles.SQUOVAL, (152, 30)),
                manager=MANAGER,
                object_id="@buttonstyles_squoval",
                starting_height=top_stack_menu_layer_height,
                container=self,
                anchors={"centerx": "centerx"},
            )
        self.game_over_message = UITextBoxTweaked(
            "windows.save_check_message",
            ui_scale(pygame.Rect((20, 20), (260, -1))),
            line_spacing=1,
            object_id="#text_box_30_horizcenter",
            container=self,
        )
        self.save_button = UISaveButton(
            (0, 115),
            container=self,
            starting_height=top_stack_menu_layer_height,
            anchors={"centerx": "centerx"},
        )
        self.save_button.update_state()

        self.main_menu_button.enable()
        SaveCheckWindow._open_prompt = self

    def kill(self):
        if SaveCheckWindow._open_prompt is self:
            SaveCheckWindow._open_prompt = None
        menu_button = getattr(self, "mm_btn", None)
        if menu_button is not None and menu_button.alive():
            menu_button.enable()
        super().kill()

    def process_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.main_menu_button:
                if self.isMainMenu:
                    game.last_screen_forupdate = switch_get_value(Switch.cur_screen)
                    switch_set_value(Switch.cur_screen, GameScreen.START)
                    game.switch_screens = True
                    self.kill()
                else:
                    quit_game(savesettings=False, clearevents=False)
            elif event.ui_element == self.save_button.unsaved_state and game.clan is not None:
                self.save_button.save_game(current_screen=game.all_screens[self.last_screen])
                if game.switch_screens:
                    self.kill()
        # only allow one instance of this window
        return super().process_event(event)
