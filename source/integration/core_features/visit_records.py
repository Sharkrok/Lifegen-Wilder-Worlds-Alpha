
from copy import deepcopy
from . import journal,lesson_support as social
from wilder_worlds_core import knowledge_receipts as core

KEY='ww_visits'
PLACES={'camp':'Camp clearing','sunstone':'Sun-warmed stone','den':'Their den','shade':'A shady spot','my_nest':'Offer a place beside you','patient':'Medicine-den visit'}
PURPOSES={'company':'Company','patrol':'Tell them about your patrol'}


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),sessions={},stories={},kit_memories={},preferences={})


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:old=fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or any(not isinstance(old.get(key),dict) for key in ('receipts','sessions','stories','kit_memories','preferences'))):
        raise ValueError('Saved visits need review. Their records have been preserved.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name)
    from .visit_sources import import_stories,validate_sources
    import_stories(value,game);validate_sources(value,game)
    events=value['receipts']['events'];preferences={}
    for event in sorted(events.values(),key=lambda e:e['sequence']):
        if event['kind']=='sun_preference_stated':
            owner=event['roles']['target'];listener=event['roles']['actor'];meta=event['metadata']
            if meta.get('preference') not in ('sun','shade') or meta.get('speaker_chose_statement') is not True:raise ValueError('A sun preference lost its speaker.')
            pref=preferences.setdefault(owner,dict(preference=meta['preference'],listeners={}))
            if pref['preference']!=meta['preference']:raise ValueError('A saved preference changed without a new decision.')
            pref['listeners'].setdefault(listener,[]).append(event['uid'])
    if preferences!=value['preferences']:raise ValueError('Saved preferences do not match what was actually said.')
    for uid,session in value['sessions'].items():
        base=saved.records.get(uid);inv=events.get(session.get('invitation')) if isinstance(session,dict) else None
        if (not isinstance(session,dict) or session.get('uid')!=uid or session.get('phase') not in ('active','story','rain_offer','closed')
                or not isinstance(session.get('rows'),list) or any(key not in saved.records for key in session['rows'])
                or not isinstance(session.get('commands'),list) or len(set(session['commands']))!=len(session['commands'])
                or base is None or inv is None or inv['kind']!='visit_invitation'
                or inv['roles']!={'actor':session.get('actor'),'target':session.get('target')}
                or inv['clock']!=session.get('clock') or type(session.get('accepted')) is not bool
                or (inv['outcome']=='accepted')!=session['accepted']
                or base.get('social_action')!=dict(action='visit',accepted=session['accepted'],completed=session['accepted'],clock=session['clock'],visit_episode=uid)
                or uid!=journal.digest([social.KEY,session['actor'],session['clock']])):
            raise ValueError('A visit no longer matches its invitation or participants.')
        proof=events.get(session.get('state_proof'))
        snapshot={key:row for key,row in session.items() if key!='state_proof'}
        if proof is None or proof['kind']!='visit_state_committed' or proof['metadata'].get('snapshot')!=snapshot:
            raise ValueError('The saved visit no longer matches its last committed step.')
        for key in session['rows']:
            row=saved.records[key];event=events.get(key)
            if event is None or row.get('roles')!=inv['roles'] or row.get('visit',{}).get('session')!=uid:
                raise ValueError('A visit contains an unrelated dialogue event.')
    for uid,memory in value['kit_memories'].items():
        event=events.get(uid)
        if (not isinstance(memory,dict) or event is None or event['kind']!='kit_play_completed'
                or memory!=event['metadata'] or not all(type(n) is int and 1<=n<6 for n in memory.get('ages',{}).values())
                or len(memory['ages'])!=2 or memory.get('supervisor_age',0)<12):
            raise ValueError('A childhood memory lost its actual play event.')
    if value['stories']:
        from .camp_activities import data as camp_data
        for uid,story in value['stories'].items():
            event=events.get(uid);source=saved.records.get(story.get('source')) if isinstance(story,dict) else None
            resource=camp_data(game,story.get('resource_group','1'))
            native=resource['receipts']['events'].get(story.get('source')) if isinstance(story,dict) else None
            if (event is None or event['kind']!='story_saved' or story!=event['metadata'] or source is None or native is None
                    or native['kind']!='camp_activity_result' or journal.digest(native)!=story.get('source_digest')
                    or set(native['roles'].values())!={story.get('owner'),story.get('listener')}):
                raise ValueError('A saved story lost its firsthand source.')
    linked=[event for event in events.values() if event['kind']=='nursery_work_started']
    if linked:
        from .camp_activities import data as camp_data
        for event in linked:
            meta=event['metadata'];resources=camp_data(game,meta['resource_group'])
            source=resources['receipts']['events'].get(meta.get('camp_receipt'))
            if source is None or source['kind']!='visit_nursery_moss_used' or source['metadata'].get('materials_delta')!={'moss':-1} or journal.digest(source)!=meta.get('camp_digest'):
                raise ValueError('Nursery work lost the moss it actually used.')
    return value


def event(value,game,one,two,kind,metadata=None,*,outcome='completed',sources=(),observers=None):
    return core.record(value['receipts'],kind,{'actor':str(one.ID),'target':str(two.ID)},list(social.clock(game)),outcome,
        [str(one.ID),str(two.ID)] if observers is None else observers,sources=sources,metadata=metadata)


def home(game):
    from .activity_supplies import home as current
    return current(game)


def previous_visits(game,one,two):
    now=list(social.clock(game));result=[]
    for row in social.state(game).records.values():
        action=row.get('social_action',{})
        if (row.get('roles')=={'actor':str(one.ID),'target':str(two.ID)} and action.get('action')=='visit'
                and action.get('accepted') is True and isinstance(action.get('clock'),list)
                and core.tick(action['clock'])<core.tick(now)
                and row.get('uid')==journal.digest([social.KEY,str(one.ID),action['clock']])):result.append(row)
    return result


def remembered_kit_play(value,game,one,two,kind):
    from .visit_sources import remembered
    return remembered(value,game,one,two,kind)


def known_shade_complaints(value,one,two):
    pref=value['preferences'].get(str(two.ID),{})
    if pref.get('preference')!='shade':return 0
    events=value['receipts']['events']
    return len({tuple(events[key]['clock']) for key in pref.get('listeners',{}).get(str(one.ID),[])})


def save_activity_story(game,saved,one,two,row,native):

    if (getattr(game.clan,'_ww_campaign',None) or native['metadata'].get('accepted') is not True
            or not social.willing(one,two,'save_activity_story',list(social.clock(game)),game.clan.name)):return
    value=data(game)
    story=dict(owner=str(two.ID),listener=str(one.ID),source=row['uid'],source_digest=journal.digest(native),
        action=native['metadata']['activity'],facts=deepcopy(native['metadata']['facts']),home=home(game),account=row['text'])
    proof=event(value,game,one,two,'story_saved',story,observers=[str(two.ID)])
    value['stories'][proof['uid']]=story;saved.extra[KEY]=value


def stories(value,game,one,two):
    now=core.tick(list(social.clock(game)));events=value['receipts']['events']
    started={event['metadata'].get('saved') for event in events.values() if event['kind']=='story_started'}
    return [(uid,row) for uid,row in value['stories'].items() if row['owner']==str(two.ID) and row['listener']==str(one.ID)
        and row['home']==home(game) and core.tick(row.get('source_clock',events[uid]['clock']))<now and uid not in started]


def patrol_return(game,one):
    now=list(social.clock(game));found=[]
    for row in social.state(game).records.values():
        patrol=row.get('patrol',{})
        if (row.get('types')==['patrol_result'] and str(one.ID) in row.get('cats',())
                and patrol.get('path') in ('proceed','antag') and type(patrol.get('success')) is bool
                and patrol.get('clock')==now and type(row.get('interaction_sequence')) is int
                and row.get('uid')==journal.digest(['patrol',row['observed_moon'],row['interaction_sequence']])):found.append(row)
    return max(found,key=lambda row:row['interaction_sequence']) if found else None


def public_patrols(game):
    from .visit_sources import public_patrols as current
    return current(game)


def doctor(game,one,two):
    from scripts.cat.cats import Cat
    return next((cat for cat in Cat.all_cats.values() if cat not in (one,two) and not cat.dead and not cat.faded
        and social.present(game,cat) and str(cat.status.rank)=='medicine cat' and not cat.not_working()),None)


def severe_visible_condition(two):
    return any(row.get('revealed',True) is True and row.get('severity') in ('major','severe')
        for rows in (two.injuries,two.illnesses) for name,row in rows.items()
        if name not in ('pregnant','recovering from birth','grief stricken','heartbroken')) and two.not_working()


def open_session(game,one,two):
    return next((row['uid'] for row in reversed(list(data(game)['sessions'].values()))
        if row['actor']==str(one.ID) and row['target']==str(two.ID) and row['phase']!='closed'),None)


def seal(value,game,session,one,two):
    snapshot={key:deepcopy(row) for key,row in session.items() if key!='state_proof'}
    witnesses=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp]
    proof=event(value,game,one,two,'visit_state_committed',dict(snapshot=snapshot),sources=[session['invitation']],observers=witnesses)
    session['state_proof']=proof['uid']


def rest_order_active(game,two):
    value=data(game);stamp=list(social.clock(game))
    return two.not_working() and any(event['kind']=='patient_rest_recommended' and event['clock']==stamp
        and event['roles'].get('target')==str(two.ID) and event['metadata'].get('patient_agreed') is True
        for event in value['receipts']['events'].values())


from .kit_play import kit_reason,kit_play
