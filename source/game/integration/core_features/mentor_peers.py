
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,mentor_graduation as graduation
from wilder_worlds_core import event_receipts as core

KEY='ww_mentor_peers'
ACTIONS={'advice':'Ask for advice','returning_advice':'Acknowledge being asked for advice',
    'paw_joke':'Joke about watching paws','step_back':'Offer to step back','permission_habit':'Catch an old permission habit',
    'own_decision':'Ask to choose the next patrol route','past_harshness':'Ask to discuss past harshness',
    'nervous_learner_advice':'Ask about a nervous apprentice','still_proud':'Say you are still proud',
    'hunt_plan':'Invite a hunt together','begin_patrol':'Open the planned hunting patrol','close':'Finish talking'}


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),sessions={},policies={})


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or not isinstance(old.get('sessions'),dict) or not isinstance(old.get('policies'),dict)):
        raise ValueError('The former-mentor conversations need review. Their original records are preserved.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name);events=value['receipts']['events']
    for uid,s in value['sessions'].items():
        inv=events.get(s.get('invitation')) if isinstance(s,dict) else None;proof=events.get(s.get('state_proof')) if isinstance(s,dict) else None
        if (not inv or inv['kind']!='mentor_peer_invitation' or uid!=inv['uid'] or s.get('uid')!=uid
                or inv['roles']!={'actor':s.get('teacher'),'target':s.get('graduate')} or s.get('clock')!=inv['clock']
                or s.get('phase') not in ('talking','closed') or not isinstance(s.get('commands'),list)
                or len(s['commands'])!=len(set(s['commands'])) or not isinstance(s.get('rows'),list)
                or not isinstance(s.get('row_hashes'),dict) or set(s['rows'])!=set(s['row_hashes'])
                or not proof or proof['kind']!='mentor_peer_state' or proof['roles']!=inv['roles']
                or proof['metadata'].get('snapshot')!={k:v for k,v in s.items() if k!='state_proof'}):
            raise ValueError('A former-mentor conversation differs from its completed steps.')
        for key in s['rows']:
            row=saved.records.get(key);source=events.get(key)
            if (not row or not source or journal.digest(row)!=s['row_hashes'][key] or source['roles']!=inv['roles']
                    or row.get('roles')!=inv['roles'] or row.get('mentor_peer',{}).get('session')!=uid
                    or row['mentor_peer'].get('event')!=key or row['mentor_peer'].get('clock')!=source['clock']):
                raise ValueError('A former-mentor conversation lost its actual dialogue source.')
        plan=s.get('patrol')
        if plan:
            formed=events.get(plan.get('source'));route=events.get(plan.get('route_source'))
            if (not formed or formed['kind']!='mentor_peer_patrol_formed' or formed['roles']!=inv['roles']
                    or formed['metadata'].get('session')!=uid or formed['metadata'].get('formation')!=plan.get('formation')
                    or plan.get('status') not in ('prepared','opened','started') or plan.get('graduate_chooses') is not True
                    or plan.get('route_comment_policy')!='silent_first_hunt'):raise ValueError('A fellow-warrior patrol lost its native formation.')
            if plan['status']=='started' and (not route or route['kind']!='mentor_peer_native_route_started'
                    or route['roles']!=inv['roles'] or route['metadata'].get('formation')!=plan['source']
                    or route['metadata'].get('site')!=plan.get('site') or route['metadata'].get('chosen_by_graduate') is not True
                    or route['metadata'].get('teacher_response') not in ('silent','may_accept_route')
                    or type(plan.get('route_comment')) is not bool):raise ValueError('A fellow-warrior patrol lost the graduate’s actual route choice.')
    for key,policy in value['policies'].items():
        source=events.get(policy.get('source')) if isinstance(policy,dict) else None
        if (not source or source['kind']!='mentor_peer_route_independence' or key!=pair_key(source['roles']['actor'],source['roles']['target'])
                or policy!={'source':source['uid'],**source['metadata']}):raise ValueError('A route-choice agreement lost its source.')
    return value


def pair_key(teacher,graduate):return str(teacher.ID if hasattr(teacher,'ID') else teacher)+':'+str(graduate.ID if hasattr(graduate,'ID') else graduate)


def roles(one,two):
    return next(((teacher,graduate) for teacher,graduate in ((one,two),(two,one))
        if graduation.pair(teacher,graduate) and str(teacher.status.rank) in graduation.ADULT_RANKS and teacher.moons>=12),None)


def participants(game,teacher,graduate):
    if game.clan.your_cat not in (teacher,graduate) or roles(teacher,graduate)!=(teacher,graduate):return 'Choose a graduate and their actual former mentor.'
    if writing.available(game,teacher,graduate) is None or any(social.away(game,c) or not social.present(game,c) for c in (teacher,graduate)):
        return 'Both Clanmates must be available in camp with a working journal.'
    if any(str(b.ID) not in a.relationships for a,b in ((teacher,graduate),(graduate,teacher))):return 'Their relationship records need review.'
    if graduation.ensure_certificate(game,teacher,graduate) is None:return 'Their warrior ceremony and former-mentor relationship must be recorded.'
    data(game);return ''


def pending(game,teacher,graduate):
    return next((s['uid'] for s in reversed(list(data(game)['sessions'].values())) if s['teacher']==str(teacher.ID)
        and s['graduate']==str(graduate.ID) and s['clock']==list(social.clock(game))
        and (s['phase']=='talking' or s.get('patrol',{}).get('status') in ('prepared','opened'))),None)


def reason(game,one,two):
    pair=roles(one,two)
    if pair is None:return 'Choose a graduate and their actual former mentor.'
    error=participants(game,*pair)
    if error:return error
    if pending(game,*pair):return ''
    player=game.clan.your_cat
    return social.reason(game,player,two if player is one else one,'visit')


def event(value,game,teacher,graduate,kind,metadata=None,*,sources=(),observers=None,outcome='completed'):
    return core.record(value['receipts'],kind,{'actor':str(teacher.ID),'target':str(graduate.ID)},list(social.clock(game)),outcome,
        [str(teacher.ID),str(graduate.ID)] if observers is None else observers,sources=sources,metadata=metadata)


def seal(value,game,s,teacher,graduate):
    row=event(value,game,teacher,graduate,'mentor_peer_state',dict(snapshot={k:deepcopy(v) for k,v in s.items() if k!='state_proof'}),sources=[s['invitation']])
    s['state_proof']=row['uid']


def transaction(game,teacher,graduate,operation,checkpoint=None,extra_cats=()):
    saved=social.state(game)
    with saved.lock:
        before=(saved.extra,saved.records,saved.dirty)
        histories=[(cat.history,cat.history.beginning) for cat in {str(c.ID):c for c in (teacher,graduate,*extra_cats)}.values()]
        try:
            saved.extra=deepcopy(saved.extra);saved.records=deepcopy(saved.records)
            for history,old in histories:history.beginning=deepcopy(old)
            value=data(game);result=operation(value,saved);saved.extra[KEY]=value;saved.dirty=True
            if checkpoint:checkpoint()
            from scripts.game_structure.game.switches import Switch,switch_set_value
            switch_set_value(Switch.saved_clan,False)
            return result
        except Exception:
            saved.extra,saved.records,saved.dirty=before
            for history,old in histories:history.beginning=old
            raise


def emit(value,saved,game,s,teacher,graduate,stage,fallback,*,facts=None,context=''):
    source=event(value,game,teacher,graduate,'mentor_peer_'+stage,dict(session=s['uid'],facts=facts or {}),sources=[s['invitation']])
    options=writing.route('mentor_peer_'+stage)
    chosen=writing.select(game,saved,dict(kind='mentor_peer',uid=source['uid'],event=deepcopy(source)),teacher,graduate,options)
    text=chosen['text'] if chosen else fallback
    if context:text=context+'\n\n'+text
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=source['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,category='Former mentor',text=text,
        cats=[str(teacher.ID),str(graduate.ID)],roles=source['roles'],actors={str(c.ID):journal.actor_snapshot(c) for c in (teacher,graduate)},
        types=['interaction_result','mentor_peer'],mentor_peer=dict(session=s['uid'],event=source['uid'],clock=list(social.clock(game)),stage=stage))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;s['rows'].append(row['uid']);s['row_hashes'][row['uid']]=journal.digest(row)
    for cat in (teacher,graduate):
        if cat.history.beginning is None:cat.history.beginning={}
        cat.history.beginning.setdefault(KEY,[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),stage=stage))
    return row


def begin(game,one,two):
    error=reason(game,one,two)
    if error:raise ValueError(error)
    teacher,graduate=roles(one,two);old=pending(game,teacher,graduate)
    if old:return old
    def operation(value,saved):
        player=game.clan.your_cat;other=graduate if player is teacher else teacher
        accepted=social.willing(player,other,'former_mentor_conversation',list(social.clock(game)),game.clan.name)
        inv=event(value,game,teacher,graduate,'mentor_peer_invitation',dict(accepted=accepted,requested_by=str(player.ID),
            graduation=graduation.ensure_certificate(game,teacher,graduate)['source']),outcome='accepted' if accepted else 'declined')
        s=dict(uid=inv['uid'],invitation=inv['uid'],teacher=str(teacher.ID),graduate=str(graduate.ID),player=str(player.ID),
            clock=list(social.clock(game)),phase='talking' if accepted else 'closed',commands=[],rows=[],row_hashes={})
        value['sessions'][s['uid']]=s
        emit(value,saved,game,s,teacher,graduate,'opening',f'{teacher.name} and {graduate.name} '+('settle near the camp entrance to talk as Clanmates. Either can leave.' if accepted else 'leave their conversation for another time.'))
        budget=social.ledger(game);budget['last'][str(player.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        seal(value,game,s,teacher,graduate);return s['uid']
    return transaction(game,teacher,graduate,operation)


def lesson_events(game):
    old=social.state(game).extra.get('ww_mentor_lessons',{})
    if not isinstance(old,dict) or not old:return []
    receipts=old.get('receipts')
    if not isinstance(receipts,dict):raise ValueError('The past lessons need review before discussing them.')
    # Inspect public event provenance only. Private facts remain in their owner.
    return list(core.read({**receipts,'facts':{}},game.clan.name)['events'].values())


def shared_lessons(game,teacher,pupil):
    ids={str(teacher.ID),str(pupil.ID)}
    return [e for e in lesson_events(game) if e['roles']=={'actor':str(teacher.ID),'target':str(pupil.ID)} and ids<=set(e['observers'])]


def harsh_sources(game,teacher,graduate):
    certificate=graduation.ensure_certificate(game,teacher,graduate)
    if not certificate:return []
    cutoff=certificate['clock'] if certificate.get('coverage')=='observed' else ['week',certificate['native_ceremony']['moon']*4+3]
    return [e['uid'] for e in shared_lessons(game,teacher,graduate) if e['kind'] in ('sharp_teaching_order','warning_ignored','injured_learner_ordered')
        and core.tick(e['clock'])<=core.tick(cutoff)]


def worry_sources(game,teacher,pupil):
    return [e['uid'] for e in shared_lessons(game,teacher,pupil) if (e['kind']=='mentor_lesson_worry' and e['metadata'].get('facts',{}).get('worry_heard'))
        or (e['kind']=='mentor_trust_action' and e['metadata'].get('command')=='trust_assessment_worry')]


def nervous_learners(game,teacher,graduate):
    from scripts.cat.cats import Cat
    from .dialogue_mentor_binding import current_pair
    if not worry_sources(game,teacher,graduate):return []
    return [c for c in Cat.all_cats.values() if current_pair(graduate,c) and str(c.status.rank)=='apprentice'
        and writing.available(game,graduate,c) is not None and worry_sources(game,graduate,c)]


def action_reason(game,teacher,graduate,s,command):
    if command not in ACTIONS:return 'Choose a conversation topic.'
    error=participants(game,teacher,graduate)
    if error:return error
    if (s.get('teacher'),s.get('graduate'),s.get('player'))!=(str(teacher.ID),str(graduate.ID),str(game.clan.your_cat.ID)) or s['clock']!=list(social.clock(game)):
        return 'The participants or time changed. Reopen the conversation.'
    if command=='begin_patrol':
        from .mentor_peer_patrol import handoff_reason
        return handoff_reason(game,s)
    if s['phase']!='talking':return 'This conversation has finished.'
    if command in s['commands'] and command!='advice':return 'That topic has already been discussed.'
    if command=='advice' and s['commands'].count('advice')>=1:return 'Leave time to try this advice before asking again.'
    if command=='returning_advice':
        asks=[e for e in data(game)['receipts']['events'].values() if e['kind']=='mentor_peer_advice' and e['outcome']=='completed'
            and e['roles']=={'actor':str(teacher.ID),'target':str(graduate.ID)}]
        if len(asks)<2:return 'This acknowledgement needs previous requests for advice on separate occasions.'
    if command=='past_harshness' and len(harsh_sources(game,teacher,graduate))<2:return 'This discussion needs their actual repeated harsh teaching, recorded before graduation.'
    if command=='nervous_learner_advice' and not nervous_learners(game,teacher,graduate):return 'A current apprentice with a shared worry and the graduate’s own remembered fear are needed.'
    if command=='hunt_plan':
        from .mentor_peer_patrol import has_locations
        if not has_locations(game):return 'This planned hunt needs the selectable destinations in Beyond the Borders.'
        if s.get('patrol'):return 'A patrol is already prepared.'
        if any(str(c.status.rank) not in ('warrior','deputy','leader') for c in (teacher,graduate)):return 'This fellow-warrior hunt needs two active warriors.'
        if any(c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) or str(c.ID) in set(map(str,getattr(game,'patrolled',()))) for c in (teacher,graduate)):
            return 'Both Clanmates must be healthy and ready for a patrol.'
    return ''


def decide(game,s,label,options,decision=None):
    choice=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,s['uid'],label])[:8],16)%len(options)]
    if choice not in options:raise ValueError('That response is unavailable.')
    return choice


def advance(game,teacher,graduate,uid,command,*,decision=None,checkpoint=None):
    learners=nervous_learners(game,teacher,graduate) if command=='nervous_learner_advice' else []
    def operation(value,saved):
        s=value['sessions'].get(uid)
        if s is None:raise ValueError('That conversation is unavailable.')
        error=action_reason(game,teacher,graduate,s,command)
        if error:raise ValueError(error)
        player=game.clan.your_cat;other=graduate if player is teacher else teacher
        def willing(requester,cat,label):return cat is player or social.willing(requester,cat,label,list(social.clock(game)),game.clan.name)
        def choice(label,options):return decide(game,s,label,options,decision)
        accepted=willing(player,other,'mentor_peer_'+command)
        facts={};context='';text='';stage=command
        if command=='close':s['phase']='closed';text=f'{teacher.name} and {graduate.name} finish talking.';accepted=True
        elif not accepted:stage='boundary';text=f'{other.name} would rather leave that subject for another time.'
        elif command=='advice':text=f'{graduate.name} asks {teacher.name} how to approach a difficult decision. They weigh the options together; {graduate.name} keeps the final choice.'
        elif command=='returning_advice':text=f'{teacher.name} is glad that {graduate.name} still chooses to ask for advice.'
        elif command=='paw_joke':
            accepted=choice('graduate_joke',('grin','quiet'))=='grin'
            text=f'{teacher.name} jokes about old lessons.' if accepted else f'{graduate.name} is quiet; {teacher.name} lets the joke pass.'
        elif command=='permission_habit':
            accepted=choice('graduate_permission_habit',('catch_self','no_habit'))=='catch_self' and choice('teacher_laugh',('laugh','quiet'))=='laugh' and choice('graduate_laugh',('laugh','quiet'))=='laugh'
            text=f'{graduate.name} catches an old habit of asking permission to leave camp. Both laugh.' if accepted else f'{graduate.name} talks about leaving camp. Neither cat treats the former mentor’s permission as a requirement.'
        elif command in ('step_back','own_decision'):
            source=event(value,game,teacher,graduate,'mentor_peer_route_independence',dict(graduate=str(graduate.ID),teacher=str(teacher.ID),
                graduate_chooses=True,no_route_comment=command=='step_back'),sources=[uid])
            value['policies'][pair_key(teacher,graduate)]={'source':source['uid'],**source['metadata']}
            text=f'{teacher.name} agrees that {graduate.name} will choose their next shared patrol route.'
        elif command=='past_harshness':
            facts['harsh_sources']=harsh_sources(game,teacher,graduate)
            accepted=choice('graduate_discussion',('talk','not_now'))=='talk'
            text=f'{teacher.name} acknowledges repeated harshness in their past lessons. {graduate.name} agrees to discuss it. No forgiveness is assumed.' if accepted else f'{graduate.name} is not ready to discuss the past. {teacher.name} leaves room for that answer.'
        elif command=='nervous_learner_advice':
            learner=learners[0];accepted=willing(graduate,learner,'share_worry_summary_with_former_mentor')
            if accepted:
                facts=dict(learner=str(learner.ID),worry_sources=worry_sources(game,graduate,learner),own_fear_sources=worry_sources(game,teacher,graduate),
                    learner_consented_to_summary=True,private_contents_shared=False)
                disclosure=event(value,game,teacher,graduate,'mentor_peer_worry_summary_shared',dict(learner=str(learner.ID),
                    recipient=str(teacher.ID),summary='My apprentice is worried about learning.',consent=True),sources=[uid],observers=[str(c.ID) for c in (teacher,graduate,learner)])
                context=f'With {learner.name}’s permission, {graduate.name} tells {teacher.name} only that their apprentice is worried about learning. The details stay private.'
                facts['shared_source']=disclosure['uid'];text=f'{graduate.name} asks how to help. {teacher.name} suggests remembering their own fear as an apprentice.'
            else:text=f'{learner.name} does not want their worry shared. {graduate.name} keeps it private.'
        elif command=='hunt_plan':
            from .mentor_peer_patrol import prepare
            s['patrol']=prepare(game,teacher,graduate,s)
            formed=event(value,game,teacher,graduate,'mentor_peer_patrol_formed',dict(session=uid,formation=deepcopy(s['patrol']['formation'])),sources=[uid])
            s['patrol']['source']=formed['uid']
            text=f'{teacher.name} and {graduate.name} prepare a hunting patrol as fellow Clanmates. {graduate.name} will choose the route; neither cat has left camp yet.'
        elif command=='still_proud':text=f'{teacher.name} tells {graduate.name} they are still proud of them.'
        if not accepted and stage not in ('boundary','close'):stage='boundary'
        emit(value,saved,game,s,teacher,graduate,stage,text,facts=facts,context=context)
        s['commands'].append(command);seal(value,game,s,teacher,graduate);return deepcopy(s)
    return transaction(game,teacher,graduate,operation,checkpoint,extra_cats=learners)
