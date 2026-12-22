from expansions.the_warriors_path import native_duty as _ww_tick_duty
from random import choice, randrange, choices, sample
from typing import List, Optional
import i18n
from scripts.cat import pronouns
from scripts.cat.cats import Cat
from scripts.cat.pelts import Pelt
from scripts.cat_relations.relationship import Relationship
from scripts.clan_package.settings import get_clan_setting
from scripts.event_class import Single_Event
from scripts.events_module.future.prep_and_trigger import prep_future_event
from scripts.events_module.relationship.relation_events import Relation_Events
from scripts.game_structure import localization, game
from scripts.game_structure.game.settings import game_setting_get
from scripts.events_module.text_adjust import event_text_adjust, get_leader_life_notice, adjust_list_text, history_text_adjust
from scripts.events_module.consequences import create_new_cat_block, unpack_rel_block, change_relationship_values
from scripts.clan_package.cotc import change_clan_reputation, change_clan_relations
from scripts.clan_package.get_clan_cats import find_alive_cats_with_rank
from scripts.cat.enums import CatAge, CatRank
from scripts.cat.personality import Personality
from scripts.cat.skills import SkillPath
from scripts.game_structure import constants

class ShortEvent:
    """
    A moon event that only affects the moon it was triggered on.  Can involve two cats directly and be restricted by various constraints.
    - full documentation available on GitHub wiki
    """
    NUM_OF_TRAITS = len(Personality.trait_ranges['normal_traits'].keys()) + len(Personality.trait_ranges['kit_traits'].keys())
    NUM_OF_SKILLS = len(SkillPath)
    NUM_OF_AGES = len(CatAge)
    NUM_OF_RANKS = CatRank.get_num_of_clan_ranks()

    # LG
    # ---
    def __init__(self, event_id: str='', location: List[str]=None, faith_effect: int=0, season: List[str]=None, sub_type: List[str]=None, tags: List[str]=None, text: str='', new_accessory: List[str]=None, m_c=None, r_c=None, new_cat: List[list]=None, injury: list=None, exclude_involved: list=None, history: list=None, relationships: list=None, outsider: dict=None, other_clan: dict=None, supplies: list=None, new_gender: List[str]=None, future_event: dict=None):
        if not event_id:
            print('WARNING: moon event has no event_id')
        self.weight = 1
        self.event_id = event_id
        self.location = location if location else ['any']
        self.faith_effect = faith_effect if faith_effect else 0
        if 'any' not in self.location:
            self.weight += 1
        self.season = season if season else ['any']
        if 'any' not in self.season:
            self.weight += len(constants.SEASONS) - len(self.season)  # this increases the weight inversely to the number of season constraints
        self.sub_type = sub_type if sub_type else []
        self.tags = tags if tags else []
        self.text = text
        self.text_template = text
        self.new_accessory = new_accessory if new_accessory else []
        self.m_c = m_c if m_c else {'age': ['any']}
        if self.m_c:
            if 'age' in self.m_c and 'any' not in self.m_c['age']:
                self.weight += self.NUM_OF_AGES - len(self.m_c['age'])
            else:
                self.m_c['age'] = ['any']
            if 'status' in self.m_c and 'any' not in self.m_c['status']:
                self.weight += self.NUM_OF_RANKS - len(self.m_c['status'])
            else:
                self.m_c['status'] = ['any']
            if 'relationship_status' in self.m_c:
                self.weight += len(self.m_c['relationship_status'])
            else:
                self.m_c['relationship_status'] = []
            if 'skill' in self.m_c:
                self.weight += self.NUM_OF_SKILLS - len(self.m_c['skill'])
            else:
                self.m_c['skill'] = []
            if 'not_skill' in self.m_c:
                self.weight += len(self.m_c['not_skill'])
            else:
                self.m_c['not_skill'] = []
            if 'trait' in self.m_c:
                self.weight += self.NUM_OF_TRAITS - len(self.m_c['trait'])
            else:
                self.m_c['trait'] = []
            if 'not_trait' in self.m_c:
                self.weight += len(self.m_c['not_trait'])
            else:
                self.m_c['not_trait'] = []
            if 'backstory' in self.m_c:
                self.weight += 1
            else:
                self.m_c['backstory'] = []
            if 'dies' not in self.m_c:
                self.m_c['dies'] = False
            if 'gender' not in self.m_c:
                self.m_c['gender'] = []
        self.r_c = r_c if r_c else {}
        if self.r_c:
            if 'age' in self.r_c and 'any' not in self.r_c['age']:
                self.weight += self.NUM_OF_AGES - len(self.r_c['age'])
            else:
                self.r_c['age'] = ['any']
            if 'status' in self.r_c and 'any' not in self.r_c['status']:
                self.weight += self.NUM_OF_RANKS - len(self.r_c['status'])
            else:
                self.r_c['status'] = ['any']
            if 'relationship_status' in self.r_c:
                self.weight += len(self.r_c['relationship_status'])
            else:
                self.r_c['relationship_status'] = []
            if 'skill' in self.r_c:
                self.weight += self.NUM_OF_SKILLS - len(self.r_c['skill'])
            else:
                self.r_c['skill'] = []
            if 'not_skill' in self.r_c:
                self.weight += len(self.r_c['not_skill'])
            else:
                self.r_c['not_skill'] = []
            if 'trait' in self.r_c:
                self.weight += self.NUM_OF_TRAITS - len(self.r_c['trait'])
            else:
                self.r_c['trait'] = []
            if 'not_trait' in self.r_c:
                self.weight += len(self.r_c['not_trait'])
            else:
                self.r_c['not_trait'] = []
            if 'backstory' in self.r_c:
                self.weight += 1
            else:
                self.r_c['backstory'] = []
            if 'dies' not in self.r_c:
                self.r_c['dies'] = False
            if 'gender' not in self.r_c:
                self.r_c['gender'] = []
        self.new_cat_attributes = new_cat if new_cat else []
        self.exclude_involved = exclude_involved if exclude_involved else []
        self.injury = injury if injury else []
        self.history = history if history else []
        self.relationships = relationships if relationships else []
        self.outsider = outsider if outsider else {}
        if self.outsider:
            if 'current_rep' not in self.outsider:
                self.outsider['current_rep'] = []
            if 'changed' not in self.outsider:
                self.outsider['changed'] = 0
        self.other_clan = other_clan if other_clan else {}
        if self.other_clan:
            if 'current_rep' in self.other_clan and 'any' not in self.other_clan['current_rep']:
                self.weight += (3 - len(self.other_clan['current_rep'])) * 5
            else:
                self.other_clan['current_rep'] = []
            if 'changed' not in self.other_clan:
                self.other_clan['changed'] = 0
        self.supplies = supplies if supplies else []
        self.new_gender = new_gender
        self.future_event = future_event if future_event else {}
        self.types: list[str] = []
        self.additional_event_text: str = ''
        self.main_cat: Optional[Cat] = None
        self.random_cat: Optional[Cat] = None
        self.victim_cat: Optional[Cat] = None
        self.new_cats: list[list[Optional[Cat]]] = []
        '\n        Because litters are generated as a "single" new cat, this list contains lists of cat objects. These lists will have a single object inside unless it was the result of a litter generation.\n        '
        self.multi_cat_objects: list[Optional[Cat]] = []
        self.dead_cat_objects: list[Optional[Cat]] = []
        self.all_involved_cat_ids: list[int] = []
        self.leads_current_life_count: int = 0
        self.other_clan_name: str = ''
        self.chosen_herb: str = ''
        self.herb_notice: str = ''
        _ww_origin_search.departures.normalize(self)
        _ww_realism.normalize(self)
        _ww_clinical.normalize(self)
        _ww_birds.normalize(self)
        _ww_outdoors.normalize(self)
        _ww_fire.normalize(self)
        _ww_water_sharing.normalize(self)

    def _ww_injury_reaction_native(self, other_clan=None, *, injury_residence=None):
        _ww_joining_group = str(self.main_cat.status.group_ID)
        if injury_residence is None and (not _ww_short_context(self, self.main_cat, check_participants=True)):
            return None
        from expansions.beneath_silverpelt.native_protection import corrected_text as _ww_protection_text
        '\n        Handles the execution of this event.\n        :param other_clan: the object for the other clan involved in this event\n        '
        if injury_residence is not None and (not injury_residence.present(self.main_cat) or (self.random_cat is not None and (not injury_residence.present(self.random_cat))) or (not injury_residence.permits(self, other_clan))):
            return
        clan = game.clan if injury_residence is None else injury_residence
        officials = None if injury_residence is None else injury_residence.officials
        self.other_clan_name = ''
        self.chosen_herb = ''
        self.herb_notice = ''
        self.additional_event_text = ''
        self.text, rescued_warrior = _ww_prepare_short_rescue(self, other_clan, Cat, game, choice)
        if self.text is None:
            return
        self.all_involved_cat_ids.clear()
        self.new_cats.clear()
        self.multi_cat_objects.clear()
        self.dead_cat_objects.clear()
        if other_clan:
            self.other_clan_name = i18n.t('general.clan', name=other_clan.name)
        self.all_involved_cat_ids.append(self.main_cat.ID)
        # check if another cat is present
        if self.r_c:
            self.all_involved_cat_ids.append(self.random_cat.ID)
        if self.victim_cat:
            self.all_involved_cat_ids.append(self.victim_cat.ID)
        # checking if a mass death should happen, happens here so that we can toss the event if needed
        if 'mass_death' in self.sub_type:
            if game.clan and (not get_clan_setting('disasters')):
                return
            self.handle_mass_death()
            if len(self.multi_cat_objects) <= 2:
                return
        if _ww_foreign_short.named(self):
            if not _ww_foreign_short.bind(self, other_clan, Cat, game, _ww_foreign_short_rng):
                return
        elif _ww_war_injury_actors.named(self):
            if not _ww_war_injury_actors.bind(self, other_clan, Cat, game, choice):
                return
        elif _ww_gift_participants.named(self):
            if not _ww_gift_participants.bind(self, Cat, game, _ww_gift_rng):
                return
        elif _ww_mediator_crush.named(self):
            if not _ww_mediator_crush.bind(self, Cat, game):
                return
        else:
            # create new cats (must happen here so that new cats can be included in further changes)
            self.handle_new_cats(other_clan, encounter_group=injury_residence.group if injury_residence is not None else None)
            if not _ww_outdoors.bind_existing(self, Cat, game, choice):
                return None
        # remove cats from involved_cats if they're supposed to be
        if self.r_c and 'r_c' in self.exclude_involved:
            self.all_involved_cat_ids.remove(self.random_cat.ID)
        if 'm_c' in self.exclude_involved:
            self.all_involved_cat_ids.remove(self.main_cat.ID)
        for index, n_c in enumerate(self.new_cats):
            if f'n_c:{index}' in self.exclude_involved:
                self.all_involved_cat_ids.remove(n_c[0].ID)
        # give accessory
        if self.new_accessory:
            if self.handle_accessories() is False:
                return
        # change relationships before killing anyone
        relationships = _ww_copy_short_relationships(self.relationships) if self.relationships else []
        relationships.extend(_ww_war_injury_actors.relationships(self))
        relationships.extend(_ww_foreign_short.relationships(self))
        relationships.extend(_ww_gift_participants.relationships(self))
        if relationships:
            # we're doing this here to make sure rel logs get adjusted text
            self.text = event_text_adjust(Cat, self.text, main_cat=self.main_cat, random_cat=self.random_cat, victim_cat=self.victim_cat, new_cats=self.new_cats, other_clan=other_clan, clan=clan, clan_officials=officials)
            for change in relationships:
                for group in change.get('log', []):
                    change['log'][group] = event_text_adjust(Cat, change['log'][group], main_cat=self.main_cat, random_cat=self.random_cat, victim_cat=self.victim_cat, new_cats=self.new_cats, clan=clan, clan_officials=officials, other_clan=other_clan)
            unpack_rel_block(Cat, relationships, self, clan_members=injury_residence.population() if injury_residence is not None else None)
        # used in some murder events,
        # this kind of sucks tho it would be nice to change how this sort of thing is handled
        if 'kit_manipulated' in self.tags:
            kit = Cat.fetch_cat(choice(_ww_short_ids(find_alive_cats_with_rank(Cat, [CatRank.KITTEN]), self.main_cat)))
            self.all_involved_cat_ids.append(kit.ID)
            change_relationship_values([self.random_cat], [kit], participants=(kit, self.random_cat), like=-20, respect=-30, comfort=-30, trust=-30)
        # update gender
        if self.new_gender:
            self.handle_transition()
        # kill cats
        self.handle_death()
        # add necessary histories
        self.handle_death_history(clan=clan)
        # handle injuries and injury history
        self.handle_injury(clan=clan)
        _ww_clinical.start(self)
        _ww_start_heat_recovery(self)
        # handle murder reveals
        if 'murder_reveal' in self.sub_type or 'hidden_murder_reveal' in self.sub_type:
            clan_reveal = 'clan_wide' in self.tags
            self.main_cat.history.reveal_murder(victim=self.victim_cat, murderer_id=self.main_cat.ID, clan_reveal=clan_reveal, aware_individuals=[self.random_cat.ID] if self.random_cat is not None else [], shunned_cat=self.main_cat if clan_reveal else None)
        # change outsider rep
        if self.outsider:
            if injury_residence is None:
                change_clan_reputation(self.outsider['changed'])
            else:
                injury_residence.change_reputation(self.outsider['changed'])
            if 'misc' not in self.types:
                self.types.append('misc')
        # change other_clan rep
        if self.other_clan and _ww_coastal_reported(self):
            if injury_residence is None:
                change_clan_relations(other_clan, self.other_clan['changed'])
            else:
                injury_residence.change_relations(other_clan, self.other_clan['changed'])
            if 'other_clans' not in self.types:
                self.types.append('other_clans')
        # change supplies
        if self.supplies:
            for block in self.supplies:
                if 'misc' not in self.types:
                    self.types.append('misc')
                if block['type'] == 'freshkill':
                    self.handle_freshkill_supply(block)
                else:  # if freshkill isn't being adjusted, then it must be an herb supply
                    self.handle_herb_supply(block)
        # adjust text again to account for info that wasn't available when we do rel changes
        self.text = event_text_adjust(Cat, self.text, main_cat=self.main_cat, random_cat=self.random_cat, victim_cat=self.victim_cat, new_cats=self.new_cats, multi_cats=self.multi_cat_objects, clan=clan, other_clan=other_clan, chosen_herb=self.chosen_herb, clan_officials=officials)
        if self.chosen_herb:
            game.herb_events_list.append(f'{self.text} {self.herb_notice}')
        _ww_arrival_finder = None if 'm_c' in self.exclude_involved else self.main_cat
        self.text, _ww_arrival_cats = _ww_kit_reception.new_groups(self.text, self.new_cats, self.new_cat_attributes, _ww_arrival_finder, Cat, game, choice, change_relationship_values, excluded=self.exclude_involved)
        self.all_involved_cat_ids.extend((cat_id for cat_id in _ww_arrival_cats if cat_id not in self.all_involved_cat_ids))
        self.gather_future_event()
        game.cur_events_list.append(Single_Event(_ww_protection_text(self.text + ' ' + self.additional_event_text, [Cat.fetch_cat(ident) for ident in getattr(self, '_ww_life_changes', {})]), self.types, self.all_involved_cat_ids))
        clan_event = game.cur_events_list[-1]
        _ww_scent_sources.attach(self, game.cur_events_list[-1], Cat, game)
        _ww_mediator_crush.attach(self, game.cur_events_list[-1], Cat, game)
        _ww_leader_news.annotate(self, game.cur_events_list[-1], Cat, game)
        _ww_shared_adventures.finish(self, game.cur_events_list[-1], Cat, game)
        _ww_joining_source(self, game.cur_events_list[-1], game, _ww_joining_group)
        _ww_attach_short_rescue(self, game.cur_events_list[-1], rescued_warrior)
        _ww_tick_duty.short_event(self, game.cur_events_list[-1])
        _ww_foreign_short.remember(self, game)
        from wilder_worlds_core.accessory_milestones import short_event as _ww_patient_flowers
        _ww_patient_flowers(self, game.cur_events_list[-1], game)
        if self.new_cats:
            from wilder_worlds_core.event_records import announce_newcomers
            announce_newcomers(self, clan_event, Cat, game)

    def _ww_mortality_native_future(self):
        """
        Handles gathering information for future event
        """
        if not self.future_event:
            return
        possible_cats = {'m_c': self.main_cat, 'r_c': self.random_cat, 'mur_c': self.victim_cat}
        for x, newbie in enumerate(self.new_cats):
            possible_cats[f'n_c:{x}'] = newbie[0]
        prep_future_event(event=self, event_id=self.event_id, possible_cats=possible_cats)

    def handle_new_cats(self, other_clan=None, *, encounter_group=None):
        """
        handles adding new cats to the clan
        :param other_clan: the object for the other clan involved in event
        """
        if not self.new_cat_attributes:
            return
        if 'misc' not in self.types:
            self.types.append('misc')
        extra_text = None
        in_event_cats = {'m_c': self.main_cat}
        if self.random_cat:
            in_event_cats['r_c'] = self.random_cat
        for i, attribute_list in enumerate(self.new_cat_attributes):
            self.new_cats.append(create_new_cat_block(Cat, Relationship, self, in_event_cats, i, attribute_list, other_clan, encounter_group=encounter_group))
            in_event_cats[f'n_c:{i}'] = self.new_cats[i][0]
        # check if we want to add some extra info to the event text and if we need to welcome
        for cat_list, attribute_list in zip(self.new_cats, self.new_cat_attributes):
            if not isinstance(cat_list, list):
                continue
            first_cat = cat_list[0]
            if first_cat.dead:
                extra_text = event_text_adjust(Cat, i18n.t('defaults.event_dead_outsider'), main_cat=first_cat)
            elif not first_cat.status.alive_in_player_clan:
                n_c_index = self.new_cats.index(cat_list)
                if f'n_c:{n_c_index}' in self.exclude_involved or 'unknown' in attribute_list:
                    extra_text = ''
                else:
                    extra_text = event_text_adjust(Cat, i18n.t('defaults.event_met_outsider'), main_cat=first_cat)
            else:
                Relation_Events.welcome_new_cats([first_cat])
            self.all_involved_cat_ids.extend([cat.ID for cat in cat_list])
            if extra_text:
                self.text = self.text + ' ' + extra_text
                extra_text = None
        # Check to see if any young litters joined with alive parents.
        # If so, see if recovering from birth condition is needed and give the condition
        for possible_kittens in self.new_cats:
            first_kit = possible_kittens[0]
            if first_kit.moons < 3:
                # search for parent
                for possible_parent in self.new_cats:
                    first_cat = possible_parent[0]
                    if first_cat == first_kit:
                        continue
                    if not first_cat.gender == 'female' and (not get_clan_setting('same sex birth')):
                        continue
                    if first_cat in (first_kit.parent1, first_kit.parent2) and (not first_cat.dead) and (not 'recovering from birth' in first_cat.injuries):
                        first_cat.get_injured('recovering from birth')
                        # only one parent gives birth, so we break
                        break

    def handle_accessories(self):
        """
        handles giving accessories to the main_cat
        """
        if 'misc' not in self.types:
            self.types.append('misc')
        acc_list = []
        # if "WILD" in possible_accs:
        #     acc_list.extend(Pelt.wild_accessories)
        # if "PLANT" in possible_accs:
        possible_accs = getattr(self, 'new_accessory', [])
        #     acc_list.extend(Pelt.plant_accessories)
        # if "COLLAR" in possible_accs:
        #     acc_list.extend(Pelt.collar_accessories)
        # LIFEGEN
        if game_setting_get('lifegen_sprite_changes'):
            categories = Pelt.lifegen_acc_categories
        else:
            categories = Pelt.clangen_acc_categories
        for category in categories:
            if category in possible_accs:
                acc_list.extend(categories[category])
        for acc in possible_accs:
            if acc not in categories:
                acc_list.append(acc)
        if hasattr(self.main_cat.pelt, 'scars'):
            if 'NOTAIL' in self.main_cat.pelt.scars or 'HALFTAIL' in self.main_cat.pelt.scars:
                for acc in Pelt.tail_accessories:
                    if acc in acc_list:
                        acc_list.remove(acc)
        accessory_groups = [Pelt.collar_accessories, Pelt.head_accessories, Pelt.tail_accessories, Pelt.body_accessories]
        if self.main_cat.pelt.accessory:
            for acc in self.main_cat.pelt.accessory:
                # find which accessory group it belongs to
                for i, lst in enumerate(accessory_groups):
                    if acc in lst:
                        # remove that group from possible accessories
                        acc_list = [a for a in acc_list if a not in accessory_groups[i]]
                        break
        if not acc_list:
            return False
        if self.main_cat.pelt.accessory:
            self.main_cat.pelt.accessory = (*self.main_cat.pelt.accessory, _ww_short_gift_choice(self, acc_list, game.clan.your_cat, choice))
            return None
        else:
            self.main_cat.pelt.accessory = (_ww_short_gift_choice(self, acc_list, game.clan.your_cat, choice),)
            return None

    def handle_transition(self):
        """
        handles updating gender_align and pronouns
        """
        possible_genders = getattr(self, 'new_gender', [])
        if possible_genders:
            new_gender = choice(possible_genders)
            self.main_cat.genderalign = new_gender
            self.main_cat.pronouns = pronouns.get_new_pronouns(self.main_cat.genderalign)

    def handle_death(self):
        # test catch
        """
        handles killing/murdering cats
        """
        _ww_short_deaths(self, game, get_leader_life_notice, randrange)

    def handle_mass_death(self):
        """
        finds cats eligible for the death, if not enough cats are eligible then event is tossed.
        cats that will die are added to self.dead_cats
        """
        # gather living clan cats except leader bc leader lives would be frustrating to handle in these
        alive_cats = _ww_aid_pool(_ww_short_pool([i for i in Cat.all_cats.values() if i.status.alive_in_player_clan], self.main_cat), self.main_cat)
        alive_cats = _ww_fire.mass_pool(self, alive_cats, Cat, game)
        alive_cats = _ww_realism.mass_pool(self, alive_cats, Cat, game)
        # make sure all cats in the pool fit the event requirements
        requirements = self.m_c
        eligible_cats = []
        for kitty in alive_cats:
            if kitty.status.rank not in requirements['status'] and 'any' not in requirements['status']:
                continue
            if kitty.age not in requirements['age'] and 'any' not in requirements['age']:
                continue
            eligible_cats.append(kitty)
        alive_cats = eligible_cats
        alive_count = len(alive_cats)
        # if there's enough eligible cats, then we KILL
        if alive_count > 15:
            max_deaths = int(alive_count / 2)  # 1/2 of alive cats
            if max_deaths > 10:  # make this into a game config setting?
                max_deaths = 10  # we don't want to have massive events with a wall of names to read
            weights = []
            population = []
            for n in range(2, max_deaths):
                population.append(n)
                weight = 1 / (0.75 * n)  # Lower chance for more dead cats
                weights.append(weight)
            dead_count = choices(population, weights=weights)[0]
            if dead_count < 2:
                dead_count = 2
            self.dead_cat_objects = sample(alive_cats, dead_count)
            if self.main_cat not in self.dead_cat_objects:
                self.dead_cat_objects.append(self.main_cat)  # got to include the cat that rolled for death in the first place
            taken_cats = []
            for kitty in self.dead_cat_objects:
                if 'lost' in self.tags:
                    kitty.become_lost()
                    taken_cats.append(kitty)
                self.multi_cat_objects.append(kitty)
                if kitty.ID not in self.all_involved_cat_ids:
                    self.all_involved_cat_ids.append(kitty.ID)
            for kitty in taken_cats:
                self.dead_cat_objects.remove(kitty)
        else:
            return

    def handle_death_history(self, *, clan=None):
        """
        handles assigning histories
        """
        for block in self.history:
            # main_cat's history
            if 'm_c' in block['cats']:
                # death history
                if self.m_c['dies']:
                    # handle murder
                    if 'murder' in self.sub_type:
                        if self.main_cat.dead:
                            self.random_cat.history.add_murder(murderer_id=self.random_cat.ID, victim=self.main_cat)
                        else:
                            from wilder_worlds_core.leader_mortality import survived_attack
                            survived_attack(self, game)
                    # find history
                    death_history = history_text_adjust(block.get('death'), self.other_clan_name, game.clan if clan is None else clan, self.random_cat)
                    _ww_short_death_history(self, self.main_cat, death_history, other_cat=self.random_cat)
            if 'r_c' in block['cats']:
                if self.r_c['dies']:
                    death_history = history_text_adjust(block.get('death'), self.other_clan_name, game.clan if clan is None else clan, self.random_cat)
                    # random_cat history
                    # death history
                    _ww_short_death_history(self, self.random_cat, death_history, other_cat=self.random_cat)
            # multi_cat history
            if 'multi_cat' in block['cats']:
                for cat in self.multi_cat_objects:
                    death_history = history_text_adjust(block.get('death'), self.other_clan_name, game.clan if clan is None else clan, self.random_cat)
                    _ww_short_death_history(self, cat, death_history)
            # new_cat history
            for abbr in block['cats']:
                if 'n_c' in abbr:
                    for i, new_cat_objects in enumerate(self.new_cats):
                        if new_cat_objects[i].dead:
                            death_history = history_text_adjust(block.get('death'), self.other_clan_name, game.clan if clan is None else clan, self.random_cat)
                            new_cat_objects[i].history.add_death(death_history, other_cat=self.random_cat)

    def handle_injury(self, *, clan=None):
        """
        assigns an injury to involved cats and then assigns possible histories
        """
        # if no injury block, then no injury gets assigned
        if not self.injury:
            return
        if 'health' not in self.types:
            self.types.append('health')
        # now go through each injury block
        for block in self.injury:
            cats_affected = block['cats']
            potential_scars = block.get('scars', ())
            # find all possible injuries
            possible_injuries = []
            for injury in block['injuries']:
                if injury in constants.INJURY_GROUPS:
                    possible_injuries.extend(constants.INJURY_GROUPS[injury])
                else:
                    possible_injuries.append(injury)
            # give the injury
            for abbr in cats_affected:
                # MAIN CAT
                if abbr == 'm_c':
                    injury = choice(possible_injuries)
                    _ww_injury_history.acquire(self, self.main_cat, 'm_c', injury, potential_scars, illnesses=_ww_event_illnesses, injuries=_ww_event_injuries, native=_ww_clinical.acquire, adjust=history_text_adjust, clan=game.clan if clan is None else clan)
                # RANDOM CAT
                elif abbr == 'r_c':
                    injury = choice(possible_injuries)
                    _ww_injury_history.acquire(self, self.random_cat, 'r_c', injury, potential_scars, illnesses=_ww_event_illnesses, injuries=_ww_event_injuries, native=_ww_clinical.acquire, adjust=history_text_adjust, clan=game.clan if clan is None else clan)
                # NEW CATS
                elif 'n_c' in abbr:
                    for new_cat in _ww_injury_history.new_group(self, abbr):
                        injury = choice(possible_injuries)
                        _ww_injury_history.acquire(self, new_cat, abbr, injury, potential_scars, illnesses=_ww_event_illnesses, injuries=_ww_event_injuries, native=_ww_clinical.acquire, adjust=history_text_adjust, clan=game.clan if clan is None else clan)

    def handle_injury_history(self, cat, cat_abbr, injury=None, *, clan=None):
        """
        handle injury histories
        :param cat: the cat object for cat being injured
        :param cat_abbr: the abbreviation used for this cat within the event format (i.e. m_c, r_c, ect)
        :param injury: the injury being given, if in classic then leave this as the default None
        """
        # TODO: problematic as we currently cannot mark who is the r_c and who is the m_c
        #  should consider if we can have history text be converted to use the cat's ID number in place of abbrs
        # if injury is false then this is classic, and they just need scar history
        _ww_injury_history.record(self, cat, cat_abbr, injury, history_text_adjust, game.clan if clan is None else clan)

    def handle_freshkill_supply(self, block):
        """
        handles adjusting the amount of freshkill according to info in block
        :param block: supplies block
        """
        if game.clan.game_mode == 'classic':
            return
        if 'misc' not in self.types:
            self.types.append('misc')
        total_amount = game.clan.freshkill_pile.total_amount
        adjustment = block['adjust']
        reduce_amount = 0
        increase_amount = 0
        if adjustment == 'reduce_full':
            reduce_amount = int(total_amount)
        elif adjustment == 'reduce_half':
            reduce_amount = int(total_amount / 2)
        elif adjustment == 'reduce_quarter':
            reduce_amount = int(total_amount / 4)
        elif adjustment == 'reduce_eighth':
            reduce_amount = int(total_amount / 8)
        elif adjustment.startswith('reduce_') and adjustment.split('_', 1)[1].isdigit():
            reduce_amount = min(total_amount, int(adjustment.split('_', 1)[1]))
        elif 'increase' in adjustment:
            increase_amount = adjustment.split('_')[1]
            increase_amount = int(increase_amount)
        if reduce_amount != 0:
            game.clan.freshkill_pile.remove_freshkill(reduce_amount, take_random=True)
        if increase_amount != 0:
            game.clan.freshkill_pile.add_freshkill(increase_amount)
        game.freshkill_event_list.append(self.text)

    def handle_herb_supply(self, block):
        """
        handles adjusting herb supply according to info in event block
        :param block: supplies block
        """
        if _ww_foreign_short.herb_aid.apply(self, block, game):
            return
        herb_supply = game.clan.herb_supply
        adjustment = block['adjust']
        supply_type = block['type']
        trigger = block['trigger']
        herb_list = []
        # adjust entire herb store
        if supply_type == 'all_herb':
            for herb, count in herb_supply.entire_supply.items():
                herb_list.append(herb)
                if adjustment == 'reduce_full':
                    herb_supply.remove_herb(herb, count)
                elif adjustment == 'reduce_half':
                    herb_supply.remove_herb(herb, count / 2)
                elif adjustment == 'reduce_quarter':
                    herb_supply.remove_herb(herb, count / 4)
                elif adjustment == 'reduce_eighth':
                    herb_supply.remove_herb(herb, count / 8)
                elif 'increase' in adjustment:
                    herb_supply.add_herb(herb, adjustment.split('_')[1])
        # if we weren't adjusted the whole herb store, then adjust an individual
        else:
            # picking a random herb to adjust
            if supply_type == 'any_herb':
                possible_herbs = []
                for herb in herb_supply.entire_supply:
                    if 'always' in trigger:
                        possible_herbs.append(herb)
                    rating = herb_supply.get_herb_rating(herb)
                    if rating in trigger:
                        possible_herbs.append(herb)
                self.chosen_herb = choice(possible_herbs)
            # if it wasn't a random herb or all herbs, then it's one specific herb
            else:
                self.chosen_herb = supply_type
            herb_list.append(i18n.t(f'conditions.herbs.{self.chosen_herb}', count=2))
            # now adjust the supply for the chosen_herb
            total_herb = herb_supply.total_of_herb(self.chosen_herb)
            if adjustment == 'reduce_full':
                herb_supply.remove_herb(self.chosen_herb, total_herb)
            elif adjustment == 'reduce_half':
                herb_supply.remove_herb(self.chosen_herb, total_herb / 2)
            elif adjustment == 'reduce_quarter':
                herb_supply.remove_herb(self.chosen_herb, total_herb / 4)
            elif adjustment == 'reduce_eighth':
                herb_supply.remove_herb(self.chosen_herb, total_herb / 8)
            elif 'increase' in adjustment:
                herb_supply.add_herb(self.chosen_herb, int(adjustment.split('_')[1]))
        if 'reduce' in adjustment:
            self.herb_notice = i18n.t('screens.med_den.loss_event', herbs=adjust_list_text(herb_list))
        elif 'increase' in adjustment:
            self.herb_notice = i18n.t('screens.med_den.gain_event', herbs=adjust_list_text(herb_list))

    def __repr__(self):
        return f'{self.event_id} ({self.sub_type})'

    def _ww_mortality_native_execute(self, other_clan=None, *, injury_residence=None):
        from wilder_worlds_core.leader_injury_reactions import short
        return short(self, game, self._ww_injury_reaction_native, other_clan, injury_residence=injury_residence)

    def execute_event(self, other_clan=None, *, injury_residence=None):
        """
        Handles the execution of this event.
        :param other_clan: the object for the other clan involved in this event
        """
        from wilder_worlds_core.leader_mortality import execute
        return execute(self, game, self._ww_mortality_native_execute, other_clan, injury_residence=injury_residence)

    def gather_future_event(self):
        """
        Handles gathering information for future event
        """
        from wilder_worlds_core.leader_mortality import future
        return future(self, self._ww_mortality_native_future)
from wilder_worlds_core.leader_event_deaths import deaths as _ww_short_deaths, history as _ww_short_death_history
from wilder_worlds_core.heat_incidents import start_recovery as _ww_start_heat_recovery
from expansions.beneath_silverpelt.event_presence import native_short_context as _ww_short_context, native_present_ids as _ww_short_ids, native_pool as _ww_short_pool
from wilder_worlds_core.rescue_events import prepare_short as _ww_prepare_short_rescue
from wilder_worlds_core.rescue_events import attach_short as _ww_attach_short_rescue
from wilder_worlds_core import kit_reception as _ww_kit_reception
from copy import deepcopy as _ww_copy_short_relationships
from wilder_worlds_core import war_injury_actors as _ww_war_injury_actors
_ww_war_injury_actors.install_witness_recording(ShortEvent, Cat, game)
import random as _ww_foreign_short_rng
from wilder_worlds_core import foreign_short_cast as _ww_foreign_short
from wilder_worlds_core.water_locations import install_execute as _ww_install_water_geography
_ww_install_water_geography(ShortEvent, game)
from wilder_worlds_core.sneaking import install_execute as _ww_install_sneaking
_ww_install_sneaking(ShortEvent, game, Cat)
from wilder_worlds_core.twoleg_food import install as _ww_install_food_witness
_ww_install_food_witness(ShortEvent, game, Cat)
from wilder_worlds_core.outsider_greetings import install as _ww_install_outside_greetings
_ww_install_outside_greetings(ShortEvent, game, Cat)
from wilder_worlds_core.sheltered_bonds import install as _ww_install_shelter_bonds
_ww_install_shelter_bonds(ShortEvent, game, Cat)
from wilder_worlds_core.outsider_encounters import install as _ww_install_outsider_encounters
_ww_install_outsider_encounters(ShortEvent, game, Cat)
from wilder_worlds_core.hired_attacks import install as _ww_install_hired_attacks
_ww_install_hired_attacks(ShortEvent, game, Cat)
from wilder_worlds_core.short_accessories import install as _ww_install_short_accessories
_ww_install_short_accessories(ShortEvent, game, Cat)
from wilder_worlds_core.path_reflection import install_execute as _ww_install_path_reflection
_ww_install_path_reflection(ShortEvent, game, Cat)
from expansions.interwoven_fates.joining_sources import attach_short as _ww_joining_source
from functools import wraps as _ww_origin_wraps
from wilder_worlds_core import origin_search as _ww_origin_search
_ww_origin_native = ShortEvent.execute_event

@_ww_origin_wraps(_ww_origin_native)
def _ww_origin_execute(self, *args, **kwargs):
    if self.event_id in _ww_origin_search.EVENTS:
        residence = kwargs.get('injury_residence')
        other = args[0] if args else kwargs.get('other_clan')
        if residence is None and '_ww_short_context' in globals() and (not _ww_short_context(self, self.main_cat, check_participants=True)):
            return None
        if residence is not None and (not residence.present(self.main_cat) or not residence.permits(self, other)):
            return None
    return _ww_origin_search.execute(self, game, Cat, lambda *a, **k: _ww_origin_native(self, *a, **k), *args, **kwargs)
ShortEvent.execute_event = _ww_origin_execute
from wilder_worlds_core.wandering import install as _ww_install_wandering
_ww_install_wandering(ShortEvent, game, Cat)
from expansions.echoes_and_embers.vengeance_aid_presence import install_short_event as _ww_aid_install_short_event
_ww_aid_install_short_event(ShortEvent)
from expansions.echoes_and_embers.vengeance_aid_presence import native_pool as _ww_aid_pool
from wilder_worlds_core.social_residence import install_short as _ww_local_social_install
_ww_local_social_install(ShortEvent, game)
from wilder_worlds_core import shared_adventures as _ww_shared_adventures
_ww_shared_adventures.install(ShortEvent, game, Cat)
from wilder_worlds_core.close_gifts import install as _ww_close_gifts_install
_ww_close_gifts_install(ShortEvent, game, Cat)
import random as _ww_gift_rng
from wilder_worlds_core import gift_participants as _ww_gift_participants
_ww_gift_participants.install_short(ShortEvent, game, Cat)
from wilder_worlds_core.murder_confessions import install as _ww_install_murder_confessions
_ww_install_murder_confessions(ShortEvent, game, Cat)
from wilder_worlds_core import leader_event_privacy as _ww_leader_news
from functools import wraps as _ww_realism_wraps
from wilder_worlds_core import event_realism as _ww_realism
from wilder_worlds_core import clinical_incidents as _ww_clinical
from wilder_worlds_core import injury_history as _ww_injury_history
from wilder_worlds_core import bird_encounters as _ww_birds
from wilder_worlds_core import outdoor_incidents as _ww_outdoors
from scripts.cat.constants import ILLNESSES as _ww_event_illnesses, INJURIES as _ww_event_injuries
_ww_realism_native_execute = ShortEvent.execute_event

@_ww_realism_wraps(_ww_realism_native_execute)
def _ww_realism_execute(self, *args, **kwargs):
    return _ww_outdoors.execute(self, Cat, game, lambda *a, **k: _ww_birds.execute(self, Cat, game, lambda *a, **k: _ww_clinical.execute(self, Cat, game, lambda *a, **k: _ww_realism.execute(self, Cat, game, lambda *a, **k: _ww_realism_native_execute(self, *a, **k), *a, **k), *a, **k), *a, **k), *args, **kwargs)
ShortEvent.execute_event = _ww_realism_execute
from wilder_worlds_core import fire_context as _ww_fire
_ww_fire_native_short = ShortEvent.execute_event

def _ww_fire_execute(self, *args, **kwargs):
    return _ww_fire.execute(self, Cat, game, lambda *a, **k: _ww_fire_native_short(self, *a, **k), *args, **kwargs)
ShortEvent.execute_event = _ww_fire_execute
from wilder_worlds_core import water_sharing as _ww_water_sharing
_ww_native_water_sharing = ShortEvent.execute_event

def _ww_execute_water_sharing(self, *args, **kwargs):
    return _ww_water_sharing.execute(self, Cat, game, lambda *a, **k: _ww_native_water_sharing(self, *a, **k), *args, **kwargs)
ShortEvent.execute_event = _ww_execute_water_sharing
from wilder_worlds_core import mediator_crush as _ww_mediator_crush
import random as _ww_mediator_crush_rng
ShortEvent.execute_event = _ww_mediator_crush.boundary(ShortEvent.execute_event, Cat, game, _ww_mediator_crush_rng)
_ww_foreign_short.install_residence(ShortEvent, game, Cat)
from wilder_worlds_core.leadership_reactions import install_event as _ww_leadership_reaction_event
_ww_leadership_reaction_event(ShortEvent, Cat, game)
from wilder_worlds_core.hostile_border_injuries import reported as _ww_coastal_reported
from wilder_worlds_core import outsider_scent_sources as _ww_scent_sources
from wilder_worlds_core import remembrance as _ww_remembrance
_ww_remembrance.install_short(ShortEvent, Cat, game)

from wilder_worlds_core.accessory_talk import short_gift_choice as _ww_short_gift_choice

# Original LifeGen notes for source that has since changed.
# check if the bodies are retrievable
# kill cats
