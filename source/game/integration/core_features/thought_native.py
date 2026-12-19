"""Keep native thought navigation behind Core modal windows."""
from functools import wraps
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.switches import Switch,switch_get_value
from scripts.ui.windows.window_base_class import GameWindow
from . import thought_links


def install_profile(cls,game):
    if cls.__dict__.get('_ww_core_thought_links',False):return
    thought_links.install_profile(cls,game)
    original=cls.handle_event
    @wraps(original)
    def handle(self,event):
        thought_link=(event.type==pygame_gui.UI_TEXT_BOX_LINK_CLICKED and
            getattr(event,'ui_element',None) is getattr(self,'profile_elements',{}).get('cat_thought'))
        linked_back=(event.type==pygame_gui.UI_BUTTON_START_PRESS and
            getattr(event,'ui_element',None) is getattr(self,'back_button',None) and
            bool(getattr(self,'_ww_thought_navigation',None)))
        if (thought_link or linked_back) and (switch_get_value(Switch.window_open) or
                any(isinstance(window,GameWindow) and window.alive() and window.visible
                    for window in MANAGER.get_sprite_group())):return
        return original(self,event)
    cls.handle_event=handle
    cls._ww_core_thought_links=True
