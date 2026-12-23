from contextvars import ContextVar
from html import escape
import re
import sys, weakref
from . import name_mentions as mentions

BUILDING = ContextVar("ww_building_name_card", default=False)


def current_thought_names(text, cats):
    """Use the current name for explicitly linked outsider kits in a present thought."""
    def update(match):
        ids = mentions.identifiers(match[2])
        cat = cats.get(ids[0]) if len(ids) == 1 else None
        if (cat is None or not mentions.available(cat) or cat.moons >= 6
                or not cat.status.is_outsider or cat.status.is_former_clancat):
            return match[0]
        return match[1] + escape(str(cat.name)) + match[4]

    return re.sub(r'(<a href="([^"]+)">)([^<>]+)(</a>)', update, str(text))


def environment():
    game = sys.modules.get("scripts.game_structure.game")
    owner = getattr(game, "cat_class", None)
    return game, getattr(owner, "all_cats", {})


def dropdown_menu_open():
    game, _ = environment()
    current = str(getattr(game, "current_screen", "")).replace(" ", "_")
    screens = getattr(game, "all_screens", None)
    if screens is None:
        module = sys.modules.get("scripts.screens.all_screens")
        screens = getattr(module, "screen_dict", {})
    screen = screens.get(current)
    if screen is None:
        return False
    menus = list(getattr(screen, "menu_buttons", {}).values())
    menus.extend(getattr(screen, key, None)
                 for key in ("choose_group_dropdown", "sort_by_dropdown"))
    return any(getattr(menu, "is_open", False) and getattr(menu, "visible", True)
               for menu in menus)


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
    game, _ = environment()
    screen = str(getattr(game, "current_screen", "")).casefold().replace(" ", "_")
    static_menu = screen in {"start_screen", "settings_screen", "clan_settings_screen", "make_clan_screen"}
    if isinstance(value, tuple):
        if getattr(widget, "_ww_name_context_world", None) != id(game.clan):
            return {}
        heard = getattr(widget, "_ww_heard_names", None)
        if heard is not None:
            return mentions.recorded_catalog(
                [{"id": key, "name": name} for key, name in heard.items()],
                cats, involved=list(heard),
            )
        selected = mentions.catalog({i: cats[i] for i in value if i in cats})
        if static_menu or getattr(widget, "_ww_name_whole", False):
            return selected
        result = mentions.catalog(cats)
        result.update(selected)
        return result
    return {} if static_menu else mentions.catalog(cats)


def set_context(widget, people, *, whole=True, heard=None):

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
        and getattr(widget, "_ww_heard_names", None) == heard
        and getattr(widget, "_ww_name_context_world", None) == stamp
    ):
        return
    widget._ww_name_context = value
    widget._ww_heard_names = heard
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
        unregister(widget)
        return text
    names = bindings(widget, cats)
    value, links = mentions.decorate(text, names, display=True)
    if not links and names and getattr(widget, "_ww_name_whole", False):
        ids = tuple(dict.fromkeys(i for group in names.values() for i in group))
        href = mentions.target(ids)
        value = '<a href="' + href + '">' + text + "</a>"
        links = {href: ids}
    if links:
        from .clan_colors import accent

        parser = widget.parser
        create = getattr(parser, "_ww_create", parser.create_styled_text_chunk)
        parser._ww_create = create
        base = parser.default_style["font_colour"]
        colors = {href: accent(ids, base, game, cats) for href, ids in links.items()}

        def create_chunk(*args, **kwargs):
            chunk = create(*args, **kwargs)
            color = colors.get(getattr(chunk, "href", None))
            if color is not None:
                chunk.colour = chunk.normal_colour = chunk.active_colour = color
                chunk.hover_colour = color
                chunk.underlined = chunk.normal_underline = False
                chunk.hover_underline = True
            return chunk

        parser.create_styled_text_chunk = create_chunk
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
    from .share_card import identity

    home, rank, gender, age = identity(cat, game)
    trait = getattr(getattr(cat, "personality", None), "trait", None)
    lines = [home, rank + " · " + gender, age]
    if cat.dead:
        lines.append("Deceased")
    elif trait:
        lines.append(str(trait).capitalize())
    if not cat.dead and cat.moons >= 6 and getattr(cat, "experience_level", None):
        lines.append("Experience: " + cat.experience_level_string)
    return "<b>" + escape(str(cat.name)) + "</b><br>" + "<br>".join(map(escape, lines))


def known_dead_parent(cat, player):
    if not cat.dead or cat.ID not in (getattr(player, "parent1", None), getattr(player, "parent2", None)):
        return False
    from .parentage_visibility import display_blood
    from .starting_families import archival_ancestor, read

    family = read(player)
    return ((archival_ancestor(cat) or family is not None and cat.ID in family["dead_at_start"])
            and cat.ID in display_blood(player, player))


def profile_known(cat, game):
    player = game.clan.your_cat
    if cat is player or not cat.dead or known_dead_parent(cat, player):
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

    x, y = widget._calculate_hyperlinks_offsets()
    return pygame.Rect(x + chunk.x, y + chunk.y, *chunk.size).clip(widget.rect)


def place(bounds, size, anchor, gap):
    import pygame

    x, y = anchor
    # Leave the whole line readable while the player moves into the card.
    clearance = gap * 2
    if y + clearance + size[1] <= bounds.bottom:
        top = y + clearance
    elif y - clearance - size[1] >= bounds.top:
        top = y - clearance - size[1]
    else:
        top = y - size[1] // 3
        x += gap + size[0] // 2 if x < bounds.centerx else -gap - size[0] // 2
    return pygame.Rect(x - size[0] // 2, top, *size).clamp(bounds)


class Controller:
    def __init__(self, manager):
        self.manager = manager
        self.widgets = weakref.WeakSet()
        self.panel = None
        self.close()

    def valid(self, widget):
        game, _ = environment()
        return (
            widget is not None and widget.alive() and widget.visible
            and getattr(widget, "_ww_name_world", None) == id(getattr(game, "clan", None))
        )

    def close(self):
        if self.panel is not None:
            self.panel.kill()
        self.panel = None
        self.actions = {}
        self.close_button = None
        self.source = self.href = self.world = self.anchor = None
        self.dismissed = None
        self.last_click = None
        self.pinned = False

    def choose(self, widget, href, *, keyboard=False, point=None):
        if not self.valid(widget) or self.covered(widget) or href not in widget._ww_name_links:
            return
        if self.source is widget and self.href == href:
            if keyboard:
                self.pinned = True
                if not self.panel:
                    self.anchor = point or self.anchor
                    self.show()
            return
        self.close()
        self.source = widget
        self.href = href
        self.pinned = keyboard
        self.anchor = point
        if self.anchor is None:
            self.anchor = next(
                (link_rect(widget, c).midright for c in getattr(widget, "link_hover_chunks", ())
                 if c.href == href and link_rect(widget, c).width),
                widget.rect.midright,
            )
        game, _ = environment()
        self.world = (id(game.clan), str(game.clan.your_cat.ID), game.current_screen)
        if keyboard:
            self.show()

    def show(self):
        import pygame
        from pygame_gui.core import UIContainer
        from pygame_gui.elements import UIImage
        from scripts.ui.generate_box import BoxStyles, get_box
        from scripts.ui.scale import ui_scale, ui_scale_dimensions, ui_scale_value
        from scripts.ui.elements.image_button import UIImageButton
        from . import feature_ui as ui

        game, cats = environment()
        people = [
            cats[i] for i in self.source._ww_name_links.get(self.href, ())
            if i in cats and str(cats[i].ID) == i and mentions.available(cats[i])
        ]
        placeholder = getattr(self.source, "_ww_name_placeholder", None)
        if not people and placeholder is None:
            self.close()
            return
        width = 326
        from scripts.game_structure.game.switches import Switch, switch_get_value
        can_leave = not switch_get_value(Switch.window_open) and not any(
            window.visible and window.is_blocking
            for window in (*self.manager.ui_window_stack.stack, *self.manager.ui_window_stack.top_stack)
        )
        row = 164 if can_leave else 124
        height = 148 if placeholder else 40 + min(2, len(people)) * row
        root = self.manager.get_root_container()
        bounds = root.get_rect()
        rect = place(bounds, ui_scale_dimensions((width, height)), self.anchor, ui_scale_value(9))
        rect.move_ip(-bounds.left, -bounds.top)
        token = BUILDING.set(True)
        try:
            self.panel = UIContainer(
                rect, manager=self.manager, container=root,
                starting_height=self.manager.get_sprite_group().get_top_layer() + 2,
            )
            background = UIImage(
                ui_scale(pygame.Rect(0, 0, width, height)),
                get_box(BoxStyles.ROUNDED_BOX, (width, height)),
                manager=self.manager, container=self.panel,
            )
            background.disable()
            self.close_button = UIImageButton(
                ui_scale(pygame.Rect(width - 34, 10, 22, 22)), "",
                object_id="#exit_window_button", manager=self.manager, container=self.panel,
            )
            heading = "Wilder Worlds" if len(people) <= 1 else "Wilder Worlds   /   Which cat?"
            ui.text(self.panel, (10, 5, 276, 31), "<b>" + heading + "</b>", small=True)
            if placeholder:
                UIImage(ui_scale(pygame.Rect(12, 39, 88, 88)), placeholder["sprite"],
                        manager=self.manager, container=self.panel).disable()
                ui.text(self.panel, (100, 35, 211, 105),
                        "<b>" + escape(placeholder["title"]) + "</b><br>"
                        + escape(placeholder["description"]), small=True)
                return
            holder = ui.scroll(self.panel, (6, 33, width - 12, height - 40), row * len(people))
            for n, cat in enumerate(people):
                y = n * row
                if not profile_known(cat, game):
                    ui.text(holder, (10, y + 6, 269, 106),
                            "<b>" + escape(str(cat.name)) + "</b><br>No recent news about this cat.",
                            small=True)
                    continue
                UIImage(ui_scale(pygame.Rect(7, y + 3, 96, 96)), cat.sprite,
                        manager=self.manager, container=holder).disable()
                ui.text(holder, (103, y, 190, 120), details(cat, game), small=True)
                if not can_leave:
                    continue
                for x, label in ((9, "Profile"), (153, "Family tree")):
                    button = ui.button(holder, (x, y + 122, 139, 32), label)
                    self.actions[button] = (cat, label)
        finally:
            BUILDING.reset(token)

    def covered(self, widget, point=None):
        stack = self.manager.ui_window_stack
        return any(
            window.visible and layer(self.manager, window) > layer(self.manager, widget)
            and (window.is_blocking or point is not None and window.get_abs_rect().collidepoint(point))
            for window in (*stack.stack, *stack.top_stack)
        )

    def hit(self, point):
        hits = []
        for widget in tuple(self.widgets):
            if not self.valid(widget) or not widget.rect.collidepoint(point):
                continue
            if not widget.hover_point(*point):
                continue
            if self.covered(widget, point):
                continue
            if getattr(widget, "_ww_name_plain", False):
                hits.extend((widget, href) for href in widget._ww_name_links)
            else:
                for chunk in widget.link_hover_chunks:
                    if chunk.href in widget._ww_name_links and link_rect(widget, chunk).collidepoint(point):
                        hits.append((widget, chunk.href))
        if not hits:
            return None
        # The last visible widget on a layer is the one the player can see.
        if len(hits) > 1:
            stack = self.manager.get_sprite_group().sprites()
            hits.sort(key=lambda pair: stack.index(pair[0]))
        return hits[-1]

    def update(self, dt):
        game, _ = environment()
        if dropdown_menu_open() or getattr(getattr(game, "clan", None), "your_cat", None) is None:
            if self.source is not None:
                self.close()
            return
        if self.source and (not self.valid(self.source) or self.covered(self.source) or self.world != (
            id(game.clan), str(game.clan.your_cat.ID), game.current_screen
        )):
            self.close()
    def navigate(self, cat, label):
        from scripts.game_structure.game.switches import Switch, switch_set_value, switch_get_value
        from scripts.screens.enums import GameScreen
        from scripts.screens import all_screens

        game, cats = environment()
        if (not self.valid(self.source) or cats.get(str(cat.ID)) is not cat
                or not profile_known(cat, game)):
            self.close()
            return
        if switch_get_value(Switch.window_open) or getattr(game, "switch_screens", False):
            return
        target = GameScreen.PROFILE if label == "Profile" else GameScreen.FAMILY_TREE
        screen = all_screens.get_screen(game.current_screen)
        self.close()
        switch_set_value(Switch.root_cat, None)
        switch_set_value(Switch.cat, cat.ID)
        if game.current_screen == target == GameScreen.PROFILE:
            screen.close_current_tab()
            screen.clear_profile()
            screen.build_profile()
        else:
            screen.change_screen(target)

    def event(self, event):
        import pygame, pygame_gui

        if dropdown_menu_open():
            if self.source is not None:
                self.close()
            return False

        if event.type == pygame_gui.UI_BUTTON_START_PRESS and self.panel is not None:
            if event.ui_element is self.close_button:
                self.close()
                return True
            if event.ui_element in self.actions:
                self.navigate(*self.actions[event.ui_element])
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            point = self.manager.calculate_scaled_mouse_position(event.pos)
            if self.panel is not None and self.panel.get_rect().collidepoint(point):
                self.pinned = True
                return False
            hit = self.hit(point)
            if hit:
                widget, href = hit
                # A sprite button still performs its usual action. Its name pins the card.
                if not isinstance(widget, pygame_gui.elements.UIButton):
                    now = pygame.time.get_ticks()
                    previous = self.last_click
                    if self.source is widget and self.href == href and previous:
                        when, (x, y) = previous
                        if now - when <= 450 and (x - point[0]) ** 2 + (y - point[1]) ** 2 <= 64:
                            self.last_click = None
                            ids = widget._ww_name_links.get(href, ())
                            _, cats = environment()
                            if len(ids) == 1 and ids[0] in cats and mentions.available(cats[ids[0]]):
                                self.navigate(cats[ids[0]], "Profile")
                            return True
                    self.choose(widget, href, keyboard=True, point=point)
                    self.last_click = now, point
                    return True
            self.close()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE and self.source is not None:
                hit = (self.source, self.href)
                self.close()
                self.dismissed = hit
                return True
            if event.key == pygame.K_n and getattr(event, "mod", 0) & pygame.KMOD_ALT:
                focus = self.manager.get_focus_set() or ()
                widget = next((w for w in self.widgets if self.valid(w)
                               and (w in focus or w.is_focused)), None)
                if widget is None:
                    return False
                links = list(widget._ww_name_links)
                index = (links.index(self.href) + 1) % len(links) if self.source is widget and self.href in links else 0
                self.choose(widget, links[index], keyboard=True)
                return True
        if event.type == pygame_gui.UI_TEXT_BOX_LINK_CLICKED:
            href = getattr(event, "link_target", "")
            widget = getattr(event, "ui_element", None)
            if mentions.identifiers(href) and widget in self.widgets:
                self.choose(widget, href, keyboard=True, point=self.manager.get_mouse_position())
                return True
        return False


def install(manager):
    controller = getattr(manager, "_ww_name_cards", None)
    if controller is not None:
        return controller
    controller = Controller(manager)
    manager._ww_name_cards = controller
    native_update = manager.update

    def update(dt):
        result = native_update(dt)
        controller.update(dt)
        return result

    manager.update = update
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
