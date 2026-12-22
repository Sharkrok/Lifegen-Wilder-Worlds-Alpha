from wilder_worlds_core import hub_ui as _ww_camp_weather
from expansions.the_warriors_path import native_duty as _ww_tick_duty
import random
import traceback
from copy import deepcopy
import pygame
import pygame_gui
from pygame_gui.core import ObjectID
from scripts.cat.cats import Cat
from scripts.game_structure import image_cache, constants
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure import game
from ..ui.elements.sprite_button import UISpriteButton
from ..ui.elements.image_button import UIImageButton
from ..ui.elements.surface_image_button import UISurfaceImageButton
from ..ui.scale import ui_scale, ui_scale_dimensions, ui_scale_value
from .Screens import Screens
from .enums import GameScreen
from ..clan_package.settings import get_clan_setting
from ..clan_package.settings.clan_settings import switch_clan_setting
from ..game_structure.game.switches import switch_set_value, Switch
from ..cat.enums import CatRank, CatAge, CatGroup
from ..ui.elements.save_button import UISaveButton
from ..ui.generate_button import ButtonStyles, get_button_dict
from scripts.lifegen_utility import assign_new_bg, get_current_camp

class CampSaveButton(UISaveButton):
    DIMENSIONS = (136, 36)

class ClanScreen(Screens):
    max_sprites_displayed = 400  # we don't want 100,000 sprites rendering at once. 400 is enough.
    cat_buttons = []

    def __init__(self, name=None):
        super().__init__(name)
        self.cats_in_camp = []
        self.taken_spaces = {}
        self.show_den_text = None
        self.app_den_label = None
        self.clearing_label = None
        self.nursery_label = None
        self.elder_den_label = None
        self.med_den_label = None
        self.leader_den_label = None
        self.warrior_den_label = None
        self.layout = None

    def on_use(self):
        if not get_clan_setting('backgrounds'):
            self.set_bg(None)
        super().on_use()
        from wilder_worlds_core.feature_routes import dispatch
        dispatch('clan-screen.campaign-attach', self)

    def handle_event(self, event):
        if _ww_childhood_ui.handle(self, event):
            return
        from wilder_worlds_core.feature_routes import dispatch
        if dispatch('clan-screen.campaign-handle', self, event):
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            self.mute_button_pressed(event)
            if event.ui_element == self.save_button.unsaved_state:
                self.save_button.save_game(current_screen=self)
            if event.ui_element in self.cat_buttons:
                switch_set_value(Switch.cat, event.ui_element.return_cat_id())
                self.change_screen(GameScreen.PROFILE)
            if event.ui_element == self.med_den_label:
                self.change_screen(GameScreen.MED_DEN)
            if event.ui_element == self.clearing_label:
                self.change_screen(GameScreen.MEDIATION)
            if event.ui_element == self.warrior_den_label:
                self.change_screen(GameScreen.WARRIOR_DEN)
            if event.ui_element == self.leader_den_label:
                self.change_screen(GameScreen.LEADER_DEN)
            else:
                self.menu_button_pressed(event)
        elif event.type == pygame.KEYDOWN and game_setting_get('keybinds'):
            if event.key == pygame.K_RIGHT:
                self.change_screen(GameScreen.LIST)
            elif event.key == pygame.K_LEFT:
                self.change_screen(GameScreen.EVENTS)
            elif event.key == pygame.K_SPACE:
                self.save_button.save_game(current_screen=self)

    def screen_switches(self):
        super().screen_switches()
        self.show_mute_buttons()
        self.update_camp_bg()
        switch_set_value(Switch.cat, None)
        if game.clan.your_cat.status.group == CatGroup.HOUSEHOLD:
            current_bg = game.clan.household_bg
        elif game.clan.your_cat.status.group == CatGroup.LONER_GROUP:
            current_bg = game.clan.loner_group_bg
        elif game.clan.your_cat.status.group == CatGroup.ROGUE_GROUP:
            current_bg = game.clan.rogue_group_bg
        else:
            _, current_bg = get_current_camp()
        biome, current_bg = _ww_camp_art(game.clan, current_bg)
        if biome + current_bg in constants.LAYOUTS:
            self.layout = constants.LAYOUTS[biome + current_bg]
        else:
            self.layout = constants.LAYOUTS['default']
        if 'cat_shading' not in self.layout:
            self.layout['cat_shading'] = constants.LAYOUTS['default']['cat_shading']
        self.choose_cat_positions()
        den_labels = self._create_den_labels()
        if not game.clan.your_cat.status.group.is_any_clan_group():
            den_labels = (self.leader_den_label,) if _ww_pending_exile_choice(game) else ()
        self.save_button = CampSaveButton(position=(332, 640))
        self.update_buttons_and_text()
        self.set_disabled_menu_buttons(['camp_screen'])
        # LG EDIT
        self.update_heading_text(game.clan.your_cat.status.get_group_heading_text())
        # ---
        self.show_menu_buttons()
        Screens.menu_buttons['back_to_camp'].hide()
        from wilder_worlds_core.camp_spacing import separate
        separate(self, biome + current_bg, den_labels)
        self.cats_in_camp = [cat for cat in self.cats_in_camp if cat.ID in self.taken_spaces]
        # Creates and places the cat sprites.
        self.cat_buttons = []  # To contain all the buttons.
        # We have to convert the positions to something pygame_gui buttons will understand
        # This should be a temp solution. We should change the code that determines positions.
        i = 0
        all_positions = list(self.taken_spaces.values())
        used_positions = all_positions.copy()
        layers = []
        for x in self.cats_in_camp:
            layers.append(2)
            place = self.taken_spaces[x.ID]
            layers[-1] += all_positions.count(place) - used_positions.count(place)
            used_positions.remove(place)
            try:
                image = x.sprite.convert_alpha()
                try:
                    blend_layer = self.game_bgs[self.active_bg].subsurface(ui_scale(pygame.Rect(tuple(x.placement), (50, 50)))).convert_alpha()
                    blend_layer = pygame.transform.box_blur(blend_layer, self.layout['cat_shading']['blur'])
                except ValueError:
                    print('LG PRINT: ValueError:', x.placement, 'is out of bounds.')
                    x_diff = ui_scale_value(50 + (x.placement[0] if x.placement[0] < 0 else 0))
                    y_diff = ui_scale_value(50 + (x.placement[1] if x.placement[1] < 0 else 0))
                    avg_layer = self.game_bgs[self.active_bg].subsurface(ui_scale(pygame.Rect((x.placement[0] if x.placement[0] > 0 else 0, x.placement[1] if x.placement[1] > 0 else 0), (x_diff, y_diff))))
                    blend_layer = pygame.Surface(ui_scale_dimensions((50, 50)))
                    blend_layer.fill(pygame.transform.average_color(avg_layer))
                sprite = image.copy()
                sprite.fill((255, 255, 255, 255), special_flags=pygame.BLEND_RGB_MAX)
                sprite.blit(blend_layer, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                image.set_alpha(self.layout['cat_shading']['blend_strength'])
                sprite.blit(image, (0, 0), special_flags=pygame.BLEND_ALPHA_SDL2)
                sprite.set_alpha(255)
                self.cat_buttons.append(UISpriteButton(ui_scale(pygame.Rect(tuple(x.placement), (50, 50))), sprite, mask=x.sprite_mask, cat_id=x.ID, tool_tip_text=str(x.thought) if x.thought else str(x.name), starting_height=layers[-1]))
            except:
                traceback.print_exc()
                print(f"ERROR: placing {x.name}'s sprite on Clan page")
        _ww_childhood_ui.attach(self, 'camp')
        _ww_camp_weather.attach(self)

    def _create_den_labels(self):
        # Den Labels
        # Redo the locations, so that it uses layout on the Clan page
        self.warrior_den_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['warrior den'], (121, 28))), 'screens.core.warriors_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (121, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None), starting_height=2)
        self.leader_den_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['leader den'], (112, 28))), 'screens.core.leader_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (112, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None), starting_height=2)
        self.med_den_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['medicine den'], (151, 28))), 'screens.core.medicine_cat_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (151, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None), starting_height=2)
        self.elder_den_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['elder den'], (103, 28))), 'screens.core.elders_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (103, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None))
        self.nursery_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['nursery'], (80, 28))), 'screens.core.nursery', get_button_dict(ButtonStyles.ROUNDED_RECT, (80, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None))
        self.clearing_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['clearing'], (81, 28))), 'screens.core.clearing', get_button_dict(ButtonStyles.ROUNDED_RECT, (81, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None))
        self.app_den_label = UISurfaceImageButton(ui_scale(pygame.Rect(self.layout['apprentice den'], (147, 28))), 'screens.core.apprentices_den', get_button_dict(ButtonStyles.ROUNDED_RECT, (147, 28)), object_id=ObjectID(class_id='@buttonstyles_rounded_rect', object_id=None))
        return (self.warrior_den_label, self.leader_den_label, self.med_den_label, self.elder_den_label, self.nursery_label, self.clearing_label, self.app_den_label)

    def exit_screen(self):
        _ww_camp_weather.detach(self)
        _ww_childhood_ui.detach(self)
        from wilder_worlds_core.feature_routes import dispatch
        dispatch('clan-screen.campaign-close', self)
        # removes the cat sprites.
        for button in self.cat_buttons:
            button.kill()
        self.cat_buttons = []
        self.taken_spaces.clear()
        self.cats_in_camp.clear()
        # Kill all other elements, and destroy the reference so they aren't hanging around
        self.save_button.kill()
        del self.save_button
        self.warrior_den_label.kill()
        del self.warrior_den_label
        self.leader_den_label.kill()
        del self.leader_den_label
        self.med_den_label.kill()
        del self.med_den_label
        self.elder_den_label.kill()
        del self.elder_den_label
        self.nursery_label.kill()
        del self.nursery_label
        self.clearing_label.kill()
        del self.clearing_label
        self.app_den_label.kill()
        del self.app_den_label
        # reset save status
        switch_set_value(Switch.saved_clan, False)
        Screens.menu_buttons['back_to_camp'].show()

    def update_camp_bg(self):
        light_dark = 'dark' if game_setting_get('dark mode') else 'light'
        leaves = ['newleaf', 'greenleaf', 'leafbare', 'leaffall']
        camp_bg_base_dir, camp_nr = get_current_camp()
        if not camp_nr:
            camp_nr = 'camp1'
            assign_new_bg('camp1')
        biome, camp_nr = _ww_camp_art(game.clan, camp_nr)
        biome = biome.lower()
        all_backgrounds = []
        for leaf in leaves:
            platform_dir = f'{camp_bg_base_dir}/{biome}/{leaf}_{camp_nr}_{light_dark}.png'
            all_backgrounds.append(platform_dir)
        self.add_bgs({'Newleaf': pygame.transform.scale(pygame.image.load(all_backgrounds[0]).convert(), ui_scale_dimensions((800, 700))), 'Greenleaf': pygame.transform.scale(pygame.image.load(all_backgrounds[1]).convert(), ui_scale_dimensions((800, 700))), 'Leaf-bare': pygame.transform.scale(pygame.image.load(all_backgrounds[2]).convert(), ui_scale_dimensions((800, 700))), 'Leaf-fall': pygame.transform.scale(pygame.image.load(all_backgrounds[3]).convert(), ui_scale_dimensions((800, 700)))}, {'Newleaf': None, 'Greenleaf': None, 'Leaf-bare': None, 'Leaf-fall': None})
        self.set_bg(game.clan.current_season)

    def choose_nonoverlapping_positions(self, first_choices, dens, weights=None):
        if not weights:
            weights = [1] * len(dens)
        original_dens = tuple(dens)
        dens = dens.copy()
        chosen_index = random.choices(range(0, len(dens)), weights=weights, k=1)[0]
        first_chosen_den = dens[chosen_index]
        while True:
            chosen_den = dens[chosen_index]
            if first_choices[chosen_den]:
                pos = random.choice(first_choices[chosen_den])
                first_choices[chosen_den].remove(pos)
                just_pos = pos[0].copy()
                if pos not in first_choices[chosen_den]:
                    # Then this is the second cat to be places here, given an offset
                    # Offset based on the "tag" in pos[1]. If "y" is in the tag,
                    # the cat will be offset down. If "x" is in the tag, the behavior depends on
                    # the presence of the "y" tag. If "y" is not present, always shift the cat left or right
                    # if it is present, shift the cat left or right 3/4 of the time.
                    if 'x' in pos[1] and ('y' not in pos[1] or random.getrandbits(2)):
                        just_pos[0] += 15 * random.choice([-1, 1])
                    if 'y' in pos[1]:
                        just_pos[1] += 15
                return (tuple(just_pos), pos[0])
            dens.pop(chosen_index)
            weights.pop(chosen_index)
            if not dens:
                break
            # Put finding the next index after the break condition, so it won't be done unless needed
            chosen_index = random.choices(range(0, len(dens)), weights=weights, k=1)[0]
        for den in (first_chosen_den, *original_dens):
            if self.layout[den]:
                anchor = self.layout[den][0][0]
                return (tuple(anchor), anchor)
        return ((375, 300), (375, 300))

    def choose_cat_positions(self):
        """Determines the positions of cat on the clan screen."""
        # These are the first choices. As positions are chosen, they are removed from the options to indicate they are
        # taken.
        first_choices = deepcopy(self.layout)
        all_dens = ['nursery place', 'leader place', 'elder place', 'medicine place', 'apprentice place', 'clearing place', 'warrior place']
        # Allow two cat in the same position.
        for x in all_dens:
            first_choices[x].extend(first_choices[x])
        for x in game.clan.clan_cats:
            # if not Cat.all_cats[x].status.alive_in_player_clan:
            if not Cat.all_cats[x].status.alive_in_your_cat_group:
                continue
            base_pos = None
            # Newborns are not meant to be placed. They are hiding.
            if Cat.all_cats[x].age == CatAge.NEWBORN or constants.CONFIG['fun']['all_cats_are_newborn'] or Cat.all_cats[x].moons < 0:
                if (constants.CONFIG['fun']['all_cats_are_newborn'] or constants.CONFIG['fun']['newborns_can_roam']) and Cat.all_cats[x].moons >= 0:
                    # Free them
                    [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 100, 1, 1, 1, 100, 50])
                else:
                    continue
            if Cat.all_cats[x].status.rank in (CatRank.APPRENTICE, CatRank.MEDIATOR_APPRENTICE, CatRank.QUEENS_APPRENTICE):
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 50, 1, 1, 100, 100, 1])
            elif Cat.all_cats[x].status.rank == CatRank.DEPUTY:
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 50, 1, 1, 1, 50, 1])
            elif Cat.all_cats[x].status.rank == CatRank.ELDER:
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 1, 2000, 1, 1, 1, 1])
            elif Cat.all_cats[x].status.rank == CatRank.KITTEN:
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [60, 8, 1, 1, 1, 1, 1])
            elif Cat.all_cats[x].status.rank.is_any_medicine_rank():
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [20, 20, 20, 400, 1, 1, 1])
            elif Cat.all_cats[x].status.rank in (CatRank.WARRIOR, CatRank.MEDIATOR, CatRank.QUEEN):
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 1, 1, 1, 1, 60, 60])
            elif Cat.all_cats[x].status.is_leader:
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 200, 1, 1, 1, 1, 1])
            # LG
            # placing outsiders if youre outside
            else:
                [Cat.all_cats[x].placement, base_pos] = self.choose_nonoverlapping_positions(first_choices, all_dens, [1, 100, 1, 1, 1, 100, 50])
            # ---
            if not Cat.all_cats[x].placement:
                # if a cat wasn't placed, it's because no spots remain
                break
            self.taken_spaces[Cat.all_cats[x].ID] = base_pos
            self.cats_in_camp.append(Cat.all_cats[x])
        _ww_tick_duty.camp_positions(self)
        from expansions.beneath_silverpelt.availability import native_away
        self.cats_in_camp = [cat for cat in self.cats_in_camp if not native_away(cat)]

    def update_buttons_and_text(self):
        self.save_button.update_state()
        if game.clan.your_cat.status.group.is_any_clan_group():
            if get_clan_setting('den labels'):
                self.warrior_den_label.show()
                self.clearing_label.show()
                self.nursery_label.show()
                self.app_den_label.show()
                self.leader_den_label.show()
                self.med_den_label.show()
                self.elder_den_label.show()
            else:
                self.warrior_den_label.hide()
                self.clearing_label.hide()
                self.nursery_label.hide()
                self.app_den_label.hide()
                self.leader_den_label.hide()
                self.med_den_label.hide()
                self.elder_den_label.hide()
        else:
            self.warrior_den_label.hide()
            self.clearing_label.hide()
            self.nursery_label.hide()
            self.app_den_label.hide()
            if _ww_pending_exile_choice(game):
                self.leader_den_label.show()
            else:
                self.leader_den_label.hide()
            self.med_den_label.hide()
            self.elder_den_label.hide()
from integration.core_camp import install as _ww_core_camp_bounds
_ww_core_camp_bounds(ClanScreen)
from wilder_worlds_core.feature_routes import install as _install_feature_routes
_install_feature_routes('clan-screen.extensions', __import__('sys').modules[__name__])
from expansions.beyond_the_borders.territory_ui import install_camp as _ww_territory_camp
_ww_territory_camp(ClanScreen)
from expansions.the_warriors_path.ui import install_camp as _ww_training_camp
_ww_training_camp(ClanScreen)
from wilder_worlds_core.player_clan import camp_art as _ww_camp_art
from wilder_worlds_core.hearing_view import has_pending_exile_choice as _ww_pending_exile_choice
from expansions.echoes_and_embers.vengeance_aid_presence import install_camp as _ww_aid_install_camp
_ww_aid_install_camp(ClanScreen)
from expansions.the_warriors_path.activity_ui import install as _ww_week_activity_ui
_ww_week_activity_ui(ClanScreen, 'camp')
from wilder_worlds_core import childhood_ui as _ww_childhood_ui

# Original LifeGen notes for source that has since changed.
# Draw the toggle and text
