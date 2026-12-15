
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,lesson_support as confidence,lesson_support as camp
from wilder_worlds_core import knowledge_receipts as core

KEY='ww_sibling_turns'
PLACES={'sun_patch':'A patch of sunlight','freshkill_queue':'Beside the freshkill pile'}
ACTIONS={'wait_dawn':'Wait together until sunrise','wait':'Let them take their turn','take':'Take your agreed turn',
    'ask_first':'Ask to go first','cut':'Step in ahead of them','claim':'Claim the next turn for yourself',
    'insist':'Insist on the agreed order','yield':'Give their turn back','suggest_race':'Suggest a race instead',
    'race':'Accept and run the race','decline_race':'Decline the race'}


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),sessions={})


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or not isinstance(old.get('sessions'),dict)):raise ValueError('Saved sibling activities need review. Their records have been preserved.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name);events=value['receipts']['events']
    for uid,session in value['sessions'].items():
        if (not isinstance(session,dict) or uid!=session.get('uid') or session.get('phase') not in ('waiting','turn','dispute','race_offer','closed')
                or session.get('place') not in PLACES or session.get('due') not in ('actor','target') or type(session.get('round')) is not int or not 1<=session['round']<=4
                or session['round']==4 and session['phase']!='closed'
                or not isinstance(session.get('commands'),list) or len(session['commands'])!=len(set(session['commands']))
                or not isinstance(session.get('rows'),list) or any(key not in saved.records for key in session['rows'])):
            raise ValueError('A sibling activity lost its choices or participants.')
        inv=events.get(session.get('invitation'));proof=events.get(session.get('state_proof'))
        if (inv is None or inv['kind']!='sibling_invitation' or inv['roles']!={'actor':session.get('actor'),'target':session.get('target')}
                or inv['clock']!=session.get('clock') or proof is None or proof['kind']!='sibling_state_committed' or proof['roles']!=inv['roles']
                or proof['metadata'].get('snapshot')!={k:v for k,v in session.items() if k!='state_proof'}):
            raise ValueError('The sibling activity differs from its last completed step.')
        for key in session['rows']:
            row=saved.records[key]
            if row.get('sibling',{}).get('session')!=uid or events.get(key,{}).get('roles')!=inv['roles'] or row['sibling'].get('clock')!=events[key]['clock']:
                raise ValueError('A sibling activity contains unrelated dialogue.')
    return value


def event(value,game,one,two,kind,meta=None,*,sources=(),observers=None,outcome='completed',roles=None):
    return core.record(value['receipts'],kind,roles or {'actor':str(one.ID),'target':str(two.ID)},list(social.clock(game)),outcome,
        [str(one.ID),str(two.ID)] if observers is None else observers,sources=sources,metadata=meta)


def seal(value,game,session,one,two):
    proof=event(value,game,one,two,'sibling_state_committed',dict(snapshot={k:deepcopy(v) for k,v in session.items() if k!='state_proof'}),
        sources=[session['invitation']],observers=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp])
    session['state_proof']=proof['uid']


def history(value,one,two,kind):
    roles={'actor':str(one.ID),'target':str(two.ID)}
    return [row for row in value['receipts']['events'].values() if row['kind']==kind and row['roles']==roles]


def pending(game,one,two):
    return next((s['uid'] for s in reversed(list(data(game)['sessions'].values()))
        if s['actor']==str(one.ID) and s['target']==str(two.ID) and s['phase']!='closed'),None)


def reason(game,one,two,place='sun_patch'):
    error=social.reason(game,one,two,'visit')
    if error:return error
    from .repair import family
    if not family(one,two)['siblings']:return 'Choose a known sibling who is present in camp.'
    if place not in PLACES:return 'Choose a place for the activity.'
    if place=='sun_patch' and camp.scene(game)['weather']!='sun':return 'Wait for sunshine or choose the freshkill pile.'
    if place=='freshkill_queue' and getattr(game.clan,'freshkill_pile',None) is None:return 'The Clan needs its freshkill pile before playing here.'
    if writing.available(game,one,two) is None:return 'The Clan journal must be available to keep this activity.'
    data(game);return ''


def review(game,one,two,place='sun_patch',at_dawn=False):
    if type(at_dawn) is not bool:raise ValueError('Choose when to meet.')
    error=reason(game,one,two,place)
    if error:raise ValueError(error)
    from .repair import family
    return dict(clan=game.clan,actor=one,target=two,place=place,at_dawn=at_dawn,
        fingerprint=journal.digest([social.context(game,one,two),family(one,two),camp.scene(game),data(game),place,at_dawn]))


def decide(game,one,two,label,options,decision=None):
    selected=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,list(social.clock(game)),one.ID,two.ID,label])[:8],16)%len(options)]
    if selected not in options:raise ValueError('That response is unavailable in this activity.')
    return selected


def prepare_intention(value,game,s,one,two,decision):
    label='intended_first_offer' if s['round']==1 else 'intended_first_offer_'+str(s['round'])
    intended=decide(game,one,two,label,['yes','no'],decision)=='yes'
    private=event(value,game,one,two,'turn_yield_intended',dict(session=s['uid'],round=s['round'],intended=intended),
        sources=[s['invitation']],observers=[str(two.ID)])
    fact=core.declare(value['receipts'],str(two.ID),journal.digest([s['uid'],s['round']]),dict(intended_offer=intended),private['uid'])
    s['intent']=fact['uid'];s['offer_retracted']=False


def eligible(guard,f):
    cut=f.get('cut') and f.get('known_siblings')
    return {
        'repeated_place_taken':cut and f.get('cuts',0)>=2,
        'witnesses_called_accident':cut and f.get('cuts',0)>=3 and f.get('onlookers') and f.get('all_onlookers_called_accident'),
        'different_way_first':cut and f.get('different_methods'),
        'turn_agreement_broken':cut and f.get('agreement_broken'),
        'never_asked_in_pattern':cut and f.get('cuts',0)>=3 and f.get('permission_requests',0)==0,
        'considering_argument':cut and f.get('npc_considering_reply'),
        'freshkill_race_challenge':f.get('known_siblings') and f.get('race_challenged') and f.get('race_start')=='clearing_marker'
            and f.get('race_finish')=='freshkill_pile' and f.get('race_feasible'),
        'selective_rules':cut and f.get('actor_previously_insisted_rules'),
        'retracted_intended_offer':cut and f.get('intended_offer_revealed') and f.get('offer_retracted'),
        'asked_to_move':cut and f.get('npc_requested_space'),
        'sunlight_contest':cut and f.get('place')=='sun_patch' and f.get('weather')=='sun',
        'another_sunrise':cut and f.get('time_of_day')=='sunrise' and f.get('prior_sunrise_cut'),
    }.get(guard,False)


def emit(value,saved,game,session,one,two,stage,text,facts=None):
    f=dict(session['facts'],**(facts or {}));proof=event(value,game,one,two,'sibling_'+stage,dict(session=session['uid'],facts=f),sources=[session['invitation']])
    options=[key for key,row in writing.candidates().items() if row['route']=='sibling_'+stage and eligible(row['guard'],f)]
    chosen=writing.select(game,saved,dict(kind='sibling_scene',uid=proof['uid'],event=deepcopy(proof)),one,two,options)
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=proof['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,category='Sibling activity',
        text=chosen['text'] if chosen else text,cats=[str(one.ID),str(two.ID)],roles=proof['roles'],
        actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},types=['interaction_result','sibling_turn_game'],
        sibling=dict(session=session['uid'],event=proof['uid'],stage=stage,clock=list(social.clock(game))))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;session['rows'].append(row['uid'])
    for cat in (one,two):
        if cat.history.beginning is None:cat.history.beginning={}
        cat.history.beginning.setdefault('ww_sibling_turn_history',[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),stage=stage))
    return row,proof


def begin(game,proposal,*,checkpoint=None,decision=None):
    one,two=proposal['actor'],proposal['target']
    if game.clan is not proposal['clan'] or review(game,one,two,proposal['place'],proposal['at_dawn'])['fingerprint']!=proposal['fingerprint']:
        raise ValueError('The cats or activity changed. Ask again.')
    def operation(value,saved):
        accepted=social.willing(one,two,'sibling_turns',list(social.clock(game)),game.clan.name)
        inv=event(value,game,one,two,'sibling_invitation',dict(place=proposal['place'],at_dawn=proposal['at_dawn'],accepted=accepted),outcome='accepted' if accepted else 'declined')
        from .repair import family
        from .social_memories import previous_visits
        session=dict(uid=inv['uid'],invitation=inv['uid'],actor=str(one.ID),target=str(two.ID),clock=list(social.clock(game)),
            place=proposal['place'],round=1,due='target',phase='waiting' if accepted and proposal['at_dawn'] else 'turn' if accepted else 'closed',
            rows=[],commands=[],positions=dict(actor='waiting_place',target='first_place'),
            family=family(one,two),friends=all(a.relationships[str(b.ID)].like>=30 and a.relationships[str(b.ID)].trust>=30 for a,b in ((one,two),(two,one))),
            prior_visits=len(previous_visits(game,one,two)),facts=dict(known_siblings=True,place=proposal['place'],weather=camp.scene(game)['weather'],
                time_of_day='waiting_for_sunrise' if proposal['at_dawn'] else 'day',agreement_broken=False))
        value['sessions'][session['uid']]=session
        if accepted:
            agreement=event(value,game,one,two,'turn_agreement',dict(session=session['uid'],order=[str(two.ID),str(one.ID)],
                actor_asked=True,target_agreed=True,round_limit=3),sources=[inv['uid']]);session['agreement']=agreement['uid']
            prepare_intention(value,game,session,one,two,decision)
            emit(value,saved,game,session,one,two,'opening',f'{one.name} and {two.name} agree to take turns. {two.name} will go first.'+
                (' They arrange to meet at sunrise and wait before starting.' if proposal['at_dawn'] else ''))
        else:emit(value,saved,game,session,one,two,'refusal',f'{two.name} would rather do something else. {one.name} leaves the activity for another time.')
        budget=social.ledger(game);budget['last'][str(one.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        seal(value,game,session,one,two);return session['uid']
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=data)


def race_feasible(one,two):return min(one.moons,two.moons)>=6 and all(not c.not_working() and not bool(getattr(c.pelt,'paralyzed',False)) for c in (one,two))


def action_reason(game,one,two,s,command):
    if s['phase']=='closed':return 'This activity has ended.'
    if command=='end':return ''
    if s['clock']!=list(social.clock(game)):return 'Time has moved on. End this activity and ask again later.'
    if writing.available(game,one,two) is None or social.away(game,one) or social.away(game,two):return 'Both siblings must still be available in camp.'
    from .repair import family
    if not family(one,two)['siblings']:return 'The known family relationship changed. End this activity.'
    if str(s['round'])+':'+command in s['commands']:return 'That choice has already been made this round.'
    if s['phase']=='waiting':return '' if command=='wait_dawn' else 'Wait until sunrise before beginning the agreed turns.'
    if command=='wait_dawn':return 'The activity has already started.'
    if s['phase']=='race_offer':return '' if command=='decline_race' or command=='race' and race_feasible(one,two) else 'Accept or decline the race, or end the activity.'
    if command in ('race','decline_race'):return 'Wait for an agreed race invitation first.'
    if command=='suggest_race':
        return '' if s['phase']=='dispute' and s['place']=='freshkill_queue' and race_feasible(one,two) else 'This race needs a dispute by the freshkill pile and two cats able to run.'
    if s['phase']=='dispute':return '' if command=='yield' else 'Give their turn back, suggest a race, or end the activity.'
    if command=='yield':return 'They have their agreed place already.'
    if command=='take' and s['due']!='actor':return 'It is your sibling\'s turn.'
    if command in ('wait','ask_first','cut','claim') and s['due']!='target':return 'Take your own agreed turn first.'
    if command=='insist' and (s['due']!='actor' or not s.get('npc_extra_requested')):return 'They have not asked to take another turn ahead of yours.'
    return ''


def onlookers(value,game,s,one,two,decision):
    from scripts.cat.cats import Cat
    candidates=sorted((c for c in Cat.all_cats.values() if c not in (one,two) and c.moons>=6 and not c.dead and not c.faded
        and social.present(game,c) and str(c.ID) in one.relationships and str(one.ID) in c.relationships
        and not social.away(game,c)),key=lambda c:str(c.ID))
    seen=[];opinions=[]
    for cat in candidates[:2]:
        if not social.willing(one,cat,'watch_sibling_turns',list(social.clock(game)),game.clan.name):continue
        seen.append(str(cat.ID));opinion=decide(game,one,two,'onlooker_'+str(cat.ID),['accident','deliberate'],decision);opinions.append(opinion)
        event(value,game,one,two,'onlooker_comment',dict(session=s['uid'],observer=str(cat.ID),opinion=opinion,
            arrived_at_activity=True,spoke_within_hearing=True,then_walked_on=True),sources=[s['invitation']],observers=[str(one.ID),str(two.ID),str(cat.ID)])
    return seen,bool(seen) and all(opinion=='accident' for opinion in opinions)


def advance(game,one,two,uid,command,*,checkpoint=None,decision=None):
    if one is not game.clan.your_cat:raise ValueError('The active player changed.')
    if command not in (*ACTIONS,'end'):raise ValueError('Choose a valid activity action.')
    def operation(value,saved):
        s=value['sessions'].get(uid)
        if s is None or s['actor']!=str(one.ID) or s['target']!=str(two.ID):raise ValueError('The activity changed.')
        error=action_reason(game,one,two,s,command)
        if error:raise ValueError(error)
        marker=str(s['round'])+':'+command;f=s['facts'];text='';stage=command
        if command=='end':
            event(value,game,one,two,'sibling_game_ended',dict(session=uid,places_released=True),sources=[s['invitation']],
                observers=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp]);s['phase']='closed'
        elif command=='wait_dawn':
            event(value,game,one,two,'sibling_sunrise_wait_completed',dict(session=uid,both_waited=True,
                time_of_day='sunrise',time_model='local_activity_scene_v1',native_calendar_advanced=False),sources=[s['invitation']])
            f['time_of_day']='sunrise';s['phase']='turn';text=f'{one.name} and {two.name} wait until sunrise, then begin their agreed turns.'
        elif command=='wait':
            s['positions']=dict(actor='waiting_place',target=s['place']);s['due']='actor'
            requested=social.willing(one,two,'sibling_extra_turn_request',list(social.clock(game)),game.clan.name)
            s['npc_extra_requested']=requested
            event(value,game,one,two,'sibling_turn_taken',dict(session=uid,cat=str(two.ID),with_permission=True),sources=[s['agreement']])
            text=f'{one.name} waits while {two.name} takes their turn.'+(f' {two.name} asks to have another turn first.' if requested else '')
        elif command=='take':
            s['positions']=dict(actor=s['place'],target='waiting_place');s['due']='target';s['round']+=1;s['npc_extra_requested']=False
            event(value,game,one,two,'sibling_turn_taken',dict(session=uid,cat=str(one.ID),with_permission=True),sources=[s['agreement']])
            text=f'{one.name} takes their agreed turn.'
            if s['round']>3:s['phase']='closed';text+=' They finish the activity.'
            else:prepare_intention(value,game,s,one,two,decision)
        elif command=='ask_first':
            granted=social.willing(one,two,'sibling_first_permission',list(social.clock(game)),game.clan.name)
            event(value,game,one,two,'first_turn_requested',dict(session=uid,granted=granted),sources=[s['agreement']])
            if granted:s['due']='actor'
            text=f'{one.name} asks to go first. {two.name} '+('agrees.' if granted else 'asks them to wait their turn.')
        elif command=='insist':
            event(value,game,one,two,'actor_insisted_rules',dict(session=uid,actor_due=True,npc_had_asked=True),sources=[s['agreement']])
            s['npc_extra_requested']=False;text=f'{one.name} insists they keep the agreed order. It is their turn now.'
        elif command in ('cut','claim'):
            past=history(value,one,two,'turn_cut');requests=history(value,one,two,'first_turn_requested')
            prior_dawn=any(e['metadata'].get('time_of_day')=='sunrise' and core.tick(e['clock'])<core.tick(list(social.clock(game))) for e in past)
            source=event(value,game,one,two,'turn_cut',dict(session=uid,method=command,round=s['round'],
                due_before='target',permission=False,time_of_day=f['time_of_day'],place=s['place']),sources=[s['agreement']])
            s['positions']=dict(actor=s['place'],target='waiting_place');s['phase']='dispute'
            before=two.relationships[str(one.ID)].trust;two.relationships[str(one.ID)].trust=before-1
            emit(value,saved,game,s,one,two,'action',f'{one.name} '+('steps into '+str(two.name)+'\'s agreed place before their turn.' if command=='cut' else 'claims the next turn for themself before '+str(two.name)+' has had theirs.'))
            witnesses,accident=onlookers(value,game,s,one,two,decision)
            if witnesses:emit(value,saved,game,s,one,two,'observation',f'Nearby cats comment on the changed order. '+('They say it looked accidental.' if accident else 'Not everyone thinks it was an accident.'))
            fact=value['receipts']['facts'][s['intent']];reveal=False
            if fact['payload']['intended_offer'] and not s.get('offer_retracted') and social.willing(one,two,'explain_retracted_offer',list(social.clock(game)),game.clan.name):
                disclosure=event(value,game,one,two,'private_disclosure',dict(fact=fact['uid'],owner_chose_share=True,listener_consented=True,stage='disclosure'),
                    sources=[fact['created_by'],s['invitation']],roles={'actor':str(two.ID),'target':str(one.ID)})
                core.disclose(value['receipts'],fact['uid'],str(one.ID),disclosure['uid']);reveal=True;s['offer_retracted']=True
            f.update(cut=True,cuts=len(past)+1,different_methods=any(e['metadata']['method']!=command for e in past),agreement_broken=True,
                permission_requests=len(requests),onlookers=witnesses,all_onlookers_called_accident=accident,
                actor_previously_insisted_rules=bool(history(value,one,two,'actor_insisted_rules')),npc_considering_reply=True,
                intended_offer_revealed=reveal,offer_retracted=reveal,npc_requested_space=True,prior_sunrise_cut=prior_dawn,
                native_trust_before=before,native_trust_after=two.relationships[str(one.ID)].trust)
            row,proof=emit(value,saved,game,s,one,two,'dispute',f'{two.name} asks {one.name} to wait their agreed turn.')
            seal(value,game,s,one,two)
            saved.extra[KEY]=value
            from .repair import capture_turn_dispute
            capture_turn_dispute(game,saved,value,one,two,row,proof,source,before,two.relationships[str(one.ID)].trust)
        elif command=='yield':
            s['positions']=dict(actor='waiting_place',target='first_place');s['due']='target'
            stays=social.willing(one,two,'sibling_continue_after_cut',list(social.clock(game)),game.clan.name)
            s['phase']='turn' if stays else 'closed';text=f'{one.name} gives the turn back. {two.name} '+('agrees to keep playing.' if stays else 'ends the activity.')
            event(value,game,one,two,'cut_turn_returned',dict(session=uid,npc_chose_continue=stays),sources=[s['agreement']])
        elif command=='suggest_race':
            accepted=social.willing(one,two,'sibling_race_invitation',list(social.clock(game)),game.clan.name)
            if accepted:
                s['positions']=dict(actor='clearing_marker',target='clearing_marker');s['phase']='race_offer'
                event(value,game,one,two,'sibling_race_challenged',dict(session=uid,start='clearing_marker',finish='freshkill_pile',npc_chose_challenge=True),sources=[s['agreement']])
                f.update(race_challenged=True,race_start='clearing_marker',race_finish='freshkill_pile',race_feasible=True)
            stage='race_offer';text=f'{two.name} '+('suggests they race across the clearing to the freshkill pile.' if accepted else 'does not want to settle this with a race.')
        elif command=='decline_race':
            s['phase']='dispute';text=f'{one.name} declines the race. {two.name} accepts the answer.'
            event(value,game,one,two,'sibling_race_declined',dict(session=uid),sources=[s['agreement']],outcome='declined')
        else:
            winner=decide(game,one,two,'race_winner',[str(one.ID),str(two.ID)],decision)
            s['positions']=dict(actor='freshkill_pile',target='freshkill_pile');s['phase']='closed'
            event(value,game,one,two,'sibling_race_completed',dict(session=uid,winner=winner,both_arrived=True,food_awarded=False,injury_awarded=False),sources=[s['agreement']])
            text=f'{one.name if winner==str(one.ID) else two.name} reaches the freshkill pile first. Both siblings finish the race safely.'
        if command not in ('end','cut','claim'):emit(value,saved,game,s,one,two,stage,text)
        s['commands'].append(marker);seal(value,game,s,one,two);return deepcopy(s)
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=data)


def view(game,one,two,uid):
    saved=social.state(game);session=data(game)['sessions'].get(uid)
    if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):raise ValueError('That sibling activity is unavailable.')
    return dict(session=deepcopy(session),text='\n\n'.join(saved.records[key]['text'] for key in session['rows']))
