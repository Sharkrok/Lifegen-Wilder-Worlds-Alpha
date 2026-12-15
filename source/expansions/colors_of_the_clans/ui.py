from html import escape
from math import ceil

from .views import (
    SETTING,
    eligible,
    profile_text,
    forecast_text,
    offspring_options,
    percentage,
    name_lines,
    matches_filters,
    matching_offspring,
    sort_candidates,
)
from .coat_views import (
    profile_text,
    forecast_text,
    offspring_options,
    matching_offspring,
)
from .genetics import GeneticsError


def suspend_visibility(elements):

    hidden = []
    for button in elements:
        if button is not None and button.alive():
            hidden.append((button, bool(button.visible)))
            button.hide()

    def restore():
        for button, was_visible in hidden:
            if button.alive():
                button.show() if was_visible else button.hide()
        hidden.clear()

    return restore


def suspend_profile_navigation(profile):

    return suspend_visibility(
        getattr(profile, name, None)
        for name in ("previous_cat_button", "next_cat_button")
    )


def focused_enter(event, button):
    import pygame
    from scripts.game_structure.game.settings import game_setting_get

    return (
        event.type == pygame.KEYDOWN
        and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        and not event.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)
        and game_setting_get("keybinds")
        and button.is_focused
    )


def gene_modal(rect, title, on_close=None):
    import pygame
    import pygame_gui
    from scripts.game_structure.screen_settings import MANAGER
    from scripts.ui.scale import ui_scale_value
    from scripts.ui.windows.window_base_class import GameWindow

    class ClosingWindow(GameWindow):
        def kill(self):
            callback, self._gene_on_close = getattr(self, "_gene_on_close", None), None
            super().kill()
            if callback:
                callback()

        def process_event(self, event):
            consumed = super().process_event(event)

            return consumed or not self.alive()

    window = ClosingWindow(rect)
    window._gene_on_close = on_close
    width, height = window.get_container().get_abs_rect().size
    inset, body_top = ui_scale_value(32), ui_scale_value(40)
    pygame_gui.elements.UITextBox(
        "<b>" + escape(title) + "</b>",
        pygame.Rect(inset, ui_scale_value(5), width - 2 * inset, ui_scale_value(34)),
        object_id="#text_box_30_horizcenter",
        manager=MANAGER,
        container=window,
    )
    window.body = pygame_gui.core.UIContainer(
        pygame.Rect(0, body_top, width, height - body_top),
        manager=MANAGER,
        container=window,
    )
    return window


def preview_sprite(cat):

    import pygame
    from scripts.cat.pelts import Pelt
    from scripts.cat.sprites.load_sprites import sprites

    pelt = cat.pelt
    colours = [pelt.colour]
    if pelt.name in ("Tortie", "Calico"):
        colours.append(pelt.tortie_colour)
    supported = all(
        isinstance(value, str)
        and (
            value.removesuffix("_MODERN") in Pelt.all_pelt_colours
            or "colours_agouti" + value + "12" in sprites.sprites
        )
        for value in colours
    )
    if pelt.name in ("Tortie", "Calico"):
        supported = supported and (
            pelt.tortie_marking in Pelt.tortie_patches
            or "patches_tortie" + str(pelt.tortie_marking) + "12" in sprites.sprites
        )
    if supported:
        return cat.sprite, ""
    surface = pygame.Surface((75, 75), pygame.SRCALPHA)
    pygame.draw.rect(surface, "#ad9c74", surface.get_rect(), border_radius=8)

    pygame.draw.ellipse(surface, "#514a3a", (15, 27, 43, 35))
    pygame.draw.circle(surface, "#514a3a", (42, 23), 15)
    pygame.draw.polygon(surface, "#514a3a", [(29, 15), (29, 2), (40, 12)])
    pygame.draw.polygon(surface, "#514a3a", [(45, 12), (56, 3), (56, 24)])
    return (
        surface,
        "Saved appearance uses artwork unavailable in this build. Gene information is still accessible.",
    )


class GeneWindow:
    def __init__(self, cat, profile=None, *, resume=None):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        self.cat = cat
        self.mode = "profile"
        self.kit_page = 0
        self.selector_states = {}
        self.selected = {
            "female": cat if eligible(cat, "female") else None,
            "male": cat if eligible(cat, "male") else None,
        }
        if resume is not None:
            self.mode, self.kit_page, self.selector_states, self.selected = resume
        self.content = []
        self.grid_widgets = []
        self.cards = {}
        self.child = None
        restore = suspend_profile_navigation(profile) if profile is not None else None

        def on_close():
            if restore is not None:
                restore()
            if getattr(profile, "_ww_gene_window", None) is self:
                profile._ww_gene_window = None
                entry = getattr(profile, "_ww_gene_button", None)
                if (
                    profile.the_cat is cat
                    and entry is not None
                    and entry.alive()
                    and entry.visible
                    and entry.is_enabled
                ):
                    MANAGER.set_focus_set(entry.get_focus_set())

        self.window = gene_modal(
            ui_scale(pygame.Rect(20, 25, 760, 650)), "Genetics", on_close
        )
        self.draw()

    def button(self, rect, text, tooltip=None):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.generate_button import get_button_dict, ButtonStyles

        widget = UISurfaceImageButton(
            ui_scale(pygame.Rect(rect)),
            text,
            get_button_dict(ButtonStyles.SQUOVAL, rect[2:]),
            manager=MANAGER,
            container=self.window.body,
            tool_tip_text=tooltip,
            object_id="@buttonstyles_squoval",
        )
        self.content.append(widget)
        return widget

    def text(self, rect, text):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
        from scripts.ui.scale import ui_scale

        widget = UITextBoxTweaked(
            escape(text).replace("\n", "<br>"),
            ui_scale(pygame.Rect(rect)),
            manager=MANAGER,
            container=self.window.body,
            object_id="#text_box_30_horizleft",
        )
        self.content.append(widget)
        return widget

    def image(self, rect, sprite, tooltip=""):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale, ui_scale_dimensions

        image = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect(rect)),
            pygame.transform.scale(sprite, ui_scale_dimensions(rect[2:])),
            manager=MANAGER,
            container=self.window.body,
        )
        if tooltip:
            image.set_tooltip(tooltip)
        self.content.append(image)
        return image

    def label(self, rect, text, heading=False):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        label = pygame_gui.elements.UILabel(
            ui_scale(pygame.Rect(rect)),
            text,
            manager=MANAGER,
            container=self.window.body,
            object_id="#text_box_30" if heading else "#text_box_22",
        )
        self.content.append(label)
        return label

    def name_label(self, rect, name, grid=False):
        from scripts.ui.scale import ui_scale_value

        probe = self.label((rect[0], rect[1], rect[2], 20), "")
        lines = name_lines(
            name,
            ui_scale_value(rect[2] - 6),
            lambda text: probe.font.get_rect(text).width,
        )
        self.content.remove(probe)
        probe.kill()
        labels = []
        y = rect[1] + max(0, (rect[3] - len(lines) * 18) // 2)
        for line in lines:
            label = self.label((rect[0], y, rect[2], 18), line)
            label.set_tooltip(escape(str(name)))
            labels.append(label)
            y += 18
        if grid:
            for label in labels:
                self.content.remove(label)
            self.grid_widgets.extend(labels)
        return lines

    def kitten_sprite(self, option):

        from copy import copy
        import pygame
        from scripts.cat.enums import CatAge
        from scripts.cat.sprites.display_sprites import generate_sprite

        view = copy(self.selected["female"])
        view.pelt = copy(view.pelt)
        view.pelt.name = "SingleColour"
        view.pelt.colour = option["colour"] or "GREY"
        if option.get("tortie_colour"):
            from scripts.cat.pelts import Pelt

            view.pelt.name = "Tortie"
            view.pelt.tortie_colour = option["tortie_colour"]
            view.pelt.tortie_base = view.pelt.tortie_pattern = "single"
            view.pelt.tortie_marking = Pelt.tortie_patches[0]

        from scripts.cat.pelts import Pelt

        unavailable = view.pelt.colour not in Pelt.all_pelt_colours
        if unavailable:
            view.pelt.colour = "GREY"
        view.pelt.length = option["length"]
        view.pelt.white_patches = view.pelt.points = view.pelt.vitiligo = None
        view.pelt.tint = None
        view.pelt.eye_colour, view.pelt.eye_colour2 = "AMBER", None
        view.pelt.scars, view.pelt.accessories = [], []
        view.pelt.paralyzed = False
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        from .finish_generation import detached

        mother, father = self.selected["female"], self.selected["male"]
        identity = repr(
            (
                "offspring-finish",
                mother.ID,
                father.ID,
                option.get("sex"),
                option.get("colour"),
                option.get("tortie_colour"),
                option.get("length"),
            )
        )
        view = detached(
            view, game, Cat, identity=identity, parent1=mother.ID, parent2=father.ID
        )
        art = generate_sprite(
            view,
            life_state=CatAge.KITTEN,
            scars_hidden=True,
            acc_hidden=True,
            always_living=True,
            disable_sick_sprite=True,
        )
        if option["colour"] is None or unavailable:
            art = pygame.mask.from_surface(art).to_surface(
                setcolor="#514a3a", unsetcolor=(0, 0, 0, 0)
            )
        return art

    def draw(self):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.generate_box import get_box, BoxStyles
        from scripts.ui.elements.sprite_button import UISpriteButton

        for widget in self.content + self.grid_widgets:
            widget.kill()
        self.content, self.grid_widgets, self.kit_cards = [], [], {}
        self.reveal = bool(game_setting_get(SETTING, default=False))
        self.toggle = self.button(
            (10, 5, 240, 30),
            "Hidden genes: " + ("On" if self.reveal else "Off"),
            "Show saved alleles and carriers. When off, predictions use visible traits only.",
        )
        self.mode_button = self.button(
            (490, 5, 240, 30),
            "Offspring preview" if self.mode == "profile" else "Gene details",
        )
        self.chances_button = (
            self.button((255, 5, 230, 30), "Trait chances")
            if self.mode == "query"
            else None
        )
        self.finish_button = None
        if self.mode == "profile":
            self.profile_output = profile_text(self.cat, self.reveal)
            self.body_text = self.text((10, 45, 720, 500), self.profile_output)
            return
        for index, sex in enumerate(("female", "male")):
            parent = self.selected[sex]
            x = 10 + index * 380
            self.label((x, 45, 340, 25), sex.capitalize() + " parent")
            if parent:
                sprite, warning = preview_sprite(parent)
                self.image((x + 115, 75, 110, 110), sprite, warning)
            self.name_label(
                (x, 185, 340, 36), str(parent.name) if parent else "None selected"
            )
        self.female_tab = self.button((90, 222, 180, 30), "Choose female")
        self.male_tab = self.button((470, 222, 180, 30), "Choose male")
        self.result_output = forecast_text(
            self.selected["female"], self.selected["male"], self.reveal
        )
        self.kit_options = []
        try:
            self.kit_options = offspring_options(
                self.selected["female"], self.selected["male"], self.reveal
            )
        except (GeneticsError, ValueError):
            pass
        self.kit_pages = max(1, ceil(len(self.kit_options) / 4))
        self.kit_page = max(0, min(self.kit_page, self.kit_pages - 1))
        self.image(
            (10, 265, 720, 275), get_box(BoxStyles.ROUNDED_BOX, (720, 275))
        ).disable()
        self.label(
            (20, 275, 700, 25), "Possible kits - base colour and fur", heading=True
        )
        for index, option in enumerate(
            self.kit_options[self.kit_page * 4 : (self.kit_page + 1) * 4]
        ):
            x = 10 + index * 180
            title = (
                option.get("label")
                or (option["colour"] or "Colour unresolved").capitalize()
                + ", "
                + option["length"]
            )
            offspring = "daughter" if option["sex"] == "female" else "son"
            details = f"{escape(title)} fur\n{percentage(option['probability'])} per {offspring}"
            sprite = UISpriteButton(
                ui_scale(pygame.Rect(x + 30, 310, 120, 120)),
                self.kitten_sprite(option),
                manager=MANAGER,
                container=self.window.body,
                tool_tip_text=details,
            )
            self.content.append(sprite)
            self.kit_cards[sprite.button] = option
        if self.kit_options:
            self.label(
                (20, 489, 700, 22),
                "Hover for coat details. Select a kit to see matching offspring.",
            )
            self.label((20, 511, 700, 22), "Eyes and markings are illustrative.")
        else:
            self.text((50, 330, 640, 155), self.result_output)
        self.kit_previous = self.button((10, 555, 130, 30), "Previous")
        self.kit_next = self.button((600, 555, 130, 30), "Next")
        self.label(
            (245, 555, 250, 30),
            f"Kit possibilities: {self.kit_page + 1} / {self.kit_pages}",
        )
        if self.kit_page == 0:
            self.kit_previous.disable()
        if self.kit_page >= self.kit_pages - 1:
            self.kit_next.disable()

    def handle(self, event):
        import pygame
        import pygame_gui
        from scripts.game_structure.game.settings import (
            game_setting_get,
            game_setting_set,
            game_settings_save,
        )

        if self.child and not self.child.window.alive():
            self.child = None
        if (
            event.type == pygame.KEYDOWN
            and event.key == pygame.K_ESCAPE
            and game_setting_get("keybinds")
        ):
            if isinstance(self.child, ParentSelectionWindow) and self.child.handle(
                event
            ):
                return True
            (self.child or self).close()
            return True
        if self.child:
            self.child.handle(event)
            return True
        if self.chances_button is not None and focused_enter(
            event, self.chances_button
        ):
            self.child = TraitChancesWindow(self)
            return True
        if (
            event.type
            in (pygame_gui.UI_BUTTON_PRESSED, pygame_gui.UI_BUTTON_DOUBLE_CLICKED)
            and event.ui_element in self.kit_cards
        ):
            option = self.kit_cards[event.ui_element]
            self.child = OffspringWindow(
                self.selected["female"],
                self.selected["male"],
                option,
                self.kitten_sprite(option),
                self.reveal,
                [self.window.get_container()],
            )
            return True
        if event.type != pygame_gui.UI_BUTTON_START_PRESS:
            return False
        button = event.ui_element
        if button == self.toggle:
            game_setting_set(SETTING, not self.reveal)
            game_settings_save()
            self.kit_page = 0
            self.draw()
        elif button == self.mode_button:
            self.mode = "query" if self.mode == "profile" else "profile"
            self.draw()
        elif self.mode == "query":
            if button == self.chances_button:
                self.child = TraitChancesWindow(self)
            elif button in (self.female_tab, self.male_tab):
                self.child = ParentSelectionWindow(
                    self, "female" if button == self.female_tab else "male"
                )
            elif button in (self.kit_previous, self.kit_next):
                self.kit_page += -1 if button == self.kit_previous else 1
                self.draw()
        return True

    def close(self):
        if getattr(self, "child", None):
            self.child.close()
        self.window.kill()


class TraitChancesWindow(GeneWindow):
    def __init__(self, owner):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        self.content, self.grid_widgets, self.child = [], [], None

        def on_close():
            if owner.child is self:
                owner.child = None
                if owner.window.alive():
                    MANAGER.set_focus_set(owner.chances_button.get_focus_set())

        self.window = gene_modal(
            ui_scale(pygame.Rect(70, 35, 660, 630)), "Offspring trait chances", on_close
        )
        self.body_text = self.text((10, 10, 620, 520), owner.result_output)
        self.done = self.button((220, 535, 200, 30), "Back to preview")
        if game_setting_get("keybinds"):
            MANAGER.set_focus_set(self.done.get_focus_set())
            if self.body_text.scroll_bar is not None:
                self.label((10, 535, 200, 30), "PgUp / PgDn to read")

    def handle(self, event):
        import pygame
        import pygame_gui
        from scripts.game_structure.game.settings import game_setting_get

        if (
            focused_enter(event, self.done)
            or event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element is self.done
        ):
            self.close()
        elif (
            event.type == pygame.KEYDOWN
            and event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN)
            and not event.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI)
            and game_setting_get("keybinds")
            and (rail := self.body_text.scroll_bar) is not None
        ):
            direction = 1 if event.key == pygame.K_PAGEDOWN else -1
            target = rail.start_percentage + direction * rail.visible_percentage
            rail.set_scroll_from_start_percentage(
                max(0, min(1 - rail.visible_percentage, target))
            )
        return True


class ParentSelectionWindow(GeneWindow):
    def __init__(self, owner, sex, *, resume=None):
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        self.owner, self.sex = owner, sex
        self.pending = owner.selected[sex]
        self.page, self.child = 0, None
        self.keyboard_choice, self.keyboard_widget = None, None
        self.keyboard_frame = None
        state = owner.selector_states.get(sex, {})
        if resume is not None:
            state, self.pending, self.page, menu_index, search_focused, choice = resume
        self.search_text = state.get("search", "")
        self.clan_filter, self.age_filter = (
            state.get("clan", "All Clans"),
            state.get("age", "All adults"),
        )
        self.single_only, self.unrelated_only = (
            state.get("single", False),
            state.get("unrelated", False),
        )
        self.sort_order = state.get("sort", "Name")
        self.content, self.grid_widgets, self.cards = [], [], {}
        self.window = gene_modal(
            ui_scale(pygame.Rect(20, 25, 760, 650)),
            "Choose " + sex + " parent",
            self.remember,
        )
        self.draw()
        if resume is not None:
            if menu_index is not None:
                self.filter_menus[menu_index].open()
            elif search_focused:
                MANAGER.set_focus_set(self.search)
            if choice is not None:
                self.focus_control(choice)

    def filter_menu(self, rect, field, options, *, prefix=""):
        import pygame
        from pygame_gui.core import UIContainer
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.elements.dropdown import UIDropDown
        from scripts.ui.scale import ui_scale

        class FilterDropdown(UIDropDown):
            def update(menu, time_delta):
                was_open = menu.is_open
                super().update(time_delta)
                if menu.is_open and not was_open:
                    self.close_other_filters(menu)
                menu.apply_filter()

            def apply_filter(menu):
                if menu.selected_list and menu.selected_list[0] != getattr(self, field):
                    value = menu.selected_list[0]
                    setattr(self, field, value)
                    menu.parent_button.set_text(prefix + value)
                    self.page = 0
                    self.refresh_grid()

        x, y, width, height = rect
        container = UIContainer(
            ui_scale(pygame.Rect(x, y, width, height * (len(options) + 1))),
            manager=MANAGER,
            container=self.window.body,
            starting_height=4,
        )
        self.content.append(container)
        selected = getattr(self, field)
        return FilterDropdown(
            pygame.Rect(0, 0, width, height),
            prefix + selected,
            options,
            manager=MANAGER,
            container=container,
            starting_selection=[selected],
        )

    def draw(self):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.generate_box import get_box, BoxStyles

        for widget in self.content + self.grid_widgets:
            widget.kill()
        self.content, self.grid_widgets, self.cards = [], [], {}
        self.image(
            (10, 8, 720, 34), get_box(BoxStyles.ROUNDED_BOX, (720, 34))
        ).disable()
        self.search = pygame_gui.elements.UITextEntryLine(
            ui_scale(pygame.Rect(20, 12, 700, 27)),
            manager=MANAGER,
            container=self.window.body,
            initial_text=self.search_text,
            object_id="#search_entry_box",
            placeholder_text="general.name_search",
        )
        self.search.set_tooltip("Search living adult " + self.sex + " cats by name.")
        self.content.append(self.search)
        self.filter_menus = (
            self.filter_menu(
                (10, 50, 175, 30),
                "clan_filter",
                ("All Clans", "Home Clan", "Other Clans"),
            ),
            self.filter_menu(
                (195, 50, 175, 30),
                "age_filter",
                ("All adults", "12-47 moons", "48-119 moons", "120+ moons"),
            ),
            self.filter_menu(
                (380, 50, 230, 30),
                "sort_order",
                ("Name", "Age: youngest", "Age: oldest", "Rank"),
                prefix="Sort: ",
            ),
        )
        self.single_button = self.button(
            (10, 90, 175, 30), "Single: " + ("On" if self.single_only else "Off")
        )
        self.unrelated_button = self.button(
            (195, 90, 175, 30),
            "Unrelated: " + ("On" if self.unrelated_only else "Off"),
            "Exclude relatives of the other selected parent, including cousins.",
        )
        self.label((380, 90, 350, 30), "Living adult " + self.sex + " cats")
        self.previous = self.button((10, 465, 130, 30), "Previous")
        self.next = self.button((600, 465, 130, 30), "Next")
        self.page_label = self.label((245, 465, 250, 30), "")
        self.name_label(
            (10, 505, 720, 36),
            "Selected: " + (str(self.pending.name) if self.pending else "None"),
        )
        self.cancel = self.button((10, 555, 130, 30), "Cancel")
        self.accept = self.button((600, 555, 130, 30), "Accept")
        if not self.pending:
            self.accept.disable()
        self.refresh_grid()

    def refresh_grid(self):
        import pygame
        from scripts.cat.cats import Cat
        from scripts.game_structure import game
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.elements.sprite_button import UISpriteButton

        for widget in self.grid_widgets:
            widget.kill()
        self.grid_widgets, self.cards, self.displayed_names = [], {}, []
        opposite = self.owner.selected["male" if self.sex == "female" else "female"]
        candidates = sort_candidates(
            [
                c
                for c in Cat.all_cats_list
                if eligible(c, self.sex)
                and self.search_text.casefold().strip() in str(c.name).casefold()
                and matches_filters(
                    c,
                    opposite,
                    self.clan_filter,
                    self.age_filter,
                    self.single_only,
                    self.unrelated_only,
                    game.clan.your_cat.status.group_ID,
                )
            ],
            self.sort_order,
        )
        self.pages = max(1, ceil(len(candidates) / 12))
        self.page = max(0, min(self.page, self.pages - 1))
        self.page_label.set_text(
            f"{self.page + 1} / {self.pages} · {len(candidates)} cats"
        )
        self.previous.enable() if self.page else self.previous.disable()
        self.next.enable() if self.page < self.pages - 1 else self.next.disable()
        for index, cat in enumerate(candidates[self.page * 12 : (self.page + 1) * 12]):
            x, y = 10 + (index % 4) * 180, 140 + (index // 4) * 100
            art, warning = preview_sprite(cat)
            if self.pending and cat.ID == self.pending.ID:
                backdrop = pygame.Surface((64, 64), pygame.SRCALPHA)
                pygame.draw.circle(backdrop, "#dccb9f", (32, 32), 31)
                image = self.image((x + 58, y - 2, 64, 64), backdrop)
                self.content.remove(image)
                self.grid_widgets.append(image)
            tooltip = f"{cat.name} · {cat.moons} moons"
            if warning:
                tooltip += "\n" + warning
            sprite = UISpriteButton(
                ui_scale(pygame.Rect(x + 60, y, 60, 60)),
                art,
                cat_id=cat.ID,
                cat_object=cat,
                manager=MANAGER,
                container=self.window.body,
                tool_tip_text=escape(tooltip),
            )
            self.grid_widgets.append(sprite)
            self.cards[sprite.button] = cat
            self.displayed_names.append(
                (
                    str(cat.name),
                    self.name_label((x, y + 62, 180, 36), str(cat.name), grid=True),
                )
            )
        if not candidates:
            message = self.text(
                (40, 220, 660, 80),
                "No matching cats. Try changing the filters or name search.",
            )
            self.content.remove(message)
            self.grid_widgets.append(message)

    def filters(self):
        return {
            "search": self.search_text,
            "clan": self.clan_filter,
            "age": self.age_filter,
            "single": self.single_only,
            "unrelated": self.unrelated_only,
            "sort": self.sort_order,
        }

    def remember(self):
        self.owner.selector_states[self.sex] = self.filters()

    def display_state(self):
        menu_index = next(
            (index for index, menu in enumerate(self.filter_menus) if menu.is_open),
            None,
        )
        return (
            self.filters(),
            self.pending,
            self.page,
            menu_index,
            self.search.is_focused,
            self.keyboard_choice,
        )

    def close_other_filters(self, current):
        for menu in self.filter_menus:
            if menu is not current and menu.is_open:
                menu.close()

    def keyboard_controls(self):
        for index, menu in enumerate(self.filter_menus):
            if menu.is_open:
                return {
                    ("option", index, value): button
                    for value, button in menu.child_button_dicts.items()
                    if button.is_enabled and button.visible
                }
        controls = {
            ("search",): self.search,
            **{
                ("filter", index): menu.parent_button
                for index, menu in enumerate(self.filter_menus)
            },
            ("single",): self.single_button,
            ("unrelated",): self.unrelated_button,
            **{("cat", cat.ID): button for button, cat in self.cards.items()},
            ("previous",): self.previous,
            ("next",): self.next,
            ("cancel",): self.cancel,
            ("accept",): self.accept,
        }
        return {
            action: widget
            for action, widget in controls.items()
            if widget.is_enabled and widget.visible
        }

    def focus_control(self, action):
        from pygame_gui.elements import UIImage
        from scripts.game_structure.screen_settings import MANAGER, screen_scale
        from scripts.ui.generate_box import get_box, BoxStyles

        previous = self.keyboard_widget
        if previous is not None and previous is not self.search and previous.alive():
            previous.unselect()
        if self.keyboard_frame is not None:
            self.keyboard_frame.kill()
            self.keyboard_frame = None
        widget = self.keyboard_controls().get(action) if action is not None else None
        self.keyboard_choice, self.keyboard_widget = (
            (action, widget) if widget is not None else (None, None)
        )
        if widget is not None:
            MANAGER.set_focus_set(widget.get_focus_set())
            if widget is not self.search:
                widget.select()
                x, y = self.window.body.get_abs_rect().topleft
                rect = widget.get_abs_rect().move(-x, -y)
                dimensions = tuple(ceil(length / screen_scale) for length in rect.size)
                self.keyboard_frame = UIImage(
                    rect,
                    get_box(BoxStyles.SELECTION_BOX, dimensions),
                    manager=MANAGER,
                    container=self.window.body,
                    starting_height=10,
                )
                self.keyboard_frame.disable()

    def handle_key(self, event):
        import pygame
        from scripts.game_structure.game.settings import game_setting_get

        if not game_setting_get("keybinds"):
            return False
        modifiers = getattr(event, "mod", 0)
        if modifiers & (pygame.KMOD_CTRL | pygame.KMOD_ALT | pygame.KMOD_GUI):
            return False
        if event.key == pygame.K_ESCAPE:
            for index, menu in enumerate(self.filter_menus):
                if menu.is_open:
                    menu.close()
                    self.focus_control(("filter", index))
                    return True
            return False
        search_focused = self.search.is_focused
        if search_focused and event.key != pygame.K_TAB:
            return False
        controls = self.keyboard_controls()
        order = tuple(controls)
        if not order:
            return False
        focused = ("search",) if search_focused else self.keyboard_choice
        if event.key in (pygame.K_TAB, pygame.K_UP, pygame.K_DOWN):
            backwards = event.key == pygame.K_UP or (
                event.key == pygame.K_TAB and modifiers & pygame.KMOD_SHIFT
            )
            index = (
                order.index(focused) + (-1 if backwards else 1)
                if focused in order
                else (-1 if backwards else 0)
            )
            self.focus_control(order[index % len(order)])
            return True
        if (
            event.key not in (pygame.K_RETURN, pygame.K_KP_ENTER)
            or focused not in controls
        ):
            return False
        if focused[0] == "filter":
            menu = self.filter_menus[focused[1]]
            self.close_other_filters(menu)
            menu.open()
            self.focus_control(next(iter(self.keyboard_controls()), None))
            return True
        if focused[0] == "option":
            _, index, value = focused
            menu = self.filter_menus[index]
            menu.disable_child(value, controls[focused])
            menu.close()
            menu.apply_filter()
            self.focus_control(("filter", index))
            return True
        if focused != ("search",) and self.activate(controls[focused]):
            if self.window.alive():
                available = self.keyboard_controls()
                self.focus_control(focused if focused in available else ("search",))
            return True
        return False

    def handle(self, event):
        import pygame
        import pygame_gui

        if event.type == pygame.KEYDOWN:
            return self.handle_key(event)
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.focus_control(None)
        if (
            event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED
            and event.ui_element == self.search
        ):
            self.search_text = self.search.get_text()
            self.page = 0
            self.refresh_grid()
            return True
        if (
            event.type == pygame_gui.UI_BUTTON_START_PRESS
            and event.ui_element.is_enabled
        ):
            return self.activate(event.ui_element)
        return False

    def activate(self, button):
        if button == self.accept:
            if self.pending and eligible(self.pending, self.sex):
                self.owner.selected[self.sex] = self.pending
                self.owner.kit_page = 0
                self.close()
                self.owner.draw()
        elif button == self.cancel:
            self.close()
        elif button in self.cards:
            self.pending = self.cards[button]
            self.draw()
        elif button in (self.previous, self.next):
            self.page += -1 if button == self.previous else 1
            self.refresh_grid()
        else:
            if button == self.single_button:
                self.single_only = not self.single_only
            elif button == self.unrelated_button:
                self.unrelated_only = not self.unrelated_only
            else:
                return False
            self.page = 0
            self.draw()
        return True


class OffspringWindow(GeneWindow):
    def __init__(
        self,
        female,
        male,
        option,
        sprite,
        reveal,
        parent_widgets=(),
        *,
        resume=(False, 0),
    ):
        import pygame
        import pygame_gui
        from copy import deepcopy
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        self.female, self.male = female, male
        self.option, self.sprite, self.reveal = deepcopy(option), sprite, reveal
        self.show_dead, self.page = resume
        self.content, self.grid_widgets = [], []
        self.child = None

        self.window = gene_modal(
            ui_scale(pygame.Rect(120, 55, 560, 580)), "Matching offspring"
        )
        self.draw()
        self.window._gene_on_close = suspend_visibility(parent_widgets)

    def draw(self):
        from scripts.cat.cats import Cat

        for widget in self.content:
            widget.kill()
        self.content = []
        self.image((228, 5, 100, 100), self.sprite)
        title = (
            self.option.get("label")
            or (self.option["colour"] or "Colour unresolved").capitalize()
            + ", "
            + self.option["length"]
        ) + " fur"
        self.label((10, 105, 525, 22), title, heading=True)
        self.name_label(
            (10, 127, 525, 36), str(self.female.name) + " × " + str(self.male.name)
        )
        self.dead_toggle = self.button(
            (385, 10, 150, 30), "Show dead: " + ("On" if self.show_dead else "Off")
        )
        note = (
            "Matching uses recorded base colour and fur. Exact markings and unrecorded genes may differ. "
            "Known gene information is shown where available."
        )
        if not self.reveal:
            note += " Hidden genes are off; only visible traits are compared."
        if self.show_dead and (
            set(getattr(self.female, "faded_offspring", []))
            & set(getattr(self.male, "faded_offspring", []))
        ):
            note += "\nFully faded archives may no longer retain comparable coat or gene data."
        self.label((10, 164, 525, 22), "Base coat and fur matches").set_tooltip(note)
        self.matches = matching_offspring(
            self.female,
            self.male,
            self.option,
            Cat.all_cats_list,
            self.show_dead,
            self.reveal,
        )
        pages = max(1, ceil(len(self.matches) / 6))
        self.page = min(self.page, pages - 1)
        self.label(
            (10, 186, 525, 22),
            f"{len(self.matches)} matching offspring · "
            + ("living and deceased" if self.show_dead else "living"),
        )
        self.listed_cats = []
        for index, row in enumerate(self.matches[self.page * 6 : (self.page + 1) * 6]):
            cat = row["cat"]
            x, y = 10 + (index % 3) * 180, 212 + (index // 3) * 134
            art, warning = preview_sprite(cat)
            self.image((x + 55, y, 60, 60), art, warning)
            self.name_label((x, y + 62, 165, 36), str(cat.name))
            state = "deceased" if cat.dead or getattr(cat, "faded", False) else "living"
            self.label(
                (x, y + 98, 165, 18), f"{cat.moons} moons · {state}"
            ).set_tooltip(row["match"])
            caption = row["genes"] or (
                "Genes unresolved" if "unresolved" in row["match"] else ""
            )
            if caption:
                self.label((x, y + 116, 165, 18), caption).set_tooltip(row["match"])
            self.listed_cats.append(cat)
        if not self.matches:
            self.label(
                (10, 260, 525, 30),
                "This pair has no matching "
                + ("recorded offspring." if self.show_dead else "living offspring."),
            )
            self.label(
                (10, 295, 525, 30),
                "Try Show dead to include deceased offspring."
                if not self.show_dead
                else "Missing historical genes are never invented.",
            )
        self.previous = self.button((10, 485, 120, 27), "Previous")
        self.next = self.button((415, 485, 120, 27), "Next")
        self.label((200, 485, 156, 27), f"{self.page + 1} / {pages}")
        if self.page == 0:
            self.previous.disable()
        if self.page >= pages - 1:
            self.next.disable()

    def handle(self, event):
        import pygame_gui

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element == self.dead_toggle:
                self.show_dead = not self.show_dead
                self.page = 0
                self.draw()
            elif event.ui_element in (self.previous, self.next):
                self.page += -1 if event.ui_element == self.previous else 1
                self.draw()
            return True
        return False


def capture_display(profile):
    popup = getattr(profile, "_ww_gene_window", None)
    if popup is None or not popup.window.alive():
        return None
    from scripts.game_structure import game
    from integration.core_features.journal_ui import reading_position
    from .pedigree_ui import FamilyGenes

    root = (
        popup.mode,
        popup.kit_page,
        popup.selector_states.copy(),
        popup.selected.copy(),
    )
    position = reading_position(popup.body_text) if popup.mode == "profile" else None
    child = popup.child
    nested = None
    if child is not None and child.window.alive():
        if isinstance(child, ParentSelectionWindow):
            nested = "parent", (child.sex, child.display_state())
        elif isinstance(child, TraitChancesWindow):
            nested = "chances", reading_position(child.body_text)
        elif isinstance(child, OffspringWindow):
            nested = "offspring", (child.option, child.show_dead, child.page)
        elif isinstance(child, FamilyGenes):
            nested = (
                "family",
                (child.prepared, child.message, reading_position(child.body_text)),
            )
    return game.clan, popup.cat, root, position, nested


def restore_display(profile, state):
    from scripts.game_structure import game
    from integration.core_features.journal_ui import restore_reading_position

    clan, cat, root, position, nested = state
    if clan is not game.clan or cat is not profile.the_cat:
        return
    popup = profile._ww_gene_window = GeneWindow(cat, profile=profile, resume=root)
    if position is not None:
        restore_reading_position(popup.body_text, position)
    if nested is None:
        return
    kind, detail = nested
    if kind == "parent":
        sex, resume = detail
        popup.child = ParentSelectionWindow(popup, sex, resume=resume)
    elif kind == "chances":
        popup.child = TraitChancesWindow(popup)
        restore_reading_position(popup.child.body_text, detail)
    elif kind == "offspring":
        option, show_dead, page = detail
        popup.child = OffspringWindow(
            popup.selected["female"],
            popup.selected["male"],
            option,
            popup.kitten_sprite(option),
            popup.reveal,
            [popup.window.get_container()],
            resume=(show_dead, page),
        )
    elif kind == "family":
        from .pedigree_runtime import enabled
        from .pedigree_ui import FamilyGenes

        if enabled(game):
            prepared, message, position = detail
            popup.child = FamilyGenes(popup, resume=(prepared, message))
            restore_reading_position(popup.child.body_text, position)


def install_profile(owner):
    if getattr(owner, "_ww_genes_ui_installed", False):
        raise RuntimeError("Gene profile UI already installed")
    native_build, native_clear, native_handle = (
        owner.build_profile,
        owner.clear_profile,
        owner.handle_event,
    )

    def clear(self):
        popup = getattr(self, "_ww_gene_window", None)
        self._ww_gene_window = None
        if popup:
            popup.close()
        button = getattr(self, "_ww_gene_button", None)
        if button:
            button.kill()
        self._ww_gene_button = None
        return native_clear(self)

    def build(self):
        result = native_build(self)
        import pygame
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale
        from scripts.ui.generate_button import get_button_dict, ButtonStyles
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton

        old = getattr(self, "_ww_gene_button", None)
        if old:
            old.kill()
        self._ww_gene_button = UISurfaceImageButton(
            ui_scale(pygame.Rect(610, 110, 165, 30)),
            "Gene information",
            get_button_dict(ButtonStyles.SQUOVAL, (165, 30)),
            manager=MANAGER,
            object_id="@buttonstyles_squoval",
            tool_tip_text="View genes and compare possible offspring from two cats.",
        )
        return result

    def handle(self, event):
        import pygame_gui

        popup = getattr(self, "_ww_gene_window", None)
        if popup and popup.window.alive():
            popup.handle(event)
            return
        self._ww_gene_window = None
        entry = getattr(self, "_ww_gene_button", None)
        if (
            entry is not None
            and entry.alive()
            and entry.visible
            and entry.is_enabled
            and (
                focused_enter(event, entry)
                or event.type == pygame_gui.UI_BUTTON_START_PRESS
                and event.ui_element is entry
            )
        ):
            self._ww_gene_window = GeneWindow(self.the_cat, profile=self)
            return
        return native_handle(self, event)

    owner.build_profile, owner.clear_profile, owner.handle_event = build, clear, handle
    native_prepare = getattr(owner, "display_change_prepare_rebuild", None)
    native_rebuild = getattr(owner, "display_change_rebuild", None)
    if native_prepare is not None and native_rebuild is not None:

        def prepare(self, state):
            native_prepare(self, state)
            state["ww_genetics"] = capture_display(self)

        def rebuild(self, state):
            native_rebuild(self, state)
            genetics = state.get("ww_genetics")
            if genetics is not None:
                restore_display(self, genetics)

        owner.display_change_prepare_rebuild, owner.display_change_rebuild = (
            prepare,
            rebuild,
        )
    owner._ww_genes_ui_installed = True


from .pedigree_ui import install as _ww_family_gene_ui

_ww_family_gene_ui(__import__("sys").modules[__name__])
