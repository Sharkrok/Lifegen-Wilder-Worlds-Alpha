from typing import Optional

import i18n
import pygame.transform
import pygame_gui.elements

from scripts.cat.cats import Cat
from scripts.game_structure import image_cache, constants
from scripts.game_structure import game
from scripts.ui.elements.dropdown import UIDropDown
from scripts.ui.elements.relation_display import UIRelationDisplay
from scripts.game_structure.game.settings import game_setting_get
from scripts.ui.elements.sprite_button import UISpriteButton
from scripts.ui.elements.image_button import UIImageButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.windows.relationship_log import RelationshipLogWindow
from scripts.screens.Screens import Screens
from scripts.screens.enums import GameScreen
from scripts.ui.theme import get_text_box_theme
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.ui.scale import (
    ui_scale,
    ui_scale_dimensions,
    ui_scale_offset,
    ui_scale_blit,
)
from scripts.cat_relations.relationship import Relationship
from scripts.game_structure.screen_settings import MANAGER, screen
from scripts.ui.generate_box import get_box, BoxStyles
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.icon import Icon
from scripts.clan_package.settings import (
    get_clan_setting,
    set_clan_setting,
    switch_clan_setting,
)
from scripts.game_structure.game.switches import (
    switch_set_value,
    Switch,
    switch_get_value,
)


class RelationshipScreen(Screens):
    checkboxes = {}  # To hold the checkboxes.
    focus_cat_elements = {}
    relation_list_elements = {}
    sprite_buttons = {}
    inspect_cat_elements = {}
    previous_search_text = ""

    current_page = 1
    relationship_orders = ("Default order", "Favorites first", "Love interests", "Love + favorites")
    relationship_order = relationship_orders[0]

    inspect_cat: Optional[Cat] = None

    def __init__(self, name=None):
        super().__init__(name)
        self.all_relations = None
        self.the_cat = None
        self.previous_cat = None
        self.next_cat = None
        self.view_profile_button = None
        self.switch_focus_button = None
        self.page_number = None
        self.next_page_button = None
        self.previous_page_button = None
        self.show_empty_text = None
        self.show_you_text = None
        self.show_dead_text = None
        self.back_button = None
        self.next_cat_button = None
        self.previous_cat_button = None
        self.log_icon = None
        self._relationship_log = None

        self.search_bar_image = None
        self.details_frame_image = None
        self.toggle_frame_image = None
        self.list_frame_image = None

    def handle_event(self, event):
        window = self._relationship_log
        if window is not None and window.alive():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get("keybinds"):
                window.kill()
            return

        if (event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                and game_setting_get("keybinds") and self.log_icon.is_focused and self.log_icon.is_enabled):
            self.open_relationship_log()
            return

        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            self.mute_button_pressed(event)

            if event.ui_element in self.sprite_buttons.values():
                self.inspect_cat = event.ui_element.return_cat_object()
                self.update_inspected_relation()
            elif event.ui_element == self.back_button:
                self.return_to_focused_profile()
            elif event.ui_element == self.switch_focus_button:
                switch_set_value(Switch.cat, self.inspect_cat.ID)
                self.update_focus_cat()
            elif event.ui_element == self.view_profile_button:
                self.open_inspected_profile()
            elif event.ui_element == self.next_cat_button:
                if isinstance(Cat.fetch_cat(self.next_cat), Cat):
                    switch_set_value(Switch.cat, self.next_cat)
                    self.update_focus_cat()
                else:
                    print("invalid next cat", self.next_cat)
            elif event.ui_element == self.previous_cat_button:
                if isinstance(Cat.fetch_cat(self.previous_cat), Cat):
                    switch_set_value(Switch.cat, self.previous_cat)
                    self.update_focus_cat()
                else:
                    print("invalid previous cat", self.previous_cat)
            elif event.ui_element == self.previous_page_button:
                self.current_page -= 1
                self.update_cat_page()
            elif event.ui_element == self.next_page_button:
                self.current_page += 1
                self.update_cat_page()
            elif event.ui_element == self.log_icon:
                self.open_relationship_log()
            elif event.ui_element == self.checkboxes["show_dead"]:
                switch_clan_setting("show dead relation")
                self.update_checkboxes()
                self.apply_cat_filter()
                self.update_cat_page()
            elif event.ui_element == self.checkboxes["show_empty"]:
                switch_clan_setting("show empty relation")
                self.update_checkboxes()
                self.apply_cat_filter()
                self.update_cat_page()
            elif event.ui_element == self.checkboxes["show_you"]:
                switch_clan_setting("show only you")
                self.update_checkboxes()
                self.apply_cat_filter()
                self.update_cat_page()

        elif event.type == pygame.KEYDOWN and game_setting_get("keybinds"):
            if self.relationship_order_menu.is_open:
                self.handle_relationship_sort_key(event.key)
            elif event.key == pygame.K_ESCAPE:
                self.return_to_focused_profile()
            elif (event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                  and self.view_profile_button.is_enabled and self.view_profile_button.is_focused):
                self.open_inspected_profile()
            else:
                self.handle_relationship_sort_key(event.key)

    def return_to_focused_profile(self):
        game._ww_relationship_profile_focus = self.the_cat
        self.change_screen(GameScreen.PROFILE)

    def open_inspected_profile(self):
        self.sync_relationship_filters()
        if self.inspect_cat is not None:
            game._ww_relationship_profile_visit = (
                game.clan, self.the_cat, self.inspect_cat, self.relationship_view_state(),
            )
            switch_set_value(Switch.cat, self.inspect_cat.ID)
            self.change_screen(GameScreen.PROFILE)

    def focus_relationship_sort(self, button):
        previous = self._sort_keyboard_highlight
        if previous is not None:
            previous.unselect()
        self._sort_keyboard_highlight = button
        if button is not None:
            MANAGER.set_focus_set(button)
            button.select()

    def handle_relationship_sort_key(self, key):
        menu = self.relationship_order_menu
        parent = menu.parent_button
        accept = (pygame.K_RETURN, pygame.K_KP_ENTER)
        arrows = (pygame.K_UP, pygame.K_DOWN, pygame.K_HOME, pygame.K_END)
        if key == pygame.K_TAB:
            if self.search_bar.is_focused and not menu.is_open:
                self.focus_relationship_sort(parent)
            elif menu.is_open or parent.is_focused:
                menu.close()
                self.focus_relationship_sort(None)
                MANAGER.set_focus_set(self.search_bar)
            return
        if not menu.is_open:
            if not parent.is_focused or key not in (*accept, pygame.K_UP, pygame.K_DOWN):
                return
            menu.open()
        elif key == pygame.K_ESCAPE:
            menu.close()
            self.focus_relationship_sort(parent)
            return
        elif key not in (*arrows, *accept):
            return

        choices = [(name, button) for name, button in menu.child_button_dicts.items()
                   if button.is_enabled]
        current = next((index for index, (_, button) in enumerate(choices) if button.is_focused), None)
        if key in accept and current is not None:
            name, _ = choices[current]
            menu.disable_child(name)
            parent.set_text(name)
            menu.close()
            self.focus_relationship_sort(parent)
            self.sync_relationship_filters()
            return
        if key == pygame.K_HOME:
            index = 0
        elif key == pygame.K_END:
            index = len(choices) - 1
        else:
            step = -1 if key == pygame.K_UP else 1
            index = (current + step) % len(choices) if current is not None else (0 if step > 0 else -1)
        self.focus_relationship_sort(choices[index][1])

    def open_relationship_log(self):
        self.sync_relationship_filters()
        relationship = self.the_cat.relationships.get(getattr(self.inspect_cat, "ID", None))
        if relationship is None:
            return
        # The native window disables only controls that are currently enabled.
        self.relationship_order_menu.close()
        self.focus_relationship_sort(None)
        self._relationship_log = RelationshipLogWindow(
            relationship,
            [self.view_profile_button, self.switch_focus_button, self.search_bar,
             self.previous_page_button, self.next_page_button,
             self.next_cat_button, self.previous_cat_button, self.relationship_order_menu.parent_button,
             *(sprite.button for sprite in self.sprite_buttons.values())],
            [self.back_button, self.log_icon, *self.checkboxes.values(),
             self.show_dead_text, self.show_empty_text, self.show_you_text],
            on_close=self.restore_relationship_log_focus,
        )

    def restore_relationship_log_focus(self):
        self._relationship_log = None
        if game_setting_get("keybinds"):
            MANAGER.set_focus_set(self.log_icon)

    def display_change_save(self):
        self.sync_relationship_filters()
        state = super().display_change_save()
        entry = self.search_bar
        state["relationship_view"] = self.relationship_view_state()
        menu = self.relationship_order_menu
        highlighted = self._sort_keyboard_highlight
        if highlighted is menu.parent_button:
            state["relationship_sort_focus"] = (None,)
        elif menu.is_open and highlighted is not None:
            state["relationship_sort_focus"] = (
                next(name for name, button in menu.child_button_dicts.items() if button is highlighted),
            )
        if entry.is_focused:
            state["relationship_search_focus"] = entry.edit_position, list(entry.select_range)
        window = self._relationship_log
        if window is not None and window.alive():
            state["relationship_log"] = {}
            for pane in ("log", "opp_log"):
                rail = getattr(getattr(window, pane, None), "scroll_bar", None)
                if rail is not None and rail.visible_percentage < 1:
                    state["relationship_log"][pane] = rail.start_percentage / (1 - rail.visible_percentage)
        return state

    def relationship_view_state(self):
        return (
            self.search_bar.get_text(), self.current_page, getattr(self.inspect_cat, "ID", None),
            self.relationship_order, self.relationship_order_menu.is_open,
        )

    def display_change_rebuild(self, state):
        self.relationship_order = state["relationship_view"][3]
        self.screen_switches()
        self.restore_relationship_view(state)

    def restore_relationship_view(self, state):
        query, page, selected_id, _, menu_open = state["relationship_view"]
        self.current_page = page
        self.search_bar.set_text(query)
        self.previous_search_text = query
        self.apply_cat_filter(query)
        self.update_cat_page()
        relationship = self.the_cat.relationships.get(selected_id)
        if relationship is not None and relationship in self.filtered_cats:
            self.inspect_cat = relationship.cat_to
            self.update_inspected_relation()
            if "relationship_log" in state:
                self.open_relationship_log()
                for pane, position in state["relationship_log"].items():
                    rail = getattr(getattr(self._relationship_log, pane, None), "scroll_bar", None)
                    if rail is not None:
                        rail.set_scroll_from_start_percentage(position * (1 - rail.visible_percentage))
                return
        menu = self.relationship_order_menu
        if menu_open:
            menu.open()
        if (sort_focus := state.get("relationship_sort_focus")) is not None:
            name, = sort_focus
            self.focus_relationship_sort(menu.child_button_dicts.get(name, menu.parent_button))
        elif menu_open:
            MANAGER.set_focus_set(menu.parent_button)
        elif (focus := state.get("relationship_search_focus")) is not None:
            MANAGER.set_focus_set(self.search_bar)
            self.search_bar.edit_position, self.search_bar.select_range = focus

    def screen_switches(self):
        visit = getattr(game, "_ww_relationship_return", None)
        game._ww_relationship_return = None
        resume = None
        if visit is not None:
            clan, origin, view = visit
            if game.clan is clan and Cat.fetch_cat(switch_get_value(Switch.cat)) is origin:
                resume = view
                self.relationship_order = view[3]
        super().screen_switches()
        self.show_mute_buttons()

        self.next_cat_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((622, 25), (153, 30))),
            "buttons.next_cat",
            get_button_dict(ButtonStyles.SQUOVAL, (153, 30)),
            object_id="@buttonstyles_squoval",
            manager=MANAGER,
            sound_id="page_flip",
        )
        self.previous_cat_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((25, 25), (153, 30))),
            "buttons.previous_cat",
            get_button_dict(ButtonStyles.SQUOVAL, (153, 30)),
            object_id="@buttonstyles_squoval",
            sound_id="page_flip",
            manager=MANAGER,
        )

        back_rect = ui_scale(pygame.Rect((0, 0), (105, 30)))
        back_rect.bottomleft = ui_scale_offset((25, -25))
        self.back_button = UISurfaceImageButton(
            back_rect,
            "buttons.back",
            get_button_dict(ButtonStyles.SQUOVAL, (105, 30)),
            object_id="@buttonstyles_squoval",
            manager=MANAGER,
            anchors={"bottom": "bottom", "left": "left"},
        )

        self.search_bar = pygame_gui.elements.UITextEntryLine(
            ui_scale(pygame.Rect((610, 97), (145, 23))), object_id="#search_entry_box"
        )

        self._sort_keyboard_highlight = None
        self.relationship_order_container = pygame_gui.elements.UIAutoResizingContainer(
            ui_scale(pygame.Rect((381, 90), (147, 34))), manager=MANAGER, starting_height=3,
            resize_left=False, resize_right=False, resize_top=False,
        )
        self.relationship_order_menu = UIDropDown(
            pygame.Rect((0, 0), (147, 34)),
            self.relationship_order,
            item_list=self.relationship_orders,
            manager=MANAGER,
            container=self.relationship_order_container,
            parent_reflect_selection=True,
            starting_selection=[self.relationship_order],
        )
        menu = self.relationship_order_menu
        # Native dropdown art uses the same image for normal and selected.
        # Use its hover image for the visible keyboard highlight.
        for button in (menu.parent_button, *menu.child_buttons):
            button._selected_image = button.hovered_image
            button.rebuild()
        self.search_bar_image = pygame.transform.scale(
            image_cache.load_image(
                "resources/images/relationship_search.png"
            ).convert_alpha(),
            ui_scale_dimensions((228, 39)),
        )
        self.details_frame_image = get_box(
            BoxStyles.ROUNDED_BOX, (230, 340), sides=(True, False, True, True)
        )
        self.selected_cat_container = pygame_gui.core.UIContainer(
            ui_scale(pygame.Rect((53, 143), (220, 320))), MANAGER
        )
        self.toggle_frame_image = get_box(
            BoxStyles.ROUNDED_BOX, (220, 120), sides=(True, False, True, True)
        )

        self.list_frame_image = pygame.transform.scale(
            image_cache.load_image(
                "resources/images/relationship_list_frame.png"
            ).convert_alpha(),
            ui_scale_dimensions((502, 500)),
        )

        self.empty_list_frame_image = get_box(BoxStyles.ROUNDED_BOX, (502, 500))

        self.show_dead_text = pygame_gui.elements.UITextBox(
            "screens.relationship.show_dead_checkbox",
            ui_scale(pygame.Rect((110, 490), (145, 34))),
            object_id="#text_box_30_horizleft",
        )
        self.show_empty_text = pygame_gui.elements.UITextBox(
            "screens.relationship.show_empty_checkbox",
            ui_scale(pygame.Rect((110, 525), (145, 34))),
            object_id="#text_box_30_horizleft",
        )
        self.show_you_text = pygame_gui.elements.UITextBox(
            "Only You",
            ui_scale(pygame.Rect((110, 560), (145, 34))),
            object_id="#text_box_30_horizleft",
        )

        # Draw the checkboxes
        self.update_checkboxes()

        self.page_number = pygame_gui.elements.UITextBox(
            "",
            ui_scale(pygame.Rect((125, 617), (100, 34))),
            object_id=get_text_box_theme("#text_box_30_horizcenter"),
            anchors={"centerx": "centerx"},
        )

        rect = ui_scale(pygame.Rect((0, 0), (34, 34)))
        rect.topright = ui_scale_offset((-25, 616))
        self.previous_page_button = UISurfaceImageButton(
            rect,
            Icon.ARROW_LEFT,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            manager=MANAGER,
            anchors={"right": "right", "top": "top", "right_target": self.page_number},
        )
        del rect

        self.next_page_button = UISurfaceImageButton(
            ui_scale(pygame.Rect((25, 616), (34, 34))),
            Icon.ARROW_RIGHT,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            manager=MANAGER,
            anchors={"left_target": self.page_number},
        )

        self.switch_focus_button = UIImageButton(
            ui_scale(pygame.Rect((32, 245), (136, 30))),
            "",
            object_id="#switch_focus_button",
            container=self.selected_cat_container,
        )
        self.switch_focus_button.disable()
        self.view_profile_button = UIImageButton(
            ui_scale(pygame.Rect((32, 275), (136, 30))),
            "",
            object_id="#view_profile_button",
            container=self.selected_cat_container,
        )
        self.view_profile_button.disable()

        self.log_icon = UISurfaceImageButton(
            ui_scale(pygame.Rect((169, 258), (34, 34))),
            Icon.NOTEPAD,
            get_button_dict(ButtonStyles.ICON, (34, 34)),
            object_id="@buttonstyles_icon",
            container=self.selected_cat_container,
        )
        self.log_icon.disable()

        # Updates all info for the currently focused cat.
        self.update_focus_cat()
        if resume is not None:
            self.restore_relationship_view({"relationship_view": resume})
            from integration.core_features.modal import restore_focus
            restore_focus(self.view_profile_button if self.view_profile_button.is_enabled else self.search_bar)

    def exit_screen(self):
        if self._relationship_log is not None and self._relationship_log.alive():
            self._relationship_log.kill(restore_focus=False)
        self._relationship_log = None
        for ele in self.checkboxes:
            self.checkboxes[ele].kill()
        self.checkboxes = {}

        self.selected_cat_container.kill()

        for ele in self.focus_cat_elements:
            self.focus_cat_elements[ele].kill()
        self.focus_cat_elements = {}

        for ele in self.relation_list_elements:
            self.relation_list_elements[ele].kill()
        self.relation_list_elements = {}

        for ele in self.sprite_buttons:
            self.sprite_buttons[ele].kill()
        self.sprite_buttons = {}

        for ele in self.inspect_cat_elements:
            self.inspect_cat_elements[ele].kill()
        self.inspect_cat_elements = {}

        self.previous_cat_button.kill()
        del self.previous_cat_button
        self.next_cat_button.kill()
        del self.next_cat_button
        self.back_button.kill()
        del self.back_button
        self.relationship_order_container.kill()
        self.search_bar.kill()
        del self.search_bar
        self.show_dead_text.kill()
        del self.show_dead_text
        self.show_empty_text.kill()
        del self.show_empty_text
        self.show_you_text.kill()
        del self.show_you_text
        self.previous_page_button.kill()
        del self.previous_page_button
        self.next_page_button.kill()
        del self.next_page_button
        self.page_number.kill()
        del self.page_number
        self.switch_focus_button.kill()
        del self.switch_focus_button
        self.view_profile_button.kill()
        del self.view_profile_button
        self.log_icon.kill()
        del self.log_icon

    def update_checkboxes(self):
        # Remove all checkboxes
        for ele in self.checkboxes:
            self.checkboxes[ele].kill()
        self.checkboxes = {}
        self.checkboxes["show_dead"] = UIImageButton(
            ui_scale(pygame.Rect((78, 490), (34, 34))),
            "",
            object_id=(
                "@checked_checkbox"
                if get_clan_setting("show dead relation")
                else "@unchecked_checkbox"
            ),
        )

        self.checkboxes["show_empty"] = UIImageButton(
            ui_scale(pygame.Rect((78, 525), (34, 34))), "",
            object_id=(
                "@checked_checkbox"
                if get_clan_setting("show empty relation")
                else "@unchecked_checkbox"
            ),
        )

        # LG: only you filter
        if get_clan_setting("show only you"):
            checkbox_type = "@checked_checkbox"
        else:
            checkbox_type = "@unchecked_checkbox"

        self.checkboxes["show_you"] = UIImageButton(
            ui_scale(pygame.Rect((78, 560), (34, 34))), "", object_id=checkbox_type
        )

    def update_focus_cat(self):
        for ele in self.focus_cat_elements:
            self.focus_cat_elements[ele].kill()
        self.focus_cat_elements = {}

        self.the_cat = Cat.all_cats.get(
            switch_get_value(Switch.cat), game.clan.instructor
        )

        from wilder_worlds_core.parentage_visibility import RelationshipFamilyView
        self._ww_family_view = RelationshipFamilyView()

        self.current_page = 1
        self.inspect_cat = None

        # Keep a list of all the relations
        if constants.CONFIG["sorting"]["sort_by_rel_total"]:
            self.all_relations = sorted(
                self.the_cat.relationships.values(),
                key=lambda x: x.total_abs_relationship_value,
                reverse=True,
            )
        else:
            self.all_relations = list(self.the_cat.relationships.values()).copy()

        from wilder_worlds_core.relationship_options import visible_relations
        self.all_relations = visible_relations(self.the_cat, self.all_relations, player=game.clan.your_cat)

        self.focus_cat_elements["header"] = pygame_gui.elements.UITextBox(
            "screens.relationship.heading",
            ui_scale(pygame.Rect((75, 75), (400, -1))),
            object_id=get_text_box_theme("#text_box_34_horizleft"),
            text_kwargs={"m_c": self.the_cat},
        )
        self.focus_cat_elements["header"].disable()
        self.focus_cat_elements["details"] = pygame_gui.elements.UITextBox(
            self.the_cat.get_info_block(relationship=True),
            ui_scale(pygame.Rect((80, 105), (400, -1))),
            object_id=get_text_box_theme("#text_box_22_horizleft"),
        )
        self.focus_cat_elements["details"].disable()
        self.focus_cat_elements["image"] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((25, 75), (50, 50))), self.the_cat.sprite
        )

        (
            self.next_cat,
            self.previous_cat,
        ) = self.the_cat.determine_next_and_previous_cats()

        (
            self.next_cat_button.disable()
            if self.next_cat == 0
            else self.next_cat_button.enable()
        )
        (
            self.previous_cat_button.disable()
            if self.previous_cat == 0
            else self.previous_cat_button.enable()
        )

        self.apply_cat_filter(self.search_bar.get_text())
        self.update_inspected_relation()
        self.update_cat_page()

    def update_inspected_relation(self):
        for ele in self.inspect_cat_elements:
            self.inspect_cat_elements[ele].kill()
        self.inspect_cat_elements = {}

        if self.inspect_cat is not None:
            # NAME LENGTH
            chosen_name = shorten_text_to_fit(str(self.inspect_cat.name), 180, 18)

            self.inspect_cat_elements["name"] = pygame_gui.elements.ui_label.UILabel(
                ui_scale(pygame.Rect((0, 152), (180, 40))),
                chosen_name,
                object_id="#text_box_34_horizcenter",
                container=self.selected_cat_container,
                anchors={"centerx": "centerx"},
            )

            # Cat Image
            self.inspect_cat_elements["image"] = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect((0, 0), (150, 150))),
                pygame.transform.scale(
                    self.inspect_cat.sprite, ui_scale_dimensions((150, 150))
                ),
                container=self.selected_cat_container,
                anchors={"centerx": "centerx"},
            )

            related = False
            # Mate Heart
            mates = _ww_mates(self.the_cat)
            if self.inspect_cat.ID in mates:
                self.inspect_cat_elements["mate"] = pygame_gui.elements.UIImage(
                    ui_scale(pygame.Rect((8, 8), (22, 20))),
                    pygame.transform.scale(
                        image_cache.load_image(
                            "resources/images/heart_big.png"
                        ).convert_alpha(),
                        ui_scale_dimensions((22, 20)),
                    ),
                    container=self.selected_cat_container,
                )
            else:
                # Family Dot
                related = self._ww_family_view.query(self.the_cat, "is_related", 
                    self.inspect_cat, get_clan_setting("first cousin mates")
                )
                if related:
                    self.inspect_cat_elements["family"] = pygame_gui.elements.UIImage(
                        ui_scale(pygame.Rect((10, 8), (18, 18))),
                        pygame.transform.scale(
                            image_cache.load_image(
                                "resources/images/dot_big.png"
                            ).convert_alpha(),
                            ui_scale_dimensions((18, 18)),
                        ),
                        container=self.selected_cat_container,
                    )

            # Gender
            notes = []
            if self.inspect_cat.ID in mates:
                notes.append("Mate")
            elif related:
                notes.append("Family")
            bond = self.the_cat.relationships.get(self.inspect_cat.ID)
            if bond is not None:
                if bond.trust >= 40:
                    notes.append("Trusted")
                if bond.like >= 50:
                    notes.append("Close friend")
                elif bond.like <= -20:
                    notes.append("Strained")
            if bond is not None:
                if bond.respect >= 50:
                    notes.append("Respected")
                if bond.comfort >= 50:
                    notes.append("Feels safe")
                if bond.trust <= -20:
                    notes.append("Distrusts")
            if notes:
                self.inspect_cat_elements["name"].set_tooltip(" / ".join(notes))
            if self.inspect_cat.genderalign == "female":
                gender_icon = image_cache.load_image(
                    "resources/images/female_big.png"
                ).convert_alpha()
            elif self.inspect_cat.genderalign == "male":
                gender_icon = image_cache.load_image(
                    "resources/images/male_big.png"
                ).convert_alpha()
            elif self.inspect_cat.genderalign == "trans female":
                gender_icon = image_cache.load_image(
                    "resources/images/transfem_big.png"
                ).convert_alpha()
            elif self.inspect_cat.genderalign == "trans male":
                gender_icon = image_cache.load_image(
                    "resources/images/transmasc_big.png"
                ).convert_alpha()
            else:
                # Everyone else gets the nonbinary icon
                gender_icon = image_cache.load_image(
                    "resources/images/nonbi_big.png"
                ).convert_alpha()

            gender_rect = ui_scale(pygame.Rect((0, 0), (34, 34)))
            gender_rect.topright = ui_scale_offset((-3, 3))
            self.inspect_cat_elements["gender"] = pygame_gui.elements.UIImage(
                gender_rect,
                pygame.transform.scale(gender_icon, ui_scale_dimensions((34, 34))),
                container=self.selected_cat_container,
                anchors={"right": "right", "top": "top"},
            )
            del gender_rect

            # Column One Details:
            self.inspect_cat_elements["col1"] = pygame_gui.elements.UITextBox(
                self.inspect_cat.get_info_block(relationship=True),
                ui_scale(pygame.Rect((7, 185), (100, 70))),
                object_id="#text_box_22_horizleft_spacing_95",
                manager=MANAGER,
                container=self.selected_cat_container,
            )
            self.inspect_cat_elements["col1"].disable()
            # Column Two Details:
            col2 = []

            # Mate
            other_mates = _ww_mates(self.inspect_cat)
            if other_mates and self.the_cat.ID not in other_mates:
                col2.append(i18n.t("general.has_a_mate"))
            elif self.inspect_cat.ID in mates:
                col2.append(i18n.t("general.has_a_mate", name=self.the_cat.name))
            else:
                col2.append(i18n.t("general.mate_none"))

            # Relation info:
            if related:
                relation = ""
                if self._ww_family_view.query(self.the_cat, "is_uncle_aunt", self.inspect_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.niece"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.nephew"
                    else:
                        relation = "general.siblings_child"
                elif self._ww_family_view.query(self.inspect_cat, "is_uncle_aunt", self.the_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.aunt"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.uncle"
                    else:
                        relation = "general.parents_sibling"
                elif self._ww_family_view.query(self.inspect_cat, "is_grandparent", self.the_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.grandmother"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.grandfather"
                    else:
                        relation = "general.grandparent"
                elif self._ww_family_view.query(self.the_cat, "is_grandparent", self.inspect_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.granddaughter"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.grandson"
                    else:
                        relation = "general.grandchild"
                elif self._ww_family_view.query(self.inspect_cat, "is_parent", self.the_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.mother"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.father"
                    else:
                        relation = "general.parent"
                elif self._ww_family_view.query(self.the_cat, "is_parent", self.inspect_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.daughter"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.son"
                    else:
                        relation = "general.child"
                elif self._ww_family_view.query(self.inspect_cat, "is_sibling", 
                    self.the_cat
                ) or self._ww_family_view.query(self.the_cat, "is_sibling", self.inspect_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.sister"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.brother"
                    else:
                        relation = "general.sibling"

                    if self._ww_family_view.query(self.inspect_cat, "is_littermate", 
                        self.the_cat
                    ) or self._ww_family_view.query(self.the_cat, "is_littermate", self.inspect_cat):
                        relation = i18n.t(
                            "general.sibling_littermate", relation=i18n.t(relation)
                        )
                elif not get_clan_setting(
                    "first cousin mates"
                ) and self._ww_family_view.query(self.inspect_cat, "is_cousin", self.the_cat):
                    if self.inspect_cat.genderalign in ("female", "trans female"):
                        relation = "general.cousin_female"
                    elif self.inspect_cat.genderalign in ("male", "trans male"):
                        relation = "general.cousin_male"
                    else:
                        relation = "general.cousin_nb"
                col2.append(i18n.t("general.related_label", relation=i18n.t(relation)))

            col2_rect = ui_scale(pygame.Rect((0, 0), (110, 70)))
            col2_rect.topright = ui_scale_offset((-15, 185))

            self.inspect_cat_elements["col2"] = pygame_gui.elements.UITextBox(
                "\n".join(col2),
                col2_rect,
                object_id="#text_box_22_horizleft_spacing_95",
                manager=MANAGER,
                container=self.selected_cat_container,
                anchors={"right": "right", "top": "top"},
                text_kwargs={"m_c": self.inspect_cat},
            )
            del col2_rect
            self.inspect_cat_elements["col2"].disable()

            if self.inspect_cat.dead:
                self.view_profile_button.enable()
                self.switch_focus_button.disable()
                self.log_icon.enable()
            else:
                self.view_profile_button.enable()
                self.switch_focus_button.enable()
                self.log_icon.enable()
        else:
            self.view_profile_button.disable()
            self.switch_focus_button.disable()
            self.log_icon.disable()

    def relationship_is_family(self, cat):
        focus = self.the_cat
        return cat.ID not in focus.mate and (
            self._ww_family_view.query(cat, "is_uncle_aunt", focus)
            or self._ww_family_view.query(focus, "is_uncle_aunt", cat)
            or self._ww_family_view.query(cat, "is_grandparent", focus)
            or self._ww_family_view.query(focus, "is_grandparent", cat)
            or self._ww_family_view.query(cat, "is_parent", focus)
            or self._ww_family_view.query(focus, "is_parent", cat)
            or self._ww_family_view.query(cat, "is_sibling", focus)
            or (not get_clan_setting("first cousin mates") and self._ww_family_view.query(cat, "is_cousin", focus))
        )

    def shows_love_interest(self, cat, *, related=None):
        adult_ages = ("young adult", "adult", "senior adult", "senior")
        age, focus_age = cat.age, self.the_cat.age
        if related is None:
            related = self.relationship_is_family(cat)
        return not related and (age == focus_age or age in adult_ages and focus_age in adult_ages)

    def apply_cat_filter(self, search_text=None):
        if search_text is None:
            search_text = self.search_bar.get_text()
        # Filter for dead or empty cats
        self.filtered_cats = self.all_relations.copy()
        if not get_clan_setting("show dead relation"):
            self.filtered_cats = list(
                filter(lambda rel: not rel.cat_to.dead, self.filtered_cats)
            )

        if not get_clan_setting("show empty relation"):
            self.filtered_cats = list(
                filter(
                    lambda rel: rel.total_abs_relationship_value != 0,
                    self.filtered_cats,
                )
            )

        # LG: you filter
        if get_clan_setting("show only you"):
            self.filtered_cats = list(
                filter(lambda rel: rel.cat_to.ID == game.clan.your_cat.ID, self.filtered_cats)
            )
        # ---


        # Filter for search
        search_cats = []
        if search_text.strip() != "":
            for cat in self.filtered_cats:
                if search_text.lower() in str(cat.cat_to.name).lower():
                    search_cats.append(cat)
            self.filtered_cats = search_cats
        if self.relationship_order in ("Love interests", "Love + favorites"):
            self.filtered_cats = [rel for rel in self.filtered_cats if self.shows_love_interest(rel.cat_to)]
        if self.relationship_order in ("Favorites first", "Love + favorites"):
            self.filtered_cats.sort(key=lambda rel: rel.cat_to.favourite, reverse=True)
        if self.inspect_cat is not None and not any(
            rel.cat_to is self.inspect_cat for rel in self.filtered_cats
        ):
            self.inspect_cat = None
            self.update_inspected_relation()
        
        seen = set()
        uniq = []
        for x in self.filtered_cats:
            if x not in seen:
                uniq.append(x)
                seen.add(x)
        if len(seen) != len(uniq):
            print("duplicates: " + seen)

    def update_cat_page(self):
        for ele in self.relation_list_elements:
            self.relation_list_elements[ele].kill()
        self.relation_list_elements = {}

        for ele in self.sprite_buttons:
            self.sprite_buttons[ele].kill()
        self.sprite_buttons = {}

        all_pages = self.chunks(self.filtered_cats, 8)

        self.current_page = max(1, min(self.current_page, len(all_pages)))

        if all_pages:
            display_rel = all_pages[self.current_page - 1]
        else:
            display_rel = []

        pos_x = 290
        pos_y = 150
        i = 0
        for rel in display_rel:
            self.generate_relation_block((pos_x, pos_y), rel, i)

            i += 1
            pos_x += 122
            if pos_x > 700:
                pos_y += 242
                pos_x = 290

        if not all_pages:
            self.relation_list_elements["empty"] = pygame_gui.elements.UITextBox(
                "No cats match these filters.",
                ui_scale(pygame.Rect((295, 335), (458, 36))),
                object_id="#text_box_30_horizcenter",
            )
        self.page_number.set_text(f"{self.current_page} / {max(1, len(all_pages))}")

        # Enable and disable page buttons.
        if len(all_pages) <= 1:
            self.previous_page_button.disable()
            self.next_page_button.disable()
        elif self.current_page >= len(all_pages):
            self.previous_page_button.enable()
            self.next_page_button.disable()
        elif self.current_page == 1 and len(all_pages) > 1:
            self.previous_page_button.disable()
            self.next_page_button.enable()
        else:
            self.previous_page_button.enable()
            self.next_page_button.enable()

    def generate_relation_block(self, pos, the_relationship: "Relationship", i):
        # Generates a relation_block starting at position, from the relationship object "the_relation"
        # "position" should refer to the top left corner of the *main* relation box, not including the name.
        pos_x = pos[0]
        pos_y = pos[1]

        self.sprite_buttons["image" + str(i)] = UISpriteButton(
            ui_scale(pygame.Rect((pos_x + 22, pos_y), (50, 50))),
            the_relationship.cat_to.sprite,
            cat_object=the_relationship.cat_to,
        )

        # CHECK NAME LENGTH - SHORTEN IF NECESSARY
        name = str(the_relationship.cat_to.name)  # get name
        short_name = shorten_text_to_fit(name, 90, 13)
        self.relation_list_elements["name" + str(i)] = pygame_gui.elements.UITextBox(
            short_name,
            ui_scale(pygame.Rect((pos_x - 5, pos_y - 25), (110, 30))),
            object_id="#text_box_26_horizcenter",
        )
        self.relation_list_elements["name" + str(i)].disable()
        # Gender alignment
        if the_relationship.cat_to.genderalign == "female":
            gender_icon = image_cache.load_image(
                "resources/images/female_big.png"
            ).convert_alpha()
        elif the_relationship.cat_to.genderalign == "male":
            gender_icon = image_cache.load_image(
                "resources/images/male_big.png"
            ).convert_alpha()
        elif the_relationship.cat_to.genderalign == "trans female":
            gender_icon = image_cache.load_image(
                "resources/images/transfem_big.png"
            ).convert_alpha()
        elif the_relationship.cat_to.genderalign == "trans male":
            gender_icon = image_cache.load_image(
                "resources/images/transmasc_big.png"
            ).convert_alpha()
        else:
            # Everyone else gets the nonbinary icon
            gender_icon = image_cache.load_image(
                "resources/images/nonbi_big.png"
            ).convert_alpha()

        self.relation_list_elements["gender" + str(i)] = pygame_gui.elements.UIImage(
            ui_scale(pygame.Rect((pos_x + 80, pos_y + 5), (18, 18))),
            pygame.transform.scale(gender_icon, ui_scale_dimensions((18, 18))),
        )

        other = the_relationship.cat_to
        related = self.relationship_is_family(other)
        # MATE
        if other.ID in _ww_mates(self.the_cat):
            self.relation_list_elements[
                "mate_icon" + str(i)
            ] = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect((pos_x + 5, pos_y + 5), (11, 10))),
                image_cache.load_image(
                    "resources/images/heart_big.png"
                ).convert_alpha(),
            # FAMILY DOT
            # Only show family dot on cousins if first cousin mates are disabled.
            )
        elif related:
            self.relation_list_elements["relation_icon" + str(i)] = pygame_gui.elements.UIImage(
                ui_scale(pygame.Rect((pos_x + 5, pos_y + 5), (9, 9))),
                image_cache.load_image("resources/images/dot_big.png").convert_alpha(),
            # ------------------------------------------------------------------------------------------------------------ #
            # RELATION BARS
            # ROMANTIC LOVE
            # CHECK AGE DIFFERENCE
            )

        # If they are not both adults, or the same age, OR they are related, don't display any romantic affection,
        # even if they somehow have some. They should not be able to get any, but it never hurts to check.
        allow_romance = self.shows_love_interest(other, related=related)
        # Print, just for bug checking. Again, they should not be able to get love towards their relative.
        if the_relationship.romance and related:
            print(f"WARNING: {self.the_cat.name} has {the_relationship.romance} romantic love towards their relative, {other.name}")

        self.relation_list_elements[f"display{i}"] = UIRelationDisplay(
            position=(pos_x + 3, 0),
            relationship=the_relationship,
            romance=allow_romance,
            manager=MANAGER,
            anchors={"top_target": self.sprite_buttons["image" + str(i)]},
        )

    def on_use(self):
        super().on_use()

        # LOAD UI IMAGES
        screen.blit(self.search_bar_image, ui_scale_blit((535, 90)))
        screen.blit(
            self.details_frame_image,
            ui_scale_blit((43, 133)),
        )
        screen.blit(
            self.toggle_frame_image,
            ui_scale_blit((53, 482)),
        )
        frame = self.list_frame_image if self.filtered_cats else self.empty_list_frame_image
        screen.blit(frame, ui_scale_blit((273, 122)))

        self.sync_relationship_filters()

    def sync_relationship_filters(self):
        window = self._relationship_log
        if window is not None and window.alive():
            return
        menu = self.relationship_order_menu
        highlighted = self._sort_keyboard_highlight
        if highlighted is not None and (
            not highlighted.is_focused or not highlighted.visible or not highlighted.is_enabled
        ):
            self.focus_relationship_sort(None)
        order, = menu.selected_list
        # Only update the postions if the search text changes
        query = self.search_bar.get_text()
        order_changed = order != self.relationship_order
        if order_changed:
            self.relationship_order = order
            self.current_page = 1
        if order_changed or query != self.previous_search_text:
            self.apply_cat_filter(query)
            self.update_cat_page()
        self.previous_search_text = query

from expansions.interwoven_fates.event_visibility import known_mates as _ww_mates
