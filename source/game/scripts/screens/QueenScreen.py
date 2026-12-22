from scripts.game_structure import game
from integration.quarter_moon.rewards import apply as _ww_week_reward_apply, amount as _ww_week_reward_amount, scene_apply as _ww_week_scene_apply
import pygame.transform
import pygame_gui.elements
from random import choice, randint
import ujson
import re
from .Screens import Screens
from scripts.ui.theme import get_text_box_theme
from scripts.ui.scale import ui_scale
from ..events_module.text_adjust import pronoun_repl
from scripts.events_module.event_filters import get_personality_compatibility
from scripts.cat.cats import Cat
from scripts.game_structure import image_cache
from ..ui.elements.surface_image_button import UISurfaceImageButton
from ..ui.elements.sprite_button import UISpriteButton
from ..ui.generate_box import BoxStyles, get_box
from scripts.game_structure.screen_settings import MANAGER
from ..ui.generate_button import get_button_dict, ButtonStyles
from ..ui.icon import Icon
from ..game_structure.game.switches import switch_get_value, switch_set_value, Switch
from scripts.screens.enums import GameScreen
from scripts.clan_package.settings import get_clan_setting
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.localization import load_lang_resource

class QueenScreen(Screens):
    selected_cat = None
    current_page = 1
    list_frame = None
    queen_img = pygame.transform.scale(image_cache.load_image('resources/images/queenart.png').convert_alpha(), (250, 250))
    selected_details = {}
    cat_list_buttons = {}

    def __init__(self, name=None):
        super().__init__(name)
        self.fav = {}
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
        self.activity = 'mossball'
        self.queen_art = None

    def handle_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element in self.cat_list_buttons.values():
                self.selected_cat = event.ui_element.return_cat_object()
                self.update_selected_cat()
            elif event.ui_element == self.confirm_mentor and self.confirm_mentor.is_enabled:
                self.change_cat()
            elif event.ui_element == self.back_button:
                cat = self.the_cat
                if cat is not None and Cat.all_cats.get(cat.ID) is cat:
                    self.change_screen(GameScreen.PROFILE)
                else:
                    self.change_screen(GameScreen.LIST)
            elif event.ui_element == self.next_page_button:
                self.current_page += 1
                self.update_cat_list()
            elif event.ui_element == self.previous_page_button:
                self.current_page -= 1
                self.update_cat_list()
        elif event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
            self.handle_activity_key(event.key)
        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element is getattr(self.activities.current_state, 'close_button', None):
                self.activity_highlight = None
        elif event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED and event.ui_element is self.activities:
            self.activity_highlight = None
            self.activity = event.text

    def display_change_prepare_rebuild(self, state):
        state['nursery_activity'] = (self.the_cat, self.activity_group, self.activity, self.current_page, self.selected_cat, getattr(self.activities.current_state, 'options_selection_list', None) is not None, self.activity_box.html_text, self.activity_highlight)

    def display_change_rebuild(self, state):
        self.screen_switches(resume=state.get('nursery_activity'))

    def screen_switches(self, *, resume=None):
        super().screen_switches()
        self.the_cat = Cat.all_cats.get(switch_get_value(Switch.cat))
        self.activity_group = _ww_nursery_group(self.the_cat, game)
        self.current_page = 1
        list_frame = get_box(BoxStyles.ROUNDED_BOX, (330, 194))
        self.list_frame = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((75, 360), (330, 194))), list_frame, starting_height=1)
        self.queen_art = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((450, 360), (250, 250))), self.queen_img, starting_height=1)
        if resume is not None and resume[:2] != (self.the_cat, self.activity_group):
            resume = None
        self.activity = resume[2] if resume is not None else 'mossball'
        title = f"{self.the_cat.name}'s Nursery Activities" if self.the_cat is not None else 'Nursery Activities'
        self.heading = pygame_gui.elements.UITextBox(title, ui_scale(pygame.Rect((150, 25), (500, 40))), object_id=get_text_box_theme('#text_box_34_horizcenter'), manager=MANAGER)
        if self.the_cat is not None and self.the_cat.did_activity:
            self.heading2 = pygame_gui.elements.UITextBox('This queen already worked this week.', ui_scale(pygame.Rect((0, 55), (500, 80))), object_id=get_text_box_theme('#text_box_26_horizcenter'), manager=MANAGER, anchors={'centerx': 'centerx'})
        else:
            self.heading2 = pygame_gui.elements.UITextBox("Nursery activities can impact a kit's stats.\n" + "Stats may affect the kit's future role and personality.", ui_scale(pygame.Rect((0, 55), (500, 80))), object_id=get_text_box_theme('#text_box_26_horizcenter'), manager=MANAGER, anchors={'centerx': 'centerx'})
        self.mentor_frame = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((415, 113), (281, 197))), pygame.transform.scale(image_cache.load_image('resources/images/choosing_cat1_frame_ment.png').convert_alpha(), (281, 197)), manager=MANAGER)
        self.back_button = UISurfaceImageButton(ui_scale(pygame.Rect((25, 60), (105, 30))), 'buttons.back', get_button_dict(ButtonStyles.SQUOVAL, (105, 30)), object_id='@buttonstyles_squoval', manager=MANAGER)
        self.previous_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((125, 579), (34, 34))), Icon.ARROW_LEFT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=0)
        self.next_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((291, 579), (34, 34))), Icon.ARROW_RIGHT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', starting_height=0)
        self.activity_text = pygame_gui.elements.UITextBox('Choose an activity!', ui_scale(pygame.Rect((55, 110), (400, 40))), object_id=get_text_box_theme('#text_box_34_horizcenter'), manager=MANAGER)
        # CHECKMERGE redo. this screen lol
        # self.activities = UIDropDown(
        #     pygame.Rect((60, 150), (150, 35)),
        self.activities = pygame_gui.elements.UIDropDownMenu(['mossball', 'playfight', 'lecture', 'clean', 'tell story', 'scavenger hunt'], self.activity, ui_scale(pygame.Rect((100, 150), (150, 35))), manager=MANAGER)
        #     parent_text=self.activity,
        #     item_list=["mossball", "playfight", "lecture", "clean", "tell story", "scavenger hunt"],
        #     manager=MANAGER,
        #     starting_selection=["mossball"]
        # )
        self.confirm_mentor = UISurfaceImageButton(ui_scale(pygame.Rect((290, 150), (104, 34))), 'Play!', get_button_dict(ButtonStyles.SQUOVAL, (104, 34)), object_id='@buttonstyles_squoval', starting_height=0)
        self.activity_box = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((100, 180), (300, 200))), object_id=get_text_box_theme('#text_box_26'), manager=MANAGER)
        self.activity_highlight = None
        self.activity_keys = None
        if game_setting_get('keybinds'):
            self.activity_keys = pygame_gui.elements.UITextBox('Up/Down: Move. Enter: Choose. Esc: Close.', ui_scale(pygame.Rect((75, 616), (330, 36))), object_id=get_text_box_theme('#text_box_22_horizleft'), manager=MANAGER)
        self.selected_cat = None
        if resume is not None:
            _, _, _, page, kit, expanded, result, highlight = resume
            valid_kits = self.get_valid_cats()
            self.current_page = min(page, max(1, (len(valid_kits) + 14) // 15))
            if kit in valid_kits:
                self.selected_cat = kit
            if result:
                self.show_activity_result(result)
            if expanded:
                self.press_activity_arrow(self.activities.current_state.open_button)
                if highlight is not None:
                    self.highlight_activity(highlight)
        self.update_selected_cat()  # Updates the image and details of selected cat
        self.update_cat_list()

    def exit_screen(self):
        for ele in self.cat_list_buttons:
            self.cat_list_buttons[ele].kill()
        self.cat_list_buttons = {}
        for marker in self.fav:
            self.fav[marker].kill()
        self.fav = {}
        for ele in self.selected_details:
            self.selected_details[ele].kill()
        self.selected_details = {}
        self.queen_art.kill()
        del self.queen_art
        self.heading.kill()
        del self.heading
        self.heading2.kill()
        del self.heading2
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
        self.activity_box.kill()
        self.activity_text.kill()
        if self.activity_keys is not None:
            self.activity_keys.kill()
        self.activities.kill()
        self.list_frame.kill()
        del self.list_frame

    def press_activity_arrow(self, button):
        self.activities.process_event(pygame.event.Event(pygame_gui.UI_BUTTON_PRESSED, ui_element=button))
        self.activities.update(0)

    def highlight_activity(self, name):
        panel = self.activities.current_state.options_selection_list
        theme = MANAGER.get_theme()
        selected_colours = {key: theme.get_colour_or_gradient(key, ['#saved_clan']) for key in ('selected_bg', 'selected_text')}
        for row in panel.item_list:
            button = row['button_element']
            if row['text'] == name:
                if any((button.colours[key] != value for key, value in selected_colours.items())):
                    button.colours.update(selected_colours)
                    button.rebuild()
                button.select()
            else:
                button.unselect()
        self.activity_highlight = name

    def handle_activity_key(self, key):
        state = self.activities.current_state
        panel = getattr(state, 'options_selection_list', None)
        arrows = (pygame.K_UP, pygame.K_DOWN)
        confirm = key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        if not confirm and key not in (*arrows, pygame.K_ESCAPE):
            return
        if panel is None:
            if key == pygame.K_ESCAPE:
                return
            self.activity_highlight = None
            self.press_activity_arrow(state.open_button)
            panel = self.activities.current_state.options_selection_list
        elif key == pygame.K_ESCAPE or (confirm and self.activity_highlight in (None, self.activity)):
            self.press_activity_arrow(state.close_button)
            self.activity_highlight = None
            return
        elif confirm:
            row = next((row for row in panel.item_list if row['text'] == self.activity_highlight))
            panel.process_event(pygame.event.Event(pygame_gui.UI_BUTTON_PRESSED, ui_element=row['button_element']))
            return
        choices = [row['text'] for row in panel.item_list]
        index = choices.index(self.activity_highlight or self.activity)
        if key in arrows:
            index = (index + (1 if key == pygame.K_DOWN else -1)) % len(choices)
        self.highlight_activity(choices[index])

    def show_activity_result(self, text):
        self.activity_box.kill()
        self.activity_box = pygame_gui.elements.UITextBox(text, ui_scale(pygame.Rect((100, 210), (300, 170))), object_id=get_text_box_theme('#text_box_26'), manager=MANAGER)

    def nursery_group(self):
        cat = self.the_cat
        if cat is None or Cat.all_cats.get(cat.ID) is not cat:
            return None
        group = _ww_nursery_group(cat, game)
        return group if group == self.activity_group else None

    def selected_kit_is_local(self, group):
        kit = self.selected_cat
        return _ww_activity_kit(kit, group) and Cat.all_cats.get(kit.ID) is kit

    def can_play(self):
        group = self.nursery_group()
        return self.selected_kit_is_local(group) and _ww_caretaker_available(self.the_cat, group) and (not self.the_cat.did_activity)

    def change_cat(self):
        if not self.can_play():
            self.update_selected_cat()
            self.update_cat_list()
            return
        display_events = load_lang_resource('events/lifegen_events/nursery_activities.json')
        display_events = display_events[self.activity]
        success = self.get_success()
        stat_change = choice(display_events['stat_change'])
        while success and 'down' in stat_change or (not success and 'up' in stat_change):
            stat_change = choice(display_events['stat_change'])
        self.show_activity_result(self.adjust_txt(choice(display_events[stat_change])))
        if stat_change == 'courage up':
            _ww_week_reward_apply(game, self.selected_cat, 'courage', 1)
        elif stat_change == 'courage down':
            _ww_week_reward_apply(game, self.selected_cat, 'courage', -1)
        elif stat_change == 'empathy up':
            _ww_week_reward_apply(game, self.selected_cat, 'empathy', 1)
        elif stat_change == 'empathy down':
            _ww_week_reward_apply(game, self.selected_cat, 'empathy', -1)
        elif stat_change == 'compassion up':
            _ww_week_reward_apply(game, self.selected_cat, 'compassion', 1)
        elif stat_change == 'compassion down':
            _ww_week_reward_apply(game, self.selected_cat, 'compassion', -1)
        elif stat_change == 'intelligence up':
            _ww_week_reward_apply(game, self.selected_cat, 'intelligence', 1)
        elif stat_change == 'intelligence down':
            _ww_week_reward_apply(game, self.selected_cat, 'intelligence', -1)
        self.the_cat.did_activity = True
        switch_set_value(Switch.saved_clan, False)
        self.update_selected_cat()

    def get_success(self):
        queen = self.the_cat
        kit = self.selected_cat
        #influences on success chances: exp, relationship, skill
        chance = 50
        if queen.experience_level == 'untrained':
            chance = 40
        elif queen.experience_level == 'trainee':
            chance = 50
        elif queen.experience_level == 'prepared':
            chance = 60
        elif queen.experience_level == 'proficient':
            chance = 70
        elif queen.experience_level == 'expert':
            chance = 80
        elif queen.experience_level == 'master':
            chance = 90
        if kit.ID in queen.relationships:
            rel1 = queen.relationships[kit.ID]
        else:
            rel1 = queen.create_one_relationship(kit)
        if queen.ID in kit.relationships:
            rel2 = kit.relationships[queen.ID]
        else:
            rel2 = kit.create_one_relationship(queen)
        compat = get_personality_compatibility(queen, kit)
        if compat is True:
            chance += 10
        elif compat is False:
            chance -= 5
        if rel1.like > 30:
            chance += 5
        if rel1.like < -10:
            chance -= 5
        if rel2.like > 30:
            chance += 5
        if rel2.like < -10:
            chance -= 5
        return randint(0, 100) < min(chance, 95)

    def adjust_txt(self, text):
        process_text_dict = {}
        process_text_dict['t_k'] = self.selected_cat
        process_text_dict['t_q'] = self.the_cat
        for abbrev in process_text_dict.keys():
            abbrev_cat = process_text_dict[abbrev]
            process_text_dict[abbrev] = (abbrev_cat, choice(abbrev_cat.pronouns))
        text = re.sub('\\{(.*?)\\}', lambda x: pronoun_repl(x, process_text_dict, False), text)
        text = text.replace('t_k', str(self.selected_cat.name))
        text = text.replace('t_q', str(self.the_cat.name))
        return text

    def update_selected_cat(self):
        """Updates the image and information on the currently selected mentor"""
        for ele in self.selected_details:
            self.selected_details[ele].kill()
        self.selected_details = {}
        if not self.selected_kit_is_local(self.nursery_group()):
            self.selected_cat = None
        if not self.can_play():
            self.confirm_mentor.disable()
        else:
            self.confirm_mentor.enable()
        if self.selected_cat:
            self.selected_details['selected_image'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((425, 150), (150, 150))), pygame.transform.scale(self.selected_cat.sprite, (150, 150)), manager=MANAGER)
            stats = f'Courage: {self.selected_cat.courage}\nCompassion: {self.selected_cat.compassion} \nIntelligence: {self.selected_cat.intelligence} \nEmpathy: {self.selected_cat.empathy}'
            self.selected_details['selected_info'] = pygame_gui.elements.UITextBox(stats, ui_scale(pygame.Rect((580, 162), (105, 125))), object_id='#text_box_22_horizcenter_vertcenter_spacing_95', manager=MANAGER)
            name = str(self.selected_cat.name)  # get name
            if 11 <= len(name):  # check name length
                short_name = str(name)[0:9]
                name = short_name + '...'
            self.selected_details['mentor_name'] = pygame_gui.elements.ui_label.UILabel(ui_scale(pygame.Rect((445, 115), (110, 30))), name, object_id='#text_box_34_horizcenter', manager=MANAGER)

    def update_cat_list(self):
        """Updates the cat sprite buttons. """
        valid_mentors = self.chunks(self.get_valid_cats(), 15)
        # If the number of pages becomes smaller than the number of our current page, set
        #   the current page to the last page
        self.current_page = max(1, min(self.current_page, len(valid_mentors)))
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
        for marker in self.fav:
            self.fav[marker].kill()
        self.fav = {}
        pos_x = 0
        pos_y = 20
        i = 0
        for cat in display_cats:
            if get_clan_setting('show fav') and cat.favourite != 0:
                self.fav[str(i)] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((100 + pos_x, 350 + pos_y), (50, 50))), pygame.transform.scale(pygame.image.load(f'resources/images/fav_marker_{cat.favourite}.png').convert_alpha(), (50, 50)))
                self.fav[str(i)].disable()
            self.cat_list_buttons['cat' + str(i)] = UISpriteButton(ui_scale(pygame.Rect((100 + pos_x, 350 + pos_y), (50, 50))), cat.sprite, cat_object=cat, manager=MANAGER)
            pos_x += 60
            if pos_x >= 262:
                pos_x = 0
                pos_y += 60
            i += 1

    def get_valid_cats(self):
        """Get a list of valid mates for the current cat"""
        group = self.nursery_group()
        # Behold! The uglest list comprehension ever created!
        return [cat for cat in Cat.all_cats_list if _ww_activity_kit(cat, group)]

    def on_use(self):
        super().on_use()

    def chunks(self, L, n):
        return [L[x:x + n] for x in range(0, len(L), n)]
from wilder_worlds_core.nursery_activities import caretaker_group as _ww_nursery_group
from wilder_worlds_core.nursery_activities import caretaker_available as _ww_caretaker_available
from wilder_worlds_core.nursery_activities import activity_kit as _ww_activity_kit
from wilder_worlds_core.nursery_progress import install as _ww_nursery_progress
_ww_nursery_progress(QueenScreen, Cat, game)
