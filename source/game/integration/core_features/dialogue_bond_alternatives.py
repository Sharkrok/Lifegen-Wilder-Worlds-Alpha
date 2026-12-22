
from functools import wraps
FIELD='relationship_any'
ALLOWED=frozenset({'adoptive siblings','siblings','mates','parent/child'})

def prepare(rows,player,speaker,registry):
    if not isinstance(rows,list):return None
    revised=[]
    for row in rows:
        if not isinstance(row,dict):return None
        if FIELD not in row:revised.append(row);continue
        if (not isinstance(row,dict) or set(row)!={'cats_from','cats_to','relationship',FIELD}
                or row['cats_from']!=['t_c'] or row['cats_to']!=['y_c']
                or not isinstance(row['relationship'],list) or not all(isinstance(t,str) for t in row['relationship'])):return None
        choices=row[FIELD]
        if (not isinstance(choices,list) or not choices or any(not isinstance(t,str) or t not in ALLOWED for t in choices)
                or len(choices)!=len(set(choices))):return None
        if (player is None or speaker is None or player is speaker
                or registry.get(str(player.ID)) is not player or registry.get(str(speaker.ID)) is not speaker):return None
        from .dialogue_family_binding import matches
        match=next((tag for tag in choices if (str(player.ID) in speaker.mate if tag=='mates' else matches(tag,speaker,player))),None)
        if match is None:return None
        revised.append(dict(cats_from=row['cats_from'],cats_to=row['cats_to'],relationship=row['relationship']+[match]))
    return revised

def install(module):
    if getattr(module,'_ww_bond_alternatives',False):return
    native=module.choose_random_cats
    @wraps(native)
    def choose(*args,**kwargs):
        rows=kwargs.get('rel_block',args[1] if len(args)>1 else None)
        if not isinstance(rows,list) or not any(isinstance(r,dict) and FIELD in r for r in rows):return native(*args,**kwargs)
        player=kwargs.get('your_cat',args[2] if len(args)>2 else None);speaker=kwargs.get('the_cat',args[3] if len(args)>3 else None)
        try:
            revised=prepare(rows,player,speaker,module.Cat.all_cats)
            if revised is None:return {}
            if 'rel_block' in kwargs:kwargs=dict(kwargs,rel_block=revised)
            else:args=tuple(revised if i==1 else v for i,v in enumerate(args))
            return native(*args,**kwargs)
        except (AttributeError,TypeError,ValueError,KeyError,OSError):return {}
    module.choose_random_cats=choose;module._ww_bond_alternatives=True
