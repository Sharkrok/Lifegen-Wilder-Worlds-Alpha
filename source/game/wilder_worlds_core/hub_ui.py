from html import escape


# The tabs tuck under the log frame. Only this part of each tab is visible.
_FILTER_LEFT = 71
_LOG_EDGE = 210
_FILTER_WIDTH = _LOG_EDGE - _FILTER_LEFT
NURSERY_BUTTON = (_FILTER_LEFT, 240, _FILTER_WIDTH, 26)


def symbol(world, native, size):
    import pygame
    from scripts.game_structure import game
    from .clan_relations import groups
    from .hearing_jurisdiction import current_group

    current = groups(world).get(current_group(world.your_cat, world))
    if current is not None and hasattr(current, "chosen_symbol"):
        backdrop = native(current).convert_alpha()
        backdrop.fill((255, 255, 255, 76), special_flags=pygame.BLEND_RGBA_MULT)
        return backdrop

    return pygame.Surface(size, pygame.SRCALPHA)


def emblem(world, native, manager):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.ui.scale import ui_scale

    frame = ui_scale(pygame.Rect(64, 89, 148, 148))
    artwork = symbol(world, native, frame.size)
    visible = artwork.get_bounding_rect()
    if visible:
        frame = visible.fit(frame)
        artwork = pygame.transform.scale(artwork.subsurface(visible), frame.size)
    return UIImage(frame, artwork, object_id="clan_symbol", starting_height=0, manager=manager)


def portrait(cat, logo, manager):
    from scripts.ui.elements.sprite_button import UISpriteButton
    from scripts.ui.scale import ui_scale_value

    sprite = cat.sprite
    bounds = sprite.get_bounding_rect()
    rect = logo.relative_rect.copy()
    if bounds:
        # A kit has more empty space below its paws than a warrior. Trim that
        # space before aligning the two images, keeping each pose at its own scale.
        # Leave the emblem's outline visible even behind a broad, long-haired
        # pose. Use one scale for both axes and align the paws just above its base.
        inset = min(1, ui_scale_value(139) / max(rect.size))
        scale = min(
            ui_scale_value(140) / sprite.get_height(),
            rect.width * inset * 0.79 / bounds.width,
            rect.height * inset * 0.76 / bounds.height,
        )
        rect.size = (max(1, round(bounds.width * scale)), max(1, round(bounds.height * scale)))
        rect.midbottom = logo.relative_rect.midbottom
        rect.y -= round(logo.relative_rect.height * 0.06)
        sprite = sprite.subsurface(bounds).copy()
    control = UISpriteButton(rect, sprite, cat_id=cat.ID, manager=manager)
    # Keep the whole emblem clickable even when the MC is a newborn.
    control.button.set_dimensions(logo.rect.size)
    control.button.set_relative_position(logo.relative_rect.topleft)
    return control


def header_left(menu, center):
    # Only closed tab widths count, even while a dropdown is open.
    width = sum(
        getattr(menu[key], "parent_button", menu[key]).rect.width
        for key in ("events", "supplies", "cats", "dens", "patrols")
        if key in menu
    )
    return center - width // 2


def _place(widget, x, y):
    if widget.rect.topleft != (x, y):
        widget.set_position((x, y))


def center_menu(menu):
    """Used at construction and on every page that shows the shared header."""
    from scripts.ui.scale import ui_scale_blit, ui_scale_value

    center = ui_scale_blit((400, 0))[0]
    first = menu["events"]
    _place(first, header_left(menu, center), first.rect.y)
    menu["patrols"].update_containing_rect_position()
    heading = menu["heading"]
    _place(heading, center - heading.rect.width // 2, heading.rect.y)
    season = menu["season_indicator"]
    _place(season, center + ui_scale_value(4), season.rect.y)


def arrange_menu(menu):
    from scripts.ui.scale import ui_scale_blit

    menu = ensure_sound(menu)
    center_menu(menu)
    def place(key, x, y):
        _place(menu[key], x, y)

    settings = menu["clan_settings"]
    left, top = ui_scale_blit((25, 25))
    bottom = ui_scale_blit((0, 675))[1]
    sound = menu["mute_button"].rect
    place("clan_settings", menu["allegiances"].rect.right - settings.rect.width,
          bottom - (sound.height + settings.rect.height) // 2)
    place("main_menu", left, settings.rect.top)
    place("back_to_camp", left, top)
    if settings.text != "Settings":
        settings.set_text("Settings")
    place_sound(menu)


def ensure_sound(menu):
    if any(key not in menu or not menu[key].alive()
           for key in ("mute_button", "unmute_button")):
        from scripts.screens.screens_core import screens_core

        screens_core.rebuild_mute("default")
        return screens_core.menu_buttons
    return menu


def place_sound(menu):
    from scripts.ui.scale import ui_scale_blit, ui_scale_value

    menu = ensure_sound(menu)
    left = menu["allegiances"].rect.right - menu["clan_settings"].rect.width
    bottom = ui_scale_blit((0, 675))[1]
    for key in ("mute_button", "unmute_button"):
        button = menu[key]
        if not hasattr(button, "_ww_standalone"):
            button._ww_standalone = button.rect.topleft
        _place(button, left - ui_scale_value(8) - button.rect.width, bottom - button.rect.height)


def show_sound(menu):
    from scripts.game_structure import game
    from scripts.screens.enums import GameScreen

    if ("clan_settings" in menu and "allegiances" in menu
            and (menu["clan_settings"].visible or game.current_screen in (GameScreen.CAMP, GameScreen.MED_DEN))):
        place_sound(menu)
    else:
        restore_sound(menu)


def restore_sound(menu):
    # Profile and character creation only show sound. Keep their own corners.
    for key in ("mute_button", "unmute_button"):
        button = menu.get(key)
        if hasattr(button, "_ww_standalone"):
            button.set_position(button._ww_standalone)
            del button._ww_standalone


def _center_header(screen):
    # The category tabs sit outside the log. Use the frame so they don't
    # pull the heading to the left, and leave the scrollbar out too.
    center = screen.events_frame.rect.centerx
    for label in (
        screen.clan_info["heading"],
        screen.clan_info["age"],
        screen.clan_info["season"],
        screen._ww_role_text,
    ):
        if label.rect.centerx != center:
            label.set_position((center - label.rect.width // 2, label.rect.y))

    save = screen.save_button
    row = screen.timeskip_button.rect.union(save.unsaved_state.rect)
    shift = center - row.centerx
    if shift:
        for button in (
            screen.timeskip_button,
            screen._ww_moon_button,
            save.unsaved_state,
            save.saving_state,
            save.saved_state,
        ):
            button.set_position((button.rect.x + shift, button.rect.y))


def refresh(screen, game):
    if getattr(screen, "event_screen_container", None) is None:
        return
    from . import name_cards
    from scripts.game_structure import screen_settings
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale
    import pygame
    from scripts.ui.theme import get_text_box_theme

    if not hasattr(screen, "_ww_role_text") or not screen._ww_role_text.alive():
        screen._ww_role_text = UITextBoxTweaked(
            "",
            ui_scale(pygame.Rect(240, 191, 305, 27)),
            manager=screen_settings.MANAGER,
            container=screen.event_screen_container,
            object_id=get_text_box_theme("#text_box_30_horizcenter"),
        )
    for widget in (
        screen._ww_role_text,
        screen.clan_info["age"],
        screen.clan_info["season"],
    ):
        name_cards.set_context(widget, False)
    screen._ww_role_text.set_text(
        escape(str(game.clan.your_cat.status.rank).capitalize())
    )
    _center_header(screen)
    from . import clan_alerts

    clan_alerts.refresh(screen)
    if screen.menu_buttons["events"].visible:
        arrange_menu(screen.menu_buttons)


def attach(screen):
    from scripts.game_structure import game
    from . import feature_ui as ui, hub_reports, name_cards
    from .camp_spacing import shortcut_rects

    detach(screen)
    from .play_options import HOVER_NAMES, _enabled, sprite_tip

    names = _enabled(HOVER_NAMES)
    for sprite in screen.cat_buttons:
        cat = game.cat_class.all_cats.get(sprite.return_cat_id())
        if cat is not None:
            sprite.button.set_tooltip(sprite_tip(cat, cat.thought, names=names))
    weather = shortcut_rects(game)["weather"]
    screen._ww_camp_weather = ui.inset(None, weather)
    text = ui.text(screen._ww_camp_weather, (8, 4, weather[2] - 16, weather[3] - 8), hub_reports.weather(game))
    name_cards.set_context(text, False)


def detach(screen):
    panel = getattr(screen, "_ww_camp_weather", None)
    if panel is not None:
        panel.kill()
    screen._ww_camp_weather = None
