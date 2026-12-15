from html import escape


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


def attach(screen):
    from scripts.game_structure import game
    from . import feature_ui as ui, hub_reports, name_cards
    from .camp_spacing import shortcut_rects

    detach(screen)
    screen._ww_camp_weather = ui.panel(None, shortcut_rects(game)["weather"])
    text = ui.text(screen._ww_camp_weather, (8, 4, 164, 88), hub_reports.weather(game))
    name_cards.set_context(text, False)


def detach(screen):
    panel = getattr(screen, "_ww_camp_weather", None)
    if panel is not None:
        panel.kill()
    screen._ww_camp_weather = None
