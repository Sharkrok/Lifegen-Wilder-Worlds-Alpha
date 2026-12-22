from wilder_worlds_core import wandering as _ww_wandering
from wilder_worlds_core import path_reflection as _ww_path_reflection
from expansions.the_warriors_path import native_duty as _ww_tick_duty
import random
from typing import Optional, Tuple
import i18n
import ujson
from scripts.cat.cats import Cat
from scripts.cat.enums import CatRank
from scripts.cat.skills import SkillPath
from scripts.clan_resources.freshkill import FRESHKILL_EVENT_ACTIVE, FRESHKILL_EVENT_TRIGGER_FACTOR
from scripts.events_module.event_filters import event_for_location, event_for_tags, event_for_cat, event_for_reputation, event_for_clan_relations, event_for_freshkill_supply, event_for_herb_supply, event_for_season, cat_for_event, get_frequency, find_new_frequency
from scripts.events_module.short.short_event import ShortEvent
from scripts.game_structure import constants, game
from scripts.game_structure.game.switches import switch_get_value, Switch
from scripts.clan_package.cotc import get_warring_clan
from scripts.clan_package.get_clan_cats import get_living_clan_cat_count, find_alive_cats_with_rank
loaded_events = {}
used_events = set()

def get_resource_directory(fallback=False):
    return f"resources/lang/{(i18n.config.get('locale') if not fallback else i18n.config.get('fallback'))}/events/"

def create_short_event(event_type: str, main_cat: Cat, random_cat: Cat=None, victim_cat: Cat=None, sub_type: list=None, future_event=None):
    """
    Handles everything involved in finding and executing an appropriate short event for the given args.
    :param event_type: The type of event to find.
    :param main_cat: The cat object that will take the role of m_c.
    :param random_cat: The cat object that will take the role of r_c.
    :param victim_cat: The cat object that will take the role of mur_c.
    :param sub_type: The required subtypes for this event.
    :param future_event: If this is being triggered by a future event, pass the future event object here.
    """
    _ww_present = _ww_short_pool(Cat.all_cats_list, main_cat)
    if any((cat is not None and (not any((cat is present for present in _ww_present))) for cat in (main_cat, random_cat, victim_cat))):
        return None
    residence = _ww_resident_injuries.context(event_type, main_cat, game, Cat)
    if future_event and (not main_cat.status.alive_in_player_clan or (random_cat and (not random_cat.status.alive_in_player_clan)) if residence is None else not residence.present(main_cat) or (random_cat and (not residence.present(random_cat)))):
        # we set this to true because we want it to be considered triggered and thus removed
        # however we aren't removing because it was triggered, we're removing because none of the involved cats are eligible
        future_event.triggered = True
        return
    if residence is not None and (not residence.present(main_cat)):
        return
    seen = used_events if residence is None else residence.seen
    types = [event_type]
    sub_types = list(sub_type or ())
    # check for war and assign other_clan accordingly
    war_chance = 5
    # if the war didn't go badly, then we decrease the chance of this event being war-focused
    if game.clan.war.get('ww_trend', switch_get_value(Switch.war_rel_change_type)) != 'rel_down':
        war_chance = 2
    if residence is None:
        if (enemy_clan := get_warring_clan()) is not None and random.randint(1, war_chance) != 1:
            other_clan = enemy_clan
            if 'war' not in sub_types:
                sub_types.append('war')
        else:
            other_clan = random.choice(game.clan.all_other_clans) if game.clan.all_other_clans else None
    else:
        active_war = residence.war()
        opponent = residence.opposing_target(active_war) if active_war is not None else None
        if opponent is not None and random.randint(1, 5 if active_war.trend == 'rel_down' else 2) != 1:
            other_clan = opponent
            if 'war' not in sub_types:
                sub_types.append('war')
        else:
            other_clan = random.choice(residence.neighbors) if residence.neighbors else None
    # collecting CAMP skill cats for reduction events
    camp_cats = _ww_aid_pool(_ww_short_pool([c for c in Cat.all_cats_list if c.status.alive_in_player_clan and (c.skills.primary and c.skills.primary.path == SkillPath.CAMP or (c.skills.secondary and c.skills.secondary.path == SkillPath.CAMP))], main_cat) if residence is None else [cat for cat in residence.population() if any((skill and skill.path == SkillPath.CAMP for skill in (cat.skills.primary, cat.skills.secondary)))], main_cat)
    avoidance_chance = 1
    # each camp cat will increase the chance that significant reduction events do not occur
    for c in camp_cats:
        # tiers are added in order to make the chance num, this means the higher tiers have greater influence
        if c.skills.primary.path == SkillPath.CAMP:
            # +1 bc primary paths should have a little bit larger influence
            avoidance_chance += c.skills.primary.tier + 1
        elif c.skills.secondary and c.skills.secondary.path == SkillPath.CAMP:
            avoidance_chance += c.skills.secondary.tier
    # NOW find the possible events and filter
    if event_type == 'birth_death':
        event_type = 'death'
    elif event_type == 'health':
        event_type = 'injury'
    with _ww_resident_injuries.stock_scope(event_type, main_cat, game):
        # choosing frequency
        frequency = get_frequency()
        used_frequencies = set()
        chosen_event = None
        already_reset = False
        while not chosen_event:
            events = find_needed_events(frequency, event_type, main_cat=main_cat, injury_residence=residence)
            chosen_event, random_cat = filter_events(possible_events=events, main_cat=main_cat, random_cat=random_cat, other_clan=other_clan, sub_types=sub_types, allowed_events=future_event.allowed_events if future_event else None, excluded_events=future_event.excluded_events if future_event else None, ignore_subtyping=future_event.negate_subtyping if future_event else None, reduction_avoidance_chance=avoidance_chance, injury_residence=residence)
            if not chosen_event:
                # we'll see if any more common events are available
                used_frequencies.add(frequency)
                frequency = find_new_frequency(used_frequencies)
                # if we've ended up with 4 frequency twice then we're out of events so it's time to reset
                if 4 in used_frequencies and frequency == 4:
                    seen.clear()
                    used_frequencies.clear()
                    frequency = 4
                    # already_reset marks if we've already reset the used_events list while trying to find an event
                    if already_reset:
                        break
                    already_reset = True
        if chosen_event:
            seen.add(chosen_event.event_id)
            # set future event trigger status
            if future_event:
                future_event.triggered = True
            # setting event info
            chosen_event.main_cat = main_cat
            chosen_event.random_cat = random_cat
            chosen_event.victim_cat = victim_cat
            chosen_event.types = types
            # execute the event
            chosen_event.execute_event(other_clan, injury_residence=residence)
        else:
            # this doesn't necessarily mean there's a problem, but can be helpful for narrowing down possibilities
            # print(f"WARNING: no {event_type}: {sub_types} events found for {main_cat.name}")
            return

def find_needed_events(frequency, event_type=None, main_cat=None, *, injury_residence=None) -> list:
    """
    Handles detecting the biome and collecting all events possible for biome and type
    :param frequency: The event frequency to look for
    :param event_type: The type of event to pull
    :param main_cat: The main cat for this event
    """
    residence = injury_residence or _ww_resident_injuries.context(event_type, main_cat, game, Cat)
    if residence is not None:
        result = list(generate_event_objects(event_type, 'general', frequency))
        if residence.biome in {biome.casefold() for biome in constants.BIOME_TYPES}:
            result[:0] = generate_event_objects(event_type, residence.biome, frequency)
        return result
    event_list = []
    # skip the rest of the loading if there is an unrecognized biome
    temp_biome = game.clan.biome if not game.clan.override_biome else game.clan.override_biome
    if temp_biome not in constants.BIOME_TYPES:
        print(f'WARNING: unrecognised biome {game.clan.biome} in generate_events. Have you added it to BIOME_TYPES in scripts.game_structure.constants?')
        raise Exception(f'Unrecognized biome {game.clan.biome}.')
    if (debug_id := constants.CONFIG['event_generation']['debug_ensure_event_id']) and 'debug' in debug_id:
        try:
            event_list.extend(generate_event_objects(event_type, '_debug', 0))
            frequency = 0
        except FileNotFoundError:
            pass
    biome = temp_biome.lower()
    if main_cat is None or main_cat.status.alive_in_player_clan:
        # biome specific events
        event_list.extend(generate_event_objects(event_type, biome, frequency))
        # general (non-biome) events 
        event_list.extend(generate_event_objects(event_type, 'general', frequency))
    return event_list

def get_event_dicts(file_path) -> list:
    """
    Opens and loads .json for the given file path.
    :param file_path: The file path to open
    """
    try:
        with open(get_resource_directory() + file_path, 'r', encoding='utf-8') as read_file:
            events = ujson.loads(read_file.read())
    except ValueError:
        try:
            with open(get_resource_directory(fallback=True) + file_path, 'r', encoding='utf-8') as read_file:
                events = ujson.loads(read_file.read())
        except ValueError:
            print(f'ERROR: Unable to load {file_path}.')
            return []
    return _ww_recoverable_heat(events)

def generate_event_objects(event_triggered, biome, frequency) -> list:
    """
    Gets the event dicts for the given args and creates the short event objects for each entry in the dict.
    :param event_triggered: The type of event triggered
    :param biome: The biome to pull events for
    :param frequency: The frequency to pull events for
    """
    debug_freq = constants.CONFIG['event_generation']['debug_override_frequency']
    if debug_freq:
        frequency = debug_freq
    file_path = f'{event_triggered}/{biome}.json'
    load_name = f'{file_path}_{frequency}'
    # LG
    if event_triggered != 'faith':
        file_path = f'{event_triggered}/{biome}.json'
    else:
        file_path = f'{event_triggered}.json'
    try:
        if file_path in loaded_events:
            return loaded_events[file_path]
        if load_name in loaded_events:
            return loaded_events[load_name]
        else:
            events_dict = get_event_dicts(file_path)
            event_list = []
            if not events_dict:
                return event_list
            for event in _ww_directed_training.review_rows(events_dict):
                event_text = event['event_text'] if 'event_text' in event else None
                # LG: this is for faith events
                if isinstance(event_text, list):
                    event_text = random.choice(event_text)
                # ---
                event_frequency = event['frequency'] if 'frequency' in event else 4
                if not event_text:
                    event_text = event['death_text'] if 'death_text' in event else None
                if not event_text:
                    print(f"WARNING: some events resources which are used in generate_events have no 'event_text'.")
                    print('TYPE:', event_triggered)
                if frequency != event_frequency:
                    continue
                # this is a catch for empty dict r_c
                if 'r_c' in event:
                    # check if it's an empty dict.
                    # we assume if the param is present but empty, then we just want any available cat
                    if not event['r_c']:
                        r_c = {'age': ['any']}
                    else:
                        r_c = event['r_c']
                else:
                    r_c = {}
                event = ShortEvent(event_id=event['event_id'] if 'event_id' in event else '', location=event['location'] if 'location' in event else ['any'], season=event['season'] if 'season' in event else ['any'], sub_type=event['sub_type'] if 'sub_type' in event else [], tags=event['tags'] if 'tags' in event else [], text=event_text, new_accessory=event['new_accessory'] if 'new_accessory' in event else [], m_c=event['m_c'] if 'm_c' in event else {}, r_c=r_c, new_cat=event['new_cat'] if 'new_cat' in event else [], injury=event['injury'] if 'injury' in event else [], exclude_involved=event['exclude_involved'] if 'exclude_involved' in event else [], history=event['history'] if 'history' in event else [], relationships=event['relationships'] if 'relationships' in event else [], outsider=event['outsider'] if 'outsider' in event else {}, other_clan=event['other_clan'] if 'other_clan' in event else {}, supplies=event['supplies'] if 'supplies' in event else [], new_gender=event['new_gender'] if 'new_gender' in event else [], future_event=event['future_event'] if 'future_event' in event else {})
                event_list.append(event)
            # Add to loaded events.
            loaded_events[load_name] = event_list
            return event_list
    except ValueError:
        print(f'WARNING: {file_path} was not found, check short event generation')
        return []

def filter_events(possible_events, main_cat, random_cat, other_clan, sub_types: list=None, allowed_events: list=None, excluded_events: list=None, ignore_subtyping: bool=False, reduction_avoidance_chance: int=1, *, injury_residence=None) -> Tuple[Optional[ShortEvent], Optional[Cat]]:
    """
    Filters possible events to find an event that fits the given requirements
    :param possible_events: list of possible events
    :param main_cat: main cat for this event
    :param random_cat: random cat for this event
    :param other_clan: other clan for this event
    :param sub_types: subtypes for this event
    :param allowed_events: list of allowed event IDs
    :param excluded_events: list of excluded event IDs
    :param ignore_subtyping: ignores subtyping entirely
    :param reduction_avoidance_chance: chance to avoid events that reduce supplies
    """

    def brook_sleep_reveal_allowed(cat):
        return str(cat.personality.trait).strip().lower() in {'careless', 'obnoxious'}
    _ww_sleep_reveal_allowed = brook_sleep_reveal_allowed(main_cat)
    residence = injury_residence
    if residence is not None and (not residence.present(main_cat) or (random_cat is not None and (not residence.present(random_cat)))):
        return (None, None)
    seen = used_events if residence is None else residence.seen
    local_cats = residence.population() if residence is not None else None
    _ww_present = _ww_short_pool(Cat.all_cats_list, main_cat)
    if any((cat is not None and (not any((cat is present for present in _ww_present))) for cat in (main_cat, random_cat))):
        return (None, None)
    final_events = []
    incorrect_format = []
    from wilder_worlds_core.leader_mortality import allowed as _ww_final_death_allowed
    for event in possible_events:
        # check if event is in allowed or excluded
        if not _ww_water_sharing.allowed(event, main_cat, Cat, game):
            continue
        if not _ww_fire.allowed(event, main_cat, Cat, game):
            continue
        if random_cat is not None and (not _ww_fire.partner_allowed(event, main_cat, random_cat, Cat, game)):
            continue
        if not _ww_realism.allowed(event, main_cat, Cat, game):
            continue
        if not _ww_clinical.allowed(event, main_cat, Cat, game):
            continue
        if not _ww_birds.allowed(event, main_cat, Cat, game):
            continue
        if random_cat is not None and (not _ww_birds.partner_allowed(event, main_cat, random_cat, Cat, game)):
            continue
        if not _ww_outdoors.allowed(event, main_cat, Cat, game):
            continue
        if random_cat is not None and (not _ww_outdoors.partner_allowed(event, main_cat, random_cat, Cat, game)):
            continue
        if random_cat is not None and (not _ww_gift_participants.available(event, main_cat, random_cat, Cat, game)):
            continue
        if random_cat is not None and (not _ww_close_gifts_allowed(event, main_cat, random_cat)):
            continue
        if not _ww_social_residence.short_allowed(event, main_cat, random_cat, game.clan):
            continue
        if not _ww_sleep_reveal_allowed and (str(getattr(event, 'event_id', '')) == 'gen_misc_murderreveal_any11' or ('murder_reveal' in (getattr(event, 'sub_type', ()) or ()) and 'mutter' in str(getattr(event, 'text_template', '')).lower() and ('sleep' in str(getattr(event, 'text_template', '')).lower()))):
            continue
        if not _ww_wandering.allowed(event, main_cat, random_cat, Cat, game):
            continue
        if not _ww_origin_search.allowed(event, main_cat, Cat, game):
            continue
        if not _ww_path_reflection.allowed(event, main_cat, Cat, game):
            continue
        if not _ww_outsider_encounters.allowed(event):
            continue
        if not _ww_foreign_conversation.available(event, main_cat, other_clan, Cat, game):
            continue
        if not _ww_outside_greetings.allowed(event, main_cat, other_clan, Cat, game):
            continue
        if random_cat is not None and (not _ww_sneaking.allowed(event, main_cat, random_cat, Cat, game)):
            continue
        if not (event.event_id == _ww_wandering.DEPARTURE or _ww_final_death_allowed(event, main_cat, random_cat)):
            continue
        if residence is not None and (not residence.permits(event, other_clan)):
            continue
        if not _ww_war_injury_actors.allowed(event, main_cat, other_clan, Cat, game):
            continue
        if residence is None and (not _ww_short_context(event, main_cat)):
            continue
        if allowed_events and event.event_id not in allowed_events:
            continue
        if excluded_events and event.event_id in excluded_events:
            continue
        # check if event has already been used
        if not _ww_water_location(event, main_cat, game, residence=residence):
            continue
        if not _ww_enemy_rescue_available(event, main_cat, other_clan, Cat, game):
            continue
        if event.event_id in seen:
            continue
        if random_cat is not None:
            directed = _ww_directed_training.candidates(event.event_id, main_cat, other_clan, Cat, game)
            if directed is not None and (not any((random_cat is cat for cat in directed))):
                continue
        # ensure ID and requirements override
        if constants.CONFIG['event_generation']['debug_override_requirements']:
            final_events.append(event)
            continue
        # check for event sub_type
        if not ignore_subtyping:
            if set(event.sub_type) != set(sub_types):
                continue
        if not event_for_location(event.location, terrain=residence):
            continue
        if not event_for_season(event.season):
            continue
        # check tags
        if not event_for_tags(event.tags, main_cat, random_cat, clan_members=local_cats):
            continue
        if residence is None and (not game.clan.leader and 'lead_name' in event.text):
            continue
        if residence is None and (not game.clan.deputy and 'dep_name' in event.text):
            continue
        if residence is None and (not find_alive_cats_with_rank(Cat, [CatRank.MEDICINE_CAT], working=True) and 'med_name' in event.text):
            continue
        # make complete leader death less likely until the leader is over 150 moons (or unless it's a murder)
        if main_cat.status.is_leader:
            if 'all_lives' in event.tags and 'murder' not in event.sub_type:
                if int(main_cat.moons) < 280 and int(random.random() * 5):
                    continue
        # check for old age
        if 'old_age' in event.sub_type:
            if main_cat.moons < constants.CONFIG['death_related']['old_age_death_start']:
                continue
            if random_cat and random_cat.moons < constants.CONFIG['death_related']['old_age_death_start']:
                continue
        # remove some non-old age events to encourage elders to die of old age more often
        if 'old_age' not in event.sub_type and main_cat.moons > constants.CONFIG['death_related']['old_age_death_start'] and int(random.random() * 3):
            continue
        # check if already trans
        if 'transition' in event.sub_type and main_cat.gender != main_cat.genderalign:
            continue
        m_c_injuries = []
        r_c_injuries = []
        discard = False
        for block in event.injury:
            for injury in block['injuries']:
                if 'm_c' in block['cats']:
                    m_c_injuries.append(injury)
                if 'r_c' in block['cats']:
                    r_c_injuries.append(injury)
            if discard:
                continue
        # check if m_c is allowed this event
        if event.m_c:
            if not event_for_cat(cat_info=event.m_c, cat=main_cat, cat_group=[main_cat, random_cat] if random_cat else None, event_id=event.event_id, clan_group=residence.group if residence is not None else None):
                continue
        # if a random cat was pre-chosen, then we check if the event will be suitable for them
        if random_cat:
            if not event_for_cat(cat_info=event.r_c, cat=random_cat, cat_group=[random_cat, main_cat], event_id=event.event_id, clan_group=residence.group if residence is not None else None):
                continue
        # check if outsider event is allowed
        if event.outsider:
            if not event_for_reputation(event.outsider['current_rep'], reputation=_ww_shelter_reputation(event, main_cat, game, residence)):
                continue
        # other Clan related checks
        if event.other_clan:
            if not other_clan:
                continue
            if not event_for_clan_relations(event.other_clan['current_rep'], other_clan):
                continue
            # during a war we want to encourage the clans to have positive events
            # when the overall war notice was positive
            if 'war' in event.sub_type:
                rel_change_type = game.clan.war.get('ww_trend', switch_get_value(Switch.war_rel_change_type)) if residence is None else residence.war().trend
                if event.other_clan['changed'] < 0 and rel_change_type != 'rel_down':
                    continue
        # clans below a certain age can't have their supplies messed with
        if (game.clan.age if residence is None else residence.age) < 5 and event.supplies:
            continue
        elif event.supplies:
            clan_size = get_living_clan_cat_count(Cat) if residence is None else len(local_cats)
            # finding cats with the CAMP skill
            camp_cats = _ww_aid_pool(_ww_short_pool([c for c in Cat.all_cats_list if c.status.alive_in_player_clan and (c.skills.primary and c.skills.primary.path == SkillPath.CAMP or (c.skills.secondary and c.skills.secondary.path == SkillPath.CAMP))], main_cat), main_cat)
            discard = False
            for supply in event.supplies:
                trigger = supply['trigger']
                supply_type = supply['type']
                if supply['adjust'] in ['reduce_half', 'reduce_full'] and random.randint(1, reduction_avoidance_chance) != 1:
                    discard = True
                    break
                if supply_type == 'freshkill':
                    if not FRESHKILL_EVENT_ACTIVE:
                        continue
                    if not event_for_freshkill_supply(game.clan.freshkill_pile, trigger, FRESHKILL_EVENT_TRIGGER_FACTOR, clan_size):
                        discard = True
                        break
                    else:
                        discard = False
                # if supply type wasn't freshkill, then it must be an herb type
                elif not event_for_herb_supply(trigger, supply_type, clan_size):
                    discard = True
                    break
                else:
                    discard = False
            if discard:
                continue
        if random_cat is not None and (not _ww_directed_training.allowed(event.event_id, random_cat, random.random)):
            continue
        final_events.extend([event] * event.weight)
    if not final_events:
        return (None, random_cat)
    cat_list = _ww_aid_pool(_ww_short_pool([c for c in Cat.all_cats.values() if c.status.alive_in_player_clan and c != main_cat], main_cat) if residence is None else [cat for cat in local_cats if cat is not main_cat], main_cat)
    chosen_cat = None
    chosen_event = None
    if random_cat:
        chosen_cat = random_cat
        # if we've got our random cat already, then check if we have to find an ensured event
        if constants.CONFIG['event_generation']['debug_ensure_event_id']:
            for possible_event in final_events:
                if possible_event.event_id == constants.CONFIG['event_generation']['debug_ensure_event_id']:
                    chosen_event = possible_event
                    break
        # else, pick a random one from the available events
        else:
            chosen_event = random.choice(final_events)
    failed_ids = []
    while final_events and (not chosen_cat) and (not chosen_event):
        chosen_event = random.choice(final_events)
        if chosen_event.event_id in failed_ids:
            final_events.remove(chosen_event)
            chosen_event = None
            continue
        if constants.CONFIG['event_generation']['debug_ensure_event_id'] and constants.CONFIG['event_generation']['debug_ensure_event_id'] != chosen_event.event_id:
            final_events.remove(chosen_event)
            failed_ids.append(chosen_event.event_id)
            chosen_event = None
            continue
        # if this doesn't need a random cat, we stop here and run with it
        if not chosen_event.r_c:
            break
        directed = _ww_directed_training.candidates(chosen_event.event_id, main_cat, other_clan, Cat, game)
        candidate_actors = _ww_sneaking.candidates(chosen_event, cat_list if directed is None else directed, main_cat, Cat, game)
        candidate_actors = _ww_social_residence.candidates(chosen_event, _ww_wandering.candidates(chosen_event, candidate_actors, main_cat, Cat, game), main_cat, game.clan)
        candidate_actors = [cat for cat in candidate_actors if _ww_gift_participants.available(chosen_event, main_cat, cat, Cat, game)]
        candidate_actors = [cat for cat in candidate_actors if _ww_close_gifts_allowed(chosen_event, main_cat, cat)]
        # if we're overriding requirements, don't bother looking for an appropriate cat
        if constants.CONFIG['event_generation']['debug_override_requirements'] and candidate_actors:
            chosen_cat = random.choice(candidate_actors)
            continue
        # gotta gather injuries so we can check if the cat can get them
        r_c_injuries = []
        for block in chosen_event.injury:
            r_c_injuries.extend(block['injuries'] if 'r_c' in block['cats'] else [])
        chosen_cat = cat_for_event(constraint_dict=chosen_event.r_c.copy(), possible_cats=_ww_fire.candidates(chosen_event, _ww_outdoors.candidates(chosen_event, _ww_birds.candidates(chosen_event, candidate_actors, main_cat, Cat, game), main_cat, Cat, game), main_cat, Cat, game), comparison_cat=main_cat, comparison_cat_rel_status=chosen_event.m_c.get('relationship_status', []).copy(), injuries=r_c_injuries, return_id=False, tags=chosen_event.tags)
        if not chosen_cat or not _ww_directed_training.allowed(chosen_event.event_id, chosen_cat, random.random):
            chosen_cat = None
            failed_ids.append(chosen_event.event_id)
            final_events.remove(chosen_event)
            chosen_event = None
        elif 'old_age' in chosen_event.sub_type and chosen_cat.moons < constants.CONFIG['death_related']['old_age_death_start']:
            failed_ids.append(chosen_event.event_id)
            final_events.remove(chosen_event)
            chosen_event = None
            chosen_cat = None
        else:
            break
    for notice in incorrect_format:
        print(notice)
    if not final_events:
        return (None, None)
    return (chosen_event, chosen_cat)
filter_events = _ww_tick_duty.filter_events(filter_events)
from wilder_worlds_core import directed_training as _ww_directed_training
from wilder_worlds_core.river_events import allowed as _ww_river_event
from wilder_worlds_core.heat_incidents import recoverable_rows as _ww_recoverable_heat
from expansions.beneath_silverpelt.event_presence import native_pool as _ww_short_pool
from expansions.beneath_silverpelt.event_presence import native_short_context as _ww_short_context
from wilder_worlds_core.rescue_events import enemy_available as _ww_enemy_rescue_available
from wilder_worlds_core import resident_injuries as _ww_resident_injuries
from wilder_worlds_core import war_injury_actors as _ww_war_injury_actors
from wilder_worlds_core.water_locations import allowed as _ww_water_location
from wilder_worlds_core import sneaking as _ww_sneaking
from wilder_worlds_core import outsider_greetings as _ww_outside_greetings
from wilder_worlds_core.sheltered_bonds import reputation as _ww_shelter_reputation
from wilder_worlds_core.twoleg_food_eligibility import filter_events as _ww_filter_twoleg_food
filter_events = _ww_filter_twoleg_food(filter_events, game)
from wilder_worlds_core import foreign_short_cast as _ww_foreign_conversation
from wilder_worlds_core import outsider_encounters as _ww_outsider_encounters
from wilder_worlds_core import origin_search as _ww_origin_search
from expansions.echoes_and_embers.vengeance_aid_presence import native_pool as _ww_aid_pool
from wilder_worlds_core import social_residence as _ww_social_residence
from wilder_worlds_core.close_gifts import allowed as _ww_close_gifts_allowed
from wilder_worlds_core import gift_participants as _ww_gift_participants
from wilder_worlds_core import event_realism as _ww_realism
from wilder_worlds_core import clinical_incidents as _ww_clinical
from wilder_worlds_core import bird_encounters as _ww_birds
from wilder_worlds_core import outdoor_incidents as _ww_outdoors
from wilder_worlds_core import fire_context as _ww_fire
from wilder_worlds_core import water_sharing as _ww_water_sharing
_ww_native_water_catalogue = get_event_dicts

def get_event_dicts(file_path):
    """
    Opens and loads .json for the given file path.
    :param file_path: The file path to open
    """
    return _ww_water_sharing.catalogue(file_path, _ww_native_water_catalogue(file_path), _ww_native_water_catalogue)

from wilder_worlds_core.leadership_reactions import install_selector as _ww_leadership_reaction_selector
_ww_leadership_reaction_selector(__import__("sys").modules[__name__], Cat, game)

from wilder_worlds_core import read_queries as _ww_pool_reads
_ww_pool_reads.install_short(globals(),game)
