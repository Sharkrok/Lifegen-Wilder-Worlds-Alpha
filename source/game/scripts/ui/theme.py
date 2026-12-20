from pygame_gui.core import ObjectID

from scripts.game_structure.game import game_setting_get


def get_text_box_theme(theme_name=None):

    if game_setting_get("dark mode"):
        return ObjectID("#dark", theme_name)
    else:
        return theme_name
