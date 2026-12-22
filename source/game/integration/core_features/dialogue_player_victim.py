
from contextvars import ContextVar
from functools import wraps

FIELD='known_player_murder_victim'
_CACHE=ContextVar('ww_dialogue_known_player_victim',default=None)

def victims(player,speaker,game,registry):
    if (player is None or speaker is None or player is speaker
            or player is not getattr(getattr(game,'clan',None),'your_cat',None)
            or any(getattr(cat,'faded',False) or registry.get(str(getattr(cat,'ID',None))) is not cat for cat in (player,speaker))):return frozenset()
    from .dialogue_completed_murder import supported_cases
    from .dialogue_shunning_binding import known
    return frozenset(case.victim for case in supported_cases(player,game.clan,registry) if known(speaker,case,game.clan))

def matches(victim,player,speaker,game,registry):
    if (player is None or speaker is None or player is speaker
            or player is not getattr(getattr(game,'clan',None),'your_cat',None)
            or any(cat is None or getattr(cat,'faded',False)
                or registry.get(str(getattr(cat,'ID',None))) is not cat for cat in (victim,player,speaker))):return False
    cache=_CACHE.get();key=(str(getattr(player,'ID',None)),str(getattr(speaker,'ID',None)))
    if cache is None:return str(victim.ID) in victims(player,speaker,game,registry)
    if key not in cache:cache[key]=victims(player,speaker,game,registry)
    return str(victim.ID) in cache[key]

RECENT_ROLE = 'recent_case_role'


def recent_target(role, player, speaker, game, registry):
    # The Clan keeps the last attempt for six moons, including refusals.
    from .murders import identifier
    clan = getattr(game, 'clan', None)
    row = getattr(clan, 'murdered', None)
    if (not isinstance(row, dict) or player is None or speaker is None or speaker is player
            or getattr(clan, 'your_cat', None) is not player):
        return None
    moon, age = row.get('moon'), getattr(clan, 'age', None)
    if type(moon) is not int or type(age) is not int or moon < 0 or not 0 <= age - moon < 6:
        return None
    actor, target = identifier(row.get('murderer')), identifier(row.get('victim'))
    victim = registry.get(target)
    if not actor or not target or actor == target or registry.get(actor) is not player:
        return None
    if any(cat is None or getattr(cat, 'faded', False)
           or registry.get(identifier(getattr(cat, 'ID', None))) is not cat
           for cat in (player, speaker, victim)):
        return None
    if identifier(player.ID) != actor or identifier(victim.ID) != target:
        return None
    helper = row.get('accomplice')
    if not isinstance(helper, (list, tuple)) or len(helper) != 2 or type(helper[1]) is not bool:
        return None
    if helper[1] and identifier(helper[0]) in (None, actor, target):
        return None
    if role == 'accomplice':
        if not helper[1] or identifier(helper[0]) != identifier(speaker.ID):
            return None
    elif role not in ('survivor', 'victim') or victim is not speaker:
        return None
    if row.get('success') is False:
        if role == 'victim' or getattr(victim, 'dead', None) is not False:
            return None
    elif row.get('success') is True:
        if role == 'survivor' or getattr(victim, 'dead', None) is not True:
            return None
        from .dialogue_completed_murder import supported_cases
        if not any(case.victim == target and case.moon == moon
                   for case in supported_cases(player, clan, registry)):
            return None
    else:
        return None
    return victim


def install(module):
    if getattr(module,'_ww_known_player_victim_binding',False):return
    native_choose,native_validate=module.choose_random_cats,module._validate_cat
    @wraps(native_validate)
    def validate(role,blocks,possible,your_cat,the_cat):
        spec=blocks.get(role,{})
        if RECENT_ROLE in spec:
            from scripts.game_structure import game
            if role != 't_c' or recent_target(
                    spec[RECENT_ROLE], your_cat, the_cat, game, module.Cat.all_cats) is None:
                return []
        if FIELD not in spec:return native_validate(role,blocks,possible,your_cat,the_cat)
        mode=spec[FIELD]
        if (mode is not True and mode!='historical') or not role.startswith('r_c:') or not role[4:].isdigit():return []
        from scripts.game_structure import game
        if blocks.get('t_c', {}).get(RECENT_ROLE) == 'accomplice':
            # A confession must name the victim of this particular incident.
            target = recent_target('accomplice', your_cat, the_cat, game, module.Cat.all_cats)
            if target is None or not target.dead:
                return []
            possible = [cat for cat in possible if cat is target]
        if mode=='historical':


            result=[]
            for cat in possible:
                if not matches(cat,your_cat,the_cat,game,module.Cat.all_cats):continue
                revised=dict(spec)
                if 'residence' not in revised and cat.dead:revised['residence']=['any']
                if 'group' not in revised:
                    revised['group']=[cat.status.group] if cat.status.group else ['none']
                    if cat.status.is_other_clancat:revised['group'].append('other_clan')
                shadow=dict(blocks);shadow[role]=revised
                result.extend(native_validate(role,shadow,[cat],your_cat,the_cat))
            return result
        result=native_validate(role,blocks,possible,your_cat,the_cat)
        return [cat for cat in result if matches(cat,your_cat,the_cat,game,module.Cat.all_cats)]
    @wraps(native_choose)
    def choose(*args,**kwargs):
        token=_CACHE.set({})
        try:return native_choose(*args,**kwargs)
        finally:_CACHE.reset(token)
    module._validate_cat,module.choose_random_cats=validate,choose
    module._ww_known_player_victim_binding=True
