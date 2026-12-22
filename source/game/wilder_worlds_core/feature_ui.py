from html import escape


def text(container, rect, value, *, heading=False, centered=False, small=False):

    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
    from scripts.ui.scale import ui_scale

    size = "40" if heading else "22" if small else "30"

    theme = "#text_box_" + size
    if centered:
        theme += "_horizcenter"
    elif not heading:
        theme += "_horizleft"
    if container is None:
        from scripts.ui.theme import get_text_box_theme
        theme = get_text_box_theme(theme)
    return UITextBoxTweaked(
        value,
        ui_scale(pygame.Rect(rect)),
        container=container,
        manager=MANAGER,
        object_id=theme,
        pre_parsing_enabled=False,
    )


# The pixel font has a straight apostrophe. Keep the original punctuation
# in names and stories and use the matching glyph only on buttons.
_BUTTON_QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'"})


def button(
    container, rect, label, *, enabled=True, selected=False, style=None, tooltip=None
):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale

    style = style or ButtonStyles.SQUOVAL
    images = dict(get_button_dict(style, rect[2:]))
    if "hovered" in images:
        images["selected"] = images["hovered"]
    value = UISurfaceImageButton(
        ui_scale(pygame.Rect(rect)),
        label.translate(_BUTTON_QUOTES) if isinstance(label, str) else label,
        images,
        manager=MANAGER,
        container=container,
        object_id="@buttonstyles_" + style.value,
        tool_tip_text=tooltip,
    )
    if selected:
        value.select()
    if not enabled:
        value.disable()
    return value


def inset_surface(bounds, units, fill="#b0a077"):
    import pygame

    local = pygame.Rect((0, 0), bounds.size)
    surface = pygame.Surface(bounds.size, pygame.SRCALPHA)
    edge = max(1, round(bounds.width / units))
    pygame.draw.rect(surface, fill, local, border_radius=5 * edge)
    pygame.draw.rect(surface, "#493926", local, edge, border_radius=5 * edge)
    return surface


def inset(container, rect, *, fill="#b0a077"):
    """A flat, single-line panel for closely spaced groups of controls."""
    import pygame
    from pygame_gui.core import UIContainer
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale

    bounds = ui_scale(pygame.Rect(rect))
    panel = UIContainer(bounds, manager=MANAGER, container=container)
    UIImage(pygame.Rect((0, 0), bounds.size), inset_surface(bounds, rect[2], fill),
            manager=MANAGER, container=panel).disable()
    return panel


def panel(container, rect, *, framed=False):
    import pygame
    from pygame_gui.core import UIContainer
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.generate_box import BoxStyles, get_box
    from scripts.ui.scale import ui_scale

    value = UIContainer(
        ui_scale(pygame.Rect(rect)), manager=MANAGER, container=container
    )
    background = UIImage(
        ui_scale(pygame.Rect(0, 0, rect[2], rect[3])),
        get_box(BoxStyles.FRAME if framed else BoxStyles.ROUNDED_BOX, rect[2:]),
        manager=MANAGER,
        container=value,
    )
    background.disable()
    return value


def scroll(container, rect, height):
    import pygame
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.modified_scrolling_container import (
        UIModifiedScrollingContainer,
    )
    from scripts.ui.scale import ui_scale, ui_scale_dimensions

    value = UIModifiedScrollingContainer(
        ui_scale(pygame.Rect(rect)),
        manager=MANAGER,
        container=container,
        allow_scroll_y=height > rect[3],
        allow_scroll_x=False,
        should_grow_automatically=False,
    )
    value.set_scrollable_area_dimensions(
        ui_scale_dimensions((rect[2] - 20, max(rect[3], height)))
    )
    return value


def fitted(value, width):
    from scripts.events_module.text_adjust import shorten_text_to_fit

    return shorten_text_to_fit(str(value), width, 16, "clangen")


def keyboard(event, actions, *, reveal=None):

    import pygame
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure.screen_settings import MANAGER

    if event.type != pygame.KEYDOWN or not game_setting_get("keybinds"):
        return None
    controls = [
        (widget, action)
        for widget, action in actions.items()
        if widget.alive() and widget.visible and widget.is_enabled
    ]
    if not controls:
        return None
    current = next(
        (i for i, (widget, _) in enumerate(controls) if widget.is_focused), None
    )
    if event.key == pygame.K_TAB:
        step = -1 if getattr(event, "mod", 0) & pygame.KMOD_SHIFT else 1
        index = (
            (current + step) % len(controls)
            if current is not None
            else len(controls) - 1
            if step < 0
            else 0
        )
        widget = controls[index][0]
        for control, _ in controls:
            if hasattr(control, "unselect"):
                control.unselect()
        MANAGER.set_focus_set(widget.get_focus_set())
        if hasattr(widget, "select"):
            widget.select()
        if reveal is not None:
            reveal(widget)
    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and current is not None:
        return controls[current][1] if controls[current][1] != ("search",) else None
    return None


def focused(actions):
    return next(
        (
            action
            for widget, action in actions.items()
            if widget.alive() and widget.visible and widget.is_focused
        ),
        None,
    )


def page_details(event, body, *, editing=False):

    import pygame
    from integration.core_features.journal_ui import keyboard_enabled

    if (
        event.type != pygame.KEYDOWN
        or event.key not in (pygame.K_PAGEUP, pygame.K_PAGEDOWN)
        or editing
        or not keyboard_enabled(event)
    ):
        return False
    if getattr(event, "_ww_details_paged", False):
        return True
    if body is None or not body.alive() or not body.visible:
        return False
    bar = body.scroll_bar
    if bar is not None:
        direction = -1 if event.key == pygame.K_PAGEUP else 1
        end = max(0, 1 - bar.visible_percentage)
        position = max(
            0, min(end, bar.start_percentage + direction * bar.visible_percentage)
        )
        bar.set_scroll_from_start_percentage(position)
    event._ww_details_paged = True
    return True


def focus(actions, action, *, fallback=None, reveal=None):
    from scripts.game_structure.screen_settings import MANAGER

    for wanted in (action, fallback):
        if wanted is None:
            continue
        widget = next(
            (
                control
                for control, value in actions.items()
                if value == wanted
                and control.alive()
                and control.visible
                and control.is_enabled
            ),
            None,
        )
        if widget is None:
            continue
        for control in actions:
            if control.alive() and control.is_enabled and hasattr(control, "unselect"):
                control.unselect()
        MANAGER.set_focus_set(widget.get_focus_set())
        if hasattr(widget, "select"):
            widget.select()
        if reveal is not None:
            reveal(widget)
        return True
    return False


def safe(value):
    return escape(str(value)).replace("\n", "<br>")


def reveal(panel, widget):
    viewport = panel.get_abs_rect()
    rect = widget.get_abs_rect()
    if viewport.contains(rect):
        return
    bar = panel.vert_scroll_bar
    if bar is None or not bar.visible:
        return
    offset = (
        rect.top - viewport.top - 1
        if rect.top < viewport.top
        else rect.bottom - viewport.bottom + 1
    )
    content = panel.scrollable_container.get_abs_rect()
    position = (viewport.top - content.top + offset) / content.height
    if position > 0.5:
        position += (
            viewport.height / content.height
            - bar.sliding_button.rect.height / bar.scrollable_height
        )
    bar.set_scroll_from_start_percentage(position)
    panel.update(0)


def portrait(container, cat, x, y, size=100):
    import pygame
    from pygame_gui.elements import UIImage
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale

    rect = ui_scale(pygame.Rect(x, y, size, size))
    image = UIImage(rect, pygame.transform.scale(cat.sprite, rect.size),
                    manager=MANAGER, container=container)
    image.disable()
    return image


def visit_scene(view, row, session, partner):
    context = session["context"]
    player = view.game.clan.your_cat
    met = session["phase"] == "conversation" or row.get("meeting", {}).get("met")
    guard = view.owner.all_cats.get(context["guard"]) if session["phase"] == "approach" else None
    companion = partner if met else guard
    view.widgets.append(portrait(view.window, player, 24, 36, 110))
    if companion is not None:
        view.widgets.append(portrait(view.window, companion, 564, 44, 110))
    heading = str(partner.name) if met else "Leaving camp" if session["phase"] == "approach" else "Back in camp"
    view.text((136, 38, 424, 43), "<b>" + escape(heading) + "</b>", heading=True, centered=True)
    when = "Dusk" if context["period"] == "dusk" else "Night"
    where = context["place"]["name"] if met else str(view.game.clan.name) + "Clan"
    view.text((136, 84, 424, 72), escape(when + " • " + where), centered=True)


def leaving_camp(partner, guard):
    text = "You’ve arranged to meet " + escape(str(partner.name)) + "."
    if guard is not None:
        text += "<br><br>" + escape(str(guard.name)) + " sits just inside the camp entrance, ears pricked."
    return text + "<br><br>How will you slip out?"
