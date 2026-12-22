from .clan_relations import groups, FOUNDING_GROUP

OUTSIDERS = "outsiders"

ENABLED = "clan name colors"
PALETTE = "clan name palette"
DEFAULTS = ("#76d9b1", "#ffaf86", "#9ac7ff", "#e8a3db", "#edcf75", "#b6adff", "#b8db75", "#ff9797")


def affiliation(cat, clan):
    from .hearing_jurisdiction import current_group

    if cat.dead:
        key = str(cat.status.get_last_living_group())
        return key if key in groups(clan) else OUTSIDERS
    return current_group(cat, clan) or OUTSIDERS


def title(group):
    if not group:
        return "Outsiders"
    name = str(getattr(group, "displayname", None) or group.name)
    return name if name.endswith("Clan") else name + "Clan"


def palette(clan, saved):
    saved = saved if isinstance(saved, dict) else {}
    colors = {}
    for index, key in enumerate((*groups(clan), OUTSIDERS)):
        value = saved.get(key)
        if not (isinstance(value, (list, tuple)) and len(value) == 3
                and all(type(v) is int and 0 <= v <= 255 for v in value)):
            value = bytes.fromhex(DEFAULTS[index % len(DEFAULTS)][1:])
        colors[key] = tuple(value)
    return colors


def ink(rgb, light_text):
    # Use a darker shade of the same hue on parchment.
    brightness = sum(c * w for c, w in zip(rgb, (0.299, 0.587, 0.114)))
    if light_text and brightness < 166:
        return tuple(round(c + (255 - c) * (166 - brightness) / (255 - brightness)) for c in rgb)
    if not light_text and brightness > 80:
        return tuple(round(c * 68 / brightness) for c in rgb)
    return rgb


def accent(ids, base, game, cats):
    import pygame
    from scripts.clan_package.settings import get_clan_setting
    from .name_cards import profile_known

    bright = sum(base[:3]) > 384
    neutral = (138, 209, 179) if bright else (24, 72, 64)
    if len(ids) == 1 and get_clan_setting(ENABLED, default=False) is True:
        cat = cats.get(ids[0])
        if cat is not None and profile_known(cat, game):
            key = affiliation(cat, game.clan)
            colors = palette(game.clan, get_clan_setting(PALETTE))
            if key in colors:
                return pygame.Color(*ink(colors[key], bright))
    return pygame.Color(*neutral)


def apply_start(screen):
    color = getattr(screen, "_ww_clan_color", None)
    if color is not None:
        from scripts.clan_package.settings import set_clan_setting

        set_clan_setting(ENABLED, True)
        set_clan_setting(PALETTE, {FOUNDING_GROUP: color})


def editor(screen, *, starting=False):
    import pygame
    import pygame_gui
    from scripts.ui.windows.window_base_class import GameWindow
    from scripts.ui.scale import ui_scale
    from scripts.game_structure import game
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.clan_package.settings import get_clan_setting, set_clan_setting
    from . import feature_ui as ui
    from .relationship_options import changed

    class Picker(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(115, 148, 570, 404)))
            if starting:
                from types import SimpleNamespace
                name = screen.elements["name_entry"].get_text().strip() or "Your "
                self.names = {FOUNDING_GROUP: SimpleNamespace(name=name)}
                self.colors = {FOUNDING_GROUP: getattr(screen, "_ww_clan_color", None)
                               or palette(None, {})[FOUNDING_GROUP]}
            else:
                self.colors = palette(game.clan, get_clan_setting(PALETTE))
                self.names = {**groups(game.clan), OUTSIDERS: None}
            self.buttons = {}
            ui.text(self, (16, 9, 465, 38), "<b>Clan name colors</b>")
            ui.text(self, (16, 47, 536, 45), "Pick a color for your Clan. You can change it later in Settings." if starting else "Pick a group to change its name color.", small=True)
            left = ui.scroll(self, (14, 94, 205, 226), 43 * len(self.names))
            for n, (key, group) in enumerate(self.names.items()):
                button = ui.button(left, (0, 43 * n, 179, 34), title(group))
                self.buttons[button] = key
            self.preview = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect(232, 94, 310, 52)), pygame.Surface((310, 52)),
                manager=MANAGER, container=self,
            )
            self.sliders = []
            self.values = []
            for n, channel in enumerate(("Red", "Green", "Blue")):
                y = 164 + n * 44
                ui.text(self, (222, y, 76, 34), channel, small=True)
                slider = pygame_gui.elements.UIHorizontalSlider(
                    ui_scale(pygame.Rect(292, y, 198, 27)), 0, (0, 255),
                    click_increment=1, manager=MANAGER, container=self,
                )
                slider.use_integers = True
                self.sliders.append(slider)
                self.values.append(ui.text(self, (493, y, 60, 36), "", small=True))
            self.reset = ui.button(self, (18, 344, 157, 36), "Reset Clan")
            self.cancel = ui.button(self, (278, 344, 122, 36), "Cancel")
            self.apply = ui.button(self, (408, 344, 130, 36), "Save colors")
            self.select_group(next(iter(self.colors)))

        def select_group(self, key):
            self.key = key
            for button, group in self.buttons.items():
                button.select() if group == key else button.unselect()
            for slider, value in zip(self.sliders, self.colors[key]):
                slider.set_current_value(value)
            self.refresh()

        def refresh(self):
            rgb = self.colors[self.key]
            image = pygame.Surface((310, 52))
            font = pygame.font.Font("resources/fonts/NotoSans-Bold.ttf", 14)
            for i, paper in enumerate(("#372f23", "#d0c5ac")):
                image.fill(paper, (155 * i, 0, 155, 52))
                label = font.render(title(self.names[self.key]), True, ink(rgb, not i))
                if label.get_width() > 145:
                    label = pygame.transform.smoothscale(label, (145, label.get_height()))
                image.blit(label, label.get_rect(center=(77 + 155 * i, 26)))
            self.preview.set_image(image)
            for label, value in zip(self.values, rgb):
                label.set_text(str(value))

        def process_event(self, event):
            element = getattr(event, "ui_element", None)
            if event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED and element in self.sliders:
                self.colors[self.key] = tuple(round(s.get_current_value()) for s in self.sliders)
                self.refresh()
                return True
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                if element in self.buttons:
                    self.select_group(self.buttons[element])
                    return True
                if element is self.reset:
                    self.colors[self.key] = palette(game.clan, {})[self.key]
                    self.select_group(self.key)
                    return True
                if element is self.apply:
                    if starting:
                        screen._ww_clan_color = self.colors[FOUNDING_GROUP]
                        screen.elements["ww_color"].set_text("Edit Clan color")
                        self.kill()
                        return True
                    saved = get_clan_setting(PALETTE)
                    set_clan_setting(PALETTE, {**(saved if isinstance(saved, dict) else {}), **self.colors})
                    screen.settings_changed = True
                    changed()
                    self.kill()
                    return True
                if element is self.cancel:
                    self.kill()
                    return True
            return super().process_event(event)

    return Picker()


CUSTOMIZATION = (ENABLED, "den labels", "backgrounds", "all accessories", "showxp")


def page_items(settings, page):
    # Keep storage and defaults in General, including values from older Clans.
    if page == "customization":
        general = settings["general"]
        return [(key, general[key]) for key in CUSTOMIZATION if key in general]
    if page == "general":
        return [(key, value) for key, value in settings[page].items() if key not in CUSTOMIZATION]
    return settings[page].items()


def tabs(screen):
    from . import feature_ui as ui
    from scripts.ui.generate_button import ButtonStyles

    row = (
        ("general_settings_button", "General", 100),
        ("relation_settings_button", "Relations", 108),
        ("role_settings_button", "Roles", 92),
        ("customization_button", "Customization", 152),
        ("game_settings_button", "Game options", 138),
    )
    left = (800 - sum(item[2] for item in row)) // 2
    for field, title, width in row:
        style = ButtonStyles.MENU_MIDDLE
        tip = None
        if field == "general_settings_button":
            style = ButtonStyles.MENU_LEFT
        elif field == "game_settings_button":
            style = ButtonStyles.MENU_RIGHT
            tip = "Display, sound, controls and language for all your Clans."
        setattr(screen, field, ui.button(None, (left, 140, width, 30), title, style=style, tooltip=tip))
        left += width
    # The footer shortcut leads here. Leave the rest of the navigation in place.
    from scripts.ui.scale import ui_scale_blit
    screen.menu_buttons["clan_settings"].hide()
    right = screen.menu_buttons["allegiances"].rect.right
    for key in ("mute_button", "unmute_button"):
        button = screen.menu_buttons[key]
        button.set_position((right - button.rect.width, ui_scale_blit((0, 675))[1] - button.rect.height))


def install(screen_type):
    import pygame_gui
    from scripts.clan_package.settings import get_clan_setting
    from . import feature_ui as ui
    from .relationship_options import changed

    original, handle = screen_type.refresh_checkboxes, screen_type.handle_event
    enable, leave = screen_type.enable_all_menu_buttons, screen_type.exit_screen

    def enable_tabs(screen):
        enable(screen)
        screen.customization_button.enable()
        screen.open_data_directory_button.hide()
        screen.opens["customization"] = screen.open_customization

    def open_customization(screen):
        screen.enable_all_menu_buttons()
        screen.customization_button.disable()
        screen.clear_sub_settings_buttons_and_text()
        screen.sub_menu = "customization"
        screen.refresh_checkboxes()

    def refresh(screen):
        original(screen)
        if screen.sub_menu == "general":
            from scripts.housekeeping.version import get_version_info
            from scripts.ui.scale import ui_scale_blit
            if not get_version_info().is_sandboxed:
                screen.open_data_directory_button.set_position(ui_scale_blit((311, 577)))
                screen.open_data_directory_button.show()
        if screen.sub_menu != "customization":
            return
        items = screen.checkboxes_text
        panel = items["container_customization"]
        items["ww_names"] = ui.button(
            None, (310, 472, 180, 32), "Cat names",
            tooltip="Choose which names the game can give cats and Clans.",
        )
        button = ui.button(panel, (448, 1, 154, 32), "Edit colors")
        items["ww_palette"] = button
        if not get_clan_setting(ENABLED):
            button.hide()

    def exit_screen(screen):
        screen.customization_button.kill()
        del screen.customization_button
        return leave(screen)

    def event(screen, ev):
        element = getattr(ev, "ui_element", None)
        if ev.type == pygame_gui.UI_BUTTON_START_PRESS and element is not None:
            if element is getattr(screen, "customization_button", None):
                screen.open_customization()
                return
            if element is screen.checkboxes_text.get("ww_names"):
                from .name_generation import editor as open_names
                screen._ww_name_editor = open_names(screen)
                return
            button = screen.checkboxes_text.get("ww_palette")
            if button is not None:
                if element is button and get_clan_setting(ENABLED):
                    editor(screen)
                    return
                if element is screen.checkboxes.get(ENABLED):
                    handle(screen, ev)
                    changed()
                    if get_clan_setting(ENABLED):
                        button.show()
                        editor(screen)
                    else:
                        button.hide()
                    return
        return handle(screen, ev)

    screen_type.enable_all_menu_buttons = enable_tabs
    screen_type.open_customization = open_customization
    screen_type.exit_screen = exit_screen
    screen_type.refresh_checkboxes = refresh
    screen_type.handle_event = event
