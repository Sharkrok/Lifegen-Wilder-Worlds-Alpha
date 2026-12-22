from dataclasses import dataclass, field
from functools import wraps


@dataclass(frozen=True)
class UnknownParent:
    parent_id: str = field(repr=False)
    name: str = "Unknown parent"
    generation: int = 0
    available: bool = False
    reference_only: bool = True
    identity_unknown: bool = True
    cat_id: str = ""


def nodes(cat, known, *, blood=None):

    visible = list(dict.fromkeys(str(i) for i in known if i is not None))
    if blood is None:
        from scripts.cat.cats import Cat
        from integration.core_features.family_visibility import (
            display_edges,
            display_blood_parents,
        )

        blood = display_blood_parents(cat, display_edges(Cat.all_cats))
    known_blood = {str(i) for i in blood}
    hidden = [
        UnknownParent(str(i))
        for i in dict.fromkeys((cat.parent1, cat.parent2))
        if i is not None and str(i) not in known_blood
    ]
    return [*visible, *hidden]


def profile_parents(cat, owner, known):
    result = []
    for item in nodes(cat, known):
        if isinstance(item, UnknownParent):
            result.append(item)
        else:
            parent = owner.fetch_cat(item)
            result.append(parent if parent is not None else UnknownParent(item))
    return result


def profile_names(parents, format_list):
    from html import escape

    # Keep both places on the family tree. The profile only needs to say it once.
    if len(parents) > 1 and all(isinstance(parent, UnknownParent) for parent in parents):
        return "unknown"
    return format_list([escape(str(parent.name)) for parent in parents])


def portrait():

    import pygame
    from scripts.game_structure import image_cache

    native = image_cache.load_image("sprites/error_placeholder.png").convert_alpha()

    sprite = pygame.mask.from_surface(native).to_surface(
        setcolor=(112, 112, 112, 255), unsetcolor=(0, 0, 0, 0)
    )
    font = pygame.font.Font(
        "resources/fonts/NotoSans-Bold.ttf", max(12, native.get_height() // 2)
    )
    mark = font.render("?", True, (240, 235, 215))
    sprite.blit(mark, mark.get_rect(center=sprite.get_rect().center))
    return sprite


def description():
    return "Biological parent. Their identity is not known to you."


def bind_unknown(widget):
    from .name_cards import set_context, bind_placeholder

    set_context(widget, False)
    return bind_placeholder(
        widget, title="Unknown parent", description=description(), sprite=portrait()
    )


def family_groups(cat, cats, hidden=None, references=None, *, game=None, owner=None):

    from integration.core_features.family import family_groups as native, relative
    from integration.core_features.family_visibility import (
        display_edges,
        display_blood_parents,
    )

    result = native(cat, cats, hidden=hidden, references=references)
    if game is not None and owner is not None:
        from .relationship_knowledge import visible_mates

        known = set(visible_mates(cat, game, owner, former=True))
        result["Former mates"] = tuple(
            row for row in result["Former mates"] if row.cat_id in known
        )
    hidden = display_edges(cats) if hidden is None else hidden
    queue = [(cat, 0, frozenset({str(cat.ID)}))]
    rows = []
    seen = set()
    for child, depth, trail in queue:
        if depth >= 5:
            continue
        known = display_blood_parents(child, hidden)
        for item in nodes(child, known, blood=known):
            key = item.parent_id if isinstance(item, UnknownParent) else item
            if key in trail:
                continue
            generation = depth + 1

            if isinstance(item, UnknownParent):
                rows.append(UnknownParent(key, generation=generation))
                continue
            if (key, generation) not in seen:
                rows.append(relative(key, cats, generation, references))
                seen.add((key, generation))
            if key in cats:
                queue.append((cats[key], generation, trail | {key}))
    result["Ancestors"] = tuple(rows)
    return result


def record_preview(widget, row):
    if isinstance(row, UnknownParent):
        bind_unknown(widget)


def draw_parents(screen):
    import pygame
    import pygame_gui
    from scripts.cat.cats import Cat
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from scripts.ui.theme import get_text_box_theme
    from scripts.ui.elements.sprite_button import UISpriteButton
    from scripts.clan_package.settings import get_clan_setting
    from .name_cards import bind_sprite, set_context

    for widget in screen.relation_elements.values():
        widget.kill()
    screen.relation_elements = {}
    for widget in screen.fav.values():
        widget.kill()
    screen.fav = {}
    screen.update_tab()
    screen.group_page_number = max(
        1, min(screen.group_page_number, (len(screen.parents) + 7) // 8)
    )
    page = screen.parents[
        (screen.group_page_number - 1) * 8 : screen.group_page_number * 8
    ]
    screen._ww_unknown_parent_images = []
    for index, item in enumerate(page):
        x = 324 + index * 50
        if isinstance(item, UnknownParent):
            image = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect(x, 485, 50, 50)),
                portrait(),
                manager=MANAGER,
                starting_height=2,
            )
            bind_unknown(image)
            screen._ww_unknown_parent_images.append(image)
            name = "Unknown parent"
        else:
            parent = Cat.fetch_cat(item)
            if parent is None:
                image = pygame_gui.elements.UIImage(
                    ui_scale(pygame.Rect(x, 485, 50, 50)),
                    portrait(),
                    manager=MANAGER,
                    starting_height=2,
                )
                bind_unknown(image)
                screen._ww_unknown_parent_images.append(image)
                name = "Unknown parent"
            else:
                if (
                    get_clan_setting("show fav")
                    and not parent.faded
                    and parent.favourite != 0
                ):
                    marker = pygame.transform.scale(
                        pygame.image.load(
                            "resources/images/fav_marker_"
                            + str(parent.favourite)
                            + ".png"
                        ).convert_alpha(),
                        (50, 50),
                    )
                    screen.fav[str(index)] = pygame_gui.elements.UIImage(
                        ui_scale(pygame.Rect(x, 485, 50, 50)), marker, manager=MANAGER
                    )
                    screen.fav[str(index)].disable()
                image = UISpriteButton(
                    ui_scale(pygame.Rect(x, 485, 50, 50)),
                    parent.sprite,
                    cat_id=parent.ID,
                    manager=MANAGER,
                    starting_height=2,
                    tool_tip_text=str(parent.name),
                )
                if Cat.all_cats.get(parent.ID) is parent and not parent.faded:
                    bind_sprite(image.button, parent)
                name = str(parent.name)
        screen.relation_elements["cat" + str(index)] = image

        from scripts.events_module.text_adjust import shorten_text_to_fit

        label = pygame_gui.elements.UILabel(
            ui_scale(pygame.Rect(x - 3, 536, 56, 40)),
            shorten_text_to_fit(name, 52, 11),
            object_id=get_text_box_theme("#text_box_22_horizcenter"),
            manager=MANAGER,
        )
        set_context(label, False)
        if isinstance(item, UnknownParent):
            bind_unknown(label)
        elif (
            parent is not None
            and Cat.all_cats.get(parent.ID) is parent
            and not parent.faded
        ):
            set_context(label, (parent,))
        screen.relation_elements["name" + str(index)] = label
    count = max(1, (len(screen.parents) + 7) // 8)
    screen.previous_group_page.enable() if screen.group_page_number > 1 else screen.previous_group_page.disable()
    screen.next_group_page.enable() if screen.group_page_number < count else screen.next_group_page.disable()


def install(screen_type):
    if screen_type.__dict__.get("_ww_unknown_parents", False):
        raise ValueError("Unknown parent display already installed.")
    native_groups = screen_type.handle_relation_groups
    native_event = screen_type.handle_event

    @wraps(native_groups)
    def groups(screen, *args, **kwargs):
        if screen.current_group is screen.parents and any(
            isinstance(i, UnknownParent) for i in screen.parents
        ):
            return draw_parents(screen)
        screen._ww_unknown_parent_images = []
        return native_groups(screen, *args, **kwargs)

    @wraps(native_event)
    def event(screen, event):

        if any(
            getattr(event, "ui_element", None) is image
            for image in getattr(screen, "_ww_unknown_parent_images", ())
        ):
            return
        return native_event(screen, event)

    screen_type.handle_relation_groups = groups
    screen_type.handle_event = event
    screen_type._ww_unknown_parents = True
