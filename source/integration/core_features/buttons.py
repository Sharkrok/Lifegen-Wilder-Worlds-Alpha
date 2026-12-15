import pygame
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.generate_button import get_button_dict, ButtonStyles
def button(rect, text, container=None, tooltip=None):
    return UISurfaceImageButton(ui_scale(pygame.Rect(rect)), text, get_button_dict(ButtonStyles.SQUOVAL, rect[2:]), manager=MANAGER, container=container, object_id='@buttonstyles_squoval', tool_tip_text=tooltip)
