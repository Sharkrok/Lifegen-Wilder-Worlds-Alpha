import logging
import os.path
from typing import TYPE_CHECKING

import ujson

from scripts.game_structure.game.settings import (
    game_settings_save,
    game_setting_get,
    game_setting_set,
)
from scripts.game_structure.game.switches import switch_get_value, Switch
from scripts.housekeeping.datadir import get_save_dir

if TYPE_CHECKING:
    from scripts.screens.Screens import Screens

from math import floor
from typing import Optional, Tuple

import pygame
import pygame_gui

from scripts.game_structure.ui_manager import UIManager
from scripts.ui.generate_screen_scale_json import scaled_theme_stream

logger = logging.getLogger(__name__)


offset = (0, 0)
screen_x = 800
screen_y = 700
screen_scale = 1
game_screen_size = (800, 700)
MANAGER: Optional[pygame_gui.UIManager] = None
screen: Optional[pygame.Surface] = None
curr_variable_dict = {}
_display_confirmation = None

display_change_in_progress = False  # this acts as a lock to ensure we don't end up in a loop of fullscreen changes


def set_display_mode(
    fullscreen=None,
    source_screen: Optional["Screens"] = None,
    show_confirm_dialog=True,
    ingame_switch=True,
):
    global display_change_in_progress

    # if we're already in the process of changing the display
    if display_change_in_progress:
        return

    global offset
    global screen_x
    global screen_y
    global screen_scale
    global game_screen_size
    global screen
    global MANAGER
    global curr_variable_dict
    global _display_confirmation

    display_change_in_progress = True

    previous_fullscreen = screen is not None and bool(screen.get_flags() & pygame.FULLSCREEN)
    old_offset = offset
    old_scale = screen_scale
    mouse_pos = pygame.mouse.get_pos()

    if fullscreen is None:
        fullscreen = game_setting_get("fullscreen")

    with open("resources/screen_config.json", "r", encoding="utf-8") as read_config:
        screen_config = ujson.load(read_config)

    if source_screen is not None:
        curr_variable_dict = source_screen.display_change_save()
        supplies = _ww_capture_supplies(MANAGER) if ingame_switch and MANAGER is not None else None

    if fullscreen:
        display_sizes = pygame.display.get_desktop_sizes()  # the primary display
        screen_config["fullscreen_display"] = (
            screen_config["fullscreen_display"]
            if screen_config["fullscreen_display"] < len(display_sizes)
            else 0
        )
        display_size = display_sizes[screen_config["fullscreen_display"]]
        # display_size = [3840, 2160]

        determine_screen_scale(display_size[0], display_size[1])

        screen = pygame.display.set_mode(
            display_size, pygame.FULLSCREEN, display=screen_config["fullscreen_display"]
        )
        offset = (
            floor((display_size[0] - screen_x) / 2),
            floor((display_size[1] - screen_y) / 2),
        )
        game_screen_size = (screen_x, screen_y)
    else:
        offset = (0, 0)
        screen_x = 800
        screen_y = 700
        screen_scale = 1
        game_screen_size = (800, 700)
        screen = pygame.display.set_mode((screen_x, screen_y))
    game_screen_size = (screen_x, screen_y)

    if source_screen is None or MANAGER is None:
        MANAGER = load_manager((screen_x, screen_y), offset, scale=screen_scale)
    else:
        # generate new theme
        MANAGER.get_theme().load_theme(scaled_theme_stream(screen_scale))

    finalize_rebuild = None
    if source_screen is not None:
        import scripts.screens.screens_core.screens_core

        MANAGER.set_window_resolution(game_screen_size)
        MANAGER.set_offset(offset)
        scripts.screens.screens_core.screens_core.rebuild_bgs()
        if old_scale != screen_scale:
            from scripts.screens import all_screens
            import scripts.screens.screens_core.screens_core

            rebuild_state = curr_variable_dict.copy()
            prepare = getattr(source_screen, "display_change_prepare_rebuild", None)
            if ingame_switch and prepare is not None:
                prepare(rebuild_state)
            if not show_confirm_dialog:
                game_settings_save(currentscreen=source_screen)
            source_screen.exit_screen()

            if fullscreen:
                mouse_pos = (mouse_pos[0] * screen_scale) + offset[0], mouse_pos[
                    1
                ] * screen_scale + offset[1]
            else:
                mouse_pos = (
                    (mouse_pos[0] - old_offset[0]) / old_scale,
                    (mouse_pos[1] - old_offset[1]) / old_scale,
                )

            MANAGER.clear_and_reset()
            MANAGER.set_window_resolution(game_screen_size)
            MANAGER.set_offset(offset)
            pygame.mouse.set_pos(mouse_pos)

            all_screens.rebuild_all_screens()

            scripts.screens.screens_core.screens_core.rebuild_core()
            from scripts import debug_console

            debug_console.debug_mode.rebuild_console()

            screen_name = source_screen.name.replace(" ", "_")
            new_screen: "Screens" = all_screens.get_screen(screen_name)
            rebuild = getattr(new_screen, "display_change_rebuild", None)
            if ingame_switch and rebuild is not None:
                rebuild(rebuild_state)
            else:
                new_screen.screen_switches()
            if ingame_switch:
                finalize_rebuild = getattr(new_screen, "display_change_finalize_rebuild", None)
                new_screen.display_change_load(curr_variable_dict)
            if supplies is not None:
                _ww_restore_supplies(supplies)
        elif (button := getattr(source_screen, "fullscreen_toggle", None)) is not None:
            mode = "windowed" if fullscreen else "fullscreen"
            button.set_tooltip(f"buttons.toggle_fullscreen_{mode}", text_kwargs={"screentext": mode})
    if curr_variable_dict is not None and show_confirm_dialog:
        from scripts.screens import all_screens

        new_screen: "Screens" = all_screens.get_screen(
            switch_get_value(Switch.cur_screen).replace(" ", "_")
        )
        new_screen.display_change_load(curr_variable_dict)

    # preloading the associated fonts
    if not MANAGER.ui_theme.get_font_dictionary().check_font_preloaded(
        f"notosans_bold_aa_{floor(11 * screen_scale)}"
    ):
        MANAGER.preload_fonts(
            [
                {
                    "name": "notosans",
                    "point_size": floor(11 * screen_scale),
                    "style": "bold",
                },
                {
                    "name": "notosans",
                    "point_size": floor(13 * screen_scale),
                    "style": "bold",
                },
                {
                    "name": "notosans",
                    "point_size": floor(15 * screen_scale),
                    "style": "bold",
                },
                {
                    "name": "notosans",
                    "point_size": floor(13 * screen_scale),
                    "style": "italic",
                },
                {
                    "name": "notosans",
                    "point_size": floor(15 * screen_scale),
                    "style": "italic",
                },
                {
                    "name": "notosans",
                    "point_size": floor(17 * screen_scale),
                    "style": "bold",
                },  # this is only used on the allegiances screen?
                {
                    "name": "clangen",
                    "point_size": floor(18 * screen_scale),
                    "style": "regular",
                },
            ]
        )

    display_change_in_progress = False
    if source_screen is not None and show_confirm_dialog:
        from scripts.ui.windows.confirm_display_change import (
            ConfirmDisplayChangesWindow,
        )

        _display_confirmation = ConfirmDisplayChangesWindow(
            source_screen=source_screen, previous_fullscreen=previous_fullscreen
        )

    pygame_gui.core.utility.set_default_manager(MANAGER)
    if finalize_rebuild is not None:
        finalize_rebuild(rebuild_state)


def determine_screen_scale(x, y):
    global screen_scale, screen_x, screen_y, offset, game_screen_size

    if game_setting_get("fullscreen scaling"):
        scalex = (x - 20) // 80
        scaley = (y - 20) // 70

        screen_scale = min(scalex, scaley) / 10

        screen_x = 800 * screen_scale
        screen_y = 700 * screen_scale
    else:
        # this means screen scales in multiples of 200 x 175 which has a reasonable tradeoff for crunch
        scalex = x // 200
        scaley = y // 175
        screen_scale = min(scalex, scaley) / 4
        screen_x = 800 * screen_scale
        screen_y = 700 * screen_scale

    offset = (
        floor((x - screen_x) / 2),
        floor((y - screen_y) / 2),
    )
    game_screen_size = (screen_x, screen_y)


def handle_display_confirmation_event(event):
    window = _display_confirmation
    if window is None:
        return False
    if event.type == pygame.KEYDOWN:
        window.process_event(event)
        return True
    if event.type == pygame.QUIT:
        window.reject_changes()
    return False


def toggle_fullscreen(
    fullscreen: Optional[bool] = None,
    source_screen: Optional["Screens"] = None,
    show_confirm_dialog: bool = True,
    ingame_switch: bool = True,
):
    """
    Swap between fullscreen modes. Wraps the necessary game save to store the new value.
    :param fullscreen: Can be used to override the toggle to an explicit value. Leave as None to simply toggle.
    :param source_screen: Screen requesting the fullscreen toggle.
    :param show_confirm_dialog: True to show the confirm changes dialog, default True. Does nothing if source_screen is None.
    :param ingame_switch: Whether this was triggered by a user. Default True
    :return:
    """
    if display_change_in_progress or _display_confirmation is not None:
        return
    if getattr(source_screen, "display_change_blocked", False):
        return

    # if we're already in the process of changing the display, do nothing
    if fullscreen is None:
        fullscreen = not game_setting_get("fullscreen")

    game_setting_set("fullscreen", fullscreen)
    if source_screen is None or not show_confirm_dialog:
        game_settings_save()

    set_display_mode(
        fullscreen=fullscreen,
        source_screen=source_screen,
        show_confirm_dialog=show_confirm_dialog,
        ingame_switch=ingame_switch,
    )


def load_manager(res: Tuple[int, int], screen_offset: Tuple[int, int], scale: float):
    global MANAGER
    if MANAGER is not None:
        MANAGER = None

    try:
        with open(
            get_save_dir() + "/settings.json", "r", encoding="utf-8"
        ) as read_file:
            settings_data = ujson.loads(read_file.read())
    except FileNotFoundError:
        return

    from scripts.game_structure.localization import has_lang_config

    translation_paths = []
    languages = []
    for root, dirs, files in os.walk(os.path.join("resources", "lang")):
        for directory in dirs:
            if has_lang_config(directory):
                languages.append(directory)
                translation_paths.append(os.path.join(root, directory))
        break

    # update old settings data from pre-localization
    if settings_data["language"] not in languages:
        settings_data["language"] = "en"
        game_setting_set("language", "en")
        with open(
            get_save_dir() + "/settings.json", "w", encoding="utf-8"
        ) as write_file:
            new_settings = ujson.dumps(settings_data, ensure_ascii=False, indent=4)
            write_file.write(new_settings)
            del new_settings

    # initialize pygame_gui manager, and load themes

    manager = UIManager(
        res,
        screen_offset,
        scale,
        None,
        enable_live_theme_updates=False,
        starting_language=settings_data["language"],
        translation_directory_paths=translation_paths,
    )

    manager.add_font_paths(
        font_name="notosans",
        regular_path="resources/fonts/NotoSans-Medium.ttf",
        bold_path="resources/fonts/NotoSans-ExtraBold.ttf",
        italic_path="resources/fonts/NotoSans-MediumItalic.ttf",
        bold_italic_path="resources/fonts/NotoSans-ExtraBoldItalic.ttf",
    )
    manager.add_font_paths(
        font_name="clangen", regular_path="resources/fonts/clangen.ttf"
    )

    manager.get_theme().load_theme(scaled_theme_stream(scale))
    manager.get_theme().load_theme("resources/theme/themes/dark.json")

    return manager


def _ww_capture_supplies(manager):
    from scripts.ui.windows.freshkill import FreshkillManagementWindow
    from scripts.ui.windows.herbs import HerbManagementWindow

    stack = manager.get_window_stack().get_full_stack()
    top = stack[-1] if stack else None
    if isinstance(top, HerbManagementWindow):
        kind, view, selection = "herbs", "log", None
    elif isinstance(top, FreshkillManagementWindow):
        kind, view = "freshkill", top.open_view
        cats = top.feed_view_elements["cat_list"]
        selection = cats.current_page, tuple(cats.selected)
    else:
        return None
    rail = getattr(top.log, "scroll_bar", None) if view == "log" else None
    scroll = rail.start_percentage if rail is not None else 0
    return kind, view, selection, scroll


def _ww_restore_supplies(state):
    from scripts.ui.windows.freshkill import FreshkillManagementWindow
    from scripts.ui.windows.herbs import HerbManagementWindow

    kind, view, selection, scroll = state
    if kind == "herbs":
        window = HerbManagementWindow()
    else:
        page, selected = selection
        window = FreshkillManagementWindow(feed_page=page)
        window._ww_restore_feed_selection(selected)
        if view != "feed":
            window.close_views()
            if view == "log":
                window.create_log_view()
            else:
                window.create_tactic_view()
    rail = getattr(window.log, "scroll_bar", None) if view == "log" else None
    if rail is not None:
        rail.set_scroll_from_start_percentage(scroll)
