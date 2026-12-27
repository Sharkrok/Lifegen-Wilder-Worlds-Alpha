#!/usr/bin/env python3
# -*- coding: ascii -*-
from wilder_worlds_core import death_history as _ww_death_history
from wilder_worlds_core.departure_rules import permitted as _ww_departure_permitted
from wilder_worlds_core import player_crushes as _ww_player_crush
from expansions.echoes_and_embers.profile_roles import training_lines as _ww_df_training_lines
from expansions.echoes_and_embers.training import progress as _ww_df_training_progress
from wilder_worlds_core import partner_kits as _ww_partner
from wilder_worlds_core import partner_kits_ui as _ww_partner_ui
from wilder_worlds_core import young_parenthood as _ww_young
from expansions.echoes_and_embers import spirit_presence as _ww_spirit_presence
from expansions.echoes_and_embers import mentor_ui as _ww_embers_ui
from expansions.the_warriors_path import native_duty as _ww_tick_duty
from expansions.a_thousand_moons import remembrance_ui as _ww_remembrance_ui
from expansions.echoes_of_the_clans import profile_ui as _ww_gathering_profile
import integration.core_features.notes_import_ui as _ww_notes_import
import integration.core_features.notes_import_runtime as _ww_notes_runtime
from integration.core_features.family_visibility import display_parents as _ww_public_parents
from integration.quarter_moon.rewards import apply as _ww_week_reward_apply, amount as _ww_week_reward_amount, scene_apply as _ww_week_scene_apply
from integration.quarter_moon.display import age_suffix as _ww_week_age_suffix, condition_elapsed as _ww_week_elapsed, condition_caption as _ww_week_caption, permanent_details as _ww_week_permanent_details
import os
from copy import deepcopy
from html import escape
from random import choice, randint
from re import sub
import math
import i18n
import pygame
import pygame_gui
import ujson
from pygame_gui.core import ObjectID
from scripts.cat.cats import Cat, BACKSTORIES
from scripts.clan_resources.freshkill import FRESHKILL_ACTIVE
from scripts.game_structure import image_cache, game
from ..ui.elements.modified_image import UIModifiedImage
from ..ui.elements.text_box_tweaked import UITextBoxTweaked
from ..ui.elements.image_button import UIImageButton
from ..ui.elements.surface_image_button import UISurfaceImageButton
from ..ui.theme import get_text_box_theme
from ..events_module.text_adjust import process_text, event_text_adjust, adjust_list_text, pronoun_repl, shorten_text_to_fit
from ..ui.scale import ui_scale, ui_scale_dimensions, ui_scale_offset
from scripts.cat.pelts import Pelt
from .Screens import Screens
from .enums import GameScreen
from ..cat.enums import CatAge, CatRank, CatGroup, CatThought
from ..cat.sprites.load_sprites import sprites
from ..clan_package.settings import get_clan_setting
from ..events import update_afterlife_temper
from ..game_structure.game.save_load import safe_save
from ..game_structure.game.settings import game_setting_get
from ..game_structure.game.switches import switch_set_value, switch_get_value, Switch
from ..cat.pronouns import get_new_pronouns
from ..game_structure.screen_settings import MANAGER
from ..ui.windows.change_cat_name import ChangeCatNameWindow
from ..ui.windows.kill_cat import KillCat
from ..ui.windows.change_cat_toggles import CatToggleWindow
from ..housekeeping.datadir import get_save_dir
from ..ui.generate_box import get_box, BoxStyles
from ..ui.generate_button import ButtonStyles, get_button_dict
from ..ui.icon import Icon
from ..ui.windows.leave_clan import LeaveClanWindow
from scripts.cat.sprites.display_sprites import generate_sprite
from scripts.cat.skills import SkillPath
from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events
from scripts.lifegen_utility import get_cluster

# ---------------------------------------------------------------------------- #
#               assigns backstory blurbs to the backstory                      #
# ---------------------------------------------------------------------------- #
def bs_blurb_text(cat):
    if not cat.backstory:
        return event_text_adjust(Cat, i18n.t('cat.backstories.cats_outside_the_clan', status=i18n.t(f'general.{cat.status.rank}')), main_cat=cat)
    else:
        return event_text_adjust(Cat, i18n.t(f'cat.backstories.{cat.backstory}'), main_cat=cat)

# ---------------------------------------------------------------------------- #
#             change how backstory info displays on cat profiles               #
# ---------------------------------------------------------------------------- #
def backstory_text(cat):
    backstory = cat.backstory
    if backstory is None:
        return ''
    for category, values in BACKSTORIES['backstory_categories'].items():
        if backstory in values:
            return i18n.t(f'cat.backstories.{category}')
    # LG edit bc this is happening a lot
    print(backstory, 'is not in any backstory category! Report as LifeGen bug!')
    return 'prrp! lifegen bug! please report'

# raise Exception(f"No matching short backstory for {backstory}")
# ---------------------------------------------------------------------------- #
#                               Profile Screen                                 #
# ---------------------------------------------------------------------------- #
class ProfileScreen(Screens):
    # UI Images
    # LG
    # inventory
    inventory_tab = image_cache.load_image('resources/images/inventory_tab_backdrop.png').convert_alpha()
    df = image_cache.load_image('resources/images/buttons/exile_df.png').convert_alpha()
    sc = image_cache.load_image('resources/images/buttons/guide_sc.png').convert_alpha()
    ur = image_cache.load_image('resources/images/buttons/send_ur.png').convert_alpha()
    # Keep track of current tabs open. Can be used to keep tabs open when pages are switched, and
    # helps with exiting the screen
    open_tab = None

    def __init__(self, name=None):
        super().__init__(name)
        self.show_moons = None
        self.no_moons = None
        self.help_button = None
        self.open_sub_tab = None
        self.editing_notes = False
        self.user_notes = None
        self.save_text = None
        self.not_fav_tab = None
        self.fav_tab = None
        self.edit_text = None
        self.sub_tab_4 = None
        self.sub_tab_3 = None
        self.sub_tab_2 = None
        self.sub_tab_1 = None
        self.backstory_background = None
        self.history_text_box = None
        self.previous_cat = None
        self.next_cat = None
        self.cat_image = None
        self.background = None
        self.cat_info_column2 = None
        self.cat_info_column1 = None
        self.cat_thought = None
        self.cat_name = None
        self.placeholder_tab_4 = None
        self.placeholder_tab_2 = None
        self.your_tab = None
        self.backstory_tab_button = None
        self.dangerous_tab_button = None
        self.health_tab_button = None
        self._ww_health_tab_panel = None
        self.personal_tab_button = None
        self.relations_tab_button = None
        self.back_button = None
        self.previous_cat_button = None
        self.next_cat_button = None
        self.the_cat = None
        self.prevent_fading_text = None
        self.checkboxes = {}
        self.profile_elements = {}
        self.join_df_button = None
        self.exit_df_button = None
        self.accessories_tab_button = None
        self.page = 0
        self.max_pages = 1
        self.clear_accessories = None
        self.delete_accessory = None
        self.search_bar_image = None
        self.search_bar = None
        self.previous_page_button = None
        self.next_page_button = None
        self.accessory_tab_button = None
        self.previous_search_text = 'search'
        self.cat_list_buttons = None
        self.search_inventory = []
        # LG: all accs
        self.cat_inventory = []

    def affect_relationship(self, talk_type=''):
        if _ww_spirit_presence.conversation(self.the_cat, game.clan.your_cat):
            return
        if game.clan.your_cat.ID not in self.the_cat.relationships:
            self.the_cat.create_one_relationship(game.clan.your_cat)
        if self.the_cat.ID not in game.clan.your_cat.relationships:
            game.clan.your_cat.create_one_relationship(self.the_cat)
        from wilder_worlds_core.relationship_options import remember_conversation
        remember_conversation(game.clan.your_cat, self.the_cat, player=game.clan.your_cat)
        if talk_type == 'talk':
            if not self.the_cat.dead and (not game.clan.your_cat.dead) and (not game.clan.your_cat.status.is_shunned()):
                _ww_week_reward_apply(game, self.the_cat.relationships[game.clan.your_cat.ID], 'like', randint(0, 5))
                _ww_week_reward_apply(game, game.clan.your_cat.relationships[self.the_cat.ID], 'like', randint(0, 5))
        if talk_type == 'insult':
            if not self.the_cat.dead and (not game.clan.your_cat.dead) and (game.clan.your_cat.status.rank != CatRank.KITTEN):
                _ww_week_reward_apply(game, self.the_cat.relationships[game.clan.your_cat.ID], 'like', -randint(1, 5))
                _ww_week_reward_apply(game, self.the_cat.relationships[game.clan.your_cat.ID], 'comfort', -randint(1, 5))
                _ww_week_reward_apply(game, self.the_cat.relationships[game.clan.your_cat.ID], 'trust', -randint(1, 5))
                _ww_week_reward_apply(game, game.clan.your_cat.relationships[self.the_cat.ID], 'like', -randint(1, 5))
                _ww_week_reward_apply(game, game.clan.your_cat.relationships[self.the_cat.ID], 'comfort', -randint(1, 5))
                _ww_week_reward_apply(game, game.clan.your_cat.relationships[self.the_cat.ID], 'trust', -randint(1, 5))
        if talk_type == 'flirt':
            if not self.the_cat.dead and (not game.clan.your_cat.dead) and (not game.clan.your_cat.status.is_shunned()) and _ww_young.flirt_allowed(game.clan.your_cat, self.the_cat):
                _ww_week_reward_apply(game, self.the_cat.relationships[game.clan.your_cat.ID], 'romance', randint(1, 5))
                _ww_week_reward_apply(game, self.the_cat.relationships[game.clan.your_cat.ID], 'like', randint(0, 3))
                _ww_week_reward_apply(game, game.clan.your_cat.relationships[self.the_cat.ID], 'romance', randint(1, 5))
                _ww_week_reward_apply(game, game.clan.your_cat.relationships[self.the_cat.ID], 'like', randint(0, 3))

    def handle_event(self, event):
        if _ww_partner_ui.handle(self, event):
            return
        if _ww_personal_knowledge.knowledge_event(self, event, game):
            return
        from integration.core_features.name_inspiration_ui import profile_key
        if profile_key(self, event):
            return
        if _ww_spirit_presence.profile_event(self, event, game):
            return
        if _ww_remembrance_ui.handle(self, event, game):
            return
        if _ww_gathering_profile.handle(self, event, game):
            return
        if _ww_notes_import.handle(self, event):
            return
        from integration.core_features.journal_ui import profile_handle
        if profile_handle(self, event):
            return
        from integration.core_features.timeline_ui import handle
        if handle(self, event):
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            if switch_get_value(Switch.window_open):
                pass
            elif 'exile_return' in self.profile_elements and event.ui_element == self.profile_elements['exile_return']:
                game.clan.exile_return = True
                self.the_cat.return_home()
                self.change_screen(GameScreen.EVENTS)
            elif event.ui_element == self.back_button:
                self.return_from_profile()
            elif event.ui_element == self.previous_cat_button:
                if isinstance(Cat.fetch_cat(self.previous_cat), Cat) and Cat.fetch_cat(self.previous_cat).moons >= 0:
                    self.clear_profile()
                    switch_set_value(Switch.cat, self.previous_cat)
                    self.build_profile()
                    self.page = 0
                    if self.previous_page_button:
                        inventory_len = 0
                        if self.search_bar.get_text() in ['', 'search']:
                            inventory_len = len(self.cat_inventory)
                        else:
                            for ac in self.cat_inventory:
                                if self.search_bar.get_text().lower() in ac.lower():
                                    inventory_len += 1
                        self.max_pages = math.ceil(inventory_len / 18)
                        if self.page == 0 and self.max_pages == 1:
                            self.previous_page_button.disable()
                            self.next_page_button.disable()
                        elif self.page == 0:
                            self.previous_page_button.disable()
                            self.next_page_button.enable()
                        elif self.page == self.max_pages - 1:
                            self.previous_page_button.enable()
                            self.next_page_button.disable()
                        else:
                            self.previous_page_button.enable()
                            self.next_page_button.enable()
                    self.update_disabled_buttons_and_text()
                else:
                    print('invalid previous cat', self.previous_cat)
            elif event.ui_element == self.next_cat_button:
                if isinstance(Cat.fetch_cat(self.next_cat), Cat) and Cat.fetch_cat(self.next_cat).moons >= 0:
                    self.clear_profile()
                    switch_set_value(Switch.cat, self.next_cat)
                    self.build_profile()
                    self.page = 0
                    if self.previous_page_button:
                        self.previous_page_button.enable()
                        self.next_page_button.enable()
                        inventory_len = 0
                        if self.search_bar.get_text() in ['', 'search']:
                            inventory_len = len(self.cat_inventory)
                        else:
                            for ac in self.cat_inventory:
                                if self.search_bar.get_text().lower() in ac.lower():
                                    inventory_len += 1
                        self.max_pages = math.ceil(inventory_len / 18)
                        if self.page == 0 and (self.max_pages == 1 or self.max_pages == 0):
                            self.previous_page_button.disable()
                            self.next_page_button.disable()
                        elif self.page == 0:
                            self.previous_page_button.disable()
                            self.next_page_button.enable()
                        elif self.page == self.max_pages - 1:
                            self.previous_page_button.enable()
                            self.next_page_button.disable()
                        else:
                            self.previous_page_button.enable()
                            self.next_page_button.enable()
                    self.update_disabled_buttons_and_text()
                else:
                    print('invalid next cat', self.previous_cat)
            elif event.ui_element == self.inspect_button:
                self.close_current_tab()
                self.change_screen(GameScreen.SPRITE_INSPECT)
            elif self.the_cat.ID == game.clan.your_cat.ID and event.ui_element == self.profile_elements['change_cat']:
                self.change_screen(GameScreen.CHOOSE_REBORN)
            elif event.ui_element == self.relations_tab_button:
                self.toggle_relations_tab()
            elif event.ui_element == self.personal_tab_button:
                self.toggle_personal_tab()
            elif self.your_tab and event.ui_element == self.your_tab:
                self.toggle_your_tab()
            elif event.ui_element == self.health_tab_button:
                self.toggle_health_tab()
            elif event.ui_element == self.dangerous_tab_button:
                self.toggle_dangerous_tab()
            elif event.ui_element == self.backstory_tab_button:
                if self.open_sub_tab is None:
                    if not switch_get_value(Switch.favorite_sub_tab):
                        self.open_sub_tab = 'life events'
                    else:
                        self.open_sub_tab = switch_get_value(Switch.favorite_sub_tab)
                self.toggle_history_tab()
            elif event.ui_element == self.accessories_tab_button:
                self.toggle_accessories_tab()
            elif event.ui_element == self.previous_page_button:
                if self.page > 0:
                    self.page -= 1
                if self.page == 0:
                    self.previous_page_button.disable()
                    self.next_page_button.enable()
                elif self.page == self.max_pages - 1:
                    self.previous_page_button.enable()
                    self.next_page_button.disable()
                else:
                    self.previous_page_button.enable()
                    self.next_page_button.enable()
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.next_page_button:
                if self.page < self.max_pages - 1:
                    self.page += 1
                if self.page == 0 and (self.max_pages == 1 or self.max_pages == 0):
                    self.previous_page_button.disable()
                    self.next_page_button.disable()
                elif self.page == 0:
                    self.previous_page_button.disable()
                    self.next_page_button.enable()
                elif self.page == self.max_pages - 1:
                    self.previous_page_button.enable()
                    self.next_page_button.disable()
                else:
                    self.previous_page_button.enable()
                    self.next_page_button.enable()
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.delete_accessory:
                for acc in self.the_cat.pelt.accessory:
                    self.the_cat.pelt.inventory.remove(acc)
                    self.the_cat.pelt.accessory = tuple((accessory for accessory in self.the_cat.pelt.accessory if accessory != acc))
                self.close_current_tab()
                self.clear_profile()
                self.build_profile()
                self.toggle_accessories_tab()
            elif event.ui_element == self.clear_accessories:
                self.the_cat.pelt.accessory = tuple()
                self.build_inventory(event)
                self.update_disabled_buttons_and_text()
            elif 'talk' in self.profile_elements and event.ui_element == self.profile_elements['talk']:
                if self.the_cat.talked_to or not self.profile_elements['talk'].is_enabled:
                    return
                self.profile_elements['talk'].disable()
                self.the_cat.talked_to = True
                self.affect_relationship('talk')
                switch_set_value(Switch.talk_category, 'talk')
                self.change_screen(GameScreen.TALK)
            elif 'insult' in self.profile_elements and event.ui_element == self.profile_elements['insult']:
                if self.the_cat.insulted or not self.profile_elements['insult'].is_enabled:
                    return
                self.profile_elements['insult'].disable()
                self.the_cat.insulted = True
                self.affect_relationship('insult')
                switch_set_value(Switch.talk_category, 'insult')
                self.change_screen(GameScreen.TALK)
            elif 'flirt' in self.profile_elements and event.ui_element == self.profile_elements['flirt']:
                if self.the_cat.flirted or not self.profile_elements['flirt'].is_enabled:
                    return
                self.profile_elements['flirt'].disable()
                self.the_cat.flirted = True
                _ww_young.stage_flirt(game, self)
                self.affect_relationship('flirt')
                _ww_player_crush.mark(game, Cat.all_cats, self.the_cat, 'manual_flirt')
                switch_set_value(Switch.talk_category, 'flirt')
                from expansions.interwoven_fates.flirt_runtime import stage
                stage(game, self)
                self.change_screen(GameScreen.TALK)
            elif 'queen' in self.profile_elements and event.ui_element == self.profile_elements['queen']:
                group = _ww_nursery_group(self.the_cat, game)
                if event.ui_element.is_enabled and _ww_caretaker_available(self.the_cat, group):
                    self.change_screen(GameScreen.QUEEN)
            elif 'half_moon' in self.profile_elements and event.ui_element == self.profile_elements['half_moon']:
                if not self.profile_elements['half_moon'].is_enabled or not _ww_moonplace_available(Cat, game, self.the_cat):
                    return
                self.change_screen(GameScreen.MOONPLACE)
            elif 'story' in self.profile_elements and event.ui_element == self.profile_elements['story']:
                residence = _ww_story_residence(game.clan.your_cat, game.clan)
                if _ww_eligible_storyteller(self.the_cat, residence):
                    self.change_screen(GameScreen.ELDER_STORY)
            elif 'leader_ceremony' in self.profile_elements and event.ui_element == self.profile_elements['leader_ceremony']:
                self.change_screen(GameScreen.CEREMONY)
            elif event.ui_element in (self.profile_elements.get('med_den'), self.profile_elements.get('warriors_den'), self.profile_elements.get('leader_den')):
                _ww_open_profile_den(self, game, event.ui_element)
            elif event.ui_element == self.profile_elements.get('mediation'):
                group = _ww_clearing_residence(game.clan.your_cat, game.clan)
                if _ww_eligible_mediator(self.the_cat, group):
                    self.change_screen(GameScreen.MEDIATION)
            elif event.ui_element == self.profile_elements['favourite_button']:
                _ww_favorites.change(self.the_cat)
                self.clear_profile()
                self.build_profile()
            else:
                self.handle_tab_events(event)
        elif event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
            if event.key == pygame.K_LEFT:
                if isinstance(Cat.fetch_cat(self.previous_cat), Cat) and Cat.fetch_cat(self.previous_cat).moons >= 0:
                    self.clear_profile()
                    switch_set_value(Switch.cat, self.previous_cat)
                    self.build_profile()
                    self.update_disabled_buttons_and_text()
                else:
                    print('invalid previous cat', self.previous_cat)
            elif event.key == pygame.K_RIGHT:
                if isinstance(Cat.fetch_cat(self.next_cat), Cat) and Cat.fetch_cat(self.next_cat).moons >= 0:
                    self.clear_profile()
                    switch_set_value(Switch.cat, self.next_cat)
                    self.build_profile()
                    self.update_disabled_buttons_and_text()
                else:
                    print('invalid next cat', self.previous_cat)
            elif event.key == pygame.K_ESCAPE:
                self.return_from_profile()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.open_tab == 'relations' and self.see_relationships_button.is_enabled and self.see_relationships_button.is_focused:
                self.change_screen(GameScreen.RELATIONSHIP)

    def return_from_profile(self):
        self.close_current_tab()
        visit = getattr(game, '_ww_relationship_profile_visit', None)
        game._ww_relationship_profile_visit = None
        if visit is not None:
            clan, origin, target, view = visit
            if game.clan is clan and self.the_cat is target and (Cat.fetch_cat(origin.ID) is origin):
                game._ww_relationship_return = (clan, origin, view)
                switch_set_value(Switch.cat, origin.ID)
                self.change_screen(GameScreen.RELATIONSHIP)
                return
        self.change_screen(game.last_screen_forProfile)

    def handle_tab_events(self, event):
        # Relations Tab
        if _ww_spirit_presence.profile_event(self, event, game):
            return
        if _ww_embers_ui.profile_event(self, event, game):
            return
        if self.open_tab == 'relations':
            if event.ui_element == self.family_tree_button:
                self.change_screen(GameScreen.FAMILY_TREE)
            elif event.ui_element == self.see_relationships_button:
                self.change_screen(GameScreen.RELATIONSHIP)
        elif self.open_tab == 'personal':
            if event.ui_element is None or not getattr(event.ui_element, "visible", False) or not getattr(event.ui_element, "is_enabled", False):
                return
            if event.ui_element == self.choose_mate_button:
                self.change_screen(GameScreen.CHOOSE_MATE)
            elif event.ui_element == self.change_adoptive_parent_button:
                self.change_screen(GameScreen.CHOOSE_ADOPTIVE_PARENT)
            # Roles Tab
            elif event.ui_element == self.manage_roles and _ww_role_group(self.the_cat, game):
                self.change_screen(GameScreen.CHANGE_ROLE)
            elif event.ui_element == self.change_mentor_button:
                self.change_screen(GameScreen.CHOOSE_MENTOR)
            # Personal Tab
            elif event.ui_element == self.change_name_button:
                self._ww_name_window = ChangeCatNameWindow(self.the_cat)
            elif event.ui_element == self.specify_gender_button:
                self.change_screen(GameScreen.CHANGE_GENDER)
            # when button is pressed...
            elif event.ui_element == self.cis_trans_button:
                # if the cat is anything besides m/f/transm/transf then turn them back to cis
                if self.the_cat.genderalign not in ['female', 'trans female', 'male', 'trans male']:
                    self.the_cat.genderalign = self.the_cat.gender
                elif self.the_cat.gender == 'male' and self.the_cat.genderalign == 'female':
                    self.the_cat.genderalign = self.the_cat.gender
                elif self.the_cat.gender == 'female' and self.the_cat.genderalign == 'male':
                    self.the_cat.genderalign = self.the_cat.gender
                # if the cat is cis (gender & gender align are the same) then set them to trans
                # cis males -> trans female first
                elif self.the_cat.gender == 'male' and self.the_cat.genderalign == 'male':
                    self.the_cat.genderalign = 'trans female'
                # cis females -> trans male
                elif self.the_cat.gender == 'female' and self.the_cat.genderalign == 'female':
                    self.the_cat.genderalign = 'trans male'
                # if the cat is trans then set them to nonbinary
                elif self.the_cat.genderalign in ['trans female', 'trans male']:
                    self.the_cat.genderalign = 'nonbinary'
                self.the_cat.pronouns = get_new_pronouns(self.the_cat.genderalign)
                self.clear_profile()
                self.build_profile()
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.cat_toggles_button:
                CatToggleWindow(self.the_cat)
        elif self.open_tab == 'your tab':
            if event.ui_element == self.request_apprentice_button:
                if not switch_get_value(Switch.request_apprentice):
                    switch_set_value(Switch.request_apprentice, True)
                    self.request_apprentice_button.disable()
            elif event.ui_element == self.gift_accessory_button:
                self.change_screen(GameScreen.GIFT)
        elif self.open_tab == 'dangerous':
            if event.ui_element == self.kill_cat_button:
                KillCat(self.the_cat)
            elif event.ui_element == self.murder_cat_button:
                self.change_screen(GameScreen.MURDER)
            elif event.ui_element == self.exit_df_button:
                game.clan.your_cat.leave_df()
                self.exit_df_button.disable()
                self.clear_profile()
                # Dangerous Tab
                self.build_profile()
            elif event.ui_element == self.affair_button and self.affair_button.visible and self.affair_button.is_enabled:
                self.change_screen(GameScreen.AFFAIR)
            elif event.ui_element == self.exile_cat_button:
                # exiles a living cat
                if self.the_cat.status.alive_in_player_clan:
                    Cat.exile(self.the_cat)
                    self.clear_profile()
                    self.build_profile()
                    self.update_disabled_buttons_and_text()
                # if the cat is dead, moves them to the opposite afterlife
                if self.the_cat.dead:
                    if self.the_cat in (game.clan.instructor, game.clan.demon):
                        if self.the_cat.ID == game.clan.demon.ID and game.clan.followingsc:
                            game.clan.followingsc = False
                            for i in game.clan.clan_cats:
                                clan_cat = Cat.fetch_cat(i)
                                if clan_cat:
                                    clan_cat.faith -= 1
                        elif self.the_cat.ID == game.clan.instructor.ID and (not game.clan.followingsc):
                            game.clan.followingsc = True
                            for i in game.clan.clan_cats:
                                clan_cat = Cat.fetch_cat(i)
                                if clan_cat:
                                    clan_cat.faith += 1
                        # refresh the guide's thought to reflect the new allegiance
                        if self.the_cat == game.clan.instructor:
                            self.the_cat.get_new_thought(CatThought.IS_GUIDE)
                        else:
                            self.the_cat.get_new_thought(CatThought.IS_DF_GUIDE)
                    else:
                        game.updated_afterlife_cats.add(self.the_cat)
                        # DF -> UR
                        if self.the_cat.status.group == CatGroup.DARK_FOREST:
                            self.the_cat.status.add_to_group(new_group_ID=CatGroup.UNKNOWN_RESIDENCE_ID)
                        # UR -> SC
                        elif self.the_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
                            self.the_cat.status.add_to_group(new_group_ID=CatGroup.STARCLAN_ID)
                        # SC -> DF
                        else:
                            self.the_cat.status.add_to_group(new_group_ID=CatGroup.DARK_FOREST_ID)
                        self.the_cat.history.reconcile_afterlife_acceptance()
                        self.the_cat.get_new_thought(CatThought.ON_AFTERLIFE_CHANGE)
                        self.the_cat.pelt.rebuild_sprite = True
                self.clear_profile()
                self.build_profile()
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.leave_clan_button:
                _ww_allegiance_window(self.the_cat, LeaveClanWindow)
        # History Tab
        elif self.open_tab == 'history':
            if event.ui_element == self.sub_tab_1:
                if self.open_sub_tab == 'user notes':
                    self.notes_entry.kill()
                    self.display_notes.kill()
                    if self.edit_text:
                        self.edit_text.kill()
                    if self.save_text:
                        self.save_text.kill()
                    self.help_button.kill()
                self.open_sub_tab = 'life events'
                self.toggle_history_sub_tab()
            elif event.ui_element == self.sub_tab_2:
                if self.open_sub_tab == 'life events':
                    self.history_text_box.kill()
                self.open_sub_tab = 'user notes'
                self.toggle_history_sub_tab()
            elif event.ui_element == self.fav_tab:
                switch_set_value(Switch.favorite_sub_tab, None)
                self.fav_tab.hide()
                self.not_fav_tab.show()
            elif event.ui_element == self.not_fav_tab:
                switch_set_value(Switch.favorite_sub_tab, self.open_sub_tab)
                self.fav_tab.show()
                self.not_fav_tab.hide()
            elif event.ui_element == self.save_text:
                self.user_notes = sub("[^A-Za-z0-9<->/.()*'&#!?,| _+=@~:;[]{}%$^`]+", '', self.notes_entry.get_text())
                self.save_user_notes()
                self.editing_notes = False
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.edit_text:
                self.editing_notes = True
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.no_moons:
                switch_set_value(Switch.show_history_moons, True)
                self.update_disabled_buttons_and_text()
            elif event.ui_element == self.show_moons:
                switch_set_value(Switch.show_history_moons, False)
                self.update_disabled_buttons_and_text()
        # Conditions Tab
        elif self.open_tab == 'accessories':
            self.build_inventory(event)

    def screen_switches(self):
        super().screen_switches()
        self.the_cat = Cat.all_cats.get(switch_get_value(Switch.cat))
        # Set up the menu buttons, which appear on all cat profile images.
        self.next_cat_button = UISurfaceImageButton(ui_scale(pygame.Rect((622, 25), (153, 30))), 'buttons.next_cat', get_button_dict(ButtonStyles.SQUOVAL, (153, 30)), object_id='@buttonstyles_squoval', sound_id='page_flip', manager=MANAGER)
        self.previous_cat_button = UISurfaceImageButton(ui_scale(pygame.Rect((25, 25), (153, 30))), 'buttons.previous_cat', get_button_dict(ButtonStyles.SQUOVAL, (153, 30)), object_id='@buttonstyles_squoval', sound_id='page_flip', manager=MANAGER)
        self.back_button = UISurfaceImageButton(ui_scale(pygame.Rect((25, 60), (105, 30))), 'buttons.back', get_button_dict(ButtonStyles.SQUOVAL, (105, 30)), object_id='@buttonstyles_squoval', manager=MANAGER)
        self.inspect_button = UISurfaceImageButton(ui_scale(pygame.Rect((741, 60), (34, 34))), Icon.MAGNIFY, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon')
        self.relations_tab_button = UISurfaceImageButton(ui_scale(pygame.Rect((48, 420), (176, 30))), 'Relations', get_button_dict(ButtonStyles.PROFILE_LEFT, (176, 30)), object_id='@buttonstyles_profile_left', manager=MANAGER)
        self.personal_tab_button = UISurfaceImageButton(ui_scale(pygame.Rect((224, 420), (175, 30))), 'Cat Settings', get_button_dict(ButtonStyles.PROFILE_MIDDLE, (175, 30)), object_id='@buttonstyles_profile_middle', manager=MANAGER)
        self.health_tab_button = UISurfaceImageButton(ui_scale(pygame.Rect((399, 420), (176, 30))), 'Health & Faith', get_button_dict(ButtonStyles.PROFILE_MIDDLE, (176, 30)), object_id='@buttonstyles_profile_middle', manager=MANAGER)
        self.dangerous_tab_button = UISurfaceImageButton(ui_scale(pygame.Rect((575, 420), (175, 30))), 'Dangerous', get_button_dict(ButtonStyles.PROFILE_RIGHT, (175, 30)), object_id='@buttonstyles_profile_right', manager=MANAGER)
        self.build_profile()
        self.hide_mute_buttons()  # no space for mute button on this screen
        self.hide_menu_buttons()  # Menu buttons don't appear on the profile screen
        # game.clan.load_accessories()
        self.set_cat_location_bg(self.the_cat)
        if not self.open_tab:
            self.toggle_relations_tab()
        focus_cat = getattr(game, '_ww_relationship_profile_focus', None)
        game._ww_relationship_profile_focus = None
        if focus_cat is self.the_cat:
            if self.open_tab != 'relations':
                self.toggle_relations_tab()
            from integration.core_features.modal import restore_focus
            restore_focus(self.see_relationships_button)

    def clear_profile(self):

        """Clears all profile objects."""
        for ele in self.profile_elements:
            self.profile_elements[ele].kill()
        self.profile_elements = {}
        if self.user_notes:
            self.user_notes = i18n.t('screens.profile.user_notes')
        for box in self.checkboxes:
            self.checkboxes[box].kill()
        self.checkboxes = {}

    def exit_screen(self):
        _ww_partner_ui.close(self)
        _ww_personal_knowledge.close_knowledge(self)
        if switch_get_value(Switch.cur_screen) != GameScreen.PROFILE:
            game._ww_relationship_profile_visit = None
        _ww_remembrance_ui.close(self)
        _ww_gathering_profile.close(self)
        _ww_notes_import.close(self)
        from integration.core_features.timeline_ui import close
        close(self)
        self.clear_profile()
        self.back_button.kill()
        self.next_cat_button.kill()
        self.previous_cat_button.kill()
        self.relations_tab_button.kill()
        self.personal_tab_button.kill()
        self.dangerous_tab_button.kill()
        self.health_tab_button.kill()
        self.backstory_tab_button.kill()
        if self.your_tab:
            self.your_tab.kill()
        self.accessories_tab_button.kill()
        self.inspect_button.kill()
        self.close_current_tab()

    def build_profile(self):
        """Rebuild builds the cat profile. Run when you switch cats
        or for changes in the profile."""
        _ww_partner_ui.close(self)
        _ww_partner.refresh_intent(game)
        _ww_personal_knowledge.close_knowledge(self)
        _ww_remembrance_ui.close(self)
        _ww_notes_import.close(self)

        from integration.core_features.timeline_ui import close
        close(self)
        self.the_cat = Cat.all_cats.get(switch_get_value(Switch.cat))
        visit = getattr(game, '_ww_relationship_profile_visit', None)
        if visit is not None and (game.clan is not visit[0] or self.the_cat is not visit[2]):
            game._ww_relationship_profile_visit = None
        # LG: accessories
        from wilder_worlds_core import cosmetic_inventory as _ww_wardrobe_catalogue
        self.cat_inventory = _ww_wardrobe_catalogue.available(self.the_cat)
        self.the_cat.pelt.accessory = tuple(item for item in self.the_cat.pelt.accessory
                                             if item in self.cat_inventory)
            # remove invalid accs if theyre wearing them
            # but don't remove from inventory
            # this way, if lifegen accs are switched off then back on,
            # cats can keep their accessories from before they were toggled off
        # ---
        # use these attributes to create differing profiles for StarClan cats etc.
        if self.the_cat is None:
            return
        if self.the_cat is game.clan.your_cat:
            from integration.core_features.journal_ui import attach_profile
            attach_profile(self)
        # Info in string
        cat_name = str(self.the_cat.name)
        cat_name = escape(shorten_text_to_fit(cat_name, 500, 20))
        if self.the_cat.dead:
            cat_name += ' (dead)'  # A dead cat will have the (dead) sign next to their name
        # Instructor thoughts
        if self.the_cat.dead and game.clan.instructor is self.the_cat:
            self.the_cat.get_new_thought(CatThought.IS_GUIDE)
        if self.the_cat.dead and game.clan.demon is self.the_cat:
            self.the_cat.get_new_thought(CatThought.IS_DF_GUIDE)
        self.profile_elements['cat_name'] = pygame_gui.elements.UITextBox(cat_name, ui_scale(pygame.Rect((50, 280), (-1, 105))), object_id=get_text_box_theme('#text_box_40_horizcenter'), manager=MANAGER)
        name_text_size = self.profile_elements['cat_name'].get_relative_rect()
        self.profile_elements['cat_name'].kill()
        self.profile_elements['cat_name'] = pygame_gui.elements.UITextBox(cat_name, ui_scale(pygame.Rect((0, 0), (-1, 40))), manager=MANAGER, object_id=get_text_box_theme('#text_box_40_horizcenter'), anchors={'centerx': 'centerx'})
        self.profile_elements['cat_name'].set_relative_position(ui_scale_offset((0, 66)))
        # Write cat thought
        self.profile_elements['cat_thought'] = UITextBoxTweaked(_ww_spirit_presence.MESSAGE if _ww_spirit_presence.unavailable(self.the_cat) else _ww_current_thought_names(_ww_leader_privacy.thought(self.the_cat, game), Cat.all_cats), ui_scale(pygame.Rect((0, 96), (518, 49))), wrap_to_height=False, object_id=get_text_box_theme('#text_box_26_horizcenter'), manager=MANAGER, anchors={'centerx': 'centerx'})
        from wilder_worlds_core.profile_panels import build as _ww_panels
        _ww_panels(self, game, Cat, get_text_box_theme)
        from wilder_worlds_core.nest_art import profile as nest_profile
        nest_profile(self, game)
        if get_clan_setting('backgrounds'):
            # Set the cat backgrounds.
            self.profile_elements['backgrounds'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((6, 190), (240, 210))), pygame.transform.scale(sprites.get_platform(biome=game.clan.override_biome if game.clan.override_biome else game.clan.biome, season=game.clan.current_season, show_nest=self.the_cat.age == 'newborn' or self.the_cat.not_working(), group=self.the_cat.status.group), ui_scale_dimensions((240, 210))), manager=MANAGER)
            self.profile_elements['backgrounds'].disable()
        # Create cat image object
        self.profile_elements['cat_image'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((38, 164), (176, 176))), pygame.transform.scale(generate_sprite(self.the_cat), ui_scale_dimensions((176, 176))), manager=MANAGER)
        self.profile_elements['cat_image'].disable()
        den = _ww_profile_den(self.the_cat, game)
        if den == 'med_den':
            self.profile_elements['med_den'] = UISurfaceImageButton(ui_scale(pygame.Rect((51, 380), (151, 28))), 'screens.core.medicine_cat_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (151, 28)), object_id='@buttonstyles_rounded_rect', manager=MANAGER, starting_height=2)
        elif _ww_eligible_mediator(self.the_cat, _ww_clearing_residence(game.clan.your_cat, game.clan)):
            self.profile_elements['mediation'] = UISurfaceImageButton(ui_scale(pygame.Rect((85, 380), (81, 28))), 'screens.core.clearing', get_button_dict(ButtonStyles.ROUNDED_RECT, (81, 28)), object_id='@buttonstyles_rounded_rect', manager=MANAGER, starting_height=2)
        elif den == 'warriors_den':
            self.profile_elements['warriors_den'] = UISurfaceImageButton(ui_scale(pygame.Rect((65, 380), (121, 28))), 'screens.core.warriors_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (121, 28)), object_id='@buttonstyles_rounded_rect', manager=MANAGER, starting_height=2)
        elif den == 'leader_den':
            self.profile_elements['leader_den'] = UISurfaceImageButton(ui_scale(pygame.Rect((70, 380), (112, 28))), 'screens.core.leader_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (112, 28)), object_id='@buttonstyles_rounded_rect', manager=MANAGER, starting_height=2)
        favorite_button_rect = ui_scale(pygame.Rect((0, 0), (28, 28)))
        favorite_button_rect.topright = ui_scale_offset((-5, 72))
        # LG changes
        fav_star_id = _ww_favorites.star(self.the_cat.favourite)
        self.profile_elements['favourite_button'] = UIImageButton(favorite_button_rect, '', object_id=fav_star_id, manager=MANAGER, tool_tip_text=_ww_favorites.tooltip(self.the_cat.favourite), starting_height=2, anchors={'right': 'right', 'right_target': self.profile_elements['cat_name']}, sound_id='fav_cat')
        self.profile_elements['favourite_button'].rebuild()
        del favorite_button_rect
        if self.accessory_tab_button:
            if self.the_cat.moons == 0:
                self.accessory_tab_button.disable()
            else:
                self.accessory_tab_button.enable()
        # Determine where the next and previous cat buttons lead
        self.next_cat, self.previous_cat = self.the_cat.determine_next_and_previous_cats()
        # Disable and enable next and previous cat buttons as needed.
        self.update_previous_next_cat_buttons()
        if self.open_tab == 'history' and self.open_sub_tab == 'user notes':
            self.load_user_notes()
        if not game.clan.your_cat:
            print('Are you playing a normal ClanGen save? Switch to a LifeGen save or create a new cat!')
            print('Choosing random cat to play...')
            game.clan.your_cat = choice(Cat.all_cats_list)
            print('Chose ' + str(game.clan.your_cat.name))
        if self.the_cat.ID == game.clan.your_cat.ID:
            # TEST=
            # self.profile_elements["joinclan"] = UISurfaceImageButton(
            #     ui_scale(pygame.Rect((0, 35), (160, 30))),
            #     "TEST: Join the Clan",
            #     get_button_dict(ButtonStyles.SQUOVAL, (160, 30)),
            self.profile_elements['change_cat'] = UISurfaceImageButton(ui_scale(pygame.Rect((701, 60), (34, 34))), Icon.DICE, get_button_dict(ButtonStyles.ICON, (34, 34)), tool_tip_text='Switch MC', object_id='@buttonstyles_icon')
        # if switch_get_value(Switch.change_group):
        #     self.profile_elements["joinclan"].disable()
        # ---
        # TALK BUTTONS
        if self.the_cat.ID != game.clan.your_cat.ID:
            # TALK
            cant_talk = False
            cat = self.the_cat
            you = game.clan.your_cat
            # Check if the button should be enabled or not
            for cat_to in [you, cat]:
                for other_cat in [you, cat]:
                    if other_cat != cat_to:
                        cat_from = other_cat
                        break
                # validate
                if not self.validate_talk(cat_to, cat_from):
                    # break if we hit a false return
                    cant_talk = True
                    break
            self.profile_elements['talk'] = UIImageButton(ui_scale(pygame.Rect((383, 105), (34, 34))), '', object_id='#talk_button', tool_tip_text='Talk to this Cat', manager=MANAGER)
            if self.the_cat.talked_to or cant_talk is True:
                self.profile_elements['talk'].disable()
            else:
                self.profile_elements['talk'].enable()
            # INSULT
            cant_insult = False
            cat = self.the_cat
            you = game.clan.your_cat
            for cat_to in [you, cat]:
                for other_cat in [you, cat]:
                    if other_cat != cat_to:
                        cat_from = other_cat
                        break
                if not self.validate_insult(cat_to, cat_from):
                    cant_insult = True
                    break
            self.profile_elements['insult'] = UIImageButton(ui_scale(pygame.Rect((423, 105), (34, 34))), '', object_id='#insult_button', tool_tip_text='Insult this Cat', manager=MANAGER)
            if self.the_cat.insulted or cant_insult:
                self.profile_elements['insult'].disable()
            else:
                self.profile_elements['insult'].enable()
            # FLIRT
            cant_flirt = False
            cat = self.the_cat
            you = game.clan.your_cat
            for cat_to in [you, cat]:
                for other_cat in [you, cat]:
                    if other_cat != cat_to:
                        cat_from = other_cat
                        break
                if not self.validate_flirt(cat_to, cat_from):
                    cant_flirt = True
                    break
            self.profile_elements['flirt'] = UIImageButton(ui_scale(pygame.Rect((343, 105), (34, 34))), '', object_id='#flirt_button', tool_tip_text='Flirt with this Cat', manager=MANAGER)
            if self.the_cat.flirted or cant_flirt:
                self.profile_elements['flirt'].disable()
            elif cant_flirt:
                self.profile_elements['flirt'].kill()
                self.profile_elements['flirt'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((343, 105), (34, 34))), image_cache.load_image('resources/images/flirt_impossible.png').convert_alpha())
                self.profile_elements['flirt'].disable()
            else:
                self.profile_elements['flirt'].enable()
        # LG
        self.place_work_buttons()
        from wilder_worlds_core.profile_panels import bottom_tabs
        actions = (self.the_cat is game.clan.your_cat and not self.the_cat.dead
                   and not self.the_cat.status.is_outsider and
                   ((self.the_cat.moons > 0 and bool(self.cat_inventory)) or
                    (self.the_cat.status.alive_in_your_cat_group and not switch_get_value(Switch.request_apprentice)
                     and self.the_cat.status.rank in (CatRank.LEADER, CatRank.DEPUTY, CatRank.WARRIOR,
                                                     CatRank.MEDIATOR, CatRank.MEDICINE_CAT, CatRank.QUEEN))))
        bottom_tabs(self, actions)
        _ww_gathering_profile.buttons(self, game)
        _ww_spirit_presence.profile_refresh(self, game)
        _ww_personal_knowledge.attach_knowledge(self, game)
        _ww_partner_ui.attach(self)

    def generate_column1(self, the_cat):
        """Generate the left column information"""
        _ww_known_mates = _ww_relationship_knowledge.visible_mates(the_cat, game, Cat)

        output = ''
        # SEX/GENDER
        if the_cat.genderalign is None or the_cat.genderalign == the_cat.gender:
            output += the_cat.gender_string
        else:
            output += the_cat.genderalign_string
        # NEWLINE ----------
        output += '\n'
        # AGE
        if the_cat.age == CatAge.KITTEN:
            output += i18n.t('general.kitten_profile')
        elif the_cat.age == CatAge.SENIOR:
            output += i18n.t(f'general.{the_cat.age.value}', count=1)
        else:
            output += i18n.t(f'general.{the_cat.age.value}', count=1)
        # NEWLINE ----------
        output += '\n'
        # EYE COLOR
        if the_cat.age != CatAge.NEWBORN:
            output += i18n.t('screens.profile.eyes_label', eyes=the_cat.pelt.describe_eyes())
            # NEWLINE ----------
            output += '\n'
        # PELT TYPE
        output += i18n.t('screens.profile.pelt_label', pelt=i18n.t(f'cat.pelts.{the_cat.pelt.name}').lower())
        # NEWLINE ----------
        output += '\n'
        # PELT LENGTH
        output += i18n.t('screens.profile.fur_label', length=i18n.t(f'cat.pelts.fur_{the_cat.pelt.length}'))
        # NEWLINE ----------
        # LG: edited
        if the_cat.pelt.accessory:
            acc_list = []
            for acc in the_cat.pelt.accessory:
                acc_list.append(self.get_acc_name(acc).lower())
            output += '\n'
            output += i18n.t('screens.profile.accessory_label', accessory=adjust_list_text(acc_list))
        # NEWLINE ----------
        # PARENTS
        all_parents = _ww_profile_parent_nodes(the_cat, Cat, _ww_public_parents(the_cat))
        if all_parents:
            output += '\n'
            output += i18n.t('screens.profile.parent_label', count=len(all_parents), parents=_ww_profile_names(all_parents, adjust_list_text))
        # MOONS
        output += '\n'
        if the_cat.dead:
            output += i18n.t('general.moons_age_in_life', count=the_cat.moons)
            output += '\n'
            output += i18n.t('general.moons_age_in_death', count=the_cat.dead_for)
        elif the_cat.moons == -1:
            output += 'Unborn'
        else:
            output += 'Age: ' + str(the_cat.moons)
            if the_cat.moons == 1:
                output += ' moon'
            elif the_cat.moons != 1:
                output += ' moons'
        output += _ww_week_age_suffix(the_cat)
        # MATE
        if len(_ww_known_mates) > 0:
            output += '\n'
            mate_names = []
            # Grab the names of only the first two, since that's all we will display
            for _m in _ww_known_mates[:2]:
                mate_ob = Cat.fetch_cat(_m)
                if not isinstance(mate_ob, Cat):
                    continue
                if mate_ob.dead != self.the_cat.dead:
                    if the_cat.dead:
                        former_indicate = 'general.mate_living'
                    else:
                        former_indicate = 'general.mate_dead'
                    mate_names.append(f'{_ww_relationship_knowledge.mate_link(mate_ob)} {i18n.t(former_indicate)}')
                elif mate_ob.status.group_ID != self.the_cat.status.group_ID:
                    mate_names.append(f"{_ww_relationship_knowledge.mate_link(mate_ob)} {i18n.t('general.mate_away')}")
                else:
                    mate_names.append(_ww_relationship_knowledge.mate_link(mate_ob))
            mate_block = ', '.join(mate_names)
            if len(_ww_known_mates) > 2:
                mate_block = i18n.t('utility.items', count=2, item1=mate_block, item2=i18n.t('general.mate_extra', count=len(_ww_known_mates) - 2))
            output += i18n.t('general.mate_label', count=len(mate_names), mates=mate_block)
        if not the_cat.dead:
            # NEWLINE ----------
            output += '\n'
        output += _ww_relationship_knowledge.connection_note(the_cat, game, Cat)
        return output

    def _ww_embers_native_column2(self, the_cat):

        output = ''
        # LG: text colours
        text_colour = None
        if self.the_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
            text_colour = '#CE9DFF' if game_setting_get('dark mode') else '#450E7B'
        elif self.the_cat.status.group == CatGroup.STARCLAN:
            text_colour = '#A8BBFF' if game_setting_get('dark mode') else '#2B3DC3'
        elif self.the_cat.status.group == CatGroup.DARK_FOREST:
            text_colour = '#FF9999' if game_setting_get('dark mode') else '#950000'
        # if cat is dead, we find their old clan name
        if the_cat.dead:
            # LG EDIT
            old_clan_ID = the_cat.status.get_last_living_group()
            if old_clan_ID:
                old_clan = game.used_group_IDs[old_clan_ID]
                # ---
                if old_clan.is_any_clan_group():
                    if old_clan_ID == CatGroup.PLAYER_CLAN_ID:
                        name = game.clan.displayname
                    # if they had an old clan that wasn't the player's, find it!
                    elif old_clan_ID:
                        matches = [c for c in game.clan.all_other_clans if c.group_ID == the_cat.status.get_last_living_group()]
                        name = matches[0].name if matches else None
                    # otherwise they had no clan
                    else:
                        name = None
                else:
                    name = None
            else:
                name = None
        # if cat is alive and in another clan, find that clan's name
        elif the_cat.status.is_other_clancat:
            matches = [c for c in game.clan.all_other_clans if c.group_ID == the_cat.status.group_ID]
            name = matches[0].name if matches else game.clan.displayname
        # otherwise, assume the cat takes the player clan's name
        # it's okay if this is an outsider, if they don't actually have a group to refer to then they won't use this variable
        else:
            name = game.clan.displayname
        if the_cat.status.is_exiled(CatGroup.PLAYER_CLAN_ID):
            if not name:
                name = [c for c in game.clan.all_other_clans if c.group_ID == the_cat.status.get_last_living_group()]
            if not name:
                name = game.clan.displayname
        cat_clan = i18n.t(f'general.clan', name=f'{name}')
        if the_cat.status.is_lost():
            output += f"<font color='#FF0000'>{i18n.t('general.lost', count=1)}</font>"
            # NEWLINE ----------
            output += '\n'
        elif the_cat.status.is_exiled(CatGroup.PLAYER_CLAN_ID):
            output += f"<font color='#FF0000'>{i18n.t('general.exiled', count=1)} {cat_clan}</font>"
            # NEWLINE ----------
            output += '\n'
        elif the_cat.status.is_shunned():
            output += f"<font color='#FF0000'>{i18n.t('general.shunned', count=1)}</font>"
            # NEWLINE ----------
            output += '\n'
        output += 'Role: '
        if the_cat in [game.clan.instructor, game.clan.demon]:
            output += i18n.t(f'general.guide')
            output += '\n'
        if the_cat.dead:
            if the_cat in [game.clan.instructor, game.clan.demon] or the_cat.status.is_outsider:
                text = i18n.t('general.past_no_group', rank=i18n.t(f'general.{the_cat.status.rank}', count=1))
                if text_colour:
                    output += f'<font color="{text_colour}">{text}</font>'
                else:
                    output += text
            else:
                text = i18n.t('general.past_group', group=cat_clan, rank=i18n.t(f'general.{the_cat.status.rank}', count=1))
                if text_colour:
                    output += f'<font color="{text_colour}">{text}</font>'
                else:
                    output += text
        elif the_cat.status.is_daylight_warrior():
            output += i18n.t('general.daylight_warrior', group=cat_clan, rank=i18n.t(f'general.{the_cat.status.rank}', count=1))
        elif the_cat.status.is_outsider:
            output += i18n.t(f'general.{the_cat.status.rank}', count=1)
        else:
            output += i18n.t('general.living_group', group=cat_clan, rank=i18n.t(f'general.{the_cat.status.rank}', count=1))
        # NEWLINE ----------
        output += '\n'
        # LEADER LIVES:
        # Optional - Only shows up for leaders
        if (not the_cat.dead and CatRank.LEADER in the_cat.status.rank) and _ww_leader_privacy.show_lives(the_cat, game):
            output += i18n.t('screens.profile.lives_remaining_label', count=_ww_leader_counter(the_cat, game).remaining)
            # NEWLINE ----------
            output += '\n'
        # MENTOR
        # Only shows up if the cat has a mentor.
        if the_cat.mentor:
            mentor_ob = Cat.fetch_cat(the_cat.mentor)
            if mentor_ob:
                output += i18n.t('general.mentor_label', mentor=escape(str(mentor_ob.name))) + '\n'
        if the_cat is game.clan.your_cat:
            output += _ww_df_training_lines(the_cat, Cat.all_cats, CatGroup.DARK_FOREST, _ww_df_training_progress, game_setting_get('dark mode'))
        if the_cat.apprentice:
            # CURRENT APPRENTICES
            # Optional - only shows up if the cat has an apprentice currently
            apps = [escape(str(Cat.fetch_cat(i).name)) for i in the_cat.apprentice if Cat.fetch_cat(i) and Cat.fetch_cat(i).status.rank.is_any_apprentice_rank()]
            if len(apps) > 0:
                output += i18n.t('general.apprentice_label', count=len(apps), apprentices=adjust_list_text(apps))
                # NEWLINE ----------
                output += '\n'
        # FORMER APPRENTICES
        # Optional - Only shows up if the cat has previous apprentice(s)
        if the_cat.former_apprentices:
            apprentices = [escape(str(Cat.fetch_cat(i).name)) for i in the_cat.former_apprentices if isinstance(Cat.fetch_cat(i), Cat)]
            if len(apprentices) > 2:
                apps = [i for i in apprentices[:2]]
                apps.append(i18n.t('general.apprentice_extra', count=len(apprentices) - 2))
                apps = apps
            else:
                apps = apprentices
            if len(apps) > 0:
                output += i18n.t('general.former_apprentice_label', count=len(apps), apprentices=adjust_list_text(apps))
            # NEWLINE ----------
            output += '\n'
        output += 'Trait: ' + i18n.t(f'cat.personality.{the_cat.personality.trait}')
        # NEWLINE ----------
        output += '\n'
        if the_cat.moons >= 1:
            output += 'Skills: ' + the_cat.skills.skill_string()
            # NEWLINE ----------
            output += '\n'
        # CHARACTER TRAIT
        # NEWLINE ----------
        # CAT SKILLS
        # NEWLINE ----------
        # EXPERIENCE
        output += i18n.t('screens.profile.experience_label', exp=the_cat.experience_level_string)
        if get_clan_setting('showxp'):
            output += ' (' + str(the_cat.experience) + ')'
        # NEWLINE ----------
        output += '\n'
        # BACKSTORY
        bs_text = 'this should not appear'
        # if cat has never been part of the player clan, then they get no backstory yet
        if not the_cat.status.alive_in_player_clan and CatGroup.PLAYER_CLAN_ID not in the_cat.status.all_groups:
            bs_text = the_cat.status.social
        elif the_cat.backstory:
            bs_text = backstory_text(the_cat)
        else:
            bs_text = i18n.t('cat.backstories.clanborn_backstories')
        output += 'Background: ' + str(bs_text)
        output += '\n'
        if game.clan.game_mode in ['expanded', 'cruel season'] and the_cat.is_alive() and FRESHKILL_ACTIVE:
            if the_cat.status.alive_in_player_clan:
                nutr = None
                if the_cat.ID in game.clan.freshkill_pile.nutrition_info:
                    nutr = game.clan.freshkill_pile.nutrition_info[the_cat.ID]
                if not nutr:
                    game.clan.freshkill_pile.add_cat_to_nutrition(the_cat)
                    nutr = game.clan.freshkill_pile.nutrition_info[the_cat.ID]
                # NEWLINE ----------
                # NUTRITION INFO (if the game is in the correct mode)
                # Check to only show nutrition for clan cats
                output += i18n.t('screens.profile.nutrition_text', nutrition_text=nutr.nutrition_text)
                if get_clan_setting('showxp'):
                    output += ' (' + str(int(nutr.percentage)) + ')'
                output += '\n'
        # NEWLINE ----------
        return _ww_tick_duty.profile(the_cat, output)

    def place_work_buttons(self):


        """
        Places work buttons
        Leader ceremony, queen, elder, moonplace, exile return
        """
        # if the cat isnt you, the button needs to go above the dialogue options
        if self.the_cat.ID == game.clan.your_cat.ID:
            y_pos = 105
        else:
            y_pos = 65
        work_button_dict = {}
        if self.the_cat.status.is_leader and _ww_role_group(self.the_cat, game):
            work_button_dict.update({('leader_ceremony', '#leader_ceremony_button'): 'screens.profile.leader_ceremony'})
        nursery_group = _ww_nursery_group(self.the_cat, game)
        # (button id, object id): tooltip
        if nursery_group is not None:
            work_button_dict.update({('queen', '#queen_activity_button'): None})
        moonplace_kind = _ww_moonplace_kind(game, self.the_cat)
        if moonplace_kind == 'apprentice':
            work_button_dict.update({('half_moon', '#half_moon_button'): 'You may visit the Moonpool once during your apprenticeship.'})
        elif moonplace_kind == 'medicine':
            work_button_dict.update({('half_moon', '#half_moon_button'): 'Visit the other healers at the half-moon. Major gatherings take place every six moons.'})
        if not self.the_cat.status.alive_in_player_clan and self.the_cat.status.is_exiled(CatGroup.PLAYER_CLAN_ID):
            work_button_dict.update({('exile_return', '#exile_return_button'): 'Attempt to return to the Clan'})
        residence = _ww_story_residence(game.clan.your_cat, game.clan)
        if _ww_eligible_storyteller(self.the_cat, residence):
            work_button_dict['story', '#elder_story_button'] = 'Tell a story'
        if not work_button_dict:
            return
        work_button_position_dict = {1: [383], 2: [360, 405], 3: [343, 383, 423]}
        positions = work_button_position_dict[len(list(work_button_dict.keys()))]
        count = 0
        for IDs, tooltip_text in work_button_dict.items():
            self.profile_elements[IDs[0]] = UIImageButton(ui_scale(pygame.Rect((positions[count], y_pos), (34, 34))), '', object_id=IDs[1], tool_tip_text=tooltip_text, manager=MANAGER)
            # disable
            if IDs[0] == 'queen' and (not _ww_caretaker_available(self.the_cat, nursery_group)):
                self.profile_elements['queen'].disable()
            if IDs[0] == 'half_moon':
                if not _ww_moonplace_available(Cat, game, self.the_cat):
                    # healers can visit once in a moon when the meeting is due.
                    # apprentices may visit the Moonplace once during their apprenticeship
                    self.profile_elements['half_moon'].disable()
            count += 1

    def toggle_history_tab(self, sub_tab_switch=False):


        """Opens the history tab
        param sub_tab_switch should be set to True if switching between sub tabs within the History tab
        """
        previous_open_tab = self.open_tab
        # This closes the current tab, so only one can be open at a time
        self.close_current_tab()
        if previous_open_tab == 'history' and sub_tab_switch is False:

            pass
        else:
            self.open_tab = 'history'
            rect = ui_scale(pygame.Rect((0, 0), (620, 157)))
            rect.bottomleft = ui_scale_offset((89, 0))
            self.backstory_background = pygame_gui.elements.UIImage(rect, get_box(BoxStyles.ROUNDED_BOX, (620, 157), sides=(True, True, False, True)), anchors={'bottom': 'bottom', 'bottom_target': self.backstory_tab_button})
            self.backstory_background.disable()
            self.sub_tab_1 = UIImageButton(ui_scale(pygame.Rect((709, 475), (42, 30))), '', object_id='#sub_tab_1_button', manager=MANAGER)
            self.sub_tab_1.disable()
            self.sub_tab_2 = UIImageButton(ui_scale(pygame.Rect((709, 512), (42, 30))), '', object_id='#sub_tab_2_button', manager=MANAGER)
            self.sub_tab_2.disable()
            self.sub_tab_3 = UIImageButton(ui_scale(pygame.Rect((709, 549), (42, 30))), '', object_id='#sub_tab_3_button', manager=MANAGER)
            self.sub_tab_3.disable()
            self.sub_tab_4 = UIImageButton(ui_scale(pygame.Rect((709, 586), (42, 30))), '', object_id='#sub_tab_4_button', manager=MANAGER)
            self.sub_tab_4.disable()
            self.fav_tab = UIImageButton(ui_scale(pygame.Rect((55, 480), (28, 28))), '', object_id='#fav_star', tool_tip_text='screens.profile.subtab_unfavorite_tooltip', manager=MANAGER)
            self.not_fav_tab = UIImageButton(ui_scale(pygame.Rect((55, 480), (28, 28))), '', object_id='#not_fav_star', tool_tip_text='screens.profile.subtab_favorite_tooltip', manager=MANAGER)
            if self.open_sub_tab != 'life events':
                self.toggle_history_sub_tab()
            else:
                # This will be overwritten in update_disabled_buttons_and_text()
                self.history_text_box = pygame_gui.elements.UITextBox('', ui_scale(pygame.Rect((40, 240), (307, 71))), manager=MANAGER)
                self.no_moons = UIImageButton(ui_scale(pygame.Rect((52, 514), (34, 34))), '', object_id='@unchecked_checkbox', tool_tip_text='screens.profile.no_moons_tooltip', manager=MANAGER)
                self.show_moons = UIImageButton(ui_scale(pygame.Rect((52, 514), (34, 34))), '', object_id='@checked_checkbox', tool_tip_text='screens.profile.show_moons_tooltip', manager=MANAGER)
                self.update_disabled_buttons_and_text()
        from integration.core_features.timeline_ui import attach
        attach(self)
        _ww_remembrance_ui.attach(self, game)

    def toggle_user_notes_tab(self):

        """Opens the User Notes portion of the History Tab"""
        self.load_user_notes()
        if self.user_notes is None:
            self.user_notes = i18n.t('screens.profile.user_notes')
        self.notes_entry = pygame_gui.elements.UITextEntryBox(ui_scale(pygame.Rect((100, 473), (600, 149))), initial_text=self.user_notes, object_id='#text_box_26_horizleft_pad_10_14', manager=MANAGER)
        self.display_notes = UITextBoxTweaked(_ww_notes_runtime.display(game, self.the_cat, self.user_notes), ui_scale(pygame.Rect((100, 473), (600, 149))), object_id='#text_box_26_horizleft_pad_10_14', line_spacing=1, manager=MANAGER)
        self.update_disabled_buttons_and_text()

    def save_user_notes(self):

        """Saves user-entered notes."""
        clanname = game.clan.name
        notes = self.user_notes
        notes_directory = get_save_dir() + '/' + clanname + '/notes'
        notes_file_path = notes_directory + '/' + self.the_cat.ID + '_notes.json'
        if not os.path.exists(notes_directory):
            os.makedirs(notes_directory)
        if notes is None or notes == i18n.t('screens.profile.user_notes'):
            return
        new_notes = {str(self.the_cat.ID): notes}
        safe_save(notes_file_path, _ww_notes_runtime.native_document(game, self.the_cat, new_notes))

    def load_user_notes(self):

        """Loads user-entered notes."""
        self.user_notes = None
        clanname = game.clan.name
        notes_directory = get_save_dir() + '/' + clanname + '/notes'
        notes_file_path = notes_directory + '/' + self.the_cat.ID + '_notes.json'
        if not os.path.exists(notes_file_path):
            return
        try:
            with open(notes_file_path, 'r', encoding='utf-8') as read_file:
                rel_data = ujson.loads(read_file.read())
                self.user_notes = i18n.t('screens.profile.user_notes')
                if str(self.the_cat.ID) in rel_data:
                    self.user_notes = rel_data.get(str(self.the_cat.ID))
        except Exception as e:
            print(f'ERROR: there was an error reading the Notes file of cat #{self.the_cat.ID}.\n', e)

    def toggle_history_sub_tab(self):

        """To toggle the history-sub-tab"""
        if self.open_sub_tab == 'life events':
            self.toggle_history_tab(sub_tab_switch=True)
        elif self.open_sub_tab == 'user notes':
            self.toggle_user_notes_tab()

    # LG
    def get_acc_name(self, acc):

        """ grabs accessory names for display in the customiser """
        acc_name = str(i18n.t(f'cat.accessories.{acc}', count=0)).capitalize()
        collar_found = False
        if acc in Pelt.collar_accessories:
            for style_type in sprites.COLLAR_DATA['style_data']:
                for style, color_list in style_type.items():
                    for colour in color_list:
                        if f'{style}_{colour}' == acc:
                            collar_found = True
                            acc_name = str(i18n.t(f'cat.accessories.{style}', count=1)).capitalize()
                            break
                        if collar_found:
                            break
                    if collar_found:
                        break
                if collar_found:
                    break
        # wtaf
        return acc_name

    def get_all_history_text(self):

        """Generates a string with all important history information."""
        output = ''
        if self.open_sub_tab == 'life events':
            # start our history with the backstory, since all cats get one
            from wilder_worlds_core.ancestor_lives import life as ancestor_life
            life_history = [ancestor_life(self.the_cat) or str(self.get_backstory_text())]
            # now get apprenticeship history and add that if any exists
            app_history = self.get_apprenticeship_text()
            if app_history:
                life_history.append(app_history)
            # Get mentorship text if it exists
            mentor_history = self.get_mentorship_text()
            if mentor_history:
                life_history.append(mentor_history)
            # now go get the scar history and add that if any exists
            body_history = []
            scar_history = self.get_scar_text()
            if scar_history:
                body_history.append(scar_history)
            death_history = self.get_death_text()
            if death_history:
                body_history.append(death_history)
            # separate scar and death
            if body_history:
                life_history.append('<br>'.join(body_history))
            murder = self.get_murder_text()
            if murder:
                life_history.append(murder)
            afterlife_acceptance = self.get_afterlife_acceptance_text()
            if afterlife_acceptance:
                life_history.append(afterlife_acceptance)
            # join together history list with line breaks
            output = '<br><br>'.join(life_history)
        return output

    def get_living_cats(self):
        living_cats = []
        for the_cat in Cat.all_cats_list:
            if not the_cat.dead and (not the_cat.status.is_outsider) and (not the_cat.moons == -1):
                living_cats.append(the_cat)
        return living_cats

    def get_afterlife_acceptance_text(self):


        """
        Returns adjusted afterlife acceptance blurb.
        """
        cat_dict = {'m_c': (str(self.the_cat.name), choice(self.the_cat.pronouns))}
        if self.the_cat.dead and self.the_cat.history.afterlife_acceptance:
            self.the_cat.history.reconcile_afterlife_acceptance()
            text = i18n.t(f'cat.afterlife.{self.the_cat.history.afterlife_acceptance}')
            adjusted_text = process_text(text, cat_dict=cat_dict)
            return adjusted_text
        return None

    def _ww_before_stolen_background(self):


        cat_dict = {'m_c': (str(self.the_cat.name), choice(self.the_cat.pronouns))}
        bs_blurb = None
        # if cat has a backstory prepared
        if self.the_cat.backstory:
            bs_blurb = i18n.t(f'cat.backstories.{self.the_cat.backstory}')
        current_outsider_bs = set(BACKSTORIES['backstory_categories'].get('current_kittypet_backstories', []) + BACKSTORIES['backstory_categories'].get('current_loner_backstories', []) + BACKSTORIES['backstory_categories'].get('current_rogue_backstories', []))
        if self.the_cat.backstory in current_outsider_bs and not self.the_cat.status.is_outsider:
            former_home = self.the_cat.backstory
            if former_home.startswith('current_kittypet'):
                bs_blurb = ("m_c once lived in a small Twoleg den with {PRONOUN/m_c/poss} housefolk."
                            if former_home == 'current_kittypet3' else
                            "m_c once lived with Twolegs as a kittypet.")
            elif former_home.startswith('current_loner'):
                bs_blurb = "m_c once lived outside the Clans as a loner."
            elif former_home.startswith('current_rogue'):
                bs_blurb = "m_c once lived outside the Clans as a rogue."
        # if cat is in the unknown residence
        if self.the_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
            bs_blurb = i18n.t('cat.backstories.cats_outside_the_clan_dead', status=i18n.t(f'general.{self.the_cat.status.rank}', count=1))
        # if cat is living outsider
        elif self.the_cat.status.is_outsider and (not self.the_cat.status.is_lost()) and (not self.the_cat.status.is_exiled()) and (self.the_cat.backstory not in current_outsider_bs):
            group_bs_map = {CatGroup.HOUSEHOLD: 'current_kittypet_backstories', CatGroup.LONER_GROUP: 'current_loner_backstories', CatGroup.ROGUE_GROUP: 'current_rogue_backstories'}
            bs_category = group_bs_map.get(self.the_cat.status.group)
            substitute_pool = BACKSTORIES['backstory_categories'].get(bs_category, []) if bs_category else []
            if substitute_pool:
                import random
                bs_blurb = i18n.t(f'cat.backstories.{random.choice(substitute_pool)}')
            else:
                bs_blurb = i18n.t('cat.backstories.cats_outside_the_clan', status=i18n.t(f'general.{self.the_cat.status.rank}', count=1))
        elif self.the_cat.status.is_other_clancat and self.the_cat != game.clan.instructor and (self.the_cat != game.clan.demon):
            clan = [clan for clan in game.clan.all_other_clans if clan.group_ID == self.the_cat.status.get_last_living_group()]
            bs_blurb = i18n.t('cat.backstories.other_clan_cat', clan=clan[0])
        if bs_blurb is not None:
            adjust_text = str(bs_blurb).replace('This cat', str(self.the_cat.name))
            if "lives alone in" in adjust_text:
                for cat_id in self.the_cat.mate:
                    partner = self.the_cat.fetch_cat(cat_id)
                    if partner is not None and not partner.dead:
                        adjust_text = adjust_text.replace("lives alone in", "lives in")
                        break
            if self.the_cat.dead:
                adjust_text = str(adjust_text).replace('is part', 'was part')
            text = adjust_text
        else:
            text = i18n.t('cat.backstories.unknown', name=self.the_cat.name)
        beginning = self.the_cat.history.beginning
        if isinstance(beginning, dict) and type(beginning.get('moon')) is int and (beginning['moon'] >= 0):
            if 'encountered' in beginning and beginning['encountered'] is False or 'encountered' not in beginning:
                if 'clan_born' in beginning and beginning['clan_born']:
                    text += ' {PRONOUN/m_c/subject/CAP} {VERB/m_c/were/was} born on Moon ' + str(beginning['moon']) + ' during ' + str(beginning.get('birth_season') or 'an unrecorded season') + '.'
                elif 'age' in beginning and beginning['age'] and (not self.the_cat.status.is_outsider):
                    text += ' {PRONOUN/m_c/subject/CAP} joined the Clan on Moon ' + str(beginning['moon']) + ' at the age of ' + str(beginning['age']) + ' Moons.'
                else:
                    text += '<br>You met {PRONOUN/m_c/object} on Moon ' + str(beginning['moon']) + '.'
            else:
                text += '<br>You encountered {PRONOUN/m_c/object} on Moon ' + str(beginning['moon']) + '.'
        if self.the_cat.history and self.the_cat.history.wrong_placement and self.the_cat.dead and (not self.the_cat.status.is_outsider):
            if self.the_cat.status.group == CatGroup.DARK_FOREST:
                text += f'<br>{self.the_cat.name} was wrongly placed in the Dark Forest.'
            elif self.the_cat.status.group == CatGroup.STARCLAN:
                text += f'<br>{self.the_cat.name} was wrongly placed in StarClan.'
        if self.the_cat.status.is_lost():
            text += f" {i18n.t('cat.backstories.currently_lost', name=self.the_cat.name)}"
        if self.the_cat.status.is_exiled():
            text += f" {i18n.t('cat.backstories.currently_exiled', name=self.the_cat.name)}"
        text = process_text(text, cat_dict)
        if 'o_c_n' in text:
            if self.the_cat.backstory_str:
                text = text.replace('o_c_n', self.the_cat.backstory_str)
            else:
                other_clan = 'a different Clan'
                if game.clan.all_other_clans:
                    other_clan = str(choice(game.clan.all_other_clans).name) + 'Clan'
                self.the_cat.backstory_str = other_clan
                text = text.replace('o_c_n', other_clan)
        if 'c_n' in text:
            text = text.replace('c_n', str(game.clan.displayname) + 'Clan')
        if 'r_c' in text:
            if self.the_cat.backstory_str:
                text = text.replace('r_c', self.the_cat.backstory_str)
            else:
                random_cat = choice(self.get_living_cats())
                counter = 0
                while random_cat.moons < self.the_cat.moons or random_cat.ID == self.the_cat.ID:
                    if counter == 30:
                        break
                    random_cat = choice(self.get_living_cats())
                    counter += 1
                self.the_cat.backstory_str = str(random_cat.name)
                text = text.replace('r_c', str(random_cat.name))
        return text

    def get_scar_text(self):


        """
        returns the adjusted scar text
        """
        scar_text = []
        scar_history = self.the_cat.history.get_death_or_scars(scar=True)
        moons = switch_get_value(Switch.show_history_moons)
        if scar_history:
            i = 0
            for scar in scar_history:
                # base adjustment to get the cat's name and moons if needed
                new_text = event_text_adjust(Cat, scar['text'], main_cat=self.the_cat, random_cat=Cat.fetch_cat(scar['involved']))
                if moons:
                    new_text += f" ({i18n.t('general.moon_date', moon=scar['moon'])})"
                # the first event keeps the cat's name, consecutive events get to switch it up a bit
                if i != 0:
                    sentence_beginners = ['This cat', 'Then {PRONOUN/m_c/subject} {VERB/m_c/were/was}', '{PRONOUN/m_c/subject/CAP} {VERB/m_c/were/was} also', 'Also, {PRONOUN/m_c/subject} {VERB/m_c/were/was}', 'As well as', '{PRONOUN/m_c/subject/CAP} {VERB/m_c/were/was} then']
                    chosen = choice(sentence_beginners)
                    if chosen == 'This cat':
                        new_text = new_text.replace(str(self.the_cat.name), chosen, 1)
                    else:
                        new_text = new_text.replace(f'{self.the_cat.name} was', f'{chosen}', 1)
                cat_dict = {'m_c': (str(self.the_cat.name), choice(self.the_cat.pronouns))}
                new_text = process_text(new_text, cat_dict)
                scar_text.append(new_text)
                i += 1
            scar_history = ' '.join(scar_text)
        return scar_history

    def get_apprenticeship_text(self):


        """
        returns adjusted apprenticeship history text (mentor influence and app ceremony)
        """
        if CatGroup.PLAYER_CLAN_ID not in self.the_cat.status.all_groups:
            return ''
        mentor_influence = self.the_cat.history.mentor_influence
        influence_history = ''
        #First, just list the mentors:
        if self.the_cat.status.rank.is_baby():
            influence_history = 'This cat has not begun training.'
        elif self.the_cat.status.rank.is_any_apprentice_rank():
            influence_history = 'This cat has not finished training.'
        else:
            valid_former_mentors = [str(Cat.fetch_cat(i).name) for i in self.the_cat.former_mentor if isinstance(Cat.fetch_cat(i), Cat)]
            influence_history += i18n.t('cat.history.training_mentors', count=len(valid_former_mentors) if valid_former_mentors else 0, mentors=adjust_list_text(valid_former_mentors if valid_former_mentors else [''])) + ' '
            # Second, do the facet/personality effect
            trait_influence = []
            if 'trait' in mentor_influence and isinstance(mentor_influence['trait'], dict):
                for _mentor in mentor_influence['trait']:
                    # If the strings are not set (empty list), continue.
                    if not mentor_influence['trait'][_mentor].get('strings'):
                        continue
                    ment_obj = Cat.fetch_cat(_mentor)
                    # Continue of the mentor is invalid too.
                    if not isinstance(ment_obj, Cat):
                        continue
                    string_snippet = adjust_list_text(mentor_influence['trait'][_mentor].get('strings'))
                    trait_influence.append(i18n.t('cat.history.training_mentor_trait_influence', mentor=ment_obj.name, influence=string_snippet))
            influence_history += ' '.join(trait_influence)
            skill_influence = []
            if 'skill' in mentor_influence and isinstance(mentor_influence['skill'], dict):
                for _mentor in mentor_influence['skill']:
                    # If the strings are not set (empty list), continue.
                    if not mentor_influence['skill'][_mentor].get('strings'):
                        continue
                    ment_obj = Cat.fetch_cat(_mentor)
                    # Continue of the mentor is invalid too.
                    if not isinstance(ment_obj, Cat):
                        continue
                    string_snippet = adjust_list_text(mentor_influence['skill'][_mentor].get('strings'))
                    skill_influence.append(i18n.t('cat.history.training_mentor_skill_influence', mentor=ment_obj.name, influence=string_snippet))
            if skill_influence and trait_influence:
                influence_history += ' '
            influence_history += ' '.join(skill_influence)
        app_ceremony = self.the_cat.history.app_ceremony
        graduation_history = ''
        if app_ceremony:
            graduation_history = i18n.t('cat.history.graduation_honor', honor=app_ceremony['honor']) + ' '
            grad_age = app_ceremony['graduation_age']
            if int(grad_age) < 11:
                graduation_history += i18n.t('cat.history.graduation_early', age=grad_age)
            elif int(grad_age) > 13:
                graduation_history += i18n.t('cat.history.graduation_late', age=grad_age)
            else:
                graduation_history += i18n.t('cat.history.graduation_normal', age=grad_age)
            if switch_get_value(Switch.show_history_moons):
                graduation_history += f" ({i18n.t('general.moon_date', moon=app_ceremony['moon'])})"
        cat_dict = {'m_c': (str(self.the_cat.name), choice(self.the_cat.pronouns))}
        apprenticeship_history = influence_history + ' ' + graduation_history
        apprenticeship_history = process_text(apprenticeship_history, cat_dict)
        return apprenticeship_history

    def get_mentorship_text(self):


        """

        returns full list of previously mentored apprentices.

        """
        text = ''
        # Doing this is two steps
        all_real_apprentices = [str(Cat.fetch_cat(i).name) for i in self.the_cat.former_apprentices if isinstance(Cat.fetch_cat(i), Cat)]
        if all_real_apprentices:
            text = i18n.t('cat.history.mentored', apprentices=adjust_list_text(all_real_apprentices))
            cat_dict = {'m_c': (str(self.the_cat.name), choice(self.the_cat.pronouns))}
            text = process_text(text, cat_dict)
        return text

    def get_death_text(self):
        """
        returns adjusted death history text
        """
        leader_index = 0
        if _ww_leader_privacy.foreign(self.the_cat, game):
            return _ww_leader_privacy.known_history(self.the_cat, game, show_moons=switch_get_value(Switch.show_history_moons))

        text = ''
        from wilder_worlds_core.death_disclosure import profile_deaths, profile_status
        death_history, murder_history = profile_deaths(
            self.the_cat.history.get_death_or_scars(death=True), self.the_cat.history.murder, game.clan
        )
        moons = switch_get_value(Switch.show_history_moons)
        if death_history and (not self.the_cat.dead) and (CatRank.LEADER not in self.the_cat.status.all_ranks.keys()):
            return ''
        if death_history:
            all_deaths = []
            number_of_deaths = len(death_history)
            multi_life_count = 0
            for index, death in enumerate(death_history):
                if _ww_death_history.leader_death(self.the_cat, death, game) is True:
                    index = leader_index
                    leader_index += 1
                text = event_text_adjust(Cat, _ww_death_history.history_tokens(death['text']), main_cat=self.the_cat, random_cat=Cat.fetch_cat(death['involved']))
                if _ww_death_history.leader_death(self.the_cat, death, game) is True:
                    if text == 'multi_lives':
                        multi_life_count += 1
                        continue
                    if number_of_deaths < 9 and self.the_cat.dead:
                        # if we're on the last death
                        if number_of_deaths == index:
                            multi_life_count = number_of_deaths - index
                    life_names = ['first', 'second', 'third', 'fourth', 'fifth', 'sixth', 'seventh', 'eighth', 'ninth']
                    if multi_life_count != 0:
                        temp_index = index - multi_life_count
                        lives = [i18n.t(f'utility.{life_names[min(8, temp_index)]}').capitalize()]
                        while multi_life_count != 0:
                            multi_life_count -= 1
                            temp_index += 1
                            lives.append(i18n.t(f'utility.{life_names[min(8, temp_index)]}'))
                    else:
                        lives = [i18n.t(f'utility.{life_names[min(8, index)]}').capitalize()]
                    if len(lives) > 2:
                        life_text = i18n.t('cat.history.leader_death_many_lives', first_cardinal=lives[0], last_cardinal=lives[-1])
                    else:
                        life_text = i18n.t('cat.history.leader_death_cardinal', cardinal=adjust_list_text(lives), count=len(lives))
                    text = f'{life_text} {text}'
                else:
                    text = _ww_death_history.earlier_death(text, self.the_cat, death, game)
                if 'is_victim' in murder_history:
                    for event in murder_history['is_victim']:
                        # check if we match moon counts
                        if event['moon'] == death['moon'] and (
                            not death.get("involved") or str(event.get("murderer")) == str(death["involved"])
                        ):
                            # get reveal status text
                            status_text = i18n.t(profile_status(event, game.clan))
                            status_text = event_text_adjust(Cat, _ww_death_history.history_tokens(status_text), main_cat=self.the_cat, random_cat=Cat.fetch_cat(death['involved']))
                            text += f' ({status_text}) '
                            break
                if text:
                    if moons:
                        text += f" ({i18n.t('general.moon_date', moon=death['moon'])})"
                    all_deaths.append(text)
            if number_of_deaths > 1:
                text = str('\n').join(all_deaths)
                if not text.endswith('.') and (not text.endswith(') ')):
                    text += '.'
            else:
                text = all_deaths[0]
            cat_dict = {'m_c': (str(self.the_cat.name), choice(self.the_cat.pronouns))}
            text = process_text(text, cat_dict)
        return text

    def get_murder_text(self):


        """
        returns adjusted murder history text FOR THE MURDERER

        """
        murder_history = self.the_cat.history.murder
        victim_text = ''
        moons = switch_get_value(Switch.show_history_moons)
        victims = []
        if murder_history and 'is_murderer' in murder_history:
            victims = murder_history['is_murderer']
        from wilder_worlds_core.death_disclosure import profile_knows, profile_status
        for victim in victims:
            if not profile_knows(victim, self.the_cat.ID, game.clan):
                continue
            if not Cat.fetch_cat(victim['victim']):
                continue
            name = str(Cat.fetch_cat(victim['victim']).name)
            text = i18n.t('cat.history.murdered', name=self.the_cat.name, victims=name)
            if moons:
                text += f" ({i18n.t('general.moon_date', moon=victim['moon'])}) "
            text += f' {i18n.t(profile_status(victim, game.clan))}'
            victim_text += f'{text}<br>'
        return victim_text

    # This closes the current tab, so only one can be open at a time
    def health_summary(self):
        from wilder_worlds_core.profile_panels import health_summary
        # gather a list of all the conditions and info needed.
        return health_summary(self.the_cat, self.get_condition_details, i18n.t,
                              lambda key, label: _ww_week_caption(game, self.the_cat, key, label))

    def get_condition_details(self, name):

        """returns the relevant condition details as one string with line breaks"""
        text_list = []
        cat_name = self.the_cat.name
        # collect details for perm conditions
        if name in self.the_cat.permanent_condition:
            # display if the cat was born with it
            if self.the_cat.permanent_condition[name]['born_with'] is True:
                text_list.append(i18n.t('general.born_with'))
            else:
                # moons with the condition if not born with condition
                moons_with = game.clan.age - self.the_cat.permanent_condition[name]['moon_start']
                text_list.append(_ww_week_permanent_details(game, self.the_cat, name, i18n.t('general.had_perm_condition_for', count=moons_with)))
            # is permanent
            text_list.append(i18n.t('conditions.permanent_conditions.permanent condition'))
            # infected or festering
            complication = self.the_cat.permanent_condition[name].get('complication', None)
            if complication is not None:
                if 'a festering wound' in self.the_cat.illnesses:
                    complication = 'festering'
                text_list.append(i18n.t('utility.exclamation', text=i18n.t(f'general.is_{complication}')))
        # collect details for injuries
        if name in self.the_cat.injuries:
            # moons with condition
            keys = self.the_cat.injuries[name].keys()
            moons_with = game.clan.age - self.the_cat.injuries[name]['moon_start']
            insert = 'general.had_injury_for'
            if name == 'recovering from birth':
                insert = 'general.recovering_from_birth_for'
            elif name == 'pregnant':
                insert = 'general.pregnant_for'
            elif name == 'guilt':
                insert = 'general.guilty_for'
            text_list.append(i18n.t(insert, moons=_ww_week_elapsed(game, self.the_cat, name, i18n.t('general.moons_age', count=moons_with))))
            # infected or festering
            if 'complication' in keys:
                complication = self.the_cat.injuries[name]['complication']
                if complication is not None:
                    if 'a festering wound' in self.the_cat.illnesses:
                        complication = 'festering'
                    text_list.append(i18n.t('utility.exclamation', text=i18n.t(f'general.is_{complication}')))
            # can or can't patrol
            if self.the_cat.injuries[name]['severity'] != 'minor':
                text_list.append(i18n.t('general.cant_work_condition'))
        # collect details for illnesses
        if name in self.the_cat.illnesses:
            # moons with condition
            moons_with = game.clan.age - self.the_cat.illnesses[name]['moon_start']
            insert = 'screens.profile.sick_for'
            if name == 'grief stricken':
                insert = 'screens.profile.grieving_for'
            text_list.append(i18n.t(insert, moons=_ww_week_elapsed(game, self.the_cat, name, i18n.t('general.moons_age', count=moons_with))))
            if self.the_cat.illnesses[name]['infectiousness'] != 0:
                text_list.append(i18n.t('screens.profile.infectious_warning'))
            # can or can't patrol
            if self.the_cat.illnesses[name]['severity'] != 'minor':
                text_list.append(i18n.t('general.cant_work_condition'))
        text = '<br><br>'.join(text_list)
        return text

    def get_faith_text(self, faith):
        faith_dict = {}
        with open('resources/dicts/faith_display.json', 'r') as read_file:
            faith_dict = ujson.loads(read_file.read())
            cluster1, cluster2 = get_cluster(self.the_cat.personality.trait)
        faith_text = ''
        if faith == 0:
            faith_text = faith_dict[str(faith)]['All']
        else:
            faith_text = faith_dict[str(faith)][str(cluster1)]
        process_text_dict = {}
        process_text_dict['m_c'] = self.the_cat
        for abbrev in process_text_dict.keys():
            abbrev_cat = process_text_dict[abbrev]
            process_text_dict[abbrev] = (abbrev_cat, abbrev_cat.pronouns[0])
        faith_text = sub('\\{(.*?)\\}', lambda x: pronoun_repl(x, process_text_dict, False), faith_text)
        return faith_text

    def toggle_accessories_tab(self):

        """Opens accessories tab"""
        previous_open_tab = self.open_tab
        self.close_current_tab()
        self.page = 0
        self.the_cat.pelt.rebuild_sprite = True
        if previous_open_tab == 'accessories':
            pass
        else:
            self.open_tab = 'accessories'
            rect = ui_scale(pygame.Rect((0, 0), (620, 157)))
            rect.bottomleft = ui_scale_offset((89, 0))
            self.backstory_background = pygame_gui.elements.UIImage(rect, self.inventory_tab, anchors={'bottom': 'bottom', 'bottom_target': self.backstory_tab_button})
            self.backstory_background.disable()
            self.clear_accessories = UIImageButton(ui_scale(pygame.Rect((709, 580), (34, 34))), '', object_id='#exit_window_button', tool_tip_text='Take off all worn accessories', manager=MANAGER)
            self.delete_accessory = UIImageButton(ui_scale(pygame.Rect((709, 542), (34, 34))), '', object_id='#exit_window_button', tool_tip_text='Remove worn accessories from inventory', manager=MANAGER)
            self.next_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((709, 500), (34, 34))), Icon.ARROW_RIGHT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', manager=MANAGER)
            self.previous_page_button = UISurfaceImageButton(ui_scale(pygame.Rect((55, 500), (34, 34))), Icon.ARROW_LEFT, get_button_dict(ButtonStyles.ICON, (34, 34)), object_id='@buttonstyles_icon', manager=MANAGER)
            self.search_bar_image = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((119, 455), (118, 34))), pygame.image.load('resources/images/search_bar.png').convert_alpha(), manager=MANAGER)
            self.search_bar = pygame_gui.elements.UITextEntryLine(ui_scale(pygame.Rect((129, 457), (102, 27))), object_id='#search_entry_box', initial_text='search', manager=MANAGER)
            self.open_accessories()
            self.update_disabled_buttons_and_text()

    # def update_accessories(self):
    def open_accessories(self):
        cat = self.the_cat
        pos_x = 2
        pos_y = 125
        self.cat_list_buttons = {}
        self.accessory_buttons = {}
        self.accessories_list = []
        start_index = self.page * 18
        end_index = start_index + 18
        # correcting duplicates
        acc_list = []
        for acc in cat.pelt.inventory:
            if acc not in acc_list:
                acc_list.append(acc)
            else:
                # print("Removing duplicate", acc, "from", cat.name, "'s inventory.")
                cat.pelt.inventory.remove(acc)
        inventory_len = 0
        new_inv = []
        if self.search_bar.get_text() in ['', 'search']:
            inventory_len = len(self.cat_inventory)
            new_inv = self.cat_inventory
        else:
            for ac in self.cat_inventory:
                if ac and self.search_bar.get_text() and (self.search_bar.get_text().lower() in ac.lower()):
                    inventory_len += 1
                    new_inv.append(ac)
        self.max_pages = math.ceil(inventory_len / 18)
        if self.max_pages == 1 or self.max_pages == 0:
            self.previous_page_button.disable()
            self.next_page_button.disable()
        if self.page == 0:
            self.previous_page_button.disable()
        if self.cat_inventory:
            for a, accessory in enumerate(new_inv[start_index:min(end_index, inventory_len)], start=start_index):
                if self.search_bar.get_text() in ['', 'search'] or self.search_bar.get_text().lower() in accessory.lower():
                    self.inventory_display(cat, accessory, pos_x, pos_y)
                    self.accessories_list.append(accessory)
                    pos_x += 68
                    if pos_x >= 550:
                        pos_x = 2
                        pos_y += 73

    def toggle_relations_tab(self):

        """Opens relations tab"""
        # Save what is previously open, for toggle purposes.
        previous_open_tab = self.open_tab
        # This closes the current tab, so only one can be open as a time
        self.close_current_tab()
        if previous_open_tab == 'relations':

            pass
        else:
            self.open_tab = 'relations'
            from wilder_worlds_core import feature_ui as ui
            self.family_tree_button = ui.button(None, (54, 459, 172, 32), 'Family tree')
            self.see_relationships_button = ui.button(None, (54, 497, 172, 32), 'Relationships')
            self.update_disabled_buttons_and_text()

    def toggle_your_tab(self):
        # Save what is previously open, for toggle purposes.
        previous_open_tab = self.open_tab
        # This closes the current tab, so only one can be open as a time
        self.close_current_tab()
        if previous_open_tab == 'your tab':

            pass
        else:
            self.open_tab = 'your tab'
            self.request_apprentice_button = None
            self.gift_accessory_button = None
            self.update_disabled_buttons_and_text()

    def toggle_personal_tab(self):
        previous = self.open_tab
        self.close_current_tab()
        if previous == 'personal':
            return
        self.open_tab = 'personal'
        from wilder_worlds_core.profile_panels import settings
        settings(self)
        _ww_embers_ui.profile_button(self, game)
        self.update_disabled_buttons_and_text()

    def toggle_health_tab(self):
        previous = self.open_tab
        self.close_current_tab()
        if previous == 'health':
            return
        self.open_tab = 'health'
        from wilder_worlds_core.profile_panels import health_tab
        health_tab(self, game, self)

    def toggle_dangerous_tab(self):
        # Save what is previously open, for toggle purposes.
        previous_open_tab = self.open_tab
        # This closes the current tab, so only one can be open as a time
        self.close_current_tab()
        if previous_open_tab == 'dangerous':

            pass
        else:
            self.open_tab = 'dangerous'
            self.exile_cat_button = UIImageButton(ui_scale(pygame.Rect((578, 450), (172, 36))), 'screens.profile.exile', object_id='#exile_cat_button', tool_tip_text='screens.profile.exile_tooltip', starting_height=2, manager=MANAGER)
            self.exile_layer = UIModifiedImage(ui_scale(pygame.Rect((578, 450), (172, 36))), pygame.transform.scale(self.df, ui_scale_dimensions((172, 36))))
            self.exile_layer.disable()
            self.kill_cat_button = UIImageButton(ui_scale(pygame.Rect((578, 486), (172, 36))), 'screens.profile.kill_cat', object_id='#kill_cat_button', tool_tip_text='screens.profile.kill_cat_tooltip', starting_height=2, manager=MANAGER)
            self.leave_clan_button = UISurfaceImageButton(ui_scale(pygame.Rect((578, 0), (172, 36))), 'screens.profile.leave_clan', get_button_dict(ButtonStyles.LADDER_MIDDLE, (172, 36)), object_id='@buttonstyles_ladder_middle', tool_tip_text='screens.profile.leave_clan_tooltip', starting_height=2, manager=MANAGER, anchors={'top_target': self.kill_cat_button})
            if game.clan.your_cat.joined_df:
                self.exit_df_button = UIImageButton(ui_scale(pygame.Rect((578, 558), (172, 36))), '', object_id='#exit_df_button', tool_tip_text='Leave the Dark Forest', starting_height=2, manager=MANAGER)
            else:
                self.exit_df_button = None
            self.affair_button = UIImageButton(ui_scale(pygame.Rect((396, 486), (172, 36))), '', object_id='#affair_button', tool_tip_text='Have an affair with one of your clanmates', starting_height=2, manager=MANAGER)
            if len(game.clan.your_cat.mate) == 0 or game.clan.affair:
                self.affair_button.disable()
            if not game.clan.your_cat.status.group.is_any_clan_group() or not _ww_affair_living_mates(game.clan.your_cat):
                self.affair_button.disable()
            self.murder_cat_button = UIImageButton(ui_scale(pygame.Rect((396, 450), (172, 36))), '', object_id='#murder_button', tool_tip_text='Choose a cat from your Clan or another Clan', starting_height=2, manager=MANAGER)
            if game.clan.your_cat.moons == 0:
                self.murder_cat_button.disable()
            if 'moon' in game.clan.murdered and game.clan.murdered['moon'] == game.clan.age:
                self.murder_cat_button.disable()
            # These are a placeholders, to be killed and recreated in self.update_disabled_buttons_and_text().
            #   This it due to the image switch depending on the cat's status, and the location switch the close button
            #    If you can think of a better way to do this, please fix!
            self.update_disabled_buttons_and_text()

    def update_disabled_buttons_and_text(self):

        """Sets which tab buttons should be disabled. This is run when the cat is switched. """
        if self.the_cat.moons == 0:
            self.accessories_tab_button.disable()
        else:
            self.accessories_tab_button.enable()
        if self.open_tab is None:
            pass
        elif self.open_tab == 'relations':
            if self.the_cat.dead:
                self.see_relationships_button.disable()
            else:
                self.see_relationships_button.enable()
        elif self.open_tab == 'personal':
            if self.the_cat.dead:
                self.change_adoptive_parent_button.disable()
            else:
                self.change_adoptive_parent_button.enable()
            if self.the_cat.age not in ['young adult', 'adult', 'senior adult', 'senior']:
                self.choose_mate_button.disable()
            else:
                self.choose_mate_button.enable()
            # Roles Tab
            if _ww_role_group(self.the_cat, game) is None:
                self.manage_roles.disable()
            else:
                self.manage_roles.enable()
            if self.the_cat.dead or not self.the_cat.status.rank.is_any_apprentice_rank() or (not self.the_cat.status.alive_in_your_cat_group):
                self.change_mentor_button.disable()
            else:
                self.change_mentor_button.enable()
            # Button to trans or cis the cats.
            if self.the_cat.gender == 'male' and self.the_cat.genderalign == 'male':
                self.cis_trans_button.set_text('Set trans female')
            elif self.the_cat.gender == 'female' and self.the_cat.genderalign == 'female':
                self.cis_trans_button.set_text('Set trans male')
            elif self.the_cat.genderalign in ['trans female', 'trans male']:
                self.cis_trans_button.set_text('Set nonbinary')
            elif self.the_cat.genderalign not in ['female', 'trans female', 'male', 'trans male']:
                self.cis_trans_button.set_text('Set cis')
            elif self.the_cat.gender == 'male' and self.the_cat.genderalign == 'female':
                self.cis_trans_button.set_text('Set cis')
            elif self.the_cat.gender == 'female' and self.the_cat.genderalign == 'male':
                self.cis_trans_button.set_text('Set cis')
            elif self.the_cat.genderalign:
                self.cis_trans_button.set_text('Set cis')
            else:
                self.cis_trans_button.set_text('Set cis')
                self.cis_trans_button.disable()
        elif self.open_tab == 'your tab':
            from wilder_worlds_core.feature_ui import button as action_button
            for old in (self.request_apprentice_button, self.gift_accessory_button):
                if old:
                    old.kill()
            self.request_apprentice_button = action_button(None, (313, 470, 172, 34), 'Request apprentice', tooltip='You will be more likely to receive an apprentice.')
            self.request_apprentice_button.disable()
            if self.the_cat.status.rank in (CatRank.LEADER, CatRank.DEPUTY, CatRank.WARRIOR, CatRank.MEDIATOR, CatRank.MEDICINE_CAT, CatRank.QUEEN) and (not self.the_cat.dead) and self.the_cat.status.alive_in_your_cat_group:
                self.request_apprentice_button.enable()
            self.gift_accessory_button = action_button(None, (313, 470, 172, 34), 'Give a gift', tooltip=None)
            if self.the_cat.moons > 0 and (not self.the_cat.dead) and (not self.the_cat.status.is_outsider) and (len(self.cat_inventory) > 0):
                self.gift_accessory_button.enable()
            else:
                self.gift_accessory_button.disable()
            if switch_get_value(Switch.request_apprentice):
                self.request_apprentice_button.disable()
            active = []
            for option in (self.gift_accessory_button, self.request_apprentice_button):
                if option.is_enabled:
                    active.append(option)
                else:
                    option.hide()
            for index, option in enumerate(active):
                option.set_relative_position(ui_scale_offset((313, 519 - len(active) * 19 + index * 38)))
        elif self.open_tab == 'dangerous':
            if self.exile_cat_button:
                self.exile_cat_button.kill()
                self.exile_layer.kill()
            self.exile_cat_button = UISurfaceImageButton(ui_scale(pygame.Rect((578, 450), (172, 36))), '', get_button_dict(ButtonStyles.LADDER_TOP, (172, 36)), object_id='@buttonstyles_ladder_top', tool_tip_text='screens.profile.exile_guide_tooltip' if self.the_cat.dead and game.clan.instructor.ID == self.the_cat.ID else 'screens.profile.exile_tooltip' if not self.the_cat.dead else None, starting_height=2, manager=MANAGER)
            text = 'screens.profile.exile'
            # SET ACCORDING TO DEATH STATE
            if self.the_cat.dead:
                if self.the_cat.ID in [game.clan.instructor.ID, game.clan.demon.ID]:
                    text = 'screens.profile.follow'
                    if self.the_cat == game.clan.instructor:
                        layer = self.sc
                    else:
                        layer = self.df
                else:
                    text = 'screens.profile.exile_df'
                    layer = self.df
                    if self.the_cat.status.group == CatGroup.DARK_FOREST:
                        text = 'screens.profile.send_ur'
                        layer = self.ur
                    elif self.the_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
                        text = 'screens.profile.guide_sc'
                        layer = self.sc
                self.exile_layer = UIModifiedImage(ui_scale(pygame.Rect((578, 450), (172, 46))), pygame.transform.scale(layer, ui_scale_dimensions((172, 46))), starting_height=2)
            self.exile_cat_button.set_text(text)
            if not self.the_cat.status.alive_in_player_clan:
                self.exile_cat_button.disable()
            if self.the_cat.dead:
                self.exile_cat_button.enable()
                self.exile_cat_button.join_focus_sets(self.exile_layer)
                if self.the_cat.ID == game.clan.instructor.ID and game.clan.followingsc or (self.the_cat.ID == game.clan.demon.ID and (not game.clan.followingsc)):
                    self.exile_cat_button.disable()
                # OTHER BUTTON STATES
                self.leave_clan_button.hide()
                self.kill_cat_button.disable()
                # if the cat is dead, then we remove the leave_clan button and change the destroy_acc button's anchor
                if self.leave_clan_button:
                    self.leave_clan_button.kill()
                if self.the_cat.ID != game.clan.your_cat.ID:
                    self.murder_cat_button.hide()
                    if self.join_df_button:
                        self.join_df_button.hide()
                    if self.exit_df_button:
                        self.exit_df_button.hide()
                    self.affair_button.hide()
                else:
                    self.murder_cat_button.show()
                    if self.join_df_button:
                        self.join_df_button.show()
                    if self.exit_df_button:
                        self.exit_df_button.show()
                    if game.clan.your_cat.dead or game.clan.your_cat.status.is_outsider:
                        self.murder_cat_button.disable()
                        if self.join_df_button:
                            self.join_df_button.disable()
                        if self.exit_df_button:
                            self.exit_df_button.disable()
                    self.affair_button.show()
                if game.clan.your_cat.status.rank == CatRank.KITTEN:
                    if self.join_df_button:
                        self.join_df_button.hide()
                    elif self.exit_df_button:
                        self.exit_df_button.hide()
                    if self.affair_button:
                        self.affair_button.hide()
            else:
                # killing allowed if alive
                self.kill_cat_button.enable()
                # no exile allowed if not in a clan
                # LG edit
                if self.the_cat.moons < 1:
                    self.exile_cat_button.disable()
                    self.leave_clan_button.disable()
                if self.the_cat.ID != game.clan.your_cat.ID:
                    self.murder_cat_button.hide()
                    if self.join_df_button:
                        self.join_df_button.hide()
                    if self.exit_df_button:
                        self.exit_df_button.hide()
                    self.affair_button.hide()
                else:
                    self.murder_cat_button.show()
                    if self.join_df_button:
                        self.join_df_button.show()
                    if self.exit_df_button:
                        self.exit_df_button.show()
                    self.affair_button.show()
            # SET EXILE BUTTON TEXT
            self.exile_cat_button.set_text(text)
            if self.affair_button.visible:
                from scripts.screens.AffairScreen import AffairScreen
                if (self.the_cat is not game.clan.your_cat or self.the_cat.dead
                        or self.the_cat.moons < 12 or not self.affair_button.is_enabled
                        or not AffairScreen.get_valid_cats(self)):
                    self.affair_button.disable()
                    self.affair_button.hide()
            if self.exit_df_button and not self.exit_df_button.is_enabled:
                self.exit_df_button.hide()
        # LG TABS
        elif self.open_tab == 'accessories':
            for i in self.cat_list_buttons:
                self.cat_list_buttons[i].kill()
            for i in self.accessory_buttons:
                self.accessory_buttons[i].kill()
            if get_clan_setting('all accessories'):
                self.delete_accessory.disable()
            else:
                self.delete_accessory.enable()
            self.open_accessories()
        elif self.open_tab == 'history':
            if self.open_sub_tab == switch_get_value(Switch.favorite_sub_tab):
                self.fav_tab.show()
                self.not_fav_tab.hide()
            else:
                self.fav_tab.hide()
                self.not_fav_tab.show()
            if self.open_sub_tab == 'life events':
                self.sub_tab_1.disable()
                self.sub_tab_2.enable()
                self.history_text_box.kill()
                self.history_text_box = UITextBoxTweaked((self.get_all_history_text() or 'No recorded life events.'), ui_scale(pygame.Rect((100, 473), (600, 149))), object_id='#text_box_26_horizleft_pad_10_14', line_spacing=1, manager=MANAGER)
                self.no_moons.kill()
                self.show_moons.kill()
                self.no_moons = UIImageButton(ui_scale(pygame.Rect((52, 514), (34, 34))), '', object_id='@unchecked_checkbox', tool_tip_text='screens.profile.show_moons_tooltip', manager=MANAGER)
                self.show_moons = UIImageButton(ui_scale(pygame.Rect((52, 514), (34, 34))), '', object_id='@checked_checkbox', tool_tip_text='screens.profile.no_moons_tooltip', manager=MANAGER)
                if switch_get_value(Switch.show_history_moons):
                    self.no_moons.kill()
                else:
                    self.show_moons.kill()
            # History Tab:
            # show/hide fav tab star
            elif self.open_sub_tab == 'user notes':
                self.sub_tab_1.enable()
                self.sub_tab_2.disable()
                if self.history_text_box:
                    self.history_text_box.kill()
                    self.no_moons.kill()
                    self.show_moons.kill()
                if self.save_text:
                    self.save_text.kill()
                if self.notes_entry:
                    self.notes_entry.kill()
                if self.edit_text:
                    self.edit_text.kill()
                if self.display_notes:
                    self.display_notes.kill()
                if self.help_button:
                    self.help_button.kill()
                self.help_button = UIImageButton(ui_scale(pygame.Rect((52, 584), (34, 34))), '', object_id='#help_button', manager=MANAGER, tool_tip_text='screens.profile.text_entry_help_tooltip')
                if self.editing_notes is True:
                    self.save_text = UIImageButton(ui_scale(pygame.Rect((52, 514), (34, 34))), '', object_id='@unchecked_checkbox', tool_tip_text='screens.profile.text_entry_save_tooltip', manager=MANAGER)
                    self.notes_entry = pygame_gui.elements.UITextEntryBox(ui_scale(pygame.Rect((100, 473), (600, 149))), initial_text=self.user_notes, object_id='#text_box_26_horizleft_pad_10_14', manager=MANAGER)
                else:
                    self.edit_text = UIImageButton(ui_scale(pygame.Rect((52, 514), (34, 34))), '', object_id='@checked_checkbox_smalltooltip', tool_tip_text='screens.profile.text_entry_edit_tooltip', manager=MANAGER)
                    notes = self.user_notes if self.user_notes is not None else 'screens.profile.user_notes'
                    self.display_notes = UITextBoxTweaked(_ww_notes_runtime.display(game, self.the_cat, notes), ui_scale(pygame.Rect((100, 473), (600, 149))), object_id='#text_box_26_horizleft_pad_10_14', line_spacing=1, manager=MANAGER)
        _ww_notes_import.attach(self)
        _ww_gathering_profile.buttons(self, game)
        # Conditions Tab
        if self.open_tab == 'personal' and self._ww_settings_cat is not self.the_cat:
            _ww_embers_ui.profile_close(self)
            _ww_embers_ui.profile_button(self, game)
            self._ww_settings_cat = self.the_cat
        _ww_embers_ui.profile_refresh(self, game)
        _ww_spirit_presence.profile_refresh(self, game)
        if self.open_tab == 'personal':
            from wilder_worlds_core.profile_panels import refresh_settings
            refresh_settings(self)
        button = getattr(self, 'leave_clan_button', None)
        if button is not None and button.alive() and (not _ww_departure_permitted(self.the_cat, game.clan)):
            button.disable()

    def close_current_tab(self):
        """Closes current tab."""
        _ww_embers_ui.profile_close(self)
        _ww_remembrance_ui.close(self)
        _ww_notes_import.close(self)

        from integration.core_features.timeline_ui import close
        close(self)
        if self.open_tab is None:
            pass
        elif self.open_tab == 'relations':
            self.family_tree_button.kill()
            self.see_relationships_button.kill()
        elif self.open_tab == 'personal':
            from wilder_worlds_core.profile_panels import close_settings
            close_settings(self)
        elif self.open_tab == 'health':
            from wilder_worlds_core.profile_panels import close_health_tab
            close_health_tab(self)
        elif self.open_tab == 'dangerous':
            self.kill_cat_button.kill()
            self.exile_cat_button.kill()
            self.murder_cat_button.kill()
            if self.join_df_button:
                self.join_df_button.kill()
            if self.exit_df_button:
                self.exit_df_button.kill()
            self.affair_button.kill()
            self.leave_clan_button.kill()
            if hasattr(self, 'exile_layer'):
                self.exile_layer.kill()
        elif self.open_tab == 'history':
            for field in ('backstory_background', 'sub_tab_1', 'sub_tab_2', 'sub_tab_3', 'sub_tab_4',
                          'fav_tab', 'not_fav_tab', 'edit_text', 'save_text', 'notes_entry',
                          'display_notes', 'help_button', 'history_text_box', 'show_moons', 'no_moons'):
                control = getattr(self, field, None)
                if control is not None:
                    control.kill()
                    setattr(self, field, None)
        elif self.open_tab == 'accessories':
            self.backstory_background.kill()
            for i in self.cat_list_buttons:
                self.cat_list_buttons[i].kill()
            for i in self.accessory_buttons:
                self.accessory_buttons[i].kill()
            self.next_page_button.kill()
            self.previous_page_button.kill()
            self.clear_accessories.kill()
            self.delete_accessory.kill()
            self.search_bar_image.kill()
            self.search_bar.kill()
        elif self.open_tab == 'your tab':
            if self.request_apprentice_button:
                self.request_apprentice_button.kill()
            if self.gift_accessory_button:
                self.gift_accessory_button.kill()
        self.open_tab = None

    # ---------------------------------------------------------------------------- #
    #                               cat platforms                                  #
    # ---------------------------------------------------------------------------- #
    def get_platform(self):
        the_cat = Cat.all_cats.get(switch_get_value(Switch.cat), game.clan.instructor)
        light_dark = 'light'
        if game_setting_get('dark mode'):
            light_dark = 'dark'
        available_biome = ['Forest', 'Mountainous', 'Plains', 'Beach']
        biome = game.clan.biome if not game.clan.override_biome else game.clan.override_biome
        if biome not in available_biome:
            biome = available_biome[0]
        if the_cat.age == 'newborn' or the_cat.not_working():
            biome = 'nest'
        biome = biome.lower()
        platformsheet = pygame.image.load('resources/images/platforms.png').convert_alpha()
        order = ['beach', 'forest', 'mountainous', 'nest', 'plains', 'SC/DF']
        biome_platforms = platformsheet.subsurface(pygame.Rect(0, order.index(biome) * 70, 640, 70)).convert_alpha()
        biome_platforms = platformsheet.subsurface(pygame.Rect(0, order.index(biome) * 70, 640, 70)).convert_alpha()
        offset = 0
        if light_dark == 'light':
            offset = 80
        if the_cat.status.group == CatGroup.DARK_FOREST:
            biome_platforms = platformsheet.subsurface(pygame.Rect(0, order.index('SC/DF') * 70, 640, 70))
            return pygame.transform.scale(biome_platforms.subsurface(pygame.Rect(0 + offset, 0, 80, 70)), (240, 210))
        elif the_cat.dead or game.clan.instructor.ID == the_cat.ID:
            biome_platforms = platformsheet.subsurface(pygame.Rect(0, order.index('SC/DF') * 70, 640, 70))
            return pygame.transform.scale(biome_platforms.subsurface(pygame.Rect(160 + offset, 0, 80, 70)), (240, 210))
        else:
            biome_platforms = platformsheet.subsurface(pygame.Rect(0, order.index(biome) * 70, 640, 70)).convert_alpha()
            season_x = {'greenleaf': 0 + offset, 'leaf-bare': 160 + offset, 'leaf-fall': 320 + offset, 'newleaf': 480 + offset}
            return pygame.transform.scale(biome_platforms.subsurface(pygame.Rect(season_x.get(game.clan.current_season.lower(), season_x['greenleaf']), 0, 80, 70)), (240, 210))

    def get_dead_cat_talk(self):

        """ determining placing the talk button for dead cats """
        # you SC
        sc_talk = df_talk = game.clan.your_cat.status.group == CatGroup.STARCLAN and self.the_cat.status.group == CatGroup.STARCLAN or (self.the_cat.status.group == CatGroup.STARCLAN and game.clan.your_cat.skills.meets_skill_requirement(SkillPath.STAR)) or (game.clan.your_cat.status.group == CatGroup.STARCLAN and self.the_cat.skills.meets_skill_requirement(SkillPath.STAR))
        df_talk = game.clan.your_cat.status.group == CatGroup.DARK_FOREST and self.the_cat.status.group == CatGroup.DARK_FOREST or (self.the_cat.status.group == CatGroup.DARK_FOREST and game.clan.your_cat.skills.meets_skill_requirement(SkillPath.DARK)) or (game.clan.your_cat.status.group == CatGroup.DARK_FOREST and self.the_cat.skills.meets_skill_requirement(SkillPath.DARK))
        ur_talk = game.clan.your_cat.status.group == CatGroup.DARK_FOREST and self.the_cat.status.group == CatGroup.DARK_FOREST or (self.the_cat.status.group == CatGroup.DARK_FOREST and game.clan.your_cat.skills.meets_skill_requirement(SkillPath.DARK)) or (game.clan.your_cat.status.group == CatGroup.DARK_FOREST and self.the_cat.skills.meets_skill_requirement(SkillPath.DARK))
        if self.the_cat.status.group == CatGroup.STARCLAN or game.clan.your_cat.status.group == CatGroup.STARCLAN:
            if not sc_talk:
                return False
            else:
                return True
        if self.the_cat.status.group == CatGroup.UNKNOWN_RESIDENCE or game.clan.your_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
            if not ur_talk:
                return False
            else:
                return True
        if self.the_cat.status.group == CatGroup.DARK_FOREST or game.clan.your_cat.status.group == CatGroup.DARK_FOREST:
            if not df_talk:
                return False
            else:
                return True

    def build_inventory(self, event):


        """
        Puts together the accessory inventory
        """
        b_data = event.ui_element.blit_data[1]
        b_2data = []
        pos_x = 2
        pos_y = 125
        for b in self.accessory_buttons.values():
            b_2data.append(b.blit_data[1])
        if b_data in b_2data:
            value = b_2data.index(b_data)
            self.generate_inventory(value, pos_x, pos_y)
        self.clear_profile()
        self.build_profile()

    def inventory_display(self, cat, accessory, pos_x, pos_y):


        """
        Creates the individual accessory buttons
        """
        if accessory in cat.pelt.accessory:
            button_id = '#fav_marker'
        else:
            button_id = '#blank_button'
        self.accessory_buttons[str(accessory) + '_select'] = UIImageButton(ui_scale(pygame.Rect((100 + pos_x, 365 + pos_y), (50, 50))), '', object_id=button_id)
        if game_setting_get('lifegen_sprite_changes'):
            all_accs = Pelt.all_lifegen_accessories
        else:
            all_accs = Pelt.all_clangen_accessories
        if accessory in all_accs:
            acc_sprite = generate_sprite(self.the_cat, only_accessory=True, accessory_to_render=accessory)
            self.cat_list_buttons[str(cat) + str(accessory) + '_sprite'] = pygame_gui.elements.UIImage(ui_scale(pygame.Rect((100 + pos_x, 365 + pos_y), (50, 50))), acc_sprite, manager=MANAGER)

    def generate_inventory(self, value, pos_x, pos_y):


        """
        Puts together the inventory structure.
        """
        # Preparing buttons
        n = value
        if n >= len(self.accessories_list):
            return
        if self.accessories_list[n] in self.the_cat.pelt.accessory:
            self.the_cat.pelt.accessory = tuple((accessory for accessory in self.the_cat.pelt.accessory if accessory != self.accessories_list[n]))
        else:
            self.the_cat.pelt.accessory = self.the_cat.pelt.accessory + (self.accessories_list[n],)
        self.the_cat.pelt.rebuild_sprite = True
        for acc in self.accessory_buttons:
            self.accessory_buttons[acc].kill()
        for acc in self.cat_list_buttons:
            self.cat_list_buttons[acc].kill()
        self.accessory_buttons = {}
        self.cat_list_buttons = {}
        self.accessories_list = []
        start_index = self.page * 18
        end_index = start_index + 18
        inventory_len = 0
        new_inv = []
        if self.search_bar.get_text() in ['', 'search']:
            inventory_len = len(self.cat_inventory)
            new_inv = self.cat_inventory
        else:
            for ac in self.cat_inventory:
                if self.search_bar.get_text().lower() in ac.lower():
                    inventory_len += 1
                    new_inv.append(ac)
        self.max_pages = math.ceil(inventory_len / 18)
        if self.max_pages == 1 or self.max_pages == 0:
            self.previous_page_button.disable()
            self.next_page_button.disable()
        if self.page == 0:
            self.previous_page_button.disable()
        if self.cat_inventory:
            for a, accessory in enumerate(new_inv[start_index:min(end_index, inventory_len + start_index)], start=start_index):
                if self.search_bar.get_text() in ['', 'search'] or self.search_bar.get_text().lower() in accessory.lower():
                    self.inventory_display(self.the_cat, accessory, pos_x, pos_y)
                    self.accessories_list.append(accessory)
                    pos_x += 68
                    if pos_x >= 550:
                        pos_x = 2
                        pos_y += 73

    def validate_insult(self, cat_to, cat_from):
        if _ww_spirit_presence.conversation(cat_to, cat_from):
            return False
        if not self.validate_talk(cat_to, cat_from):
            return False
        if cat_to.dead:
            return False
        return True

    def validate_flirt(self, cat_to, cat_from):
        if _ww_spirit_presence.conversation(cat_to, cat_from):
            return False
        if not self.validate_talk(cat_to, cat_from):
            return False
        if cat_to.dead:
            return False
        if not _ww_young.flirt_allowed(cat_to, cat_from):
            return False
        return True

    def validate_talk(self, cat_to, cat_from):
        if _ww_spirit_presence.conversation(cat_to, cat_from):
            return False
        if cat_to.moons < 0:
            return False
        if cat_to.dead:
            if not cat_from.dead:
                # newborns are too young to hold a conversation with the dead
                if cat_from.age == CatAge.NEWBORN:
                    return False
                if cat_to.status.group == CatGroup.STARCLAN and (not cat_from.skills.meets_skill_requirement(SkillPath.STAR)):
                    return False
                if cat_to.status.group == CatGroup.DARK_FOREST and (not cat_from.skills.meets_skill_requirement(SkillPath.DARK)) and (not cat_from.joined_df):
                    return False
                if cat_to.status.group == CatGroup.UNKNOWN_RESIDENCE and (not cat_from.skills.meets_skill_requirement(SkillPath.GHOST)):
                    return False
        else:
            if cat_from.status.group.is_any_clan_group() and cat_to.status.group_ID != cat_from.status.group_ID:
                return False
            # LG: outsider players (kittypet/loner/rogue) can only talk to
            # cats in their own group
            outsider_groups = (CatGroup.HOUSEHOLD, CatGroup.LONER_GROUP, CatGroup.ROGUE_GROUP)
            if cat_from.status.group in outsider_groups and cat_to.status.group != cat_from.status.group:
                return False
        return True

    def on_use(self):
        super().on_use()
        if self.search_bar:
            if self.search_bar.is_focused and self.search_bar.get_text() == 'search':
                self.search_bar.set_text('')
                self.page = 0
                if self.page == 0 and (self.max_pages == 1 or self.max_pages == 0):
                    self.previous_page_button.disable()
                    self.next_page_button.disable()
                elif self.page == 0:
                    self.previous_page_button.disable()
                    self.next_page_button.enable()
                elif self.page == self.max_pages - 1:
                    self.previous_page_button.enable()
                    self.next_page_button.disable()
                else:
                    self.previous_page_button.enable()
                    self.next_page_button.enable()
            elif self.search_bar.get_text() != self.previous_search_text:
                self.page = 0
                if self.cat_list_buttons:
                    for i in self.cat_list_buttons:
                        self.cat_list_buttons[i].kill()
                    for i in self.accessory_buttons:
                        self.accessory_buttons[i].kill()
                self.open_accessories()
                if self.page == 0 and self.max_pages in [0, 1]:
                    self.previous_page_button.disable()
                    self.next_page_button.disable()
                elif self.page == 0:
                    self.previous_page_button.disable()
                    self.next_page_button.enable()
                elif self.page == self.max_pages - 1:
                    self.previous_page_button.enable()
                    self.next_page_button.disable()
                else:
                    self.previous_page_button.enable()
                    self.next_page_button.enable()
                self.previous_search_text = self.search_bar.get_text()

    def _ww_embers_war_column2(self, the_cat):
        from expansions.echoes_and_embers.training import profile
        return profile(self._ww_embers_native_column2(the_cat), the_cat)

    def generate_column2(self, the_cat):
        """Generate the right column information"""
        from expansions.echoes_and_embers.war_profile import profile

        if the_cat is not game.clan.your_cat:
            from expansions.echoes_and_embers.profile_roles import witnessed
            text = self._ww_embers_native_column2(the_cat)
            if the_cat.dead:
                text = profile(text, the_cat)
            return witnessed(text, game.clan.your_cat, the_cat, Cat.all_cats)
        return profile(self._ww_embers_war_column2(the_cat), the_cat)

    def display_change_prepare_rebuild(self, state):
        state['ww_notes_import'] = _ww_notes_import.capture_display(self)
        state['ww_life_history'] = _ww_remembrance_ui.capture_display(self)
        state['ww_knowledge'] = _ww_personal_knowledge.capture_knowledge_display(self)
        from integration.core_features.feelings_ui import capture_display_state
        from integration.core_features.name_inspiration_ui import capture_display_draft
        draft = capture_display_draft(self)
        if draft is not None:
            state['ww_name_draft'] = draft
        timeline = getattr(self, '_ww_timeline', None)
        if timeline is not None and timeline.alive():
            state['ww_timeline'] = (self.the_cat.ID, self.open_sub_tab, timeline.reading_state())
        state['ww_feelings'] = capture_display_state(self)
        state['ww_gathering_profile'] = _ww_gathering_profile.capture_display(self, game)
        from integration.core_features.journal_ui import capture_display as capture_journal
        journal = capture_journal(self)
        if journal is not None:
            state['ww_profile_journal'] = (self.the_cat.ID, self.open_sub_tab, journal)

    def display_change_rebuild(self, state):
        from integration.core_features.feelings_ui import restore_display_state
        from integration.core_features.name_inspiration_ui import restore_display_draft
        from integration.core_features.timeline_ui import TimelineWindow
        self.screen_switches()
        restore_display_draft(self, state.get('ww_name_draft'))
        timeline = state.get('ww_timeline')
        if timeline is not None and self.the_cat.ID == timeline[0]:
            self.open_sub_tab = timeline[1]
            self.toggle_history_tab(sub_tab_switch=True)
            self._ww_timeline = TimelineWindow(self, resume=timeline[2])
        journal = state.get('ww_profile_journal')
        if journal is not None and self.the_cat.ID == journal[0]:
            from integration.core_features.journal_ui import restore_display as restore_journal
            if journal[2][-1] == 'sub_tab_4':
                self.open_sub_tab = journal[1]
                self.toggle_history_tab(sub_tab_switch=True)
            restore_journal(self, journal[2])
        restore_display_state(self, state.get('ww_feelings'))
        _ww_notes_import.restore_display(self, state.get('ww_notes_import'))
        _ww_remembrance_ui.restore_display(self, game, state.get('ww_life_history'))
        _ww_personal_knowledge.restore_knowledge_display(self, game, state.get('ww_knowledge'))
        _ww_gathering_profile.restore_display(self, game, state.get('ww_gathering_profile'))

    def get_backstory_text(self):
        """
        returns the backstory blurb
        """
        from expansions.echoes_and_embers.stolen_kits import background
        from html import escape
        text = background(self.the_cat, game.clan.your_cat)
        return escape(text) if text is not None else self._ww_before_stolen_background()
from integration.core_features.abilities_ui import install as _ww_core_abilities_ui
_ww_core_abilities_ui(ProfileScreen)
from integration.core_features.interaction_native import install_profile as _ww_context_install
_ww_context_install(ProfileScreen)
from integration.core_features.thought_native import install_profile as _ww_core_thought_profile
_ww_core_thought_profile(ProfileScreen, game)
from expansions.interwoven_fates.ui import install_profile as _ww_interwoven_profile
_ww_interwoven_profile(ProfileScreen)
from wilder_worlds_core.leader_lives import counter as _ww_leader_counter, notice as _ww_leader_notice
from expansions.beneath_silverpelt.conversations import install_profile as _ww_silverpelt_conversations_install
_ww_silverpelt_conversations_install(ProfileScreen, game)
from wilder_worlds_core.moonplace_visits import available as _ww_moonplace_available
from integration.core_features.dialogue_prior_flirt_contact import install as _ww_install_prior_flirt_contact
from scripts.events_module.dialogue.dialogue import Dialogue as _ww_prior_contact_dialogue
from scripts.cat.cats import Cat as _ww_prior_contact_cat
from scripts.game_structure import game as _ww_prior_contact_game
_ww_install_prior_flirt_contact(ProfileScreen, _ww_prior_contact_dialogue, _ww_prior_contact_game, _ww_prior_contact_cat)
from wilder_worlds_core import personal_knowledge_ui as _ww_personal_knowledge
from integration.core_features.spend_time_ui import install as _ww_install_spend_time
_ww_install_spend_time(ProfileScreen)
from expansions.interwoven_fates.flirt_ui import install_profile as _ww_install_flirt_ui
_ww_install_flirt_ui(ProfileScreen)
from wilder_worlds_core import favorites as _ww_favorites
from wilder_worlds_core.hearing_jurisdiction import current_group as _ww_story_residence
from wilder_worlds_core.player_clan import eligible_storyteller as _ww_eligible_storyteller
from wilder_worlds_core.hearing_jurisdiction import current_group as _ww_clearing_residence
from wilder_worlds_core.player_clan import eligible_mediator as _ww_eligible_mediator
from wilder_worlds_core.den_navigation import profile_den as _ww_profile_den
from wilder_worlds_core.den_navigation import open_profile_den as _ww_open_profile_den
from wilder_worlds_core.role_management import role_group as _ww_role_group
from wilder_worlds_core.nursery_activities import caretaker_group as _ww_nursery_group
from wilder_worlds_core.nursery_activities import caretaker_available as _ww_caretaker_available
from wilder_worlds_core.moonplace_visits import profile_kind as _ww_moonplace_kind
from wilder_worlds_core.withheld_insult import install as _ww_install_withheld_insult
from scripts.events_module.dialogue.dialogue import Dialogue as _ww_withheld_dialogue
_ww_install_withheld_insult(ProfileScreen, _ww_withheld_dialogue, game, Cat)
from wilder_worlds_core.sheltered_bonds import install_profile as _ww_install_shelter_bonds
_ww_install_shelter_bonds(ProfileScreen, game, Cat)
from expansions.echoes_and_embers.vengeance_aid_presence import install_profile as _ww_aid_install_profile
_ww_aid_install_profile(ProfileScreen, game)
from wilder_worlds_core import leader_privacy as _ww_leader_privacy
from wilder_worlds_core.allegiance_ui import open_window as _ww_allegiance_window
from wilder_worlds_core.profile_tools_ui import install as _ww_profile_tools_install
_ww_profile_tools_install(ProfileScreen, game)
from wilder_worlds_core.partner_kits import living_mates as _ww_affair_living_mates
from wilder_worlds_core import name_controls as _ww_name_controls
_ww_name_controls.install_profile(ProfileScreen)
from wilder_worlds_core.unknown_parents import profile_parents as _ww_profile_parent_nodes
from wilder_worlds_core.unknown_parents import profile_names as _ww_profile_names
from wilder_worlds_core import relationship_knowledge as _ww_relationship_knowledge

# Original LifeGen notes for source that has since changed.
#     object_id="@buttonstyles_squoval",
#     anchors={
#         "centerx": "centerx"
#     }
# )
# self.profile_elements["joinclan"].enable()
# This will be overwritten in update_disabled_buttons_and_text()
# tracks the position of the detail boxes
# forgive me. Since I don't know how else to do this,
# we just kind of brute-force it
# Adjust the page number if it somehow goes out of range.
# Disable the arrow buttons
# Background Box
# Save what is previously open, for toggle purposes.
# This closes the current tab, so only one can be open as a time
# Save what is previously open, for toggle purposes.
# This closes the current tab, so only one can be open as a time
# Dangerous Tab
# EXILE BUTTON RESET

from wilder_worlds_core.name_cards import current_thought_names as _ww_current_thought_names
