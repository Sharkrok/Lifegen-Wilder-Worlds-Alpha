# pylint: disable=line-too-long
"""

TODO: Docs


"""
from wilder_worlds_core import play_options as _ww_ranks
from wilder_worlds_core import graduation as _ww_graduation
from wilder_worlds_core import origin_search as _ww_origin_search
from wilder_worlds_core import hideaways as _ww_hideaways
from wilder_worlds_core import group_training as _ww_group_training
from wilder_worlds_core import patrol_switch as _ww_patrol_switch
from wilder_worlds_core import patrol_story as _ww_patrol_story
from wilder_worlds_core import df_flavor_pacing as _ww_df_pacing
from wilder_worlds_core import player_crushes as _ww_player_crush
from expansions.the_warriors_path import native_duty as _ww_tick_duty
from wilder_worlds_core.leadership import eligible as _ww_office_eligible, can_succeed as _ww_can_succeed
'\n\nTODO: Docs\n\n\n'
from integration.quarter_moon.turns import processing as _ww_week_processing, install as _ww_week_install_turns
from integration.quarter_moon.milestones import birthday as _ww_player_birthday
import logging
import random
from copy import deepcopy
# pylint: enable=line-too-long
import traceback
from math import floor
import i18n
import ujson
from enum import Enum
import re
from scripts.cat.cats import Cat, cat_class, BACKSTORIES
from scripts.cat.pelts import Pelt
from scripts.cat.sprites.load_sprites import sprites
from scripts.clan_package.cotc import get_warring_clan
from scripts.clan_resources.freshkill import FreshkillPile
from scripts.cat_relations.relationship import Relationship
from scripts.cat.enums import CatAge, CatRank, CatGroup, CatStanding, CatSocial, CatThought
from scripts.cat.names import Name
from scripts.cat.save_load import save_cats, add_cat_to_fade_id
from scripts.cat.skills import SkillPath
from scripts.clan_package.settings import get_clan_setting, set_clan_setting
from scripts.game_structure.game.settings import game_setting_get
from scripts.clan_resources.freshkill import FRESHKILL_EVENT_ACTIVE
from scripts.conditions import medicine_cats_can_cover_clan, get_amount_cat_for_one_medic
from scripts.event_class import Single_Event
from scripts.events_module.generate_events import GenerateEvents, generate_events
from scripts.events_module.outsider_events import OutsiderEvents
from scripts.events_module.patrol.patrol import Patrol
from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events
from scripts.events_module.relationship.relation_events import Relation_Events
from scripts.events_module.short.condition_events import Condition_Events
from scripts.events_module.short.short_event_generation import create_short_event
from scripts.game_structure import constants
from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value, switch_append_list_value
from scripts.events_module.consequences import create_new_cat
from scripts.game_structure import game
from scripts.game_structure.localization import load_lang_resource
_ww_embers_native_resource = load_lang_resource

def load_lang_resource(path, *args, **kwargs):
    from expansions.echoes_and_embers.realm_membership import resources
    return resources(path, _ww_embers_native_resource(path, *args, **kwargs), game)
from scripts.ui.windows.save_error import SaveErrorWindow
from scripts.events_module.text_adjust import ongoing_event_text_adjust, event_text_adjust, ceremony_text_adjust, adjust_list_text, history_text_adjust, pronoun_repl, process_text
from scripts.events_module.consequences import unpack_rel_block
from scripts.clan_package.cotc import change_clan_reputation, change_clan_relations, get_other_clan
from scripts.clan_package.get_clan_cats import find_alive_cats_with_rank, get_living_clan_cat_count
from scripts.events_module.filter_random_cats import choose_random_cats
from scripts.lifegen_utility import get_cluster, check_achievements, get_your_cat_group_count
logger = logging.getLogger(__name__)
from expansions.a_thousand_moons import native_ages as _ww_extended_ceremonies
from expansions.a_thousand_moons import native_mortality as _ww_extended_mortality
_ww_extended_mortality.configure(constants, game)

class BirthType(Enum):
    NO_PARENTS = 'birth_no_parents'
    ONE_PARENT = 'birth_one_parent'
    TWO_PARENTS = 'birth_two_parents'
    ONE_ADOPTIVE_PARENT = 'birth_one_adoptive_parent'
    TWO_ADOPTIVE_PARENTS = 'birth_two_adoptive_parents'
    ONE_OUTSIDER_PARENT = 'birth_one_parent_outsider'
    TWO_OUTSIDER_PARENTS = 'birth_two_parent_outsiders'
    ALONE = 'birth_alone'
    # LG: outsider-pair birth types for MCs who start as kittypet / loner / rogue
    TWO_KITTYPET_PARENTS = 'birth_two_kittypet_parents'
    TWO_LONER_PARENTS = 'birth_two_loner_parents'
    TWO_ROGUE_PARENTS = 'birth_two_rogue_parents'
    MIXED_OUTSIDER_PARENTS = 'birth_mixed_outsider_parents'

    def birth_type_weights(self, mc_group=None):
        # Base weights, used as-is for clan MCs
        weights = {BirthType.NO_PARENTS: 2, BirthType.ONE_PARENT: 2, BirthType.TWO_PARENTS: 3, BirthType.ONE_ADOPTIVE_PARENT: 3, BirthType.TWO_ADOPTIVE_PARENTS: 3, BirthType.ONE_OUTSIDER_PARENT: 2, BirthType.TWO_OUTSIDER_PARENTS: 1}
        # For outsider MCs: replace the generic outsider-parent types with group-specific ones, biased towards parents matching the player cat's group.
        outsider_match = {CatGroup.HOUSEHOLD_ID: BirthType.TWO_KITTYPET_PARENTS, CatGroup.LONER_GROUP_ID: BirthType.TWO_LONER_PARENTS, CatGroup.ROGUE_GROUP_ID: BirthType.TWO_ROGUE_PARENTS}
        if mc_group in outsider_match:
            del weights[BirthType.ONE_OUTSIDER_PARENT]
            del weights[BirthType.TWO_OUTSIDER_PARENTS]
            matching = outsider_match[mc_group]
            for bt in (BirthType.TWO_KITTYPET_PARENTS, BirthType.TWO_LONER_PARENTS, BirthType.TWO_ROGUE_PARENTS):
                weights[bt] = 6 if bt == matching else 1
            weights[BirthType.MIXED_OUTSIDER_PARENTS] = 2
        return weights
all_events = {}
new_cat_invited = False
ceremony_accessory = False
CEREMONY_TXT = None
WAR_TXT = None
ceremony_lang = None
war_lang = None
ceremony_id_by_tag = {}
# LG
checks = []
b_txt = load_lang_resource('events/birth_events.json')
lifegen_ceremonies = load_lang_resource('events/lifegen_events/ceremonies.json')
kit_events = load_lang_resource('events/lifegen_events/kit_events.json')
m_txt = {}
cat_dict = {}

def one_moon():
    """
    Handles the moon skipping of the whole Clan.
    """
    try:
        _one_moon_impl()
    finally:
        Cat.end_moon_cache()
    _ww_tick_duty.expire()

def _one_moon_impl():
    global new_cat_invited
    global checks
    _ww_joining_turn = _ww_joining_begin(game)
    # i have no idea what checks does. coffee help
    game.cur_events_list = []
    game.herb_events_list = _ww_HerbLog(game)
    game.freshkill_event_list = []
    game.mediated = []
    game.told_story = []
    switch_set_value(Switch.saved_clan, False)
    new_cat_invited = False
    Relation_Events.clear_trigger_dict()
    Patrol.used_patrols.clear()
    game.patrolled.clear()
    game.just_died.clear()
    game.dated_cats.clear()
    if not _ww_week_processing(game):
        # age up the clan, set current season
        game.clan.age += 1
    update_afterlife_temper()
    Pregnancy_Events.handle_pregnancy_age(game.clan)
    from expansions.echoes_of_the_clans import border_orders as _ww_orders
    _ww_guarded, _ww_envoys = _ww_orders.resolve(Cat, game, Single_Event)
    check_war(guarded=_ww_guarded, envoys=_ww_envoys)
    if switch_get_value(Switch.change_group):
        new_group_ID = switch_get_value(Switch.change_group)
        game.clan.your_cat.status.add_to_group(new_group_ID, game.clan.your_cat.age)
        change_group_events(new_group_ID)
        # this runs this skip regardless of auto freshkill setting so
        # the new group will always have food
        # otherwise, switching from a rogue group to a clan would starve them all
        auto_freshkill()
        # auto freshkill is set when the player is an outsider
        if not game.clan.your_cat.status.group.is_any_clan_group():
            set_clan_setting('freshkill', True)
        # player rejoined the clan the outsider pile gets discarded so a future trip back outside starts fresh.
        elif game.clan.freshkill_pile:
            game.clan.freshkill_pile.discard_outside_pile()
        switch_set_value(Switch.change_group, None)
    _ww_clan_wars.advance(game, random, Single_Event, i18n.t, guarded=_ww_guarded)
    your_cat = game.clan.your_cat
    blood_kits = len(your_cat.inheritance.get_blood_kits()) if your_cat.inheritance else 0
    checks = [len(your_cat.apprentice), len(your_cat.mate), blood_kits, game.clan.leader.ID if game.clan.leader else None]
    # 1 = reg patrol 2 = lifegen patrol 3 = df patrol 4 = date
    switch_set_value(Switch.patrolled, [])
    switch_set_value(Switch.window_open, False)
    if game.clan.your_cat.status.rank == CatRank.MEDICINE_APPRENTICE or game.clan.your_cat.status.rank == CatRank.MEDICINE_CAT:
        switch_set_value(Switch.attended_half_moon, False)
    if game.clan.game_mode in ('expanded', 'cruel season') and game.clan.freshkill_pile:
        # feed the cats and update the nutrient status
        relevant_cats = list(filter(lambda _cat: _cat.status.alive_in_your_cat_group, Cat.all_cats.values()))
        game.clan.freshkill_pile.time_skip(relevant_cats, game.freshkill_event_list)
        # get the moonskip freshkill
        get_moon_freshkill()
    from wilder_worlds_core.foreign_leader_den import resolve as resolve_resident_den
    resolve_resident_den(game, Cat, generate_events.possible_lead_den_events, event_text_adjust, Single_Event, random.choice, i18n.t)
    _ww_den_outsiders.resolve(game, Cat, generate_events.possible_lead_den_events, _ww_apply_den_outsider, random.choice)
    # Adding in any potential lead den events that have been saved
    if get_clan_setting('lead_den_interaction'):
        handle_lead_den_event()
    # checking if a lost cat returns on their own
    rejoin_upperbound = constants.CONFIG['lost_cat']['rejoin_chance']
    if random.randint(1, rejoin_upperbound) == 1:
        handle_lost_cats_return()
    # Calling of "one_moon" functions.
    # LG: Disasters
    # CHECKMERGE
    # im gonna entirely redo how disasters are done. sorry coffee this code scares the shit out of me
    trigger_future_events()
    #         clan_cat_cat = Cat.fetch_cat(clan_cat)
    #         if clan_cat_cat:
    #             clan_cat_cat.faith -= round(random.uniform(-0.1,0), 2)
    #     handle_disaster(disaster_text[game.clan.disaster], resource=disaster_text)
    # ---
    Cat.begin_moon_cache()
    other_clan_cats = [c for c in Cat.all_cats_list if c.status.is_other_clancat]
    for cat in Cat.all_cats_list.copy():
        # if cat.status.alive_in_player_clan or cat.status.group.is_afterlife():
        if cat.status.alive_in_your_cat_group or cat.status.alive_in_player_clan or cat.status.group.is_afterlife():
            one_moon_cat(cat)
        elif not cat.status.group or cat.status.is_other_clancat:
            one_moon_outside_cat(cat, other_clan_cats)
    from wilder_worlds_core.faith_development import advance as develop_faith
    develop_faith(Cat, game)
    _ww_prepare_grief_queue(game, Cat)
    # keeping this commented out till disasters are more polished
    # disaster_events.handle_disasters()
    # Handle grief events.
    if game.clan.grief_strings:
        # Grab all the dead or outside cats, who should not have grief text
        for ID in game.clan.grief_strings.copy():
            check_cat = Cat.all_cats.get(ID)
            if isinstance(check_cat, Cat):
                if check_cat.dead or not check_cat.status.alive_in_your_cat_group:
                    game.clan.grief_strings.pop(ID)
        # Generate events
        for cat_id, details in game.clan.grief_strings.items():
            for _info in details:
                text = _info[0]
                cats = _info[1]
                grief_type = _info[2]
                if grief_type == 'minor':
                    Cat.fetch_cat(cat_id).get_new_thought(text, other_cat=Cat.fetch_cat(cats[0]))
                else:
                    game.cur_events_list.append(Single_Event(text, ['birth_death', 'relation'], cats))
                    Cat.fetch_cat(cat_id).faith -= round(random.uniform(-1, 0), 2)
        game.clan.grief_strings.clear()
    if game.dead_cats_to_grieve:
        ghost_names = []
        shaken_cats = []
        extra_event = None
        for ghost in game.dead_cats_to_grieve.copy():
            # LG if
            if not ghost:
                game.dead_cats_to_grieve.remove(ghost)
                print('WARNING: Nonetype in game.dead_cats_to_grieve.')
                continue
            if not ghost.dead_for > 1 and ghost.dead:
                # ---
                ghost_names.append(str(ghost.name))
        insert = adjust_list_text(ghost_names)
        if len(game.dead_cats_to_grieve) > 1:
            event = _ww_afterlife_rollcall(i18n.t('hardcoded.event_deaths', count=len(game.dead_cats_to_grieve), insert=insert), game.dead_cats_to_grieve)
            if len(ghost_names) > 2:
                alive_cats = [kitty for kitty in Cat.all_cats.values() if kitty.status.alive_in_your_cat_group]
                # finds a percentage of the living Clan to become shaken
                if len(alive_cats) == 0:
                    return
                else:
                    shaken_cats = random.sample(alive_cats, k=max(int(len(alive_cats) * random.randint(4, 6) / 100), 1))
                shaken_cat_names = []
                for cat in shaken_cats:
                    shaken_cat_names.append(str(cat.name))
                    cat.get_injured('shock', event_triggered=False, lethal=False, severity='minor')
                insert = adjust_list_text(shaken_cat_names)
                extra_event = i18n.t('hardcoded.event_shaken_grief', count=len(shaken_cat_names), insert=insert)
        else:
            event = _ww_afterlife_rollcall(i18n.t('hardcoded.event_deaths', count=1), game.dead_cats_to_grieve)
        game.cur_events_list.append(Single_Event(event, ['birth_death'], [i.ID for i in game.dead_cats_to_grieve], cat_dict={'m_c': game.dead_cats_to_grieve[0]} if len(game.dead_cats_to_grieve) == 1 else None))
        if extra_event:
            game.cur_events_list.append(Single_Event(extra_event, ['birth_death'], [i.ID for i in shaken_cats]))
        game.dead_cats_to_grieve.clear()
    if game.clan.game_mode in ('expanded', 'cruel season') and game.clan.freshkill_pile:
        # make a notification if the Clan does not have enough prey
        if FRESHKILL_EVENT_ACTIVE and (not _ww_resource_warnings.food_sufficient(game)):
            event_string = i18n.t('defaults.warn_low_freshkill')
            game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(event_string), game))
            game.freshkill_event_list.append(event_string)
    handle_focus()
    # handle the herb supply for the moon
    mc = game.clan.your_cat
    mc_group = mc.status.group if mc else CatGroup.NONE
    # the herb supply follows the player group when they're an
    # outsider, same as the freshkill pile. Kittypets are cared for by
    # Twolegs and don't need herbs, can change possibly
    _ww_residence_herb_month(game, Cat)
    if game.clan.game_mode in ('expanded', 'cruel season'):
        amount_per_med = get_amount_cat_for_one_medic(game.clan)
        med_fulfilled = _ww_resource_warnings.medical_capacity(game, Cat, amount_per_med)
        if not med_fulfilled:
            string = i18n.t('defaults.warn_low_medcats')
            game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(string, 'health'), game))
    else:
        has_med = _ww_resource_warnings.has_medic(game, Cat)
        if not has_med:
            string = i18n.t('defaults.warn_no_medcats')
            game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(string, 'health'), game))
    # Clear the list of cats that died this moon.
    game.just_died.clear()
    # Promote leader and deputy, if needed.
    check_and_promote_leader()
    check_and_promote_deputy()
    # Resort
    if switch_get_value(Switch.sort_type) != 'id':
        Cat.sort_cats()
    # Clear all the loaded event dicts.
    GenerateEvents.clear_loaded_events()
    # autosave
    if game.clan.your_cat.status.alive_in_your_cat_group:
        if game.clan.your_cat.moons == 0:
            generate_birth_event()
        elif game.clan.your_cat.moons < 6:
            if not _ww_week_processing(game):
                generate_kit_events()
        elif game.clan.your_cat.status.is_outsider:
            if _ww_player_birthday(game) and game.clan.your_cat.moons in (6, 12, 240):
                generate_outsider_age_ceremony()
            else:
                generate_lifegen_events()
        elif _ww_player_birthday(game) and game.clan.your_cat.moons == 6:
            generate_app_ceremony()
        elif game.clan.your_cat.status.rank.is_any_apprentice_rank():
            generate_lifegen_events()
        elif game.clan.your_cat.status.rank in (CatRank.WARRIOR, CatRank.MEDICINE_CAT, CatRank.MEDIATOR, CatRank.QUEEN) and (not game.clan.your_cat.w_done) and (not game.clan.your_cat.status.is_shunned()):
            generate_ceremony()
        elif game.clan.your_cat.status.rank != CatRank.ELDER and game.clan.your_cat.moons != 239:
            generate_lifegen_events()
        elif _ww_player_birthday(game) and (game.clan.your_cat.moons == 239 and game.clan.your_cat.status.alive_in_player_clan and (not game.clan.your_cat.status.is_shunned())):
            if 'retire' not in switch_get_value(Switch.windows_dict):
                switch_append_list_value(Switch.windows_dict, 'retire')
        elif _ww_player_birthday(game) and (game.clan.your_cat.moons == 240 and game.clan.your_cat.status.rank == CatRank.ELDER and game.clan.your_cat.status.alive_in_player_clan and (not game.clan.your_cat.status.is_shunned())):
            generate_elder_ceremony()
        elif game.clan.your_cat.status.rank == CatRank.ELDER:
            generate_lifegen_events()
        if game.clan.your_cat.moons >= 12:
            if not game.clan.your_cat.status.is_shunned():
                check_gain_app(checks)
            check_gain_mate(checks)
            check_gain_kits(checks)
            if not game.clan.your_cat.status.is_shunned():
                check_retire()
        if not int(random.random() * 10) and game.clan.your_cat.status.rank != CatRank.NEWBORN:
            gain_acc()
    elif game.clan.your_cat.dead and game.clan.your_cat.dead_for == 0:
        generate_death_event()
    elif game.clan.your_cat.dead:
        generate_lifegen_events()
    if 'moon' in game.clan.murdered:
        if game.clan.age - game.clan.murdered['moon'] >= 6:
            game.clan.murdered = {}
    game.clan.affair = False
    game.clan.exile_return = False
    generate_dialogue_focus()
    checks = [len(game.clan.your_cat.apprentice), len(game.clan.your_cat.mate), len(game.clan.your_cat.inheritance.get_blood_kits()) if game.clan.your_cat.inheritance else 0, None]
    if game.clan.leader:
        checks[3] = game.clan.leader.ID
    if switch_get_value(Switch.sort_type) != 'id':
        Cat.sort_cats()
    GenerateEvents.clear_loaded_events()
    if not _ww_week_processing(game):
        _ww_hearing_after_turn(game)
    _ww_joining_complete_month(game, _ww_joining_turn)
    if not _ww_week_processing(game):
        _ww_gathering_after_turn(game)
    # Clear all the loaded event dicts.
    # autosave
    if not _ww_week_processing(game) and (get_clan_setting('autosave') and game.clan.age % 5 == 0):
        try:
            save_cats(switch_get_value(Switch.clan_name), Cat, game)
            game.clan.save_clan()
            game.clan.save_pregnancy(game.clan)
            game.save_events()
        except:
            SaveErrorWindow(traceback.format_exc())
    # ACHIEVEMENTS
    new_achievements = check_achievements(Cat, eventspage=True)
    achievements_list = []
    all_achievements = load_lang_resource('achievements.json')
    for item in new_achievements:
        achievements_list.append(f'<b>{all_achievements[item][0]}</b>')
    if achievements_list:
        if len(achievements_list) == 1:
            pre_string = "You've earned an achievement this moon: "
        else:
            pre_string = f"You've earned {len(achievements_list)} achievements this moon: "
        string = adjust_list_text(achievements_list)
        game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(pre_string + string + '!', 'alert'), game, game.clan.your_cat.status.group_ID))

# ---
def update_afterlife_temper():
    """
    Updates the temperaments of the afterlives based off cats who have newly joined an afterlife.
    """
    for c in game.updated_afterlife_cats:
        if not c.status.did_join_group_this_moon:
            continue
        # only high ranks and guides can influence
        if c.status.rank not in (CatRank.LEADER, CatRank.MEDICINE_CAT, CatRank.DEPUTY) and (not game.clan.instructor):
            continue
        # first change facets of the group they joined
        if c.status.group == CatGroup.STARCLAN and c.ID not in game.starclan.influencing_cats:
            game.starclan.adjust_facets_by_cat(c)
            # then remove them from other afterlife, if they were there
            if c.ID in game.dark_forest.influencing_cats:
                game.dark_forest.adjust_facets_by_cat(c, do_removal=True)
        # now do same for DF
        elif c.status.group == CatGroup.DARK_FOREST and c.ID not in game.dark_forest.influencing_cats:
            game.dark_forest.adjust_facets_by_cat(c)
            if c.ID in game.starclan.influencing_cats:
                game.starclan.adjust_facets_by_cat(c, do_removal=True)
    game.updated_afterlife_cats.clear()

def trigger_future_events():
    """
    Handles aging and triggering future events.
    """
    removals = []
    for event in game.clan.future_events:
        event.moon_delay -= 1
        # we give events a buffer of 12 moons to allow any season-locked events a chance to trigger, then we remove
        if event.moon_delay <= -12:
            removals.append(event)
            continue
        # attempt to trigger event
        if event.moon_delay <= 0:
            create_short_event(event_type=event.event_type, main_cat=Cat.fetch_cat(event.involved_cats.get('m_c')), random_cat=Cat.fetch_cat(event.involved_cats.get('r_c')), victim_cat=Cat.fetch_cat(event.involved_cats.get('mur_c')), sub_type=event.pool.get('sub_type'), future_event=event)
            if event.triggered:
                removals.append(event)
    for event in removals:
        if event in game.clan.future_events:
            game.clan.future_events.remove(event)

def handle_lead_den_event():
    """
    Handles the events that are chosen in the leaders den the previous moon and resets the relevant clan settings
    """
    if get_clan_setting('lead_den_clan_event') and (not _ww_defer_den_choice(game, get_clan_setting('lead_den_clan_event'))):
        info_dict = get_clan_setting('lead_den_clan_event')
        gathering_cat = Cat.fetch_cat(info_dict['cat_ID'])
        # drop the event if the gathering cat is no longer available
        if not gathering_cat.status.alive_in_player_clan:
            return
        other_clan = get_other_clan(info_dict['other_clan'])
        # get events
        events = generate_events.possible_lead_den_events(cat=gathering_cat, other_clan_temper=other_clan.temperament, player_clan_temper=info_dict['player_clan_temper'], event_type='other_clan', interaction_type=info_dict['interaction_type'], success=info_dict['success'])
        from wilder_worlds_core.leader_den_relationships import resolve_clan_event
        # get text
        # change relations and append relation text
        # adjust text and add to event list
        resolve_clan_event(game, Cat, gathering_cat, CatGroup.PLAYER_CLAN_ID, str(other_clan.group_ID), events, event_text_adjust, Single_Event, random.choice, i18n.t)
        set_clan_setting('lead_den_clan_event', {})
    if get_clan_setting('lead_den_outsider_event'):
        info_dict = get_clan_setting('lead_den_outsider_event')
        outsider_cat = Cat.fetch_cat(info_dict['cat_ID'])
        events = generate_events.possible_lead_den_events(cat=outsider_cat, event_type='outsider', interaction_type=info_dict['interaction_type'], success=info_dict['success'])
        chosen_event = random.choice(events)
        _ww_apply_den_outsider(info_dict, outsider_cat, chosen_event)
        set_clan_setting('lead_den_outsider_event', {})
    set_clan_setting('lead_den_interaction', False)

def _ww_apply_den_outsider(info_dict, outsider_cat, chosen_event, group=CatGroup.PLAYER_CLAN_ID):
    if info_dict['interaction_type'] == 'search' and _ww_origin_search.search(outsider_cat, group, info_dict['success'], game, Cat):
        return
    foreign = group != CatGroup.PLAYER_CLAN_ID
    clan = _ww_den_outsiders.resident_clan(game.clan, group) if foreign else game.clan
    involved_cats = [outsider_cat.ID]
    invited_cats = []
    event_text = chosen_event['event_text']
    # get event text
    cat_dict = chosen_event['m_c']
    if foreign:
        _ww_den_outsiders.adjust_reputation(game.clan, group, chosen_event['rep_change'])
    else:
        # ADJUST REP
        game.clan.reputation += chosen_event['rep_change']
    additional_kits = None
    # SUCCESS/FAIL
    if info_dict['success']:
        if info_dict['interaction_type'] == 'hunt':
            outsider_cat.history.add_death(death_text=history_text_adjust(i18n.t('hardcoded.lead_den_killed'), other_clan_name=None, clan=clan))
            outsider_cat.die()
        elif info_dict['interaction_type'] == 'drive':
            outsider_cat.status.change_group_nearness(group)
        elif info_dict['interaction_type'] in ('invite', 'search'):
            # ADD TO CLAN AND CHECK FOR KITS
            additional_kits = _ww_den_outsiders.welcome(outsider_cat, group, clan, game.clan, Cat) if foreign else outsider_cat.add_to_clan()
            if additional_kits:
                event_text += i18n.t('hardcoded.event_lost_kits', count=len(additional_kits))
                for kit_ID in additional_kits:
                    # add to involved cat list
                    involved_cats.append(kit_ID)
            invited_cats = [outsider_cat.ID]
            invited_cats.extend(additional_kits)
            for cat_ID in invited_cats:
                invited_cat = Cat.fetch_cat(cat_ID)
                # some things to handle if the cat has not been in the clan before
                if CatStanding.EXILED not in invited_cat.status.get_standing_with_group(group):
                    # reset to make sure backstory makes sense
                    if 'guided' in invited_cat.backstory:
                        invited_cat.backstory = 'outsider1'
                    # if the cat is a healer, give healer rank
                    elif invited_cat.backstory in BACKSTORIES['backstory_categories']['healer_backstories']:
                        if _ww_specialist_permitted(invited_cat, CatRank.MEDICINE_CAT, game):
                            invited_cat.rank_change(CatRank.MEDICINE_CAT)
                    # if cat is a little baby, check name
                    elif invited_cat.age in (CatAge.NEWBORN, CatAge.KITTEN):
                        if not invited_cat.name.suffix:
                            invited_cat.name = Name(invited_cat.name.prefix, invited_cat.name.suffix, clan.biome, cat=invited_cat)
                            invited_cat.name.give_suffix(pelt=None, biome=clan.biome if not clan.override_biome else clan.override_biome, tortie_pattern=None)
                            invited_cat.specsuffix_hidden = False
                    # if cat is an apprentice, make sure they get a mentor!
                    if not foreign and invited_cat.status.rank == CatRank.APPRENTICE:
                        invited_cat.update_mentor()
                    # if the cat chose to become a mediator but the settings don't allow it, make them a warrior instead
                    if invited_cat.status.rank == CatRank.MEDIATOR and (not get_clan_setting('become_mediator')):
                        invited_cat.status._change_rank(CatRank.WARRIOR)
                if foreign:
                    _ww_den_outsiders.settle_rank(invited_cat)
                invited_cat.create_relationships_new_cat()
        # this handles ceremonies for cats coming into the clan
        if invited_cats and (not foreign):
            handle_lost_cats_return(invited_cats)
    # give new thought to cats
    if 'new_thought' in cat_dict:
        outsider_cat.thought = event_text_adjust(Cat, text=cat_dict['new_thought'], main_cat=outsider_cat, clan=clan)
    if 'kit_thought' in cat_dict:
        if additional_kits is None:
            additional_kits = outsider_cat.get_children()
        if additional_kits:
            for kit_ID in additional_kits:
                kit = Cat.fetch_cat(kit_ID)
                kit.thought = event_text_adjust(Cat, text=cat_dict['kit_thought'], main_cat=kit, clan=clan)
    if 'relationships' in cat_dict:
        unpack_rel_block(Cat, cat_dict['relationships'], extra_cat=outsider_cat, clan_group=group if foreign else None)
    # adjust text and add to event list
    event_text = event_text_adjust(Cat, text=event_text, main_cat=outsider_cat, clan=clan)
    notice = _ww_den_outsiders.arrival_notice(
        Single_Event(event_text, 'misc', involved_cats), invited_cats, game, group
    )
    game.cur_events_list.insert(4, notice)

def auto_freshkill():
    """Adds amount of freshkill needed for the Clan"""
    # auto freshkill toggle btw
    # TODO: use this function to update the freshkill pile when
    # the MC switches groups
    if not game.clan.freshkill_pile:
        game.clan.freshkill_pile = FreshkillPile()
    current_amount = game.clan.freshkill_pile.total_amount
    needed_amount = game.clan.freshkill_pile.amount_food_needed()
    target_amount = needed_amount * 2
    amount_to_add = 0
    if current_amount < target_amount:
        amount_to_add = target_amount - current_amount
    return amount_to_add

def generate_dialogue_focus():
    """Handles dialogue focus for each moon, generating conditional focuses for specific events (war, starving) or random chance focuses (valentines, quality of leadership)"""
    from wilder_worlds_core.hearing_jurisdiction import current_group
    war = _ww_clan_wars.active(game.clan, current_group(game.clan.your_cat, game.clan))
    _ww_classic_food_focus = game.clan.freshkill_pile is None
    if _ww_classic_food_focus and game.clan.focus == 'starving':
        game.clan.focus = ''
        game.clan.focus_moons = 0
        game.clan.focus_cat = None
    resource_dir = 'resources/dicts/'
    with open(f'{resource_dir}dialogue_focuses.json', encoding='ascii') as read_file:
        dialogue_focuses = ujson.loads(read_file.read())
    # Handle lost focus for conditional focuses that have no set duration
    if game.clan.focus == 'war' and war is None:
        game.clan.focus = ''
        game.clan.focus_moons = 0
    if game.clan.focus == 'starving' and game.clan.freshkill_pile.total_amount > game.clan.freshkill_pile.amount_food_needed() * 0.5:
        game.clan.focus = ''
        game.clan.focus_moons = 0
        for clan_cat in game.clan.clan_cats:
            clan_cat_cat = Cat.fetch_cat(clan_cat)
            if clan_cat_cat:
                clan_cat_cat.faith -= round(random.uniform(-1, 0), 2)
    # Handle lost focus for focuses that have set duration
    if game.clan.focus and dialogue_focuses[game.clan.focus]['duration'] != -1 and (game.clan.focus_moons >= dialogue_focuses[game.clan.focus]['duration']):
        if 'focus_loss' in dialogue_focuses[game.clan.focus]:
            game.cur_events_list.append(_ww_clan_notice(Single_Event(lifegen_process_text(random.choice(dialogue_focuses[game.clan.focus]['focus_loss'])), 'misc'), game))
        game.clan.focus = ''
        game.clan.focus_moons = 0
        game.clan.focus_cat = None
    if not game.clan.focus:
        debug_focus = constants.CONFIG['lifegen']['debug']['debug_ensure_focus']
        if debug_focus and debug_focus in dialogue_focuses and (debug_focus != 'leader'):
            game.clan.focus = debug_focus
        elif war is not None:
            game.clan.focus = 'war'
        elif game.clan.freshkill_pile is not None and game.clan.freshkill_pile.total_amount < game.clan.freshkill_pile.amount_food_needed() * 0.5:
            game.clan.focus = 'starving'
        elif random.randint(1, 30) == 1:
            possible_focuses = ['valentines', 'hailstorm']
            if game.clan.leader and game.clan.leader.status.alive_in_player_clan and (game.clan.leader.ID != game.clan.your_cat.ID):
                pass
            focus_chosen = random.choice(possible_focuses)
            if dialogue_focuses[focus_chosen]['season'] == 'Any' or dialogue_focuses[focus_chosen]['season'] == game.clan.current_season:
                game.clan.focus = focus_chosen
    if game.clan.focus:
        game.clan.focus_moons += 1
        if game.clan.focus_moons == 1 and dialogue_focuses[game.clan.focus]['moon_event']:
            game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(lifegen_process_text(random.choice(dialogue_focuses[game.clan.focus]['moon_event'])), 'misc'), game))

def gain_acc():
    if get_clan_setting('all accessories'):
        return
    acc_list = []
    if game_setting_get('lifegen_sprite_changes'):
        acc_list.extend(Pelt.all_lifegen_accessories)
    else:
        acc_list.extend(Pelt.all_clangen_accessories)
    if not game.clan.your_cat.pelt.inventory:
        game.clan.your_cat.pelt.inventory = []
    acc = random.choice(acc_list)
    counter = 0
    while acc in game.clan.your_cat.pelt.inventory:
        counter += 1
        if counter == 30:
            break
        acc = random.choice(acc_list)
    game.clan.your_cat.pelt.inventory.append(acc)
    string = f'You found a new accessory, acc_singular! You choose to store it in a safe place for now.'
    string = string.replace('acc_singular', str(i18n.t(get_acc_name(acc).lower(), count=1)))
    game.cur_events_list.insert(0, Single_Event(string, 'alert', game.clan.your_cat.ID))

def get_acc_name(acc):
    """ grabs accessory names for display in the customiser """
    acc_name = str(i18n.t(f'cat.accessories.{acc}', count=0)).capitalize()
    collar_found = False
    if acc in Pelt.collar_accessories:
        for style_type in sprites.COLLAR_DATA['style_data']:
            for style, color_list in style_type.items():
                for colour in color_list:
                    if f'{style}_{colour}' == acc:
                        collar_found = True
                        acc_name = str(i18n.t(f'cat.accessories.{style}', count=0)).capitalize()
                        break
                    if collar_found:
                        break
                if collar_found:
                    break
            if collar_found:
                break
    # wtaf
    return acc_name

def generate_birth_event(*, _ww_prepare_only=False):
    """Handles birth event generation and creation of inheritance for your cat"""
    _ww_prepared_family = _ww_initial_parentage.read(game.clan.your_cat, game)
    if _ww_prepared_family is None:
        # idk how to do weights the real way. dont look at me
        weighted_birth_types = []
        if get_your_cat_group_count(Cat) == 1:
            birth_type = BirthType.ALONE
        else:
            mc_group = game.clan.your_cat.status.group_ID
            for birthtype, weight in BirthType.birth_type_weights(BirthType, mc_group=mc_group).items():
                if not get_clan_setting('single parentage'):
                    if birthtype in [BirthType.ONE_PARENT, BirthType.ONE_OUTSIDER_PARENT]:
                        continue
                if get_your_cat_group_count(Cat) < 3:
                    if birthtype in [BirthType.TWO_ADOPTIVE_PARENTS, BirthType.TWO_PARENTS]:
                        continue
                for i in range(weight):
                    weighted_birth_types.append(birthtype)
            birth_type = random.choice(weighted_birth_types)
    else:
        birth_type = BirthType(_ww_prepared_family['kind'])
    # debug
    # birth_type = BirthType.TWO_PARENTS
    outside_groups = game.clan.your_cat.status.group.get_all_outside_groups_IDs()

    def create_siblings(parent1, parent2, adoptive_parents, num_siblings):
        """Creates siblings for your cat"""
        kits = Pregnancy_Events.get_kits(kits_amount=num_siblings, cat=parent1, other_cat=parent2, adoptive_parents=adoptive_parents, clan=game.clan, selected_adoptive_parents=True)
        for kit in kits:
            kit.status = deepcopy(game.clan.your_cat.status)
            if kit.status.is_clancat and kit.status.rank != CatRank.NEWBORN:
                kit.status._change_rank(CatRank.NEWBORN)
            kit.age = CatAge.NEWBORN
            kit.backstory = game.clan.your_cat.backstory
            if not game.clan.your_cat.status.group.is_any_clan_group():
                kit.specsuffix_hidden = True
                kit.change_name(new_prefix=kit.name.prefix, new_suffix='')
        return kits

    def generate_outsider_parent(group=None, mate=None, dead=False):
        """
        Generates an outsider parent for the MC
        
        :param group: The group the parent will be a part of. Will be a random non-MC group if unspecified.
        :param mate: The Cat object of the first parent, if there is one.
        :param dead: If the parent is dead before MC is born.
        """
        if group:
            parent_group = group
        elif mate:
            if mate.dead:
                parent_group = mate.status.group_history[-2]['group']
            else:
                parent_group = mate.status.group_ID
        else:
            parent_group = random.choice(outside_groups)
        # a dictionary containing certain attributes that will change
        # depending on which group the parent is a part of.
        # TODO: choose an existing clan cat to be parent if playerclan is chosen
        attribute_dict = {CatGroup.PLAYER_CLAN_ID: {'possible_ranks': [CatRank.WARRIOR, CatRank.WARRIOR, CatRank.WARRIOR, CatRank.WARRIOR, CatRank.MEDIATOR, *([CatRank.QUEEN] if _ww_ranks.queens() else []), CatRank.MEDICINE_CAT, CatRank.MEDICINE_CAT], 'cat_social': CatSocial.CLANCAT, 'outside': False, 'possible_backstories': BACKSTORIES['backstory_categories']['clanborn_backstories']}, CatGroup.ROGUE_GROUP_ID: {'possible_ranks': [CatRank.ROGUE], 'cat_social': CatSocial.ROGUE, 'outside': True, 'possible_backstories': BACKSTORIES['backstory_categories']['current_rogue_backstories']}, CatGroup.LONER_GROUP_ID: {'possible_ranks': [CatRank.LONER], 'cat_social': CatSocial.LONER, 'outside': True, 'possible_backstories': BACKSTORIES['backstory_categories']['current_loner_backstories']}, CatGroup.HOUSEHOLD_ID: {'possible_ranks': [CatRank.KITTYPET], 'cat_social': CatSocial.KITTYPET, 'outside': True, 'possible_backstories': BACKSTORIES['backstory_categories']['current_kittypet_backstories']}, None: {'possible_ranks': [CatRank.LONER], 'cat_social': CatSocial.LONER, 'outside': True, 'possible_backstories': BACKSTORIES['backstory_categories']['current_loner_backstories']}}
        parent1_rank = random.choice(attribute_dict[parent_group]['possible_ranks'])
        parent1_outside = attribute_dict[parent_group]['outside']
        parent1_social = attribute_dict[parent_group]['cat_social']
        parent1_backstory = random.choice(attribute_dict[parent_group]['possible_backstories'])
        parent1_gender = None
        if mate and (not get_clan_setting('same sex birth')):
            if mate.gender == 'female':
                parent1_gender = 'male'
            else:
                parent1_gender = 'female'
        parent1 = create_new_cat(Cat, alive=True, new_name=True if parent_group == CatGroup.PLAYER_CLAN_ID else False, moons=random.randint(24, 120) if not mate else mate.moons, original_social=parent1_social, rank=parent1_rank, gender=parent1_gender, original_group=parent_group, backstory=parent1_backstory, outside=parent1_outside)[0]
        parent1.thought = event_text_adjust(Cat, text='Is glad that {PRONOUN/m_c/poss} kits are safe', main_cat=parent1)
        if dead:
            parent1.die()
        return parent1

    def is_valid_parent(cat, other_parent, adoptive=False):
        is_relation_compatible = other_parent is None or (other_parent and cat.is_potential_mate(other_parent))
        is_gender_compatible = True
        if not get_clan_setting('same sex birth') and (not adoptive):
            is_gender_compatible = other_parent is None or (other_parent and cat.gender != other_parent.gender)
        valid = (cat.ID != game.clan.your_cat.ID and (not other_parent or (other_parent and cat.ID != other_parent.ID)) and cat.status.alive_in_your_cat_group and cat.age.can_have_mate() and is_gender_compatible and is_relation_compatible) and _ww_initial_parentage.eligible(cat, other_parent, adoptive=adoptive, owner=Cat, game=game)
        return valid

    def pick_valid_parent(other_parent=None, adoptive=False):
        cat_options = game.clan.your_cat.get_cats_in_your_group()
        valid_parents = [cat for cat in cat_options if is_valid_parent(cat, other_parent, adoptive)]
        if valid_parents:
            return random.choice(valid_parents)
        return None

    def get_parents(birth_type):
        """Handles creating inheritance for your cat"""
        # try:
        parent1 = None
        parent2 = None
        adoptive_parents = []
        if birth_type in [BirthType.NO_PARENTS, BirthType.ALONE]:
            parent1 = generate_outsider_parent(dead=False)
        elif birth_type == BirthType.ONE_PARENT:
            parent1 = pick_valid_parent()
            if parent1 is None:
                return (BirthType.NO_PARENTS, generate_outsider_parent(dead=False), None, [])
            if parent1.mate:
                candidate = _ww_initial_parentage.mate_for(parent1, Cat, game, get_clan_setting('same sex birth'))
                if candidate is not None:
                    parent2 = candidate
                    birth_type = BirthType.TWO_PARENTS
        elif birth_type == BirthType.TWO_PARENTS:
            parent1 = pick_valid_parent()
            if parent1 is None:
                return (BirthType.NO_PARENTS, generate_outsider_parent(dead=False), None, [])
            parent2 = pick_valid_parent(parent1)
            if parent2 and parent2.ID not in parent1.mate:
                parent1.set_mate(parent2)
            elif not parent2:
                parent2 = pick_valid_parent(parent1, adoptive=True)
                if parent2:
                    birth_type = BirthType.TWO_ADOPTIVE_PARENTS
                    adoptive_parents = [parent1.ID, parent2.ID]
                    parent1 = generate_outsider_parent(dead=False)
                    parent1.thought = event_text_adjust(Cat, text='Is glad {PRONOUN/m_c/poss} kits are safe', main_cat=parent1)
                    parent2 = generate_outsider_parent(group=_ww_initial_parentage.parent_group(parent1), mate=parent1, dead=False)
                    parent2.thought = event_text_adjust(Cat, text='Is glad {PRONOUN/m_c/poss} kits are safe', main_cat=parent2)
                    parent1.set_mate(parent2)
                else:
                    birth_type = BirthType.ONE_PARENT
        elif birth_type in [BirthType.ONE_ADOPTIVE_PARENT, BirthType.TWO_ADOPTIVE_PARENTS]:
            if birth_type == BirthType.ONE_ADOPTIVE_PARENT:
                adoptive_parent1 = pick_valid_parent(adoptive=True)
                if adoptive_parent1 is None:
                    return (BirthType.NO_PARENTS, generate_outsider_parent(dead=False), None, [])
                adoptive_parents = [adoptive_parent1.ID]
                if adoptive_parent1.mate:
                    for identifier in adoptive_parent1.mate:
                        candidate = Cat.fetch_cat(identifier)
                        if candidate is not None and (not candidate.dead) and (not candidate.faded) and candidate.age.can_have_mate():
                            adoptive_parents.append(candidate.ID)
                    if len(adoptive_parents) > 1:
                        birth_type = BirthType.TWO_ADOPTIVE_PARENTS
            else:
                adoptive_parent1 = pick_valid_parent(adoptive=True)
                if adoptive_parent1 is None:
                    return (BirthType.NO_PARENTS, generate_outsider_parent(dead=False), None, [])
                adoptive_parent2 = pick_valid_parent(adoptive_parent1, adoptive=True)
                if adoptive_parent2:
                    adoptive_parent1.set_mate(adoptive_parent2)
                    adoptive_parents = [adoptive_parent1.ID, adoptive_parent2.ID]
                else:
                    birth_type = BirthType.ONE_ADOPTIVE_PARENT
                    adoptive_parents = [adoptive_parent1.ID]
            # dead outsider parents
            # create parent, assign thought
            parent1 = generate_outsider_parent(dead=False)
            parent1.thought = event_text_adjust(Cat, text='Is glad {PRONOUN/m_c/poss} kits are safe', main_cat=parent1)
            parent2 = generate_outsider_parent(group=_ww_initial_parentage.parent_group(parent1), mate=parent1, dead=False)
            parent2.thought = event_text_adjust(Cat, text='Is glad {PRONOUN/m_c/poss} kits are safe', main_cat=parent2)
            parent1.set_mate(parent2)
        elif birth_type == BirthType.ONE_OUTSIDER_PARENT:
            parent1 = generate_outsider_parent(group=game.clan.your_cat.status.group_ID, dead=False)
        elif birth_type == BirthType.TWO_OUTSIDER_PARENTS:
            parent1 = generate_outsider_parent(group=game.clan.your_cat.status.group_ID, dead=False)
            parent2 = generate_outsider_parent(group=game.clan.your_cat.status.group_ID, mate=parent1, dead=False)
            parent1.set_mate(parent2)
            parent1.init_all_relationships()
            parent2.init_all_relationships()
        elif birth_type in (BirthType.TWO_KITTYPET_PARENTS, BirthType.TWO_LONER_PARENTS, BirthType.TWO_ROGUE_PARENTS, BirthType.MIXED_OUTSIDER_PARENTS):
            same_group_map = {BirthType.TWO_KITTYPET_PARENTS: CatGroup.HOUSEHOLD_ID, BirthType.TWO_LONER_PARENTS: CatGroup.LONER_GROUP_ID, BirthType.TWO_ROGUE_PARENTS: CatGroup.ROGUE_GROUP_ID}
            if birth_type == BirthType.MIXED_OUTSIDER_PARENTS:
                group1, group2 = random.sample([CatGroup.HOUSEHOLD_ID, CatGroup.LONER_GROUP_ID, CatGroup.ROGUE_GROUP_ID], 2)
            else:
                group1 = group2 = same_group_map[birth_type]
            parent1 = generate_outsider_parent(group=group1, dead=False)
            parent2 = generate_outsider_parent(group=group2, mate=parent1, dead=False)
            parent1.set_mate(parent2)
            parent1.init_all_relationships()
            parent2.init_all_relationships()
        return (birth_type, parent1, parent2, adoptive_parents)

    def handle_backstory(siblings):
        """Handles creating backstories for your cat"""
        backstory = ''
        # LG: outsider MCs (kittypet/loner/rogue) get a "current" backstory
        mc_group = game.clan.your_cat.status.group_ID
        outsider_bs_categories = {CatGroup.HOUSEHOLD_ID: 'current_kittypet_backstories', CatGroup.LONER_GROUP_ID: 'current_loner_backstories', CatGroup.ROGUE_GROUP_ID: 'current_rogue_backstories'}
        if mc_group in outsider_bs_categories:
            backstory = random.choice(BACKSTORIES['backstory_categories'][outsider_bs_categories[mc_group]])
        elif birth_type in [BirthType.NO_PARENTS, BirthType.ONE_ADOPTIVE_PARENT, BirthType.TWO_ADOPTIVE_PARENTS]:
            backstory = random.choice(['abandoned1', 'abandoned2', 'abandoned4', 'loner3', 'orphaned1', 'orphaned2', 'orphaned3', 'orphaned4', 'orphaned5', 'orphaned6', 'orphaned7', 'outsider1'])
        elif birth_type == BirthType.ONE_PARENT:
            backstory = random.choice(['halfclan1', 'halfclan4', 'halfclan4', 'halfclan5', 'halfclan6', 'halfclan7', 'halfclan8', 'halfclan9', 'halfclan10', 'outsider_roots1', 'outsider_roots3', 'outsider_roots4', 'outsider_roots5', 'outsider_roots6', 'outsider_roots7', 'outsider_roots8', 'clanborn'])
        elif birth_type == BirthType.TWO_PARENTS:
            backstory = 'clanborn'
        elif birth_type == BirthType.ONE_OUTSIDER_PARENT:
            backstory = 'outsider1'
        elif birth_type == BirthType.TWO_KITTYPET_PARENTS:
            backstory = random.choice(['kittypet1', 'kittypet2', 'kittypet3', 'kittypet4', 'kittypet5'])
        elif birth_type == BirthType.TWO_LONER_PARENTS:
            backstory = random.choice(['loner1', 'loner2', 'outsider1', 'outsider4'])
        elif birth_type == BirthType.TWO_ROGUE_PARENTS:
            backstory = random.choice(['rogue1', 'rogue2', 'rogue3', 'rogue4', 'rogue5'])
        elif birth_type == BirthType.MIXED_OUTSIDER_PARENTS:
            backstory = random.choice(['outsider1', 'outsider2', 'outsider3', 'outsider4', 'outsider5', 'outsider6'])
        else:
            backstory = 'outsider1'
        _ww_known_origin = _ww_initial_parentage.backstory(birth_type.value, game.clan.your_cat)
        if _ww_known_origin is not None:
            backstory = _ww_known_origin
        game.clan.your_cat.backstory = backstory
        if siblings:
            for sibling in siblings:
                sibling.backstory = backstory

    def handle_inheritance(parent1, parent2, adoptive_parents, siblings):
        for c in siblings + [game.clan.your_cat]:
            if parent1:
                c.parent1 = parent1.ID
            if parent2:
                c.parent2 = parent2.ID
            if adoptive_parents:
                c.adoptive_parents = adoptive_parents
            c.create_inheritance_new_cat()
            c.init_all_relationships()

    def handle_birth_event(birth_type, parent1, parent2, adoptive_parents, siblings):
        global b_txt
        birth_value = birth_type.value
        key_dict = {CatGroup.PLAYER_CLAN.value: 'clan', CatGroup.ROGUE_GROUP.value: 'rogue_group', CatGroup.LONER_GROUP.value: 'loner_group', CatGroup.HOUSEHOLD.value: 'kittypet', None: 'none'}
        your_parent_1, your_parent_2, _ww_birth_multi, _ww_birth_options = _ww_birth_narration.attendance(birth_value, parent1, parent2, adoptive_parents, Cat, game)
        possible_birth_events = _ww_birth_options if _ww_birth_options is not None else _ww_birth_narration.pool(b_txt, birth_value, key_dict[game.clan.your_cat.status.group])
        birth_txt = random.choice(possible_birth_events)
        # this sucks
        adjusted_birth_txt = event_text_adjust(Cat, text=birth_txt, main_cat=your_parent_1, random_cat=your_parent_2, clan=game.clan, other_clan=get_warring_clan() if game.clan.war else None, multi_cats=_ww_birth_multi)
        if _ww_birth_options is not None and i18n.get('locale') == 'en':
            insert, cap_insert = _ww_birth_narration.litter_names(siblings, adjust_list_text)
        else:
            siblings_insert = adjust_list_text([str(i.name) for i in siblings])
            if siblings:
                if len(siblings) == 1:
                    insert = 'you and your {PRONOUN/m_c/sibling}, ' + siblings_insert
                    cap_insert = 'You and your {PRONOUN/m_c/sibling}, ' + siblings_insert
                    insert = event_text_adjust(Cat, text=insert, main_cat=siblings[0])
                    cap_insert = event_text_adjust(Cat, text=cap_insert, main_cat=siblings[0])
                else:
                    insert = f'you, {game.clan.your_cat.name}, and your siblings, {siblings_insert}'
                    cap_insert = f'You, {game.clan.your_cat.name}, and your siblings, {siblings_insert}'
            else:
                insert = f'you, {game.clan.your_cat.name}'
                cap_insert = f'You, {game.clan.your_cat.name}'
        # adjusted_birth_txt = adjusted_birth_txt.replace("insert_siblings", sibling_insert)
        adjusted_birth_txt = adjusted_birth_txt.replace('{insert}', insert)
        adjusted_birth_txt = adjusted_birth_txt.replace('{cap_insert}', cap_insert)
        adjusted_birth_txt = adjusted_birth_txt.replace('y_c', str(game.clan.your_cat.name))
        adjusted_birth_txt = _ww_birth_narration.reception(adjusted_birth_txt, birth_value, Cat, game, random.choice, locale=i18n.get('locale'))
        if game.clan.your_cat.status.is_clancat and game.clan.your_cat.status.rank != CatRank.NEWBORN:
            game.clan.your_cat.rank_change(CatRank.NEWBORN)
        if game.clan.your_cat.age != CatAge.NEWBORN:
            game.clan.your_cat.age = CatAge.NEWBORN
        game.cur_events_list.insert(0, Single_Event(adjusted_birth_txt, ['alert', 'birth_death'], game.clan.your_cat.ID))
    birth_type, parent1, parent2, adoptive_parents = _ww_initial_parentage.resolve(Cat, game, birth_type, BirthType, get_parents, generate_outsider_parent, pick_valid_parent)
    if _ww_prepare_only:
        return _ww_initial_parentage.read(game.clan.your_cat, game)
    num_siblings = _ww_initial_parentage.littermate_count(game.clan.your_cat, random)
    siblings = create_siblings(parent1, parent2, adoptive_parents, num_siblings) if num_siblings else []
    handle_inheritance(parent1, parent2, adoptive_parents, siblings)
    _ww_initial_parentage.complete([game.clan.your_cat, *siblings], Cat, game)
    handle_backstory(siblings)
    handle_birth_event(birth_type, parent1, parent2, adoptive_parents, siblings)
    _ww_litter_news.record_player_birth([game.clan.your_cat, *siblings], birth_type.value, parent1, parent2, adoptive_parents, Cat, game.clan.age)
    if parent1 and (not parent1.dead) and (parent1.gender == 'female'):
        parent1.get_injured('recovering from birth')
    elif parent2 and (not parent2.dead) and (parent2.gender == 'female'):
        parent2.get_injured('recovering from birth')
    adoptive_parents_cats = []
    for c in adoptive_parents:
        adoptive_parents_cats.append(Cat.fetch_cat(c))
    for c in [parent1, parent2] + adoptive_parents_cats:
        for s in siblings + [game.clan.your_cat]:
            from wilder_worlds_core.affectionate_gifts import public_parents
            if s and c and c.status.alive_in_your_cat_group and (c.ID in public_parents(s)):
                y = random.randrange(0, 20)
                start_relation = Relationship(c, s, False, True)
                start_relation.like += 30 + y
                start_relation.comfort = 10 + y
                start_relation.trust = 10 + y
                c.relationships[s.ID] = start_relation
                y = random.randrange(0, 20)
                start_relation = Relationship(s, c, False, True)
                start_relation.like += 30 + y
                start_relation.comfort = 10 + y
                start_relation.trust = 10 + y
                s.relationships[c.ID] = start_relation
    game.clan.your_cat.w_done = False
    game.clan.your_cat.age = CatAge.NEWBORN
    switch_set_value(Switch.continue_after_death, False)

def get_living_cats():
    living_cats = []
    for the_cat in Cat.all_cats_list:
        if not the_cat.dead and (not the_cat.status.is_outsider) and (not the_cat.moons == -1):
            living_cats.append(the_cat)
    return living_cats

def lifegen_process_text(text):
    cat_dict.clear()
    process_text_dict = cat_dict.copy()
    for abbrev in process_text_dict.keys():
        abbrev_cat = process_text_dict[abbrev]
        process_text_dict[abbrev] = (abbrev_cat, random.choice(abbrev_cat.pronouns))
    text = re.sub('\\{(.*?)\\}', lambda x: pronoun_repl(x, process_text_dict, False), text)
    text = text.replace('c_n', str(game.clan.displayname) + 'Clan')
    if game.clan.leader:
        text = re.sub('(?<!\\/)l_n(?!\\/)', str(game.clan.leader.name), text)
    if 'w_c' in text:
        if game.clan.war.get('at_war', True):
            text = text.replace('w_c', str(game.clan.war['enemy']))
    return text
from expansions.beneath_silverpelt.availability import batch_reads as _ww_prophecy_phase

@_ww_prophecy_phase
def generate_lifegen_events(attempts=None, *, rare=None, affair=None, shown=None):
    """
    LIFEGEN: Random flavour events on moonskip!
    """
    from expansions.beneath_silverpelt.availability import native_away
    if native_away(game.clan.your_cat):
        return None
    resident, neighbors, officials = _ww_flavor_context(game.clan, Cat)
    resource_dir = 'events/lifegen_events/moon_events/living/'
    if game.clan.your_cat.dead:
        if game.clan.your_cat.status.group == CatGroup.STARCLAN:
            resource_dir = 'events/lifegen_events/moon_events/starclan/'
        elif game.clan.your_cat.status.group == CatGroup.DARK_FOREST:
            resource_dir = 'events/lifegen_events/moon_events/dark_forest/'
        elif game.clan.your_cat.status.group == CatGroup.UNKNOWN_RESIDENCE:
            resource_dir = 'events/lifegen_events/moon_events/unknown_residence/'
    loaded_events = _ww_shared_life.Pool(resource_dir)
    loaded_events.update(load_lang_resource(resource_dir + 'general.json'))
    if game.clan.your_cat.status.rank.is_any_clancat_rank():
        loaded_events.update(load_lang_resource(resource_dir + 'general_no_kit.json'))
    if game.clan.your_cat.status.rank.is_any_clancat_rank() or game.clan.your_cat.status.rank in (CatRank.ROGUE, CatRank.KITTYPET, CatRank.LONER):
        loaded_events.update(load_lang_resource(resource_dir + game.clan.your_cat.status.rank + '.json'))
    if game.clan.your_cat.status.is_exiled():
        loaded_events.update(load_lang_resource(resource_dir + 'exiled.json'))
    if game.clan.your_cat.status.rank == CatRank.ELDER and game.clan.your_cat.moons < 100:
        loaded_events.update(load_lang_resource(resource_dir + 'young elder.json'))
    from hashlib import sha256
    possible_events = []
    possible_types = ['general']
    if game.clan.your_cat.joined_df:
        possible_types.append('df')
    if game.clan.your_cat.status.is_shunned():
        possible_types.append('shunned')
    if rare is None:
        rare = random.randint(1, 20) == 1
    if rare:
        possible_types.append('rare')
    if affair is None:
        affair = random.randint(1, 20) == 1
    if affair:
        possible_types.append('affair')
    shared = _ww_shared_life.Month(Cat, game)
    home = _ww_home_moments.Month(Cat, game)
    shunning = _ww_shunned_life.Camp(Cat, game) if 'shunned' in possible_types else None
    from integration.core_features.dialogue_family_binding import event_selector
    choose_event_cats = event_selector(choose_random_cats)
    # try:
    for key, event in loaded_events.items():
        event = _ww_patrol_switch.prepare(key, event)
        _ww_df_scene_id = _ww_df_pacing.scene(event, resource_dir, game.clan.your_cat)
        if not _ww_df_pacing.available(_ww_df_scene_id, game):
            continue
        event = _ww_df_pacing.roles(event, resource_dir, game.clan.your_cat)
        event = _ww_player_crush.prepare(key, event, game, Cat, resource_dir)
        if event is None:
            continue
        if 'season' in event and game.clan.current_season not in event['season']:
            continue
        if 'biome' in event and resident.biome not in event['biome']:
            continue
        if _ww_mate_discovery.matches(key, event):
            if 'affair' in possible_types:
                plans = _ww_mate_discovery.plans(key, event, game, Cat)
                if plans:
                    plan = random.choice(plans)
                    scene = sha256(event['event'].encode()).hexdigest() if shown is not None else None
                    possible_events.append([event['event'], event['types'], (), None, False, None, scene, None, None, None, None, plan])
            continue
        if _ww_foreign_flavor.witness_scene(key, event['event']):
            if 'affair' in possible_types:
                candidates = _ww_foreign_flavor.witness_candidates(game, Cat)
                if candidates:
                    mate, partner = random.choice(candidates)
                    scene = sha256(event['event'].encode()).hexdigest() if shown is not None else None
                    possible_events.append([event['event'], event['types'], (), None, False, None, scene, None, (mate, partner, key), None, _ww_df_scene_id, None])
            continue
        entry = _ww_foreign_flavor.scene(key, event['event'])
        involved_cats = []
        gift, cats = _ww_gift_roles(key, event)
        cicada = key == 'general35' and event['event'] == _ww_cicada_text
        if cicada and (not _ww_available_cicada_wings(game.clan.your_cat)):
            continue
        visit = _ww_nursery_visits.scene(key, event, resource_dir, game.clan.your_cat)
        home_scene = _ww_home_moments.scene(key, event, resource_dir)
        shared_scene = _ww_shared_life.scene(key, event, resource_dir)
        if shared_scene and shared_scene != 23 and (not shared.possible(shared_scene)):
            continue
        other_clan = None
        if entry is not None and entry.follow_up:
            follow_up = _ww_foreign_flavor.follow_up_cast(game, Cat, random.choice)
            if follow_up is None:
                continue
            lg_cat_dict, other_clan = follow_up
        elif entry is not None and entry.local_leader:
            lg_cat_dict = _ww_foreign_flavor.local_leader_cast(game, Cat)
        else:
            lg_cat_dict = choose_event_cats(cats_block=cats, rel_block=event['relationships'] if 'relationships' in event else [], your_cat=game.clan.your_cat, the_cat=None, visit_filter=shared.candidates(shared_scene) if shared_scene else home.candidates(home_scene) if home_scene else _ww_nursery_visits.candidates(key, visit, Cat, game))
        if not lg_cat_dict:
            continue
        if _ww_group_training.matches(key, event) and (not _ww_group_training.eligible(game.clan.your_cat, Cat, game)):
            continue
        interaction = None
        event_text = entry.text if entry is not None else event['event']
        if visit is not None:
            lg_cat_dict = _ww_nursery_visits.cast(key, visit, lg_cat_dict, Cat, game, random.choice)
            if not lg_cat_dict:
                continue
            event_text, interaction = _ww_nursery_visits.interaction(key, visit, lg_cat_dict)
        elif shared_scene and shared_scene != 23:
            drawn = shared.draw(shared_scene, lg_cat_dict, cats)
            if drawn is None:
                continue
            event_text, interaction = drawn
        elif home_scene:
            event_text = home.line(home_scene, lg_cat_dict.get('r_c:0'))
            if not event_text:
                continue
        elif shunning and (moment := _ww_shunned_life.story(key, event, resource_dir, game.clan.your_cat)):
            scene_draw = shunning.draw(moment, lg_cat_dict)
            if scene_draw is None:
                continue
            lg_cat_dict, event_text, interaction = scene_draw
        elif entry is not None and (not entry.follow_up):
            if entry.escort and (not _ww_foreign_flavor.escort_available(lg_cat_dict.get('r_c:0'), game, Cat)):
                continue
            cast = _ww_foreign_flavor.choose_contact(entry, game, Cat, random.choice)
            if cast is None:
                continue
            contact, other_clan = cast
            lg_cat_dict['r_c:1'] = contact
            interaction = [(entry, game.clan.your_cat, contact)]
        process_text_dict = {}
        for abbrev in lg_cat_dict:
            abbrev_cat = lg_cat_dict[abbrev]
            if not abbrev_cat:
                continue
            involved_cats.append(abbrev_cat.ID)
            process_text_dict[abbrev] = (str(abbrev_cat.name), random.choice(abbrev_cat.pronouns))
        if officials is not None and any((alias in event['event'] and cat is None for alias, cat in officials.items())):
            continue
        if key == 'general3' and event_text.startswith('You drop into a den to visit your '):
            from wilder_worlds_core.monthly_flavor_resources import parent_visit
            event_text = parent_visit(lg_cat_dict.get('r_c:0'), Cat, game)
            if not event_text:
                continue
        # process_text_dict["y_c"] = (str(game.clan.your_cat.name), random.choice(game.clan.your_cat.pronouns))
        processed_text = process_text(event_text, process_text_dict)
        processed_text = event_text_adjust(Cat=Cat, text=processed_text, clan=resident, other_clan=other_clan if other_clan is not None else random.choice(neighbors) if neighbors else None, clan_officials=officials)
        gift_pair = None
        peace_text = None
        if gift == 'special':
            giver, kit = (lg_cat_dict['r_c:0'], game.clan.your_cat)
            gift_pair = (giver, kit, 'peace' if _ww_is_peace_offering(giver, kit) else gift)
            peace_text = process_text(_ww_gift_peace_text, process_text_dict)
        elif gift in ('prey', 'kit_flower', 'small_feather'):
            gift_pair = (game.clan.your_cat, lg_cat_dict['r_c:0'], gift)
        elif gift is not None:
            gift_pair = (lg_cat_dict['r_c:0'], game.clan.your_cat, gift)
        scene = sha256(event['event'].encode()).hexdigest() if shown is not None else None
        possible_events.append([processed_text, event['types'], involved_cats, gift_pair, cicada, peace_text, scene, interaction, None, _ww_named_df.payload(key, event, lg_cat_dict), _ww_df_scene_id, ((_ww_patrol_story.payload(key, event, lg_cat_dict) or _ww_hideaways.payload(key, event, lg_cat_dict)) or _ww_group_training.payload(key, event, lg_cat_dict)) or _ww_patrol_switch.payload(key, event, lg_cat_dict)])
    # except Exception as e:
    #     print("ERROR Generating LifeGen Events:", e)
    if not possible_events:
        print('No possible events.')
        return
    if shown is not None:

        def already_shown(event):
            return event[6] in shown or any((sha256(text.encode()).hexdigest() in shown for text in (event[0], event[5]) if text is not None))
    if attempts is None:
        attempts = random.randint(0, 5)
    for _ in range(attempts):
        chosen_type = random.choice(possible_types)
        events_for_type = [event for event in possible_events if chosen_type in event[1] and (shown is None or not already_shown(event))]
        if not events_for_type:
            continue
        chosen_event = random.choice(events_for_type)
        if chosen_event[3] is not None:
            giver, recipient, gift_kind = chosen_event[3]
            if gift_kind == 'honey':
                if not _ww_honey_eligible(giver, recipient, gift_kind):
                    continue
            elif not _ww_close_gift_ties(giver, recipient):
                continue
        if _ww_mate_discovery.owned(chosen_event[11]):
            _ww_mate_discovery.publish(chosen_event[11], game, Cat, Single_Event, shown, chosen_event[6])
            continue
        if chosen_event[8] is not None:
            if _ww_foreign_flavor.publish_witness(game, Cat, chosen_event[8], random) and shown is not None:
                shown.append(chosen_event[6])
            continue
        if not any((event.text in (chosen_event[0], chosen_event[5]) for event in game.cur_events_list)):
            with _ww_df_pacing.publication(chosen_event[10], game, shown) as _ww_df_allowed:
                if not _ww_df_allowed:
                    continue
                if chosen_event[11] is not None:
                    if _ww_group_training.owned(chosen_event[11]):
                        _ww_group_training.publish(chosen_event[11], game, Cat, Single_Event, shown, chosen_event[6])
                    elif _ww_patrol_switch.owned(chosen_event[11]):
                        _ww_patrol_switch.publish(chosen_event[11], game, Cat, Single_Event, shown, chosen_event[6])
                    elif _ww_hideaways.owned(chosen_event[11]):
                        _ww_hideaways.publish(chosen_event[11], game, Cat, Single_Event, shown, chosen_event[6])
                    else:
                        _ww_patrol_story.publish(chosen_event[11], game, Cat, Single_Event, shown, chosen_event[6])
                    continue
                if chosen_event[3] is not None and chosen_event[3][2] in _ww_monthly_items.SCENES:
                    _ww_monthly_items.publish(chosen_event[3], chosen_event[0], chosen_event[2], game, Cat, shown=shown, signature=chosen_event[6])
                    continue
                if chosen_event[9] is not None:
                    _ww_named_df.publish_chosen(chosen_event, Cat, game, Single_Event, shown)
                    continue
                if shown is not None:
                    shown.append(chosen_event[6])
                text, gift_pair = (chosen_event[0], chosen_event[3])
                if gift_pair is not None:
                    if gift_pair[2] == 'peace':
                        text = chosen_event[5]
                    _ww_apply_gift(*gift_pair)
                for pair in chosen_event[7] or ():
                    _ww_foreign_flavor.apply(*pair)
                event = Single_Event(text, 'alert', chosen_event[2])
                if chosen_event[4] and (not _ww_cicada_reward(game.clan.your_cat, event)):
                    continue
                game.cur_events_list.insert(0, event)

# Parent events for moons 1-5
def generate_kit_events():
    from integration.quarter_moon.narrative import nursery_scene
    return nursery_scene(__import__('sys').modules[__name__], game)

def generate_app_ceremony():
    return _ww_player_ceremonies.apprentice(Cat, game, lifegen_ceremonies, rng=random, pronoun=pronoun_repl, factory=Single_Event, clan_text=lambda name: i18n.t('general.clan', name=name))

def generate_ceremony():
    if _ww_ceremony_memorial.pending(game.clan.your_cat, game):
        return
    return _ww_player_ceremonies.run(Cat, game, lifegen_ceremonies, load_lang_resource('events/ceremonies/ceremony_traits.json'), rng=random, pronoun=pronoun_repl, factory=Single_Event, annotate=_ww_ceremony_memorial.annotate, publish=_ww_publish_warrior_ceremony, clan_text=lambda name: i18n.t('general.clan', name=name))

def generate_elder_ceremony():
    return _ww_player_ceremonies.run(Cat, game, lifegen_ceremonies, load_lang_resource('events/ceremonies/ceremony_traits.json'), rng=random, pronoun=pronoun_repl, factory=Single_Event, clan_text=lambda name: i18n.t('general.clan', name=name), annotate=lambda event, *args: event, publish=_ww_publish_warrior_ceremony, phase='retirement')

def generate_outsider_age_ceremony():
    """lg: shows a short milestone message when the player cat reaches a new
    age while living as a kittypet, loner, or rogue, instead of a Clan ceremony."""
    your_cat = game.clan.your_cat
    stage_by_moons = {6: 'adol', 12: 'adult', 240: 'senior'}
    stage = stage_by_moons.get(your_cat.moons)
    social = str(your_cat.status.social)
    if stage is None or social not in ('kittypet', 'loner', 'rogue'):
        return
    load_ceremonies()
    key = f'{social}_{stage}'
    if key not in CEREMONY_TXT:
        return
    ceremony_txt = event_text_adjust(Cat, CEREMONY_TXT[key][1], main_cat=your_cat)
    game.cur_events_list.insert(0, Single_Event(ceremony_txt, ['alert', 'ceremony'], your_cat.ID))

def check_gain_app(checks):
    return _ww_player_ceremonies.gain_apprentice(Cat, game, lifegen_ceremonies, checks, rng=random, pronoun=pronoun_repl, factory=Single_Event, clan_text=lambda name: i18n.t('general.clan', name=name))

def check_gain_mate(checks):
    if len(game.clan.your_cat.mate) == checks[1] + 1:
        try:
            d_txt = lifegen_ceremonies
            try:
                ceremony_txt = random.choice(d_txt['gain_mate ' + str(game.clan.your_cat.status.rank).replace(' ', '') + ' ' + str(Cat.all_cats[game.clan.your_cat.mate[-1]].status.rank).replace(' ', '')])
            except:
                ceremony_txt = random.choice(d_txt['gain_mate general'])
            mate = Cat.all_cats[game.clan.your_cat.mate[-1]]
            cat_dict['mate1'] = mate
            ceremony_txt = re.sub('(?<!\\/)mate1(?!\\/)', str(mate.name), ceremony_txt)
            process_text_dict = cat_dict.copy()
            for abbrev in process_text_dict.keys():
                abbrev_cat = process_text_dict[abbrev]
                process_text_dict[abbrev] = (abbrev_cat, random.choice(abbrev_cat.pronouns))
            ceremony_txt = re.sub('\\{(.*?)\\}', lambda x: pronoun_repl(x, process_text_dict, False), ceremony_txt)
            game.cur_events_list.insert(0, Single_Event(ceremony_txt, 'alert', game.clan.your_cat.ID))
        except:
            print('You gained a new mate but an event could not be shown1')
    elif switch_get_value(Switch.accept):
        try:
            d_txt = lifegen_ceremonies
            try:
                ceremony_txt = random.choice(d_txt['gain_mate ' + str(game.clan.your_cat.status.rank).replace(' ', '') + ' ' + str(Cat.all_cats[game.clan.your_cat.mate[-1]].status.rank).replace(' ', '')])
            except:
                ceremony_txt = random.choice(d_txt['gain_mate general'])
            mate = Cat.all_cats[game.clan.your_cat.mate[-1]]
            cat_dict['mate1'] = mate
            ceremony_txt = re.sub('(?<!\\/)mate1(?!\\/)', str(mate.name), ceremony_txt)
            process_text_dict = cat_dict.copy()
            for abbrev in process_text_dict.keys():
                abbrev_cat = process_text_dict[abbrev]
                process_text_dict[abbrev] = (abbrev_cat, random.choice(abbrev_cat.pronouns))
            ceremony_txt = re.sub('\\{(.*?)\\}', lambda x: pronoun_repl(x, process_text_dict, False), ceremony_txt)
            game.cur_events_list.insert(0, Single_Event(ceremony_txt, 'alert', game.clan.your_cat.ID))
            switch_set_value(Switch.accept, False)
            checks[1] = len(game.clan.your_cat.mate)
        except:
            print('You gained a new mate but an event could not be shown1')
    elif switch_get_value('reject'):
        try:
            new_mate = switch_get_value(Switch.new_mate)
            f_txt = load_lang_resource('events/lifegen_events/mate_lifegen.json')
            r = random.randint(1, 3)
            if r == 1:
                new_mate.relationships[game.clan.your_cat.ID].romance -= 8
            elif r == 2:
                new_mate.relationships[game.clan.your_cat.ID].romance -= 8
                new_mate.relationships[game.clan.your_cat.ID].like -= 8
                game.clan.your_cat.relationships[new_mate.ID].comfort -= 5
            elif r == 3:
                new_mate.relationships[game.clan.your_cat.ID].romance -= 5
                new_mate.relationships[game.clan.your_cat.ID].like -= 10
                game.clan.your_cat.relationships[new_mate.ID].like -= 10
            ceremony_txt = random.choice(f_txt['reject' + str(r)])
            cat_dict['mate1'] = new_mate
            ceremony_txt = re.sub('(?<!\\/)mate1(?!\\/)', str(new_mate.name), ceremony_txt)
            process_text_dict = cat_dict.copy()
            for abbrev in process_text_dict.keys():
                abbrev_cat = process_text_dict[abbrev]
                process_text_dict[abbrev] = (abbrev_cat, random.choice(abbrev_cat.pronouns))
            ceremony_txt = re.sub('\\{(.*?)\\}', lambda x: pronoun_repl(x, process_text_dict, False), ceremony_txt)
            game.cur_events_list.insert(0, Single_Event(ceremony_txt, 'alert', game.clan.your_cat.ID))
            switch_set_value(Switch.reject, False)
        except:
            print('You rejected a cat but an event could not be shown')

def check_gain_kits(checks):
    if not game.clan.your_cat.inheritance:
        from scripts.cat_relations.inheritance import Inheritance
        game.clan.your_cat.inheritance = Inheritance(game.clan.your_cat)
    if len(game.clan.your_cat.inheritance.get_blood_kits()) > checks[2]:
        if 'name kits' not in switch_get_value(Switch.windows_dict):
            switch_append_list_value(Switch.windows_dict, 'name kits')

def check_retire():
    if switch_get_value(Switch.retire):
        switch_set_value(Switch.retire, False)

def generate_death_event():
    from wilder_worlds_core.spirit_crossing import arrive
    return arrive(game, Single_Event)

def mediator_events(cat):
    """Check for mediator events"""
    if get_clan_setting('become_mediator'):
        # Note: These chances are large since it triggers every moon.
        # Checking every moon has the effect giving older cats more chances to become a mediator
        _ = constants.CONFIG['roles']['become_mediator_chances']
        if _ww_specialist_permitted(cat, CatRank.MEDIATOR, game) and (cat.status.rank in _ and (not int(random.random() * _[cat.status.rank]))):
            game.cur_events_list.append(_ww_clan_notice(Single_Event(event_text_adjust(Cat, i18n.t('hardcoded.event_mediator_app'), main_cat=cat), 'ceremony', cat.ID), game, cat.status.group_ID))
            cat.rank_change(CatRank.MEDIATOR)

def get_moon_freshkill():
    """Adding auto freshkill for the current moon."""
    healthy_hunter = list(filter(lambda c: c.status.rank in (CatRank.WARRIOR, CatRank.APPRENTICE, CatRank.LEADER, CatRank.DEPUTY) and c.status.alive_in_player_clan and (not c.not_working()), Cat.all_cats.values()))
    prey_amount = 0
    for cat in healthy_hunter:
        lower_value = constants.PREY_CONFIG['auto_warrior_prey'][0]
        upper_value = constants.PREY_CONFIG['auto_warrior_prey'][1]
        if cat.status.rank == CatRank.APPRENTICE:
            lower_value = constants.PREY_CONFIG['auto_apprentice_prey'][0]
            upper_value = constants.PREY_CONFIG['auto_apprentice_prey'][1]
        prey_amount += random.randint(lower_value, upper_value)
    if not getattr(game, '_ww_weekly_auto_hunting', False):
        game.freshkill_event_list.append(i18n.t('hardcoded.prey_catch_count', count=prey_amount))
    used_auto = False
    if get_clan_setting('freshkill'):
        if True:
            prey_amount = auto_freshkill()
            used_auto = True
    game.clan.freshkill_pile.add_freshkill(prey_amount, apply_outsider_yield=not used_auto)

def _ww_scoped_clan_focus(scope):
    """
    This function should be called late in the 'one_moon' function and handles all focuses which are possible to handle here:
        - business as usual
        - hunting
        - herb gathering
        - threaten outsiders
        - seek outsiders
        - sabotage other clans
        - aid other clans
        - raid other clans
        - hoarding
    Focus which are not able to be handled here:
        rest_and_recover - handled in:
            - 'handle_outbreaks'
            - 'condition_events.handle_injuries'
            - 'condition_events.handle_illnesses'
            - 'cat.moon_skip_illness'
            - 'cat.moon_skip_injury'
    """
    # if no focus is selected, skip all other
    focus_text = i18n.t('defaults.focus_text')
    if scope.setting('business_as_usual') or scope.setting('rest_and_recover'):
        return
    elif scope.setting('hunting'):
        # handle warrior
        healthy_warriors = [cat for cat in scope.people() if cat.status.rank.is_any_adult_warrior_like_rank() and scope.available(cat)]
        warrior_amount = len(healthy_warriors) * constants.CONFIG['focus']['hunting'][CatRank.WARRIOR]
        # handle apprentices
        healthy_apprentices = [cat for cat in scope.people() if cat.status.rank == CatRank.APPRENTICE and scope.available(cat)]
        app_amount = len(healthy_apprentices) * constants.CONFIG['focus']['hunting'][CatRank.APPRENTICE]
        # finish
        total_amount = warrior_amount + app_amount + scope.hunting_bonus(warrior_amount + app_amount)
        _ww_food.hunting(scope.view.freshkill_pile.add_freshkill)(total_amount)
        focus_text = i18n.t('hardcoded.focus_prey', count=total_amount)
        scope.food_events.append(focus_text)
    elif scope.setting('herb_gathering'):
        # get medicine cats
        healthy_meds = scope.find_roles(ranks=[CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE], working=True)
        # get warriors to help
        healthy_warriors = scope.find_roles(ranks=[CatRank.WARRIOR, CatRank.DEPUTY, CatRank.LEADER], working=True)
        focus_text = scope.view.herb_supply.handle_focus(healthy_meds, healthy_warriors)
    elif scope.setting('threaten_outsiders'):
        amount = constants.CONFIG['focus']['outsiders']['reputation']
        scope.change_reputation(-amount)
        focus_text = None
    elif scope.setting('seek_outsiders'):
        amount = constants.CONFIG['focus']['outsiders']['reputation']
        scope.change_reputation(amount)
        focus_text = None
    elif scope.setting('sabotage_other_clans') or scope.setting('aid_other_clans'):
        amount = constants.CONFIG['focus']['other_clans']['relation']
        if scope.setting('sabotage_other_clans'):
            amount = amount * -1
        for name in scope.view.clans_in_focus:
            clan = [clan for clan in scope.view.all_other_clans if clan.group_ID == name][0]
            scope.change_relations(clan, amount)
        focus_text = None
    elif scope.setting('hoarding') or scope.setting('raid_other_clans'):
        info_dict = constants.CONFIG['focus']['hoarding']
        if scope.setting('raid_other_clans'):
            info_dict = constants.CONFIG['focus']['raid_other_clans']
        involved_cats = {'injured': [], 'sick': []}
        # handle prey
        healthy_warriors = list(filter(lambda c: c.status.rank.is_any_adult_warrior_like_rank() and scope.member(c) and scope.available(c), scope.people()))
        warrior_amount = len(healthy_warriors) * info_dict['prey_warrior']
        scope.view.freshkill_pile.add_freshkill(warrior_amount)
        scope.food_events.append(i18n.t('hardcoded.focus_raid_prey', count=warrior_amount))
        # handle herbs
        healthy_meds = list(filter(lambda c: c.status.rank == CatRank.MEDICINE_CAT and scope.member(c) and scope.available(c), scope.people()))
        herb_focus_text = scope.view.herb_supply.handle_focus(healthy_meds)
        # handle injuries / illness
        relevant_cats = healthy_warriors + healthy_meds
        if scope.setting('raid_other_clans'):
            chance = info_dict[f'injury_chance_warrior']
            # increase the chance of injuries depending on how many clans are raided
            increase = info_dict['chance_increase_per_clan']
            chance -= increase * len(scope.view.clans_in_focus)
        for cat in relevant_cats:
            # if the raid setting or 50/50 for hoarding to get to the injury part
            if scope.setting('raid_other_clans') or random.getrandbits(1):
                status_use = cat.status.rank
                if status_use in (CatRank.DEPUTY, CatRank.LEADER):
                    status_use = CatRank.WARRIOR
                chance = info_dict[f'injury_chance_{status_use}']
                if scope.setting('raid_other_clans'):
                    # increase the chance of injuries depending on how many clans are raided
                    increase = info_dict['chance_increase_per_clan']
                    chance -= increase * len(scope.view.clans_in_focus)
                if not int(random.random() * chance):  # 1/chance
                    possible_injuries = []
                    injury_dict = info_dict['injuries']
                    for injury, amount in injury_dict.items():
                        possible_injuries.extend([injury] * amount)
                    chosen_injury = random.choice(possible_injuries)
                    cat.get_injured(chosen_injury)
                    involved_cats['injured'].append(cat.ID)
                else:
                    chance = constants.CONFIG['focus']['hoarding']['illness_chance']
                    if not int(random.random() * chance):  # 1/chance
                        possible_illnesses = []
                        injury_dict = constants.CONFIG['focus']['hoarding']['illnesses']
                        for illness, amount in injury_dict.items():
                            possible_illnesses.extend([illness] * amount)
                        chosen_illness = random.choice(possible_illnesses)
                        cat.get_ill(chosen_illness)
                        involved_cats['sick'].append(cat.ID)
        # if it is raiding, lower the relation to other clans
        if scope.setting('raid_other_clans'):
            for name in scope.view.clans_in_focus:
                clan = [clan for clan in scope.view.all_other_clans if clan.group_ID == name][0]
                amount = -constants.CONFIG['focus']['raid_other_clans']['relation']
                scope.change_relations(clan, amount)
        # finish
        text_snippet = 'hardcoded.focus_injury_hoarding'
        if scope.setting('raid_other_clans'):
            text_snippet = 'hardcoded.focus_injury_raiding'
        for condition_type, value in involved_cats.items():
            scope.events.append(Single_Event(i18n.t(text_snippet, condition=condition_type, count=len(value)), 'health', value))
        focus_text = i18n.t('hardcoded.focus_prey', count=warrior_amount)
        if herb_focus_text:
            focus_text += f' {herb_focus_text}'
    if focus_text:
        scope.events.insert(0, _ww_clan_notice(Single_Event(focus_text, 'misc'), game, scope.group))

def handle_focus():
    """
    This function should be called late in the 'one_moon' function and handles all focuses which are possible to handle here:
        - business as usual
        - hunting
        - herb gathering
        - threaten outsiders
        - seek outsiders
        - sabotage other clans
        - aid other clans
        - raid other clans
        - hoarding
    Focus which are not able to be handled here:
        rest_and_recover - handled in:
            - 'handle_outbreaks'
            - 'condition_events.handle_injuries'
            - 'condition_events.handle_illnesses'
            - 'cat.moon_skip_illness'
            - 'cat.moon_skip_injury'
    """
    _ww_clan_focus_effects.process(game, Cat, _ww_scoped_clan_focus)

def handle_lost_cats_return(predetermined_cat_IDs: list=None):
    """
    TODO: DOCS
    """
    cat_IDs = []
    if predetermined_cat_IDs:
        cat_IDs = predetermined_cat_IDs
    if not predetermined_cat_IDs:
        eligible_cats = [cat for cat in Cat.all_cats.values() if not cat.dead and cat.status.is_lost(CatGroup.PLAYER_CLAN_ID) if not _ww_origin_search.active(cat, game)]
        if not eligible_cats:
            return
        lost_cat = random.choice(eligible_cats)
        if lost_cat.age in (CatAge.NEWBORN, CatAge.KITTEN):
            return
        cat_IDs.append(lost_cat.ID)
        if lost_cat.status.is_former_clancat:
            text = i18n.t(f'hardcoded.event_lost{random.choice(range(1, 5))}')
        else:
            # this would be the child of a lost cat, who inherited the lost status from the parent and was never a clancat
            text = i18n.t('hardcoded.event_returning_child_of_lost', parent_name=Cat.fetch_cat(lost_cat.parent1).name)
        additional_cats = lost_cat.add_to_clan()
        cat_IDs.extend(additional_cats)
        if additional_cats:
            text += i18n.t('hardcoded.event_lost_kits', count=len(additional_cats))
        text = event_text_adjust(Cat, text, main_cat=lost_cat, clan=game.clan)
        game.cur_events_list.append(Single_Event(text, 'misc', cat_IDs))
    # Perform a ceremony if needed
    for cat_ID in cat_IDs:
        x = Cat.fetch_cat(cat_ID)
        if x.status.rank in [CatRank.APPRENTICE, CatRank.MEDICINE_APPRENTICE, CatRank.MEDIATOR_APPRENTICE, CatRank.KITTEN, CatRank.NEWBORN]:
            if x.moons >= 15:
                if x.status.rank == CatRank.MEDICINE_APPRENTICE:
                    ceremony(x, CatRank.MEDICINE_CAT)
                elif x.status.rank == CatRank.MEDIATOR_APPRENTICE:
                    ceremony(x, CatRank.MEDIATOR)
                else:
                    ceremony(x, CatRank.WARRIOR)
            elif not x.status.rank.is_any_apprentice_rank() and x.moons >= 6:
                ceremony(x, CatRank.APPRENTICE)

def handle_fading(cat):
    """
    TODO: DOCS
    """
    if get_clan_setting('fading') and (not cat.prevent_fading) and (cat.ID not in (game.clan.instructor.ID, game.clan.demon.ID)) and (not cat.faded):
        age_to_fade = constants.CONFIG['fading']['age_to_fade']
        opacity_at_fade = constants.CONFIG['fading']['opacity_at_fade']
        fading_speed = constants.CONFIG['fading']['visual_fading_speed']
        # Handle opacity
        cat.pelt.opacity = int((100 - opacity_at_fade) * (1 - (cat.dead_for / age_to_fade) ** fading_speed) + opacity_at_fade)
        cat.pelt.rebuild_sprite = True
        # Deal with fading the cat if they are old enough.
        # If order not to add a cat to the faded list
        # twice, we can't remove them or add them to
        if cat.dead_for > age_to_fade:
            # faded cat list here. Rather, they are added to
            # a list of cats that will be "faded" at the next save.
            # Remove from med cat list, just in case.
            # This should never be triggered, but I've has an issue or
            # two with this, so here it is.
            if cat.ID in game.clan.med_cat_list:
                game.clan.med_cat_list.remove(cat.ID)
            # Unset their mate, if they have one
            if len(cat.mate) > 0:
                for mate_id in cat.mate:
                    if Cat.all_cats.get(mate_id):
                        cat.unset_mate(Cat.all_cats.get(mate_id))
            # If the cat is the current med, leader, or deputy, remove them
            if game.clan.leader:
                if game.clan.leader.ID == cat.ID:
                    game.clan.leader = None
            if game.clan.deputy:
                if game.clan.deputy.ID == cat.ID:
                    game.clan.deputy = None
            if game.clan.medicine_cat:
                if game.clan.medicine_cat.ID == cat.ID:
                    if game.clan.med_cat_list:  # If there are other med cats
                        game.clan.medicine_cat = Cat.fetch_cat(game.clan.med_cat_list[0])
                    else:
                        game.clan.medicine_cat = None
            add_cat_to_fade_id(cat.ID)
            cat.set_faded()

def one_moon_outside_cat(cat, other_clan_cats: list=None):
    """
    exiled cat events
    """
    # aging the cat
    cat.one_moon(other_clan_cats)
    if _ww_extended_mortality.enforce_cap(cat, game, Single_Event):
        return
    if _ww_extended_mortality.outside_old_age(cat, game, Single_Event, random):
        return
    cat.manage_outside_trait()
    handle_outside_EX(cat)
    # LG
    if cat.status.is_exiled(CatGroup.PLAYER_CLAN_ID) and cat.ID != game.clan.your_cat.ID and (not int(random.random() * 30)):
        if _ww_automatic_return(cat, Cat, game) and cat.return_home():
            return
    # ---
    # handling the rank changes for Other Clan cats
    # this is SUPER rudimentary rn, really just a temp patch to handle our current little edge-cases
    if cat.status.is_other_clancat:
        perform_ceremonies(cat)
    cat.skills.progress_skill(cat)
    Pregnancy_Events.handle_having_kits(cat, clan=game.clan)
    if not cat.dead:
        OutsiderEvents.killing_outsiders(cat)

def one_moon_cat(cat):
    """
    Triggers various moon events for a cat.
    -If dead, cat is given thought, dead_for count increased, and fading handled (then function is returned)
    -Outbreak chance is handled, death event is attempted, and conditions are handled (if death happens, return)
    -cat.one_moon() is triggered
    -mediator events are triggered (this includes the cat choosing to become a mediator)
    -freshkill pile events are triggered
    -if the cat is injured or ill, they're given their own set of possible events to avoid unrealistic behavior.
    They will handle disability events, coming out, pregnancy, apprentice EXP, ceremonies, relationship events, and
    will generate a new thought. Then the function is returned.
    -if the cat was not injured or ill, then they will do all of the above *and* trigger misc events, acc events,
    and new cat events
    """
    if cat.faded:
        return
    if cat.dead:
        cat.get_new_thought(CatThought.WHILE_DEAD)
        if cat.ID in game.just_died and cat.status.rank != CatRank.NEWBORN:
            if not _ww_week_processing(game):
                # kitten to apprentice - for now it's going to be limited to warrior apprentices
                # use >= (with a kitten guard) so kittens past 6 moons still get promoted
                cat.moons = _ww_extended_mortality.after_death_age(cat.moons)
        else:
            cat.status.increase_current_moons_as()
        handle_fading(cat)
        cat.talked_to = False
        return
    if cat.status.is_shunned() and cat.status.alive_in_player_clan:
        standing = cat.status.get_standing_with_group(CatGroup.PLAYER_CLAN_ID)
        shunned_moons = 0
        if standing and isinstance(standing[-1], list):
            if standing[-1][0] == CatStanding.SHUNNED:
                shunned_moons = game.clan.age - standing[-1][1]
        chance = constants.CONFIG['lifegen']['shunned_cat']['max_shunned_moons'] - shunned_moons
        if chance < 1:
            chance = 1
        if not int(random.random() * chance):
            exile_or_forgive(cat)
    # we aren't going to worry about sourcing a mentor, we're gonna pretend it's "hidden" from the player
    # apprentice to full
    # warrior
    if cat.status.rank == CatRank.LEADER and cat.status.is_shunned() and (cat.name.specsuffix_hidden is False):
        cat.name.specsuffix_hidden = True
    # corrects the name if the leader is shunned but their special suffix isnt hidden
    cat.status.increase_current_moons_as()
    # all actions, which do not trigger an event display and
    # are connected to cats are located in there
    cat.one_moon()
    if _ww_extended_mortality.enforce_cap(cat, game, Single_Event):
        return
    if constants.CONFIG['event_generation']['debug_type_override']:
        debug_type_override = constants.CONFIG['event_generation']['debug_type_override']
        if debug_type_override in ['death', 'injury']:
            handle_injuries_or_general_death(cat)
        elif debug_type_override == 'misc':
            other_interactions(cat)
        elif debug_type_override == 'new_cat':
            invite_new_cats(cat)
    # Handle Mediator Events
    mediator_events(cat)
    # LIFEGEN: handle faith events
    # they only get a faith event if they hit the chance. that chance being 8 rn
    if not int(random.random() * 8):
        generate_faith_events(cat)
    # ---
    # handle nutrition amount
    # (CARE: the cats have to be fed before this happens - should be handled in "one_moon" function)
    if game.clan.game_mode in ('expanded', 'cruel season') and game.clan.freshkill_pile:
        Condition_Events.handle_nutrient(cat, game.clan.freshkill_pile.nutrition_info)
        if cat.dead:
            return
    cat.talked_to = False
    cat.insulted = False
    cat.flirted = False
    cat.did_activity = False
    # prevent injured or sick cats from unrealistic Clan events
    if cat.is_ill() or cat.is_injured():
        if cat.is_ill() and cat.is_injured():
            if random.getrandbits(1):
                triggered_death = Condition_Events.handle_injuries(cat)
                if not triggered_death:
                    Condition_Events.handle_illnesses(cat)
            else:
                triggered_death = Condition_Events.handle_illnesses(cat)
                if not triggered_death:
                    Condition_Events.handle_injuries(cat)
        elif cat.is_ill():
            Condition_Events.handle_illnesses(cat)
        else:
            Condition_Events.handle_injuries(cat)
        switch_set_value(Switch.skip_conditions, [])
        if cat.dead:
            return
        handle_outbreaks(cat)
    elif cat.ID != game.clan.your_cat.ID and cat.status.rank not in (CatRank.KITTEN, CatRank.ELDER, CatRank.NEWBORN) and (not cat.status.is_outsider) and (not cat.dead):
        cat.experience += random.randint(0, 5)
    # newborns don't do much
    if cat.status.rank == CatRank.NEWBORN:
        return
    if (cat.status.alive_in_your_cat_group or cat.status.alive_in_player_clan) and (not cat.status.is_outsider):
        if not cat.status.is_shunned():
            handle_apprentice_EX(cat)  # This must be before perform_ceremonies!
        # this HAS TO be before the cat.is_disabled() so that disabled kits can choose a med cat or mediator position
        perform_ceremonies(cat)
    cat.skills.progress_skill(cat)  # This must be done after ceremonies. 
    # check for death/reveal/risks/retire caused by permanent conditions
    if cat.is_disabled():
        Condition_Events.handle_already_disabled(cat)
        if cat.dead:
            return
    coming_out(cat)
    Pregnancy_Events.handle_having_kits(cat, clan=game.clan)
    # Stop the timeskip if the cat died in childbirth
    if cat.dead:
        return
    # relationships have to be handled separately, because of the ceremony name change
    if cat.status.alive_in_player_clan:
        cat.relationship_interaction()
        Relation_Events.handle_relationships(cat)
    # now we make sure ill and injured cats don't get interactions they shouldn't
    if cat.is_ill() or cat.is_injured():
        return
    invite_new_cats(cat)
    other_interactions(cat)
    gain_accessories(cat)
    cat.get_new_thought()
    if random.getrandbits(1):
        triggered_death = handle_injuries_or_general_death(cat)
        if not triggered_death:
            triggered_death = handle_illnesses_or_illness_deaths(cat)
    else:
        triggered_death = handle_illnesses_or_illness_deaths(cat)
        if not triggered_death:
            triggered_death = handle_injuries_or_general_death(cat)
    if triggered_death:
        switch_set_value(Switch.skip_conditions, [])
        return
    handle_murder(cat)
    switch_set_value(Switch.skip_conditions, [])

def load_war_resources():
    global WAR_TXT, war_lang
    if war_lang == i18n.config.get('locale'):
        return
    WAR_TXT = load_lang_resource('events/war.json')
    war_lang = i18n.config.get('locale')

def check_war(*, guarded=(), envoys=()):
    """
    interactions with other clans
    """
    global WAR_TXT
    # if there are somehow no other clans, don't proceed
    if not game.clan.all_other_clans:
        return
    # Prevent wars from starting super early in the game.
    if game.clan.age <= 4:
        return
    # check that the save dict has all the things we need
    if 'at_war' not in game.clan.war:
        game.clan.war['at_war'] = False
    if 'enemy' not in game.clan.war:
        game.clan.war['enemy'] = None
    if 'duration' not in game.clan.war:
        game.clan.war['duration'] = 0
    # check if war in progress
    war_events: list = []
    enemy_clan = None
    if game.clan.war['at_war']:
        # Grab the enemy clan object
        enemy_clan = _ww_clan_wars.native_opponent(game.clan)
        if enemy_clan is None:
            _ww_clan_wars.end_native(game.clan)
            return
        threshold = _ww_clan_wars.threshold(enemy_clan.temperament, start=False)
        threshold -= int(game.clan.war['duration'])
        if enemy_clan.relations < 0:
            enemy_clan.relations = 0
        # check if war should conclude, if not, continue
        if enemy_clan.relations >= threshold and game.clan.war['duration'] > 1:
            _ww_clan_wars.end_native(game.clan)
            enemy_clan.relations += 2
            war_events = ['At dusk, c_n and o_c_n agree to a truce. For the first time in moons, the border is quiet.'] if frozenset(('1', str(enemy_clan.group_ID))) in envoys else WAR_TXT['conclusion_events']
        else:  # try to influence the relation with warring clan
            game.clan.war['duration'] += 1
            choice = 'neutral' if frozenset(('1', str(enemy_clan.group_ID))) in guarded else random.choice(['rel_up', 'neutral', 'rel_down'])
            game.clan.war['ww_trend'] = choice
            switch_set_value(Switch.war_rel_change_type, choice)
            war_events = WAR_TXT['progress_events'][choice]
            if enemy_clan.relations < 0:
                enemy_clan.relations = 0
            if choice == 'rel_up':
                enemy_clan.relations += 2
            elif choice == 'rel_down' and enemy_clan.relations > 1:
                enemy_clan.relations -= 1
    else:  # try to start a war if no war in progress
        for other_clan in game.clan.all_other_clans:
            if frozenset(('1', str(other_clan.group_ID))) in guarded:
                continue
            if _ww_clan_wars.foreign_occupied(game.clan, str(other_clan.group_ID)):
                continue
            threshold = _ww_clan_wars.threshold(other_clan.temperament, start=True)
            if int(other_clan.relations) <= threshold and (not int(random.random() * int(other_clan.relations))):
                enemy_clan = other_clan
                _ww_clan_wars.start_native(game.clan, other_clan)
                war_events = WAR_TXT['trigger_events']
                switch_set_value(Switch.war_rel_change_type, 'rel_down')
                break
    # if nothing happened, return
    if not war_events or not enemy_clan:
        return
    available_med = find_alive_cats_with_rank(Cat, [CatRank.MEDICINE_CAT], working=True)
    filtered_events = [event for event in war_events if not (not game.clan.leader and 'lead_name' in event) and (not (not game.clan.deputy and 'dep_name' in event)) and (not (not available_med and 'med_name' in event))]
    if not filtered_events:
        return
    # grab our war "notice" for this moon
    event = random.choice(filtered_events)
    event = ongoing_event_text_adjust(Cat, event, other_clan_name=i18n.t('general.clan', name=enemy_clan.name), clan=game.clan)
    game.cur_events_list.append(_ww_clan_notice(Single_Event(event, 'other_clans'), game, '1'))

@_ww_graduation.decorate(game)
def perform_ceremonies(cat):
    """
    ceremonies
    """
    global ceremony_accessory
    # TODO: hardcoded events, not good, consider how to convert to ShortEvent
    #  we *do* have a ceremony dict and format, not sure why it isn't being used here
    # PROMOTE DEPUTY TO LEADER, IF NEEDED -----------------------
    if game.clan.leader:
        leader_dead = game.clan.leader.dead
        leader_outside = game.clan.leader.status.is_outsider
    else:
        leader_dead = True
        # If leader is None, treat them as dead (since they are dead - and faded away.)
        leader_outside = True
    # If a Clan deputy exists, and the leader is dead,
    #  outside, or doesn't exist, make the deputy leader.
    if game.clan.deputy:
        if _ww_can_succeed(game, cat):
            _ww_previous_name = str(cat.name)
            game.clan.new_leader(game.clan.deputy)
            text = ''
            if game.clan.deputy.personality.trait == 'bloodthirsty':
                text = i18n.t('hardcoded.ceremony_leader_bloodthirsty', oldname=_ww_previous_name, newname=cat.name)
            else:
                c = random.randint(1, 3)
                # LG
                text = i18n.t(f'hardcoded.ceremony_leader_{c}', oldname=_ww_previous_name, newname=cat.name)
            _ww_moonpool_name = _ww_moonpool.NAME
            if getattr(game, '_ww_leadership_promoting', None) is not cat:
                text += ' ' + i18n.t('hardcoded.lifegen_ceremony_moonplace', oldname=_ww_previous_name, newname=cat.name, moonplace=_ww_moonpool_name)
            # ---
            # game.ceremony_events_list.append(text)
            text += ' ' + i18n.t('hardcoded.ceremony_closer')
            text = event_text_adjust(Cat, text, main_cat=cat)
            game.cur_events_list.append(_ww_clan_notice(Single_Event(text, 'ceremony', game.clan.deputy.ID), game, cat.status.group_ID))
            ceremony_accessory = True
            gain_accessories(cat)
            game.clan.deputy = None
    # OTHER CEREMONIES ---------------------------------------
    # Protection check, to ensure "None" cats won't cause a crash.
    if cat:
        cat_dead = cat.dead
    else:
        cat_dead = True
    if not cat_dead:
        if cat.status.rank == CatRank.DEPUTY and game.clan.deputy is None and cat.status.alive_in_player_clan:
            game.clan.deputy = cat
        # retiring to elder den
        if cat.status.rank == CatRank.MEDICINE_CAT and game.clan.medicine_cat is None:
            _ww_restore_primary_medic(cat, game)
        # There is some variation in the age.
        if _ww_extended_ceremonies.retirement_due(cat, random):
            if cat.status.rank == CatRank.DEPUTY and game.clan.deputy is cat:
                game.clan.deputy = None
            ceremony(cat, CatRank.ELDER)
        # apprentice a kitten to either med or warrior
        if cat.moons >= cat_class.age_moons[CatAge.ADOLESCENT][0]:
            if cat.status.rank == CatRank.KITTEN:
                from scripts.conditions import amount_clanmembers_covered
                from wilder_worlds_core.litter_news import clan_members
                from wilder_worlds_core.hearing_jurisdiction import current_group
                group = current_group(cat, game.clan)
                local_cats = clan_members(Cat.all_cats, group)
                med_cat_list = [med for med in local_cats if med.status.rank.is_any_medicine_rank()]
                has_elder_med = [c for c in med_cat_list if c.age == 'senior' and c.status.rank == CatRank.MEDICINE_CAT]
                very_old_med = [c for c in med_cat_list if c.moons >= 280 and c.status.rank == CatRank.MEDICINE_CAT]
                has_med = amount_clanmembers_covered(local_cats, get_amount_cat_for_one_medic(game.clan), _ww_residence_bound=True) >= len(local_cats)
                has_med_app = any((cat.status.rank == CatRank.MEDICINE_APPRENTICE for cat in med_cat_list))
                chance = constants.CONFIG['roles']['base_medicine_app_chance']
                if has_elder_med == med_cat_list:
                    if has_med:
                        chance = int(chance / 2.22)
                    else:
                        chance = int(chance / 13.67)
                elif very_old_med == med_cat_list:
                    if has_med:
                        chance = int(chance / 3)
                    else:
                        chance = int(chance / 14)
                elif not has_med:
                    chance = int(chance / 7.125)
                elif has_med:
                    chance = int(chance * 2.22)
                if cat.personality.trait in ['careful', 'compassionate', 'loving', 'wise', 'faithful']:
                    chance = int(chance / 1.3)
                if cat.is_disabled():
                    chance = int(chance / 2)
                chance += cat.intelligence * -1
                if chance <= 0:
                    chance = 1
                if (switch_get_value(Switch.request_apprentice) and game.clan.your_cat.status.rank == CatRank.MEDICINE_CAT) and cat.status.group_ID == game.clan.your_cat.status.group_ID:
                    chance = 1
                ceremony_accessory = True
                if _ww_specialist_permitted(cat, CatRank.MEDICINE_APPRENTICE, game) and (not has_med_app and (not int(random.random() * chance))):
                    ceremony(cat, CatRank.MEDICINE_APPRENTICE)
                    ceremony_accessory = True
                    gain_accessories(cat)
                else:
                    mediator_list = [mentor for mentor in local_cats if mentor.status.rank == CatRank.MEDIATOR]
                    has_mediator_apprentice = False
                    for c in mediator_list:
                        if c.apprentice:
                            has_mediator_apprentice = True
                            break
                    chance = constants.CONFIG['roles']['mediator_app_chance']
                    if cat.personality.trait in ['charismatic', 'loving', 'responsible', 'wise', 'thoughtful']:
                        chance = int(chance / 1.5)
                    if cat.is_disabled():
                        chance = int(chance / 2)
                    chance += cat.empathy * -1
                    if chance <= 0:
                        chance = 1
                    if (switch_get_value(Switch.request_apprentice) and game.clan.your_cat.status.rank == CatRank.MEDIATOR) and cat.status.group_ID == game.clan.your_cat.status.group_ID:
                        chance = 1
                    if _ww_specialist_permitted(cat, CatRank.MEDIATOR_APPRENTICE, game) and (mediator_list and (not has_mediator_apprentice) and (not int(random.random() * chance))):
                        ceremony(cat, CatRank.MEDIATOR_APPRENTICE)
                        ceremony_accessory = True
                        gain_accessories(cat)
                    else:
                        ceremony(cat, CatRank.APPRENTICE)
                        ceremony_accessory = True
                        gain_accessories(cat)
        if cat.status.rank.is_any_apprentice_rank():
            _ready = _ww_graduation.ready(cat, get_clan_setting('12_moon_graduation'), constants.CONFIG['graduation']['min_graduating_age']) and _ww_specialist_graduation(cat, Cat, game)
            if _ready:
                if get_clan_setting('12_moon_graduation'):
                    preparedness = 'prepared'
                elif cat.moons == constants.CONFIG['graduation']['min_graduating_age']:
                    preparedness = 'early'
                elif cat.experience_level in ['untrained', 'trainee']:
                    preparedness = 'unprepared'
                else:
                    preparedness = 'prepared'
                if cat.status.rank == CatRank.APPRENTICE:
                    from integration.clean_bootstrap import can_promote
                    if not can_promote(cat, CatRank.WARRIOR, game):
                        return
                    ceremony(cat, CatRank.WARRIOR, preparedness)
                    ceremony_accessory = True
                    gain_accessories(cat)
                elif cat.status.rank == CatRank.MEDICINE_APPRENTICE:
                    ceremony(cat, CatRank.MEDICINE_CAT, preparedness)
                    ceremony_accessory = True
                    gain_accessories(cat)
                elif cat.status.rank == CatRank.MEDIATOR_APPRENTICE:
                    ceremony(cat, CatRank.MEDIATOR, preparedness)
                    ceremony_accessory = True
                    gain_accessories(cat)
                elif cat.status.rank == CatRank.QUEENS_APPRENTICE:
                    ceremony(cat, CatRank.QUEEN, preparedness)
                    ceremony_accessory = True
                    gain_accessories(cat)

def _is_suitable_medcat_app(cat) -> bool:
    """
    Determines whether this cat will become a medicine cat
    :param cat: A kitten preparing for apprenticeship ceremony
    :return: True if the kitten should be a medcat, False otherwise
    """
    if not _ww_specialist_permitted(cat, CatRank.MEDICINE_APPRENTICE, game):
        return False
    chance = constants.CONFIG['roles']['base_medicine_app_chance']
    logger.info('Medcat app %s starting chance: %d', str(cat.name), chance)
    med_cat_list = [i for i in Cat.all_cats_list if i.status.rank.is_any_medicine_rank() and i.status.alive_in_player_clan]
    num_medcats = len(med_cat_list)
    num_med_apps = len([cat.status.rank == CatRank.MEDICINE_APPRENTICE for cat in med_cat_list])
    logger.debug('Current number of medcats: %d', num_medcats - num_med_apps)
    logger.debug('Current number of medcat apps: %d', num_med_apps)
    enough_working_meds = medicine_cats_can_cover_clan(Cat.all_cats.values(), amount_per_med=get_amount_cat_for_one_medic(game.clan))
    if floor(num_med_apps / max(1, len(med_cat_list) - num_med_apps)) > constants.CONFIG['roles']['medicine cat apprentice']['max_medcats_to_apps']:
        if enough_working_meds:
            logger.info('Too many apprentices for medcat population. Aborting.')
            return False
        logger.debug('Too many apprentices for medcat population, but not enough medicine cats for Clan! Continuing.')
    # check if the medicine cat is an elder
    senior_meds = [c for c in med_cat_list if c.age == 'senior' and c.status.rank == CatRank.MEDICINE_CAT]
    ancient_meds = [c for c in senior_meds if c.moons >= constants.CONFIG['roles']['medicine cat apprentice']['threshold_moons_ancient']]
    senior_med_ratio = len(senior_meds) / num_medcats if num_medcats != 0 else 0
    ancient_med_ratio = len(ancient_meds) / num_medcats if num_medcats != 0 else 0
    if ancient_med_ratio > constants.CONFIG['roles']['medicine cat apprentice']['threshold_percentage_ancient'] / 100:
        # These chances apply if enough medicine cats are very old.
        if enough_working_meds:
            chance = chance / 3
        else:
            logger.info('Not enough healthy medicine cats')
            chance = chance / 14
        logger.info('Ancient medicine cats, chance updated to %d', round(chance))
    elif senior_med_ratio > constants.CONFIG['roles']['medicine cat apprentice']['threshold_percentage_seniors'] / 100:
        # These chances apply if enough medicine cats are elders.
        if enough_working_meds:
            chance = chance / 2.22
        else:
            logger.info('Not enough healthy medicine cats')
            chance = chance / 14
        logger.info('Senior medicine cats, chance updated to %d', round(chance))
    # These chances will only be reached if the
    # Clan has at least one non-elder medicine cat.
    elif not enough_working_meds:
        chance = chance / 7.125
        logger.info('Not enough healthy medicine cats, chance updated to %d', chance)
    else:
        chance = chance * 2.22
        logger.info('Enough healthy young medicine cats, chance updated to %d', chance)
    if cat.personality.trait in ['careful', 'compassionate', 'loving', 'wise', 'faithful']:
        chance = chance / 1.3
        logger.info('Suitable trait, chance updated to %d', round(chance))
    elif cat.personality.trait in ['adventurous', 'arrogant', 'bold', 'bloodthirsty', 'cold', 'fierce', 'rebellious', 'troublesome', 'sneaky', 'vengeful']:
        chance = chance * 2
        logger.info('Unsuitable trait, chance updated to %d', round(chance))
    beneficial_skills = [SkillPath.OMEN, SkillPath.PROPHET, SkillPath.HEALER, SkillPath.STAR, SkillPath.DREAM, SkillPath.CLAIRVOYANT, SkillPath.GHOST, SkillPath.CAMP]
    if cat.skills.faith_skill and cat.skills.faith_skill.path in beneficial_skills:
        chance = chance / 2
    if cat.skills.primary and cat.skills.primary.path in beneficial_skills:
        chance = chance / 2
        logger.info('beneficial primary skill, chance updated to %d', round(chance))
    if cat.skills.secondary and cat.skills.secondary.path in beneficial_skills:
        chance = chance / 4
        logger.info('beneficial secondary skill, chance updated to %d', round(chance))
    if cat.is_disabled():
        chance = chance / 2
    if num_med_apps == 0:
        # if there are no apprentices at all, make it slightly easier to get one
        logger.info('No apprentices at all')
        chance = chance / 1.8
        logger.info('No medcat apprentices at all, chance updated to %d', chance)
    if num_med_apps > 1:
        # if there's already at least one medcat app, make it harder to get another
        chance = chance * (1 + 0.2 * (num_med_apps - 1))
        logger.info('%d medcat apps, chance updated to %d', num_med_apps, chance)
    chance = max(1, int(chance))
    success = not int(random.random() * chance)
    logger.info('%s final chance: %d | SUCCESS: %s', cat.name, chance, success)
    return success

def load_ceremonies():
    """
    TODO: DOCS
    """
    global CEREMONY_TXT, ceremony_id_by_tag, ceremony_lang
    if ceremony_lang == i18n.config.get('locale'):
        return
    CEREMONY_TXT = load_lang_resource('events/ceremonies/ceremony-master.json')
    from wilder_worlds_core.ceremony_mentors import apprentice_templates
    CEREMONY_TXT = apprentice_templates(CEREMONY_TXT)
    from wilder_worlds_core import ceremony_contexts as _ww_ceremony_contexts
    CEREMONY_TXT = _ww_ceremony_contexts.correct(CEREMONY_TXT)
    ceremony_id_by_tag = {}
    # Sorting.
    for ID in CEREMONY_TXT:
        for tag in CEREMONY_TXT[ID][0]:
            if tag in ceremony_id_by_tag:
                ceremony_id_by_tag[tag].add(ID)
            else:
                ceremony_id_by_tag[tag] = {ID}
    ceremony_lang = i18n.config.get('locale')

def ceremony(cat, promoted_to, preparedness='prepared'):
    """
    promote cats and add to events list
    """
    _ww_ceremony_event = None
    '\n    promote cats and add to events list\n    '
    from integration.clean_bootstrap import can_promote
    if not can_promote(cat, promoted_to, game):
        return False
    # ceremony = []
    _ment = Cat.fetch_cat(cat.mentor) if cat.mentor else None  # Grab current mentor, if they have one, before it's removed. 
    old_name = str(cat.name)
    residence = _ww_ceremony_contexts.residence(cat, game, Cat)
    speaker = residence[1] if residence is not None else game.clan.leader
    _ww_before_memorial_rank = cat.status.rank
    _ww_vigil_previous_rank = cat.status.rank
    cat.rank_change(promoted_to)
    _ww_ceremony_memorial.after_rank(cat, _ww_before_memorial_rank, promoted_to, game, Cat)
    cat.rank_change_traits_skill(_ment)
    from wilder_worlds_core.ceremony_plans import promote
    planned_honor = promote(cat, Cat, game, speaker)
    # LG Request Apprentice switch
    mentor_dict = {CatRank.MEDICINE_APPRENTICE: [CatRank.MEDICINE_CAT], CatRank.APPRENTICE: [CatRank.WARRIOR, CatRank.DEPUTY, CatRank.LEADER, CatRank.ELDER], CatRank.MEDIATOR_APPRENTICE: [CatRank.MEDIATOR], CatRank.QUEENS_APPRENTICE: [CatRank.QUEEN]}
    if switch_get_value(Switch.request_apprentice) and cat.status.group_ID == game.clan.your_cat.status.group_ID:
        if game.clan.your_cat.status.rank in mentor_dict.get(promoted_to, []):
            switch_set_value(Switch.request_apprentice, False)
    # ---
    involved_cats = [cat.ID]  # Clearly, the cat the ceremony is about is involved.
    # Time to gather ceremonies. First, lets gather all the ceremony ID's.
    # ensure the right ceremonies are loaded for the given language
    load_ceremonies()
    possible_ceremonies = set()
    dead_mentor = None
    mentor = None
    previous_alive_mentor = None
    dead_parents = []
    living_parents = []
    mentor_type = {CatRank.MEDICINE_CAT: [CatRank.MEDICINE_CAT], CatRank.WARRIOR: [CatRank.WARRIOR, CatRank.DEPUTY, CatRank.LEADER, CatRank.ELDER], CatRank.MEDIATOR: [CatRank.MEDIATOR], CatRank.QUEEN: [CatRank.QUEEN]}
    try:
        # Get all the ceremonies for the role ----------------------------------------
        possible_ceremonies.update(ceremony_id_by_tag[promoted_to])
        # Get ones for prepared status ----------------------------------------------
        if promoted_to in (CatRank.WARRIOR, CatRank.MEDICINE_CAT, CatRank.MEDIATOR, CatRank.QUEEN):
            possible_ceremonies = possible_ceremonies.intersection(ceremony_id_by_tag[preparedness])
        # Gather ones for mentor. -----------------------------------------------------
        tags = []
        # CURRENT MENTOR TAG CHECK
        mentor = Cat.fetch_cat(cat.mentor) if cat.mentor else None
        if mentor:
            tags.extend(_ww_ceremony_mentor_tags(mentor, cat, Cat, game))
            if mentor.status.is_leader:
                tags.append('yes_leader_mentor')
            else:
                tags.append('yes_mentor')
        else:
            tags.append('no_mentor')
        for c in reversed(cat.former_mentor):
            if Cat.fetch_cat(c) and Cat.fetch_cat(c).dead:
                tags.append('dead_mentor')
                dead_mentor = Cat.fetch_cat(c)
                break
        # Unlike dead mentors, living mentors must be VALID
        # they must have the correct status for the role the cat
        # is being promoted too.
        valid_living_former_mentors = _ww_former_ceremony_mentors(cat, Cat, game, mentor_type.get(promoted_to))
        # ALL FORMER MENTOR TAG CHECKS
        if valid_living_former_mentors:
            #  Living Former mentors. Grab the latest living valid mentor.
            previous_alive_mentor = Cat.fetch_cat(valid_living_former_mentors[-1])
            if previous_alive_mentor.status.is_leader:
                tags.append('alive_leader_mentor')
            else:
                tags.append('alive_mentor')
        else:
            # This tag means the cat has no living, valid mentors.
            tags.append('no_valid_previous_mentor')
        # Now we add the mentor stuff:
        temp = possible_ceremonies.intersection(ceremony_id_by_tag['general_mentor'])
        for t in tags:
            temp.update(possible_ceremonies.intersection(ceremony_id_by_tag[t]))
        possible_ceremonies = temp
        # Gather for parents ---------------------------------------------------------
        # For the purposes of ceremonies, living parents
        # who are also the leader are not counted.
        living_parents, dead_parents = _ww_ceremony_family.parents(cat, Cat, game)
        tags = []
        if len(dead_parents) >= 1:
            tags.append('dead1_parents')
        if len(dead_parents) >= 2:
            tags.append('dead1_parents')
            tags.append('dead2_parents')
        if len(living_parents) >= 1:
            tags.append('alive1_parents')
        if len(living_parents) >= 2:
            tags.append('alive2_parents')
        temp = possible_ceremonies.intersection(ceremony_id_by_tag['general_parents'])
        for t in tags:
            temp.update(possible_ceremonies.intersection(ceremony_id_by_tag[t]))
        possible_ceremonies = temp
        # Gather for leader ---------------------------------------------------------
        tags = []
        if speaker and (residence is not None or (speaker.status.alive_in_player_clan and (not speaker.status.is_shunned()))):
            tags.append('yes_leader')
        else:
            tags.append('no_leader')
        temp = possible_ceremonies.intersection(ceremony_id_by_tag['general_leader'])
        for t in tags:
            temp.update(possible_ceremonies.intersection(ceremony_id_by_tag[t]))
        possible_ceremonies = temp
        # Gather for backstories.json ----------------------------------------------------
        tags = []
        if cat.backstory in BACKSTORIES['backstory_categories']['abandoned_backstories']:
            tags.append('abandoned')
        elif cat.backstory == 'clanborn':
            tags.append('clanborn')
        temp = possible_ceremonies.intersection(ceremony_id_by_tag['general_backstory'])
        for t in tags:
            temp.update(possible_ceremonies.intersection(ceremony_id_by_tag[t]))
        possible_ceremonies = temp
        # Gather for traits --------------------------------------------------------------
        temp = possible_ceremonies.intersection(ceremony_id_by_tag['all_traits'])
        if cat.personality.trait in ceremony_id_by_tag:
            temp.update(possible_ceremonies.intersection(ceremony_id_by_tag[cat.personality.trait]))
        possible_ceremonies = temp
    except Exception as ex:
        traceback.print_exception(type(ex), ex, ex.__traceback__)
        print('Issue gathering ceremony text.', str(cat.name), promoted_to)
    possible_ceremonies = _ww_ceremony_contexts.eligible(possible_ceremonies, CEREMONY_TXT, cat, mentor, previous_alive_mentor, speaker, Cat, game)
    possible_ceremonies = _ww_ceremony_family.eligible(possible_ceremonies, CEREMONY_TXT, dead_mentor, dead_parents)
    # getting the random honor if it's needed
    random_honor = None
    if promoted_to in (CatRank.WARRIOR, CatRank.MEDIATOR, CatRank.MEDICINE_CAT, CatRank.QUEEN):
        traits = load_lang_resource('events/ceremonies/ceremony_traits.json')
        try:
            random_honor = random.choice(traits[cat.personality.trait])
        except KeyError:
            random_honor = i18n.t('defaults.ceremony_honor')
    if cat.status.rank in (CatRank.WARRIOR, CatRank.MEDICINE_CAT, CatRank.MEDIATOR, CatRank.QUEEN):
        random_honor = planned_honor or random_honor
        cat.history.add_app_ceremony(random_honor)
    # lifegen filtering for shunned/forgiven
    # it's easier to do here lol
    new_ceremonies = []
    for ceremony in possible_ceremonies:
        new_ceremonies.append(ceremony)
    if promoted_to in [CatRank.APPRENTICE, CatRank.MEDICINE_APPRENTICE, CatRank.MEDIATOR_APPRENTICE, CatRank.QUEENS_APPRENTICE]:
        try:
            _ww_ceremony_id = random.choice(list(new_ceremonies))
            ceremony_tags, ceremony_text = CEREMONY_TXT[_ww_ceremony_id]
        except IndexError:
            print('WARNING: A ceremony could not be chosen for', cat.name)
            return
    else:
        _ww_ceremony_id = random.choice(list(possible_ceremonies))
        # -------------------
        # This is a bit strange, but it works. If there is
        # only one parent involved, but more than one living
        ceremony_tags, ceremony_text = CEREMONY_TXT[_ww_ceremony_id]
    # or dead parent, the adjust text function will pick
    # a random parent. However, we need to know the
    # parent to include in the involved cats. Therefore,
    # text adjust also returns the random parents it picked,
    # which will be added to the involved cats if needed.
    ceremony_text = _ww_ceremony_contexts.text(_ww_ceremony_id, CEREMONY_TXT, cat, speaker)
    dead_parents = _ww_ceremony_family.selected_parents(_ww_ceremony_id, CEREMONY_TXT, dead_parents)
    _ww_family_template = ceremony_text
    ceremony_text, eldest_healer, named_by_eldest = _ww_bind_eldest_healer(ceremony_text, cat, Cat, game, mentor=previous_alive_mentor)
    ceremony_text, involved_living_parent, involved_dead_parent = ceremony_text_adjust(Cat, ceremony_text, cat, dead_mentor=dead_mentor, random_honor=random_honor, old_name=old_name, mentor=mentor, previous_alive_mentor=previous_alive_mentor, living_parents=living_parents, dead_parents=dead_parents, residence=residence)
    if planned_honor and planned_honor not in ceremony_text.lower():
        ceremony_text += f' “{cat.name}, today we honor your {planned_honor}.”'
    involved_cats.extend(_ww_ceremony_family.participants(ceremony_tags, _ww_family_template, living_parents, dead_parents, involved_living_parent, involved_dead_parent))
    _ww_family_namer = _ww_ceremony_family.namegiver(_ww_ceremony_id, CEREMONY_TXT, dead_mentor, dead_parents, involved_dead_parent)
    if _ww_family_namer is not None:
        eldest_healer, named_by_eldest = (_ww_family_namer, True)
    if eldest_healer is not None:
        ceremony_text = ceremony_text.replace(_ww_healer_speaker, _ww_healer_escape(str(eldest_healer.name)))
        involved_cats.append(eldest_healer.ID)
    if cat is not game.clan.your_cat:
        _ww_remember_healer(cat, eldest_healer, ceremony_text=ceremony_text, naming=named_by_eldest, moon=game.clan.age)
    # Gather additional involved cats
    for tag in ceremony_tags:
        if tag == 'yes_leader':
            involved_cats.append(speaker.ID)
        elif tag in ['yes_mentor', 'yes_leader_mentor', 'yes_present_mentor', 'yes_present_mentor_audience']:
            involved_cats.append(cat.mentor)
        elif tag == 'dead_mentor':
            involved_cats.append(dead_mentor.ID)
        elif tag in ['alive_mentor', 'alive_leader_mentor']:
            involved_cats.append(previous_alive_mentor.ID)
    involved_cats = list(set(involved_cats))
    # remove duplicates
    _ww_warrior_vigils.promoted(cat, _ww_vigil_previous_rank, promoted_to, game)
    if cat.ID != game.clan.your_cat.ID and game.clan.your_cat.ID != cat.mentor:
        _ww_ceremony_event = _ww_warrior_vigils.published(_ww_ceremony_memorial.annotate(Single_Event(ceremony_text, 'ceremony', involved_cats), cat, game, Cat), cat, game)
        game.cur_events_list.append(_ww_ceremony_event)
    _ww_ceremony_news.record(cat, _ww_vigil_previous_rank, old_name, _ww_ceremony_id, CEREMONY_TXT, Cat, game, event=_ww_ceremony_event, participants=(speaker, eldest_healer), observers=(mentor, previous_alive_mentor))

# game.ceremony_events_list.append(f'{cat.name}{ceremony_text}')
def gain_accessories(cat):
    """
    accessories
    """
    global ceremony_accessory
    if not cat:
        return
    if not cat.status.alive_in_player_clan:
        return
    if get_clan_setting('all accessories'):
        return
    acc_chances = constants.CONFIG['accessory_generation']
    chance = acc_chances['base_acc_chance']
    if cat.status.rank.is_any_medicine_rank():
        chance += acc_chances['med_modifier']
    if cat.age in [CatAge.KITTEN, CatAge.ADOLESCENT]:
        chance += acc_chances['baby_modifier']
    elif cat.age in [CatAge.SENIOR_ADULT, CatAge.SENIOR]:
        chance += acc_chances['elder_modifier']
    if cat.personality.trait in ['adventurous', 'childish', 'confident', 'daring', 'playful', 'attention-seeker', 'sweet', 'troublesome', 'impulsive', 'inquisitive', 'strange', 'shameless']:
        chance += acc_chances['happy_trait_modifier']
    elif cat.personality.trait in ['cold', 'strict', 'bossy', 'bullying', 'insecure', 'nervous']:
        chance += acc_chances['grumpy_trait_modifier']
    # check if cat already has acc
    # if cat.pelt.accessory:
    #     ceremony_accessory = False
    #     return
    # old ^^
    # check if cat already has max acc
    # chance to gain acc
    if cat.pelt.accessory and len(cat.pelt.accessory) >= 1:
        chance += acc_chances['multiple_acc_modifier']
    if ceremony_accessory:
        chance += acc_chances['ceremony_modifier']
    # increase chance of acc if the cat had a ceremony
    if chance <= 0:
        chance = 1
    if not int(random.random() * chance):
        sub_type = ['accessory']
        if ceremony_accessory:
            sub_type.append('ceremony')
        create_short_event(event_type='misc', main_cat=cat, sub_type=sub_type)
    ceremony_accessory = False
    return

# This gives outsiders exp. There may be a better spot for it to go,
# but I put it here to keep the exp functions together
def handle_outside_EX(cat):
    if cat.status.is_outsider or cat.status.is_other_clancat:
        if cat.not_working() and int(random.random() * 3):
            return
        if cat.age == CatAge.KITTEN:
            return
        if cat.age == CatAge.ADOLESCENT:
            ran = constants.CONFIG['outside_ex']['base_adolescent_timeskip_ex']
        elif cat.age == CatAge.SENIOR:
            ran = constants.CONFIG['outside_ex']['base_senior_timeskip_ex']
        else:
            ran = constants.CONFIG['outside_ex']['base_adult_timeskip_ex']
        role_modifier = 1
        if cat.status.social == CatSocial.KITTYPET:
            # Kittypets will gain exp at 2/3 the rate of loners or exiled cats, as this assumes they are
            # kept indoors at least part of the time and can't hunt/fight as much
            role_modifier = 0.6
        exp = random.choice(list(range(ran[0][0], ran[0][1] + 1)) + list(range(ran[1][0], ran[1][1] + 1)))
        if game.clan.game_mode == 'classic':
            exp += random.randint(0, 3)
        cat.experience += max(exp * role_modifier, 1)

def handle_apprentice_EX(cat):
    """
    TODO: DOCS
    """
    if cat.status.rank.is_any_apprentice_rank() and (not cat.status.is_shunned()):
        if cat.not_working() and int(random.random() * 3):
            return
        if cat.experience > cat.experience_levels_range['trainee'][1]:
            return
        if cat.status.rank == CatRank.MEDICINE_APPRENTICE:
            ran = constants.CONFIG['graduation']['base_med_app_timeskip_ex']
        else:
            ran = constants.CONFIG['graduation']['base_app_timeskip_ex']
        mentor_modifier = 1
        if not cat.mentor or Cat.fetch_cat(cat.mentor).not_working():
            # Sick mentor debuff
            mentor_modifier = 0.7
            mentor_skill_modifier = 0
        exp = random.choice(list(range(ran[0][0], ran[0][1] + 1)) + list(range(ran[1][0], ran[1][1] + 1)))
        cat.experience += max(exp * mentor_modifier, 1)

def invite_new_cats(cat):
    """
    new cats
    """
    global new_cat_invited
    if game.clan is None:
        return
    if constants.CONFIG['event_generation']['debug_type_override'] == 'new_cat':
        create_short_event(event_type='new_cat', main_cat=cat)
        return
    chance = 200
    from wilder_worlds_core.clan_statistics import newcomer_chance, resident_roster
    if new_cat_invited or cat.age.is_baby():
        return
    roster = resident_roster(Cat, game.clan, cat)
    if not roster:
        return
    alive_cats = [resident for resident in roster if resident.status.rank != CatRank.LEADER]
    clan_size = len(alive_cats)
    base_chance = 700
    if clan_size < 10:
        base_chance = 200
    elif clan_size < 30:
        base_chance = 300
    from wilder_worlds_core.resident_den_outsiders import reputation as local_reputation
    reputation = local_reputation(game.clan, str(cat.status.group_ID))
    # hostile
    if 0 <= reputation <= 30:
        if clan_size < 10:
            chance = base_chance
        else:
            rep_adjust = int(reputation / 2)
            if rep_adjust == 0:
                rep_adjust = 1
            chance = base_chance + int(300 / rep_adjust)
    # neutral
    elif 31 <= reputation <= 70:
        if clan_size < 10:
            chance = base_chance - reputation
        else:
            chance = base_chance
    # welcoming
    elif 71 <= reputation <= 100:
        chance = base_chance - reputation
    chance = newcomer_chance(max(chance, 1), roster, game.clan)
    if not int(random.random() * chance) and (not cat.age.is_baby()) and (not new_cat_invited):
        new_cat_invited = True
        create_short_event(event_type='new_cat', main_cat=cat)

def other_interactions(cat):
    """
    TODO: DOCS
    """
    if constants.CONFIG['event_generation']['debug_type_override'] == 'misc':
        create_short_event(event_type='misc', main_cat=cat)
        return
    hit = int(random.random() * 30)
    if hit:
        return
    create_short_event(event_type='misc', main_cat=cat)

def handle_injuries_or_general_death(cat):
    """
    decide if cat dies
    """
    if _ww_extended_mortality.enforce_cap(cat, game, Single_Event):
        return True
    if constants.CONFIG['event_generation']['debug_type_override'] == 'death':
        create_short_event(event_type='birth_death', main_cat=cat)
        return
    elif constants.CONFIG['event_generation']['debug_type_override'] == 'injury':
        Condition_Events.handle_injuries(cat)
        return
    # chance to kill leader: 1/50 by default
    if not int(random.random() * game.get_config_value('death_related', 'leader_death_chance')) and cat.status.is_leader and (not cat.not_working()):
        create_short_event(event_type='birth_death', main_cat=cat)
        return True
    # chance to die of old age
    age_start = constants.CONFIG['death_related']['old_age_death_start']
    death_curve_setting = constants.CONFIG['death_related']['old_age_death_curve']
    death_curve_value = 0.001 * death_curve_setting
    # made old_age_death_chance into a separate value to make testing with print statements easier
    old_age_death_chance = _ww_extended_mortality.monthly_old_age_probability(cat.moons)
    if old_age_death_chance > 0 and random.random() <= old_age_death_chance:
        create_short_event(event_type='birth_death', main_cat=cat, sub_type=['old_age'])
        return True
    # max age has been indicated to be 300, so if a cat reaches that age, they die of old age
    elif cat.moons >= 480:
        create_short_event(event_type='birth_death', main_cat=cat, sub_type=['old_age'])
        return True
    # disaster death chance
    if get_clan_setting('disasters'):
        if not random.getrandbits(10):  # 1/1010
            create_short_event(event_type='birth_death', main_cat=cat, sub_type=['mass_death'])
            return True
    chance_death = game.get_config_value('death_related', f'{game.clan.game_mode}_death_chance')
    if cat.status.rank.is_baby():
        num_queens = 0
        for c in game.clan.clan_cats:
            c_ob = Cat.all_cats.get(c)
            if c_ob and c_ob.status.alive_in_player_clan:
                if c_ob.status.rank.is_any_queen_rank():
                    num_queens += 1
        chance_death += num_queens * 5
    # final death chance and then, if not triggered, head to injuries
    if not int(random.random() * game.get_config_value('death_related', f'{game.clan.game_mode}_death_chance')) and (not cat.not_working()):  # 1/400
        create_short_event(event_type='birth_death', main_cat=cat)
        return True
    else:
        triggered_death = Condition_Events.handle_injuries(cat)
        return triggered_death

def handle_murder(cat):
    """Handles murder"""
    if _ww_aid_away(cat):
        return None
    'Handles murder'
    from expansions.beneath_silverpelt.event_presence import native_pool as _ww_murder_pool
    _ww_murder_present = {str(c.ID) for c in _ww_murder_pool(Cat.all_cats_list, cat)}
    relationships = [relation for relation in list((r for r in cat.relationships.values() if not _ww_aid_away(Cat.fetch_cat(r.cat_to)))) if str(relation.cat_to) in _ww_murder_present]
    targets = []
    if cat.age.is_baby():
        return
    if cat.ID == game.clan.your_cat.ID:
        return
    # if this cat is unstable and aggressive, we lower the random murder chance
    random_murder_chance = int(constants.CONFIG['death_related']['base_random_murder_chance'])
    random_murder_chance -= 0.5 * (cat.personality.aggression + (16 - cat.personality.stability))
    # Check to see if random murder is triggered.
    # If so, we allow targets to be anyone they have even the smallest amount of negativity for
    if random.getrandbits(max(1, int(random_murder_chance))) == 1:
        targets = [i for i in relationships if i.total_relationship_value < 0 and Cat.fetch_cat(i.cat_to).status.alive_in_player_clan]
        if not targets:
            return
        chosen_target = random.choice(targets)
        create_short_event(event_type='birth_death', main_cat=Cat.fetch_cat(chosen_target.cat_to), random_cat=cat, sub_type=['murder'])
        return
    # will this cat actually murder? this takes into account stability and lawfulness
    murder_capable = 7
    if cat.personality.stability < 6:
        murder_capable -= 3
    if cat.personality.lawfulness < 6:
        murder_capable -= 2
    if cat.personality.aggression > 10:
        murder_capable -= 1
    elif cat.personality.aggression > 12:
        murder_capable -= 3
    murder_capable = max(1, murder_capable)
    if random.getrandbits(murder_capable) != 1:
        return
    # If random murder is not triggered, targets can only be those they have some mid/extreme neg for
    negative_relation = [i for i in relationships if (i.has_mid_negative or i.has_extreme_negative) and Cat.fetch_cat(i.cat_to).status.alive_in_player_clan]
    targets.extend(negative_relation)
    # sort by total relationship, this way we know who has the worst relationship
    targets.sort(key=lambda x: x.total_relationship_value)
    # if we have some, then we need to decide if this cat will kill
    if targets:
        # chosen target is the cat with the worst relationship
        chosen_target = targets[0]
        kill_chance = constants.CONFIG['death_related']['base_murder_kill_chance']
        extreme_neg = len([l for l in chosen_target.get_reltype_tiers() if l.is_extreme_neg])
        mid_neg = len([t for t in chosen_target.get_reltype_tiers() if t.is_mid_neg])
        relation_modifier = extreme_neg * 15 + mid_neg * 5
        kill_chance -= relation_modifier
        if len(chosen_target.log) > 0 and '(high negative effect)' in chosen_target.log[-1]:
            kill_chance -= 15
        if len(chosen_target.log) > 0 and '(medium negative effect)' in chosen_target.log[-1]:
            kill_chance -= 10
        # little easter egg just for fun
        if cat.personality.trait in ('ambitious', 'arrogant', 'rebellious') and (Cat.fetch_cat(chosen_target.cat_to).status.is_leader or Cat.fetch_cat(chosen_target.cat_to).status.rank == CatRank.DEPUTY):
            kill_chance -= 10
            if cat.status.rank == CatRank.DEPUTY:
                kill_chance -= 15
        kill_chance -= cat.personality.aggression
        kill_chance -= 16 - cat.personality.stability
        kill_chance -= 16 - cat.personality.lawfulness
        kill_chance = max(1, int(kill_chance))
        if not int(random.random() * kill_chance):
            print(cat.name, 'TARGET CHOSEN', Cat.fetch_cat(chosen_target.cat_to).name)
            print('KILL KILL KILL')
            create_short_event(event_type='birth_death', main_cat=Cat.fetch_cat(chosen_target.cat_to), random_cat=cat, sub_type=['murder'])
        elif kill_chance <= 15:
            create_short_event(event_type='misc', main_cat=cat, random_cat=Cat.fetch_cat(chosen_target.cat_to), sub_type=['failed_murder'])
        # will this cat actually murder? this takes into account stability and lawfulness
        murder_capable = 7
        if cat.personality.stability < 6:
            murder_capable -= 3
        if cat.personality.lawfulness < 6:
            murder_capable -= 2
        if cat.personality.aggression > 10:
            murder_capable -= 1
        elif cat.personality.aggression > 12:
            murder_capable -= 3
        murder_capable = max(1, murder_capable)
        if random.getrandbits(murder_capable) != 1:
            return
        # If random murder is not triggered, targets can only be those they have some dislike for
        # If random murder is not triggered, targets can only be those they have extreme negativity for
        negative_relation = [i for i in relationships if i.has_extreme_negative and Cat.fetch_cat(i.cat_to).status.alive_in_player_clan]
        targets.extend(negative_relation)
        # if we have some, then we need to decide if this cat will kill
        if targets:
            chosen_target = random.choice(targets)
            kill_chance = constants.CONFIG['death_related']['base_murder_kill_chance']
            extreme_neg = len([l for l in chosen_target.get_reltype_tiers() if l.is_extreme_neg])
            neg = len([l for l in chosen_target.get_reltype_tiers() if l.is_low_neg or l.is_mid_neg])
            relation_modifier = extreme_neg * 10 + neg * 5
            kill_chance -= relation_modifier
            if len(chosen_target.log) > 0 and '(high negative effect)' in chosen_target.log[-1]:
                kill_chance -= 50
            if len(chosen_target.log) > 0 and '(medium negative effect)' in chosen_target.log[-1]:
                kill_chance -= 20
            # little easter egg just for fun
            if cat.personality.trait == 'ambitious' and Cat.fetch_cat(chosen_target.cat_to).status.is_leader:
                kill_chance -= 10
            kill_chance = max(1, int(kill_chance))
            if not int(random.random() * kill_chance):
                print(cat.name, 'TARGET CHOSEN', Cat.fetch_cat(chosen_target.cat_to).name)
                print('KILL KILL KILL')
                create_short_event(event_type='birth_death', main_cat=Cat.fetch_cat(chosen_target.cat_to), random_cat=cat, sub_type=['murder'])

def handle_disaster(current_disaster, resource=[]):
    if not current_disaster:
        return
    current_moon = game.clan.disaster_moon
    if current_moon == 0:
        event_string = random.choice(current_disaster['trigger_events'])
        game.clan.disaster_moon += 1
    elif current_moon < current_disaster['duration']:
        possible_events = current_disaster['progress_events']['moon' + str(current_moon)]
        possible_events = [event for event in possible_events if not (not game.clan.leader and 'lead_name' in event) and (not (not game.clan.deputy and 'dep_name' in event)) and (not (not game.clan.medicine_cat and 'med_name' in event))]
        event_string = random.choice(possible_events)
        game.clan.disaster_moon += 1
        handle_disaster_impacts(current_disaster)
        if random.randint(1, 30) == 1 and (not game.clan.second_disaster) and current_disaster.get('secondary_disasters'):
            game.clan.second_disaster = random.choice(list(current_disaster['secondary_disasters'].keys()))
            secondary_event_string = random.choice(current_disaster['secondary_disasters'][game.clan.second_disaster]['trigger_events'])
            secondary_event_string = ongoing_event_text_adjust(Cat, secondary_event_string)
            game.cur_events_list.append(_ww_clan_notice(Single_Event(secondary_event_string, 'alert'), game, '1'))
            if game.clan.second_disaster == 'Wildfire':
                game.clan.second_disaster_moon = 1
                if _ww_fire.announce(game, game.cur_events_list[-1], slot='second_disaster'):
                    wildfire = resource.get('Wildfire') if isinstance(resource, dict) else None
                    if wildfire is not None:
                        handle_disaster_impacts(wildfire)
    else:
        event_string = random.choice(current_disaster['conclusion_events'])
        game.clan.disaster_moon = 0
        game.clan.disaster = ''
    event_string = ongoing_event_text_adjust(Cat, event_string)
    game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(event_string, 'alert'), game, '1'))
    if current_disaster.get('event') == 'Wildfire' and current_moon == 0:
        if _ww_fire.announce(game, game.cur_events_list[0]):
            handle_disaster_impacts(current_disaster)
    if game.clan.second_disaster and (not _ww_fire.just_started_secondary(game)):
        handle_second_disaster(resource=resource)

def handle_disaster_impacts(current_disaster):
    for i in range(random.randint(0, 2)):
        _ww_fire_targets = _ww_fire.target_ids(current_disaster, Cat, game)
        if not _ww_fire_targets:
            return
        cat = Cat.all_cats.get(random.choice(_ww_fire_targets))
        for j in range(20):
            if cat.status.is_outsider or cat.dead or cat.moons < 6:
                cat = Cat.all_cats.get(random.choice(_ww_fire_targets))
            else:
                break
        if cat.status.is_outsider or cat.dead or cat.moons < 6:
            return
        if current_disaster['collateral_damage']:
            if random.randint(1, 10) == 1:
                if random.randint(1, 5) == 1:
                    herbs = game.clan.herb_supply.entire_supply.copy()
                    for herb in herbs:
                        adjust_by = random.choices([-3, -2, -1], [1, 2, 3], k=1)
                        game.clan.herb_supply.entire_supply[herb] += adjust_by[0]
                        if game.clan.herb_supply.entire_supply[herb] <= 0:
                            game.clan.herb_supply.entire_supply.pop(herb)
                if random.randint(1, 5) == 1:
                    game.clan.freshkill_pile.total_amount = game.clan.freshkill_pile.total_amount * 0.7
            if random.randint(1, 10) != 1:
                if 'injuries' in current_disaster['collateral_damage']:
                    _ww_disaster_health.acquire_disaster(cat, random.choice(current_disaster['collateral_damage']['injuries']), current_disaster, Cat, game, Single_Event, illnesses=_ww_disaster_illnesses, injuries=_ww_disaster_injuries)
            elif 'deaths' in current_disaster['collateral_damage']:
                if not _ww_disaster_health.defer_heat_death(cat, current_disaster, Cat, game, Single_Event, illnesses=_ww_disaster_illnesses, injuries=_ww_disaster_injuries):
                    if cat.status.rank == CatRank.LEADER:
                        cat.history.add_death(death_text=current_disaster['collateral_damage']['deaths']['history_text']['lead_death'])
                    else:
                        cat.history.add_death(death_text=current_disaster['collateral_damage']['deaths']['history_text']['reg_death'])
                    cat.die()
                    death_text = random.choice(current_disaster['collateral_damage']['deaths']['death_text']).replace('m_c', str(cat.name)).replace('c_n', str(game.clan.displayname) + 'Clan')
                    game.cur_events_list.insert(0, Single_Event(death_text, 'birth_death', cat.ID))
        if current_disaster.get('event') == 'Wildfire':
            _ww_fire.mark(cat, game, group='1')

def handle_second_disaster(resource=None):
    disaster_text = resource
    if not resource:
        return
    current_disaster = disaster_text.get(game.clan.second_disaster)
    current_moon = game.clan.second_disaster_moon
    if current_disaster and current_moon > 0 and (current_moon < current_disaster['duration']):
        possible_events = current_disaster['progress_events']['moon' + str(current_moon)]
        possible_events = [event for event in possible_events if not (not game.clan.leader and 'lead_name' in event) and (not (not game.clan.deputy and 'dep_name' in event)) and (not (not game.clan.medicine_cat and 'med_name' in event))]
        event_string = random.choice(possible_events)
        event_string = ongoing_event_text_adjust(Cat, event_string)
        game.clan.second_disaster_moon += 1
        game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(event_string, 'alert'), game, '1'))
    elif current_disaster and current_moon == current_disaster['duration']:
        possible_events = current_disaster['conclusion_events']
        possible_events = [event for event in possible_events if not (not game.clan.leader and 'lead_name' in event) and (not (not game.clan.deputy and 'dep_name' in event)) and (not (not game.clan.medicine_cat and 'med_name' in event))]
        event_string = random.choice(possible_events)
        game.clan.second_disaster_moon = 0
        game.clan.second_disaster = ''
        event_string = ongoing_event_text_adjust(Cat, event_string)
        game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(event_string, 'alert'), game, '1'))

def handle_illnesses_or_illness_deaths(cat):
    """
    This function will handle:
        - expanded mode: getting a new illness (extra function in own class)
    Returns:
        - boolean if a death event occurred or not
    """
    # ---------------------------------------------------------------------------- #
    #                           decide if cat dies                                 #
    # ---------------------------------------------------------------------------- #
    # if triggered_death is True then the cat will die
    triggered_death = False
    triggered_death = Condition_Events.handle_illnesses(cat, game.clan.current_season)
    return triggered_death

def handle_outbreaks(cat):
    """Try to infect some cats."""
    # check if the cat is ill,
    # or if Clan has sufficient med cats
    if not cat.is_ill():
        return
    # check how many kitties are already ill
    already_sick = list(filter(lambda kitty: kitty.status.alive_in_player_clan and kitty.is_ill(), Cat.all_cats.values()))
    already_sick_count = len(already_sick)
    # round up the living kitties
    alive_cats = list(filter(lambda kitty: kitty.status.alive_in_player_clan and (not kitty.is_ill()), Cat.all_cats.values()))
    alive_count = len(alive_cats)
    # if large amount of the population is already sick, stop spreading
    if already_sick_count >= alive_count * 0.25:
        return
    meds = find_alive_cats_with_rank(Cat, [CatRank.MEDICINE_CAT, CatRank.MEDICINE_APPRENTICE], working=True, sort=True)
    for illness in cat.illnesses:
        # check if illness can infect other cats
        if cat.illnesses[illness]['infectiousness'] == 0:
            continue
        chance = cat.illnesses[illness]['infectiousness']
        chance += len(meds) * 7
        if illness == 'fleas':
            chance = _ww_flea_outbreak_rate(game, cat, chance)
            if not chance:
                continue
        if not int(random.random() * chance):  # 1/chance to infect
            # fleas are the only condition allowed to spread outside of cold seasons
            if game.clan.current_season not in ['Leaf-bare', 'Leaf-fall'] and illness != 'fleas':
                continue
            if _ww_clan_focus.for_cat(game, cat):
                stopping_chance = constants.CONFIG['focus']['rest_and_recover']['outbreak_prevention']
                if not int(random.random() * stopping_chance):
                    continue
            if illness == 'kittencough':
                # adjust alive cats list to only include kittens
                alive_cats = list(filter(lambda kitty: kitty.status.rank.is_baby() and kitty.status.alive_in_player_clan, Cat.all_cats.values()))
                alive_count = len(alive_cats)
            max_infected = int(alive_count / 2)  # 1/2 of alive cats
            # If there are less than two cat to infect,
            # you are allowed to infect all the cats
            if max_infected < 2:
                max_infected = alive_count
            # If, event with all the cats, there is less
            # than two cats to infect, cancel outbreak.
            if max_infected < 2:
                return
            if _ww_weekly_fleas(game, illness):
                max_infected = min(max_infected, 3)
            weights = []
            population = []
            for n in range(2, max_infected + 1):
                population.append(n)
                weight = 1 / (0.75 * n)  # Lower chance for more infected cats
                weights.append(weight)
            infected_count = random.choices(population, weights=weights)[0]  # the infected..
            infected_names = []
            involved_cats = []
            infected_cats = random.sample(alive_cats, infected_count)
            for sick_meowmeow in infected_cats:
                infected_names.append(str(sick_meowmeow.name))
                involved_cats.append(sick_meowmeow.ID)
                sick_meowmeow.get_ill(illness, event_triggered=True)  # SPREAD THE GERMS >:)
            # TODO: hardcoded text events, not good, need to consider how to convert
            #  should this be handled in condition_events.py?
            if illness == 'kittencough':
                event = i18n.t('hardcoded.kittencough_spread', kits=adjust_list_text(infected_names), count=len(infected_names))
            elif illness == 'fleas':
                event = i18n.t('hardcoded.flea_spread', cats=adjust_list_text(infected_names), count=len(infected_names))
            else:
                event = i18n.t('hardcoded.illness_spread', illness=str(illness).capitalize(), cats=adjust_list_text(infected_names), count=len(infected_names))
            game.cur_events_list.append(Single_Event(event, 'health', involved_cats))
            # game.health_events_list.append(event)
            break

def change_group_events(new_group_ID):
    """
    LG: Events for when the MC successfully switches groups.
    """
    event = 'You have joined a new group: ' + game.used_group_IDs[new_group_ID]
    game.cur_events_list.append(Single_Event(event, 'alert', [game.clan.your_cat.ID]))

def exile_or_forgive(cat):
    """
    LG: a shunned cat becoming exiled or forgiven
    """
    involved_cats = []
    involved_cats.append(cat.ID)
    if game.clan.your_cat.ID == cat.ID:
        fate = int(constants.CONFIG['lifegen']['shunned_cat']['exile_chance'][cat.age.replace(' ', '_')] * 1.75)
    else:
        fate = int(constants.CONFIG['lifegen']['shunned_cat']['exile_chance'][cat.age.replace(' ', '_')])
    if not int(random.random() * fate):
        cat.status.exile_from_group()
        text = event_text_adjust(Cat, text='m_c has been exiled from c_n.' if cat.ID != game.clan.your_cat.ID else 'You have been exiled from c_n.', main_cat=cat, clan=game.clan)
    else:
        cat.status.unshun_from_group(cat.status.group_ID)
        text = event_text_adjust(Cat, text='m_c has been unshunned and welcomed back into c_n.' if cat.ID != game.clan.your_cat.ID else 'You have been unshunned and welcomed back into c_n.', main_cat=cat, clan=game.clan)
    game.cur_events_list.insert(0, Single_Event(text, ['alert', 'misc'], involved_cats))

def generate_faith_events(cat):
    """ yay """
    from wilder_worlds_core.faith_moments import generate
    generate(cat, Cat, game, Single_Event, random)

def coming_out(cat):
    """turnin' the kitties trans..."""
    if cat.moons < 3 or cat.gender != cat.genderalign:
        return
    transing_chance = constants.CONFIG['transition_related']
    chance = transing_chance['base_trans_chance']
    if cat.age in [CatAge.ADOLESCENT, CatAge.KITTEN]:
        chance += transing_chance['adolescent_modifier']
    elif cat.age in [CatAge.ADULT, CatAge.SENIOR_ADULT, CatAge.SENIOR]:
        chance += transing_chance['older_modifier']
    if not int(random.random() * chance):
        sub_type = ['transition']
        create_short_event(event_type='misc', main_cat=cat, sub_type=sub_type)
    return

def check_and_promote_leader():
    """Checks if a new leader need to be promoted, and promotes them, if needed."""
    # check for leader
    if game.clan.leader:
        leader_invalid = not game.clan.leader.status.alive_in_player_clan
    else:
        leader_invalid = True
    if leader_invalid:
        if _ww_can_succeed(game, game.clan.deputy):
            perform_ceremonies(game.clan.deputy)  # This is where the deputy will be made leader
        if game.clan.leader:
            leader_dead = game.clan.leader.dead
            leader_outside = game.clan.leader.status.is_outsider
        else:
            leader_dead = True
            leader_outside = True
        if leader_dead or leader_outside:
            game.cur_events_list.insert(0, _ww_clan_notice(Single_Event(event_text_adjust(Cat, i18n.t('defaults.warn_no_leader'), clan=game.clan)), game, '1'))

def _ww_native_check_deputy():
    from wilder_worlds_core.deputy_influence import choose as _ww_choose_deputy
    # TODO: can these events be handled as ceremony events?
    'Checks if a new deputy needs to be appointed, and appointed them if needed.'
    if (not game.clan.deputy or not game.clan.deputy.status.alive_in_player_clan or game.clan.deputy.status.rank == CatRank.ELDER) or not _ww_office_eligible(game.clan.deputy, game.clan.age):
        if not get_clan_setting('deputy'):
            game.cur_events_list.insert(0, _ww_clan_notice(Single_Event('defaults.warn_no_deputy'), game, '1'))
            return
        # This determines all the cats who are eligible to be deputy.
        possible_deputies = list(filter(lambda x: (x.status.alive_in_player_clan and x.status.rank == CatRank.WARRIOR and (x.apprentice or x.former_apprentices)) and _ww_office_eligible(x, game.clan.age), Cat.all_cats_list))
        # If there are possible deputies, choose from that list.
        if possible_deputies:
            random_cat = _ww_choose_deputy(possible_deputies, game, random)
            involved_cats = [random_cat.ID]
            # Gather deputy and leader status, for determination of the text.
            if game.clan.leader:
                if not game.clan.leader.status.alive_in_player_clan:
                    leader_status = 'not_here'
                else:
                    leader_status = 'here'
            else:
                leader_status = 'not_here'
            if game.clan.deputy:
                if not game.clan.deputy.status.alive_in_player_clan:
                    deputy_status = 'not_here'
                else:
                    deputy_status = 'here'
            else:
                deputy_status = 'not_here'
            if leader_status == 'here' and deputy_status == 'not_here':
                if random_cat.personality.trait == 'bloodthirsty':
                    text = i18n.t('hardcoded.ceremony_deputy_bloodthirsty')
                # No additional involved cats
                else:
                    if game.clan.deputy:
                        previous_deputy_mention = i18n.t(f'hardcoded.ceremony_deputy_prev{random.choice(range(0, 3))}')
                        involved_cats.append(game.clan.deputy.ID)
                    else:
                        previous_deputy_mention = ''
                    text = i18n.t('hardcoded.ceremony_deputy', previous=previous_deputy_mention)
                    involved_cats.append(game.clan.leader.ID)
            elif leader_status == 'not_here' and deputy_status == 'here':
                text = i18n.t('hardcoded.ceremony_deputy_nolead_retireddep')
            elif leader_status == 'not_here' and deputy_status == 'not_here':
                text = i18n.t('hardcoded.ceremony_deputy_nolead_nodep')
            elif leader_status == 'here' and deputy_status == 'here':
                # No additional involved cats
                text = i18n.t(f'hardcoded.ceremony_deputy_lead_retireddep{random.choice(range(0, 5))}')
            else:
                # This should never happen. Failsafe.
                text = i18n.t('defaults.deputy_event')
        else:
            # If there are no possible deputies, choose someone else, with special text.
            all_warriors = list(filter(lambda x: (x.status.alive_in_player_clan and x.status.rank == CatRank.WARRIOR) and _ww_office_eligible(x, game.clan.age), Cat.all_cats_list))
            if all_warriors:
                random_cat = _ww_choose_deputy(all_warriors, game, random)
                involved_cats = [random_cat.ID]
                text = i18n.t('hardcoded.ceremony_deputy_unsuitable')
            else:
                # If there are no warriors at all, no one is named deputy.
                game.cur_events_list.append(_ww_clan_notice(Single_Event(i18n.t('hardcoded.ceremony_deputy_none'), 'ceremony'), game, '1'))
                return
        text = event_text_adjust(Cat, text, main_cat=random_cat, clan=game.clan)
        random_cat.rank_change(CatRank.DEPUTY)
        game.clan.deputy = random_cat
        game.cur_events_list.append(_ww_clan_notice(Single_Event(text, 'ceremony', involved_cats), game, '1'))
load_ceremonies()
load_war_resources()

def _ww_week_change_group():
    if switch_get_value(Switch.change_group):
        new_group_ID = switch_get_value(Switch.change_group)
        game.clan.your_cat.status.add_to_group(new_group_ID, game.clan.your_cat.age)
        change_group_events(new_group_ID)
        auto_freshkill()
        if not game.clan.your_cat.status.group.is_any_clan_group():
            set_clan_setting('freshkill', True)
        elif game.clan.freshkill_pile:
            game.clan.freshkill_pile.discard_outside_pile()
        switch_set_value(Switch.change_group, None)
_ww_week_install_turns(__import__('sys').modules[__name__], game)
from integration.quarter_moon.text import install_i18n as _ww_week_install_text
_ww_week_install_text(i18n, game)
from wilder_worlds_core.native_hearings import after_turn as _ww_hearing_after_turn
from wilder_worlds_core.monthly_flavor_resources import install as _ww_monthly_flavor_install
_ww_monthly_flavor_install(__import__('sys').modules[__name__])
from integration.quarter_moon.grief_queue import prepare as _ww_prepare_grief_queue
from expansions.beyond_the_borders.residence_herbs import monthly as _ww_residence_herb_month, home_focus as _ww_home_focus
handle_focus = _ww_home_focus(handle_focus, game)
get_moon_freshkill = _ww_home_focus(get_moon_freshkill, game)
from expansions.beyond_the_borders.residence_hunting import monthly_hunting as _ww_residence_hunting
get_moon_freshkill = _ww_residence_hunting(get_moon_freshkill, game, Cat)
from expansions.interwoven_fates.joining_opportunities import begin_turn as _ww_joining_begin
from expansions.interwoven_fates.joining_automatic import complete_month as _ww_joining_complete_month
from expansions.echoes_of_the_clans.native_ui import after_turn as _ww_gathering_after_turn
from expansions.echoes_of_the_clans.diplomacy import defer_native_choice as _ww_defer_den_choice
from wilder_worlds_core.medical_offices import restore_primary as _ww_restore_primary_medic
from wilder_worlds_core.affectionate_gifts import PEACE_TEXT as _ww_gift_peace_text, apply as _ww_apply_gift, event_roles as _ww_gift_roles, is_peace_offering as _ww_is_peace_offering
from wilder_worlds_core.monthly_flavor_resources import CICADA_TEXT as _ww_cicada_text

def _ww_available_cicada_wings(cat):
    accessories = {'CICADA WINGS': 'cicada wings', 'BLACK CICADA': 'black cicada wings'}
    stock = Pelt.all_lifegen_accessories if game_setting_get('lifegen_sprite_changes') else Pelt.all_clangen_accessories
    return [(key, label) for key, label in accessories.items() if key in stock and key not in cat.pelt.inventory]

def _ww_cicada_reward(cat, event):
    available = _ww_available_cicada_wings(cat)
    if not available:
        return False
    accessory, label = random.choice(available)
    cat.pelt.inventory.append(accessory)
    event.text = event.text.rstrip() + chr(10) * 2 + f'Added to your inventory: {label}.'
    return True
from html import escape as _ww_healer_escape
from wilder_worlds_core.medicine_ceremony import SPEAKER as _ww_healer_speaker, bind as _ww_bind_eldest_healer
from wilder_worlds_core.medicine_ceremony import remember as _ww_remember_healer
from wilder_worlds_core import litter_apprentices as _ww_litter_apprentices
from wilder_worlds_core import litter_news as _ww_litter_news
from wilder_worlds_core import birth_narration as _ww_birth_narration
from wilder_worlds_core.residence_resources import HerbLog as _ww_HerbLog
from wilder_worlds_core import resident_den_outsiders as _ww_den_outsiders
from wilder_worlds_core.warrior_ceremonies import residence as _ww_warrior_ceremony
from wilder_worlds_core.warrior_ceremonies import publish_player as _ww_publish_warrior_ceremony
from wilder_worlds_core.player_clan import flavor_context as _ww_flavor_context
from wilder_worlds_core import foreign_flavor as _ww_foreign_flavor, nursery_visits as _ww_nursery_visits, shunned_life as _ww_shunned_life, home_moments as _ww_home_moments, shared_life as _ww_shared_life
from wilder_worlds_core import clan_wars as _ww_clan_wars

def check_and_promote_deputy():
    """Checks if a new deputy needs to be appointed, and appointed them if needed."""
    from wilder_worlds_core.leader_family import deputy_check
    return deputy_check(game, Cat, random, _ww_native_check_deputy)
import sys as _ww_gift_sys
from wilder_worlds_core.accessory_milestones import install_ceremony as _ww_install_ceremony_gifts
_ww_install_ceremony_gifts(_ww_gift_sys.modules[__name__])
from wilder_worlds_core import dark_forest_flavor as _ww_named_df
_ww_named_df.install(__import__('sys').modules[__name__])
from wilder_worlds_core import monthly_accessories as _ww_monthly_items
from expansions.interwoven_fates import mate_discovery as _ww_mate_discovery
from expansions.a_thousand_moons import ceremony_memorials as _ww_ceremony_memorial
from expansions.echoes_and_embers.vengeance_aid_presence import lifegen_events as _ww_aid_events
generate_lifegen_events = _ww_aid_events(generate_lifegen_events)
from expansions.echoes_and_embers.vengeance_aid_presence import native_away as _ww_aid_away
from wilder_worlds_core import moonpool as _ww_moonpool
from wilder_worlds_core.close_gifts import close_ties as _ww_close_gift_ties
from wilder_worlds_core.affectionate_gifts import eligible as _ww_honey_eligible
from wilder_worlds_core.afterlife_notices import rollcall as _ww_afterlife_rollcall
from wilder_worlds_core import disaster_health as _ww_disaster_health
from scripts.cat.constants import ILLNESSES as _ww_disaster_illnesses, INJURIES as _ww_disaster_injuries
from wilder_worlds_core import fire_context as _ww_fire
_ww_fire_native_impacts = handle_disaster_impacts

def handle_disaster_impacts(current_disaster):
    return _ww_fire.run_impacts(current_disaster, Cat, game, _ww_fire_native_impacts)
from wilder_worlds_core.ceremony_mentors import former as _ww_former_ceremony_mentors
from wilder_worlds_core import player_ceremonies as _ww_player_ceremonies
from wilder_worlds_core.ceremony_mentors import extra_tags as _ww_ceremony_mentor_tags
from wilder_worlds_core import ceremony_family as _ww_ceremony_family
from wilder_worlds_core import ceremony_contexts as _ww_ceremony_contexts
from wilder_worlds_core import warrior_vigils as _ww_warrior_vigils
from integration.quarter_moon import warning_text as _ww_resource_warnings
from wilder_worlds_core.leadership_discussion import install_events as _ww_install_decision_focus
_ww_install_decision_focus(__import__('sys').modules[__name__], game, Cat)
from wilder_worlds_core.specialist_roles import permitted as _ww_specialist_permitted, graduation as _ww_specialist_graduation
from wilder_worlds_core import initial_parentage as _ww_initial_parentage
_ww_initial_parentage.install(globals(), game)
from wilder_worlds_core import ceremony_news as _ww_ceremony_news
from wilder_worlds_core import clan_focus_effects as _ww_clan_focus_effects
from wilder_worlds_core import clan_focus as _ww_clan_focus
from wilder_worlds_core.homecoming import automatic as _ww_automatic_return
from wilder_worlds_core.event_records import clan_notice as _ww_clan_notice
from wilder_worlds_core import prey_balance as _ww_food
from integration.quarter_moon.exposure import outbreak_rate as _ww_flea_outbreak_rate, owns_condition as _ww_weekly_fleas

# Original LifeGen notes for source that has since changed.
# and it keeps failing build tests. like Crazy
# disaster_text = load_lang_resource(f"events/disasters/{game.clan.biome.lower()}.json")
# if not game.clan.disaster and random.randint(1,10) == 1:
#     for clan_cat in game.clan.clan_cats:
#         clan_cat_cat = Cat.fetch_cat(clan_cat)
#         if clan_cat_cat:
#             clan_cat_cat.faith -= round(random.uniform(-1,0), 2)
#     chosen_disaster_name = random.choice(list(disaster_text.keys()))
#     # CHECKMERGE add real filtering here
#     game.clan.disaster = chosen_disaster_name
#     if Switch.next_possible_disaster:
#         current_disaster =  disaster_text.get(Switch.next_possible_disaster)
#     else:
#         current_disaster = disaster_text[chosen_disaster_name]
# if game.clan.disaster and game.clan.disaster != "":
#     if game.clan.disaster == Switch.next_possible_disaster:
#         switch_set_value(Switch.next_possible_disaster, None)
#     for clan_cat in game.clan.clan_cats:
# Outsiders (kittypet/loner/rogue) don't get Clan ceremonies
# show a short message when they reach a new age
# LIFEGEN
# murdered dict clears after six moons of no murder attempts
# Resort
# med cat
# mediator (just in case)
# cat to elder
# exclude the roles that don't really retire
# skill progression needs to be after rank progression
# newborns are exempt from this bc if we increase the moons, they become a kitten without actually gaining the kitten rank
# Deal with fading.
# Chance for a cat to be exiled, forgiven, or leave before the limit
# the chance scales as the cat gets closer to the limit
# once theyre at the limit, itll be a 100% chance
# check if the Clan has sufficient med cats
# check if a med cat app already exists
# assign chance to become med app depending on current med cat and traits
# These chances apply if all the current medicine cats are elders.
# These chances apply is all the current medicine cats are very old.
# These chances will only be reached if the
# Clan has at least one non-elder medicine cat.
# edited below here for LG shunned ceremonies
# CHECKMERGE
# queen chances were determined based on compassion here
# Chance for mediator apprentice
# This checks if at least one mediator already has an apprentice.
# Only become a mediator if there is already one in the clan.
# graduate
# promote to med cat
# assign chance to become med app depending on current med cat and traits
# 41
# get number of medcat apps
# check if the Clan has sufficient med cats
# early return if the ratio of apps would be too high
# check if the medicine cats are old
