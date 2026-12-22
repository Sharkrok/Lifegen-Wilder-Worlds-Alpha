"""Saved-case shunning speech, public family reactions and bound victim links."""
from collections import Counter
from contextvars import ContextVar
from functools import wraps
from html import escape
import json
from .murders import cases,identifier

KEY='brook_murder_reactions'
SEVERITY={'grieving':6,'condemning':5,'wary':4,'conflicted':3,'relieved':2,'loyal':1}
DELTAS={'grieving':(-35,-40,-30,-25),'loyal':(0,-3,0,-3),'condemning':(-25,-30,-20,-25),
        'conflicted':(-8,-18,-10,-12),'relieved':(0,-8,-3,-5),'wary':(-12,-20,-12,-15)}
STATS=('like','trust','comfort','respect')
_CACHE=ContextVar('ww_shunning_cases',default=None)


def member(cat):
    status=getattr(cat,'status',None)
    return (not cat.dead and not getattr(cat,'faded',False) and str(getattr(status,'group_ID',None))=='1'
        and getattr(status,'alive_in_player_clan',False) and not status.is_lost() and not status.is_exiled())


def saved_cases(killer,clan,registry):
    if registry.get(str(killer.ID)) is not killer:return ()
    cache=_CACHE.get();cache={} if cache is None else cache
    key=str(killer.ID)
    if key not in cache:
        histories={i:getattr(getattr(c,'history',None),'murder',None) for i,c in registry.items()
            if c is not None and str(getattr(c,'ID',None))==i}
        rows=[r for r in cases(histories) if r.killer==key and r.victim!=key
            and type(clan.age) is int and r.moon is not None and r.moon<=clan.age]
        # Keep the native insertion order for ordinary killer-side histories;
        # append any independently saved victim-side cases afterwards.
        order={};counts=Counter()
        history=getattr(getattr(killer,'history',None),'murder',None)
        raw=history.get('is_murderer',[]) if isinstance(history,dict) else []
        for row in raw if isinstance(raw,list) else ():
            if not isinstance(row,dict):continue
            victim=identifier(row.get('victim'));moon=row.get('moon')
            if victim is None or type(moon) is not int or moon<0:continue
            counts[victim,moon]+=1;order[victim,moon,counts[victim,moon]]=len(order)
        cache[key]=tuple(sorted(rows,key=lambda r:order.get((r.victim,r.moon,r.occurrence),len(order))))
    return cache[key]


def matching_record(record,case,clan):
    return (isinstance(record,dict) and identifier(record.get('killer'))==case.killer
        and identifier(record.get('victim'))==case.victim and type(record.get('crime_moon')) is int
        and record['crime_moon']==case.moon and type(record.get('learned_moon')) is int
        and type(record.get('occurrence',1)) is int and record.get('occurrence',1)==case.occurrence
        and case.moon<=record['learned_moon']<=clan.age and isinstance(record.get('reaction'),str) and record['reaction'] in SEVERITY
        and isinstance(record.get('changes'),dict)
        and set(record['changes'])==set(STATS)
        and all(type(v) in (int,float) and -100<=v<=100 for v in record['changes'].values()))


def records_of(observer):
    beginning=getattr(getattr(observer,'history',None),'beginning',None)
    value=beginning.get(KEY,{}) if isinstance(beginning,dict) else {}
    return value if isinstance(value,dict) else {}


def known(observer,case,clan):
    if (str(observer.ID) in case.aware or str(observer.ID)==case.killer
            or any(matching_record(r,case,clan) for r in records_of(observer).values())):
        return True
    from scripts.cat.cats import Cat
    return _scoped_crime.public_case_known(observer, case, clan, Cat.all_cats)


def public_family(one,two):
    from .family_visibility import DisplayGraph,display_edges
    from .journal import journal_path
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    cache=_CACHE.get();cache={} if cache is None else cache
    if 'public_graph' not in cache:cache['public_graph']=DisplayGraph(Cat.all_cats,display_edges(Cat.all_cats),journal_path(game).parent)
    def parents(cat):
        view=cache['public_graph'].resolve(str(cat.ID))
        return () if view is None else (view.parent1,view.parent2,*view.adoptive_parents)
    first={str(i) for i in parents(one) if i is not None}
    second={str(i) for i in parents(two) if i is not None}
    return (str(two.ID) in {str(i) for i in one.mate} or str(two.ID) in first
        or str(one.ID) in second or bool(first&second))


def feelings(observer,killer,victim):
    rel=observer.relationships.get(killer.ID);vr=observer.relationships.get(victim.ID)
    return (float(getattr(rel,'like',0)),float(getattr(rel,'trust',0)),float(getattr(vr,'like',0)),
        float(getattr(vr,'romance',0)),public_family(observer,victim),
        str(observer.personality.trait).lower() in ('righteous','compassionate','benevolent','empathetic'))


def classify(values):
    like,trust,vlike,vrom,family,principled=values
    if vlike>=50 or vrom>=40 or family and vlike>-30:return 'grieving'
    if like>=55 and trust>=25 and vlike<=-30 and not principled:return 'loyal'
    if like<=-30 or principled:return 'condemning'
    if like>=55 and trust>=25:return 'conflicted'
    if vlike<=-40:return 'relieved'
    return 'wary'


def reactions(killer,victim,clan,owner):
    if _CACHE.get() is not None:return _reactions(killer,victim,clan,owner)
    token=_CACHE.set({})
    try:return _reactions(killer,victim,clan,owner)
    finally:_CACHE.reset(token)


def _reactions(killer,victim,clan,owner):
    if killer is None or victim is None or owner.all_cats.get(str(killer.ID)) is not killer:return
    for case in saved_cases(killer,clan,owner.all_cats):
        if case.victim!=str(victim.ID):continue
        key=case.killer+'|'+case.victim+'|'+str(case.moon)
        if case.occurrence>1:key+='|'+str(case.occurrence)
        for observer in tuple(owner.all_cats.values()):
            if observer.ID in (killer.ID,victim.ID) or not _scoped_crime.present_member(observer,clan) or not known(observer,case,clan):continue
            beginning=observer.history.beginning
            if not isinstance(beginning,dict):continue
            records=beginning.setdefault(KEY,{})
            if not isinstance(records,dict) or key in records:continue
            reaction=classify(feelings(observer,killer,victim));delta=dict(zip(STATS,DELTAS[reaction]))
            rel=observer.relationships.get(killer.ID)
            if rel is None:rel=observer.create_one_relationship(killer)
            for field,amount in delta.items():setattr(rel,field,max(-100,min(100,getattr(rel,field,0)+amount)))
            records[key]=dict(killer=case.killer,victim=case.victim,victim_name=str(victim.name),
                crime_moon=case.moon,learned_moon=clan.age,reaction=reaction,changes=delta)
            if case.occurrence>1:records[key]['occurrence']=case.occurrence


def faded_data(game,identifier_):
    from wilder_worlds_core.faded_dialogue import identity
    return identity(game.clan,identifier_)


def resolve(owner,game,identifier_):
    cat=owner.all_cats.get(identifier_)
    if cat is not None and not getattr(cat,'faded',False):return cat
    if faded_data(game,identifier_) is None:return None
    cat=owner.fetch_cat(identifier_)
    return cat if cat is not None and str(cat.ID)==identifier_ and getattr(cat,'faded',False) else None


def spoken_reaction(record,values):
    like,trust,vlike,vrom,family,principled=values;old=record['reaction']
    valid={'grieving':vlike>=40 or vrom>=40 or family and vlike>-30,
        'loyal':like>=50 and trust>=20 and vlike<=-30 and not principled,
        'condemning':like<=-30 or trust<=0 or principled,
        'conflicted':like>=20 and not principled,
        'relieved':vlike<=-40 and like>-30 and not principled,
        'wary':classify(values)=='wary'}
    return old if valid[old] else classify(values)


def lines(reaction,trust):
    return {
        'grieving':['I care about r_c:0. How can you expect me to look at you the same way?', 'What happened to r_c:0 still hurts.'],
        'condemning':['Whatever you thought of r_c:0, killing them was wrong.',
            'I cannot trust you after what happened to r_c:0.' if trust<=0 else 'What happened to r_c:0 was wrong.'],
        'wary':['What happened to r_c:0 frightens me.', 'I need some distance. I do not know what to think of you now.'],
        'conflicted':['You are still important to me. That does not make what happened to r_c:0 easy to accept.',
            'I care about you, but I need time to understand what happened.'],
        'relieved':["I don't like r_c:0. I still worry about what you did.",
            'I have complicated feelings about what happened to r_c:0.'],
        'loyal':['I still care about you, even with what happened to r_c:0.',
            'Come sit with me. The others do not get to decide who I care about.']}[reaction]


def automatic(dialogue,clan,owner,rng,flirt,react):
    from scripts.game_structure import game
    dialogue._ww_shun_binding=None
    killer,observer=dialogue.you,dialogue.cat
    if (flirt or killer is not clan.your_cat or owner.all_cats.get(str(killer.ID)) is not killer
            or owner.all_cats.get(str(observer.ID)) is not observer or not _scoped_crime.shared_shunning(killer,observer,clan) or observer.dead):return None
    token=_CACHE.set({})
    try:
        from .dialogue_completed_murder import supported_cases
        current=supported_cases(killer,clan,owner.all_cats)
        _CACHE.get()[str(killer.ID)]=current
        targets={}
        for case in current:
            if case.victim not in targets:targets[case.victim]=resolve(owner,game,case.victim)
        for victim in targets.values():
            if victim is not None:react(killer,victim,clan,owner)
        eligible=[]
        for record in records_of(observer).values():
            case=next((c for c in current if matching_record(record,c,clan) and known(observer,c,clan)),None)
            if case is not None:eligible.append((record,case))
        if not eligible or not automatic_chance(rng):return None
        from wilder_worlds_core.shunning_talk import select_case
        choice=select_case(eligible,observer,killer,game,SEVERITY)
        if choice is None:return None
        record,case=choice
        victim=targets.get(case.victim)
        if victim is None:
            # A missing cat record cannot supply a name or a profile identity.
            chosen=rng.choice(['I need some distance after what happened.','I am still trying to understand what happened.'])
        else:
            values=feelings(observer,killer,victim)
            reaction=spoken_reaction(record,values)
            chosen=rng.choice(lines(reaction,values[1]))
            dialogue._ww_shun_binding=dict(cat=victim,clan=str(clan.name),case=(case.killer,case.victim,case.moon),
                                           occurrence=case.occurrence,reaction=reaction)
        cats={'y_c':{},'t_c':{'knows_player_murder':True}}
        if victim is not None:cats['r_c:0']={}
        return 'brook_individual_shunning',{'intro':[chosen],'cats':cats}
    finally:_CACHE.reset(token)


def install_dialogue(cls,game):
    if getattr(cls,'_ww_shun_victim_binding',False):return
    native=cls.choose_dialogue
    @wraps(native)
    def choose(self,*args,**kwargs):
        result=native(self,*args,**kwargs)
        if result[0]=='brook_individual_shunning':
            binding=getattr(self,'_ww_shun_binding',None)
            if binding is not None:self.cat_dict['r_c:0']=binding['cat']
        return result
    cls.choose_dialogue=choose;cls._ww_shun_victim_binding=True


def reference(screen,cat,game):
    binding=getattr(getattr(screen,'dialogue_class',None),'_ww_shun_binding',None)
    return (isinstance(binding,dict) and binding.get('cat') is cat and binding.get('clan')==str(game.clan.name)
        and getattr(cat,'faded',False) and faded_data(game,str(cat.ID)) is not None)


def follow_faded(screen,identifier_,game):
    from wilder_worlds_core.faded_dialogue import follow
    return follow(screen,identifier_,game)


def close_faded(screen):
    window=getattr(screen,'_ww_faded_reference_window',None)
    if window is not None:window.kill()
    screen._ww_faded_reference_window=None


from wilder_worlds_core import dialogue_crime as _scoped_crime


def automatic_chance(rng):
    return rng.random() < .45


def install_scoped_dialogue(owner, game):
    if getattr(owner, '_ww_scoped_shunning_dialogue', False):
        return
    native = owner.choose_dialogue

    @wraps(native)
    def choose(self, possible_dialogue, flirt=False):
        from scripts.game_structure.game.switches import Switch, switch_get_value
        if not flirt and switch_get_value(Switch.talk_category) == 'talk':
            import random
            from scripts.cat.cats import Cat
            result = automatic(self, game.clan, Cat, random, flirt, reactions)
            if result is not None:
                self.cat_dict = {'y_c': self.you, 't_c': self.cat}
                binding = getattr(self, '_ww_shun_binding', None)
                if binding is not None:
                    self.cat_dict['r_c:0'] = binding['cat']
                return result
        return native(self, possible_dialogue, flirt)

    owner.choose_dialogue = choose
    owner._ww_scoped_shunning_dialogue = True
