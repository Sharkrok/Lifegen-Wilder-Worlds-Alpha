#!/usr/bin/env python3
# -*- coding: ascii -*-
from wilder_worlds_core import npc_patrol_narration as _ww_npc_narration
from wilder_worlds_core import patrol_dispatch as _ww_dispatch
from integration.quarter_moon.rewards import reputation as _ww_week_reputation, clan_relations as _ww_week_clan_relations
from integration.quarter_moon.rewards import apply as _ww_week_reward_apply, amount as _ww_week_reward_amount, scene_apply as _ww_week_scene_apply
from integration.quarter_moon.rewards import scene_call as _ww_week_scene_call
from html import escape
import random
from os.path import exists as path_exists
from random import choice, choices, gauss
from typing import List, Dict, Union, TYPE_CHECKING, Optional, Tuple
import i18n
import pygame
from scripts.cat.personality import Personality
from scripts.events_module.future.prep_and_trigger import prep_future_event
from scripts.clan_package.settings import get_clan_setting
from scripts.game_structure import constants
from scripts.game_structure.game.settings import game_setting_get
if TYPE_CHECKING:
    from scripts.events_module.patrol.patrol import Patrol
from scripts.events_module.text_adjust import event_text_adjust, adjust_list_text
from scripts.events_module.consequences import create_new_cat_block, gather_cat_objects, unpack_rel_block
from scripts.events_module.event_filters import filter_relationship_type, event_for_cat
from scripts.clan_package.cotc import change_clan_reputation, change_clan_relations
from scripts.game_structure import game
from scripts.cat.skills import SkillPath
from scripts.cat.cats import Cat, ILLNESSES, INJURIES, PERMANENT
from scripts.cat.enums import CatRank, CatGroup
from scripts.cat.pelts import Pelt
from scripts.cat_relations.relationship import Relationship
from scripts.clan_resources.freshkill import ADDITIONAL_PREY, PREY_REQUIREMENT, HUNTER_EXP_BONUS, HUNTER_BONUS, FRESHKILL_ACTIVE
from scripts.game_structure.game.switches import switch_get_value, Switch
from scripts.lifegen_utility import get_cluster

class PatrolOutcome:
    """Holds all info on patrol outcomes, and methods to handle that outcome"""
    NUM_OF_TRAITS = len(Personality.trait_ranges['normal_traits'].keys()) + len(Personality.trait_ranges['kit_traits'].keys())
    NUM_OF_SKILLS = len(SkillPath)

    # LG
    # ---
    def __init__(self, success: bool=True, antagonize: bool=False, text: str=None, frequency: int=4, exp: int=0, stat_trait: List[str]=None, stat_skill: List[str]=None, stat_cluster: List[str]=None, stat_faith: List[int]=None, stat_residence: List[str]=None, can_have_stat: List[str]=None, dead_cats: List[str]=None, lost_cats: List[str]=None, injury: List[Dict]=None, murder: List[str]=None, convert: List[str]=None, faith_effects: List[str]=None, accessory: List[Dict]=None, history_death: str=None, history_scar: str=None, new_cat: List[List[str]]=None, herbs: List[str]=None, prey: List[str]=None, outsider_rep: Union[int, None]=None, other_clan_rep: Union[int, None]=None, relationship_effects: List[dict]=None, relationship_constraints: List[str]=None, outcome_art: Union[str, None]=None, outcome_art_clean: Union[str, None]=None, stat_cat: Cat=None, future_event: Dict=None, min_max_status: Dict=None):
        self.weight = 1
        self.success = success
        self.antagonize = antagonize
        self.text = text if text else ''
        self.frequency = frequency
        self.exp = exp
        self.min_max_status = min_max_status if min_max_status else {}
        self.weight += len(self.min_max_status) * 4
        self.relationship_constraints = relationship_constraints if relationship_constraints else []
        if relationship_constraints:
            self.weight += len(relationship_constraints) * 8
        self.stat_trait = stat_trait if stat_trait else []
        if self.stat_trait:
            # exclusionary values!
            if '-' in self.stat_trait[0]:
                self.weight += len(self.stat_trait)
            else:
                # inclusionary values get inverse weighting
                self.weight += int(self.NUM_OF_TRAITS - len(self.stat_trait))
        self.stat_skill = stat_skill if stat_skill else []
        if self.stat_skill:
            # exclusionary values!
            if '-' in self.stat_skill[0]:
                self.weight += len(self.stat_skill)
            else:
                # inclusionary values get inverse weighting
                self.weight += int(self.NUM_OF_SKILLS - len(self.stat_skill))
        self.can_have_stat = can_have_stat if can_have_stat else []
        self.dead_cats = dead_cats if dead_cats else []
        self.lost_cats = lost_cats if lost_cats else []
        self.injury = injury if injury else []
        self.history_death = history_death if history_death else 'm_c died on patrol.'
        self.history_scar = history_scar if history_scar is not None else 'm_c was scarred on patrol.'
        self.new_cat = new_cat if new_cat is not None else []
        self.herbs = herbs if herbs is not None else []
        self.prey = prey if prey is not None else []
        self.outsider_rep = outsider_rep
        self.other_clan_rep = other_clan_rep
        self.relationship_effects = _ww_patrol_effects(relationship_effects if relationship_effects is not None else [])
        self.outcome_art = outcome_art
        self.outcome_art_clean = outcome_art_clean
        self.future_event = future_event
        # This will hold the stat cat, for filtering purposes
        self.stat_cat = stat_cat
        # LG
        self.stat_cluster = stat_cluster if stat_cluster is not None else []
        self.stat_faith = stat_faith if stat_faith is not None else []
        self.stat_residence = stat_residence if stat_residence is not None else []
        self.murder = murder if murder is not None else []
        self.convert = convert if convert is not None else []
        self.faith_effects = faith_effects if faith_effects is not None else []
        self.accessory = accessory if accessory is not None else []

    @staticmethod
    def prepare_allowed_outcomes(possible_outcomes: List['PatrolOutcome'], patrol: 'Patrol') -> List['PatrolOutcome']:
        """Takes a list of patrol outcomes, and returns those which are possible"""
        # Determine which outcomes are possible
        allowed_outcomes = []
        for outcome in possible_outcomes:
            if not _ww_border_hunts.permits(patrol, outcome, game):
                continue
            if not _ww_border_marks.permits(patrol, outcome, game, Cat):
                continue
            if not _ww_border_apprentice.permits(patrol, outcome):
                continue
            if not _ww_border_patrol_cast.permits(patrol, outcome):
                continue
            if not _ww_winter_patrols.permits(patrol, outcome, Cat, game, _ww_winter_choices):
                continue
            if outcome.stat_skill or outcome.stat_trait:
                outcome._get_stat_cat(patrol)
                if not isinstance(outcome.stat_cat, Cat):
                    continue
            if not filter_relationship_type(group=patrol.patrol_cats, filter_types=outcome.relationship_constraints, patrol_leader=patrol.patrol_leader):
                continue
            allowed = True
            for status, allowed_range in outcome.min_max_status.items():
                if len(allowed_range) != 2:
                    raise Exception(f'{patrol.patrol_event.patrol_id} has an outcome with status limits that lists limit range incorrectly. Status limits should be formatted: "status_type": [min_value, max_value]')
                if not allowed_range[0] <= patrol.patrol_statuses.get(status, -1) <= allowed_range[1]:
                    allowed = False
                    break
            if not allowed:
                continue
            if not _ww_patrol_escorts.allowed(patrol, outcome, game, Cat):
                continue
            if _ww_kit_reception.healer_arrival(patrol.patrol_event, outcome.new_cat) and (not _ww_kit_reception.healer_origins(patrol, game.clan)):
                continue
            allowed_outcomes.append(outcome)
        # If there are somehow no possible outcomes, add a single default
        # outcome. Patrols should be written so this never has to occur
        allowed_outcomes = _ww_border_patrol_cast.prefer_cast_outcomes(patrol, allowed_outcomes)
        if not allowed_outcomes:
            if any((not outcome.success and (not outcome.antagonize) and (_ww_border_marks.source_kind(patrol, outcome) == 'tracks') for outcome in possible_outcomes)):
                return [PatrolOutcome(success=False, text='The pawprints grow fainter until the patrol loses the trail.')]
            return []
        return allowed_outcomes

    @staticmethod
    def generate_from_info(info: List[dict], success: bool=True, antagonize: bool=False) -> List['PatrolOutcome']:
        """Factory method generates a list of PatrolOutcome objects based on the dicts"""
        outcome_list = []
        if not isinstance(info, list):
            return outcome_list
        for _d in info:
            # LG
            # ---
            # LG
            # ---
            outcome_list.append(PatrolOutcome(success=success, antagonize=antagonize, text=_d.get('text'), frequency=_d.get('frequency'), exp=_d.get('exp'), stat_skill=_d.get('stat_skill'), stat_trait=_d.get('stat_trait'), stat_cluster=_d.get('stat_cluster'), stat_faith=_d.get('stat_faith'), stat_residence=_d.get('stat_residence'), can_have_stat=_d.get('can_have_stat'), dead_cats=_d.get('dead_cats'), lost_cats=_d.get('lost_cats'), injury=_d.get('injury'), history_death=_d.get('history_text', {}).get('death'), history_scar=_d.get('history_text', {}).get('scar'), murder=_d.get('murder'), convert=_d.get('convert'), faith_effects=_d.get('faith_effects'), accessory=_d.get('accessory'), new_cat=_d.get('new_cat'), herbs=_d.get('herbs'), prey=_d.get('prey'), outsider_rep=_d.get('outsider_rep'), other_clan_rep=_d.get('other_clan_rep'), relationship_effects=_d.get('relationships'), relationship_constraints=_d.get('relationship_constraint'), outcome_art=_d.get('art'), outcome_art_clean=_d.get('art_clean'), future_event=_d.get('future_event'), min_max_status=_d.get('min_max_status')))
            if 'ww_border_role' in _d:
                outcome_list[-1]._ww_border_role = _d['ww_border_role']
            elif 'ww_scent_role' in _d:
                outcome_list[-1]._ww_border_role = _d['ww_scent_role']
            if 'ww_border_hunt' in _d:
                outcome_list[-1]._ww_border_hunt = _ww_border_hunt_copy(_d['ww_border_hunt'])
            if 'ww_rogue_track' in _d:
                outcome_list[-1]._ww_rogue_track = _ww_rogue_track_copy(_d['ww_rogue_track'])
        return outcome_list

    @staticmethod
    def _profile_link(cat: Cat) -> str:
        """Create a hyperlink to a cat profile from patrol results."""
        return f'<a href="cat://{cat.ID}"><b>{escape(str(cat.name))}</b></a>'

    def _ww_injury_reaction_native(self, patrol: 'Patrol', chosen_lifegen_cats=[]) -> Tuple[str, str, list, Optional[str]]:
        """
        Executes the outcome. Returns a tuple with the final outcome text, the results text, and any outcome art
        :returns: Outcome text, results text, list of created rel logs (might be empty), outcome art (might be None)
        """
        if _ww_border_apprentice.authored(patrol.patrol_event):
            chosen_lifegen_cats = _ww_border_apprentice.outcome_cast(self, chosen_lifegen_cats)
            patrol.chosen_lifegen_cats = chosen_lifegen_cats
        elif _ww_border_courier.authored(patrol.patrol_event) and (not self.success):
            chosen_lifegen_cats = chosen_lifegen_cats[:2]
            patrol.chosen_lifegen_cats = chosen_lifegen_cats
        elif _ww_border_patrol_cast.hidden_contact(patrol.patrol_event) or (_ww_border_patrol_cast.authored(patrol.patrol_event) and patrol.patrol_event.patrol_id == _ww_border_patrol_cast.BORDER_RECRUIT):
            chosen_lifegen_cats = _ww_border_patrol_cast.outcome_cast(patrol.patrol_event, self, chosen_lifegen_cats)
            patrol.chosen_lifegen_cats = chosen_lifegen_cats
        rel_results = {}
        healer_arrival = _ww_kit_reception.healer_arrival(patrol.patrol_event, self.new_cat)
        if healer_arrival:
            origins = _ww_kit_reception.healer_origins(patrol, game.clan)
            if not origins:
                raise ValueError('The healer arrival needs a registered former Clan.')
            patrol._ww_healer_arrival_origin = choice(origins)[1]
        # This must be done before text processing so that the new cat's pronouns are generated first
        results = [self._handle_new_cats(patrol)]
        outcome_text, foreign_escort = _ww_patrol_escorts.prepare(patrol, self, game, Cat)
        # the text has to be processed before - otherwise leader might be referenced with their warrior name
        processed_text = event_text_adjust(Cat, outcome_text, patrol_leader=patrol.patrol_leader, random_cat=patrol.random_cat, stat_cat=self.stat_cat, patrol_cats=patrol.patrol_cats, patrol_apprentices=patrol.patrol_apprentices, new_cats=patrol.new_cats, chosen_lifegen_cats=chosen_lifegen_cats, clan=_ww_dispatch.text_clan(patrol, game, _ww_patrol_origin(patrol, game.clan)), clan_officials=_ww_patrol_officials(patrol), other_clan=patrol.other_clan)
        processed_text = _ww_patrol_escorts.render(processed_text, foreign_escort, self._profile_link)
        if healer_arrival:
            processed_text = _ww_kit_reception.settle_healer_arrival(processed_text, patrol, game)
        # This order is important.
        results.append(self._handle_murder(patrol))
        results.append(self._handle_death(patrol))
        results.append(self._handle_lost(patrol))
        # LG
        if not get_clan_setting('all accessories'):
            results.append(self._handle_accessories(patrol))
        results.append(self._handle_df_convert(patrol))
        results.append(self._handle_faith_changes(patrol))
        # ---
        results.append(self._handle_condition_and_scars(patrol))
        # pronounify the relationship log
        for block in self.relationship_effects:
            if 'log' in block:
                for group in block['log']:
                    block['log'][group] = event_text_adjust(Cat, block['log'][group], patrol_leader=patrol.patrol_leader, random_cat=patrol.random_cat, stat_cat=self.stat_cat, patrol_cats=patrol.patrol_cats, patrol_apprentices=patrol.patrol_apprentices, new_cats=patrol.new_cats, chosen_lifegen_cats=patrol.chosen_lifegen_cats, clan=_ww_dispatch.text_clan(patrol, game, _ww_patrol_origin(patrol, game.clan)), clan_officials=_ww_patrol_officials(patrol), other_clan=patrol.other_clan)
        rel_results.update(_ww_week_scene_call(game, unpack_rel_block, Cat, self.relationship_effects, patrol, stat_cat=self.stat_cat, clan_group=_ww_patrol_group(patrol)))
        if self.relationship_effects and rel_results:
            results.append('Relationships changed.')
        results.append(self._handle_rep_changes(patrol))
        results.append(_ww_patrol_escorts.diplomacy(patrol, foreign_escort, game, self._handle_other_clan_relations))
        results.append(self._handle_prey(patrol))
        results.append(self._handle_herbs(patrol))
        results.append(self._handle_exp(patrol))
        results.append(self._handle_mentor_app(patrol))
        # Filter out empty results strings
        results = [x for x in results if x]
        processed_text, _ = _ww_kit_reception.new_groups(processed_text, patrol.new_cats, self.new_cat, patrol.patrol_leader, Cat, game, choice, change_relationship_values, clan_group=_ww_arrival_group(patrol), patrol=patrol)
        self._handle_future_event(patrol)
        _ww_bind_patrol_rescue(patrol, self)
        _ww_patrol_escorts.finish(patrol, foreign_escort, game)
        _ww_patrol_message('PATROL END -----------------------------------------------------')
        return (processed_text, ' '.join(results), rel_results, self.get_outcome_art())

    def _handle_future_event(self, patrol):
        """
        collects required info and sends it to be prepped
        """
        if not self.future_event:
            return
        possible_cats = {'p_l': patrol.patrol_leader, 'r_c': patrol.random_cat, 's_c': self.stat_cat}
        for x, app in enumerate(patrol.patrol_apprentices):
            possible_cats[f'app{x}'] = app
        for x, newbie in enumerate(self.new_cat):
            possible_cats[f'n_c:{x}'] = newbie
        prep_future_event(event=self, event_id=patrol.patrol_event.patrol_id, possible_cats=possible_cats)

    def _allowed_stat_cat_specific(self, kitty: Cat, patrol: 'Patrol', allowed_specific) -> bool:
        """Helper that handled specific stat cat requirements."""
        if 'any' in allowed_specific:
            # Special allowed_specific that allows all.
            return True
        # With allowed_specific empty, that means the stat can can be anyone that's not patrol leader
        # or stat cat. This can
        if not allowed_specific or 'not_pl_rc' in allowed_specific:
            if kitty in (patrol.patrol_leader, patrol.random_cat):
                return False
            return True
        # allow anyone but p_l to be selected as stat cat
        if 'not_pl' in allowed_specific:
            if kitty is patrol.patrol_leader:
                return False
            return True
        # allow anyone but r_c to be selected
        if 'not_rc' in allowed_specific:
            if kitty is patrol.random_cat:
                return False
            return True
        # Otherwise, check to see if the cat matched any of the specific cats
        if 'p_l' in allowed_specific and kitty == patrol.patrol_leader:
            return True
        if 'r_c' in allowed_specific and kitty == patrol.random_cat:
            return True
        if 'y_c' in allowed_specific and kitty == _ww_dispatch.actor(patrol, game):
            return True
        if 'app1' in allowed_specific and len(patrol.patrol_apprentices) >= 1 and (kitty == patrol.patrol_apprentices[0]):
            return True
        if 'app2' in allowed_specific and len(patrol.patrol_apprentices) >= 2 and (kitty == patrol.patrol_apprentices[1]):
            return True
        return False

    def _get_stat_cat(self, patrol: 'Patrol'):
        """Sets the stat cat. Returns true if a stat cat was found, and False if a stat cat was not found"""
        actual_stat_cats = self._companion_stat_candidates(patrol, trace=True)
        if actual_stat_cats:
            # LG
            # Cluster
            # Faith
            self.stat_cat = choice(actual_stat_cats)
            # ---
            _ww_patrol_message(f'Found stat cat: {self.stat_cat.name}')
        else:
            _ww_patrol_message('No Stat Cat Found')
        _ww_patrol_message('---')
        return

    def get_outcome_art(self):
        """Return outcome art, if not None. Return's None if there is no outcome art, or if outcome art can't be found."""
        root_dir = 'resources/images/patrol_art/'
        if game_setting_get('gore') and self.outcome_art_clean:
            file_name = self.outcome_art_clean
        else:
            file_name = self.outcome_art
        if not isinstance(file_name, str) or not path_exists(f'{root_dir}{file_name}.png'):
            return None
        return pygame.image.load(f'{root_dir}{file_name}.png')

    # ---------------------------------------------------------------------------- #
    #                                   HANDLERS                                   #
    # ---------------------------------------------------------------------------- #
    def _handle_exp(self, patrol: 'Patrol') -> str:
        """Handle giving exp"""
        if game.clan.game_mode == 'classic':
            gm_modifier = 1
        elif game.clan.game_mode == 'expanded':
            gm_modifier = 3
        elif game.clan.game_mode == 'cruel season':
            gm_modifier = 6
        else:
            gm_modifier = 1
        base_exp = 0
        if 'master' in (x.experience_level for x in patrol.patrol_cats):
            max_boost = 10
        else:
            max_boost = 0
        patrol_exp = 2 * self.exp
        gained_exp = patrol_exp + base_exp + max_boost
        gained_exp = max(gained_exp * (1 - 0.1 * len(patrol.patrol_cats)) / gm_modifier, 1)
        # Apprentice exp, does not depend on success
        if game.clan.game_mode != 'classic':
            app_exp = max(random.randint(1, 7) * (1 - 0.1 * len(patrol.patrol_cats)), 1)
        else:
            app_exp = 0
        if gained_exp or app_exp:
            for cat in patrol.patrol_cats:
                if cat.status.rank.is_any_apprentice_rank():
                    if cat.ID in getattr(patrol.patrol_event, '_ww_lesson_preparations', ()):
                        continue
                    _ww_week_reward_apply(game, cat, 'experience', app_exp)
                else:
                    _ww_week_reward_apply(game, cat, 'experience', gained_exp)
        return ''

    def _handle_death(self, patrol: 'Patrol') -> str:
        """Handle killing cats"""
        from expansions.beneath_silverpelt.native_protection import corrected_text as _ww_protection_text
        'Handle killing cats'
        if not self.dead_cats:
            return ''
        # tags that can be included in the cat list, but aren't cats
        extra_tags: set = {'body', 'no_body', 'all_lives', 'some_lives'}
        # making this into a set so the next bit is easier
        dead_cats = set(self.dead_cats)
        # grabbing the extra tags out of the dead_cats
        used_extra_tags = dead_cats.intersection(extra_tags)
        from wilder_worlds_core.leader_mortality import patrol_tags
        used_extra_tags = patrol_tags(patrol, used_extra_tags)
        # now clearing out the extra tags from the dead_cats so that we only have cat tags
        dead_cats.difference_update(extra_tags)
        cats_to_kill = gather_cat_objects(Cat, list(dead_cats), patrol, stat_cat=self.stat_cat, clan_group=_ww_patrol_group(patrol))
        if not cats_to_kill:
            _ww_patrol_message(f'Something was indicated in dead_cats, but no cats were indicated: {self.dead_cats}')
            return ''
        body = True
        if 'no_body' in used_extra_tags:
            body = False
        results = []
        catnames = []
        from wilder_worlds_core.leader_mortality import remaining_casualties
        cats_to_kill = remaining_casualties(self, patrol, cats_to_kill)
        if not cats_to_kill:
            return ''
        for _cat in cats_to_kill:
            if _cat.dead:
                continue
            if _cat.status.is_leader:
                if 'all_lives' in used_extra_tags:
                    _ww_leader_counter(_cat, game).remaining = 0
                    results.append(event_text_adjust(Cat, i18n.t('cat.history.n_leader_death_all'), main_cat=_cat))
                elif 'some_lives' in used_extra_tags:
                    lives_lost = _ww_patrol_multiple_loss(_cat, game, random.randint)
                    _ww_leader_counter(_cat, game).remaining -= lives_lost
                    for i in range(lives_lost - 1):
                        _cat.history.add_death('multi_lives')
                    results.append(event_text_adjust(Cat, i18n.t('cat.history.n_leader_lost_lives', count=lives_lost), main_cat=_cat))
                else:
                    _ww_leader_counter(_cat, game).remaining -= 1
                    results.append(event_text_adjust(Cat, i18n.t('cat.history.n_leader_lost_lives', count=1), main_cat=_cat))
            else:
                catnames.append(self._profile_link(_cat))
            # Kill Cat
            self.__handle_death_history(_cat, patrol)
            _cat.die(body)
        if catnames:
            results.append(i18n.t('cat.history.regular_death', cats=adjust_list_text(catnames), count=len(catnames)))
        return _ww_protection_text(' '.join(results), cats_to_kill)

    def _handle_lost(self, patrol: 'Patrol') -> str:
        """Handle losing cats"""
        if not self.lost_cats:
            return ''
        cats_to_lose = gather_cat_objects(Cat, self.lost_cats, patrol, stat_cat=self.stat_cat, clan_group=_ww_patrol_group(patrol))
        if not cats_to_lose:
            _ww_patrol_message(f'Something was indicated in lost_cats, but no cats were indicated: {self.lost_cats}')
            return ''
        [_cat.become_lost() for _cat in cats_to_lose]
        return i18n.t('screens.patrol.lost_cats', count=len(cats_to_lose), cats=adjust_list_text([self._profile_link(cat) for cat in cats_to_lose]))

    def _handle_df_convert(self, patrol: 'Patrol') -> str:
        """ Handle converting cats to the DF in DF patrols """
        if not self.convert:
            return ''
        cats_to_convert = gather_cat_objects(Cat, self.convert, patrol, self.stat_cat, clan_group=_ww_patrol_group(patrol))
        if not cats_to_convert:
            _ww_patrol_message(f'Something was indicated in convert, but no cats were indicated: {self.convert}')
            return ''
        results = []
        for _cat in cats_to_convert:
            _cat.join_df()
            if _cat.joined_df:
                results.append(f'{_cat.name} has joined the Dark Forest.')
            else:
                results.append(f'{_cat.name} feels a cold breath at the back of the neck.')
        return ' '.join(results)

    def _handle_faith_changes(self, patrol: 'Patrol') -> str:
        """ Handle changing a cats faith in patrols """
        if not self.faith_effects:
            return ''
        results = []
        for block in self.faith_effects:
            faith_cat = block.get('faith_cat', ())
            amount = block.get('amount')
            # Gather acual cat objects:
            faith_cat_ob = gather_cat_objects(Cat, faith_cat, patrol, self.stat_cat, clan_group=_ww_patrol_group(patrol))
            if None in faith_cat_ob:
                faith_cat_ob.remove(None)
            for _cat in faith_cat_ob:
                # results.append(f"{_cat.name}'s faith has changed.")
                _ww_week_reward_apply(game, _cat, 'faith', amount)
                # quick corrections if a cats faith passes the max amount from the patrol block
                if _cat.faith < -9:
                    _cat.faith = -9
                elif _cat.faith > 9:
                    _cat.faith = 9
        # return " ".join(results)
        return ' '

    def _handle_murder(self, patrol: 'Patrol') -> str:
        """ cat killin each other on patrol. just dark forest right now"""
        from expansions.beneath_silverpelt.native_protection import corrected_text as _ww_protection_text
        ' cat killin each other on patrol. just dark forest right now'
        if not self.murder:
            return ''
        results = []
        for block in self.murder:
            murderer = block.get('murderer', ())
            victim = block.get('victim', ())
            # Gather acual cat objects:
            murderer_ob = gather_cat_objects(Cat, murderer, patrol, self.stat_cat, clan_group=_ww_patrol_group(patrol))
            victim_ob = gather_cat_objects(Cat, victim, patrol, self.stat_cat, clan_group=_ww_patrol_group(patrol))
            murderer_ob = [c for c in murderer_ob if c is not None]
            victim_ob = [c for c in victim_ob if c is not None]
            # skip if we don't have both a murderer and a victim to work with
            if not murderer_ob or not victim_ob:
                continue
            if victim_ob[-1].status.is_leader and (not victim_ob[-1].dead):
                from wilder_worlds_core.leader_mortality import patrol_murder
                results.append(patrol_murder(self, patrol, murderer_ob[-1], victim_ob[-1], game, self.__handle_death_history))
                continue
            self.__handle_death_history(cat=victim_ob[-1], patrol=patrol, murderer=murderer_ob[-1])
            victim_ob[-1].die()
            results.append(_ww_protection_text(f'{murderer_ob[-1].name} has murdered {victim_ob[-1].name}.', [victim_ob[-1]]))
        return ' '.join(results)

    def _handle_condition_and_scars(self, patrol: 'Patrol') -> str:
        """ Handle injuring cats, or giving scars """
        if not self.injury:
            return ''
        results = []
        condition_lists = constants.INJURY_GROUPS
        for block in self.injury:
            cats = gather_cat_objects(Cat, block.get('cats', ()), patrol, self.stat_cat, clan_group=_ww_patrol_group(patrol))
            injury = block.get('injuries', ())
            scars = block.get('scars', ())
            if not (cats and injury):
                _ww_patrol_message(f'something is wrong with injury - {block}')
                continue
            possible_injuries = []
            for _tag in injury:
                if _tag in condition_lists:
                    possible_injuries.extend(condition_lists[_tag])
                elif _tag in INJURIES or _tag in ILLNESSES or _tag in PERMANENT:
                    possible_injuries.append(_tag)
            lethal = True
            if 'non_lethal' in injury:
                lethal = False
            # Injury or scar the cats
            for _cat in cats:
                # give condition
                if not possible_injuries:
                    continue
                old_injuries = list(_cat.injuries.keys())
                old_illnesses = list(_cat.illnesses.keys())
                old_perm_cond = list(_cat.permanent_condition.keys())
                if set(possible_injuries).issubset(old_injuries + old_illnesses + old_perm_cond):
                    _ww_patrol_message('WARNING: All possible conditions are already on this cat! (poor kitty)')
                    continue
                give_injury = choice(possible_injuries)
                # If the cat already has this injury, reroll it to get something new
                while give_injury in old_injuries or give_injury in old_illnesses or give_injury in old_perm_cond:
                    give_injury = choice(possible_injuries)
                if give_injury in INJURIES:
                    _ww_winter_patrols.acquire(self, patrol, _cat, give_injury, lethal=lethal, potential_scars=scars, choices=_ww_winter_choices, game=game)
                elif give_injury in ILLNESSES:
                    _cat.get_ill(give_injury, lethal=lethal)
                elif give_injury in PERMANENT:
                    _cat.get_permanent_condition(give_injury)
                else:
                    _ww_patrol_message('WARNING: No Conditions to Give')
                    continue
                given_conditions = []
                given_conditions.extend([x for x in _cat.injuries.keys() if x not in old_injuries])
                given_conditions.extend([x for x in _cat.illnesses.keys() if x not in old_illnesses])
                given_conditions.extend([x for x in _cat.permanent_condition.keys() if x not in old_perm_cond])
                # History is also ties to "no_results"
                if not block.get('no_results'):
                    for given_condition in given_conditions:
                        self.__handle_condition_history(_cat, given_condition, patrol)
                    combined_conditions = ', '.join(given_conditions)
                    results.append(f'{self._profile_link(_cat)} got: {combined_conditions}.')
                else:
                    # If no results are shown, assume the cat didn't get the patrol history. Default override.
                    self.__handle_condition_history(_cat, give_injury, patrol, default_override=True)
        return ' '.join(results)

    def _handle_accessories(self, patrol: 'Patrol') -> str:
        """ cats getting accessories """
        if not self.accessory:
            return ''
        results = []
        for block in self.accessory:
            cats = gather_cat_objects(Cat, block.get('cats', ()), patrol, self.stat_cat, clan_group=_ww_patrol_group(patrol))
            accessory = block.get('accessory', ())
            if not (cats and accessory):
                _ww_patrol_message(f'something is wrong with accessory - {block}')
                continue
            for _cat in cats:
                if self.__handle_accs(_cat, accessory, _ww_patrol_giver(self, patrol, _cat, Cat, game)):
                    if not block.get('no_results'):
                        results.append(f'{_cat.name} got an accessory!')
        return ' '.join(results)

    def _handle_rep_changes(self, patrol=None) -> str:
        """ Handles any changes in outsider rep"""
        if not isinstance(self.outsider_rep, int):
            return ''
        _ww_patrol_rep_effect(patrol, game, _ww_week_reputation, change_clan_reputation, self.outsider_rep)
        if self.outsider_rep > 0:
            return i18n.t('screens.patrol.outsider_rep_improved')
        elif self.outsider_rep == 0:
            return i18n.t('screens.patrol.outsider_rep_neutral')
        else:
            return i18n.t('screens.patrol.outsider_rep_worsened')

    def _handle_other_clan_relations(self, patrol: 'Patrol') -> str:
        """Handles relations changes with other clans"""
        if not isinstance(self.other_clan_rep, int) or patrol.other_clan is None:
            return ''
        change = _ww_border_effect(patrol, game, _ww_week_clan_relations, change_clan_relations, self.other_clan_rep)
        if change == 0 and (getattr(patrol, '_ww_territory_route', None) or {}).get('expedition_delegate'):
            return ''
        if self.other_clan_rep > 0:
            return i18n.t('screens.patrol.clan_rep_improved', clan=_ww_border_label(patrol))
        elif self.other_clan_rep == 0:
            return i18n.t('screens.patrol.clan_rep_neutral', clan=_ww_border_label(patrol))
        else:
            return i18n.t('screens.patrol.clan_rep_worsened', clan=_ww_border_label(patrol))

    def _handle_herbs(self, patrol: 'Patrol') -> str:
        """Handle giving herbs"""
        if not self.herbs or game.clan.game_mode == 'classic':
            return ''
        remainder_before = _ww_herb_remainder(game)
        list_of_herb_strs = []
        found_herbs = {}
        large_bonus = False
        if 'many_herbs' in self.herbs:
            large_bonus = True
        patrol_size_modifier = round(len(patrol.patrol_cats) * 0.8)
        if 'random_herbs' in self.herbs:
            # get random herbs, add to storage, and get patrol outcome msg
            list_of_herb_strs, found_herbs = game.clan.herb_supply.get_found_herbs(med_cat=patrol.patrol_leader, general_amount_bonus=large_bonus, specific_quantity_bonus=patrol_size_modifier)
        # now we grab any other herbs that were tagged
        additional_herbs = {}
        for herb in [x for x in self.herbs if x not in ['many_herbs', 'random_herbs']]:
            amount = choices([2, 3, 4], weights=[2, 1, 1], k=1)[0]
            amount *= patrol_size_modifier
            if large_bonus:
                amount *= 2
            additional_herbs[herb] = amount
        # add found_herbs to storage and get patrol outcome msg
        additional_strs, additional_herbs = game.clan.herb_supply.handle_found_herbs_outcomes(additional_herbs)
        # extend this list in case we already grabbed a bunch of random herbs
        list_of_herb_strs.extend([x for x in additional_strs if x not in list_of_herb_strs])
        # update the original found_herbs dict, again just in case we've already grabbed a bunch of random herbs
        for _h in additional_herbs:
            if _h not in found_herbs:
                found_herbs[_h] = additional_herbs[_h]
            else:
                found_herbs[_h] += additional_herbs[_h]
        herb_string = adjust_list_text(list_of_herb_strs).capitalize()
        full_amount_count = sum(found_herbs.values())
        if full_amount_count == 0 and remainder_before is not None and (i18n.config.get('locale') == 'en') and (_ww_herb_remainder(game) > remainder_before):
            feedback = _ww_herb_feedback['weekly_patrol_small_harvest']
            game.herb_events_list.append(feedback)
            return feedback
        game.herb_events_list.append(i18n.t('screens.patrol.herb_log', count=full_amount_count, herbs=herb_string))
        return i18n.t('screens.patrol.herbs_gathered', count=full_amount_count, herbs=herb_string)

    def _handle_prey(self, patrol: 'Patrol') -> str:
        """Handle giving prey"""
        if not FRESHKILL_ACTIVE:
            return ''
        if not self.prey or game.clan.game_mode == 'classic':
            return ''
        basic_amount = PREY_REQUIREMENT[CatRank.WARRIOR] + ADDITIONAL_PREY
        prey_types = {'very_small': basic_amount / 2, 'small': basic_amount, 'medium': basic_amount * 1.8, 'large': basic_amount * 2.4, 'huge': basic_amount * 3.2}
        used_tag = None
        for tag in self.prey:
            basic_amount = prey_types.get(tag)
            if basic_amount is not None:
                used_tag = tag
                break
        else:
            _ww_patrol_message(f'{self.prey} - no prey amount tags in prey property')
            return ''
        total_amount = 0
        highest_hunter_tier = 0
        for cat in patrol.patrol_cats:
            total_amount += basic_amount
            if cat.skills.primary.path == SkillPath.HUNTER and cat.skills.primary.tier > 0:
                level = cat.experience_level
                tier = cat.skills.primary.tier
                if tier > highest_hunter_tier:
                    highest_hunter_tier = tier
                total_amount += int(HUNTER_EXP_BONUS[level] * (HUNTER_BONUS[str(tier)] / 10 + 1))
            elif cat.skills.secondary and cat.skills.secondary.path == SkillPath.HUNTER and (cat.skills.secondary.tier > 0):
                level = cat.experience_level
                tier = cat.skills.secondary.tier
                if tier > highest_hunter_tier:
                    highest_hunter_tier = tier
                total_amount += int(HUNTER_EXP_BONUS[level] * (HUNTER_BONUS[str(tier)] / 10 + 1))
        # additional hunter buff for expanded mode
        if game.clan.game_mode == 'expanded' and highest_hunter_tier:
            total_amount = int(total_amount * (HUNTER_BONUS[str(highest_hunter_tier)] / 20 + 1))
        results = ''
        if total_amount > 0:
            total_amount = _ww_week_reward_amount(game, round(total_amount, 2))
            _ww_patrol_message(f'PREY ADDED: {total_amount}')
            game.clan.freshkill_pile.add_freshkill(total_amount)
            results = i18n.t(f'screens.patrol.prey_{used_tag}')
        return results

    def _handle_new_cats(self, patrol: 'Patrol') -> str:
        """Handles creating a new cat. Add any new cats to patrol.new_cats"""
        _ww_rogue_existing_ids = set(Cat.all_cats) if getattr(patrol, '_ww_rogue_track_active', None) is not None else set()
        if self.new_cat in ([[_ww_border_foundlings.RESCUE]], [[_ww_border_foundlings.HANDOFF]]):
            if not _ww_border_patrol_cast.authored(patrol.patrol_event) or patrol.patrol_event.patrol_id not in _ww_border_patrol_cast.FOUNDLING_ENCOUNTERS:
                raise ValueError('Only a foundling patrol can settle this kit.')
            handoff = self.new_cat == [[_ww_border_foundlings.HANDOFF]]
            kit = _ww_border_foundlings.settle(patrol, game, Cat, handoff=handoff)
            return '' if handoff else i18n.t('screens.patrol.new_outsider', cats=self._profile_link(kit), count=1)
        if self.new_cat == [[_ww_border_recruit.ADMIT]]:
            if not _ww_border_patrol_cast.authored(patrol.patrol_event) or patrol.patrol_event.patrol_id != _ww_border_patrol_cast.BORDER_RECRUIT:
                raise ValueError('Only the authored apprentice encounter can admit its original cat.')
            recruit = _ww_border_recruit.admit(patrol, game, Cat)
            return i18n.t('screens.patrol.new_outsider', cats=self._profile_link(recruit), count=1)
        if self.new_cat == [[_ww_border_exiles.WELCOME]]:
            if not _ww_border_patrol_cast.authored(patrol.patrol_event) or patrol.patrol_event.patrol_id != _ww_border_patrol_cast.BORDER_EXILE:
                raise ValueError('Only the authored exile encounter can welcome its cast cats.')
            admitted = _ww_border_exiles.welcome(patrol, game, Cat)
            names = adjust_list_text([self._profile_link(cat) for cat in admitted])
            return i18n.t('screens.patrol.new_outsider', cats=names, count=len(admitted))
        if self.new_cat == [[_ww_border_kits.TRANSFER]]:
            if not _ww_border_patrol_cast.authored(patrol.patrol_event) or patrol.patrol_event.patrol_id not in _ww_border_patrol_cast.KIT_ENCOUNTERS:
                raise ValueError('Only the border kit encounter can transfer these cats.')
            kits = _ww_border_kits.transfer(patrol, game, Cat)
            names = adjust_list_text([self._profile_link(kit) for kit in kits])
            return i18n.t('screens.patrol.new_outsider', cats=names, count=len(kits))
        if self.new_cat == [[_ww_border_greeting.JOIN]]:
            if not _ww_border_greeting.authored(patrol.patrol_event):
                raise ValueError('Only the authored border greeting can invite its cast cat.')
            friend = _ww_border_greeting.recruit(patrol, game, Cat)
            patrol.new_cats.append([friend])
            return i18n.t('screens.patrol.new_outsider', cats=self._profile_link(friend), count=1)
        _ww_existing_encounter_ids = set(Cat.all_cats) if getattr(patrol, '_ww_territory_route', None) is not None else set()
        if not self.new_cat:
            return ''
        results = []
        in_event_cats = {'p_l': patrol.patrol_leader, 'r_c': patrol.random_cat}
        if self.stat_cat:
            in_event_cats['s_c'] = self.stat_cat
        for i, attribute_list in enumerate(self.new_cat):
            patrol.new_cats.append(_ww_npc_narration.create_encounter(create_new_cat_block, game, Cat, Relationship, patrol, in_event_cats, i, attribute_list, other_clan=patrol.other_clan))
            dead = []
            outside = []
            new = []
            # LG
            encountered = []
            first_encountered = []
            for cat in patrol.new_cats[-1]:
                if 'unknown' in attribute_list:
                    continue
                if cat.dead:
                    # LIFEGEN --------------------------------------------------------------------------
                    if cat.history and cat.history.beginning and ('encountered' in cat.history.beginning) and (cat.history.beginning['encountered'] is True):
                        if cat.ID in _ww_dispatch.actor(patrol, game).mate:
                            cat.thought = f'Is missing {_ww_dispatch.actor(patrol, game).name}'
                            first_encountered.append(str(cat.name))
                            results.append(_ww_npc_narration.meeting_message(patrol, game, cat, True))
                        else:
                            encountered.append(str(cat.name))
                            results.append(_ww_npc_narration.meeting_message(patrol, game, cat, False))
                    else:
                        # a different message for these guys so it doesnt imply they just died
                        dead.append(self._profile_link(cat))
                # -----------------------------------------------------------------------------------
                elif not _ww_npc_narration.local_member(patrol, game, cat, _ww_patrol_local_member):
                    outside.append(self._profile_link(cat))
                else:
                    new.append(self._profile_link(cat))
            for type_list, string in [(dead, 'screens.patrol.dead_outsider'), (outside, 'screens.patrol.met_outsider'), (new, 'screens.patrol.new_outsider'), (first_encountered, 'screens.patrol.met_first_encountered'), (encountered, 'screens.patrol.met_encountered')]:
                if type_list:
                    results.append(_ww_npc_narration.encounter_summary(patrol, game, string, adjust_list_text(type_list), len(type_list), i18n.t))
            del type_list, string
            if cat.ID not in _ww_existing_encounter_ids:
                if cat.ID not in _ww_rogue_existing_ids:
                    cat.pelt.inventory = []
        # Check to see if any young litters joined with alive parents.
        # If so, see if recovering from birth condition is needed
        # and give the condition
        for sub in patrol.new_cats:
            if sub[0].moons < 3:
                # Search for parent
                for sub_sub in patrol.new_cats:
                    if sub_sub[0] != sub[0] and (sub_sub[0].gender == 'female' or get_clan_setting('same sex birth')) and (sub_sub[0].ID in (sub[0].parent1, sub[0].parent2)) and (not (sub_sub[0].dead or sub_sub[0].status.is_outsider)):
                        sub_sub[0].get_injured('recovering from birth')
                        break  # Break - only one parent ever gives birth
        return ' '.join(results)

    def _handle_mentor_app(self, patrol: 'Patrol') -> str:
        """Handles mentor influence on apprentices"""
        for cat in patrol.patrol_cats:
            if Cat.fetch_cat(cat.mentor) in patrol.patrol_cats:
                mentor = Cat.fetch_cat(cat.mentor)
                affect_personality = cat.personality.mentor_influence(mentor.personality)
                affect_skills = cat.skills.mentor_influence(mentor)
                if affect_personality:
                    cat.history.add_facet_mentor_influence(mentor.ID, affect_personality[0], affect_personality[1])
                    _ww_patrol_message(str(cat.name), affect_personality)
                if affect_skills:
                    cat.history.add_skill_mentor_influence(affect_skills[0], affect_skills[1], affect_skills[2])
                    _ww_patrol_message(str(cat.name), affect_skills)
        return ''

    # ---------------------------------------------------------------------------- #
    #                                   HELPERS                                    #
    # ---------------------------------------------------------------------------- #
    def __handle_scarring(self, cat: Cat, scar_list: str, patrol: 'Patrol'):
        """Add scar and scar history. Returns scar given"""
        if len(cat.pelt.scars) >= 4:
            return None
        scar_list = [x for x in scar_list if x in Pelt.all_scars and x not in cat.pelt.scars]
        if not scar_list:
            return None
        chosen_scar = choice(scar_list)
        cat.pelt.scars = (*cat.pelt.scars, chosen_scar)
        history_text = self.history_scar
        opponent = _ww_border_patrol_cast.history_opponent(patrol, history_text)
        opponent = _ww_rogue_tracks.history_subject(self, patrol, opponent)
        history_text = _ww_rogue_tracks.history_text(self, patrol, history_text)
        history_text = _ww_border_patrol_cast.render_history(patrol, history_text, opponent)
        if history_text and isinstance(history_text, str):
            # I'm not 100% sure which one is supposed to be which...
            history_text = history_text if 'm_c' not in history_text else history_text.replace('m_c', str(cat.name))
            history_text = history_text if 'r_c' not in history_text else history_text.replace('r_c', str(patrol.random_cat.name))
            history_text = _ww_patrol_history(patrol, history_text, game.clan)
            cat.history.add_scar(history_text, other_cat=opponent)
        else:
            _ww_patrol_message('WARNING: Scar occured, but scar history is missing')
        return chosen_scar

    def __handle_condition_history(self, cat: Cat, condition: str, patrol: 'Patrol', default_override=False) -> None:
        """Handles adding potential history to a cat. default_override will use the default text for the condition."""
        if not (self.history_death and self.history_scar):
            _ww_patrol_message('WARNING: Injury occurred, but some death or scar history is missing.')
        final_death_history = self.history_death
        history_scar = self.history_scar
        if default_override:
            final_death_history = None
            history_scar = None
        if final_death_history and isinstance(final_death_history, str):
            final_death_history = _ww_patrol_history(patrol, final_death_history, game.clan)
        if history_scar and isinstance(history_scar, str):
            history_scar = _ww_patrol_history(patrol, history_scar, game.clan)
        opponent = _ww_border_patrol_cast.history_opponent(patrol, final_death_history) or _ww_border_patrol_cast.history_opponent(patrol, history_scar)
        opponent = _ww_rogue_tracks.history_subject(self, patrol, opponent)
        final_death_history = _ww_rogue_tracks.history_text(self, patrol, final_death_history)
        history_scar = _ww_rogue_tracks.history_text(self, patrol, history_scar)
        final_death_history = _ww_border_patrol_cast.render_history(patrol, final_death_history, opponent)
        history_scar = _ww_border_patrol_cast.render_history(patrol, history_scar, opponent)
        cat.history.add_possible_history(condition=condition, death_text=final_death_history, scar_text=history_scar, other_cat=opponent)

    def __handle_death_history(self, cat: Cat, patrol: 'Patrol', murderer=None) -> None:
        """Handles adding death history, for dead cats."""
        from expansions.beneath_silverpelt.native_protection import protected_history
        if protected_history(cat):
            return
        if not self.history_death:
            _ww_patrol_message('WARNING: Death occurred, but some death history is missing.')
        final_death_history = self.history_death
        if not final_death_history:
            final_death_history = i18n.t('defaults.patrol_regular_death')
        if final_death_history and isinstance(final_death_history, str):
            final_death_history = _ww_patrol_history(patrol, final_death_history, game.clan)
        opponent = _ww_border_patrol_cast.history_opponent(patrol, final_death_history)
        opponent = _ww_rogue_tracks.history_subject(self, patrol, opponent)
        final_death_history = _ww_rogue_tracks.history_text(self, patrol, final_death_history)
        final_death_history = _ww_border_patrol_cast.render_history(patrol, final_death_history, opponent)
        final_death_history = _ww_coastal_patrols.history(patrol, final_death_history, game)
        # LG
        # patrol murders!
        cat.history.add_death(death_text=final_death_history, other_cat=murderer or opponent)
        if murderer:
            murderer.history.add_murder(murderer_id=murderer.ID, victim=cat)
            murderer.history.reveal_murder(victim=cat, murderer_id=murderer.ID, clan_reveal=False)

    def __handle_accs(self, cat: Cat, acc_list: str, giver=None) -> str:
        if game_setting_get('lifegen_sprite_changes'):
            acc_categories = Pelt.lifegen_acc_categories
        else:
            acc_categories = Pelt.clangen_acc_categories
        resolved = []
        for item in acc_list:
            if item not in acc_categories and item not in Pelt.all_lifegen_accessories:
                _ww_patrol_message('WARNING: Invalid accessory present in patrol outcome:', item)
                continue
            if item in acc_categories:
                resolved.extend(acc_categories[item])
            else:
                resolved.append(item)
        resolved = [acc for acc in resolved if acc not in cat.pelt.inventory]
        if not resolved:
            return None
        chosen_acc = _ww_choose_gift(giver, cat, resolved, game.clan.your_cat, choice)
        cat.pelt.inventory.append(chosen_acc)
        cat.pelt.accessory = cat.pelt.accessory + (chosen_acc,)
        return chosen_acc

    def _companion_stat_candidates(self, patrol, trace=False):
        """Sets the stat cat. Returns true if a stat cat was found, and False if a stat cat was not found"""
        if trace:
            _ww_patrol_message('---')
        if trace:
            _ww_patrol_message(f'Finding stat cat. Outcome Type: Success = {self.success}, Antag = {self.antagonize}')
        if trace:
            _ww_patrol_message(f'Can Have Stat: {self.can_have_stat}')
        allowed_specific = [x for x in self.can_have_stat if x in ('r_c', 'p_l', 'app1', 'app2', 'any', 'not_pl_rc', 'not_pl', 'y_c') or 'r_c:' in x]
        if switch_get_value(Switch.patrol_category) == 'clangen':
            if not allowed_specific and len(patrol.patrol_cats) <= 2:
                allowed_specific = ['p_l']
            patrolcats = patrol.patrol_cats
        else:
            patrolcats = patrol.patrol_cats
            for kitty in patrol.lifegen_cat_constraints.items():
                patrolcats.append(kitty[1])
        possible_stat_cats = []
        for kitty in patrolcats:
            if 'app' in self.can_have_stat and (not kitty.status.rank.is_any_apprentice_rank()):
                continue
            if 'adult' in self.can_have_stat and kitty.status.rank.is_any_apprentice_rank():
                continue
            if 'healer' in self.can_have_stat and (not kitty.status.rank.is_any_medicine_rank()):
                continue
            if not self._allowed_stat_cat_specific(kitty, patrol, allowed_specific):
                continue
            possible_stat_cats.append(kitty)
        if trace:
            _ww_patrol_message('POSSIBLE STAT CATS', [str(i.name) for i in possible_stat_cats])
        actual_stat_cats = []
        for kitty in possible_stat_cats:
            if event_for_cat({'skill': self.stat_skill, 'trait': self.stat_trait}, kitty):
                actual_stat_cats.append(kitty)
            cluster1, cluster2 = get_cluster(kitty.personality.trait)
            if cluster1 in self.stat_cluster:
                actual_stat_cats.append(kitty)
            if cluster2 and cluster2 in self.stat_cluster:
                actual_stat_cats.append(kitty)
            if self.stat_faith:
                if len(self.stat_faith) != 2:
                    if trace:
                        _ww_patrol_message('Misformatted stat_faith')
                else:
                    faith_fail = False
                    if kitty.faith < self.stat_faith[0]:
                        faith_fail = True
                    if kitty.faith > self.stat_faith[1]:
                        faith_fail = True
                    if not faith_fail:
                        actual_stat_cats.append(kitty)
            if self.stat_residence:
                if kitty.dead:
                    if kitty.status.group == CatGroup.DARK_FOREST:
                        if 'df' in self.stat_residence:
                            actual_stat_cats.append(kitty)
                    elif kitty.status.group == CatGroup.UNKNOWN_RESIDENCE:
                        if 'ur' in self.stat_residence:
                            actual_stat_cats.append(kitty)
                    elif 'sc' in self.stat_residence:
                        actual_stat_cats.append(kitty)
                elif 'living' in self.stat_residence:
                    actual_stat_cats.append(kitty)
        return actual_stat_cats

    def execute_outcome(self, patrol, chosen_lifegen_cats=[]):
        """
        Executes the outcome. Returns a tuple with the final outcome text, the results text, and any outcome art
        :returns: Outcome text, results text, list of created rel logs (might be empty), outcome art (might be None)
        """
        patrol._ww_public_patrol_outcome = self
        from wilder_worlds_core.leader_injury_reactions import patrol as react
        return _ww_coastal_patrols.execute(self, patrol, game, Cat, lambda: react(self, patrol, chosen_lifegen_cats, game, self._ww_injury_reaction_native))
from integration.quarter_moon.rewards import install_patrol as _ww_week_install_patrol
_ww_week_install_patrol(PatrolOutcome, game)
from expansions.beyond_the_borders.patrol_creation import is_local_member as _ww_patrol_local_member
from expansions.beyond_the_borders.patrol_native import text_origin as _ww_patrol_origin, team_group as _ww_patrol_group, apply_reputation as _ww_patrol_rep_effect, apply_border_relations as _ww_border_effect, neighbor_label as _ww_border_label, history_origin as _ww_patrol_history, text_officials as _ww_patrol_officials
from wilder_worlds_core.leader_lives import counter as _ww_leader_counter, notice as _ww_leader_notice
from wilder_worlds_core.leader_lives import multiple_loss as _ww_patrol_multiple_loss
from wilder_worlds_core.rescue_events import bind_patrol_outcome as _ww_bind_patrol_rescue
from wilder_worlds_core import patrol_escorts as _ww_patrol_escorts
from wilder_worlds_core import winter_patrols as _ww_winter_patrols
from integration.core_features import patrol_choices as _ww_winter_choices
from wilder_worlds_core import border_greeting as _ww_border_greeting
from wilder_worlds_core import border_apprentice as _ww_border_apprentice
from wilder_worlds_core import border_courier as _ww_border_courier
from wilder_worlds_core import border_patrol_cast as _ww_border_patrol_cast
from wilder_worlds_core import border_kits as _ww_border_kits
from wilder_worlds_core import border_exiles as _ww_border_exiles
from wilder_worlds_core import border_recruit as _ww_border_recruit
from wilder_worlds_core import border_foundlings as _ww_border_foundlings
from integration.quarter_moon.rewards import herb_remainder as _ww_herb_remainder
from integration.quarter_moon.localization import ENGLISH as _ww_herb_feedback
from wilder_worlds_core import kit_reception as _ww_kit_reception
from scripts.events_module.consequences import change_relationship_values
from expansions.beyond_the_borders.patrol_native import creation_group as _ww_arrival_group
import sys as _ww_war_history_sys
from integration.core_features.dialogue_war_history import install_outcome
install_outcome(PatrolOutcome)
from wilder_worlds_core.patrol_accessories import install_outcome as _ww_install_patrol_items
_ww_install_patrol_items(PatrolOutcome, game, Cat)
from expansions.interwoven_fates.joining_patrols import install_outcome as _ww_joining_patrol_sources
_ww_joining_patrol_sources(PatrolOutcome)
from wilder_worlds_core.medicine_knowledge import install_patrol as _ww_patrol_knowledge
_ww_patrol_knowledge(PatrolOutcome, Cat, game)
from wilder_worlds_core.hunting_log import install as _ww_install_hunting_log
_ww_install_hunting_log(PatrolOutcome, game, Cat, enabled=FRESHKILL_ACTIVE)
from wilder_worlds_core.gift_participants import install_outcome as _ww_gift_participants_install
_ww_gift_participants_install(PatrolOutcome, game, Cat)
from wilder_worlds_core.automatic_patrol_gifts import install as _ww_automatic_patrol_gifts_install
_ww_automatic_patrol_gifts_install(PatrolOutcome, Cat)
from wilder_worlds_core import coastal_patrols as _ww_coastal_patrols
from wilder_worlds_core import border_marks as _ww_border_marks
PatrolOutcome.execute_outcome = _ww_border_marks.outcome_result(PatrolOutcome.execute_outcome, game, Cat)
from wilder_worlds_core.read_queries import patrol_message as _ww_patrol_message
from wilder_worlds_core import border_hunts as _ww_border_hunts
from copy import deepcopy as _ww_border_hunt_copy
_ww_border_hunts.install_outcome(PatrolOutcome, game, Cat)
from copy import deepcopy as _ww_rogue_track_copy
from wilder_worlds_core import rogue_tracks as _ww_rogue_tracks
_ww_rogue_tracks.install_outcome(PatrolOutcome, Cat, game)
from wilder_worlds_core.patrol_routes import relationship_effects as _ww_patrol_effects

from wilder_worlds_core.accessory_talk import choose_gift as _ww_choose_gift, patrol_giver as _ww_patrol_giver

# Original LifeGen notes for source that has since changed.
# Grab any specific stat cat requirements:
# Special default behavior for patrols less than two cats.
# Patrol leader is the only one allowed to be stat_cat in patrols equal to or less than than two cats
# LIFEGEN EDIT: only in clangen patrols buster
# this is lifegen stuff to add random abbrevs to the list for stat cat possibilities
# so its not just cats in the patrol
# for kitty in patrol.patrol_cats: # clangen
# First, the blanket requirements
# Then, move on the specific requirements.
# Residence
