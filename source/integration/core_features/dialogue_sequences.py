
from copy import deepcopy
from functools import wraps

FIELD='saved_dialogue_sequence'
KEY='ww_dialogue_sequences'
STORIES={
    'twoleg_trap':(
        ('neurotic_general_SQ45~1',{'r_c:0':'teacher'},0),
        ('neurotic_general_SQ45~2',{'r_c:0':'teacher'},1)),
    'missed_checkup':(
        ('neurotic_gen_connected_SQ1~1',{'r_c:0':'provider'},0),
        ('neurotic_gen_connected_SQ1~2',{'r_c:0':'provider'},1),
        ('neurotic_gen_connected_SQ1~3',{'r_c:0':'provider'},1)),
    'acorn_prank':(
        ('about_silly_SQ2~1',{'r_c:0':'suspect'},0),
        ('about_silly_SQ2~2',{'r_c:0':'witness','r_c:1':'suspect'},1)),
    'reckless_games':(
        ('about_assertive_SQ1~1',{'r_c:0':'first','r_c:1':'second'},0),
        ('about_assertive_SQ1~2',{'r_c:0':'first','r_c:1':'second'},'moon'),
        ('about_assertive_SQ1~3',{'r_c:0':'first','r_c:1':'second'},1))}


def declaration(story,step):
    return {'story':story,'step':step,'scene':STORIES[story][step-1][0]}


def specification(value):
    if not isinstance(value,dict) or set(value)!={'story','step','scene'}:return None
    story,step=value.get('story'),value.get('step')
    if not isinstance(story,str) or story not in STORIES or type(step) is not int or not 1<=step<=len(STORIES[story]):return None
    return (story,step,STORIES[story][step-1]) if value==declaration(story,step) else None


def now(game):
    from .dialogue_saved_context import clock
    value=clock(game)
    if not valid_clock(value):raise ValueError('Invalid connected conversation clock')
    return value


def valid_clock(value):
    return (isinstance(value,list) and len(value)==2 and value[0] in ('week','moon')
            and type(value[1]) is int and value[1]>=0)


def elapsed(first,last,minimum):
    if not valid_clock(first) or not valid_clock(last) or first[0]!=last[0] or last[1]<first[1]:return False
    if minimum=='moon':return last[1]//(4 if last[0]=='week' else 1)>first[1]//(4 if first[0]=='week' else 1)
    return type(minimum) is int and last[1]-first[1]>=minimum


def active(cat,game,registry):
    from .dialogue_saved_context import away
    return (cat is not None and registry.get(str(cat.ID)) is cat and not cat.dead
            and not cat.faded and cat.in_camp and _current_member(cat, game) and not away(game,cat))


def record(game,player,speaker,story):

    beginning=speaker.history.beginning
    if beginning is None:return None
    if not isinstance(beginning,dict):return False
    if KEY not in beginning:return None
    root=beginning[KEY]
    if not isinstance(root,dict):return False
    if str(player.ID) not in root:return None
    personal=root[str(player.ID)]
    if not isinstance(personal,dict):return False
    if story not in personal:return None
    row=personal[story]
    expected=dict(schema=1,clan=str(game.clan.name),group=str(player.status.group_ID),player=str(player.ID),speaker=str(speaker.ID),story=story)
    if not isinstance(row,dict) or set(row)!=set(expected)|{'events'} or any(type(row.get(k)) is not type(v) or row.get(k)!=v for k,v in expected.items()):return False
    events=row['events']
    if not isinstance(events,list) or not 1<=len(events)<=len(STORIES[story]):return False
    previous={};stamp=None;current=now(game)
    for step,event in enumerate(events,1):
        scene,roles,minimum=STORIES[story][step-1]
        if not isinstance(event,dict) or set(event)!={'scene','step','clock','actors'} or type(event['step']) is not int or event['step']!=step or event['scene']!=scene:return False
        if not elapsed(event['clock'],current,0) or stamp is not None and not elapsed(stamp,event['clock'],minimum):return False
        actors=event['actors']
        if not isinstance(actors,dict) or set(actors)!=set(roles.values()) or not all(isinstance(v,str) and v for v in actors.values()):return False
        if len(set(actors.values())|{str(player.ID),str(speaker.ID)})!=len(actors)+2:return False
        if any(actors.get(k)!=v for k,v in previous.items()):return False
        previous=actors;stamp=event['clock']
    return row


def pins_for(spec,game,player,speaker,registry,pins):
    if specification(spec) is None or player is not game.clan.your_cat or player is speaker:return None
    if not active(player,game,registry) or not active(speaker,game,registry) or player.status.group_ID!=speaker.status.group_ID:return None
    story,step,(_,roles,minimum)=specification(spec);prior=record(game,player,speaker,story)
    if prior is False or (step==1 and prior is not None) or (step>1 and (prior is None or len(prior['events'])!=step-1)):return None
    result=dict(pins or {})
    if step>1:
        last=prior['events'][-1]
        if not elapsed(last['clock'],now(game),minimum):return None
        for role,semantic in roles.items():
            identifier=last['actors'].get(semantic)
            if identifier is None:continue
            actor=registry.get(identifier)
            if not active(actor,game,registry) or role in result and result[role] is not actor:return None
            result[role]=actor
    return result


def selected(spec,actors,game,registry):
    if specification(spec) is None or not isinstance(actors,dict):return False
    _,_,(_,roles,_)=specification(spec)
    expected={'y_c','t_c'}|set(roles)
    return (set(actors)==expected and len({str(c.ID) for c in actors.values()})==len(expected)
            and all(active(c,game,registry) for c in actors.values()))


def advance(spec,actors,game,registry):

    if not selected(spec,actors,game,registry):return False
    player,speaker=actors['y_c'],actors['t_c'];pins=pins_for(spec,game,player,speaker,registry,actors)
    if pins is None or any(actors.get(k) is not v for k,v in pins.items()):return False
    story,step,(scene,roles,_)=specification(spec);prior=record(game,player,speaker,story)
    row=deepcopy(prior) if prior is not None else dict(schema=1,clan=str(game.clan.name),group=str(player.status.group_ID),player=str(player.ID),speaker=str(speaker.ID),story=story,events=[])
    row['events'].append(dict(scene=scene,step=step,clock=now(game),actors={semantic:str(actors[role].ID) for role,semantic in roles.items()}))
    beginning=speaker.history.beginning
    if beginning is None:beginning={};speaker.history.beginning=beginning
    root=beginning.setdefault(KEY,{})
    root.setdefault(str(player.ID),{})[story]=row
    return True


def install_selector(module):
    if getattr(module,'_ww_dialogue_sequences',False):return
    native=module.choose_random_cats
    @wraps(native)
    def choose(*args,**kwargs):
        values=[kwargs.get(name,args[i] if len(args)>i else default) for i,(name,default) in enumerate((('cats_block',None),('rel_block',None),('your_cat',None),('the_cat',None),('cat_dict',None),('key','')))]
        cats_block,rel_block,your_cat,the_cat,cat_dict,key=values
        block=(cats_block or {}).get('y_c',{})
        if FIELD not in block:return native(*args,**kwargs)
        from scripts.game_structure import game
        try:
            spec=block[FIELD];pins=pins_for(spec,game,your_cat,the_cat,module.Cat.all_cats,cat_dict)
            if pins is None:return {}
            result=native(cats_block,rel_block,your_cat,the_cat,pins,key)
            return result if selected(spec,result,game,module.Cat.all_cats) and all(result.get(k) is v for k,v in pins.items()) else {}
        except (AttributeError,TypeError,ValueError,KeyError,OSError):return {}
    module.choose_random_cats=choose;module._ww_dialogue_sequences=True


def install_screen(owner):
    if getattr(owner,'_ww_dialogue_sequences',False):return
    native_begin,native_use=owner.screen_switches,owner.on_use
    @wraps(native_begin)
    def begin(self,*args,**kwargs):
        self._ww_sequence_display=None
        result=native_begin(self,*args,**kwargs)
        previous=getattr(self,'_ww_sequence_display',None)
        spec=getattr(self,'chosen_text_value',{}).get('cats',{}).get('y_c',{}).get(FIELD)
        if specification(spec) is not None and self.chosen_text_key==spec['scene']:
            from scripts.game_structure import game
            actors=dict(self.cat_dict)
            if _same_display(previous, spec, actors, now(game)):
                return result
            self._ww_sequence_display=dict(spec=deepcopy(spec),actors=actors,clock=now(game),seen=set(),committed=False,
                identities={role:(str(cat.ID),str(cat.status.group_ID),str(cat.status.rank)) for role,cat in actors.items()})
        return result
    @wraps(native_use)
    def use(self,*args,**kwargs):
        result=native_use(self,*args,**kwargs);state=getattr(self,'_ww_sequence_display',None)
        if not state or state['committed'] or self.current_scene!='intro':return result
        try:
            from scripts.game_structure import game
            from scripts.cat.cats import Cat
            spec=state['spec'];frames=self.text_frames[self.text_index]
            if (self.chosen_text_key!=spec['scene'] or now(game)!=state['clock']
                    or self.cat_dict!=state['actors'] or len(self.texts)!=len(self.chosen_text_value['intro'])
                    or any(state['identities'][r]!=(str(c.ID),str(c.status.group_ID),str(c.status.rank)) for r,c in self.cat_dict.items())):return result
            if frames and self.frame_index>=len(frames)-1:state['seen'].add(self.text_index)
            if state['seen']==set(range(len(self.texts))) and self.text_index==len(self.texts)-1:
                state['committed']=advance(spec,self.cat_dict,game,Cat.all_cats)
        except (AttributeError,KeyError,TypeError,ValueError,OSError):pass
        return result
    owner.screen_switches,owner.on_use=begin,use;owner._ww_dialogue_sequences=True


def _current_member(cat, game):
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from .dialogue_saved_context import member

    group = current_group(game.clan.your_cat, game.clan)
    return member(cat, group)


def _same_display(previous, spec, actors, clock):
    if not isinstance(previous, dict):
        return False
    identities = {role: (str(cat.ID), str(cat.status.group_ID), str(cat.status.rank))
                  for role, cat in actors.items()}
    seen = previous.get('seen')
    return (previous.get('spec') == spec and previous.get('actors') == actors
            and previous.get('clock') == clock and previous.get('identities') == identities
            and isinstance(seen, set) and all(type(index) is int and index >= 0 for index in seen)
            and type(previous.get('committed')) is bool)


_install_sequence_screen = install_screen


def install_screen(owner):
    if getattr(owner, '_ww_dialogue_sequences', False):
        return
    _install_sequence_screen(owner)
    native_save = owner.display_change_save

    @wraps(native_save)
    def save(self, *args, **kwargs):
        state = native_save(self, *args, **kwargs)
        if isinstance(state, dict) and isinstance(state.get('talk', {}).get('fields'), dict):
            state['talk']['fields']['_ww_sequence_display'] = getattr(self, '_ww_sequence_display', None)
        return state

    owner.display_change_save = save
