"""Preview poses, wear accessories and arrange nest keepsakes."""

from functools import wraps
from html import escape
from math import ceil

from . import feature_ui as ui


CATEGORIES = {
    "PLANT": "Plants", "PLANT2": "More plants", "WILD": "Wild finds",
    "WILD2": "More wild finds", "COLLAR": "Collars", "ALIVEINSECT": "Living insects",
    "DEADINSECT": "Insects", "SOPHISTICATED": "Decorations", "FRUIT": "Fruit",
    "FLOWERCROWN": "Flower crowns", "MISC": "Miscellaneous", "MISC2": "More miscellaneous",
    "HARNESS": "Harnesses", "SMALLANIMALS": "Small animals",
}


def accessory_slots(sprites, collars):
    slots = {}
    for group in ("PLANT", "WILD", "ALIVEINSECT", "DEADINSECT", "PLANT2", "SOPHISTICATED",
                  "FRUIT", "FLOWERCROWNS", "MISC_ACCS", "MISC2_ACCS", "HARNESS", "SMALLANIMALS", "WILD2"):
        data = getattr(sprites, group + "_DATA", {})
        for sheet in data.get("sprite_list", ()):
            if isinstance(sheet, dict):
                for item, position in sheet.items():
                    if position in ("tail", "head", "paws", "body", "collar"):
                        slots[item] = position
    slots.update(dict.fromkeys(collars, "collar"))
    return slots


def accessory_plan(worn, item, slots, scars, cat=None):
    from .cosmetic_inventory import can_wear, nursery_age

    if item in worn:
        return tuple(value for value in worn if value != item), "Take off and keep in your inventory."
    if not can_wear(nursery_age(cat), item):
        return None, "Too big to wear yet. Choose Nest to keep it by your paws."
    position = slots.get(item)
    if position == "tail" and {"NOTAIL", "HALFTAIL"}.intersection(scars):
        return None, "This cat can’t wear a tail accessory."
    if position == "paws" and "NOPAW" in scars:
        return None, "This cat can’t wear a paw accessory."
    keep = tuple(value for value in worn if not position or slots.get(value) != position)
    if keep != tuple(worn):
        return keep + (item,), f"Swap the {position} accessory. You’ll keep both items."
    return keep + (item,), "Wear this accessory."


def keepsake_icon(projected, item, icon_rect, stage="adult"):
    import pygame
    from scripts.cat.sprites.display_sprites import generate_sprite

    icon = generate_sprite(projected, life_state=stage, disable_sick_sprite=True,
                           only_accessory=True, accessory_to_render=item)
    visible = icon.get_bounding_rect()
    tile_image = pygame.Surface(icon_rect.size, pygame.SRCALPHA)
    if visible.width and visible.height:
        crop = icon.subsurface(visible)
        factor = min((icon_rect.width * 0.75) / visible.width,
                     (icon_rect.height * 0.75) / visible.height)
        size = (max(1, round(visible.width * factor)), max(1, round(visible.height * factor)))
        thumb = pygame.transform.scale(crop, size)
        tile_image.blit(thumb, thumb.get_rect(center=tile_image.get_rect().center))
    return tile_image


def tile_caption(font, text, width):
    """Wrap to two lines, leaving the full name on the tooltip."""
    first, rest = "", text.split()
    while rest and font.size((first + " " + rest[0]).strip())[0] <= width:
        first = (first + " " + rest.pop(0)).strip()
    second = " ".join(rest)
    if font.size(second)[0] > width:
        while second and font.size(second + "...")[0] > width:
            second = second[:-1]
        second = second.rstrip() + "..."
    return [font.render(line, False, "#231c12") for line in (first, second) if line]


ADULT_STAGES = ("young adult", "adult", "senior adult")


class Wardrobe:
    page_size = 16

    def __init__(self, screen, cat, game, resume=None):
        import pygame
        import pygame_gui
        from scripts.cat.pelts import Pelt
        from scripts.cat.sprites.load_sprites import sprites
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.game_structure.game import game_setting_get
        from scripts.ui.scale import ui_scale
        from . import cosmetic_inventory
        from scripts.ui.elements.save_button import UISaveButton
        from integration.core_features.age_preview import STAGES

        self.screen, self.cat, self.game = screen, cat, game
        self.stage = str(cat.age) if str(cat.age) in STAGES else "adult"
        self.stages = list(STAGES)
        self.pose = None
        self.category = "All"
        self.query = ""
        self.page = 0
        if resume:
            _, self.stage, self.pose, self.category, self.query, self.page = resume
        self.slots = accessory_slots(sprites, Pelt.collar_accessories)
        lifegen = game_setting_get("lifegen_sprite_changes")
        self.categories = Pelt.lifegen_acc_categories if lifegen else Pelt.clangen_acc_categories
        self.available = set(cosmetic_inventory.available(cat))
        self.root = ui.inset(None, (25, 65, 750, 580))
        self.back = ui.button(None, (25, 25, 108, 30), "Back")
        self.title = ui.text(None, (140, 18, 418, 42), "Wardrobe · " + escape(str(cat.name)),
                             centered=True, heading=True)
        self.access = ui.button(None, (561, 25, 214, 30), "", tooltip="Toggle full accessory access for this cat alone.")
        self.preview_panel = ui.inset(self.root, (12, 12, 294, 556))
        self.items_panel = ui.inset(self.root, (316, 12, 422, 556))
        self.stage_down = ui.button(self.preview_panel, (8, 323, 42, 32), "←")
        self.stage_up = ui.button(self.preview_panel, (244, 323, 42, 32), "→")
        self.stage_label = ui.text(self.preview_panel, (52, 323, 190, 32), "", centered=True)
        self.pose_down = ui.button(self.preview_panel, (8, 365, 42, 32), "←")
        self.pose_up = ui.button(self.preview_panel, (244, 365, 42, 32), "→")
        self.pose_label = ui.text(self.preview_panel, (52, 365, 190, 32), "", centered=True)
        self.clear = ui.button(self.preview_panel, (24, 452, 246, 34), "Remove All")

        class WardrobeSaveButton(UISaveButton):
            DIMENSIONS = (246, 34)

        # Use the game's transactional Clan save control and its existing error handling.
        self.save_button = WardrobeSaveButton((24, 494), container=self.preview_panel)
        self.save_button.unsaved_state.set_text("Save")
        self.save_button.saving_state.set_text("Saving...")
        self.save_button.saved_state.set_text("Saved")
        self.save_button.update_state()
        search_frame = ui.inset(self.items_panel, (9, 9, 188, 32))
        self.search = pygame_gui.elements.UITextEntryLine(
            ui_scale(pygame.Rect(4, 2, 180, 28)), manager=MANAGER, container=search_frame,
            placeholder_text="Search accessories", object_id="#search_entry_box",
        )
        self.search.set_text(self.query)
        self.filter = ui.button(self.items_panel, (204, 9, 208, 32), self.category,
                                tooltip="Filter accessories by category")
        self.filter_popup = None
        self.filter_options = {}
        self.arranging = False
        self.nest = ui.button(self.items_panel, (10, 470, 142, 32), "Nest",
                              tooltip="Arrange owned accessories in this cat’s nest.")
        self.nest_hint = ui.text(self.items_panel, (156, 468, 256, 38), "", small=True, centered=True)
        self.prev = ui.button(self.items_panel, (10, 510, 82, 32), "Previous")
        self.next = ui.button(self.items_panel, (330, 510, 82, 32), "Next")
        self.count = ui.text(self.items_panel, (94, 510, 228, 32), "", centered=True)
        self.grid = None
        self.preview = None
        self.reaction = None
        self.reaction_started = 0
        self.reaction_position = (136, 5)
        self.note = ui.text(self.preview_panel, (10, 279, 274, 40), "", small=True, centered=True)
        self.reset_pose = ui.button(self.preview_panel, (24, 407, 246, 34), "Reset pose",
                                    tooltip="Return to this cat’s saved pose for the displayed age.")
        self.refresh_access()
        self.draw()

    def refresh_access(self):
        from . import cosmetic_inventory
        from scripts.clan_package.settings import get_clan_setting

        enabled = cosmetic_inventory.individual_access(self.cat)
        self.access.set_text("Disable All Accessories" if enabled else "Enable All Accessories")
        tooltip = ("Catalogue access stays on for this cat even when the Clan setting is off."
                   if enabled else "Enable the full catalogue for this cat alone. Owned accessories stay in their inventory.")
        if get_clan_setting("all accessories"):
            tooltip += " Clan-wide accessory access is currently enabled."
        self.access.set_tooltip(tooltip)
        self.available = set(cosmetic_inventory.available(self.cat))

    def toggle_access(self):
        from . import cosmetic_inventory

        cosmetic_inventory.set_individual_access(self.cat, not cosmetic_inventory.individual_access(self.cat))
        self.refresh_access()
        self.page = 0
        self.draw()

    def poses(self):
        from scripts.cat.pelts import Pelt

        pelt = self.cat.pelt
        if self.stage == "newborn":
            return Pelt.newborn_poses
        if self.stage == "kitten":
            return Pelt.kitten_poses
        if self.stage == "adolescent":
            return Pelt.adolescent_long_poses if pelt.length == "long" and Pelt.adolescent_long_poses else Pelt.adolescent_short_poses
        if self.stage == "senior":
            return Pelt.senior_poses
        return Pelt.adult_long_poses if pelt.length == "long" and Pelt.adult_long_poses else Pelt.adult_short_poses

    def projected(self):
        from integration.core_features.age_preview import appearance

        age = self.cat.moons if self.stage == str(self.cat.age) else min(self.cat.moons, self.cat.age_moons[self.stage][0])
        cat = appearance(self.cat, self.cat.history, age)
        poses = self.poses()
        original = cat.pelt.cat_sprites.get(self.stage)
        if self.pose not in poses:
            self.pose = original if original in poses else poses[0]
        # Browsing stays on a copy until the player explicitly applies a pose.
        cat.pelt.cat_sprites[self.stage] = self.pose
        cat.pelt.paralyzed = False
        return cat

    def save(self):
        from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value

        pelt = self.cat.pelt
        if self.stage not in self.stages or self.pose not in self.poses():
            return
        if pelt.cat_sprites.get(self.stage) == self.pose:
            self.save_button.save_game(self.screen)
            return
        # The save stores a single sprite for all three adult ages.
        stages = ADULT_STAGES if self.stage in ADULT_STAGES else (self.stage,)
        original = pelt.cat_sprites
        pelt.cat_sprites = {**original, **dict.fromkeys(stages, self.pose)}
        pelt.rebuild_sprite = True
        switch_set_value(Switch.saved_clan, False)
        try:
            self.save_button.save_game(self.screen)
        finally:
            if not switch_get_value(Switch.saved_clan):
                pelt.cat_sprites = original
                pelt.rebuild_sprite = True
        self.draw_preview()

    def draw_preview(self):
        import pygame
        import pygame_gui
        from scripts.cat.sprites.display_sprites import generate_sprite
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        projected = self.projected()
        self.hide_reaction()
        if self.preview is not None:
            self.preview.kill()
        bounds = ui_scale(pygame.Rect(15, 15, 264, 264))
        sprite = generate_sprite(projected, life_state=self.stage, disable_sick_sprite=True)
        visible = sprite.get_bounding_rect()
        self.reaction_position = (
            15 + round(264 * visible.centerx / sprite.get_width()) - 15,
            max(5, 15 + round(264 * visible.top / sprite.get_height()) - 34),
        )
        self.preview = pygame_gui.elements.UIImage(
            bounds, pygame.transform.scale(sprite, bounds.size), manager=MANAGER, container=self.preview_panel,
        )
        self.preview.disable()
        self.stage_label.set_text(escape(self.stage.title()))
        poses = self.poses()
        self.pose_label.set_text(f"Pose {poses.index(self.pose) + 1} / {len(poses)}")
        current = self.cat.pelt.cat_sprites.get(self.stage) == self.pose
        scope = "all adult ages" if self.stage in ADULT_STAGES else self.stage
        self.note.set_text(("Saved pose" if current else "Save to keep this pose") + " · " + scope)
        if current:
            self.reset_pose.disable()
        else:
            self.reset_pose.enable()
        self.stage_down.enable() if self.stage != self.stages[0] else self.stage_down.disable()
        self.stage_up.enable() if self.stage != self.stages[-1] else self.stage_up.disable()
        for button in (self.pose_down, self.pose_up):
            button.enable() if len(poses) > 1 else button.disable()
        self.clear.enable() if self.cat.pelt.accessory else self.clear.disable()
        self.save_button.update_state()
        if not current:
            # A preview is local to Wardrobe, even when the Clan is already saved.
            self.save_button.saved_state.hide()
            self.save_button.unsaved_state.enable()

    def label(self, item):
        import i18n

        if item == "ROAD RUNNER FEATHER":
            return "Roadrunner feather"
        translated = str(i18n.t(f"cat.accessories.{item}", count=0))
        return (item.replace("_", " ").title() if translated.startswith("cat.accessories.") else translated.capitalize())

    def sorted_items(self):
        items = self.available
        if self.category == "Worn":
            items = set(self.cat.pelt.accessory)
        elif self.category != "All":
            source = next((key for key in self.categories if CATEGORIES.get(key, key.title()) == self.category), None)
            items = items.intersection(self.categories.get(source, ()))
        if self.arranging:
            from .cosmetic_inventory import nest_items

            shown = nest_items(self.cat)
            others = items.intersection(self.cat.pelt.inventory).difference(self.cat.pelt.accessory, shown)
            # Keep the display visible even when searching for a replacement.
            return list(shown) + sorted(
                (item for item in others if self.query in self.label(item).casefold()
                 or self.query in item.casefold()), key=lambda item: (self.label(item).casefold(), item))
        return sorted((item for item in items if self.query in self.label(item).casefold()
                       or self.query in str(item).casefold()), key=lambda item: (self.label(item).casefold(), item))

    def draw_items(self):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        if self.grid is not None:
            self.grid.kill()
        self.grid = ui.inset(self.items_panel, (5, 49, 412, 416))
        self.actions = {}
        from .cosmetic_inventory import nest_capacity, nest_items, nursery_age

        shown = nest_items(self.cat)
        capacity = nest_capacity(self.cat)
        full = len(shown) >= capacity
        count = f"{len(shown)}/{capacity}"
        self.nest.set_text("Done" if self.arranging else "Nest " + count)
        if self.arranging:
            hint = "Put one away to make room." if full else "Choose a keepsake."
            self.nest_hint.set_text(count + " · " + hint)
        else:
            hint = "Choose items for this cat’s nest."
            if capacity == 1:
                hint = "Your toy is in the nest." if full else "Choose Nest to set a toy aside."
            self.nest_hint.set_text(hint)
        items = self.sorted_items()
        pages = max(1, ceil(len(items) / self.page_size))
        self.page = max(0, min(self.page, pages - 1))
        self.count.set_text(f"{len(items)} accessories · {self.page + 1}/{pages}")
        self.prev.enable() if self.page else self.prev.disable()
        self.next.enable() if self.page < pages - 1 else self.next.disable()
        if not items:
            empty = "No unworn items match." if self.arranging else "No accessories match."
            ui.text(self.grid, (12, 195, 388, 40), empty, centered=True)
        projected = self.projected()
        from scripts.ui.elements.surface_image_button import UISurfaceImageButton
        from scripts.ui.scale import ui_scale_value

        worn_font = pygame.font.Font("resources/fonts/clangen.ttf", max(10, ui_scale_value(13)))
        font_height = worn_font.get_linesize()
        for index, item in enumerate(items[self.page * self.page_size:(self.page + 1) * self.page_size]):
            x, y = 5 + (index % 4) * 102, 5 + (index // 4) * 102
            worn = item in self.cat.pelt.accessory
            after, hint = accessory_plan(self.cat.pelt.accessory, item, self.slots, self.cat.pelt.scars, self.cat)
            displayed = item in shown
            if self.arranging:
                hint = "Put away" if displayed else "Place in nest"
                after = () if displayed or not full else None
                if after is None:
                    hint = "Put a keepsake away first."
            elif displayed and after is not None:
                hint += " Wearing this removes it from the nest."
            marked = worn or displayed
            bounds = ui_scale(pygame.Rect(x, y, 98, 98))
            normal = "#a5ae72" if marked else "#b0a077"
            hovered = "#bcc688" if marked else "#c5b58b"
            caption = tile_caption(worn_font, self.label(item), bounds.width - ui_scale_value(10))
            images = {}
            for state, fill in (("normal", normal), ("hovered", hovered),
                                ("selected", hovered), ("disabled", "#999075")):
                surface = pygame.Surface(bounds.size, pygame.SRCALPHA)
                surface.fill(fill)
                border = "#38582c" if marked else "#493926"
                border_width = max(1, round(bounds.width / 98 * (3 if marked else 1)))
                pygame.draw.rect(surface, border, surface.get_rect(), border_width)
                center = ui_scale_value(60 if marked else 68)
                y_text = center - font_height * len(caption) // 2
                for line in caption:
                    surface.blit(line, ((bounds.width - line.get_width()) // 2, y_text))
                    y_text += font_height
                images[state] = surface
            if marked:
                for surface in images.values():
                    width, height = surface.get_size()
                    px = max(1, round(width / 98))
                    band = pygame.Rect(3 * px, height - 19 * px, width - 6 * px, 16 * px)
                    pygame.draw.rect(surface, "#38582c", band)
                    mark = worn_font.render("Worn" if worn else "Nest", False, "#f0e5cc")
                    surface.blit(mark, mark.get_rect(center=band.center))
                    pygame.draw.lines(surface, "#344b27", False,
                                      [(width - 17 * px, 11 * px), (width - 12 * px, 16 * px),
                                       (width - 5 * px, 6 * px)], max(2, 2 * px))
            if item not in self.cat.pelt.inventory:
                hint += " Catalogue access only; this item is not owned."
            action = UISurfaceImageButton(
                bounds, "", images, manager=MANAGER, container=self.grid,
                tool_tip_text=self.label(item) + " · " + hint,
            )
            if after is None:
                action.disable()
            self.actions[action] = item
            icon_rect = ui_scale(pygame.Rect(x + 19, y + 3, 60, 42))
            stage = "adult" if nursery_age(self.cat) else self.stage
            tile_image = keepsake_icon(projected, item, icon_rect, stage)
            picture = pygame_gui.elements.UIImage(icon_rect, tile_image, manager=MANAGER, container=self.grid)
            picture.disable()
            picture.check_hover = lambda *args, **kwargs: False
            picture.process_event = lambda *args, **kwargs: False

    def draw(self):
        self.draw_preview()
        self.draw_items()

    def equip(self, item):
        from scripts.game_structure.game.switches import Switch, switch_set_value

        if item not in self.available:
            return
        if self.arranging:
            from .cosmetic_inventory import toggle_keepsake

            if toggle_keepsake(self.cat, item):
                switch_set_value(Switch.saved_clan, False)
                self.page = 0
                self.draw()
            return
        pelt = self.cat.pelt
        newly_worn = item not in pelt.accessory
        after, _ = accessory_plan(pelt.accessory, item, self.slots, pelt.scars, self.cat)
        if after is None:
            return
        from .cosmetic_inventory import set_equipped

        set_equipped(self.cat, after)
        switch_set_value(Switch.saved_clan, False)
        self.draw()
        if newly_worn:
            from .accessory_talk import preference, runtime_data

            preferences, clusters, _ = runtime_data()
            rating = preference(str(self.cat.personality.trait), item, preferences, clusters)
            if rating in ("like", "favourite", "dislike"):
                self.show_reaction(rating)

    def hide_reaction(self):
        if self.reaction is not None:
            self.reaction.kill()
            self.reaction = None

    def show_reaction(self, rating):
        import pygame
        import pygame_gui
        from scripts.game_structure.screen_settings import MANAGER
        from scripts.ui.scale import ui_scale

        self.hide_reaction()
        pixel = pygame.Surface((15, 15), pygame.SRCALPHA)
        if rating == "dislike":
            # Four rounded, outward-facing hooks make the comic anger symbol.
            hooks = (
                ((1, 5), (3, 5), (5, 3), (5, 1)),
                ((9, 1), (9, 3), (11, 5), (13, 5)),
                ((1, 9), (3, 9), (5, 11), (5, 13)),
                ((9, 13), (9, 11), (11, 9), (13, 9)),
            )
            for points in hooks:
                pygame.draw.lines(pixel, "#922a34", False, points, 3)
                pygame.draw.lines(pixel, "#e04a50", False, points, 1)
        else:
            # Rounded lobes, a clear notch, and a centred tapered point.
            rows = (
                "..###.....###..",
                ".#####...#####.",
                "#######.#######",
                "###############",
                "###############",
                ".#############.",
                ".#############.",
                "..###########..",
                "...#########...",
                "....#######....",
                ".....#####.....",
                "......###......",
                ".......#.......",
            )
            pixels = {(x, y) for y, row in enumerate(rows) for x, mark in enumerate(row) if mark == "#"}
            for x, y in pixels:
                edge = any((x + dx, y + dy) not in pixels for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                shade = "#8f2c40" if edge else "#d95067"
                if not edge and (x, y) in {(3, 2), (4, 2), (2, 3), (3, 3)}:
                    shade = "#f3a1b0"
                pixel.set_at((x, y), shade)
        bounds = ui_scale(pygame.Rect(*self.reaction_position, 30, 30))
        image = pygame.transform.scale(pixel, bounds.size)
        self.reaction = pygame_gui.elements.UIImage(bounds, image, manager=MANAGER, container=self.preview_panel)
        self.reaction.disable()
        self.reaction_started = pygame.time.get_ticks()

    def update(self):
        if self.reaction is None:
            return
        import pygame
        from scripts.ui.scale import ui_scale_offset

        elapsed = pygame.time.get_ticks() - self.reaction_started
        if elapsed >= 1100:
            self.hide_reaction()
        else:
            x, y = self.reaction_position
            self.reaction.set_relative_position(ui_scale_offset((x, max(0, y - round(15 * elapsed / 1100)))))

    def remove_all(self):
        from scripts.game_structure.game.switches import Switch, switch_set_value

        from .cosmetic_inventory import set_equipped

        set_equipped(self.cat, ())
        switch_set_value(Switch.saved_clan, False)
        self.draw()

    def open_filter(self):
        import pygame
        from scripts.ui.scale import ui_scale
        from scripts.ui.windows.window_base_class import GameWindow

        choices = ["All", "Worn", *(CATEGORIES.get(key, key.title()) for key in self.categories)]
        list_height = min(380, len(choices) * 37)
        self.filter_popup = GameWindow(ui_scale(pygame.Rect(530, 125, 232, list_height + 92)))
        ui.text(self.filter_popup, (10, 5, 212, 34), "Accessory category", centered=True)
        area = ui.scroll(self.filter_popup, (12, 42, 208, list_height), len(choices) * 37)
        self.filter_options = {
            ui.button(area, (2, index * 37, 184, 33), category, selected=category == self.category): category
            for index, category in enumerate(choices)
        }
        self.filter_close = ui.button(self.filter_popup, (46, list_height + 48, 140, 32), "Close")

    def close_filter(self):
        if self.filter_popup is not None:
            self.filter_popup.kill()
            self.filter_popup = None
            self.filter_options = {}

    def handle(self, event):
        import pygame
        import pygame_gui
        from scripts.screens.enums import GameScreen

        if self.filter_popup is not None and not self.filter_popup.alive():
            self.filter_popup = None
            self.filter_options = {}
        if self.filter_popup is not None:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.close_filter()
            elif event.type == pygame_gui.UI_BUTTON_START_PRESS:
                button = event.ui_element
                if button in self.filter_options:
                    self.category = self.filter_options[button]
                    self.filter.set_text(self.category)
                    self.page = 0
                    self.close_filter()
                    self.draw_items()
                elif button is self.filter_close:
                    self.close_filter()
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.screen.change_screen(GameScreen.PROFILE)
        elif event.type == pygame_gui.UI_TEXT_ENTRY_CHANGED and event.ui_element is self.search:
            self.query = event.text.casefold().strip()
            self.page = 0
            self.draw_items()
        elif event.type == pygame_gui.UI_BUTTON_START_PRESS:
            button = event.ui_element
            if button is self.back:
                self.screen.change_screen(GameScreen.PROFILE)
            elif button is self.save_button.unsaved_state and button.is_enabled:
                self.save()
            elif button is self.access:
                self.toggle_access()
            elif button is self.reset_pose:
                self.pose = None
                self.draw()
            elif button in (self.stage_down, self.stage_up):
                self.stage = self.stages[max(0, min(len(self.stages) - 1,
                    self.stages.index(self.stage) + (1 if button is self.stage_up else -1)))]
                self.pose = None
                self.draw()
            elif button in (self.pose_down, self.pose_up):
                poses = self.poses()
                self.pose = poses[(poses.index(self.pose) + (1 if button is self.pose_up else -1)) % len(poses)]
                self.draw()
            elif button in (self.prev, self.next):
                self.page += 1 if button is self.next else -1
                self.draw_items()
            elif button is self.nest:
                self.arranging = not self.arranging
                self.page = 0
                if self.arranging and self.category == "Worn":
                    self.category = "All"
                    self.filter.set_text(self.category)
                self.draw_items()
            elif button is self.clear:
                self.remove_all()
            elif button is self.filter:
                self.open_filter()
            elif button in self.actions and button.is_enabled:
                self.equip(self.actions[button])

    def close(self):
        self.close_filter()
        self.hide_reaction()
        self.save_button.kill()
        self.root.kill()
        self.back.kill()
        self.title.kill()
        self.access.kill()


def open_from_profile(profile, game):
    from scripts.screens import all_screens
    from scripts.screens.enums import GameScreen

    inspector = all_screens.get_screen(GameScreen.SPRITE_INSPECT)
    install_inspector(type(inspector), game)
    inspector._ww_wardrobe_request = profile.the_cat
    profile.close_current_tab()
    profile.change_screen(GameScreen.SPRITE_INSPECT)


def install_inspector(cls, game):
    """Use a distinct full-screen wardrobe view while preserving normal sprite inspection."""
    if cls.__dict__.get("_ww_wardrobe_installed"):
        return
    from scripts.screens.Screens import Screens

    enter, leave, event = cls.screen_switches, cls.exit_screen, cls.handle_event
    use = cls.on_use
    prepare, restore = cls.display_change_prepare_rebuild, cls.display_change_rebuild

    @wraps(enter)
    def screen_switches(screen, *args, **kwargs):
        cat = getattr(screen, "_ww_wardrobe_request", None)
        screen._ww_wardrobe_request = None
        if cat is None:
            return enter(screen, *args, **kwargs)
        Screens.screen_switches(screen)
        screen.hide_menu_buttons()
        screen.hide_mute_buttons()
        resume = getattr(screen, "_ww_wardrobe_resume", None)
        screen._ww_wardrobe_resume = None
        screen._ww_wardrobe = Wardrobe(screen, cat, game, resume=resume)

    @wraps(event)
    def handle_event(screen, ev):
        view = getattr(screen, "_ww_wardrobe", None)
        if view is not None:
            return view.handle(ev)
        return event(screen, ev)

    @wraps(use)
    def on_use(screen, *args, **kwargs):
        result = use(screen, *args, **kwargs)
        view = getattr(screen, "_ww_wardrobe", None)
        if view is not None:
            view.update()
        return result

    @wraps(leave)
    def exit_screen(screen, *args, **kwargs):
        view = getattr(screen, "_ww_wardrobe", None)
        if view is not None:
            view.close()
            screen._ww_wardrobe = None
            return Screens.exit_screen(screen)
        return leave(screen, *args, **kwargs)

    @wraps(prepare)
    def save_display(screen, state):
        view = getattr(screen, "_ww_wardrobe", None)
        if view is not None:
            state["ww_wardrobe"] = (view.cat, view.stage, view.pose, view.category, view.query, view.page)
            return
        return prepare(screen, state)

    @wraps(restore)
    def restore_display(screen, state):
        saved = state.get("ww_wardrobe")
        if saved is None:
            return restore(screen, state)
        screen._ww_wardrobe_request = saved[0]
        screen._ww_wardrobe_resume = saved
        screen.screen_switches()

    cls.screen_switches, cls.handle_event, cls.exit_screen = screen_switches, handle_event, exit_screen
    cls.on_use = on_use
    cls.display_change_prepare_rebuild, cls.display_change_rebuild = save_display, restore_display
    cls._ww_wardrobe_installed = True


def install_profile(cls, game):
    def wardrobe(screen, *args, **kwargs):
        open_from_profile(screen, game)

    cls.toggle_accessories_tab = wardrobe
