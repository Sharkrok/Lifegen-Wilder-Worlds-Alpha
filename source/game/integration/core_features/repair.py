
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,lesson_support as confidence
from wilder_worlds_core import knowledge_receipts as core

KEY='ww_relationship_repair'
ACTIONS={'listen':'Listen without interrupting','interrupt':'Interrupt their account',
    'assume':'Take silence as agreement','joke':'Try to make a joke',
    'raise_voice':'Raise your voice','apologize':'Apologize','meal_apology':'Apologize; invite them to eat','ask_anger':'Ask whether they are angry',
    'different_account':'Hear their side of the quarrel','try_listening':'Promise to listen first',
    'missed_talk':'Say you missed talking','know_now':'Know each other as you are now',
    'den_walk':'Ask for a walk outside the den','small_talk':'Enjoy some ordinary talk',
    'leave':'Give them space','last_apology':'Apologize before they go'}


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),causes={},sessions={})


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or any(not isinstance(old.get(k),dict) for k in ('receipts','causes','sessions'))):
        raise ValueError('Saved conversations need review. Their records have been preserved.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name);events=value['receipts']['events']
    for uid,cause in value['causes'].items():
        proof=events.get(cause.get('event')) if isinstance(cause,dict) else None
        if proof is None or proof['kind'] not in ('insult_delivered','minor_turn_dispute') or cause!=dict(event=proof['uid'],**proof['metadata']) or uid!=cause.get('action'):
            raise ValueError('A quarrel no longer matches its original event.')
        if proof['kind']=='minor_turn_dispute':
            from .sibling_turns import data as sibling_data
            activity=sibling_data(game);source=activity['receipts']['events'].get(cause.get('scene'))
            cut=activity['receipts']['events'].get(cause.get('game_cut'));row=saved.records.get(uid)
            if (row is None or journal.digest(row)!=cause.get('action_digest') or source is None or source['kind']!='sibling_dispute'
                    or journal.digest(source)!=cause.get('scene_digest') or source['roles']!=proof['roles'] or source['clock']!=proof['clock']
                    or cut is None or cut['kind']!='turn_cut' or cut['roles']!=proof['roles'] or cut['clock']!=proof['clock']
                    or cut['metadata'].get('permission') is not False or cut['metadata'].get('due_before')!='target'
                    or cut['metadata'].get('session')!=source['metadata'].get('session')
                    or row.get('sibling',{}).get('event')!=source['uid'] or cause.get('kind')!='turn_dispute' or cause.get('minor') is not True
                    or cause.get('native_trust_before')!=source['metadata']['facts'].get('native_trust_before')
                    or cause.get('native_trust_after')!=source['metadata']['facts'].get('native_trust_after')):
                raise ValueError('The minor quarrel lost its actual turn-taking event.')
            continue
        for label in ('action','scene'):
            source=saved.records.get(cause[label])
            if source is None or journal.digest(source)!=cause[label+'_digest']:raise ValueError('The original quarrel record is unavailable.')
        action,scene=(saved.records[cause[k]] for k in ('action','scene'))
        if (action.get('interaction')!={'action':'insult'} or action.get('category')!='Insult action result'
                or scene.get('category')!='Insult scene result' or scene.get('interaction',{}).get('insult_delivered') is False
                or action.get('uid')!=journal.digest(['interaction',action['observed_moon'],action['interaction_sequence']])
                or scene.get('uid')!=journal.digest(['interaction',scene['observed_moon'],scene['interaction_sequence']])
                or action.get('insult_context_before',{}).get('roles')!=proof['roles']
                or action.get('insult_context_before',{}).get('clock')!=proof['clock']
                or set(action.get('cats',()))!=set(proof['roles'].values()) or set(scene.get('cats',()))!=set(proof['roles'].values())):
            raise ValueError('A withheld or unrelated interaction cannot become a quarrel.')
    for uid,session in value['sessions'].items():
        if (not isinstance(session,dict) or uid!=session.get('uid') or session.get('cause') not in value['causes']
                or session.get('phase') not in ('talk','heard','leaving','closed') or not isinstance(session.get('commands'),list)
                or len(session['commands'])!=len(set(session['commands'])) or not isinstance(session.get('rows'),list)
                or any(key not in saved.records for key in session['rows'])):raise ValueError('A repair conversation lost its participants or choices.')
        inv=events.get(session.get('invitation'));source=events[value['causes'][session['cause']]['event']]
        if inv is None or inv['kind']!='repair_invitation' or inv['roles']!=source['roles'] or inv['clock']!=session.get('clock'):
            raise ValueError('The conversation no longer matches its invitation.')
        proof=events.get(session.get('state_proof'))
        if proof is None or proof['kind']!='repair_state_committed' or proof['metadata'].get('snapshot')!={k:v for k,v in session.items() if k!='state_proof'}:
            raise ValueError('The saved conversation differs from its last completed step.')
        for key in session['rows']:
            if events.get(key,{}).get('roles')!=inv['roles'] or saved.records[key].get('repair',{}).get('session')!=uid:
                raise ValueError('The conversation contains unrelated dialogue.')
    return value


def event(value,game,one,two,kind,meta=None,*,sources=(),observers=None,outcome='completed'):
    return core.record(value['receipts'],kind,{'actor':str(one.ID),'target':str(two.ID)},list(social.clock(game)),outcome,
        [str(one.ID),str(two.ID)] if observers is None else observers,sources=sources,metadata=meta)


def family(one,two):
    from .family_visibility import public_parents
    a,b=set(map(str,public_parents(one))),set(map(str,public_parents(two)))
    a.discard('None');b.discard('None')
    siblings=bool(a&b)
    return dict(siblings=siblings,family=siblings or str(one.ID) in b or str(two.ID) in a,parents={str(one.ID):sorted(a),str(two.ID):sorted(b)})


def capture(game,one,two,scene_uid,current_scene,block,cat_dict):

    if current_scene!='intro' or block.get('insult_withheld') is True:return
    if one is not game.clan.your_cat or cat_dict.get('y_c') is not one or cat_dict.get('t_c') is not two:return
    if writing.available(game,one,two) is None:return
    saved=social.state(game);scene=saved.records.get(scene_uid,{})
    if scene.get('category')!='Insult scene result' or scene.get('interaction',{}).get('insult_delivered') is False:return
    options=[r for r in saved.records.values() if r.get('interaction',{}).get('action') in ('talk','flirt','insult')
        and r.get('category') in ('Talk action result','Flirt action result','Insult action result','Insult withheld')
        and type(r.get('interaction_sequence')) is int and r['interaction_sequence']<scene.get('interaction_sequence',0)]
    if not options:return
    action=max(options,key=lambda r:r['interaction_sequence'])
    context=action.get('insult_context_before',{})
    if (action.get('category')!='Insult action result' or action.get('interaction')!={'action':'insult'}
            or action.get('cats')!=sorted([str(one.ID),str(two.ID)])
            or context.get('roles')!={'actor':str(one.ID),'target':str(two.ID)} or context.get('clock')!=list(social.clock(game))):return
    value=data(game)
    if action['uid'] in value['causes']:return
    from .social_memories import previous_visits
    meta=dict(action=action['uid'],action_digest=journal.digest(action),scene=scene_uid,scene_digest=journal.digest(scene),
        family=family(one,two),prior_visits=len(previous_visits(game,one,two)),
        friends=context.get('friends') is True)
    proof=event(value,game,one,two,'insult_delivered',meta)
    value['causes'][action['uid']]=dict(event=proof['uid'],**meta);saved.extra[KEY]=value;saved.dirty=True


def unresolved(value,one,two):
    roles={'actor':str(one.ID),'target':str(two.ID)};events=value['receipts']['events']
    forgiven={e['metadata'].get('cause') for e in events.values() if e['kind']=='forgiveness_chosen'}
    return [(uid,row) for uid,row in value['causes'].items() if uid not in forgiven and events[row['event']]['roles']==roles]


def capture_turn_dispute(game,saved,activity,one,two,row,source,cut,before,after):

    value=data(game)
    if row['uid'] in value['causes']:return
    session=activity['sessions'][row['sibling']['session']]
    meta=dict(kind='turn_dispute',minor=True,action=row['uid'],action_digest=journal.digest(row),scene=source['uid'],
        scene_digest=journal.digest(source),game_cut=cut['uid'],family=deepcopy(session['family']),friends=session['friends'],
        prior_visits=session['prior_visits'],native_trust_before=before,native_trust_after=after)
    proof=event(value,game,one,two,'minor_turn_dispute',meta)
    value['causes'][row['uid']]=dict(event=proof['uid'],**meta);saved.extra[KEY]=value;saved.dirty=True


def pending(game,one,two):
    return next((s['uid'] for s in reversed(list(data(game)['sessions'].values()))
        if s['actor']==str(one.ID) and s['target']==str(two.ID) and s['phase']!='closed'),None)


def reason(game,one,two,cause=None):
    error=social.reason(game,one,two,'visit')
    if error:return error
    if writing.available(game,one,two) is None:return 'The Clan journal must be available to keep this conversation.'
    causes=unresolved(data(game),one,two)
    if not causes:return 'No recorded disagreement is available for this conversation.'
    if cause is not None and cause not in dict(causes):return 'Choose a current disagreement to discuss.'
    return ''


def review(game,one,two,cause=None,private=True):
    if type(private) is not bool:raise ValueError('Choose a quiet corner or the clearing.')
    error=reason(game,one,two,cause)
    if error:raise ValueError(error)
    cause=cause or unresolved(data(game),one,two)[-1][0]
    return dict(clan=game.clan,actor=one,target=two,cause=cause,private=private,
        fingerprint=journal.digest([social.context(game,one,two),data(game),family(one,two),cause,private]))


def seal(value,game,session,one,two):
    witnesses=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp]
    proof=event(value,game,one,two,'repair_state_committed',dict(snapshot={k:deepcopy(v) for k,v in session.items() if k!='state_proof'}),
        sources=[session['invitation']],observers=witnesses)
    session['state_proof']=proof['uid']


def eligible(guard,f):
    sibling=f.get('siblings') and f.get('apology') and f.get('verbal_cause')
    kin=f.get('family');friend=f.get('friends') and f.get('prior_visits',0)>=2
    return {
        'sibling_apology':sibling,'sibling_apology_intent':f.get('siblings') and f.get('apology_intended') and f.get('verbal_cause'),
        'minor_sibling_apology':f.get('siblings') and f.get('apology') and f.get('minor_turn_dispute') is True,
        'private_sibling_apology':sibling and f.get('private'),
        'meal_sibling_apology':sibling and f.get('meal_feasible') and f.get('meal_requested'),'silence_sibling_apology':sibling and f.get('silence_misread'),
        'nursery_sibling_apology':sibling and f.get('shared_nursery'),'repeated_sibling_apology':sibling and f.get('quarrels',0)>=2,
        'departing_sibling_apology':sibling and f.get('target_leaving'),
        'friend_interrupted':friend and f.get('apology') and f.get('interrupted'),
        'friend_joke_boundary':friend and f.get('joke_boundary'),'friend_missed_talk':friend and f.get('owner_missed'),
        'friend_declined_talk':friend and f.get('declined'),'friend_try_listening':friend and f.get('try_listening') and f.get('interrupted'),
        'family_different_account':kin and f.get('different_account') and f.get('owner_will_listen'),
        'family_den_walk':kin and f.get('waited_at_den') and f.get('walk_consented') and f.get('walk_completed') and f.get('no_touch'),
        'family_know_now':kin and f.get('adults') and f.get('know_now_consented'),
        'family_ask_anger':kin and f.get('asked_anger'),'family_next_ordinary_talk':kin and f.get('earlier_apology') and f.get('ordinary_talk'),
        'family_interrupted':kin and f.get('apology') and f.get('interrupted'),
        'family_shouting_boundary':kin and f.get('raised_voice') and f.get('volume_boundary'),
        'family_not_ready':kin and f.get('heard_apology') and f.get('reply')=='not_ready',
        'family_finished_account':kin and f.get('account_finished') and f.get('owner_waited'),
        'family_heard_only':kin and f.get('heard_apology') and f.get('reply')=='hear_only',
    }.get(guard,False)


def emit(value,saved,game,session,one,two,stage,text,facts=None):
    f=dict(session['facts'],**(facts or {}));proof=event(value,game,one,two,'repair_'+stage,dict(session=session['uid'],facts=f),sources=[session['invitation']])
    options=[key for key,row in writing.candidates().items() if row['route']=='repair_'+stage and eligible(row['guard'],f)]
    chosen=writing.select(game,saved,dict(kind='repair_scene',uid=proof['uid'],event=deepcopy(proof)),one,two,options)
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=proof['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,
        category='Repair conversation',text=chosen['text'] if chosen else text,cats=[str(one.ID),str(two.ID)],roles=proof['roles'],
        actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},types=['interaction_result','repair_scene'],
        repair=dict(session=session['uid'],event=proof['uid'],stage=stage))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;session['rows'].append(row['uid'])
    for cat in (one,two):
        if cat.history.beginning is None:cat.history.beginning={}
        cat.history.beginning.setdefault('ww_repair_history',[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),cause=session['cause']))
    return row


def decide(game,one,two,label,options,decision=None):
    chosen=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,list(social.clock(game)),one.ID,two.ID,label])[:8],16)%len(options)]
    if chosen not in options:raise ValueError('That response is unavailable.')
    return chosen


def begin(game,proposal,*,checkpoint=None,decision=None):
    one,two=proposal['actor'],proposal['target']
    if game.clan is not proposal['clan'] or review(game,one,two,proposal['cause'],proposal['private'])['fingerprint']!=proposal['fingerprint']:
        raise ValueError('The conversation changed. Ask again when both cats are ready.')
    def operation(value,saved):
        cause=value['causes'][proposal['cause']];accepted=social.willing(one,two,'repair_talk',list(social.clock(game)),game.clan.name)
        current=family(one,two);siblings=current['siblings'];kin=current['family']
        from .social_memories import shared_nursery
        nursery=shared_nursery(game,one,two)
        events=value['receipts']['events']
        earlier=any(e['kind']=='apology_spoken' and e['metadata'].get('cause')==proposal['cause'] and core.tick(e['clock'])<core.tick(list(social.clock(game))) for e in events.values())
        invitation=event(value,game,one,two,'repair_invitation',dict(cause=proposal['cause'],private=proposal['private'],accepted=accepted),
            sources=[cause['event']],outcome='accepted' if accepted else 'declined')
        session=dict(uid=invitation['uid'],invitation=invitation['uid'],cause=proposal['cause'],actor=str(one.ID),target=str(two.ID),
            clock=list(social.clock(game)),phase='talk' if accepted else 'closed',commands=[],rows=[],
            facts=dict(siblings=siblings,family=kin,private=bool(proposal['private'] and accepted),verbal_cause=True,
                friends=cause['friends'],prior_visits=cause['prior_visits'],adults=min(one.moons,two.moons)>=12,
                quarrels=len([r for r in value['causes'].values() if events[r['event']]['roles']==invitation['roles']]),
                shared_nursery=nursery,earlier_apology=earlier,declined=not accepted))
        session['facts'].update(verbal_cause=cause.get('kind','insult')=='insult',minor_turn_dispute=cause.get('kind')=='turn_dispute')
        value['sessions'][session['uid']]=session
        if accepted:
            if proposal['private']:event(value,game,one,two,'quiet_repair_place_chosen',dict(session=session['uid'],place='quiet_corner_of_camp'),sources=[invitation['uid']])
            explaining=social.willing(one,two,'repair_explain',list(social.clock(game)),game.clan.name)
            session['facts']['account_available']=explaining;session['facts']['target_quiet']=not explaining
            event(value,game,one,two,'account_begun' if explaining else 'account_paused',dict(session=session['uid'],npc_chose=True),sources=[invitation['uid']])
            emit(value,saved,game,session,one,two,'opening',f'{two.name} agrees to talk about the earlier disagreement. '+('They begin to explain how it felt.' if explaining else 'They fall quiet, deciding what to say.'))
        else:emit(value,saved,game,session,one,two,'refusal',f'{two.name} is not ready to discuss the disagreement. {one.name} gives them space.')
        budget=social.ledger(game);budget['last'][str(one.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        seal(value,game,session,one,two);return session['uid']
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=data)


def action_reason(game,one,two,session,command):
    if session['phase']=='closed':return 'This conversation has ended.'
    if command=='end':return ''
    if session['facts'].get('recipient_needs_space'):return 'They have heard you. Give them the space they asked for today.'
    if session['clock']!=list(social.clock(game)):return 'Time has moved on. End this conversation and ask again later.'
    if writing.available(game,one,two) is None or social.away(game,one) or social.away(game,two):return 'Both cats must still be available in camp.'
    if command in session['commands']:return 'That part of the conversation has already happened.'
    if session['phase']=='leaving' and command not in ('last_apology',):return 'They are leaving. Give them space.'
    if command=='last_apology' and session['phase']!='leaving':return 'They are still here to talk.'
    if command in ('apologize','meal_apology','last_apology') and any(c in session['commands'] for c in ('apologize','meal_apology','last_apology')):return 'You have already offered this apology. Give them time.'
    if command in ('apologize','meal_apology') and session['phase']!='talk':return 'You have already offered this apology.'
    if command=='meal_apology' and getattr(getattr(game.clan,'freshkill_pile',None),'total_amount',0)<1:return 'Wait until there is food to share before inviting them to eat.'
    f=session['facts']
    if command in ('listen','interrupt') and not f.get('account_available'):return 'Give them time to decide what to say.'
    if command=='assume' and not f.get('target_quiet'):return 'They are speaking. Listen to what they say.'
    if command in ('ask_anger','different_account','know_now','den_walk','small_talk','raise_voice') and not f['family']:return 'This conversation is for known family members.'
    if command=='small_talk' and not f.get('earlier_apology'):return 'Give the earlier conversation time before trying an ordinary meeting.'
    if command=='know_now' and not f['adults']:return 'Choose another way to talk while either cat is still young.'
    if command=='den_walk' and (one.not_working() or two.not_working()):return 'Keep the conversation here while either cat needs to rest.'
    if command=='missed_talk' and core.tick(list(social.clock(game)))-core.tick(data(game)['receipts']['events'][data(game)['causes'][session['cause']]['event']]['clock'])<4:
        return 'Give this quarrel some time before recalling the time apart.'
    return ''


def advance(game,one,two,uid,command,*,checkpoint=None,decision=None):
    if one is not game.clan.your_cat:raise ValueError('The active player changed.')
    if command not in (*ACTIONS,'end'):raise ValueError('Choose a valid conversation action.')
    def operation(value,saved):
        session=value['sessions'].get(uid)
        if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):raise ValueError('The conversation changed.')
        error=action_reason(game,one,two,session,command)
        if error:raise ValueError(error)
        f=session['facts'];stage=command;text=''
        if command=='end':
            event(value,game,one,two,'repair_ended',dict(session=uid),sources=[session['invitation']],
                observers=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp])
            session['phase']='closed'
        elif command=='leave':
            event(value,game,one,two,'recipient_leaving',dict(session=uid,actor_gave_space=True,recipient_turned_away=True,position='walking_toward_den'),sources=[session['invitation']])
            f['target_leaving']=True;session['phase']='leaving';text=f'{one.name} gives {two.name} space. {two.name} turns toward their den.'
        elif command in ('apologize','meal_apology','last_apology'):
            stage='last_apology' if command=='last_apology' else 'apology'
            if command!='last_apology':
                profile=saved.extra.get(writing.KEY,{}).get('voices',{}).get(str(one.ID),writing.voice(one))
                if profile=='ceremonial' and f['siblings']:
                    f['apology_intended']=True
                    emit(value,saved,game,session,one,two,'apology_intent',f'{one.name} takes a moment before naming what they did wrong.')
            f['apology']=True
            pile=getattr(game.clan,'freshkill_pile',None);f['meal_feasible']=bool(pile is not None and getattr(pile,'total_amount',0)>=1)
            f['meal_requested']=command=='meal_apology'
            apology=event(value,game,one,two,'apology_spoken',dict(session=uid,cause=session['cause'],owner_chose_apology=True,
                no_forgiveness_implied=True,meal_invitation_only=f['meal_requested']),sources=[session['invitation']])
            emit(value,saved,game,session,one,two,stage,f'{one.name} apologizes for the disagreement. They do not ask {two.name} to make it all right.')
            if command=='last_apology':session['phase']='closed'
            else:
                reply=decide(game,one,two,'forgiveness',['hear_only','not_ready','forgive'],decision)
                f.update(heard_apology=True,reply=reply,recipient_needs_space=reply in ('hear_only','not_ready'));session['phase']='heard'
                event(value,game,one,two,'forgiveness_chosen' if reply=='forgive' else 'apology_heard_without_forgiveness',
                    dict(session=uid,cause=session['cause'],response=reply,npc_chose_response=True),sources=[session['invitation'],apology['uid']])
                emit(value,saved,game,session,one,two,'reply',f'{two.name} '+('chooses to forgive this insult. The earlier history remains.' if reply=='forgive' else 'hears the apology. They need more time.'))
        elif command=='listen':
            f.update(account_finished=True,owner_waited=True,account_available=False);text=f'{one.name} hears {two.name} out and waits before answering.'
        elif command=='interrupt':
            f.update(interrupted=True,account_available=False);text=f'{one.name} speaks over {two.name} before they have finished. {two.name} falls silent.'
        elif command=='assume':
            f.update(silence_misread=True);text=f'{one.name} treats {two.name}\'s silence as agreement. {two.name} has made no such agreement.'
        elif command=='joke':
            f['joke_boundary']=True;stage='joke_boundary';text=f'{two.name} asks {one.name} to take the conversation seriously.'
        elif command=='raise_voice':
            f.update(raised_voice=True,volume_boundary=True);stage='volume_boundary';text=f'{one.name} raises their voice. {two.name} asks them to stop shouting before they go on.'
        elif command=='different_account':
            f.update(different_account=True,owner_will_listen=True,account_available=True);text=f'{one.name} asks {two.name} to explain their own account of the quarrel.'
        elif command=='try_listening':f['try_listening']=True;text=f'{one.name} promises to listen before answering.'
        elif command=='missed_talk':f['owner_missed']=True;text=f'{one.name} says they missed talking to {two.name} during the time apart.'
        elif command=='ask_anger':f['asked_anger']=True;text=f'{one.name} asks whether {two.name} is still angry with them.'
        elif command=='know_now':
            accepted=social.willing(one,two,'repair_know_now',list(social.clock(game)),game.clan.name)
            f['know_now_consented']=accepted;text=f'{two.name} '+('wants to know the cat standing before them now.' if accepted else 'is not ready for that conversation.')
        elif command=='den_walk':
            event(value,game,one,two,'den_wait_started',dict(session=uid,actor='outside_den',recipient='inside_den',within_camp=True),sources=[session['invitation']])
            accepted=social.willing(one,two,'repair_den_walk',list(social.clock(game)),game.clan.name)
            f.update(waited_at_den=True,walk_consented=accepted,walk_completed=accepted,no_touch=True)
            event(value,game,one,two,'repair_den_walk' if accepted else 'repair_walk_declined',dict(session=uid,
                actor_waited_outside=True,npc_chose_to_come_out=accepted,within_camp=True,both_walked=accepted,touch=False),sources=[session['invitation']])
            text=f'{two.name} '+('comes out to walk with '+str(one.name)+' through camp. They leave space between them.' if accepted else 'stays in their den. '+str(one.name)+' leaves them to rest.')
        else:
            accepted=social.willing(one,two,'repair_small_talk',list(social.clock(game)),game.clan.name)
            f['ordinary_talk']=accepted;text=f'{one.name} and {two.name} '+('talk about prey and the weather, glad to have an ordinary conversation.' if accepted else 'leave the conversation for another time.')
        if command not in ('end','apologize','meal_apology','last_apology'):
            event(value,game,one,two,'repair_choice_executed',dict(session=uid,command=command,facts=deepcopy(f)),sources=[session['invitation']])
            emit(value,saved,game,session,one,two,stage,text)
        session['commands'].append(command);seal(value,game,session,one,two);return deepcopy(session)
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=data)


def view(game,one,two,uid):
    saved=social.state(game);session=data(game)['sessions'].get(uid)
    if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):raise ValueError('That conversation is unavailable.')
    return dict(session=deepcopy(session),text='\n\n'.join(saved.records[key]['text'] for key in session['rows']))
