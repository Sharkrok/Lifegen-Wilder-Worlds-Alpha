
from contextvars import ContextVar
from functools import wraps
_PAIRS=ContextVar('ww_dialogue_df_mentor_pairs',default=())
def current_pair(mentor,pupil):
    return (mentor is not pupil and getattr(pupil,'joined_df',False) is True
            and getattr(pupil,'df_mentor',None)==str(mentor.ID)
            and isinstance(getattr(mentor,'df_apprentices',None),(list,tuple,set))
            and str(pupil.ID) in mentor.df_apprentices)
def pairs(rows):
    result=[]
    for row in rows or ():
        if not isinstance(row,dict):continue
        tags=row.get('relationship',())
        if 'df mentor/df app' not in tags and 'df app/df mentor' not in tags:continue
        for first in row.get('cats_from',()):
            for second in row.get('cats_to',()):
                if first==second:continue
                if 'df mentor/df app' in tags:result.append((first,second))
                if 'df app/df mentor' in tags:result.append((second,first))
    return tuple(result)
def install(module):
    if getattr(module,'_ww_current_df_mentor_binding',False):return
    native_choose,native_check=module.choose_random_cats,module.__check_valid
    @wraps(native_check)
    def valid(to_role,to_cat,from_role,from_cat,*args,**kwargs):
        actors={to_role:to_cat,from_role:from_cat}
        for mentor,pupil in _PAIRS.get():
            if mentor in actors and pupil in actors and not current_pair(actors[mentor],actors[pupil]):return False
        return native_check(to_role,to_cat,from_role,from_cat,*args,**kwargs)
    @wraps(native_choose)
    def choose(*args,**kwargs):
        rows=kwargs.get('rel_block',args[1] if len(args)>1 else None);token=_PAIRS.set(pairs(rows))
        try:return native_choose(*args,**kwargs)
        finally:_PAIRS.reset(token)
    module.__check_valid,module.choose_random_cats=valid,choose
    module._ww_current_df_mentor_binding=True
