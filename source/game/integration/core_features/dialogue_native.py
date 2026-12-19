"""Native actor links respect the Core's existing modal windows."""
from functools import wraps
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.game_structure.game.switches import Switch, switch_get_value
from scripts.ui.windows.window_base_class import GameWindow
from . import dialogue_integrity


def install_screen(cls, game):
    if cls.__dict__.get('_ww_core_dialogue_links', False):
        return
    dialogue_integrity.install_screen(cls, game)
    original=cls.handle_event
    @wraps(original)
    def handle(self,event):
        if (event.type==pygame_gui.UI_TEXT_BOX_LINK_CLICKED
                and getattr(event,'ui_element',None) is getattr(self,'dialogue_box',None)
                and (switch_get_value(Switch.window_open)
                     or any(isinstance(window,GameWindow) and window.alive() and window.visible
                            for window in MANAGER.get_sprite_group()))):
            return
        return original(self,event)
    cls.handle_event=handle
    cls._ww_core_dialogue_links=True
