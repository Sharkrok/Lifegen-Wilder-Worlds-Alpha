"""Read explicit player murder history and the speaking cat's saved knowledge."""
from contextvars import ContextVar
from functools import wraps

FIELD='knows_player_murder'
SPEAKER_FIELD='knows_speaker_murder'
_CACHE=ContextVar('ww_dialogue_murder_context',default=None)


def known_to(viewer,game,registry):
    player=getattr(getattr(game,'clan',None),'your_cat',None)
    if (player is None or registry.get(str(player.ID)) is not player
            or registry.get(str(viewer.ID)) is not viewer):return False
    cache=_CACHE.get()
    if cache is None:cache={}
    key=('player',str(player.ID))
    from .dialogue_shunning_binding import known
    from .dialogue_completed_murder import supported_cases
    if key not in cache:
        cache[key]=supported_cases(player,game.clan,registry)
    return any(known(viewer,row,game.clan) for row in cache[key])


def speaker_known_to(viewer,speaker,game,registry):
    player=getattr(getattr(game,'clan',None),'your_cat',None)
    if (player is None or speaker is player
            or registry.get(str(player.ID)) is not player
            or registry.get(str(getattr(speaker,'ID',None))) is not speaker
            or registry.get(str(getattr(viewer,'ID',None))) is not viewer):return False
    cache=_CACHE.get()
    if cache is None:cache={}
    key=('speaker',str(speaker.ID))
    from .dialogue_shunning_binding import known
    from .dialogue_completed_murder import supported_cases
    if key not in cache:cache[key]=supported_cases(speaker,game.clan,registry)
    return any(known(viewer,row,game.clan) for row in cache[key])


def install(module):
    if getattr(module,'_ww_dialogue_murder_binding',False):return
    native_choose,native_validate=module.choose_random_cats,module._validate_cat
    @wraps(native_validate)
    def validate(abbrev,blocks,possible,your_cat,the_cat):
        result=native_validate(abbrev,blocks,possible,your_cat,the_cat)
        spec=blocks.get(abbrev,{})
        fields=[field for field in (FIELD,SPEAKER_FIELD) if field in spec]
        if not fields:return result
        if any(spec[field] is not True for field in fields):return []
        from scripts.game_structure import game
        if your_cat is not getattr(game.clan,'your_cat',None):return []
        anchor=your_cat if abbrev=='y_c' else the_cat if abbrev=='t_c' else None
        if anchor is not None:result=[cat for cat in result if cat is anchor]
        if FIELD in fields:result=[cat for cat in result if known_to(cat,game,module.Cat.all_cats)]
        if SPEAKER_FIELD in fields:result=[cat for cat in result if speaker_known_to(cat,the_cat,game,module.Cat.all_cats)]
        return result
    @wraps(native_choose)
    def choose(*args,**kwargs):
        token=_CACHE.set({})
        try:return native_choose(*args,**kwargs)
        finally:_CACHE.reset(token)
    module._validate_cat,module.choose_random_cats=validate,choose
    module._ww_dialogue_murder_binding=True
