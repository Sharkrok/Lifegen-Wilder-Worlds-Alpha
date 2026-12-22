from html import escape
import pygame
import pygame_gui
from scripts.ui.windows.window_base_class import GameWindow
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import ButtonStyles, get_button_dict
from scripts.ui.scale import ui_scale
from scripts.game_structure.screen_settings import MANAGER
from .leadership_journey import KEY


class JourneyNotice(GameWindow):
    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(140, 195, 520, 300)))
        self.owner = owner
        pygame_gui.elements.UITextBox(
            "Leadership journey",
            ui_scale(pygame.Rect(15, 10, 490, 38)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizcenter",
        )
        text = "Your leadership journey is planned for the next weekly skip. You and a medicine-cat escort must both be fit to travel. Your ceremony and lives will follow the journey."
        pygame_gui.elements.UITextBox(
            escape(text),
            ui_scale(pygame.Rect(20, 60, 480, 150)),
            manager=MANAGER,
            container=self,
            object_id="#text_box_30_horizleft",
        )
        self.dismiss = UISurfaceImageButton(
            ui_scale(pygame.Rect(200, 240, 120, 30)),
            "Close",
            get_button_dict(ButtonStyles.SQUOVAL, (120, 30)),
            manager=MANAGER,
            container=self,
            object_id="@buttonstyles_squoval",
        )

    def process_event(self, event):
        if super().process_event(event):
            return True
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element == self.dismiss
        ):
            self.kill()
            return True
        return False

    def kill(self):
        self.owner._ww_leadership_notice = None
        return super().kill()


def close(owner):
    window = getattr(owner, "_ww_leadership_notice", None)
    if window is not None:
        window.kill()


def notify(owner, cat, game):
    if (
        cat is game.clan.your_cat
        and (cat.history.beginning or {}).get(KEY, {}).get("outcome") == "queued"
    ):
        close(owner)
        owner._ww_leadership_notice = JourneyNotice(owner)
