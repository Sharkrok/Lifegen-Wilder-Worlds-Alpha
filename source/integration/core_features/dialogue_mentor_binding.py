
from contextvars import ContextVar
from functools import wraps

_PAIRS=ContextVar('ww_dialogue_current_mentor_pairs',default=())


def current_pair(mentor,pupil):
    status=getattr(pupil,'status',None)
    rank=getattr(status,'rank',None)
    apprentices=getattr(mentor,'apprentice',())
    return (mentor is not pupil and getattr(rank,'is_any_apprentice_rank',lambda:False)()
        and getattr(pupil,'mentor',None)==str(mentor.ID)
        and isinstance(apprentices,(list,tuple,set)) and str(pupil.ID) in apprentices)


def pairs(relationships):
    result=[]
    for row in relationships or ():
        if not isinstance(row,dict):continue
        tags=row.get('relationship',())
        if 'mentor/app' not in tags and 'app/mentor' not in tags:continue
        for first in row.get('cats_from',()):
            for second in row.get('cats_to',()):
                if first==second:continue
                if 'mentor/app' in tags:result.append((first,second))
                if 'app/mentor' in tags:result.append((second,first))
    return tuple(result)


def install(module):
    if getattr(module,'_ww_current_mentor_binding',False):return
    native_choose,native_check=module.choose_random_cats,module.__check_valid
    @wraps(native_check)
    def valid(to_role,to_cat,from_role,from_cat,*args,**kwargs):
        actors={to_role:to_cat,from_role:from_cat}
        for mentor_role,pupil_role in _PAIRS.get():
            if mentor_role in actors and pupil_role in actors:
                if not current_pair(actors[mentor_role],actors[pupil_role]):return False
        return native_check(to_role,to_cat,from_role,from_cat,*args,**kwargs)
    @wraps(native_choose)
    def choose(cats_block=None,rel_block=None,your_cat=None,the_cat=None,cat_dict=None,key=''):
        token=_PAIRS.set(pairs(rel_block))
        try:return native_choose(cats_block,rel_block,your_cat,the_cat,cat_dict,key)
        finally:_PAIRS.reset(token)
    module.__check_valid=valid;module.choose_random_cats=choose
    module._ww_current_mentor_binding=True
