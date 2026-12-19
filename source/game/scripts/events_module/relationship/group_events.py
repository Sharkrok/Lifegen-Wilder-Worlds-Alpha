import os
from copy import deepcopy
from random import choice, shuffle
import i18n.config
from scripts.game_structure import constants
from scripts.cat.cats import Cat
from scripts.cat_relations.interaction import create_group_interaction, GroupInteraction
from scripts.cat_relations.enums import RelType
from scripts.event_class import Single_Event
from scripts.game_structure import game
from scripts.events_module.event_filters import event_for_location, event_for_season, event_for_cat, filter_relationship_type, _check_cat_skills, _check_cat_trait, _check_cat_status, _check_cat_backstory, _check_cat_age
from scripts.events_module.text_adjust import process_text
from scripts.events_module.consequences import change_relationship_values
from scripts.game_structure.localization import load_lang_resource

class GroupEvents:
    abbreviations_cat_id = {}
    cat_abbreviations_counter = {}
    chosen_interaction = None
    current_lang = None

    @classmethod
    def rebuild_dicts(cls):
        cls.GROUP_INTERACTION_MASTER_DICT = {}
        directory = 'events/relationship_events/group_interactions'
        for cat_amount in os.listdir(os.path.join('resources', 'lang', i18n.config.get('fallback'), directory)):
            if cat_amount == 'group_types.json':
                continue
            cls.GROUP_INTERACTION_MASTER_DICT[cat_amount] = {}
            for file in ('positive.json', 'negative.json'):
                cls.GROUP_INTERACTION_MASTER_DICT[cat_amount][file[:-5]] = create_group_interaction(load_lang_resource(f'{directory}/{cat_amount}/{file}'))

    @staticmethod
    def start_interaction(cat: Cat, interact_cats: list) -> list:
        """Start to define the possible group interactions.

        Parameters
        ----------
        cat : Cat
            the main cat
        interact_cats : list
            a list of cats, which are open to interact with the main cat

        Returns
        -------
        list
            returns the list of the cat id's, which interacted with each other
        """
        from wilder_worlds_core.social_scenes import scene_line
        from wilder_worlds_core.social_residence import candidates
        interact_cats = candidates(None, interact_cats, cat, game.clan)
        if not interact_cats:
            return []
        abbreviations_cat_id = {'m_c': cat.ID}
        if GroupEvents.current_lang != i18n.config.get('locale'):
            GroupEvents.rebuild_dicts()
            GroupEvents.current_lang = i18n.config.get('locale')
        cat_amount = choice(list(GroupEvents.GROUP_INTERACTION_MASTER_DICT.keys()))
        inter_type = choice(['negative', 'positive'])
        if len(interact_cats) < int(cat_amount):
            return []
        for integer in range(int(cat_amount) - 1):
            new_key = 'r_c' + str(integer + 1)
            abbreviations_cat_id[new_key] = None
        possibilities = GroupEvents.GROUP_INTERACTION_MASTER_DICT[cat_amount][inter_type]
        possibilities = GroupEvents.get_main_cat_interactions(possibilities, abbreviations_cat_id)
        possibilities = GroupEvents.get_filtered_interactions(possibilities, int(cat_amount), interact_cats, abbreviations_cat_id)
        if len(possibilities) < 1:
            return []
        chosen_interaction = choice(possibilities)
        GroupEvents.injuring_cats(chosen_interaction, abbreviations_cat_id)
        amount = constants.CONFIG['relationship']['value_change_amount'][chosen_interaction.intensity]
        interaction_str = scene_line(game, cat, chosen_interaction, choice)
        interaction_str = GroupEvents.prepare_text(interaction_str, abbreviations_cat_id)
        interaction_str = i18n.t(f'relationships.{inter_type}_postscript', text=interaction_str)
        if len(chosen_interaction.general_reaction) > 0:
            GroupEvents.influence_general_relationship(amount, abbreviations_cat_id, chosen_interaction, interaction_str)
        else:
            GroupEvents.influence_specific_relationships(amount, abbreviations_cat_id, chosen_interaction, interaction_str)
        ids = list(abbreviations_cat_id.values())
        relevant_event_tabs = ['relation', 'interaction']
        if chosen_interaction.get_injuries:
            relevant_event_tabs.append('health')
        game.cur_events_list.append(Single_Event(interaction_str, relevant_event_tabs, ids))
        return ids

    @staticmethod
    def get_main_cat_interactions(interactions: list, abbreviations_cat_id: dict) -> list:
        """Filter interactions for MAIN cat.

        Parameters
        ----------
        interactions : list
            the interactions which need to be filtered
        biome : str
            biome of the clan
        season : str
            current season of the clan
        abbreviations_cat_id : dict
            dictionary which contains all abbreviation with the belonging cat id

        Returns
        -------
        filtered : list
            a list of interactions, which fulfill the criteria
        """
        filtered_interactions = []
        main_cat = Cat.all_cats[abbreviations_cat_id['m_c']]
        for interact in interactions:
            if not event_for_location(interact.biome):
                continue
            if not event_for_season(interact.season):
                continue
            main_constraint_dict = {}
            if interact.status_constraint.get('m_c'):
                main_constraint_dict['status'] = interact.status_constraint.get('m_c')
            if interact.age_constraint.get('m_c'):
                main_constraint_dict['age'] = interact.age_constraint.get('m_c')
            if interact.trait_constraint.get('m_c'):
                main_constraint_dict['trait'] = interact.trait_constraint.get('m_c')
            if interact.backstory_constraint.get('m_c'):
                main_constraint_dict['backstory'] = interact.backstory_constraint.get('m_c')
            if interact.skill_constraint.get('m_c'):
                main_constraint_dict['skill'] = interact.skill_constraint.get('m_c')
            if not event_for_cat(main_constraint_dict, main_cat):
                continue
            filtered_interactions.append(interact)
        return filtered_interactions

    @staticmethod
    def get_filtered_interactions(interactions: list, amount: int, interact_cats: list, abbreviations_cat_id: dict):
        """First assign which cat is which abbreviation, then filtered interaction list based on all constraints, which include the other cats.

        Parameters
        ----------
        interactions : list
            the interactions which need to be filtered
        amount : int
            the amount of cats which are be needed for these interactions
        interact_cats : list
            a list of cats, which are open to interact with the main cat

        Returns
        -------
        filtered : list
            a list of interactions, which fulfill the criteria

        """
        abbr_per_interaction, cat_abbreviations_counter = GroupEvents.get_abbreviations_possibilities(interactions, int(amount), interact_cats)
        abbr_per_interaction = GroupEvents.remove_abbreviations_missing_cats(abbr_per_interaction)
        abbreviations_cat_id = GroupEvents.set_abbreviations_cats(interact_cats, abbreviations_cat_id, cat_abbreviations_counter)
        not_none = [abbr != None for abbr in abbreviations_cat_id.values()]
        if not all(not_none):
            return []
        filtered = []
        for interact in interactions:
            if interact.id not in abbr_per_interaction.keys():
                continue
            cat_allow_interaction = GroupEvents.cat_allow_interaction(interact, abbreviations_cat_id)
            if not cat_allow_interaction:
                continue
            relationship_allow_interaction = GroupEvents.relationship_allow_interaction(interact, abbreviations_cat_id)
            if not relationship_allow_interaction:
                continue
            filtered.append(interact)
        return filtered

    @staticmethod
    def get_abbreviations_possibilities(interactions: list, amount: int, interact_cats: list) -> tuple:
        """Iterate over all pre-filtered interactions and
        check which cat fulfills skill/trait/status condition of which abbreviation.

        Parameters
        ----------
        interactions : list
            the interactions which need to be filtered
        amount : int
            the amount of cats for the current interaction
        interact_cats : list
            a list of cats, which are open to interact with the main cat
        """
        cat_abbreviations_counter = {}
        possibilities = {}
        base_dictionary = {}
        for integer in range(amount):
            new_key = 'r_c' + str(integer + 1)
            base_dictionary[new_key] = []
        for interact in interactions:
            dictionary = deepcopy(base_dictionary)
            for abbreviation in dictionary:
                dictionary[abbreviation] = []
                if abbreviation in interact.age_constraint:
                    age_ids = [cat.ID for cat in interact_cats if _check_cat_age(cat, interact.age_constraint[abbreviation])]
                else:
                    age_ids = [cat.ID for cat in interact_cats]
                if abbreviation in interact.status_constraint:
                    status_ids = [cat.ID for cat in interact_cats if _check_cat_status(cat, interact.status_constraint[abbreviation])]
                else:
                    status_ids = [cat.ID for cat in interact_cats]
                if abbreviation in interact.skill_constraint:
                    skill_ids = [cat.ID for cat in interact_cats if _check_cat_skills(cat, interact.skill_constraint[abbreviation])]
                else:
                    skill_ids = [cat.ID for cat in interact_cats]
                if abbreviation in interact.trait_constraint:
                    trait_ids = [cat.ID for cat in interact_cats if _check_cat_trait(cat, interact.trait_constraint[abbreviation])]
                else:
                    trait_ids = [cat.ID for cat in interact_cats]
                for cat_id in (cat.ID for cat in interact_cats):
                    if cat_id in status_ids and cat_id in skill_ids and (cat_id in trait_ids) and (cat_id in age_ids):
                        dictionary[abbreviation].append(cat_id)
                        if cat_id in cat_abbreviations_counter and abbreviation in cat_abbreviations_counter[cat_id]:
                            cat_abbreviations_counter[cat_id][abbreviation] += 1
                        elif cat_id in cat_abbreviations_counter and abbreviation not in cat_abbreviations_counter[cat_id]:
                            cat_abbreviations_counter[cat_id][abbreviation] = 1
                        else:
                            cat_abbreviations_counter[cat_id] = {}
                            cat_abbreviations_counter[cat_id][abbreviation] = 1
            possibilities[interact.id] = dictionary
        return (possibilities, cat_abbreviations_counter)

    @staticmethod
    def remove_abbreviations_missing_cats(abbreviations_per_interaction: dict):
        """
        Check which combinations of abbreviations are allowed and possible and which are not, only return a dictionary,
        with possible combinations together with the id for the interaction.
        """
        filtered_abbreviations = {}
        for interaction_id, dictionary in abbreviations_per_interaction.items():
            abbr_length = [len(val) for abr, val in dictionary.items()]
            if not all(abbr_length):
                continue
            filtered_abbreviations[interaction_id] = dictionary
        return filtered_abbreviations

    @staticmethod
    def set_abbreviations_cats(interact_cats: list, abbreviations_cat_id: dict, cat_abbreviations_counter: dict):
        """Choose which cat is which abbreviations."""
        free_to_choose = [cat.ID for cat in interact_cats]
        shuffle(free_to_choose)
        for abbr_key in list(abbreviations_cat_id.keys()):
            if abbr_key == 'm_c':
                continue
            highest_value = 0
            highest_id = None
            for cat_id in free_to_choose:
                if cat_id not in cat_abbreviations_counter:
                    cat_abbreviations_counter[cat_id] = {}
                if abbr_key not in cat_abbreviations_counter[cat_id]:
                    cat_abbreviations_counter[cat_id][abbr_key] = 0
                curr_value = cat_abbreviations_counter[cat_id][abbr_key]
                if highest_value < curr_value:
                    highest_value = curr_value
                    highest_id = cat_id
            abbreviations_cat_id[abbr_key] = highest_id
            if highest_id in free_to_choose:
                free_to_choose.remove(highest_id)
        return abbreviations_cat_id

    @staticmethod
    def relationship_allow_interaction(interaction: GroupInteraction, abbreviations_cat_id: dict):
        """Check if the interaction is allowed with the current chosen cats."""
        for name, rel_constraint in interaction.relationship_constraint.items():
            abbre_from = name.split('_to_')[0]
            abbre_to = name.split('_to_')[1]
            cat_from_id = abbreviations_cat_id[abbre_from]
            cat_to_id = abbreviations_cat_id[abbre_to]
            cat_from = Cat.all_cats[cat_from_id]
            cat_to = Cat.all_cats[cat_to_id]
            if cat_to_id not in cat_from.relationships:
                cat_from.create_one_relationship(cat_to)
                if cat_from.ID not in cat_to.relationships:
                    cat_to.create_one_relationship(cat_from)
            if not filter_relationship_type(group=[cat_from, cat_to], filter_types=rel_constraint):
                return False
        return True

    @staticmethod
    def cat_allow_interaction(interaction: GroupInteraction, abbreviations_cat_id: dict):
        """Check if the assigned cats fulfill the constraints of the interaction."""
        all_fulfilled = True
        for abbr, constraint in interaction.status_constraint.items():
            if abbr == 'm_c':
                continue
            relevant_cat = Cat.all_cats[abbreviations_cat_id[abbr]]
            if not _check_cat_status(relevant_cat, constraint):
                all_fulfilled = False
        if not all_fulfilled:
            return False
        all_fulfilled = True
        for abbr, constraint in interaction.age_constraint.items():
            if abbr == 'm_c':
                continue
            relevant_cat = Cat.all_cats[abbreviations_cat_id[abbr]]
            if not _check_cat_age(relevant_cat, constraint):
                all_fulfilled = False
        if not all_fulfilled:
            return False
        all_fulfilled = True
        for abbr, constraint in interaction.skill_constraint.items():
            if abbr == 'm_c':
                continue
            relevant_cat = Cat.all_cats[abbreviations_cat_id[abbr]]
            if not _check_cat_skills(relevant_cat, constraint):
                all_fulfilled = False
        if not all_fulfilled:
            return False
        all_fulfilled = True
        for abbr, constraint in interaction.trait_constraint.items():
            if abbr == 'm_c':
                continue
            relevant_cat = Cat.all_cats[abbreviations_cat_id[abbr]]
            if not _check_cat_trait(relevant_cat, constraint):
                all_fulfilled = False
        if not all_fulfilled:
            return False
        all_fulfilled = True
        for abbr, constraint in interaction.backstory_constraint.items():
            if abbr == 'm_c':
                continue
            relevant_cat = Cat.all_cats[abbreviations_cat_id[abbr]]
            if not _check_cat_backstory(relevant_cat, constraint):
                all_fulfilled = False
        if not all_fulfilled:
            return False
        all_fulfilled = True
        for abbr, constraint in interaction.has_injuries.items():
            if abbr == 'm_c':
                continue
            relevant_cat = Cat.all_cats[abbreviations_cat_id[abbr]]
            injuries_in_needed = list(filter(lambda inj: inj in constraint, relevant_cat.injuries.keys()))
            if len(injuries_in_needed) <= 0:
                all_fulfilled = False
        if not all_fulfilled:
            return False
        return True

    @staticmethod
    def influence_general_relationship(amount, abbreviations_cat_id, chosen_interaction, log):
        """
        Influence the relationship between all cats with the same amount, defined by the chosen group relationship.
        """
        dictionary = chosen_interaction.general_reaction
        amount_dict = {RelType.ROMANCE: 0, RelType.LIKE: 0, RelType.RESPECT: 0, RelType.TRUST: 0, RelType.COMFORT: 0}
        for key in amount_dict.keys():
            if key in dictionary:
                amount_dict[key] = amount if dictionary[key] == 'increase' else amount * -1
        abbreviations_cat = []
        for cat in abbreviations_cat_id.values():
            abbreviations_cat.append(Cat.fetch_cat(cat))
        for inter_cat in abbreviations_cat:
            change_relationship_values(cats_from=[inter_cat], cats_to=list(abbreviations_cat), log=log, **amount_dict)

    @staticmethod
    def influence_specific_relationships(amount, abbreviations_cat_id, chosen_interaction, log):
        """
        Influence the relationships based on the list of the reaction of the chosen group interaction.
        """
        if len(chosen_interaction.specific_reaction) <= 0:
            return
        for name, dictionary in chosen_interaction.specific_reaction.items():
            abbre_from = name.split('_to_')[0]
            abbre_to = name.split('_to_')[1]
            cat_from_id = abbreviations_cat_id[abbre_from]
            cat_to_id = abbreviations_cat_id[abbre_to]
            cat_from = Cat.all_cats[cat_from_id]
            cat_to = Cat.all_cats[cat_to_id]
            amount_dict = {RelType.ROMANCE: 0, RelType.LIKE: 0, RelType.RESPECT: 0, RelType.TRUST: 0, RelType.COMFORT: 0}
            for key in amount_dict.keys():
                if key in dictionary:
                    amount_dict[key] = amount if dictionary[key] == 'increase' else amount * -1
            change_relationship_values(cats_from=[cat_from], cats_to=[cat_to], log=log, **amount_dict)

    @staticmethod
    def injuring_cats(chosen_interaction, abbreviations_cat_id):
        """
        Injuring the cats based on the list of the injuries of the chosen group interaction.
        """
        if not chosen_interaction.get_injuries.items:
            return
        for abbreviations, injury_dict in chosen_interaction.get_injuries.items():
            if 'injury_names' not in injury_dict:
                print(f'ERROR: there are no injury names in the chosen interaction {chosen_interaction.id}.')
                continue
            injured_cat = Cat.all_cats[abbreviations_cat_id[abbreviations]]
            injuries = []
            for inj in injury_dict['injury_names']:
                injured_cat.get_injured(inj, True)
                injuries.append(inj)
            possible_scar = GroupEvents.prepare_text(injury_dict['scar_text'], abbreviations_cat_id) if 'scar_text' in injury_dict else None
            possible_death = GroupEvents.prepare_text(injury_dict['death_text'], abbreviations_cat_id) if 'death_text' in injury_dict else None
            if injured_cat.status.is_leader:
                possible_death = GroupEvents.prepare_text(injury_dict['death_leader_text'], abbreviations_cat_id) if 'death_leader_text' in injury_dict else None
            if possible_death or possible_scar:
                for condition in injuries:
                    injured_cat.history.add_possible_history(condition, death_text=possible_death, scar_text=possible_scar)

    @staticmethod
    def prepare_text(text: str, abbreviations_cat_id: dict) -> str:
        """Prep the text based of the amount of cats and the assigned abbreviations."""
        replace_dict = {}
        for abbr, cat_id in abbreviations_cat_id.items():
            replace_dict[abbr] = (str(Cat.all_cats[cat_id].name), choice(Cat.all_cats[cat_id].pronouns))
        return process_text(text, replace_dict)
