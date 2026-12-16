from .clan_relations import groups

ENABLED = "clan name colors"
PALETTE = "clan name palette"
DEFAULTS = ("#76d9b1", "#ffaf86", "#9ac7ff", "#e8a3db", "#edcf75", "#b6adff", "#b8db75", "#ff9797")


def affiliation(cat, clan):
    from .hearing_jurisdiction import current_group

    if cat.dead:
        return str(cat.status.get_last_living_group())
    return current_group(cat, clan)


def title(group):
    if not group:
        return "Outside the Clans"
    name = str(getattr(group, "displayname", None) or group.name)
    return name if name.endswith("Clan") else name + "Clan"


def palette(clan, saved):
    saved = saved if isinstance(saved, dict) else {}
    colors = {}
    for index, key in enumerate(groups(clan)):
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
    if not light_text and brightness > 68:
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


def editor(screen):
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
            self.colors = palette(game.clan, get_clan_setting(PALETTE))
            self.names = groups(game.clan)
            self.buttons = {}
            ui.text(self, (16, 9, 465, 38), "<b>Clan name colors</b>")
            ui.text(self, (16, 47, 536, 45), "Choose a Clan to change how its cats' names look.", small=True)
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


def install(screen_type):
    import pygame_gui
    from scripts.clan_package.settings import get_clan_setting
    from . import feature_ui as ui
    from .relationship_options import changed

    original, handle = screen_type.refresh_checkboxes, screen_type.handle_event

    def refresh(screen):
        original(screen)
        if screen.sub_menu == "general":
            y = list(screen.checkboxes).index(ENABLED) * 39
            button = ui.button(screen.checkboxes_text["container_general"],
                               (441, y + 2, 164, 32), "Edit colors")
            screen.checkboxes_text["ww_palette"] = button
            if not get_clan_setting(ENABLED):
                button.hide()

    def event(screen, ev):
        element = getattr(ev, "ui_element", None)
        if ev.type == pygame_gui.UI_BUTTON_START_PRESS and element is not None:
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

    screen_type.refresh_checkboxes = refresh
    screen_type.handle_event = event
