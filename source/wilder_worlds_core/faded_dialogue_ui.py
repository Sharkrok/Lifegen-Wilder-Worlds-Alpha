from html import escape
import pygame
import pygame_gui

from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale
from scripts.ui.windows.window_base_class import GameWindow


class MemoryWindow(GameWindow):
    def __init__(self, owner, name, moons, identifier):
        self.owner = owner
        self._ww_reference_id = identifier
        super().__init__(ui_scale(pygame.Rect(190, 200, 420, 220)))
        self.name_box = UITextBoxTweaked(
            escape(name),
            ui_scale(pygame.Rect(20, 25, 350, 40)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizcenter",
        )
        self.memory_box = UITextBoxTweaked(
            "This cat's memory has faded.<br>Age: " + str(moons) + " moons.",
            ui_scale(pygame.Rect(20, 78, 370, 70)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizcenter",
        )
        self.dismiss = UISurfaceImageButton(
            ui_scale(pygame.Rect(0, 165, 105, 30)),
            "buttons.back",
            get_button_dict(ButtonStyles.SQUOVAL, (105, 30)),
            manager=MANAGER,
            container=self,
            object_id="@buttonstyles_squoval",
            anchors={"centerx": "centerx"},
        )

    def process_event(self, event):
        if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE) or (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element == self.dismiss
        ):
            self.kill()
            return True
        return super().process_event(event)

    def kill(self):
        if getattr(self.owner, "_ww_faded_reference_window", None) is self:
            self.owner._ww_faded_reference_window = None
        super().kill()
