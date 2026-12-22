"""Accidental water stories need significant water and an appropriate actor."""
from copy import copy,deepcopy
from functools import wraps
import re

TRAITS={'clumsy','excitable','bouncy','playful','childish','impulsive','oblivious','adventurous','troublesome'}
BODIES={'river','lake','sea','ocean','large_pool','channel'}


def kind(event):
    if getattr(event,'event_id','')=='gen_misc_failedmurder7':return 'river'
    text=str(getattr(event,'text_template',getattr(event,'text',''))).lower()
    if not re.search(r'\bdrown(?:s|ed|ing)?\b(?![- ]place| out)|fall(?:s|ing)? into|fell into|slip|stumbl|tumbl|swept|wash(?:ed)? away',text):return None
    if re.search(r'\b(?:rivers?|streams?|rapids|riverbanks?|shallows)\b',text):return 'river'
    if re.search(r'\b(?:ocean|sea|tide|surf|waves)\b',text):return 'sea'
    if 'lake' in text:return 'lake'
    return 'any' if 'drown' in text else None


def accidental(event):
    return getattr(event,'event_id','')=='gen_misc_failedmurder7' or not any('murder' in str(t) for t in getattr(event,'sub_type',()))


def victim(event,main,other):
    if getattr(event,'event_id','')=='gen_misc_failedmurder7':return other
    text=str(getattr(event,'text_template',getattr(event,'text',''))).lower()
    return other if re.search(r'r_c.{0,35}(?:falls|fell|slips|stumbles|tumbles|drowns)',text) else main


def fits(cat):
    if cat is None or cat.dead:return False
    rank=str(getattr(cat.status.rank,'value',cat.status.rank))
    return rank in ('warrior','apprentice') and str(cat.personality.trait).lower() in TRAITS


def compatible(required,body):return required=='any' or required==body or required=='sea' and body=='ocean'


def home_water(clan):
    biome=str(getattr(clan,'biome','')).lower();camp=str(getattr(clan,'camp_bg',''))
    # Native Forest/camp3 is the authored stream camp. A generic forest or
    # a drinking well/spring does not imply a river deep enough for this story.
    bodies={'river'} if biome=='forest' and camp=='camp3' else {'sea'} if biome=='beach' else set()
    for source in (getattr(clan,'significant_water',()) or ()):
        if isinstance(source,dict) and source.get('significant') is True and source.get('kind') in BODIES:bodies.add(source['kind'])
    return bodies


def context(event,cat,game):
    required=kind(event)
    if required is None:return ''
    if cat is None:return None
    group=str(getattr(getattr(cat,'status',None),'group_ID','1'))
    territory=game.clan
    if group!='1':
        territory=next((c for c in game.clan.all_other_clans if str(c.group_ID)==group),None)
    if territory is not None:
        override=getattr(game.clan,'override_biome',None) if group=='1' else None
        same_place=not override or str(override).lower()==str(getattr(territory,'biome','')).lower()
        if same_place and any(compatible(required,body) for body in home_water(territory)):return ''
    saved=(getattr(game,'_poi_state',None) or {}).get('borders',{}).get('landscape',{}).get('groups',{}).get(group,{})
    if group!='1' and saved.get('biome')=='beach' and compatible(required,'sea'):return ''
    if any(source.get('significant') is True and compatible(required,source.get('kind')) for source in (saved.get('significant_water',[]) or []) if isinstance(source,dict)):return '' 
    # A visit exception must be the actual current-week participant and site,
    # explicitly supplied by its producer; historical proximity isn't enough.
    receipt=getattr(event,'_ww_water_visit',None)
    if not isinstance(receipt,dict):return None
    from integration.quarter_moon.clock import Calendar
    now=Calendar.load(game.clan.age,getattr(game.clan,'_ww_weekly_clock',None)).tick
    state=getattr(game,'_poi_state',None) or {};site=state.get('sites',{}).get(receipt.get('site'),{})
    if site.get('significant_water') is not True or not compatible(required,site.get('water_body')):return None
    if not any(str(row.get('cat'))==str(cat.ID) and row.get('tick')==now for row in site.get('visits',())):return None
    return str(site.get('name','the water source'))


def allowed(event,main,other,game):
    if kind(event) is None:return True
    cat=victim(event,main,other)
    return (not accidental(event) or fits(cat)) and context(event,cat,game) is not None


def install_filter(module):
    if getattr(module,'_ww_water_filter',False):return
    original=module.filter_events
    @wraps(original)
    def filtered(possible_events,main_cat,random_cat,other_clan,*args,**kwargs):
        from scripts.game_structure import game
        kept=[];water=False
        for event in possible_events:
            if kind(event) is not None:
                water=True
                actor=victim(event,main_cat,random_cat)
                if actor is not None and not allowed(event,main_cat,random_cat,game):continue
            kept.append(event)
        if water:
            weighted=[]
            for event in kept:
                view=copy(event);actor=victim(event,main_cat,random_cat)
                apprentice=kind(event) is not None and accidental(event) and actor is not None and str(getattr(actor.status.rank,'value',actor.status.rank))=='apprentice'
                view.weight=max(event.weight*4+1,round(event.weight*4*1.15)) if apprentice else event.weight*4;weighted.append(view)
            kept=weighted
        result=original(kept,main_cat,random_cat,other_clan,*args,**kwargs)
        event,other=result
        return result if event is None or allowed(event,main_cat,other,game) else (None,other)
    module.filter_events=filtered;module._ww_water_filter=True


def install_execute(cls):
    if cls.__dict__.get('_ww_water_execute',False):return
    original=cls.execute_event
    @wraps(original)
    def execute(self,*args,**kwargs):
        from scripts.game_structure import game
        main=getattr(self,'main_cat',None);other=getattr(self,'random_cat',None)
        if kind(self) is not None and not allowed(self,main,other,game):return None
        place=context(self,victim(self,main,other),game) if kind(self) is not None else ''
        start=len(game.cur_events_list);result=original(self,*args,**kwargs)
        if place:
            from html import escape
            for event in game.cur_events_list[start:]:event.text='The patrol is visiting '+escape(place)+'. '+event.text
        return result
    cls.execute_event=execute;cls._ww_water_execute=True
