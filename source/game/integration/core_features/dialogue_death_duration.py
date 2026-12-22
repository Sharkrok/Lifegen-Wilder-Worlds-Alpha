
from functools import wraps

def install(module):
    if getattr(module,'_ww_unbounded_dialogue_death_duration',False):return
    native=module.__filter_dead
    @wraps(native)
    def dead(block,cat):
        limits=block.get('min_max_dead_moons')
        if isinstance(limits,(list,tuple)) and len(limits)==2 and limits[1]==-1:
            if limits[0]>cat.dead_for:return False
            remaining=dict(block);del remaining['min_max_dead_moons']
            return native(remaining,cat)
        return native(block,cat)
    module.__filter_dead=dead
    module._ww_unbounded_dialogue_death_duration=True
