from contextvars import ContextVar
from random import choice
import re

from . import feature_ui as ui, name_generation


TOTALS = (4, 5, 6)
draft = ContextVar("neighbor_setup", default=None)


def active(screen):
    count = getattr(screen, "_ww_total", 4) - 1
    rows = getattr(screen, "_ww_neighbors", [])
    return rows[:count] + [("", "")] * max(0, count - len(rows))


def prefix(value):
    return re.sub(r"(?i)clan$", "", value.strip()).strip()


def problem(home, rows):
    used = {prefix(home).casefold()}
    for index, (name, _) in enumerate(rows, 1):
        if not name or len(name) > 11 or not re.fullmatch("[a-zA-Z]+", name):
            return f"Give Clan {index} a name of up to 11 letters."
        if name.casefold() in used:
            return f"{name}Clan is already taken. Choose another name."
        used.add(name.casefold())
    return ""


def populate(clan, factory, names, choose):
    screen = draft.get()
    rows = active(screen)
    reserved = [clan.displayname, prefix(clan.displayname)] + [name for name, _ in rows if name]
    for name, symbol in rows:
        if not name:
            name = name_generation.choose_clan(names, reserved, choose)
            reserved.append(name)
        clan.all_other_clans.append(factory(name=name, chosen_symbol=symbol))


def setup_row(screen, static):
    screen.elements["ww_total_label"] = static(
        ui.text(None, (141, 48, 136, 32), "Total Clans", centered=True)
    )
    for index, count in enumerate(TOTALS):
        screen.elements[f"ww_total_{count}"] = static(ui.button(
            None, (278 + index * 50, 48, 44, 30), str(count),
            enabled=count != screen._ww_total, tooltip=f"Your Clan and {count - 1} others",
        ))
    screen.elements["ww_customize"] = static(
        ui.button(None, (441, 48, 206, 30), "Clan customization")
    )


def editor(screen):
    import pygame
    import pygame_gui
    from scripts.cat.names import names
    from scripts.cat.sprites.load_sprites import sprites
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.elements.image_button import UIImageButton
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from .starting_preferences_ui import static

    class Picker(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(84, 106, 632, 488)))
            self.home = screen.elements["name_entry"].get_text()
            self.rows = active(screen)
            self.tabs = {}
            self.images = []
            self.tiles = {}
            self.index = 0
            ui.text(self, (16, 10, 485, 36), "<b>Clan customization</b>")
            ui.text(self, (16, 45, 575, 36), "Choose a neighboring Clan, then give it a name and a symbol.")
            for n, (name, symbol) in enumerate(self.rows):
                if not name:
                    name, symbol = self.roll()
                    self.rows[n] = (name, symbol)
                y = 88 + 58 * n
                self.images.append(self.emblem(symbol, 16, y, 40))
                tab = static(ui.button(self, (63, y + 3, 172, 34), name + "Clan"))
                self.tabs[tab] = n
            self.entry = pygame_gui.elements.UITextEntryLine(
                ui_scale(pygame.Rect(261, 90, 169, 31)), container=self, manager=MANAGER)
            self.entry.set_text_length_limit(15)
            self.ending = ui.text(self, (430, 90, 60, 32), "Clan")
            self.random = ui.button(self, (493, 89, 101, 32), "Random")
            self.search = pygame_gui.elements.UITextEntryLine(
                ui_scale(pygame.Rect(261, 134, 333, 29)), container=self, manager=MANAGER,
                placeholder_text="Search symbols")
            self.prev = ui.button(self, (261, 352, 97, 31), "Previous")
            self.counter = ui.text(self, (359, 352, 137, 32), "", centered=True)
            self.next = ui.button(self, (497, 352, 97, 31), "Next")
            self.note = ui.text(self, (15, 387, 583, 35), "", centered=True)
            self.cancel = ui.button(self, (330, 426, 118, 35), "Cancel")
            self.apply = ui.button(self, (458, 426, 136, 35), "Save Clans")
            self.select_group(0)

        def roll(self):
            used = [prefix(self.home)] + [name for name, _ in self.rows]
            name = name_generation.choose_clan(names.names_dict, used, choice, screen._ww_names)
            available = [s for s in sprites.clan_symbols if s not in {v for _, v in self.rows}]
            matches = [s for s in available if s.rstrip("0123456789") == "symbol" + name.upper()]
            return name, choice(matches or available or sprites.clan_symbols)

        def emblem(self, symbol, x, y, size):
            return pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect(x, y, size, size)), sprites.get_symbol(symbol, force_light=True),
                container=self, starting_height=3, manager=MANAGER)

        def select_group(self, index):
            self.index = index
            for tab, n in self.tabs.items():
                tab.select() if n == index else tab.unselect()
            name, symbol = self.rows[index]
            self.entry.set_text(name)
            self.search.set_text("")
            self.grid(sprites.clan_symbols.index(symbol) // 28)
            self.refresh()

        def refresh(self):
            name = prefix(self.entry.get_text())
            self.ending.set_text("" if self.entry.get_text().strip().lower().endswith("clan") else "Clan")
            self.rows[self.index] = (name, self.rows[self.index][1])
            error = problem(self.home, self.rows)
            self.note.set_text(error or "Enter the name without “Clan”.")
            self.apply.disable() if error else self.apply.enable()
            for tab, n in self.tabs.items():
                if n == self.index:
                    tab.set_text(name + "Clan" if name.isascii() and name.isalpha() else f"Clan {n + 1}")

        def grid(self, page):
            for button, (_, image) in self.tiles.items():
                button.kill()
                image.kill()
            self.tiles.clear()
            query = self.search.get_text().strip().casefold()
            symbols = [s for s in sprites.clan_symbols if query in s[6:].casefold()]
            self.page = page
            pages = (len(symbols) + 27) // 28
            self.prev.enable() if page else self.prev.disable()
            self.next.enable() if page + 1 < pages else self.next.disable()
            self.counter.set_text(f"{page + 1} / {pages}" if pages else "No matches")
            for i, symbol in enumerate(symbols[28 * page:28 * (page + 1)]):
                x, y = 262 + (i % 7) * 48, 172 + (i // 7) * 44
                image = self.emblem(symbol, x + 4, y + 2, 36)
                button = UIImageButton(ui_scale(pygame.Rect(x, y, 44, 42)), "",
                    object_id="#symbol_select_button", starting_height=4,
                    manager=MANAGER, container=self)
                self.tiles[button] = symbol, image
                if symbol == self.rows[self.index][1]:
                    button.disable()

        def process_event(self, event):
            item = getattr(event, "ui_element", None)
            if event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED:
                if item is self.entry:
                    self.refresh()
                    return True
                if item is self.search:
                    self.grid(0)
                    return True
            if event.type == pygame_gui.UI_BUTTON_START_PRESS:
                self.refresh()
                if item in self.tabs:
                    self.select_group(self.tabs[item])
                elif item is self.prev or item is self.next:
                    self.grid(self.page + (1 if item is self.next else -1))
                elif item in self.tiles or item is self.random:
                    if item is self.random:
                        self.rows[self.index] = self.roll()
                        self.select_group(self.index)
                    else:
                        self.rows[self.index] = self.rows[self.index][0], self.tiles[item][0]
                        self.grid(self.page)
                    self.images[self.index].set_image(sprites.get_symbol(self.rows[self.index][1], force_light=True))
                elif item is self.apply:
                    if not problem(self.home, self.rows):
                        screen._ww_neighbors[:len(self.rows)] = self.rows
                        screen.elements["error"].hide()
                        self.kill()
                elif item is self.cancel:
                    self.kill()
                else:
                    return super().process_event(event)
                return True
            return super().process_event(event)

    return Picker()
