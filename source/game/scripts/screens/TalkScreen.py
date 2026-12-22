from wilder_worlds_core import young_parenthood as _ww_young
from expansions.echoes_and_embers import spirit_presence as _ww_spirit_presence
import pygame
import re
from random import choice
from .Screens import Screens
from scripts.game_structure.audio.audio_manager import AudioManager
from scripts.game_structure.audio.sound import Sound
from scripts.cat.cats import Cat
from scripts.game_structure import image_cache
from ..ui.elements.image_button import UIImageButton
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.screens.enums import GameScreen
from scripts.events_module.dialogue.dialogue import Dialogue
from ..game_structure.game.switches import switch_get_value, Switch
from ..game_structure.game.settings import game_setting_get
from ..cat.enums import CatGroup
import pygame_gui
from scripts.game_structure import game
# pylint: disable=consider-using-dict-items
# pylint: disable=consider-using-enumerate
from scripts.lifegen_utility import assign_new_bg, get_current_camp
from scripts.events_module.text_adjust import event_text_adjust, process_text, shorten_text_to_fit
from scripts.ui.scale import ui_scale, ui_scale_dimensions
from scripts.cat.sprites.display_sprites import generate_sprite
from scripts.game_structure.screen_settings import MANAGER
from ..ui.generate_button import ButtonStyles, get_button_dict
from itertools import accumulate as _accumulate

class TalkScreen(Screens):

    def __init__(self, name=None):
        super().__init__(name)
        self.the_cat = None
        self.speaking_cat = None
        self.other_clan = None
        self.clock = pygame.time.Clock()
        self.typing_delay = 20
        self.next_frame_time = pygame.time.get_ticks() + self.typing_delay
        # STORED DIALOGUE INFO
        self.current_scene = ''
        self.current_line = ''
        self.texts = ''
        self.text_index = 0
        self.frame_index = 0
        self.text_frames = [[text[:i + 1] for i in range(len(text))] for text in self.texts]
        self._last_adjusted = None
        self.action_line = False
        self.chosen_text_key = ''
        self.chosen_text_value = {}
        self.chosen_text_object = {}
        # SCREEN ELEMENTS
        self.dialogue_box = None
        self.textbox_graphic = None
        self.speaking_cat_elements = {}
        self.other_dict = {}
        self.cat_dict = {}
        self.back_button = None
        self.choice_buttons = {}
        self.choice_display = {}
        # BOOLS
        self.created_choice_buttons = False
        self.meow = False
        # DIALOGUE CLASS (to be instantiated later, as it's done for each new dialogue)
        self.dialogue_class = None

    def display_change_save(self):
        state = super().display_change_save()
        fields = ('the_cat', 'dialogue_class', 'speaking_cat', 'other_clan', 'cat_dict', 'other_dict', 'text_type', 'chosen_text_key', 'chosen_text_value', 'chosen_text_object', 'texts', 'current_scene', 'current_line', 'text_index', 'frame_index', 'text_frames', '_last_adjusted', 'action_line', 'created_choice_buttons', 'meow', '_ww_reference_lines', '_ww_visible_links', '_ww_feelings_pair', '_ww_feelings_before')
        rail = self.dialogue_box.scroll_bar
        scroll_range = 1 - rail.visible_percentage if rail else 0
        state['talk'] = {'fields': {name: getattr(self, name, None) for name in fields}, 'choices': [(key, self.choice_destinations[key], self.choice_display['text' + key].html_text) for key in self.choice_buttons], 'body': self.dialogue_box.html_text, 'scroll': rail.start_percentage / scroll_range if scroll_range > 0 else 0, 'paw_visible': self.paw.visible}
        return state

    def display_change_prepare_rebuild(self, state):
        from integration.core_features.feelings_ui import capture_display_state
        state['ww_feelings'] = capture_display_state(self)

    def display_change_rebuild(self, state):
        from integration.core_features.feelings_ui import restore_display_state
        self.screen_switches(resume=state['talk'])
        restore_display_state(self, state.get('ww_feelings'))

    def screen_switches(self, *, resume=None):
        super().screen_switches()
        if resume is None:
            self.the_cat = Cat.all_cats.get(switch_get_value(Switch.cat))
            self.dialogue_class = Dialogue(cat=self.the_cat, you=game.clan.your_cat)
            self.speaking_cat = self.the_cat
            self.other_clan = None if _ww_spirit_presence.conversation(self.the_cat, game.clan.your_cat) else _ww_dialogue_clan_choice(game, game.clan.all_other_clans)
            self.cat_dict.clear()
            self.other_dict.clear()
            self.text_index = 0
            self.frame_index = 0
            self.speaking_cat_elements = {}
            self.created_choice_buttons = False
            self.meow = False
        else:
            for name, value in resume['fields'].items():
                setattr(self, name, value)
        self.update_camp_bg()
        self.hide_menu_buttons()
        if resume is None:
            self.text_type = ''
            text_options = self.dialogue_class.load_texts()
            self.chosen_text_key, self.chosen_text_value = self.dialogue_class.choose_dialogue(text_options, flirt=switch_get_value(Switch.talk_category) == 'flirt')
            _ww_young.resolve_flirt(game, self, switch_get_value(Switch.talk_category))
            from expansions.interwoven_fates.flirt_runtime import resolve
            resolve(game, self, switch_get_value(Switch.talk_category))
            self.chosen_text_object = {self.chosen_text_key: self.chosen_text_value}
            self.texts = self.chosen_text_value['intro']
            self.current_scene = 'intro'
            self.current_line = self.texts[0]
            self._last_adjusted = None
            self.text_frames = [[text[:i + 1] for i in range(len(text))] for text in self.texts]
            self.cat_dict = self.dialogue_class.get_cat_dict()
        self.clan_name_bg = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((115, 438), (190, 35))), pygame.transform.scale(image_cache.load_image('resources/images/clan_name_bg.png').convert_alpha(), (500, 870)), manager=MANAGER)
        self.draw_speaker_name()
        talk_box_img = image_cache.load_image('resources/images/talk_box.png').convert_alpha()
        self.talk_box = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((90, 470), (624, 151))), talk_box_img)
        self.back_button = UISurfaceImageButton(ui_scale(pygame.Rect((25, 25), (105, 30))), 'buttons.back', get_button_dict(ButtonStyles.SQUOVAL, (105, 30)), object_id='@buttonstyles_squoval', manager=MANAGER)
        self.dialogue_box = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((250, 485), (450, 126))), object_id='#text_box_30_horizleft', manager=MANAGER)
        self.textbox_graphic = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((90, 471), (163, 150))), image_cache.load_image('resources/images/textbox_graphic.png').convert_alpha())
        self.speaking_cat_elements['cat_image'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((35, 476), (200, 200))), pygame.transform.scale(generate_sprite(self.speaking_cat), (200, 200)), manager=MANAGER)
        self.paw = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((685, 590), (15, 15))), image_cache.load_image('resources/images/cursor.png').convert_alpha())
        self.paw.visible = False
        if resume is not None:
            if self.action_line:
                self.speaking_cat_elements['cat_name'].hide()
                self.speaking_cat_elements['cat_image'].hide()
            self.draw_choices(resume['choices'])
            self.render_dialogue(resume['body'])
            rail = self.dialogue_box.scroll_bar
            if rail:
                rail.set_scroll_from_start_percentage(resume['scroll'] * (1 - rail.visible_percentage))
            self.paw.visible = resume['paw_visible']

    def dialogue_frame_text(self, frame):
        return frame

    def draw_speaker_name(self):
        from html import escape
        name = str(self.speaking_cat.name)
        short_name = shorten_text_to_fit(name, 320, 40)
        widget = pygame_gui.elements.UITextBox(escape(short_name), ui_scale(pygame.Rect((115, 437), (190, 40))), object_id='#text_box_34_horizcenter_light', manager=MANAGER)
        if short_name != name:
            widget.set_tooltip(escape(name))
        self.speaking_cat_elements['cat_name'] = widget

    def render_dialogue(self, text):
        if text != self.dialogue_box.html_text:
            self.dialogue_box.set_text(text)
            paw_y = 620 if self.dialogue_box.scroll_bar else 590
            self.paw.set_relative_position(ui_scale(pygame.Rect(685, paw_y, 0, 0)).topleft)

    def adjust_text(self, text):
        """ replaces names and pronouns """
        if self.chosen_text_key == _ww_spirit_presence.KEY and text in (_ww_spirit_presence.MESSAGE, '[' + _ww_spirit_presence.MESSAGE + ']'):
            return text
        ' replaces names and pronouns '
        # Cat Dict looks like:
        # {
        #     "abbrev:0": CAT OBJECT#1
        # }
        process_text_dict = {}
        # Process text dict looks like
        # {
        #     "abbrev:0": (str(cat.name), cat.pronouns)
        # }
        for abbrev in self.cat_dict:
            abbrev_cat = self.cat_dict[abbrev]
            process_text_dict[abbrev] = (str(abbrev_cat.name), choice(abbrev_cat.pronouns))
        process_text_dict['y_c'] = (str(game.clan.your_cat.name), choice(game.clan.your_cat.pronouns))
        process_text_dict['t_c'] = (str(self.the_cat.name), choice(self.the_cat.pronouns))
        processed_text = process_text(text, process_text_dict)
        from wilder_worlds_core.player_clan import flavor_context
        clan, _, officials = flavor_context(game.clan, Cat)
        # event text adjust for clan name
        final_text = event_text_adjust(Cat, text=processed_text, clan=clan, other_clan=self.other_clan, clan_officials=officials)
        return final_text

    def exit_screen(self):
        for button in self.choice_buttons.values():
            button.kill()
        self.choice_buttons = {}
        for option in self.choice_display.values():
            option.kill()
        self.choice_display = {}
        for element in (getattr(self, 'dialogue_box', None), getattr(self, 'scroll_container', None), getattr(self, 'back_button', None), getattr(self, 'clan_name_bg', None), getattr(self, 'talk_box', None), getattr(self, 'textbox_graphic', None), getattr(self, 'paw', None)):
            if element is not None:
                element.kill()
        for element in getattr(self, 'speaking_cat_elements', {}).values():
            if element is not None:
                element.kill()
        self.speaking_cat_elements = {}

    def update_camp_bg(self):
        light_dark = 'dark' if game_setting_get('dark mode') else 'light'
        leaves = ['newleaf', 'greenleaf', 'leafbare', 'leaffall']
        camp_bg_base_dir, camp_nr = get_current_camp()
        if camp_nr is None:
            assign_new_bg('camp1')
        available_biome = ['Forest', 'Mountainous', 'Plains', 'Beach']
        biome = game.clan.biome
        if biome not in available_biome:
            biome = available_biome[0]
            game.clan.biome = biome
        biome = biome.lower()
        all_backgrounds = []
        for leaf in leaves:
            platform_dir = f'{camp_bg_base_dir}/{biome}/{leaf}_{camp_nr}_{light_dark}.png'
            all_backgrounds.append(platform_dir)
        #LG
        starclan_camp = 'resources/images/dead_camps/scbackground_sunsetclouds.png'
        df_camp = 'resources/images/dead_camps/dfbackground_eclipse.png'
        ur_camp = 'resources/images/urbg.png'
        if self.the_cat.status.group == CatGroup.STARCLAN:
            all_backgrounds = [starclan_camp, starclan_camp, starclan_camp, starclan_camp]
        elif self.the_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
            all_backgrounds = [ur_camp, ur_camp, ur_camp, ur_camp]
        elif self.the_cat.status.group == CatGroup.DARK_FOREST:
            all_backgrounds = [df_camp, df_camp, df_camp, df_camp]
        self.add_bgs({'Newleaf': pygame.transform.scale(pygame.image.load(all_backgrounds[0]).convert(), ui_scale_dimensions((800, 700))), 'Greenleaf': pygame.transform.scale(pygame.image.load(all_backgrounds[1]).convert(), ui_scale_dimensions((800, 700))), 'Leaf-bare': pygame.transform.scale(pygame.image.load(all_backgrounds[2]).convert(), ui_scale_dimensions((800, 700))), 'Leaf-fall': pygame.transform.scale(pygame.image.load(all_backgrounds[3]).convert(), ui_scale_dimensions((800, 700)))}, {'Newleaf': None, 'Greenleaf': None, 'Leaf-bare': None, 'Leaf-fall': None})
        self.set_bg(game.clan.current_season)

    def create_choice_buttons(self):
        """
        Creates choice buttons when necessary.
        If not, it ends the dialogue.
        """
        choices = self.chosen_text_value.get(f'{self.current_scene}_choices')
        self.created_choice_buttons = True
        if choices is None:
            self.dialogue_class.handle_scene_effects(self.current_scene, self.chosen_text_value, self.cat_dict)
            return
        self.draw_choices(((key, row['next_scene'], self.adjust_text(row['text'])) for key, row in choices.items()))

    def draw_choices(self, choices):
        self.choice_destinations = {}
        y_pos = 0
        for key, destination, choice_display_text in choices:
            self.choice_destinations[key] = destination
            # The clickable button
            self.choice_buttons[key] = UIImageButton(ui_scale(pygame.Rect((390, 427 + y_pos), (34, 34))), text='', object_id='#dialogue_choice_button', manager=MANAGER)
            # the background image for the text
            self.choice_display['bg' + key] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((430, 427 + y_pos), (270, 35))), pygame.transform.scale(image_cache.load_image('resources/images/option_bg.png').convert_alpha(), (270, 35)), manager=MANAGER)
            # the text
            # use adjust_text to get r_c names and pronouns
            self.choice_display['text' + key] = pygame_gui.elements.UITextBox(choice_display_text, ui_scale(pygame.Rect((435, 428 + y_pos), (270, 35))), object_id='#text_box_30_horizleft', manager=MANAGER)
            y_pos -= 40

    def refresh_current_scene(self):
        """
        Refreshes the current scene after a choice is made.
        """
        for btn in self.choice_buttons:
            self.choice_buttons[btn].kill()
        self.choice_buttons = {}
        for item in self.choice_display:
            self.choice_display[item].kill()
        self.choice_display = {}
        self.texts = self.chosen_text_value[self.current_scene]
        self.speaking_cat = self.the_cat
        self.text_index = 0
        self.frame_index = 0
        self.current_line = self.texts[self.text_index]
        self.created_choice_buttons = False

    def get_speaking_cat(self, text_string):
        """
        gets the current cat speaking for multi-character dialogue
        """
        cat = self.the_cat
        if '|' in text_string:
            fragments = text_string.split('|')
            if fragments[1] in self.cat_dict:
                cat = self.cat_dict[fragments[1]]
        return (text_string, cat)

    def handle_event(self, event):
        new_scene = False
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if event.ui_element == self.back_button:
                self.change_screen(GameScreen.PROFILE)
            for btn in self.choice_buttons:
                if event.ui_element == self.choice_buttons[btn]:
                    self.current_scene = self.choice_destinations[btn]
                    new_scene = True
        elif event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
            if event.key == pygame.K_ESCAPE:
                self.change_screen(GameScreen.PROFILE)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            rail = self.dialogue_box.scroll_bar
            if rail and rail.get_abs_rect().collidepoint(event.pos):
                return
            if self.text_frames:
                if self.frame_index == len(self.text_frames[self.text_index]) - 1:
                    if self.text_index < len(self.texts) - 1:
                        self.text_index += 1
                        self.current_line = self.texts[self.text_index]
                        self.frame_index = 0
                else:
                    self.frame_index = len(self.text_frames[self.text_index]) - 1
        if new_scene:
            self.refresh_current_scene()

    def on_use(self):
        super().on_use()
        feelings = getattr(self, '_ww_feelings', None)
        if feelings is not None and feelings.alive():
            self.clock.tick(60)
            return
        now = pygame.time.get_ticks()
        marker = (self.current_scene, self.text_index)
        if self.texts and self._last_adjusted != marker:
            self._last_adjusted = marker
            self.action_line = False
            self.texts[self.text_index], speaking_cat = self.get_speaking_cat(self.current_line)
            # text isnt adjusted for names and pronouns until the very end
            # that being. now
            self.texts[self.text_index] = self.adjust_text(self.texts[self.text_index])
            # speaking cat only gets replaced if there Is one
            if speaking_cat:
                self.speaking_cat = speaking_cat
            self.speaking_cat_elements['cat_name'].kill()
            self.draw_speaker_name()
            self.speaking_cat_elements['cat_image'].kill()
            # Redo cat_name and cat_image to account for different cats speaking.
            self.speaking_cat_elements['cat_image'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((35, 476), (200, 200))), pygame.transform.scale(generate_sprite(self.speaking_cat), (200, 200)), manager=MANAGER)
            # get rid of the |abbrev| if its there
            if '|' in self.texts[self.text_index]:
                self.texts[self.text_index] = self.texts[self.text_index].split('|')[-1]
            # action lines
            if self.texts[self.text_index] and self.texts[self.text_index][0] == '[' and (self.texts[self.text_index][-1] == ']'):
                self.action_line = True
                self.speaking_cat_elements['cat_name'].hide()
                self.speaking_cat_elements['cat_image'].hide()
            else:
                self.speaking_cat_elements['cat_name'].show()
                self.speaking_cat_elements['cat_image'].show()
            # rebuild the typing frames from the now-final text for this line
            self.text_frames = [[text[:i + 1] for i in range(len(text))] for text in self.texts]
        action_line = self.action_line
        if self.text_index < len(self.text_frames):
            if now >= self.next_frame_time and self.frame_index < len(self.text_frames[self.text_index]) - 1:
                self.frame_index += 1
                self.next_frame_time = now + self.typing_delay
                if (self.frame_index == 1 or self.frame_index % 4 == 0) and (not action_line) and game_setting_get('dialogue_typing_sound'):
                    game.audio.sound.play('dialogue_type_classic_high')
        # the end of the line
        if self.text_index == len(self.text_frames) - 1:
            if self.frame_index == len(self.text_frames[self.text_index]) - 1:
                if not self.created_choice_buttons:
                    self.create_choice_buttons()
                if not self.meow:
                    # if not action_line:
                    #     game.audio.sound.play("meow")
                    # this plays One meow sound effect at the end of dialogue
                    self.meow = True
                self.paw.visible = True
        text = ''
        # Always render the current frame
        if self.text_frames and self.text_index < len(self.text_frames):
            frames = self.text_frames[self.text_index]
            if frames:
                text = frames[min(self.frame_index, len(frames) - 1)]
        self.render_dialogue(self.dialogue_frame_text(text))
        self.clock.tick(60)
from integration.core_features.interaction_native import install_talk as _ww_context_install
_ww_context_install(TalkScreen)
from integration.core_features.dialogue_integrity import other_clan_choice as _ww_dialogue_clan_choice
from integration.core_features.dialogue_native import install_screen as _ww_core_dialogue_install
_ww_core_dialogue_install(TalkScreen, game)
from integration.core_features.dialogue_sequences import install_screen as _ww_install_connected_talk
_ww_install_connected_talk(TalkScreen)
from wilder_worlds_core.faded_dialogue import install_screen as _ww_install_faded_memory_modal
_ww_install_faded_memory_modal(TalkScreen)

from wilder_worlds_core.leadership_discussion import install_talk as _ww_install_decision_heard
_ww_install_decision_heard(TalkScreen)

from wilder_worlds_core.social_news_ui import install_talk as _ww_social_news_install
_ww_social_news_install(TalkScreen,game,Cat)

from wilder_worlds_core.camp_conversation import install_talk as _ww_camp_talk
_ww_camp_talk(TalkScreen)
