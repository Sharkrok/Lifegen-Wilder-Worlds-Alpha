
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,camp_activities as camp,confidence
from . import visit_records as records
from wilder_worlds_core import knowledge_receipts as core
from .activity_supplies import scope

KEY=records.KEY
ACTIONS={'linger':'Stay a little longer','story':'Sit and hear a saved story','preference':'Ask where they like to sit',
    'leaf':'Watch the falling leaves','childhood_stone':'Remember the old pebble game','childhood_branch':'Ask about the crooked twig',
    'appreciate':'Say you enjoy their company','missed':'Tell them you missed them','hunt_memory':'Remember your shared hunts',
    'report':'Tell them how the patrol went'}


def profile(game,cat):return social.state(game).extra.get(writing.KEY,{}).get('voices',{}).get(str(cat.ID),writing.voice(cat))


def choose(game,one,two,label,options,decision=None):
    result=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,list(social.clock(game)),str(one.ID),str(two.ID),label])[:8],16)%len(options)]
    if result not in options:raise ValueError('The social choice no longer has its required context.')
    return result


def reason(game,one,two,place='camp',purpose='company'):
    error=social.reason(game,one,two,'visit')
    if error:return error
    if writing.available(game,one,two) is None:return 'These visits require an available English-language Clan journal.'
    if place not in records.PLACES or purpose not in records.PURPOSES:return 'Review the visit choices.'
    if records.rest_order_active(game,two) and place not in ('patient','den'):return 'Visit this cat where they are resting in the medicine den.'
    conditions=camp.scene(game)
    if place in ('sunstone','shade') and conditions['weather']!='sun':return 'Choose another spot while the sun is hidden.'
    if place=='patient' and (records.doctor(game,one,two) is None or not records.severe_visible_condition(two)):
        return 'This medicine-den visit requires a present healer and a visible condition needing rest.'
    if purpose=='patrol' and records.patrol_return(game,one) is None:
        return 'Go on a patrol this '+('week' if social.clock(game)[0]=='week' else 'moon')+' before asking to tell its story.'
    records.data(game)
    return ''


def context(game,one,two,place,purpose):
    from scripts.cat.cats import Cat
    doctor=records.doctor(game,one,two)
    roster=sorted((str(c.ID),c.moons,str(c.status.rank),bool(c.in_camp),bool(c.dead)) for c in Cat.all_cats.values() if social.present(game,c))
    return journal.digest([social.context(game,one,two),records.data(game),camp.data(game),camp.scene(game),roster,
        str(doctor.ID) if doctor else None,records.public_patrols(game),records.patrol_return(game,one),place,purpose])


def review(game,one,two,place='camp',purpose='company'):
    error=reason(game,one,two,place,purpose)
    if error:raise ValueError(error)
    return dict(clan=game.clan,actor=one,target=two,place=place,purpose=purpose,fingerprint=context(game,one,two,place,purpose))


def close_friend(one,two):return all(a.relationships[str(b.ID)].like>=30 and a.relationships[str(b.ID)].trust>=30 for a,b in ((one,two),(two,one)))


def disagreements(game,one,two):
    value=camp.data(game)
    forgiven={uid for event in records.data(game)['receipts']['events'].values() if event['kind']=='forgiveness_stated' for uid in event['metadata'].get('causes',[])}
    return [e for e in value['receipts']['events'].values() if e['kind']=='bedding_argument'
        and e['roles']=={'actor':str(one.ID),'target':str(two.ID)} and e['metadata'].get('actor_reordered_target_work')==2 and e['uid'] not in forgiven]


def shared_hunts(game,one,two):
    return [row for row in social.state(game).records.values() if row.get('roles')=={'actor':str(one.ID),'target':str(two.ID)}
        and row.get('camp_activity',{}).get('action')=='mouse_hunt' and row['camp_activity'].get('accepted') is True]


def eligible(guard,f):
    return {
        'awaited_sun_visit':f.get('accepted') and f.get('sunstone') and f.get('awaited') and f.get('sat_together'),
        'nursery_moss_refusal':not f.get('accepted') and f.get('nursery_work') and f.get('moss_carried'),
        'warm_linger':f.get('warm_afternoon') and f.get('both_chose_linger'),
        'quiet_refusal':not f.get('accepted') and f.get('solitude'),
        'saved_story_started':f.get('story_saved') and f.get('actor_chose_story') and f.get('story_started'),
        'between_patrols':f.get('accepted') and f.get('patrol_return') and f.get('patrol_purpose') and f.get('patrol_duties'),
        'entrance_refusal':not f.get('accepted') and f.get('solitude') and f.get('looked_at_entrance'),
        'falling_leaf_challenge':f.get('leaf_falling') and f.get('npc_challenged') and f.get('leaf_fall'),
        'patient_sun_visit':f.get('accepted') and f.get('bedrest_order') and f.get('patient_rest_agreed') and f.get('sun_at_nest'),
        'patrol_postponement':not f.get('accepted') and f.get('patrol_active') and f.get('postponed'),
        'sun_room_offered':f.get('accepted') and f.get('sunstone') and f.get('room_offered') and f.get('sat_together'),
        'moss_patrol_postponement':not f.get('accepted') and f.get('postponed') and f.get('patrol_active') and f.get('moss_carried'),
        'den_invitation':f.get('accepted') and f.get('den_invited') and f.get('actor_entered_den'),
        'bedding_refusal':not f.get('accepted') and f.get('resting_in_bedding'),
        'rain_story_choice':f.get('rain_started') and f.get('story_in_progress') and f.get('free_to_leave') and f.get('playful_rain_reply'),
        'childhood_stone_repeated':f.get('childhood_stone') and f.get('stone_nudged') and f.get('tail_length_apart'),
        'limited_visit':f.get('accepted') and f.get('limited_visit'),
        'young_branch_shown':f.get('own_young_branch') and f.get('branch_pointed_out') and f.get('actor_looks_up'),
        'company_without_forgiveness':f.get('accepted') and f.get('actual_disagreement') and f.get('forgiveness_withheld') and f.get('sat_together'),
        'friend_appreciation':f.get('close_friend') and f.get('prior_visits',0)>=3 and f.get('player_appreciation') and f.get('ears_warm'),
        'familiar_hunting_joke':f.get('close_friend') and f.get('prior_hunts',0)>=2 and f.get('hunt_recalled'),
        'friendly_solitude':not f.get('accepted') and f.get('solitude') and f.get('close_friend') and f.get('prior_visits',0)>=3,
        'known_shady_place':f.get('close_friend') and f.get('prior_shade_complaints',0)>=3 and f.get('shade_prepared') and f.get('accepted'),
        'missed_friend':f.get('close_friend') and f.get('prior_visits',0)>=3 and f.get('player_said_missed') and f.get('npc_visit_boundary'),
        'offered_moss_seat':f.get('actor_prepared_moss') and f.get('invitation_offered'),
        'unprepared_refusal':not f.get('accepted') and f.get('npc_asked_why') and f.get('actor_unprepared') and f.get('visit_ended'),
        'native_patrol_den_report':f.get('accepted') and f.get('patrol_return') and f.get('patrol_purpose') and f.get('target_cleared_den_wall'),
    }.get(guard,False)


def emit(value,saved,game,session,one,two,stage,fallback,facts=None,*,sources=()):
    details=dict(session['facts'],**(facts or {}))
    proof=records.event(value,game,one,two,'visit_'+stage,dict(session=session['uid'],stage=stage,facts=details),
        sources=sources or [session['invitation']])
    options=[key for key,row in writing.candidates().items() if row['route']=='visit_'+stage and eligible(row['guard'],details)]
    chosen=writing.select(game,saved,dict(kind='visit_scene',uid=proof['uid'],event=deepcopy(proof)),one,two,options)
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=proof['uid'],moon=game.clan.age,observed_moon=game.clan.age,category='Visit',text=chosen['text'] if chosen else fallback,
        types=['interaction_result','visit_scene'],cats=[str(one.ID),str(two.ID)],roles=proof['roles'],
        actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},interaction_sequence=sequence,
        visit=dict(session=session['uid'],event=proof['uid'],stage=stage))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;session['rows'].append(row['uid'])
    for cat in (one,two):
        if cat.history.beginning is None:cat.history.beginning={}
        cat.history.beginning.setdefault('ww_visit_history',[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),stage=stage))
    return row


def begin(game,proposal,*,checkpoint=None,decision=None):
    one,two=proposal['actor'],proposal['target'];place,purpose=proposal['place'],proposal['purpose']
    if game.clan is not proposal['clan']:raise ValueError('The active Clan changed. Reopen the visit.')
    if review(game,one,two,place,purpose)['fingerprint']!=proposal['fingerprint']:raise ValueError('The cats or visit conditions changed. Review them again.')
    def operation(value,saved):
        conditions=camp.scene(game);past=records.previous_visits(game,one,two);close=close_friend(one,two)
        patrol=records.patrol_return(game,one);board=records.public_patrols(game)
        accepted=social.willing(one,two,'visit',list(social.clock(game)),game.clan.name)
        f=dict(accepted=accepted,prior_visits=len(past),close_friend=close,prior_hunts=len(shared_hunts(game,one,two)),
            prior_shade_complaints=records.known_shade_complaints(value,one,two),patrol_return=bool(patrol),patrol_purpose=purpose=='patrol',
            sunstone=place=='sunstone' or place=='camp' and conditions['weather']=='sun',leaf_fall=conditions['season']=='leaf-fall',
            warm_afternoon=conditions['weather']=='sun' and conditions['season'] in ('newleaf','greenleaf'),
            actual_disagreement=bool(disagreements(game,one,two)),conditions=conditions)
        f['patrol_duties']=str(one.status.rank) in ('warrior','deputy','leader','apprentice','medicine cat','medicine cat apprentice') and not one.not_working()
        f['can_linger']=not any((c.history.beginning or {}).get('brook_tick_duty',{}).get('status')=='active' for c in (one,two))
        motive='accepted'
        if not accepted:
            motives=['solitude','rest']
            supplies=camp.data(game)['materials']
            if two.moons>=12 and camp.youngsters(game) and supplies['moss']>0 and not two.not_working():motives+=['nursery']
            if board:motives+=['patrol']
            if board and 'nursery' in motives:motives+=['nursery_patrol']
            if profile(game,one)=='hesitant' and not close and purpose=='company':motives+=['question']
            motive=choose(game,one,two,'refusal',motives,decision)
        postponed=motive in ('patrol','nursery_patrol')
        uid=journal.digest([social.KEY,str(one.ID),list(social.clock(game))])
        invitation=records.event(value,game,one,two,'visit_invitation',dict(source=uid,place=place,purpose=purpose,motive=motive),
            outcome='accepted' if accepted else 'postponed' if postponed else 'declined')
        session=dict(uid=uid,invitation=invitation['uid'],actor=str(one.ID),target=str(two.ID),clock=list(social.clock(game)),
            phase='active' if accepted else 'closed',accepted=accepted,rows=[],commands=[],place=place,purpose=purpose,facts=f)
        value['sessions'][uid]=session
        if place=='my_nest':
            records.event(value,game,one,two,'moss_seat_cleared',dict(session=uid,cleared_by=str(one.ID),own_space=True),sources=[invitation['uid']])
            emit(value,saved,game,session,one,two,'invitation',f'{one.name} clears a place beside them and offers it to {two.name}.',dict(actor_prepared_moss=True,invitation_offered=True))
        if accepted:
            holds_boundary=f['actual_disagreement'] and choose(game,one,two,'grievance_response',['hold_boundary','let_go'],decision)=='hold_boundary'
            f.update(room_offered=True,sat_together=True,awaited=close and len(past)>=2 and choose(game,one,two,'awaited',['yes','no'],decision)=='yes',
                limited_visit=not close,den_invited=place=='den',actor_entered_den=place=='den',
                shade_prepared=place=='shade',forgiveness_withheld=bool(holds_boundary),target_cleared_den_wall=place=='den' and purpose=='patrol')
            if f['actual_disagreement']:records.event(value,game,one,two,'forgiveness_boundary_declared' if holds_boundary else 'forgiveness_stated',
                dict(session=uid,causes=[e['uid'] for e in disagreements(game,one,two)],npc_chose_response=True),sources=[invitation['uid']])
            if place=='patient':
                healer=records.doctor(game,one,two)
                agreed=choose(game,one,two,'rest_order',['accept','decline'],decision)=='accept'
                records.event(value,game,one,two,'patient_rest_recommended',dict(session=uid,healer=str(healer.ID),
                    healer_rank=str(healer.status.rank),visible_condition_needs_rest=True,patient_agreed=agreed,location='medicine_den',healing_awarded=False),
                    sources=[invitation['uid']],observers=[str(one.ID),str(two.ID),str(healer.ID)])
                f.update(bedrest_order=agreed,patient_rest_agreed=agreed,sun_at_nest=conditions['weather']=='sun')
            actual_place='sunstone' if f['sunstone'] else place
            session['positions']=dict(actor='medicine_den_sun_edge' if place=='patient' and conditions['weather']=='sun' else actual_place,target='patient_nest' if place=='patient' else actual_place)
            if f['awaited']:records.event(value,game,one,two,'companion_expected',dict(session=uid,earlier_visits=len(past),npc_chose_expectation=True),observers=[str(two.ID)],sources=[invitation['uid']])
            if f['target_cleared_den_wall']:records.event(value,game,one,two,'den_wall_place_cleared',dict(session=uid,cleared_by=str(two.ID),room_beside_wall=True),sources=[invitation['uid']])
            records.event(value,game,one,two,'visit_seats_taken',dict(session=uid,place=actual_place,actor_sat=True,target_made_room=True),sources=[invitation['uid']])
            emit(value,saved,game,session,one,two,'greeting',f'{two.name} makes room for {one.name}. They settle down to talk.')
            for a,b in ((one,two),(two,one)):a.relationships[str(b.ID)].like+=1;a.relationships[str(b.ID)].trust+=1
        else:
            f.update(solitude=motive=='solitude',looked_at_entrance=motive=='solitude',resting_in_bedding=motive=='rest',
                postponed=postponed,patrol_active=bool(board),npc_asked_why=motive=='question',actor_unprepared=motive=='question',visit_ended=True)
            session['positions']=dict(actor='edge_of_den' if motive=='rest' else 'camp_clearing',target='den_bedding' if motive=='rest' else 'camp_clearing')
            records.event(value,game,one,two,'visit_response_body',dict(session=uid,motive=motive,target_facing='camp_entrance' if motive=='solitude' else 'visitor',
                positions=deepcopy(session['positions']),actor_no_prepared_words=motive=='question'),sources=[invitation['uid']])
            if board and postponed:records.event(value,game,one,two,'public_patrol_status_checked',dict(session=uid,public_board=board,private_objectives_disclosed=False),sources=[invitation['uid']])
            if motive in ('nursery','nursery_patrol'):
                stock=camp.data(game)
                proof=camp.material_change(stock,game,one,two,{'moss':-1},'visit_nursery_moss_used',session=uid,kits_present=camp.youngsters(game))
                camp.store(game,stock)
                records.event(value,game,one,two,'nursery_work_started',dict(session=uid,camp_receipt=proof['uid'],camp_digest=journal.digest(proof),
                    resource_group=scope(game),worker=str(two.ID),kits=camp.youngsters(game),bundle_carried=True),sources=[invitation['uid']])
                f.update(nursery_work=True,moss_carried=True)
            emit(value,saved,game,session,one,two,'refusal',f'{two.name} cannot visit just now. {one.name} leaves them to it.')
            if f.get('nursery_work'):records.event(value,game,one,two,'nursery_work_completed',dict(session=uid,worker=str(two.ID),moss_laid=True,visitor_reward=False),
                sources=[invitation['uid']],observers=[str(two.ID),*camp.youngsters(game)])
        sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
        saved.records[uid]=dict(uid=uid,moon=game.clan.age,observed_moon=game.clan.age,category='Visit',
            text=f'{one.name} and {two.name} share a visit.' if accepted else f'{two.name} postpones the visit.' if postponed else f'{two.name} declines the visit.',
            cats=[str(one.ID),str(two.ID)],actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},
            roles={'actor':str(one.ID),'target':str(two.ID)},types=['social_action','interaction_result','visit_episode'],interaction_sequence=sequence,
            social_action=dict(action='visit',accepted=accepted,completed=accepted,clock=session['clock'],visit_episode=uid))
        saved.extra['interaction_sequence']=sequence
        budget=social.ledger(game);budget['last'][str(one.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        for a,b in ((one,two),(two,one)):a.relationships[str(b.ID)].log.append(saved.records[session['rows'][-1]]['text'])
        records.seal(value,game,session,one,two)
        return uid
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=records.data)


def action_reason(game,one,two,session,command):
    if session['phase']=='closed':return 'This visit has ended.'
    if command=='end':return ''
    if session['clock']!=list(social.clock(game)):return 'Time has moved on. End this visit before asking again.'
    if session['phase'] in ('story','rain_offer') and command not in ('continue_story','ready_leave'):return 'Finish the story or end the visit first.'
    if command in session['commands']:return 'That part of the visit has already happened.'
    if writing.available(game,one,two) is None or social.away(game,one) or social.away(game,two):return 'Both cats must still be available in camp.'
    value=records.data(game);f=session['facts']
    if command=='linger' and (not f.get('warm_afternoon') or not f.get('can_linger') or f.get('limited_visit') or f.get('forgiveness_withheld')):return 'Choose another way to spend this visit.'
    if command=='story' and not records.stories(value,game,one,two):return 'Your companion has no new story to tell you yet.'
    if command in ('continue_story','ready_leave') and session['phase'] not in ('story','rain_offer'):return 'Begin a saved story first.'
    if command=='preference' and camp.scene(game)['weather']!='sun':return 'Ask about the sunny spots when the sun is out.'
    if command=='leaf' and (camp.scene(game)['season']!='leaf-fall' or camp.scene(game)['biome'] not in ('forest','wetlands','mountainous')):return 'This game needs falling leaves in a wooded leaf-fall camp.'
    if command=='childhood_stone' and not records.remembered_kit_play(value,game,one,two,'stone'):return 'You share no memory of this pebble game from your kit days.'
    if command=='childhood_branch' and not records.remembered_kit_play(value,game,one,two,'branch'):return 'You share no memory of them breaking this twig as a kit.'
    if command in ('appreciate','missed') and (not f['close_friend'] or f['prior_visits']<3):return 'Get to know each other through earlier visits first.'
    if command=='hunt_memory' and (not f['close_friend'] or f['prior_hunts']<2):return 'Get to know each other and share at least two mouse hunts first.'
    if command=='report' and records.patrol_return(game,one) is None:return 'There is no completed patrol from this period to report.'
    return ''


def advance(game,one,two,uid,command,*,checkpoint=None,decision=None):
    if one is not game.clan.your_cat:raise ValueError('The active player changed.')
    if command not in (*ACTIONS,'continue_story','ready_leave','end'):raise ValueError('Choose a valid visit action.')
    def operation(value,saved):
        session=value['sessions'].get(uid)
        if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):raise ValueError('The selected visit changed.')
        error=action_reason(game,one,two,session,command)
        if error:raise ValueError(error)
        f={};stage=command;text=''
        if command=='end':
            observers=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp]
            records.event(value,game,one,two,'visit_ended',dict(session=uid),sources=[session['invitation']],observers=observers)
            session['phase']='closed'
        elif command=='linger':
            accepted=social.willing(one,two,'linger',list(social.clock(game)),game.clan.name)
            f=dict(both_chose_linger=accepted)
            text=f'{one.name} and {two.name} spend the warm afternoon together.' if accepted else f'{two.name} has to go. {one.name} respects the answer.'
        elif command=='story':
            story_uid,story=records.stories(value,game,one,two)[-1]
            session['story']=dict(saved=story_uid,source=story['source'],action=story['action']);session['phase']='story'
            records.event(value,game,one,two,'story_started',dict(session=uid,saved=story_uid,listener_chose_sit=True),sources=[story_uid,session['invitation']])
            stage='story_start';f=dict(story_saved=True,actor_chose_story=True,story_started=True)
            text=f'{two.name} begins telling {one.name} about their earlier shared activity.'
        elif command=='continue_story':
            story=value['stories'][session['story']['saved']]
            text=f'{two.name} picks up the story where they left off.\n\n'+story['account']
            records.event(value,game,one,two,'story_completed',dict(session=uid,saved=session['story']['saved'],native_source=story['source']),sources=[session['story']['saved']])
            session['phase']='active'
        elif command=='ready_leave':
            if session['facts']['conditions']['weather']!='rain' and choose(game,one,two,'story_shower',['starts','stays_dry'],decision)=='starts':
                records.event(value,game,one,two,'local_shower_started',dict(session=uid,previous_weather=session['facts']['conditions']['weather'],weather='rain',
                    origin='native_local_visit_model',old_weather_api_claimed=False),sources=[session['invitation']])
                playful=social.willing(one,two,'rain_story_joke',list(social.clock(game)),game.clan.name)
                records.event(value,game,one,two,'rain_story_invitation',dict(session=uid,target_laughed=playful,actor_free_to_leave=True),sources=[session['invitation']])
                session['phase']='rain_offer';f=dict(rain_started=True,story_in_progress=True,free_to_leave=True,playful_rain_reply=playful)
                stage='rain_story';text='Rain begins around the den. They can keep listening or leave when they choose.'
            else:text=f'{two.name} leaves {one.name} free to go or hear the rest of the story.'
        elif command=='preference':
            preference=value['preferences'].get(str(two.ID),{}).get('preference') or choose(game,one,two,'sun_preference',['sun','shade'],decision)
            proof=records.event(value,game,one,two,'sun_preference_stated',dict(preference=preference,speaker_chose_statement=True,glare_complaint=preference=='shade'),sources=[session['invitation']])
            pref=value['preferences'].setdefault(str(two.ID),dict(preference=preference,listeners={}))
            pref['listeners'].setdefault(str(one.ID),[]).append(proof['uid'])
            text=f'{two.name} says the bright sun gets in their eyes; they prefer the shade.' if preference=='shade' else f'{two.name} likes a sun-warmed place to rest.'
        elif command=='leaf':
            challenged=social.willing(one,two,'falling_leaf_game',list(social.clock(game)),game.clan.name)
            f=dict(leaf_falling=True,npc_challenged=challenged,leaf_fall=True)
            records.event(value,game,one,two,'leaf_cluster_fell',dict(session=uid,leaves=3,last_leaf_in_air=True,catch_completed=False,material_awarded=False),sources=[session['invitation']])
            text=f'{two.name} challenges {one.name} to catch the last leaf.' if challenged else f'{two.name} watches the leaves without joining the game.'
        elif command in ('childhood_stone','childhood_branch'):
            kind='stone' if command=='childhood_stone' else 'branch'
            memory=records.remembered_kit_play(value,game,one,two,kind)[-1]
            records.event(value,game,one,two,'childhood_game_recalled',dict(session=uid,memory=memory['uid'],known_by_direct_participation=True),sources=[memory['uid'],session['invitation']])
            f=(dict(childhood_stone=True,stone_nudged=True,tail_length_apart=True) if kind=='stone' else dict(own_young_branch=True,branch_pointed_out=True,actor_looks_up=True))
            text='They remember the game they really played together as kits.'
        elif command=='appreciate':
            f=dict(player_appreciation=True,ears_warm=True);text=f'{one.name} tells {two.name} they enjoy their company.'
        elif command=='missed':
            f=dict(player_said_missed=True,npc_visit_boundary=True);text=f'{one.name} tells {two.name} they missed spending time together.'
        elif command=='hunt_memory':
            f=dict(hunt_recalled=True);text=f'{one.name} and {two.name} recall their shared mouse hunts.'
        else:
            source=records.patrol_return(game,one)
            records.event(value,game,one,two,'patrol_account_shared',dict(session=uid,source=source['uid'],digest=journal.digest(source)),sources=[session['invitation']])
            text=f'{one.name} tells {two.name} how the patrol went.\n\n'+source['text']
        if command!='end':emit(value,saved,game,session,one,two,stage,text,f)
        session['commands'].append(command)
        records.seal(value,game,session,one,two)
        return deepcopy(session)
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=KEY,reader=records.data)


def view(game,one,two,uid):
    saved=social.state(game);session=records.data(game)['sessions'].get(uid)
    if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):raise ValueError('That visit is unavailable.')
    return dict(session=deepcopy(session),text='\n\n'.join(saved.records[key]['text'] for key in session['rows']))
