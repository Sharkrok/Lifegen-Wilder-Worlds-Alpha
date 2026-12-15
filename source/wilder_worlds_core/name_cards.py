from contextvars import ContextVar
from html import escape
import sys, weakref
from . import name_mentions as mentions

BUILDING = ContextVar("ww_building_name_card", default=False)


def environment():
    game = sys.modules.get("scripts.game_structure.game")
    owner = getattr(game, "cat_class", None)
    return game, getattr(owner, "all_cats", {})


def unregister(widget):
    widget._ww_name_links = {}
    widget._ww_name_placeholder = None
    controller = getattr(getattr(widget, "ui_manager", None), "_ww_name_cards", None)
    if controller is not None:
        controller.widgets.discard(widget)
        if controller.source is widget:
            controller.close()


def bindings(widget, cats):
    value = getattr(widget, "_ww_name_context", None)
    if value is False:
        return {}
    if isinstance(value, tuple):
        game, _ = environment()
        if getattr(widget, "_ww_name_context_world", None) != id(game.clan):
            return {}
        selected = mentions.catalog({i: cats[i] for i in value if i in cats})
        if getattr(widget, "_ww_name_whole", False):
            return selected
        result = mentions.catalog(cats)
        result.update(selected)
        return result
    return mentions.catalog(cats)


def set_context(widget, people, *, whole=True):

    game, cats = environment()
    value = (
        False
        if people is False
        else tuple(str(cat.ID) for cat in people if cats.get(str(cat.ID)) is cat)
    )
    stamp = id(getattr(game, "clan", None))
    if (
        getattr(widget, "_ww_name_context", None) == value
        and getattr(widget, "_ww_name_whole", None) == whole
        and getattr(widget, "_ww_name_context_world", None) == stamp
    ):
        return
    widget._ww_name_context = value
    widget._ww_name_whole = whole
    widget._ww_name_context_world = stamp
    if hasattr(widget, "html_text"):
        widget.set_text(widget.html_text, text_kwargs=widget.text_kwargs)
    else:
        from .name_controls import register

        register(widget)


def bind_sprite(widget, cat):

    game, cats = environment()
    identifier = str(cat.ID)
    if cats.get(identifier) is not cat:
        raise ValueError("A cat portrait must reference the current cat repository.")
    unregister(widget)
    widget._ww_name_plain = True
    widget._ww_name_world = id(game.clan)
    widget._ww_name_links = {mentions.target((identifier,)): (identifier,)}
    install(widget.ui_manager).widgets.add(widget)
    native_kill = widget.kill

    def kill(*args, **kwargs):
        unregister(widget)
        return native_kill(*args, **kwargs)

    widget.kill = kill
    return widget


def bind_placeholder(widget, *, title, description, sprite):

    game, _ = environment()
    unregister(widget)
    widget._ww_name_plain = True
    widget._ww_name_world = id(game.clan)
    widget._ww_name_links = {"ww-preview-placeholder": ()}
    widget._ww_name_placeholder = dict(
        title=title, description=description, sprite=sprite
    )
    install(widget.ui_manager).widgets.add(widget)
    native_kill = widget.kill

    def kill(*args, **kwargs):
        unregister(widget)
        return native_kill(*args, **kwargs)

    widget.kill = kill
    return widget


def decorate(text, widget):
    if (
        BUILDING.get()
        or getattr(widget, "_ww_skip_name_cards", False)
        or getattr(widget, "_ww_name_context", None) is False
    ):
        unregister(widget)
        return text
    if any(cls.__name__ == "UITextEntryBox" for cls in type(widget).__mro__):
        return text
    game, cats = environment()
    if getattr(getattr(game, "clan", None), "your_cat", None) is None or not cats:
        return text
    names = bindings(widget, cats)
    value, links = mentions.decorate(text, names)
    if not links and names and getattr(widget, "_ww_name_whole", False):
        ids = tuple(dict.fromkeys(i for group in names.values() for i in group))
        href = mentions.target(ids)
        value = '<a href="' + href + '">' + text + "</a>"
        links = {href: ids}
    if links:
        colour = widget.parser.default_style["font_colour"]
        widget.link_style = dict(widget.link_style)
        for key in ("link_text", "link_hover", "link_selected"):
            widget.link_style[key] = colour
        widget.link_style["link_normal_underline"] = False
        widget.link_style["link_hover_underline"] = False
        widget.parser.link_style = widget.link_style
    widget._ww_name_links = links
    widget._ww_name_world = id(game.clan)
    controller = install(widget.ui_manager)
    if controller.source is widget and controller.href not in links:
        controller.close()
    if links:
        controller.widgets.add(widget)
    else:
        controller.widgets.discard(widget)
    return value


def details(cat, game):

    from .clan_relations import groups
    from .hearing_jurisdiction import current_group

    group = groups(game.clan).get(current_group(cat, game.clan))
    home = (
        (getattr(group, "displayname", None) or group.name)
        if group
        else "Outside the Clans"
    )
    if group and not home.endswith("Clan"):
        home += "Clan"
    rank = str(cat.status.rank)
    if cat.dead:
        home = "Deceased"
    trait = str(getattr(getattr(cat, "personality", None), "trait", "") or "")
    lines = [rank.capitalize() + " · " + home, str(cat.moons) + " moons"]
    if trait:
        lines.append(trait.capitalize())
    return (
        "<b>"
        + escape(str(cat.name))
        + "</b><br>"
        + "<br>".join(escape(line) for line in lines)
    )


def profile_known(cat, game):
    player = game.clan.your_cat
    if cat is player or not cat.dead:
        return True
    if str(player.status.group_ID) == str(cat.status.get_last_living_group()):
        return True
    history = cat.history.beginning or {}
    episode = history.get("ww_death_episode")
    token = (
        str(cat.ID) + "@" + str(episode["serial"])
        if isinstance(episode, dict) and episode.get("schema") == 1
        else str(cat.ID) + "@legacy:" + str(len(cat.history.died_by or []))
    )
    known = player.history.beginning or {}
    if token in known.get("ww_known_deaths", {}):
        return True
    for report in known.get("brook_gatherings", {}).get("reports", []):
        if (
            not report.get("delivered")
            or report.get("superseded")
            or not report.get("delegations", {}).get(str(player.status.group_ID))
        ):
            continue
        for fact in report.get("facts", []):
            key = str(fact.get("key", "")).split("|")
            if (
                len(key) >= 2
                and key[0] == "death"
                and key[1] == str(cat.ID)
                and (
                    fact.get("ww_death_episode") == token
                    or "ww_death_episode" not in history
                    and fact.get("ww_death_episode") is None
                )
            ):
                return True
    return False


def layer(manager, element):
    return manager.get_sprite_group().get_layer_of_sprite(element)


def link_rect(widget, chunk):

    import pygame

    scroll = widget.scroll_bar
    dy = (
        scroll.start_percentage * widget.text_box_layout.layout_rect.height
        if scroll
        else 0
    )
    x = int(
        widget.rect.x
        + widget.padding[0]
        + widget.border_width
        + widget.shadow_width
        + widget.rounded_corner_width_offsets[0]
    )
    y = int(
        widget.rect.y
        + widget.padding[1]
        + widget.border_width
        + widget.shadow_width
        + widget.rounded_corner_height_offsets[0]
        - dy
    )
    return pygame.Rect(x + chunk.x, y + chunk.y, *chunk.size)


class Controller:
    def __init__(self, manager):
        self.manager = manager
        self.widgets = weakref.WeakSet()
        self.panel = None
        self.close_button = None
        self.source = None
        self.href = None
        self.elapsed = 0
        self.mode = "hover"
        self.world = None
        self.leave_elapsed = 0

    def valid(self, widget):
        game, _ = environment()
        return (
            widget is not None
            and widget.alive()
            and widget.visible
            and getattr(widget, "_ww_name_world", None)
            == id(getattr(game, "clan", None))
        )

    def close(self):
        if self.panel is not None:
            self.panel.kill()
        self.panel = None
        self.close_button = None
        self.source = None
        self.href = None
        self.elapsed = 0
        self.world = None
        self.leave_elapsed = 0

    def choose(self, widget, href, *, keyboard=False):
        if not self.valid(widget) or href not in getattr(widget, "_ww_name_links", {}):
            return
        if self.source is widget and self.href == href:
            if not keyboard or self.mode == "keyboard":
                return
        self.close()
        self.source = widget
        self.href = href
        self.mode = "keyboard" if keyboard else "hover"
        game, _ = environment()
        self.world = (id(game.clan), str(game.clan.your_cat.ID))
        if keyboard:
            self.show()

    def show(self):
        import pygame
        from pygame_gui.core import UIContainer
        from pygame_gui.elements import UIImage
        from scripts.ui.generate_box import BoxStyles, get_box
        from scripts.ui.scale import ui_scale, ui_scale_dimensions
        from . import feature_ui as ui

        game, cats = environment()
        people = [
            cats[i]
            for i in self.source._ww_name_links.get(self.href, ())
            if i in cats and mentions.available(cats[i])
        ]
        placeholder = getattr(self.source, "_ww_name_placeholder", None)
        if not people and placeholder is None:
            self.close()
            return
        rows = 1 if placeholder is not None else len(people)
        width = 300
        header = 32 if self.mode == "keyboard" else 0
        height = min(430, header + 12 + 112 * rows)
        root = self.manager.get_root_container()
        size = ui_scale_dimensions((width, height))
        bounds = root.get_rect()
        anchor = (
            self.manager.get_mouse_position()
            if self.mode == "hover"
            else self.source.rect.bottomleft
        )
        x = anchor[0] + 12
        if x + size[0] > bounds.right:
            x = anchor[0] - size[0] - 12
        y = anchor[1] + 18
        if y + size[1] > bounds.bottom:
            y = max(bounds.top, anchor[1] - size[1] - 8)
        rect = pygame.Rect((x, y), size).clamp(bounds)

        rect.move_ip(-bounds.left, -bounds.top)
        token = BUILDING.set(True)
        try:
            self.panel = UIContainer(
                rect,
                manager=self.manager,
                container=root,
                starting_height=self.manager.get_sprite_group().get_top_layer() + 2,
            )
            background = UIImage(
                ui_scale(pygame.Rect(0, 0, width, height)),
                get_box(BoxStyles.ROUNDED_BOX, (width, height)),
                manager=self.manager,
                container=self.panel,
            )
            background.disable()
            if header:
                from scripts.ui.elements.image_button import UIImageButton

                self.close_button = UIImageButton(
                    ui_scale(pygame.Rect(width - 30, 7, 22, 22)),
                    "",
                    object_id="#exit_window_button",
                    manager=self.manager,
                    container=self.panel,
                )
            holder = ui.scroll(
                self.panel, (6, header + 6, width - 12, height - 12 - header), 112 * rows
            )
            if placeholder is not None:
                portrait = UIImage(
                    ui_scale(pygame.Rect(8, 8, 88, 88)),
                    placeholder["sprite"],
                    manager=self.manager,
                    container=holder,
                )
                portrait.disable()
                ui.text(
                    holder,
                    (103, 7, 169, 103),
                    "<b>"
                    + escape(placeholder["title"])
                    + "</b><br>"
                    + escape(placeholder["description"]),
                    small=True,
                )
            for n, cat in enumerate(people):
                if profile_known(cat, game):
                    image = UIImage(
                        ui_scale(pygame.Rect(8, n * 112 + 8, 88, 88)),
                        cat.sprite,
                        manager=self.manager,
                        container=holder,
                    )
                    image.disable()
                    ui.text(
                        holder,
                        (103, n * 112 + 7, 169, 103),
                        details(cat, game),
                        small=True,
                    )
                else:
                    ui.text(
                        holder,
                        (12, n * 112 + 7, 260, 103),
                        "<b>"
                        + escape(str(cat.name))
                        + "</b><br>No recent public profile is available.",
                        small=True,
                    )
        finally:
            BUILDING.reset(token)

    def update(self, dt):
        game, _ = environment()
        if getattr(getattr(game, "clan", None), "your_cat", None) is None:
            self.close()
            return
        if self.source and (
            not self.valid(self.source)
            or self.world != (id(game.clan), str(game.clan.your_cat.ID))
        ):
            self.close()
        point = self.manager.get_mouse_position()
        if self.panel is not None and self.panel.get_rect().collidepoint(point):
            self.leave_elapsed = 0
            return
        if self.mode == "keyboard" and self.source is not None:
            return
        hits = []
        for widget in tuple(self.widgets):
            if not self.valid(widget):
                continue
            if not widget.hover_point(*point):
                continue
            if any(
                window.visible
                and layer(self.manager, window) > layer(self.manager, widget)
                and (
                    getattr(window, "is_blocking", False)
                    or window.get_abs_rect().collidepoint(point)
                )
                for window in self.manager.ui_window_stack.stack
            ):
                continue
            if getattr(widget, "_ww_name_plain", False):
                for href in widget._ww_name_links:
                    hits.append((layer(self.manager, widget), widget, href))
                continue
            for chunk in widget.link_hover_chunks:
                href = chunk.href
                if href in widget._ww_name_links and link_rect(
                    widget, chunk
                ).collidepoint(point):
                    hits.append((layer(self.manager, widget), widget, href))
        if not hits:
            self.leave_elapsed += dt
            if self.panel is None or self.leave_elapsed >= 0.2:
                self.close()
            return
        self.leave_elapsed = 0
        _, widget, href = max(hits, key=lambda row: row[0])
        self.choose(widget, href)
        self.elapsed += dt
        if self.panel is None and self.elapsed >= 0.3:
            self.show()

    def event(self, event):
        import pygame, pygame_gui

        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and self.close_button is not None
            and event.ui_element is self.close_button
        ):
            self.close()
            return True
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and self.source is not None:
                self.close()
                return True
            if event.key == pygame.K_n and getattr(event, "mod", 0) & pygame.KMOD_ALT:
                focus = self.manager.get_focus_set() or ()
                widget = next(
                    (
                        w
                        for w in self.widgets
                        if self.valid(w) and (w in focus or w.is_focused)
                    ),
                    None,
                )
                if widget is None:
                    return False
                links = list(widget._ww_name_links)
                index = (
                    (links.index(self.href) + 1) % len(links)
                    if self.source is widget and self.href in links
                    else 0
                )
                self.choose(widget, links[index], keyboard=True)
                return True
        if event.type == pygame_gui.UI_TEXT_BOX_LINK_CLICKED:
            href = getattr(event, "link_target", "")
            widget = getattr(event, "ui_element", None)
            if (
                isinstance(href, str)
                and href.startswith(mentions.PREFIX)
                and widget in self.widgets
            ):
                self.choose(widget, href, keyboard=True)
                return True
        return False


def install(manager):
    controller = getattr(manager, "_ww_name_cards", None)
    if controller is not None:
        return controller
    controller = Controller(manager)
    manager._ww_name_cards = controller
    native_update, native_event = manager.update, manager.process_events

    def update(dt):
        result = native_update(dt)
        controller.update(dt)
        return result

    def event(event):
        if controller.event(event):
            return True
        return native_event(event)

    manager.update, manager.process_events = update, event
    return controller


def install_text():

    from pygame_gui.elements import UITextBox

    if getattr(UITextBox, "_ww_name_cards_installed", False):
        return
    native = UITextBox._pre_parse_text

    def parse(widget, text):
        return decorate(native(widget, text), widget)

    UITextBox._pre_parse_text = parse
    UITextBox._ww_name_cards_installed = True
    from .name_controls import install as install_controls

    install_controls()
