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


def emblem(world, native, manager):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.ui.scale import ui_scale

    # The menu ends at 90 and the nursery button starts at 250.
    frame = ui_scale(pygame.Rect(70, 100, 140, 140))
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
    rect = logo.rect.copy()
    if bounds:
        # A kit has more empty space below its paws than a warrior. Trim that
        # space before aligning the two images, keeping each pose at its own scale.
        scale = min(
            ui_scale_value(150) / sprite.get_height(),
            rect.width / bounds.width,
            ui_scale_value(140) / bounds.height,
        )
        rect.size = (max(1, round(bounds.width * scale)), max(1, round(bounds.height * scale)))
        rect.midbottom = logo.rect.midbottom
        sprite = sprite.subsurface(bounds)
    control = UISpriteButton(rect, sprite, cat_id=cat.ID, manager=manager)
    # Keep the whole emblem clickable even when the MC is a newborn.
    control.button.set_dimensions(logo.rect.size)
    control.button.set_relative_position(logo.rect.topleft)
    return control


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
