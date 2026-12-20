from functools import wraps
from math import isfinite, trunc
from copy import deepcopy
KEY = 'ww_weekly_reward_carry'
INTEGER_FIELDS = {'experience', 'courage', 'empathy', 'compassion', 'intelligence'}

def active(game):
    return getattr(game, '_ww_weekly_loop_enabled', False) is True and (not getattr(game, '_ww_weekly_turn_processing', False))

def validate(value):
    if not isinstance(value, dict) or set(value) != {'schema', 'remainders'} or type(value['schema']) is not int or (value['schema'] != 1):
        raise ValueError('Unknown weekly reward carry schema')
    rows = value['remainders']
    if not isinstance(rows, dict) or any((not isinstance(k, str) or type(v) is not int or (not -3 <= v <= 3) for k, v in rows.items())):
        raise ValueError('Invalid weekly reward remainder')
    return deepcopy(value)

def carry(owner, key, monthly):
    value = getattr(owner, '_ww_weekly_reward_carry', None)
    value = validate(value) if value is not None else dict(schema=1, remainders={})
    numerator = value['remainders'].get(key, 0) + monthly
    applied = trunc(numerator / 4)
    value['remainders'][key] = numerator - applied * 4
    owner._ww_weekly_reward_carry = value
    return applied

def delta(game, actor, field, value):
    if not active(game):
        return value
    from .social import FIELDS
    if field in FIELDS:
        raise ValueError('Weekly relationship effects require rewards.apply')
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError('Invalid action reward')
    if field not in INTEGER_FIELDS:
        return value / 4
    current = getattr(actor, field)
    monthly = int(current + value) - int(current)
    if field == 'experience':
        maximum = actor.experience_levels_range['master'][1]
        if current >= maximum:
            carry(actor, field, 0)
            if value > 0:
                actor._ww_weekly_reward_carry['remainders'][field] = 0
                return 0
            if actor._ww_weekly_reward_carry['remainders'][field] > 0:
                actor._ww_weekly_reward_carry['remainders'][field] = 0
    return carry(actor, field, monthly)

def amount(game, value):
    return value / 4 if active(game) else value

def _bounded_clan_effect(game, key, value, read_value, maximum, apply_value):
    if not active(game):
        return apply_value(value)
    if type(value) is not int:
        raise ValueError('Invalid weekly Clan reputation effect')
    clan = game.clan
    current = read_value()
    state = getattr(clan, '_ww_weekly_reward_carry', None)
    state = validate(state) if state is not None else dict(schema=1, remainders={})
    remainder = state['remainders'].get(key, 0)
    if current >= maximum and remainder > 0 or (current <= 0 and remainder < 0):
        state['remainders'][key] = 0
    clan._ww_weekly_reward_carry = state
    if current >= maximum and value > 0 or (current <= 0 and value < 0):
        clan._ww_weekly_reward_carry['remainders'][key] = 0
        return apply_value(0)
    applied = carry(clan, key, value)
    result = apply_value(applied)
    remainder = clan._ww_weekly_reward_carry['remainders'][key]
    current = read_value()
    if current >= maximum and remainder > 0 or (current <= 0 and remainder < 0):
        clan._ww_weekly_reward_carry['remainders'][key] = 0
    return result

def reputation(game, function, value):
    return _bounded_clan_effect(game, 'outsider_reputation', value, lambda: game.clan.reputation, 100, function)

def clan_relations(game, function, other_clan, value):
    if not active(game):
        return function(other_clan, value)
    name = getattr(other_clan, 'name', None)
    matches = [clan for clan in game.clan.all_other_clans if getattr(clan, 'name', None) == name]
    if not isinstance(name, str) or not name or len(matches) != 1 or (matches[0] is not other_clan):
        raise ValueError('Weekly Clan relations need an unambiguous neighboring Clan')
    return _bounded_clan_effect(game, 'clan_relations:' + name, value, lambda: int(other_clan.relations), 30, lambda amount: function(other_clan, amount))

def apply(game, actor, field, value):
    from wilder_worlds_core.mediation_replies import observe as _observe_mediation
    _observe_mediation(actor, field)
    from . import social
    if active(game) and field in social.FIELDS:
        from integration.core_features.abilities import mediation_delta
        return social.apply(actor, field, mediation_delta(actor, field, value))
    setattr(actor, field, getattr(actor, field) + delta(game, actor, field, value))

def scene_apply(game, actor, field, value):
    if getattr(game, '_ww_weekly_scene_reward', False):
        return apply(game, actor, field, value)
    if value != 0:
        setattr(actor, field, getattr(actor, field) + value)

def scene_call(game, function, *args, **kwargs):
    previous = getattr(game, '_ww_weekly_scene_reward', False)
    game._ww_weekly_scene_reward = active(game)
    try:
        return function(*args, **kwargs)
    finally:
        game._ww_weekly_scene_reward = previous

def install_scene(owner, game):
    original = owner.handle_scene_effects

    @wraps(original)
    def apply(*args, **kwargs):
        return scene_call(game, original, *args, **kwargs)
    owner.handle_scene_effects = apply

def install_patrol(owner, game):
    original = owner._handle_herbs

    @wraps(original)
    def herbs(*args, **kwargs):
        return herb_scope(game, original, *args, **kwargs)
    owner._handle_herbs = herbs

def restore(owner, data):
    owner._ww_weekly_reward_carry = validate(data[KEY]) if KEY in data else None

def save(owner, data):
    value = getattr(owner, '_ww_weekly_reward_carry', None)
    if value is not None:
        data[KEY] = validate(value)
    return data

def herb_scope(game, function, *args, **kwargs):
    previous = getattr(game, '_ww_weekly_herb_reward', False)
    game._ww_weekly_herb_reward = active(game)
    try:
        return function(*args, **kwargs)
    finally:
        game._ww_weekly_herb_reward = previous

def herb_remainder(game):
    if not getattr(game, '_ww_weekly_herb_reward', False):
        return None
    prefix = f'herb:{game.clan.herb_supply.active_key}:'
    state = getattr(game.clan, '_ww_weekly_reward_carry', None) or {}
    return sum((value for key, value in state.get('remainders', {}).items() if key.startswith(prefix)))

def install_herbs(owner, game):
    original = owner.handle_found_herbs_outcomes

    @wraps(original)
    def found(supply, found_herbs=None):
        if active(game) and getattr(game, '_ww_weekly_herb_reward', False) and found_herbs:
            scaled = {}
            outside = getattr(supply, '_mc_outside_group', lambda: None)()
            group = getattr(supply, 'active_key', 'default')
            for herb, count in found_herbs.items():
                if type(count) is not int or count < 0:
                    raise ValueError('Invalid patrol herb amount')
                if outside is not None:
                    count = max(1, round(count / supply.HERB_OUTSIDER_DIVISOR))
                value = carry(game.clan, 'herb:' + str(group) + ':' + herb, count)
                if value:
                    scaled[herb] = value
            found_herbs = scaled
            previous = getattr(game, '_ww_weekly_herb_pre_scaled', False)
            game._ww_weekly_herb_pre_scaled = True
            try:
                return original(supply, found_herbs)
            finally:
                game._ww_weekly_herb_pre_scaled = previous
        return original(supply, found_herbs)
    owner.handle_found_herbs_outcomes = found
