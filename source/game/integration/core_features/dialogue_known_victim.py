
from contextvars import ContextVar
from functools import wraps

FIELD='known_speaker_murder_victim'
_CACHE=ContextVar('ww_dialogue_known_victim',default=None)

def matches(victim,player,speaker,game,registry):
    if (any(cat is None or getattr(cat,'faded',False) for cat in (victim,player,speaker))
            or player is not getattr(getattr(game,'clan',None),'your_cat',None)
            or speaker is player or any(registry.get(str(getattr(cat,'ID',None))) is not cat
                                       for cat in (player,speaker,victim))):return False
    cache=_CACHE.get();cache={} if cache is None else cache
    key=(str(player.ID),str(speaker.ID))
    if key not in cache:
        from .dialogue_shunning_binding import known
        from .dialogue_completed_murder import supported_cases
        cache[key]=frozenset(row.victim for row in supported_cases(speaker,game.clan,registry)
                             if known(player,row,game.clan))
    return str(victim.ID) in cache[key]

def install(module):
    from .dialogue_player_victim import install as install_player_victims
    install_player_victims(module)
    if getattr(module,'_ww_known_victim_binding',False):return
    native_choose,native_validate=module.choose_random_cats,module._validate_cat
    @wraps(native_validate)
    def validate(role,blocks,possible,your_cat,the_cat):
        result=native_validate(role,blocks,possible,your_cat,the_cat);spec=blocks.get(role,{})
        if FIELD not in spec:return result
        if spec[FIELD] is not True:return []
        from scripts.game_structure import game
        return [cat for cat in result if matches(cat,your_cat,the_cat,game,module.Cat.all_cats)]
    @wraps(native_choose)
    def choose(*args,**kwargs):
        token=_CACHE.set({})
        try:return native_choose(*args,**kwargs)
        finally:_CACHE.reset(token)
    module._validate_cat,module.choose_random_cats=validate,choose
    module._ww_known_victim_binding=True



def offscreen_role(alias, blocks):
    if not alias.startswith('r_c:') or not alias[4:].isdigit():
        return False
    spec = blocks.get(alias, {})
    if not isinstance(spec, dict):
        return False
    player = spec.get('known_player_murder_victim')
    return (spec.get(FIELD) is True or player is True or player == 'historical'
            or spec.get('focus_cat') is True)
