"""Four-effect social budgets retain progress lost to native neutral snapping.

Each directed relationship/stat has its own budget. Native setters still decide
visible tiers. After four effects the budget closes, matching one full native
effect for four identical inputs. External assignments and clipping end a budget
so unrelated lunar events and saturated rewards cannot be banked or overwritten.
"""
from copy import deepcopy
from functools import wraps
from math import isfinite

KEY='ww_weekly_social_progress'
FIELDS={'like','respect','comfort','trust','romance'}


def number(value):return type(value) in (int,float) and isfinite(value)


def validate(actor,value):
    if (not isinstance(value,dict) or set(value)!={'schema','from','to','fields'}
            or type(value['schema']) is not int or value['schema']!=1
            or value['from']!=actor.cat_from.ID or value['to']!=actor.cat_to.ID
            or not isinstance(value['fields'],dict) or not set(value['fields'])<=FIELDS):
        raise ValueError('Invalid weekly relationship progress identity or schema')
    for field,row in value['fields'].items():
        low=0 if field=='romance' else -100
        if (not isinstance(row,dict) or set(row) not in ({'base','total','count','observed'}, {'base','total','count','observed','base_neutral'})
                or 'base_neutral' in row and type(row['base_neutral']) is not bool
                or type(row['count']) is not int or not 1<=row['count']<=3
                or any(not number(row[key]) for key in ('base','total','observed'))
                or not low<=row['base']<=100 or not low<=row['observed']<=100
                or row['observed']!=getattr(actor,field)):
            raise ValueError('Invalid weekly relationship progress value')
    return deepcopy(value)


def apply(actor,field,value):
    if field not in FIELDS or not number(value):raise ValueError('Invalid weekly social effect')
    state=getattr(actor,'_ww_weekly_social',None)
    if value==0 and (state is None or field not in state['fields']):return
    state=validate(actor,state) if state is not None else dict(
        schema=1,**{'from':actor.cat_from.ID,'to':actor.cat_to.ID},fields={})
    row=state['fields'].get(field,dict(base=getattr(actor,field),total=0,count=0,
                                     base_neutral=field not in actor.no_longer_neutral))
    total=row['total']+value
    proposed=row['base']+total/4
    if not number(proposed):raise ValueError('Weekly social effect overflow')
    previous=getattr(actor,'_ww_weekly_social_applying',False)
    observed=getattr(actor,field)
    history=list(actor.no_longer_neutral)
    base_neutral=row.get('base_neutral',field not in history)
    actor._ww_weekly_social_applying=True
    try:
        # Evaluate the cumulative fraction from this budget's original native
        # value. Installed gain multipliers must see that original delta once,
        # rather than multiply corrections against last week's visible value.
        setattr(actor,'_'+field,row['base'])
        actor.no_longer_neutral=[item for item in history if item!=field] if base_neutral else list(history)
        setattr(actor,field,proposed)
    except BaseException:
        setattr(actor,'_'+field,observed)
        actor.no_longer_neutral=history
        raise
    finally:actor._ww_weekly_social_applying=previous
    count=row['count']+1
    low=0 if field=='romance' else -100
    visible=getattr(actor,field)
    if count==4 or proposed<low or proposed>100 or visible==100 and total>0 or visible==low and total<0:
        state['fields'].pop(field,None)
    else:
        state['fields'][field]=dict(base=row['base'],total=total,count=count,observed=visible,base_neutral=base_neutral)
    actor._ww_weekly_social=state if state['fields'] else None


def restore(actor,data):
    state=validate(actor,data[KEY]) if KEY in data else None
    if state is not None:
        from scripts.cat_relations.enums import RelType
        history=data.get('no_longer_neutral')
        if not isinstance(history,list) or any(item not in FIELDS-{'romance'} for item in history):
            raise ValueError('Invalid weekly relationship tier history')
        actor.no_longer_neutral=[RelType(item) for item in history]
    actor._ww_weekly_social=state


def save(actor,data):
    state=getattr(actor,'_ww_weekly_social',None)
    if state is not None:data[KEY]=validate(actor,state)
    return data


def install(owner):
    for field in FIELDS:
        prop=getattr(owner,field)
        def setter(actor,value,field=field,original=prop.fset):
            original(actor,value)
            if not getattr(actor,'_ww_weekly_social_applying',False):
                state=getattr(actor,'_ww_weekly_social',None)
                if state is not None:
                    state['fields'].pop(field,None)
                    if not state['fields']:actor._ww_weekly_social=None
        setattr(owner,field,prop.setter(setter))
    original=owner.to_dict
    @wraps(original)
    def encode(actor):return save(actor,original(actor))
    owner.to_dict=encode
