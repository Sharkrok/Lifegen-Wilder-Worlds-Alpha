from .lifespan import MAX_MOONS, SENIOR_START, at_cap
from .lifespan import monthly_old_age_probability as lifespan_probability
from wilder_worlds_core.leader_lives import counter

def monthly_old_age_probability(moons):
    if type(moons) is int and moons == -1:
        return 0.0
    return lifespan_probability(moons)

def configure(constants, game):
    if 'a-thousand-moons' not in game._wilder_worlds_build['expansions']:
        raise RuntimeError('Extended mortality requires explicit expansion selection.')
    settings = constants.CONFIG.get('death_related')
    if not isinstance(settings, dict) or type(settings.get('old_age_death_start')) is not int:
        raise ValueError('Native mortality configuration needs review.')
    if hasattr(constants, '_ww_base_old_age_death_start'):
        raise RuntimeError('Extended mortality was initialized twice.')
    constants._ww_base_old_age_death_start = settings['old_age_death_start']
    settings['old_age_death_start'] = SENIOR_START

def _peaceful_death(cat, game, event_factory, *, terminal):
    leader = cat.status.is_leader
    lives = counter(cat, game) if leader else None
    saved_lives = lives.remaining if leader else 0
    suffix = ' after an exceptionally long life' if terminal else ''
    if leader:
        lives.remaining = 0
        for _ in range(max(0, saved_lives - 1)):
            cat.history.add_death('multi_lives')
    cat.history.add_death('m_c died peacefully of old age' + suffix + '.')
    cat.die()
    if not cat.dead:
        from expansions.beneath_silverpelt.native_protection import returned
        if returned(cat):
            return True
        raise RuntimeError('Native old-age death did not complete; reload the last save.')
    game.cur_events_list.append(event_factory(str(cat.name) + ' has died peacefully of old age' + suffix + '.', ['birth_death'], cat_dict={'m_c': cat}))
    from wilder_worlds_core.event_records import share_death_scene
    share_death_scene(game, game.cur_events_list[-1], [cat])
    return True

def enforce_cap(cat, game, event_factory):
    if cat.dead or cat.moons < 0 or (not at_cap(cat.moons)):
        return False
    return _peaceful_death(cat, game, event_factory, terminal=True)

def after_death_age(moons):
    if type(moons) is not int or moons < -1:
        raise ValueError('Saved biological age needs review')
    return moons + 1 if moons < MAX_MOONS else moons

def outside_old_age(cat, game, event_factory, rng):
    if cat.dead or cat.moons < 0:
        return False
    probability = monthly_old_age_probability(cat.moons)
    if probability <= 0:
        return False
    draw = rng.random()
    if type(draw) not in (int, float) or not 0 <= draw <= 1:
        raise ValueError('The mortality adapter returned an invalid draw.')
    if draw > probability:
        return False
    return _peaceful_death(cat, game, event_factory, terminal=False)
