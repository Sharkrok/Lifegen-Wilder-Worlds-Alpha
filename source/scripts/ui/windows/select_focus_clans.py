from html import escape

import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.screens.enums import GameScreen
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.windows.window_base_class import GameWindow
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.ui.scale import ui_scale, ui_scale_value


class SelectFocusClansWindow(GameWindow):
    """This window allows the user to select the clans to be sabotaged, aided or raided in the focus setting."""

    def __init__(self, *, draft=None):
        super().__init__(
            ui_scale(pygame.Rect((250, 120), (300, 225))),
        )
        self.save_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((80, 180), (139, 30))),
            "windows.change_focus",
            get_button_dict(ButtonStyles.SQUOVAL, (139, 30)),
            object_id="@buttonstyles_squoval",
            container=self,
        )
        self.save_button.disable()

        targets, ready = draft if draft is not None else (game.clan.clans_in_focus, False)
        available = {clan.name for clan in game.clan.all_other_clans}
        self.selected_clans = [name for name in targets if name in available]
        if ready and self.selected_clans:
            self.save_button.enable()
        self.checkboxes = {}
        self.refresh_checkboxes()

        # Text
        self.texts = {}
        self.texts["prompt"] = pygame_gui.elements.UITextBox(
            "windows.focus_prompt",
            ui_scale(pygame.Rect((0, 5), (300, 30))),
            object_id="#text_box_30_horizcenter",
            container=self,
        )
        for row, clan in enumerate(game.clan.all_other_clans):
            name = clan.name + "clan"
            label = shorten_text_to_fit(name, 172, 15, 'resources/fonts/NotoSans-Regular.ttf')
            caption = pygame_gui.elements.UITextBox(
                escape(label),
                ui_scale(pygame.Rect(107, row * 27 + 38, 185, 25)),
                object_id="#text_box_30_horizleft_pad_0_8",
                container=self,
            )
            if label != name:
                caption.set_tooltip(escape(name), wrap_width=ui_scale_value(320))
            self.texts[clan.name] = caption

    def capture_display(self):
        return self.selected_clans.copy(), self.save_button.is_enabled

    def refresh_checkboxes(self):
        for x in self.checkboxes.values():
            x.kill()
        self.checkboxes = {}

        n = 0
        for clan in game.clan.all_other_clans:
            box_type = "@unchecked_checkbox"
            if clan.name in self.selected_clans:
                box_type = "@checked_checkbox"

            self.checkboxes[clan.name] = UIImageButton(
                ui_scale(pygame.Rect((75, n * 27 + 35), (34, 34))),
                "",
                container=self,
                object_id=box_type,
            )
            n += 1

    def process_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element == self.save_button and self.save_button.is_enabled:
                owner = game.all_screens[GameScreen.WARRIOR_DEN]
                game.clan.clans_in_focus = self.selected_clans.copy()
                owner.save_focus()
                self.kill()
                owner.exit_screen()
                owner.screen_switches()
                return True
            if event.ui_element in self.checkboxes.values():
                for clan_name, value in self.checkboxes.items():
                    if value == event.ui_element:
                        if value.object_ids[1] == "@unchecked_checkbox":
                            self.selected_clans.append(clan_name)
                        if value.object_ids[1] == "@checked_checkbox":
                            self.selected_clans.remove(clan_name)
                        self.refresh_checkboxes()
                if len(self.selected_clans) < 1 and self.save_button.is_enabled:
                    self.save_button.disable()
                if (
                    len(self.selected_clans) >= 1
                    and not self.save_button.is_enabled
                ):
                    self.save_button.enable()

        return super().process_event(event)
