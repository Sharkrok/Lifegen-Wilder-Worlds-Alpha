from wilder_worlds_core import resource_reads
from wilder_worlds_core import graduation as _ww_graduation
from expansions.the_warriors_path import activity_native as _ww_week_activity_native
from wilder_worlds_core import neighbor_population as _ww_neighbor_population
from wilder_worlds_core import neighbor_life as _ww_neighbor_life
from expansions.the_warriors_path import native_duty as _ww_tick_duty
from wilder_worlds_core.leadership import can_succeed as _ww_can_succeed
'Weekly native dispatcher with distinct diagnostic and release activation.'
from functools import wraps
from .clock import Calendar
from . import persistence, native_health, cooldowns, pregnancy, resources, milestones, narrative, warning_text, new_life

def processing(game):
    return getattr(game, '_ww_weekly_turn_processing', False) is True

def install(events, game):
    narrative.install(events, game)
    new_life.install(events, game)
    from .native_grief import install as install_grief
    install_grief(events)
    original = events.one_moon

    @wraps(original)
    def dispatch():
        if getattr(game, '_ww_weekly_release', None) is not None:
            from .production import ensure_active
            ensure_active(game)
        if not getattr(game, '_ww_weekly_loop_enabled', False):
            clan = getattr(game, 'clan', None)
            if clan and getattr(clan, '_ww_weekly_clock', None) is not None:
                raise ValueError('This copied weekly save requires the private weekly dispatcher')
            return original()
        return one_week(game, events, original)

    @wraps(original)
    def advance():
        resource_reads.install()
        with resource_reads.scope():
            from .acute_boundary import world_lock
            with world_lock(game):
                return dispatch()
    events.one_moon = advance
    hunt = events.get_moon_freshkill

    @wraps(hunt)
    def hunting():
        if processing(game) and (not getattr(game, '_ww_weekly_auto_hunting', False)):
            return
        return hunt()
    events.get_moon_freshkill = hunting
    ceremonies = events.perform_ceremonies

    @wraps(ceremonies)
    def ceremony(cat):
        if cat is None:
            return
        if processing(game) and (not _ww_can_succeed(game, cat)):
            if cat.ID not in game._ww_weekly_birthdays or cat.ID in game._ww_weekly_ceremonies_seen:
                return
            game._ww_weekly_ceremonies_seen.add(cat.ID)
        return ceremonies(cat)
    events.perform_ceremonies = ceremony

def enable_for_checks(game):
    if getattr(game, '_ww_quarter_moon_diagnostic', False) is not True:
        raise ValueError('Weekly turns require an isolated diagnostic build')
    from .localization import require_supported
    require_supported()
    from scripts.cat.cats import Cat
    native_health.enable_for_checks(game)
    cooldowns.enable_for_checks(game, Cat.all_cats.values())
    current = native_health.tick(game)
    planned = [(row, pregnancy.state(row, current)) for row in game.clan.pregnancy_data.values()]
    for row, value in planned:
        row[pregnancy.KEY] = value
    game._ww_weekly_loop_enabled = True
from expansions.beneath_silverpelt.availability import batch_reads as _ww_prophecy_week
from wilder_worlds_core import prey_balance as _ww_food

@_ww_prophecy_week
@_ww_food.record_week
def one_week(game, events, monthly):
    from expansions.echoes_and_embers.vengeance_weekly import ensure_idle as _ww_vengeance_idle
    from scripts.game_structure import game as _ww_vengeance_game
    _ww_vengeance_idle(_ww_vengeance_game)
    from expansions.echoes_and_embers.encounters import ensure as _ww_embers_encounter_check
    from scripts.game_structure import game as _ww_embers_game
    _ww_embers_encounter_check(_ww_embers_game)
    from .activation import authorized
    if not authorized(game):
        raise ValueError('Weekly gameplay requires a validated installed release')
    diagnostic = getattr(game, '_ww_quarter_moon_diagnostic', False) is True
    if not diagnostic and getattr(game, '_ww_weekly_active_clan_id', None) != id(game.clan):
        raise ValueError('The selected Clan has not completed weekly migration')
    if processing(game):
        raise ValueError('A weekly turn is already running')
    if getattr(game, '_ww_weekly_turn_failed', False):
        raise ValueError('Restart the diagnostic game and reload the copied save after the failed weekly turn')
    from .localization import require_supported
    require_supported()
    from scripts.cat.cats import Cat
    from scripts.cat.enums import CatRank
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.events_module.relationship.pregnancy_events import Pregnancy_Events
    from scripts.events_module.short.condition_events import Condition_Events
    from integration.core_features.journal import capture
    capture(game)
    _ww_flush_rescues(game)
    _ww_neighbor_population.ensure(game, Cat)
    before = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    old = {c.ID: (c.moons, c.age) for c in Cat.all_cats.values() if not c.dead and (not c.faded) and (c.moons >= 0)}
    pre_ceremony_kits = _ww_litter_apprentices.snapshot(Cat, game, before)
    from wilder_worlds_core import leadership_journey as _ww_leader_trip
    _ww_leader_trip.begin(game, Cat)
    _ww_week_activity_native.finish_week()
    game._ww_weekly_turn_processing = True
    try:
        following = (persistence.advance_clock_for_checks if diagnostic else persistence.advance_clock)(game, Cat.all_cats)
        from wilder_worlds_core import weekly_weather
        weekly_weather.advance(game)
        from integration.core_features.weekly_relationships import maintain
        maintain(Cat.all_cats)
        game._ww_weekly_birthdays = {key for key, (moons, _) in old.items() if Cat.all_cats[key].moons != moons}
        game._ww_weekly_ceremonies_seen = set()
        narrative.prepare(game, events, before, following)
        birth_events = new_life.begin(game, events)
        if following.week == 0:
            monthly()
        else:
            game.cur_events_list = []
            game.herb_events_list = _ww_HerbLog(game)
            game.freshkill_event_list = []
            events._ww_week_change_group()
        if birth_events:
            game.cur_events_list[0:0] = birth_events
        weekly_weather.publish(game)
        from expansions.a_thousand_moons import native_mortality as _ww_extended_mortality
        from scripts.event_class import Single_Event
        _ww_lifespan_capped = False
        for _ww_cat in list(Cat.all_cats.values()):
            if _ww_extended_mortality.enforce_cap(_ww_cat, game, Single_Event):
                _ww_lifespan_capped = True
        if _ww_lifespan_capped:
            events._ww_flush_weekly_grief()
        game.mediated = []
        game.told_story = []
        game.dated_cats.clear()
        game.patrolled.clear()
        game.clan.affair = False
        from scripts.events_module.patrol.patrol import Patrol
        Patrol.used_patrols.clear()
        switch_set_value(Switch.patrolled, [])
        switch_set_value(Switch.saved_clan, False)
        switch_set_value(Switch.window_open, False)
        if following.week in (0, 2):
            switch_set_value(Switch.attended_half_moon, False)
        player = game.clan.your_cat
        was_apprentice = player.status.rank.is_any_apprentice_rank()
        for cat in Cat.all_cats.values():
            cat.talked_to = False
            cat.insulted = False
            cat.flirted = False
            cat.did_activity = False
            cooldowns.advance_birth(game, cat)
            if cat.ID not in old or cat.dead:
                continue
            if old[cat.ID][1] != cat.age:
                cat.personality.facet_wobble(facet_max=2)
                cat.pelt.rebuild_sprite = True
            cat.personality.set_kit(cat.age.is_baby())
            if cat.moons >= 1 and cat.status.rank == CatRank.NEWBORN:
                cat.status._change_rank(CatRank.KITTEN)
            resident_student = _ww_graduation.registered(cat, game)
            if cat.ID in game._ww_weekly_birthdays and (not cat.status.is_outsider) and resident_student:
                events.perform_ceremonies(cat)
        graduated = player is game.clan.your_cat and was_apprentice and (not player.status.rank.is_any_apprentice_rank())
        if following.week != 0 or graduated:
            milestones.advance(game, events)
        if before.week == 0:
            game._ww_weekly_auto_hunting = True
            try:
                events.get_moon_freshkill()
            finally:
                game._ww_weekly_auto_hunting = False
        from scripts.event_class import Single_Event
        from scripts.events_module.consequences import change_relationship_values
        _ww_kit_care(Cat, game, factory=Single_Event, change=change_relationship_values)
        resources.advance(game, Cat.all_cats)
        game._ww_weekly_nutrition_processing = True
        try:
            if game.clan.freshkill_pile and game.clan.game_mode in ('expanded', 'cruel season'):
                _ww_residence_nutrients(game, Cat, Condition_Events.handle_nutrient)
        finally:
            game._ww_weekly_nutrition_processing = False
        native_health.advance_health(game, list(Cat.all_cats.values()))
        pregnancy.advance(game, Pregnancy_Events, Cat.all_cats)
        native_health.advance_health(game, [])
        narrative.advance(game, events, Cat.all_cats.values(), before, following)
        from wilder_worlds_core.origin_search import advance as _ww_origin_advance
        _ww_origin_advance(game, Cat)
        from wilder_worlds_core.wandering import advance as _ww_wandering_advance
        _ww_wandering_advance(game, Cat)
        native_health.advance_health(game, [])
        for identifier, cat in Cat.all_cats.items():
            if identifier not in old and (not cat.dead) and (not cat.faded) and (cat.moons >= 0):
                cat.pronouns
                cat._ww_weekly_age = Calendar.load(cat.moons, getattr(cat, '_ww_weekly_age', None)).encode()
                remaining, value = cooldowns.next_birth(game, cat)
                if remaining != cat.birth_cooldown:
                    raise ValueError('New cat cooldown disagrees with the current weekly clock')
                cat._ww_weekly_birth_cooldown = value
        from wilder_worlds_core.leader_family import after_turn as _ww_leader_family_after_turn
        _ww_leader_family_after_turn(game)
        from wilder_worlds_core.young_parenthood import after_turn as _ww_young_after_turn
        _ww_young_after_turn(game)
        from wilder_worlds_core.partner_kits import after_turn as _ww_partner_after_turn
        _ww_partner_after_turn(game)
        from expansions.echoes_and_embers.lifetime_bonds import after_turn as _ww_bonds_after_turn
        _ww_bonds_after_turn(game)
        from wilder_worlds_core.kittypet_collars import after_turn as _ww_pet_collars
        _ww_pet_collars(game)
        _ww_leader_trip.finish(game, events, Cat)
        from wilder_worlds_core.deputy_appointments import after_turn as _ww_deputy_appointments
        _ww_deputy_appointments(game, events, Cat)
        from wilder_worlds_core.outsider_factions import advance as _ww_outsider_factions
        _ww_outsider_factions(Cat, game)
        from wilder_worlds_core.outsider_regions import advance as _ww_outsider_regions
        _ww_outsider_regions(Cat, game)
        from wilder_worlds_core.outsider_reputation import advance as _ww_outsider_reputation
        _ww_outsider_reputation(Cat, game)
        from wilder_worlds_core.childhood import offer as _ww_nursery_offer
        _ww_nursery_offer(Cat, game)
        new_life.prompt_for_new_litter(game.clan.your_cat, Cat.all_cats.values(), old)
        warning_text.repair(game)
        _ww_neighbor_life.after_week(game, Cat)
        _ww_tick_duty.expire()
        _ww_hearing_after_turn(game)
        _ww_joining_after_week(game, following)
        _ww_gathering_after_turn(game)
        _ww_embers_realm_after_turn(game)
        from expansions.echoes_and_embers.companions import after_turn as _ww_df_companion_turn
        _ww_df_companion_turn(Cat, game)
        _ww_embers_war_after_turn(game)
        _ww_vengeance_after_turn(game)
        _ww_intrigue_after_turn(game)
        _ww_possession_after_turn(game)
        _ww_prophecy_after_turn(game)
        _ww_rescue_after_turn(game)
        _ww_wildlife_after_turn(game)
        from scripts.event_class import Single_Event
        _ww_litter_apprentices.after_turn(Cat, game, pre_ceremony_kits, following, Single_Event)
        _ww_warrior_vigil_turn(Cat, game, Single_Event)
        from wilder_worlds_core.leader_mortality import after_turn as _ww_last_life_reactions
        _ww_last_life_reactions(game)
        from wilder_worlds_core.leadership_challenge import advance as advance_leadership_challenge
        advance_leadership_challenge(Cat, game)
        from wilder_worlds_core.personal_history import reconcile as _ww_personal_history
        _ww_personal_history(Cat, game)
        from expansions.a_thousand_moons.death_vigils import flush as _ww_flush_death_vigils
        from scripts.event_class import Single_Event
        import random as _ww_vigil_random
        from expansions.a_thousand_moons.grouped_grief import publish as _ww_group_grief
        _ww_group_grief(Cat, game, list(game.cur_events_list))
        _ww_flush_death_vigils(Cat, game, Single_Event, _ww_vigil_random)
        _ww_week_activity_native.new_week()
        from wilder_worlds_core.camp_social_invites import offer as _ww_social_offer
        _ww_social_offer(Cat, game)
        _ww_kit_care(Cat, game, factory=Single_Event, change=change_relationship_values)
        _ww_food.finish(game, following.tick)
        from wilder_worlds_core.den_life import weekly_news

        weekly_news(Cat, game)
        if birth_events or (following.week == 0 and _ww_autosave_due(following.moon)):
            from scripts.clan_package.settings import get_clan_setting
            if get_clan_setting('autosave'):
                from scripts.cat.save_load import save_cats
                from scripts.game_structure.game.switches import switch_get_value
                from wilder_worlds_core.manual_save import write_clan
                write_clan(game, switch_get_value(Switch.clan_name), save_cats, autosave=True)
        capture(game)
        _ww_moonplace.record_npc_visits(Cat, game, following)
        return following
    except Exception:
        game._ww_weekly_turn_failed = True
        raise
    finally:
        _ww_leader_trip.cleanup(game)
        game._ww_weekly_turn_processing = False
        Cat.end_moon_cache()
from wilder_worlds_core.native_hearings import after_turn as _ww_hearing_after_turn
from expansions.beyond_the_borders.residence_feeding import nutrients as _ww_residence_nutrients
from expansions.interwoven_fates.joining_automatic import after_week as _ww_joining_after_week
from expansions.echoes_of_the_clans.native_ui import after_turn as _ww_gathering_after_turn
from expansions.echoes_and_embers.realm_generation import after_turn as _ww_embers_realm_after_turn
from expansions.echoes_and_embers.war import after_turn as _ww_embers_war_after_turn
from expansions.echoes_and_embers.vengeance_weekly import after_turn as _ww_vengeance_after_turn
from expansions.beneath_silverpelt.weekly import after_turn as _ww_prophecy_after_turn
from wilder_worlds_core.rescue_events import flush_pending as _ww_flush_rescues, after_turn as _ww_rescue_after_turn
from wilder_worlds_core import moonplace_visits as _ww_moonplace
from wilder_worlds_core import litter_apprentices as _ww_litter_apprentices
from wilder_worlds_core.residence_resources import HerbLog as _ww_HerbLog
from expansions.echoes_and_embers.clan_intrigue import after_turn as _ww_intrigue_after_turn
from wilder_worlds_core.wildlife_sightings import after_turn as _ww_wildlife_after_turn
from expansions.echoes_and_embers.possession import after_turn as _ww_possession_after_turn
from wilder_worlds_core.kit_care import advance as _ww_kit_care
from wilder_worlds_core.warrior_vigils import after_turn as _ww_warrior_vigil_turn

from wilder_worlds_core.play_options import autosave_due as _ww_autosave_due
