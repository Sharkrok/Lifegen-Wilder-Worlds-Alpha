"""Edit the current Clan's name lists without rolling any cats or changing a save on Cancel."""

from . import feature_ui as ui
from . import name_generation as policy

HINT = {
    "prefixes": "Enter Moss for Mosspaw. Short lists can repeat in large litters.",
    "suffixes": "Enter leaf for Mossleaf. Rank endings like paw and star stay the same.",
    "clans": "Enter Willow for WillowClan. These names are for the dice and new neighbors.",
    "visitors": "Names for visiting loners, rogues and kittypets. Names with spaces are fine.",
}
PAGE = 12


def open_editor(screen, *, starting=False):
    import pygame
    import pygame_gui
    from scripts.cat.names import Name
    from scripts.clan_package.settings import get_clan_setting, set_clan_setting
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_get_value
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale
    from scripts.ui.windows.window_base_class import GameWindow
    from .name_cards import set_context
    from .relationship_options import changed

    class Names(GameWindow):
        def __init__(self):
            super().__init__(ui_scale(pygame.Rect(60, 37, 680, 626)))
            self.set_blocking(True)
            self.world = game.clan
            self.taken = (switch_get_value(Switch.clan_list) or ()) if starting else ()
            raw = screen._ww_names if starting else get_clan_setting(policy.POOL)
            saved = raw if isinstance(raw, dict) else {}
            self.draft = {}
            self.only = {}
            for key in policy.KINDS:
                for field in (key, "skip_" + key):
                    values = saved.get(field)
                    self.draft[field] = ", ".join(values) if isinstance(values, list) and all(
                        isinstance(x, str) for x in values) else ""
                self.only[key] = saved.get("only_" + key) is True

            self.label((20, 4, 606, 38), "<b>Names</b>", heading=True)
            self.label((20, 43, 636, 34), "Only future names in this save will change. Separate entries with commas.")
            self.tabs = {key: ui.button(self, (22 + 157*i, 86, 154, 32), title)
                         for i, (key, title) in enumerate(policy.KINDS.items())}
            self.hint = self.label((22, 124, 622, 53), "")
            self.label((22, 181, 88, 34), "<b>Add</b>")
            self.label((22, 221, 88, 34), "<b>Skip</b>")
            self.add = self.entry((104, 178, 538, 32))
            self.skip = self.entry((104, 218, 538, 32))
            self.toggle = ui.button(self, (22, 263, 184, 32), "Only my list",
                                    tooltip="Use just your additions for this tab.")
            self.clear = ui.button(self, (213, 263, 125, 32), "Reset tab")
            biome = getattr(screen, "biome_selected", None) if starting else getattr(self.world, "biome", None)
            self.biome = biome if biome in policy.BIOMES else "Forest"
            self.pack = ui.button(self, (353, 263, 144, 32), self.biome,
                                  tooltip="Click to cycle through the six habitats.")
            self.include = ui.button(self, (504, 263, 138, 32), "Add pack",
                                     tooltip="Add the displayed habitat’s names to this tab.")
            self.panel = ui.panel(self, (18, 310, 632, 197))
            self.label((16, 14, 88, 32), "<b>Find</b>", container=self.panel)
            self.query = self.entry((83, 11, 225, 32), container=self.panel)
            self.prev = ui.button(self.panel, (322, 11, 86, 32), "Prev")
            self.count = self.label((409, 15, 116, 32), "", centered=True, container=self.panel)
            self.next = ui.button(self.panel, (526, 11, 86, 32), "Next")
            self.preview = [
                self.label((18 + 202*i, 54, 194, 132), "", container=self.panel)
                for i in range(3)
            ]
            self.notice = self.label((20, 509, 620, 56), "")
            self.cancel = ui.button(self, (23, 565, 142, 35), "Cancel")
            self.apply = ui.button(self, (464, 565, 178, 35), "Use names" if starting else "Save names")
            self.select_tab("prefixes")

        def label(self, rect, text, *, container=None, **kwargs):
            widget = ui.text(container or self, rect, text, **kwargs)
            set_context(widget, False)
            return widget

        def entry(self, rect, *, container=None):
            return pygame_gui.elements.UITextEntryLine(
                ui_scale(pygame.Rect(rect)), manager=MANAGER, container=container or self)

        def remember(self):
            self.draft[self.kind] = self.add.get_text()
            self.draft["skip_" + self.kind] = self.skip.get_text()

        def select_tab(self, key):
            self.kind = key
            for tab, button in self.tabs.items():
                (button.select if tab == key else button.unselect)()
            self.hint.set_text(HINT[key])
            self.add.set_text(self.draft[key])
            self.skip.set_text(self.draft["skip_" + key])
            self.query.set_text("")
            self.refresh()

        def values(self):
            result = {}
            for kind, title in policy.KINDS.items():
                try:
                    for key in (kind, "skip_" + kind):
                        result[key] = policy.parse(self.draft[key], kind)
                except ValueError as error:
                    raise ValueError(f"{title}  •  {error}") from error
                if self.only[kind]:
                    result["only_" + kind] = True
            return result

        def refresh(self, page=0):
            self.remember()
            (self.toggle.select if self.only[self.kind] else self.toggle.unselect)()
            query = self.query.get_text().strip().casefold()
            self.apply.disable()
            self.pending = None
            items = []
            try:
                value = self.values()
                pool = policy.available(Name.names_dict, self.kind, value)
                choices = {name + "Clan" if self.kind == "clans" else name for name in pool}
                items = sorted((s for s in choices if query in s.casefold()), key=str.casefold)
                policy.validate(Name.names_dict, value, saved_clans=self.taken)
                self.pending = value
                self.apply.enable()
                count = f"{len(items)} of {len(choices)} names" if query else (
                    f"{len(choices)} names" if len(choices) != 1 else "1 name"
                )
                self.notice.set_text(f"{count}  •  "
                                     + ("Using your list only." if self.only[self.kind] else "Including the usual names."))
            except ValueError as error:
                self.notice.set_text(ui.safe(error))
            last = max(0, (len(items)-1)//PAGE)
            self.page = min(last, max(0, page))
            self.count.set_text(f"{self.page+1} / {last+1}")
            (self.prev.enable if self.page else self.prev.disable)()
            (self.next.enable if self.page < last else self.next.disable)()
            subset = items[self.page*PAGE:(self.page+1)*PAGE]
            for index, label in enumerate(self.preview):
                label.set_text("<br>".join(ui.safe(s) for s in subset[index::3]))
            if not items:
                self.preview[0].set_text("No matches")

        def process_event(self, event):
            element = getattr(event, "ui_element", None)
            if event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED and element in (self.add, self.skip, self.query):
                self.refresh()
                return True
            if event.type != pygame_gui.UI_BUTTON_START_PRESS or not self.alive():
                return super().process_event(event)
            if element is self.cancel:
                self.kill()
            elif element in self.tabs.values():
                self.remember()
                self.select_tab(next(key for key, tab in self.tabs.items() if tab is element))
            elif element is self.clear:
                self.add.set_text("")
                self.skip.set_text("")
                self.query.set_text("")
                self.only[self.kind] = False
                self.refresh()
            elif element is self.toggle:
                self.only[self.kind] = not self.only[self.kind]
                self.refresh()
            elif element is self.pack:
                biomes = list(policy.BIOMES)
                self.biome = biomes[(biomes.index(self.biome) + 1) % len(biomes)]
                self.pack.set_text(self.biome)
            elif element is self.include:
                words = policy.BIOMES[self.biome][list(policy.KINDS).index(self.kind)]
                try:
                    values = policy.parse(self.add.get_text() + ", " + words, self.kind)
                except ValueError as error:
                    self.notice.set_text(ui.safe(error))
                    return True
                self.add.set_text(", ".join(values))
                self.refresh()
            elif element in (self.prev, self.next):
                self.refresh(self.page + (1 if element is self.next else -1))
            elif element is self.apply:
                self.refresh()
                if self.pending is None or self.world is not game.clan:
                    return True
                if starting:
                    screen._ww_names = self.pending
                else:
                    set_clan_setting(policy.POOL, self.pending)
                    screen.settings_changed = True
                    changed()
                self.kill()
            else:
                return super().process_event(event)
            return True

    return Names()
