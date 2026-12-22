
from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from .murders import cases,identifier
from .dialogue_shunning_binding import known

META='_ww_unknown_murder_victim'
_CACHE=ContextVar('ww_focus_dialogue_cache',default=None)


def resolve(value,registry):
    if value is None:return True,None
    if type(value) in (str,int):
        cat=registry.get(str(value));return cat is not None,cat
    cat=registry.get(str(getattr(value,'ID',None)))
    return cat is value,cat if cat is value else None


def unknown_victim(game,registry,speaker):
    try:return _unknown_victim(game,registry,speaker)
    except (AttributeError,TypeError,ValueError,KeyError,OSError):return None


def _unknown_victim(game,registry,speaker):
    clan=game.clan
    if clan.focus!='unknown_murder' or registry.get(str(getattr(speaker,'ID',None))) is not speaker:return None
    valid,cat=resolve(clan.focus_cat,registry)
    if not valid or cat is None or not cat.dead or cat.faded or not _same_current_clan(cat,clan):return None
    if type(clan.age) is not int:return None
    deaths=cat.history.died_by
    if not isinstance(deaths,list) or not deaths:return None
    death=deaths[-1]
    if not isinstance(death,dict) or type(death.get('moon')) is not int or not 0<=death['moon']<=clan.age:return None
    cache=_CACHE.get();cache={} if cache is None else cache
    if 'cases' not in cache:
        cache['cases']=cases({i:c.history.murder for i,c in registry.items() if str(c.ID)==i})
    matching=[r for r in cache['cases'] if r.victim==str(cat.ID) and r.moon==death['moon']]
    if len(matching)!=1:return None
    case=matching[0];involved=identifier(death.get('involved'))
    from .dialogue_completed_murder import supported_cases
    supported_key=('supported',case.killer)
    if supported_key not in cache:
        cache[supported_key]=supported_cases(registry.get(case.killer),clan,registry)
    if case not in cache[supported_key]:return None
    if involved is not None and involved!=case.killer:return None
    if involved is None and sum(isinstance(d,dict) and d.get('moon')==case.moon for d in deaths)!=1:return None
    if known(speaker,case,clan):return None
    return cat


def install_selector(module):
    if getattr(module,'_ww_focus_identity_binding',False):return
    native_choose,native_validate=module.choose_random_cats,module._validate_cat
    @wraps(native_validate)
    def validate(role,blocks,possible,your_cat,the_cat):
        spec=blocks.get(role,{})
        if 'focus_cat' not in spec:return native_validate(role,blocks,possible,your_cat,the_cat)
        from scripts.game_structure import game
        flag=spec['focus_cat']
        if type(flag) is not bool:return []
        valid,focused=resolve(game.clan.focus_cat,module.Cat.all_cats)
        if not valid or flag and focused is None:return []
        if flag and game.clan.focus=='unknown_murder' and unknown_victim(game,module.Cat.all_cats,the_cat) is not focused:return []
        selected=[c for c in possible if (c is focused)==flag]
        revised=dict(spec);revised.pop('focus_cat')
        if flag and focused.dead and 'residence' not in spec:
            if unknown_victim(game,module.Cat.all_cats,the_cat) is not focused:return []
            revised['residence']=['any']
        shadow=dict(blocks);shadow[role]=revised
        return native_validate(role,shadow,selected,your_cat,the_cat)
    @wraps(native_choose)
    def choose(*args,**kwargs):
        token=_CACHE.set({}) if _CACHE.get() is None else None
        try:return native_choose(*args,**kwargs)
        finally:
            if token is not None:_CACHE.reset(token)
    module._validate_cat,module.choose_random_cats=validate,choose
    module._ww_focus_identity_binding=True


def install_dialogue(owner,game):
    if getattr(owner,'_ww_unknown_murder_case_binding',False):return
    native_load,native_choose=owner.load_texts,owner.choose_dialogue
    @wraps(native_load)
    def load(self):
        data=native_load(self)
        if game.clan.focus!='unknown_murder':return data
        from scripts.cat.cats import Cat
        from scripts.game_structure.localization import load_lang_resource
        keys=load_lang_resource('lifegen_talk/focuses/unknown_murder.json').keys()
        victim=unknown_victim(game,Cat.all_cats,self.cat)
        result=dict(data)
        for key in keys:
            if key not in result:continue
            if victim is None:result.pop(key)
            else:
                result[key]=deepcopy(result[key]);result[key][META]=[str(victim.ID),victim.history.died_by[-1]['moon']]
        return result
    @wraps(native_choose)
    def choose(self,possible_dialogue,*args,**kwargs):
        from scripts.cat.cats import Cat
        from scripts.game_structure.localization import load_lang_resource
        token=_CACHE.set({})
        try:
            keys=load_lang_resource('lifegen_talk/focuses/unknown_murder.json').keys()
            targeted={k for k,b in possible_dialogue.items() if k in keys or META in b}
            victim=unknown_victim(game,Cat.all_cats,self.cat) if targeted else None
            stamp=[str(victim.ID),victim.history.died_by[-1]['moon']] if victim is not None else None
            prepared={}
            for key,block in possible_dialogue.items():
                if key not in targeted:prepared[key]=block;continue
                if stamp is None or META in block and block[META]!=stamp:continue
                prepared[key]=dict(block);prepared[key][META]=stamp
            key,block=native_choose(self,prepared,*args,**kwargs)
            if key in prepared and META in prepared[key]:block=prepared[key]
            return key,block
        finally:_CACHE.reset(token)
    owner.load_texts,owner.choose_dialogue=load,choose
    owner._ww_unknown_murder_case_binding=True



def _same_current_clan(victim, world):
    from wilder_worlds_core.hearing_jurisdiction import current_group
    player = getattr(world, 'your_cat', None)
    group = current_group(player, world) if player is not None else None
    return group is not None and str(victim.status.get_last_living_group()) == group
