
from types import SimpleNamespace

PREFIX = 'ww_age_thumbnail_'


def render(screen, index):
    from scripts.cat.sprites.display_sprites import generate_sprite
    from .age_preview import preview_cat
    view = SimpleNamespace(the_cat=screen.the_cat, valid_life_stages=screen.valid_life_stages,
                           displayed_life_stage=index)
    return generate_sprite(preview_cat(view), life_state=view.valid_life_stages[index],
        scars_hidden=not screen.scars_shown, acc_hidden=not screen.acc_shown,
        always_living=screen.override_dead_lineart, disable_sick_sprite=screen.override_not_working)


def refresh(screen):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.sprite_button import UISpriteButton
    from scripts.ui.scale import ui_scale
    for key in tuple(screen.cat_elements):
        if key.startswith(PREFIX):
            screen.cat_elements.pop(key).kill()
    for index, stage in enumerate(screen.valid_life_stages):
        widget = UISpriteButton(ui_scale(pygame.Rect(207 + index * 56, 450, 50, 50)),
            render(screen, index), cat_id=screen.the_cat.ID, cat_object=screen.the_cat,
            tool_tip_text=stage.capitalize() + ' — Click to view this age', manager=MANAGER,
            starting_height=2)
        screen.cat_elements[PREFIX + str(index)] = widget
        if index == screen.displayed_life_stage:
            widget.button.select()


def choose(screen, index):
    from scripts.game_structure.screen_settings import MANAGER
    if not 0 <= index < len(screen.valid_life_stages):
        return
    screen.displayed_life_stage = index
    screen.update_disabled_buttons()
    screen.make_cat_image()
    widget = screen.cat_elements[PREFIX + str(index)]
    MANAGER.set_focus_set(widget.button)


def handle(screen, event):
    import pygame, pygame_gui
    from scripts.game_structure.game.settings import game_setting_get
    widgets = [(index, screen.cat_elements.get(PREFIX + str(index)))
               for index in range(len(screen.valid_life_stages))]
    if event.type == pygame_gui.UI_BUTTON_START_PRESS:
        for index, widget in widgets:
            if widget is not None and event.ui_element is widget.button and widget.button.is_enabled:
                choose(screen, index)
                return True
    if (event.type == pygame.KEYDOWN and game_setting_get('keybinds')
            and not event.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)):
        focused = next((index for index, widget in widgets if widget is not None
                        and widget.button.is_focused and widget.button.is_enabled), None)
        if focused is not None:
            target = {pygame.K_LEFT: max(0, focused - 1),
                      pygame.K_RIGHT: min(len(widgets) - 1, focused + 1),
                      pygame.K_HOME: 0, pygame.K_END: len(widgets) - 1,
                      pygame.K_RETURN: focused, pygame.K_KP_ENTER: focused}.get(event.key)
            if target is not None:
                choose(screen, target)
                return True
    return False
