
from functools import wraps


def normalize(block,negative_tags):
    tags=block.get('rank')
    if not isinstance(tags,(list,tuple)) or not tags or not all(isinstance(t,str) and t in negative_tags for t in tags):
        return block
    revised=dict(block)
    revised['rank']=[*tags,'any']
    return revised


def install(module):
    if getattr(module,'_ww_rank_exclusion_binding',False):return
    names={str(rank) for rank in module.CatRank}
    names|={name.replace(' ','_') for name in names}
    negative_tags=frozenset(prefix+name for name in names for prefix in ('not_','-'))
    native=module.__filter_rank
    @wraps(native)
    def rank(block,cat):
        result = native(normalize(block,negative_tags),cat)
        if not result:
            return result
        tags=block.get('rank',())
        if 'any' not in tags and any(t in tags for t in ('df_trainee','not_df_trainee')):
            ordinary=[t for t in tags if t in names]
            if ordinary:
                return native(dict(block,rank=ordinary),cat)
        return result
    module.__filter_rank=rank
    module._ww_rank_exclusion_binding=True
