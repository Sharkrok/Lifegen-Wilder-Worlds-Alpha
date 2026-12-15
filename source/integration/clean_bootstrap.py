from wilder_worlds_core import Expansion, build_runtime

def install(game, selected=()):
    if hasattr(game, '_wilder_worlds_runtime'):
        raise RuntimeError('Wilder Worlds Core was initialized twice')
    game._wilder_worlds_runtime = build_runtime([], [], {})
    game._wilder_worlds_build = {'mode': 'native-preview', 'expansions': list(selected)}
    return game._wilder_worlds_runtime

def install_cat(owner, game):
    selected = game._wilder_worlds_build['expansions']
    if not set(selected) <= {'the-warriors-path', 'colors-of-the-clans', 'interwoven-fates', 'beyond-the-borders', 'a-thousand-moons', 'echoes-of-the-clans', 'beneath-silverpelt', 'echoes-and-embers'}:
        raise RuntimeError('Unsupported native component preview')
    import random
    from scripts.event_class import Single_Event

    def training(core):
        from expansions.the_warriors_path import register_assessments, register_training, register_duty, register_import_review
        from scripts.cat.skills import Skill, SkillPath

        def readiness():
            from scripts.clan_package.settings import get_clan_setting
            from scripts.game_structure import constants
            return dict(fixed_age=get_clan_setting('12_moon_graduation'), minimum_age=constants.CONFIG['graduation']['min_graduating_age'])
        register_assessments(core, owner=owner, rng=random, event_factory=Single_Event, readiness=readiness)
        register_duty(core, owner=owner, event_factory=Single_Event)
        register_import_review(core)
        register_training(core, owner=owner, skill_factory=Skill, drills=(('Sparring', SkillPath.FIGHTER), ('Footwork', SkillPath.RUNNER), ('Ambush', SkillPath.AMBUSHER), ('Brawling', SkillPath.BRAWLER), ('Climbing', SkillPath.CLIMBER)), skill_labels=Skill.short_strings)

    def colours(core):
        from expansions.colors_of_the_clans.automatic import new_cat as newborn
        from expansions.colors_of_the_clans import register_rules
        from expansions.colors_of_the_clans.births import validate_parents
        from expansions.colors_of_the_clans.finish_generation import assign
        register_rules(core)
        core.provide('colors-of-the-clans', 'colors-of-the-clans.native-birth', lambda cat, pelt_provided=False: newborn(cat, game, owner, pelt_provided=pelt_provided))
        core.provide('colors-of-the-clans', 'colors-of-the-clans.validate-parents', lambda ids: validate_parents(ids, owner))
        core.provide('colors-of-the-clans', 'colors-of-the-clans.new-coat-finish', lambda cat: assign(cat, game, owner))

    def interwoven(core):
        from expansions.interwoven_fates import register_rules
        register_rules(core)

    def territory(core):
        from expansions.beyond_the_borders.territory_native import register
        register(core, owner=owner, game=game)

    def echoes(core):
        from expansions.echoes_of_the_clans.native import register
        register(core, owner=owner, game=game, rng=random, event_factory=Single_Event)

    def silverpelt(core):
        from expansions.beneath_silverpelt.native import register
        register(core, owner=owner, game=game, rng=random, event_factory=Single_Event)

    def embers(core):
        from expansions.echoes_and_embers import register_mentorship
        from wilder_worlds_core.life_events import brook_record_life
        from scripts.cat.enums import CatGroup
        from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value
        register_mentorship(core, owner=owner, game=game, dark_group=CatGroup.DARK_FOREST, record=brook_record_life, get_saved=lambda: switch_get_value(Switch.saved_clan), set_saved=lambda value: switch_set_value(Switch.saved_clan, value))

    def lifespan(core):
        from expansions.a_thousand_moons import register_history, register_lifespan, register_import_review
        from expansions.a_thousand_moons.native_save_policy import register as register_save_policy
        register_history(core, owner=owner)
        register_lifespan(core, rng=random)
        register_save_policy(core, game=game, owner=owner)
        register_import_review(core, game=game)
    game._wilder_worlds_runtime = build_runtime(selected, [Expansion(key) for key in selected], {'the-warriors-path': training, 'colors-of-the-clans': colours, 'interwoven-fates': interwoven, 'beyond-the-borders': territory, 'a-thousand-moons': lifespan, 'echoes-of-the-clans': echoes, 'beneath-silverpelt': silverpelt, 'echoes-and-embers': embers})
    if 'beneath-silverpelt' in game._wilder_worlds_runtime.selected:
        from expansions.beneath_silverpelt.medical import install as install_physical_care
        install_physical_care(owner, game)
        if 'beyond-the-borders' in game._wilder_worlds_runtime.selected:
            from expansions.beyond_the_borders.journey_resources import install as install_journey_resources
            install_journey_resources(owner, game)
    if 'a-thousand-moons' in game._wilder_worlds_runtime.selected:
        from expansions.a_thousand_moons.grief_history import install as install_grief_history
        if 'echoes-of-the-clans' in game._wilder_worlds_runtime.selected:
            from expansions.echoes_of_the_clans.death_news import known_episode
            knowledge = lambda recipient, cause, tag: known_episode(recipient, cause, tag, game)
        else:
            knowledge = lambda recipient, cause, tag: True
        install_grief_history(owner, game, known_episode=knowledge)
    if 'interwoven-fates' in game._wilder_worlds_runtime.selected:
        from expansions.interwoven_fates.native import install as install_partnerships
        install_partnerships()

def new_cat(cat, game, loading_cat=False, *, pelt_provided=False):
    if loading_cat:
        return
    capability = 'colors-of-the-clans.native-birth'
    if getattr(game, 'clan', None) and capability in game._wilder_worlds_runtime.capabilities:
        game._wilder_worlds_runtime.get(capability)(cat, pelt_provided=pelt_provided)
    capability = 'colors-of-the-clans.new-coat-finish'
    if not pelt_provided and (not getattr(cat, 'faded', False)) and (not getattr(cat, 'example', False)) and (capability in game._wilder_worlds_runtime.capabilities):
        game._wilder_worlds_runtime.get(capability)(cat)

def install_health_presentation(cls, game):
    selected = game._wilder_worlds_runtime.selected
    if 'a-thousand-moons' not in selected:
        return
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from expansions.a_thousand_moons.recovery_notices import install
    if 'echoes-of-the-clans' in selected:
        from expansions.echoes_of_the_clans.death_news import known_episode, known_memory
        known = lambda cat, cause, tag: known_episode(cat, cause, tag, game) and known_episode(game.clan.your_cat, cause, tag, game)
        known_loss = lambda cat, row: known_memory(cat, row, Cat, game) and known_memory(game.clan.your_cat, row, Cat, game)
    else:
        known = lambda cat, cause, tag: True
        known_loss = lambda cat, row: True
    from integration.quarter_moon.clock import Calendar
    install(cls, owner=Cat, known_episode=known, event_factory=Single_Event, known_loss=known_loss, current_tick=lambda: Calendar.load(game.clan.age, getattr(game.clan, '_ww_weekly_clock', None)).tick)

def pre_new_cat(game, parent1, parent2, loading_cat=False):
    if loading_cat or not getattr(game, 'clan', None):
        return
    capability = 'colors-of-the-clans.validate-parents'
    if capability in game._wilder_worlds_runtime.capabilities:
        game._wilder_worlds_runtime.get(capability)([parent1, parent2])

def can_promote(cat, new_rank, game, *, background=False):
    if not _ww_specialist_permitted(cat, new_rank, game):
        return False
    runtime = game._wilder_worlds_runtime
    capability = 'the-warriors-path.promotion-assessment'
    if capability not in runtime.capabilities:
        return True
    gate = runtime.get(capability)
    return gate(cat, new_rank, game, background=True) if background else gate(cat, new_rank, game)
from wilder_worlds_core.specialist_roles import permitted as _ww_specialist_permitted
