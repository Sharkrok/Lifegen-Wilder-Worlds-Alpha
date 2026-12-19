
from functools import wraps

FIELD = 'ancestral_dream_of_speaker'
HISTORY = 'brook_prophecy_history'
GUIDANCE = '. The ancestor helps them distinguish a remembered fear from a reliable clue to '


def targets(speaker, game, registry):

    try:
        if (speaker is None or registry.get(str(speaker.ID)) is not speaker
                or speaker.dead or speaker.faded or game.clan is None
                or type(game.clan.age) is not int or type(speaker.moons) is not int
                or speaker.moons < 1):
            return set()
        rows=(speaker.history.beginning or {}).get(HISTORY, [])
        if not isinstance(rows,list):return set()
        result=set();speaker_id=str(speaker.ID)
        for row in rows:
            if not isinstance(row,dict) or row.get('kind')!='dream_patrol':continue
            moon=row.get('moon');ids=row.get('ids');names=row.get('names');text=row.get('text')
            if (type(moon) is not int or moon < 0 or not game.clan.age-speaker.moons <= moon <= game.clan.age
                    or not isinstance(ids,list) or len(ids)!=2 or ids[0]!=speaker_id
                    or not isinstance(ids[1],str) or ids[1]==speaker_id
                    or ('names' in row and not isinstance(names,dict)) or not isinstance(text,str)):
                continue
            target=registry.get(ids[1])
            if target is None or target.faded:continue



            one,two=(names.get(speaker_id),names.get(ids[1])) if names is not None else (str(speaker.name),str(target.name))
            if not isinstance(one,str) or not one or not isinstance(two,str) or not two:continue
            prefix=one+' walks beneath the stars with '+two+GUIDANCE


            if not text.startswith(prefix) or not text.endswith('.') or len(text)<=len(prefix)+1:continue
            other=(target.history.beginning or {}).get(HISTORY, [])
            if not isinstance(other,list) or row not in other:continue
            result.add(ids[1])
        return result
    except (AttributeError,KeyError,TypeError,ValueError,OSError):
        return set()


def install(module):
    if getattr(module,'_ww_ancestral_dream_memory',False):return
    from . import dialogue_saved_context
    native_offscreen=dialogue_saved_context.offscreen_role
    def past_reference(role,blocks):
        spec=blocks.get(role,{})
        return (role.startswith('r_c:') and role[4:].isdigit()
                and spec.get(FIELD) is True and spec.get('residence')==['any'])
    @wraps(native_offscreen)
    def offscreen(role,blocks):


        return past_reference(role,blocks) or native_offscreen(role,blocks)
    native=module._validate_cat
    native_dead=module.__filter_dead
    @wraps(native_dead)
    def dead(spec,cat):
        if spec.get(FIELD) is True and spec.get('residence')==['any'] and not cat.dead:


            revised=dict(spec);revised.pop('residence')
            return native_dead(revised,cat)
        return native_dead(spec,cat)
    @wraps(native)
    def validate(abbrev,blocks,possible,your_cat,the_cat):
        result=native(abbrev,blocks,possible,your_cat,the_cat)
        spec=blocks.get(abbrev,{})
        if FIELD not in spec:return result
        if not past_reference(abbrev,blocks):return []
        from scripts.game_structure import game
        registry=module.Cat.all_cats
        known=targets(the_cat,game,registry)
        return [cat for cat in result if registry.get(str(cat.ID)) is cat and str(cat.ID) in known]
    module._validate_cat=validate
    module.__filter_dead=dead
    dialogue_saved_context.offscreen_role=offscreen
    module._ww_ancestral_dream_memory=True
