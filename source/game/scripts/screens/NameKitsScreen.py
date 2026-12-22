from html import escape
from scripts.events_module.text_adjust import shorten_text_to_fit
import pygame.transform
import pygame_gui.elements
from .Screens import Screens
from scripts.screens.enums import GameScreen
from ..cat.enums import CatAge
from scripts.cat.cats import Cat
from scripts.game_structure import image_cache
from scripts.game_structure import game
from ..ui.elements.surface_image_button import UISurfaceImageButton
from ..ui.elements.sprite_button import UISpriteButton
from ..ui.generate_box import BoxStyles, get_box
from scripts.ui.theme import get_text_box_theme
from scripts.ui.scale import ui_scale
from scripts.game_structure.screen_settings import MANAGER
from ..ui.generate_button import get_button_dict, ButtonStyles
from ..ui.icon import Icon

class NameKitsScreen(Screens):
    selected_cat = None
    current_page = 1
    list_frame = None
    apprentice_details = {}
    selected_details = {}
    cat_list_buttons = {}

    def __init__(self, name=None):
        super().__init__(name)
        self.list_page = None
        self.next_cat = None
        self.previous_cat = None
        self.next_page_button = None
        self.previous_page_button = None
        self.current_mentor_warning = None
        self.confirm_mentor = None
        self.back_button = None
        self.mentor_icon = None
        self.app_frame = None
        self.mentor_frame = None
        self.current_mentor_text = None
        self.info = None
        self.heading = None
        self.mentor = None
        self.the_cat = None
        self.selected_details = {}

    def handle_event(self, event):
        from integration.core_features.kit_naming_ui import handle
        if handle(self, event):
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element in self.cat_list_buttons.values():
                self.selected_cat = event.ui_element.return_cat_object()
                self.update_selected_cat()
            # self.update_buttons()
            elif event.ui_element == self.confirm_mentor and self.selected_cat:
                if not self.selected_cat.dead:
                    # self.update_selected_cat()
                    self.change_cat()
                    if 'kit_name' in self.selected_details:
                        self.selected_details['kit_name'].kill()
                    name = shorten_text_to_fit(str(self.selected_cat.name), 100, 17)  # get name
                    if self.selected_cat.name.prefix != '':
                        self.selected_details['kit_name'] = pygame_gui.elements.ui_label.UILabel(ui_scale(pygame.Rect((345, 115), (110, 30))), name, object_id='#text_box_34_horizcenter', manager=MANAGER)  # check name length
                        self.selected_details['kit_name'].set_tooltip(escape(str(self.selected_cat.name)))
            # self.update_buttons()
            elif event.ui_element == self.back_button:
                for cat in self.get_valid_cats():
                    if not cat.name.prefix.strip():
                        cat.name.give_prefix(cat.pelt.eye_colour, cat.pelt.colour, game.clan.biome)
                self.change_screen(GameScreen.EVENTS)
            elif event.ui_element == self.next_page_button:
                self.current_page += 1
                self.update_cat_list()
            elif event.ui_element == self.previous_page_button:
                self.current_page -= 1
                self.update_cat_list()

    def display_change_prepare_rebuild(self, state):
        entry = self.selected_details.get('name_entry')
        ideas = getattr(self, '_ww_kit_ideas_window', None)
        idea_state = None
        if ideas is not None and ideas.alive():
            expanded = getattr(ideas.filter.current_state, 'options_selection_list', None) is not None
            idea_state = (ideas.category, expanded)
        state['newborn_naming'] = (self.the_cat, self.current_page, self.selected_cat, entry.get_text() if entry is not None else None, bool(entry is not None and entry.is_focused), idea_state)

    def display_change_rebuild(self, state):
        self.screen_switches(resume=state.get('newborn_naming'))

    def screen_switches(self, *, resume=None):
        super().screen_switches()
        self.the_cat = game.clan.your_cat
        list_frame = get_box(BoxStyles.ROUNDED_BOX, (650, 194))
        self.list_frame = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((75, 360), (650, 194))), list_frame, starting_height=1)
        self.heading = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((150, 25), (500, 40))), object_id=get_text_box_theme('#text_box_34_horizcenter'), manager=MANAGER)
        # Layout Images:
        self.mentor_frame = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((315, 113), (281, 197))), pygame.transform.scale(image_cache.load_image('resources/images/choosing_cat1_frame_ment.png').convert_alpha(), (281, 197)), manager=MANAGER)
        self.questionmarks = pygame_gui.elements.UITextBox('???', ui_scale(pygame.Rect((110, 192), (100, 25))), object_id='#text_box_30_horizcenter', manager=MANAGER)
        self.placeholder_kit = pygame_gui.elements.UILabel(ui_scale(pygame.Rect((280, 192), (35, 29))), '-kit', object_id=get_text_box_theme('#text_box_30_horizcenter'), manager=MANAGER)
        self.back_button = UISurfaceImageButton(ui_scale(pygame.Rect((25, 60), (105, 30))), 'buttons.back', get_button_dict(ButtonStyles.SQUOVAL, (105, 30)), object_id='@buttonstyles_squoval', manager=MANAGER)
        self.confirm_mentor = UISurfaceImageButton(ui_scale(pygame.Rect((92, 240), (153, 30))), "it's official!", get_button_dict(ButtonStyles.SQUOVAL, (153, 30)), object_id='@buttonstyles_squoval')
        self.confirm_mentor.disable()
        self.previous_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((315, 579), (34, 34))), Icon.ARROW_LEFT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=0)
        self.next_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((451, 579), (34, 34))), Icon.ARROW_RIGHT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=0)
        self.selected_cat = None
        self.current_page = 1
        if resume is not None and resume[0] is self.the_cat:
            _, self.current_page, selected, draft, focused, ideas = resume
            if selected in self.get_valid_cats():
                self.selected_cat = selected
        self.update_selected_cat()
        self.update_cat_list()
        from integration.core_features.kit_naming_ui import KitNameIdeas, attach
        attach(self)
        if self.selected_cat is not None:
            entry = self.selected_details['name_entry']
            if draft is not None:
                entry.set_text(draft)
            if ideas is not None:
                category, expanded = ideas
                window = KitNameIdeas(self, self.selected_cat, category=category)
                self._ww_kit_ideas_window = window
                if expanded:
                    dropdown = window.filter
                    dropdown.process_event(pygame.event.Event(pygame_gui.UI_BUTTON_PRESSED, ui_element=dropdown.current_state.open_button))
                    dropdown.update(0)
            elif focused:
                # Updates the image and details of selected cat
                MANAGER.set_focus_set(entry)

    # self.update_buttons()
    def exit_screen(self):
        from integration.core_features.kit_naming_ui import close
        close(self)
        # self.selected_details["selected_image"].kill()
        # self.selected_details["selected_info"].kill()
        for ele in self.cat_list_buttons:
            self.cat_list_buttons[ele].kill()
        self.cat_list_buttons = {}
        for ele in self.apprentice_details:
            self.apprentice_details[ele].kill()
        self.apprentice_details = {}
        for ele in self.selected_details:
            self.selected_details[ele].kill()
        self.selected_details = {}
        self.heading.kill()
        del self.heading
        self.mentor_frame.kill()
        del self.mentor_frame
        self.back_button.kill()
        del self.back_button
        self.confirm_mentor.kill()
        del self.confirm_mentor
        self.previous_page_button.kill()
        del self.previous_page_button
        self.next_page_button.kill()
        del self.next_page_button
        self.list_frame.kill()
        del self.list_frame

    def change_cat(self):
        from scripts.game_structure.game.switches import Switch, switch_set_value
        before = self.selected_cat.name.prefix
        self.selected_cat.name.prefix = self.selected_details['name_entry'].get_text().strip()
        if self.selected_cat.name.prefix != before:
            if not before and self.selected_cat.name.prefix:
                _ww_name_generation.repair_generated_suffix(self.selected_cat, game.clan.biome)
            switch_set_value(Switch.saved_clan, False)

    def update_selected_cat(self):
        """Updates the image and information on the currently selected mentor"""
        for ele in self.selected_details:
            self.selected_details[ele].kill()
        self.selected_details = {}
        if self.selected_cat:
            self.confirm_mentor.enable()
            name = shorten_text_to_fit(str(self.selected_cat.name), 100, 17)  # get name
            if self.selected_cat.name.prefix.strip() != '':
                self.selected_details['kit_name'] = pygame_gui.elements.ui_label.UILabel(ui_scale(pygame.Rect((345, 115), (110, 30))), name, object_id='#text_box_34_horizcenter', manager=MANAGER)  # check name length
                self.selected_details['kit_name'].set_tooltip(escape(str(self.selected_cat.name)))
            self.selected_details['selected_image'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((325, 150), (150, 150))), pygame.transform.scale(self.selected_cat.sprite, (150, 150)), manager=MANAGER)
            info = self.selected_cat.status.rank + '\n' + self.selected_cat.genderalign + '\n' + self.selected_cat.personality.trait + '\n'
            if self.selected_cat.moons < 1:
                info += '???'
            else:
                info += self.selected_cat.skills.skill_string(short=True)
            self.selected_details['selected_info'] = pygame_gui.elements.UITextBox(info, ui_scale(pygame.Rect((490, 162), (105, 125))), object_id='#text_box_22_horizcenter_vertcenter_spacing_95', manager=MANAGER)
            self.selected_details['name_entry'] = pygame_gui.elements.UITextEntryLine(ui_scale(pygame.Rect((90, 192), (185, 29))), manager=MANAGER, initial_text=self.selected_cat.name.prefix)
            self.selected_details['name_entry'].set_allowed_characters(list('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_- '))
            self.selected_details['name_entry'].set_text_length_limit(11)
            self.selected_details['clan'] = pygame_gui.elements.UILabel(ui_scale(pygame.Rect((280, 192), (35, 29))), '-kit', object_id='#text_box_30_horizcenter', manager=MANAGER)
        else:
            self.questionmarks.hide()
            self.placeholder_kit.hide()
        from integration.core_features.kit_naming_ui import refresh
        refresh(self)

    def update_cat_list(self):
        """Updates the cat sprite buttons. """
        valid_mentors = self.chunks(self.get_valid_cats(), 30)
        # If the number of pages becomes smaller than the number of our current page, set
        #   the current page to the last page
        self.current_page = min(self.current_page, max(1, len(valid_mentors)))
        # Handle which next buttons are clickable.
        if len(valid_mentors) <= 1:
            self.previous_page_button.disable()
            self.next_page_button.disable()
        elif self.current_page >= len(valid_mentors):
            self.previous_page_button.enable()
            self.next_page_button.disable()
        elif self.current_page == 1 and len(valid_mentors) > 1:
            self.previous_page_button.disable()
            self.next_page_button.enable()
        else:
            self.previous_page_button.enable()
            self.next_page_button.enable()
        display_cats = []
        if valid_mentors:
            display_cats = valid_mentors[self.current_page - 1]
        # Kill all the currently displayed cats.
        for ele in self.cat_list_buttons:
            self.cat_list_buttons[ele].kill()
        self.cat_list_buttons = {}
        pos_x = 0
        pos_y = 5
        i = 0
        for cat in display_cats:
            self.cat_list_buttons['cat' + str(i)] = UISpriteButton(ui_scale(pygame.Rect((100 + pos_x, 365 + pos_y), (50, 50))), cat.sprite, cat_object=cat, manager=MANAGER)
            pos_x += 60
            if pos_x >= 550:
                pos_x = 0
                pos_y += 60
            i += 1

    def get_valid_cats(self):
        player = self.the_cat
        if player is None or player.dead or player.inheritance is None:
            return []
        if not player.status.group.is_any_clan_group():
            return []
        children = set(player.inheritance.get_children())
        return [cat for cat in Cat.all_cats_list if cat.ID in children and (not cat.dead) and cat.status.alive_in_your_cat_group and (cat.age == CatAge.NEWBORN)]

    def on_use(self):
        # Due to a bug in pygame, any image with buttons over it must be blited
        # screen.blit(self.list_frame, (150 / 1600 * screen_x, 720 / 1400 * screen_y))
        super().on_use()

    def chunks(self, L, n):
        return [L[x:x + n] for x in range(0, len(L), n)]
from wilder_worlds_core import name_generation as _ww_name_generation
