from integration.quarter_moon.native_health import risk_hit as _ww_week_risk_hit
import random
from copy import deepcopy
from typing import Dict, List
import i18n
import ujson
import logging
from scripts.cat.cats import Cat
from scripts.cat.enums import CatAge, CatRank
from scripts.clan_package.settings import get_clan_setting
from scripts.clan_resources.freshkill import FRESHKILL_ACTIVE, MAL_PERCENTAGE, STARV_PERCENTAGE
from scripts.conditions import medicine_cats_can_cover_clan, get_amount_cat_for_one_medic
from scripts.event_class import Single_Event
from scripts.events_module.short.scar_events import Scar_Events
from scripts.events_module.short.short_event_generation import create_short_event
from scripts.game_structure import constants
from scripts.game_structure.game.switches import Switch, switch_get_value, switch_append_list_value
from scripts.game_structure import game
from scripts.game_structure.localization import load_lang_resource
from scripts.events_module.text_adjust import event_text_adjust, get_leader_life_notice
from scripts.clan_package.get_clan_cats import find_alive_cats_with_rank
logger = logging.getLogger(__name__)
from wilder_worlds_core.grief_transition import capture as _ww_capture_grief_transition, preserve as _ww_preserve_grief_transition

class Condition_Events:
    """All events with a connection to conditions."""
    resource_directory = 'resources/dicts/conditions/'
    current_loaded_lang = None
    with open(f'{resource_directory}illnesses.json', 'r', encoding='utf-8') as read_file:
        ILLNESSES = ujson.loads(read_file.read())
    with open(f'{resource_directory}injuries.json', 'r', encoding='utf-8') as read_file:
        INJURIES = ujson.loads(read_file.read())
    with open('resources/dicts/conditions/permanent_conditions.json', 'r', encoding='utf-8') as read_file:
        PERMANENT = ujson.loads(read_file.read())
    with open('resources/dicts/conditions/illnesses_seasons.json', 'r', encoding='utf-8') as read_file:
        ILLNESSES_SEASON_LIST = ujson.loads(read_file.read())
    PERM_CONDITION_RISK_STRINGS: Dict[str, Dict[str, List[str]]] = {}
    ILLNESS_RISK_STRINGS: Dict[str, Dict[str, List[str]]] = {}
    INJURY_RISK_STRINGS: Dict[str, Dict[str, List[str]]] = {}
    CONGENITAL_CONDITION_GOT_STRINGS: Dict[str, List[str]] = {}
    PERMANENT_CONDITION_GOT_STRINGS: Dict[str, List[str]] = {}
    ILLNESS_GOT_STRINGS: Dict[str, List[str]] = {}
    ILLNESS_HEALED_STRINGS: Dict[str, List[str]] = {}
    INJURY_HEALED_STRINGS: Dict[str, List[str]] = {}
    INJURY_DEATH_STRINGS: Dict[str, List[str]] = {}
    ILLNESS_DEATH_STRINGS: Dict[str, List[str]] = {}

    @classmethod
    def rebuild_strings(cls):
        if cls.current_loaded_lang == i18n.config.get('locale'):
            return
        resources = [('PERM_CONDITION_RISK_STRINGS', 'risk_strings/permanent_condition_risk_strings.json'), ('ILLNESS_RISK_STRINGS', 'risk_strings/illness_risk_strings.json'), ('INJURY_RISK_STRINGS', 'risk_strings/injuries_risk_strings.json'), ('CONGENITAL_CONDITION_GOT_STRINGS', 'condition_got_strings/gain_congenital_condition_strings.json'), ('PERMANENT_CONDITION_GOT_STRINGS', 'condition_got_strings/gain_permanent_condition_strings.json'), ('ILLNESS_GOT_STRINGS', 'condition_got_strings/gain_illness_strings.json'), ('ILLNESS_HEALED_STRINGS', 'healed_and_death_strings/illness_healed_strings.json'), ('INJURY_HEALED_STRINGS', 'healed_and_death_strings/injury_healed_strings.json'), ('INJURY_DEATH_STRINGS', 'healed_and_death_strings/injury_death_strings.json'), ('ILLNESS_DEATH_STRINGS', 'healed_and_death_strings/illness_death_strings.json')]
        for class_property, file in resources:
            setattr(cls, class_property, load_lang_resource(f'conditions/{file}'))
        cls.current_loaded_lang = i18n.config.get('locale')

    @staticmethod
    def handle_nutrient(cat: Cat, nutrition_info: dict) -> None:
        from expansions.beneath_silverpelt.native_protection import attempt_serial, protected_since, corrected_text
        "\n        Handles gaining conditions or death for cats with low nutrient.\n        This function should only be called if the game is in 'expanded' or 'cruel season' mode.\n\n        Starvation and malnutrtion must be handled separately from other illnesses due to their distinct death triggers.\n\n            Parameters\n            ----------\n            cat : Cat\n                the cat which has to be checked and updated\n            nutrition_info : dict\n                dictionary of all nutrition information (can be found in the freshkill pile)\n        "
        if not FRESHKILL_ACTIVE:
            return
        if cat.ID not in nutrition_info.keys():
            logger.error('Could not find cat with ID %s (%s) in the nutrition information.', cat.ID, str(cat.name))
            return
        cat_nutrition = nutrition_info[cat.ID]
        event = None
        illness = None
        heal = False
        Condition_Events.rebuild_strings()
        if cat_nutrition.percentage <= 0:
            text = ''
            if cat.status.is_leader:
                _ww_leader_counter(cat, game).remaining -= 1
                text = _ww_leader_notice(cat, game, get_leader_life_notice)
            possible_string_list = Condition_Events.ILLNESS_DEATH_STRINGS['starving']
            event = random.choice(possible_string_list) + ' ' + text
            history_event = possible_string_list[0]
            event = event_text_adjust(Cat, event.strip(), main_cat=cat)
            cat.history.add_death(condition='starving', death_text=history_event.strip())
            cat.die()
            if cat.status.is_leader and _ww_leader_counter(cat, game).remaining > 0:
                mal_score = nutrition_info[cat.ID].max_score / 100 * (MAL_PERCENTAGE + 1)
                nutrition_info[cat.ID].current_score = round(mal_score, 2)
                cat.get_ill('malnourished')
            types = ['birth_death']
            game.cur_events_list.append(Single_Event(corrected_text(event, [cat]), types, cat_dict={'m_c': cat}))
            return
        if cat_nutrition.percentage > MAL_PERCENTAGE and cat.is_ill() and ('malnourished' in cat.illnesses):
            illness = 'malnourished'
            event = random.choice(Condition_Events.ILLNESS_HEALED_STRINGS['malnourished'])
            heal = True
        elif cat_nutrition.percentage > STARV_PERCENTAGE and cat.is_ill() and ('starving' in cat.illnesses):
            if cat_nutrition.percentage < MAL_PERCENTAGE:
                if 'malnourished' not in cat.illnesses:
                    cat.get_ill('malnourished')
                illness = 'starving'
                heal = True
            else:
                illness = 'starving'
                heal = True
        elif MAL_PERCENTAGE >= cat_nutrition.percentage > STARV_PERCENTAGE:
            if cat.status.rank in (CatRank.KITTEN, CatRank.ELDER):
                illness = 'starving'
            else:
                illness = 'malnourished'
        elif cat_nutrition.percentage <= STARV_PERCENTAGE:
            illness = 'starving'
        if heal:
            event = random.choice(Condition_Events.ILLNESS_HEALED_STRINGS[illness])
            cat.illnesses.pop(illness)
        elif not heal and illness:
            event = random.choice(Condition_Events.ILLNESS_GOT_STRINGS[illness])
            cat.get_ill(illness)
        if event:
            event_text = event_text_adjust(Cat, event, main_cat=cat)
            types = ['health']
            game.cur_events_list.append(Single_Event(event_text, types, cat_dict={'m_c': cat}))

    @staticmethod
    def handle_illnesses(cat, season=None):
        """
        This function handles the illnesses overall by randomly making cat ill (or not).
        It will return a bool to indicate if the cat is dead.
        """
        triggered = False
        if cat.dead:
            if cat.dead:
                triggered = True
            return triggered
        event_string = None
        cat_dict = {'m_c': cat}
        if cat.is_ill():
            event_string, cat_dict = Condition_Events.handle_already_ill(cat)
        else:
            random_number = int(random.random() * game.get_config_value('condition_related', f'{game.clan.game_mode}_illness_chance'))
            if not cat.dead and (not cat.is_ill()) and (random_number <= 10) and (not event_string):
                if _ww_clan_focus.for_cat(game, cat):
                    stopping_chance = constants.CONFIG['focus']['rest_and_recover']['illness_prevent']
                    if not int(random.random() * stopping_chance):
                        return triggered
                season_dict = Condition_Events.ILLNESSES_SEASON_LIST[season]
                possible_illnesses = []
                for illness_name in season_dict:
                    possible_illnesses += [illness_name] * season_dict[illness_name]
                random_index = int(random.random() * len(possible_illnesses))
                chosen_illness = possible_illnesses[random_index]
                if chosen_illness == 'kittencough' and (not cat.status.rank.is_baby()):
                    chosen_illness = 'whitecough'
                try:
                    event_string = random.choice(Condition_Events.ILLNESS_GOT_STRINGS[chosen_illness])
                except KeyError:
                    chosen_illness = i18n.t(f'conditions.illnesses.{chosen_illness}')
                    event_string = i18n.t('defaults.illness_get_event', illness=chosen_illness)
                    event_string.replace('conditions.illnesses.', '')
                cat.get_ill(chosen_illness)
                event_string = event_text_adjust(Cat, text=event_string, main_cat=cat)
        if event_string:
            types = ['health']
            if cat.dead:
                types.append('birth_death')
            game.cur_events_list.append(Single_Event(event_string, types, cat_dict=cat_dict))
        if cat.dead:
            triggered = True
        else:
            triggered = False
        return triggered

    @staticmethod
    def handle_injuries(cat, random_cat=None):
        """
        This function handles injuries overall by randomly injuring cat (or not).
        Returns: boolean - if an event was triggered
        """
        triggered = False
        random_number = int(random.random() * game.get_config_value('condition_related', f'{game.clan.game_mode}_injury_chance', war_subject=cat))
        if cat.dead:
            triggered = True
            return triggered
        if constants.CONFIG['event_generation']['debug_type_override'] == 'injury' and random_cat:
            create_short_event(event_type='health', main_cat=cat, random_cat=random_cat)
        if cat.is_injured():
            for injury in cat.injuries:
                if injury == 'pregnant' and cat.ID not in game.clan.pregnancy_data:
                    logger.warning('deleted pregnancy condition of %s due to missing pregnancy info.', cat.ID)
                    del cat.injuries[injury]
                    return triggered
                elif injury == 'pregnant':
                    return triggered
            triggered = Condition_Events.handle_already_injured(cat)
        else:
            if not triggered and cat.personality.trait in ('adventurous', 'bold', 'daring', 'confident', 'ambitious', 'bloodthirsty', 'fierce', 'strict', 'troublesome', 'vengeful', 'impulsive') and (random_number <= 15):
                triggered = True
            elif not triggered and random_number <= 5:
                triggered = True
            if triggered:
                if _ww_clan_focus.for_cat(game, cat):
                    stopping_chance = constants.CONFIG['focus']['rest_and_recover']['injury_prevent']
                    if not int(random.random() * stopping_chance):
                        return False
                create_short_event(event_type='health', main_cat=cat, random_cat=random_cat)
        if cat.status.rank != CatRank.LEADER:
            if cat.dead:
                triggered = True
            else:
                triggered = False
        return triggered

    @staticmethod
    def handle_permanent_conditions(cat, condition=None, injury_name=None, scar=None, born_with=False):
        """
        this function handles overall the permanent conditions of a cat.
        returns boolean if event was triggered
        """
        scar_to_condition = {'THREE': ['one bad eye', 'failing eyesight'], 'FOUR': ['weak leg'], 'LEFTEAR': ['partial hearing loss'], 'RIGHTEAR': ['partial hearing loss'], 'NOLEFTEAR': ['partial hearing loss'], 'NORIGHTEAR': ['partial hearing loss'], 'NOEAR': ['partial hearing loss', 'deaf'], 'NOPAW': ['lost a leg'], 'NOTAIL': ['lost their tail'], 'HALFTAIL': ['lost their tail'], 'BRIGHTHEART': ['one bad eye'], 'LEFTBLIND': ['one bad eye', 'failing eyesight'], 'RIGHTBLIND': ['one bad eye', 'failing eyesight'], 'BOTHBLIND': ['failing eyesight', 'blind'], 'MANLEG': ['weak leg', 'twisted leg'], 'RATBITE': ['weak leg'], 'LEGBITE': ['weak leg'], 'TOETRAP': ['weak leg'], 'HINDLEG': ['weak leg'], 'THROAT': ['damaged throat']}
        scarless_conditions = ('weak leg', 'paralyzed', 'raspy lungs', 'wasting disease', 'blind', 'failing eyesight', 'one bad eye', 'partial hearing loss', 'deaf', 'constant joint pain', 'constantly dizzy', 'recurring shock', 'lasting grief', 'persistent headaches', 'selective mutism', 'absent', 'crooked jaw')
        got_condition = False
        perm_condition = None
        possible_conditions = []
        if injury_name is not None:
            if scar is not None and scar in scar_to_condition:
                possible_conditions = scar_to_condition.get(scar)
                perm_condition = random.choice(possible_conditions)
            elif scar is None:
                try:
                    if Condition_Events.INJURIES[injury_name] is not None:
                        conditions = Condition_Events.INJURIES[injury_name]['cause_permanent']
                        for x in conditions:
                            if x in scarless_conditions:
                                possible_conditions.append(x)
                        if len(possible_conditions) > 0 and (not int(random.random() * constants.CONFIG['condition_related']['permanent_condition_chance'])):
                            perm_condition = random.choice(possible_conditions)
                        else:
                            return perm_condition
                except KeyError:
                    logger.error("%s couldn't be found in injury dict! No permanent condition possible.", injury_name)
                    return perm_condition
            else:
                logger.info('%s for %s is either or is not in scar_to_condition dict. Only report if you feel the scar should have resulted in a permanent condition.', scar, injury_name)
        elif condition is not None:
            perm_condition = condition
        if perm_condition is not None:
            got_condition = cat.get_permanent_condition(perm_condition, born_with)
        if got_condition is True:
            return perm_condition

    @staticmethod
    def handle_already_ill(cat):
        from expansions.beneath_silverpelt.native_protection import attempt_serial, protected_since, corrected_text
        starting_life_count = _ww_leader_counter(cat, game).remaining
        cat.healed_condition = False
        event_list = []
        illness_progression = {'running nose': 'whitecough', 'kittencough': 'whitecough', 'whitecough': 'greencough', 'greencough': 'yellowcough', 'yellowcough': 'redcough', 'an infected wound': 'a festering wound', 'heat exhaustion': 'heat stroke', 'stomachache': 'diarrhea', 'grief stricken': 'lasting grief'}
        cat_dict = {'m_c': cat}
        Condition_Events.rebuild_strings()
        illnesses = deepcopy(cat.illnesses)
        for illness in illnesses:
            if illness in switch_get_value(Switch.skip_conditions):
                continue
            _ww_guard_before = attempt_serial(cat)
            skipped = cat.moon_skip_illness(illness)
            if protected_since(cat, _ww_guard_before):
                event_list.append(corrected_text('', [cat]).strip())
                break
            if skipped is True:
                continue
            if cat.dead or (cat.status.is_leader and starting_life_count != _ww_leader_counter(cat, game).remaining):
                try:
                    possible_string_list = Condition_Events.ILLNESS_DEATH_STRINGS[illness]
                    event = random.choice(possible_string_list)
                    history_event = possible_string_list[0]
                except KeyError:
                    logging.warning('%s does not have an illness death string, placeholder used.', illness)
                    event = i18n.t('defaults.illness_death_event')
                    history_event = i18n.t('defaults.illness_death_history')
                event = event_text_adjust(Cat, event, main_cat=cat)
                if cat.status.is_leader:
                    event = event + ' ' + _ww_leader_notice(cat, game, get_leader_life_notice)
                cat.history.add_death(condition=illness, death_text=history_event.strip())
                event_list.clear()
                event_list.append(event)
                game.herb_events_list.append(event)
                break
            if cat.status.is_leader and starting_life_count != _ww_leader_counter(cat, game).remaining:
                break
            elif cat.healed_condition is True:
                cat.history.remove_possible_history(illness)
                switch_append_list_value(Switch.skip_conditions, illness)
                try:
                    possible_string_list = Condition_Events.ILLNESS_HEALED_STRINGS[illness]
                except:
                    print("couldn't find illness")
                event = Condition_Events.get_valid_string_from_list(possible_string_list, cat)
                event_list.append(event)
                game.herb_events_list.append(event)
                try:
                    cat.illnesses.pop(illness)
                except:
                    print('ERROR: removing illness')
                if illness in ('an infected wound', 'a festering wound'):
                    for injury in cat.injuries:
                        keys = cat.injuries[injury].keys()
                        if 'complication' in keys:
                            cat.injuries[injury]['complication'] = None
                    for condition in cat.permanent_condition:
                        keys = cat.permanent_condition[condition].keys()
                        if 'complication' in keys:
                            cat.permanent_condition[condition]['complication'] = None
                cat.healed_condition = False
                continue
            Condition_Events.give_risks(cat, event_list, cat_dict, illness, illness_progression, illnesses, cat.illnesses)
        event_string = None
        if len(event_list) > 0:
            event_string = ' '.join(event_list)
        return (event_string, cat_dict)

    @staticmethod
    def get_valid_string_from_list(event_list: list[str], cat: Cat) -> str:
        med_cats = _ww_patient_medics(Cat, game, cat, [CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE], working=True)
        allowed_events = []
        for event in event_list:
            if 'r_c' in event:
                if med_cats:
                    allowed_events.append(event)
            else:
                allowed_events.append(event)
        return event_text_adjust(Cat, random.choice(allowed_events), main_cat=cat, random_cat=random.choice(med_cats) if med_cats else None)

    @staticmethod
    def handle_already_injured(cat):
        from wilder_worlds_core import recovery_notices
        from expansions.beneath_silverpelt.native_protection import attempt_serial, protected_since, corrected_text
        '\n        This function handles, when the cat is already injured\n        Returns: True if an event was triggered, False if nothing happened\n        '
        Condition_Events.rebuild_strings()
        triggered = False
        event_list = []
        injury_progression = {'poisoned': 'redcough', 'shock': 'lingering shock'}
        cat_dict = {'m_c': cat}
        starting_life_count = _ww_leader_counter(cat, game).remaining
        injuries = deepcopy(cat.injuries)
        for injury in injuries:
            if injury in switch_get_value(Switch.skip_conditions):
                continue
            _ww_guard_before = attempt_serial(cat)
            skipped = cat.moon_skip_injury(injury)
            if protected_since(cat, _ww_guard_before):
                event_list.append(corrected_text('', [cat]).strip())
                triggered = True
                break
            if skipped:
                continue
            if cat.dead or (cat.status.is_leader and starting_life_count != _ww_leader_counter(cat, game).remaining):
                triggered = True
                try:
                    possible_string_list = Condition_Events.INJURY_DEATH_STRINGS[injury]
                    event = random.choice(possible_string_list)
                    history_text = possible_string_list[0]
                except KeyError:
                    logging.warning('%s does not have an injury death string, placeholder used.', injury)
                    event = i18n.t('defaults.injury_death_event')
                    history_text = i18n.t('defaults.injury_death_history')
                event = event_text_adjust(Cat, event, main_cat=cat)
                if cat.status.is_leader:
                    event = event + ' ' + _ww_leader_notice(cat, game, get_leader_life_notice)
                cat.history.add_death(condition=injury, death_text=history_text.strip())
                event_list.clear()
                event_list.append(event)
                game.herb_events_list.append(event)
                break
            elif cat.healed_condition:
                switch_append_list_value(Switch.skip_conditions, injury)
                triggered = True
                event, scar_given = Scar_Events.handle_scars(cat, injury)
                if not scar_given:
                    try:
                        event = Condition_Events.get_valid_string_from_list(Condition_Events.INJURY_HEALED_STRINGS[injury], cat)
                    except KeyError:
                        logger.warning("%s couldn't be found in the healed strings dict! placeholder used.", injury)
                        new_injury = i18n.t(f'conditions.injuries.{injury}')
                        new_injury.replace('conditions.injuries.', '')
                        event = i18n.t('defaults.injury_healed_event', injury=new_injury)
                if injury == 'recovering from birth' and (not scar_given):
                    event = recovery_notices.birth_text(cat, Cat.all_cats, event, i18n.config.get('locale'))
                event = event_text_adjust(Cat, event, main_cat=cat)
                game.herb_events_list.append(event)
                cat.history.remove_possible_history(injury)
                cat.injuries.pop(injury)
                cat.healed_condition = False
                condition_got = Condition_Events.handle_permanent_conditions(cat, injury_name=injury, scar=scar_given)
                if condition_got is not None:
                    try:
                        possible_string_list = recovery_notices.permanent_text(Condition_Events.PERMANENT_CONDITION_GOT_STRINGS, injury, condition_got, i18n.config.get('locale'))
                    except KeyError:
                        logger.warning('No string found for %s causing %s. Placeholder used.', injury, condition_got)
                        translated_injury = i18n.t(f'conditions.injuries.{injury}')
                        translated_injury.replace('conditions.injuries.', '')
                        translated_condition = i18n.t(f'conditions.permanent_conditions.{condition_got}')
                        translated_condition.replace('conditions.permanent_conditions.', '')
                        possible_string_list = [i18n.t('defaults.permanent_condition_from_injury_event', injury=translated_injury, condition=translated_condition)]
                        del translated_condition, translated_injury
                    med_list = _ww_patient_medics(Cat, game, cat, [CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE], working=True)
                    if cat in med_list:
                        med_list.remove(cat)
                    if med_list:
                        med_cat = random.choice(med_list)
                    else:
                        med_cat = None
                    accepted_events = []
                    if not med_cat:
                        for string_event in possible_string_list:
                            if 'r_c' not in string_event:
                                accepted_events.append(string_event)
                    else:
                        accepted_events = possible_string_list
                    if not accepted_events:
                        accepted_events = possible_string_list
                    if not accepted_events:
                        continue
                    random_index = random.randrange(0, len(accepted_events))
                    event = accepted_events[random_index]
                    if 'r_c' in event:
                        cat_dict['r_c'] = med_cat
                    event = event_text_adjust(Cat, event, main_cat=cat, random_cat=med_cat)
                if event is not None:
                    event_list.append(event)
                continue
            Condition_Events.give_risks(cat, event_list, cat_dict, injury, injury_progression, injuries, cat.injuries)
        if len(event_list) > 0:
            event_string = ' '.join(event_list)
        else:
            event_string = None
        if event_string:
            types = ['health']
            if cat.dead:
                types.append('birth_death')
            game.cur_events_list.append(Single_Event(event_string, types, cat_dict=cat_dict))
        return triggered

    @staticmethod
    def handle_already_disabled(cat):
        from expansions.beneath_silverpelt.native_protection import attempt_serial, protected_since, corrected_text
        '\n        this function handles what happens if the cat already has a permanent condition.\n        Returns: boolean (if something happened) and the event_string\n        '
        triggered = False
        event_types = ['health']
        event_list = []
        Condition_Events.rebuild_strings()
        condition_progression = {'one bad eye': 'failing eyesight', 'failing eyesight': 'blind', 'partial hearing loss': 'deaf'}
        cat_dict = {'m_c': cat}
        conditions = deepcopy(cat.permanent_condition)
        for condition in conditions:
            prev_lives = _ww_leader_counter(cat, game).remaining
            _ww_guard_before = attempt_serial(cat)
            state = cat.moon_skip_permanent_condition(condition)
            if protected_since(cat, _ww_guard_before):
                event_list.append(corrected_text('', [cat]).strip())
                triggered = True
                break
            if cat.dead or _ww_leader_counter(cat, game).remaining < prev_lives:
                triggered = True
                event_types.append('birth_death')
                translated_condition = i18n.t(f'conditions.permanent_conditions.{condition}')
                event = i18n.t('defaults.complications_death_event', condition=translated_condition)
                if cat.status.is_leader and _ww_leader_counter(cat, game).remaining >= 1:
                    event = i18n.t('defaults.complications_death_event_leader', condition=translated_condition)
                event_list.append(event)
                cat.history.add_death(death_text=i18n.t('defaults.complications_death_history', condition=translated_condition))
                game.herb_events_list.append(event)
                break
            if state == 'skip':
                continue
            if state == 'reveal':
                possible_string_list = Condition_Events.CONGENITAL_CONDITION_GOT_STRINGS[condition]
                random_index = int(random.random() * len(possible_string_list))
                med_list = _ww_patient_medics(Cat, game, cat, [CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE], working=True, sort=True)
                med_cat = None
                has_parents = False
                if cat.parent1 is not None and cat.parent2 is not None:
                    med_parent = False
                    if cat.parent1 in Cat.all_cats:
                        parent1_dead = Cat.all_cats[cat.parent1].dead
                        if Cat.all_cats[cat.parent1].status.rank.is_any_medicine_rank():
                            med_parent = True
                    else:
                        parent1_dead = True
                    if cat.parent2 in Cat.all_cats:
                        parent2_dead = Cat.all_cats[cat.parent2].dead
                        if Cat.all_cats[cat.parent2].status.rank.is_any_medicine_rank():
                            med_parent = True
                    else:
                        parent2_dead = True
                    if not parent1_dead or (not parent2_dead and (not med_parent)):
                        has_parents = True
                if len(med_list) == 0 or not has_parents:
                    if random_index == 0:
                        random_index = 1
                    else:
                        med_cat = None
                else:
                    med_cat = random.choice(med_list)
                    if med_cat == cat:
                        random_index = 1
                        med_cat = None
                event = possible_string_list[random_index]
                event = event_text_adjust(Cat, event, main_cat=cat, random_cat=med_cat)
                event_list.append(event)
                if med_cat:
                    cat_dict['r_c'] = med_cat
                continue
            Condition_Events.give_risks(cat, event_list, cat_dict, condition, condition_progression, conditions, cat.permanent_condition)
        Condition_Events.determine_retirement(cat, triggered)
        if len(event_list) > 0:
            event_string = ' '.join(event_list)
            game.cur_events_list.append(Single_Event(event_string, event_types, cat_dict=cat_dict))
        return

    @staticmethod
    def determine_retirement(cat, triggered):
        if get_clan_setting('retirement') or cat.no_retire:
            return
        if not triggered and (not cat.dead) and (cat.status.rank in (CatRank.APPRENTICE, CatRank.WARRIOR)):
            for condition in cat.permanent_condition:
                if cat.permanent_condition[condition]['severity'] not in ('major', 'severe'):
                    continue
                if cat.permanent_condition[condition]['severity'] == 'severe':
                    retire_chances = {CatAge.NEWBORN: 0, CatAge.KITTEN: 0, CatAge.ADOLESCENT: 50, CatAge.YOUNG_ADULT: 10, CatAge.ADULT: 5, CatAge.SENIOR_ADULT: 5, CatAge.SENIOR: 5}
                else:
                    retire_chances = {CatAge.NEWBORN: 0, CatAge.KITTEN: 0, CatAge.ADOLESCENT: 100, CatAge.YOUNG_ADULT: 80, CatAge.ADULT: 70, CatAge.SENIOR_ADULT: 50, CatAge.SENIOR: 10}
                chance = int(retire_chances.get(cat.age))
                if not int(random.random() * chance):
                    retire_involved = [cat.ID]
                    cat_dict = {'m_c': cat}
                    if cat.age == CatAge.ADOLESCENT:
                        event = i18n.t('hardcoded.condition_retire_adolescent', name=cat.name)
                    elif game.clan.leader is not None:
                        if game.clan.leader.status.alive_in_player_clan and cat.moons < 120:
                            retire_involved.append(game.clan.leader.ID)
                            event = i18n.t('hardcoded.condition_retire_normal')
                        else:
                            event = i18n.t('hardcoded.condition_retire_no_leader')
                    else:
                        event = i18n.t('hardcoded.condition_retire_no_leader')
                    if cat.age == CatAge.ADOLESCENT:
                        event += i18n.t('hardcoded.condition_retire_adolescent_ceremony', clan=game.clan.displayname, newname=cat.name.prefix + cat.name.suffix)
                    cat.retire_cat()
                    game.cur_events_list.append(Single_Event(event_text_adjust(Cat, event, main_cat=cat), 'ceremony', retire_involved, cat_dict=cat_dict))
                    if cat.ID == game.clan.your_cat.ID:
                        if 'retire' not in switch_get_value(Switch.windows_dict):
                            switch_append_list_value(Switch.windows_dict, 'retire')

    @staticmethod
    def give_risks(cat, event_list, cat_dict, condition, progression, conditions, dictionary):
        with _ww_medical_scope(Cat, game, cat):
            _ww_grief_transition = _ww_capture_grief_transition(cat, condition)
            water_related = condition == _ww_water_injury or dictionary[condition].get(_ww_water_related) is True
            Condition_Events.rebuild_strings()
            event_triggered = False
            if dictionary == cat.permanent_condition:
                event_triggered = True
            for risk in conditions[condition]['risks']:
                if not _ww_clinical.acquisition_allowed(cat, risk['name']):
                    continue
                if not _ww_cold_recovery.risk_allowed(cat, condition, risk['name'], game):
                    continue
                if risk['name'] in cat.injuries or risk['name'] in cat.illnesses:
                    continue
                if risk['name'] == 'an infected wound' and 'a festering wound' in cat.illnesses:
                    continue
                chance = risk['chance']
                if medicine_cats_can_cover_clan(Cat.all_cats.values(), get_amount_cat_for_one_medic(game.clan)):
                    chance += 10
                if not _ww_patient_medics(Cat, game, cat, [CatRank.MEDICINE_CAT], working=True) and chance != 0:
                    chance = int(chance * 0.75)
                    if chance <= 0:
                        chance = 1
                if chance != 0 and _ww_week_risk_hit(cat, condition, chance) and (risk['name'] not in dictionary):
                    if risk['name'] in progression:
                        if progression[risk['name']] in dictionary:
                            break
                    new_condition_name = risk['name']
                    for _risk in dictionary[condition]['risks']:
                        if _risk['name'] == new_condition_name:
                            if new_condition_name in ['an infected wound', 'a festering wound']:
                                _risk['chance'] = 0
                            else:
                                _risk['chance'] = risk['chance'] + 20
                    med_cat = None
                    removed_condition = False
                    try:
                        if dictionary == cat.illnesses:
                            possible_string_list = Condition_Events.ILLNESS_RISK_STRINGS[condition][new_condition_name]
                        elif dictionary == cat.injuries:
                            possible_string_list = Condition_Events.INJURY_RISK_STRINGS[condition][new_condition_name]
                        else:
                            possible_string_list = Condition_Events.PERM_CONDITION_RISK_STRINGS[condition][new_condition_name]
                        if condition in progression and new_condition_name == progression.get(condition):
                            removed_condition = True
                            dictionary.pop(condition)
                        random_index = int(random.random() * len(possible_string_list))
                        med_list = _ww_patient_medics(Cat, game, cat, [CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE], working=True, sort=True)
                        if len(med_list) == 0:
                            if random_index == 0:
                                random_index = 1
                            else:
                                med_cat = None
                        else:
                            med_cat = random.choice(med_list)
                            if med_cat == cat:
                                random_index = 1
                            elif random_index == 0:
                                cat_dict['r_c'] = med_cat
                        event = possible_string_list[random_index]
                    except KeyError:
                        logging.warning("%s couldn't be found in the risk strings. Placeholder used.", condition)
                        event = i18n.t('conditions.permanent_conditions.unknown_condition_risk_given')
                    if condition == _ww_water_injury and new_condition_name == 'whitecough' and ('unable to fight off' in event):
                        event = 'm_c has developed whitecough while recovering from the water {PRONOUN/m_c/subject} inhaled.'
                    event = _ww_cold_recovery.risk_text(cat, condition, new_condition_name, event, game)
                    event = event_text_adjust(Cat, event, main_cat=cat, random_cat=med_cat)
                    event_list.append(event)
                    switch_append_list_value(Switch.skip_conditions, new_condition_name)
                    if new_condition_name in Condition_Events.INJURIES:
                        _ww_cold_existed = new_condition_name in cat.injuries
                        cat.get_injured(new_condition_name, event_triggered=event_triggered)
                        _ww_cold_recovery.complication(cat, condition, new_condition_name, _ww_cold_existed, game)
                        break
                    elif new_condition_name in Condition_Events.ILLNESSES:
                        cat.get_ill(new_condition_name, event_triggered=event_triggered)
                        if water_related and new_condition_name in cat.illnesses:
                            cat.illnesses[new_condition_name][_ww_water_related] = True
                        if dictionary == cat.illnesses or removed_condition:
                            break
                        keys = dictionary[condition].keys()
                        complication = None
                        if new_condition_name == 'an infected wound':
                            complication = 'infected'
                        elif new_condition_name == 'a festering wound':
                            complication = 'festering'
                        if complication is not None:
                            if 'complication' in keys:
                                dictionary[condition]['complication'] = complication
                            else:
                                dictionary[condition].update({'complication': complication})
                        break
                    elif new_condition_name in Condition_Events.PERMANENT:
                        cat.get_permanent_condition(new_condition_name, event_triggered=event_triggered)
                        _ww_preserve_grief_transition(cat, new_condition_name, _ww_grief_transition, game)
                        break
                    break
Condition_Events.rebuild_strings()
from integration.quarter_moon.resources import install_condition as _ww_week_install_nutrition
_ww_week_install_nutrition(Condition_Events, game)
from integration.quarter_moon.text import install_condition as _ww_week_install_health_text
_ww_week_install_health_text(Condition_Events, game)
from integration.clean_bootstrap import install_health_presentation as _ww_install_health_presentation
_ww_install_health_presentation(Condition_Events, game)
from wilder_worlds_core.leader_lives import counter as _ww_leader_counter, notice as _ww_leader_notice
from wilder_worlds_core.medical_care import medics as _ww_patient_medics, patient_scope as _ww_medical_scope
from integration.quarter_moon.native_health import WATER_INJURY as _ww_water_injury, WATER_RELATED as _ww_water_related
from wilder_worlds_core import cold_recovery as _ww_cold_recovery
from wilder_worlds_core import clinical_incidents as _ww_clinical

from wilder_worlds_core import clan_focus as _ww_clan_focus
