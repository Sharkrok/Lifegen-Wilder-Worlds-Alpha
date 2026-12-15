
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,lesson_support as confidence,lesson_support as camp
from .dialogue_mentor_binding import current_pair
from wilder_worlds_core import knowledge_receipts as core

KEY='ww_mentor_lessons'
ACTIONS={'demo':'Demonstrate the turn','attempt':'Try the marked turn','together':'Offer to try side by side',
    'worry':'Talk about a worry','worry_demo':'Show the movement after listening','landing':'Choose the next landing',
    'tail_cue':'Offer a tail cue for balance','movement_question':'Ask where the target was going',
    'repeat':'Prepare another attempt','quiet_place':'Find a quiet practice patch','wind':'Watch the wind',
    'weather':'Review the wind-bent branches','climb':'Try the low branch','climb_request':'Ask about another climb',
    'scent':'Compare the scents noticed','trail':'Talk through the trail choice','risk':'Discuss when to turn back',
    'dusk':'Wait until dusk','shout':'Give a sharp order','press':'Insist after the warning',
    'demand':'Demand a cleaner turn','injured_command':'Give an order despite the sore paw',
    'quiet_retry':'Lower your voice and try again','boundary':'Ask how the lesson feels',
    'break':'Call a break','leave':'Let the learner leave','den_talk':'Wait outside the apprentice den',
    'apology':'Ask to offer an apology','return':'Return with a plan for tomorrow',
    'forgive':'Choose to forgive','hear_only':'Hear it without forgiving','not_ready':'Say you need more time'}
PHYSICAL={'demo','attempt','together','tail_cue','repeat','climb','demand'}
REPLIES=('forgive','hear_only','not_ready')


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),sessions={})


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or not isinstance(old.get('sessions'),dict)):raise ValueError('Saved mentorship needs review. Its records have been preserved.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name);events=value['receipts']['events']
    for uid,s in value['sessions'].items():
        inv=events.get(s.get('invitation')) if isinstance(s,dict) else None;proof=events.get(s.get('state_proof')) if isinstance(s,dict) else None
        if (inv is None or uid!=s.get('uid') or uid!=inv['uid'] or inv['kind']!='mentor_lesson_invitation'
                or inv['roles']!={'actor':s.get('mentor'),'target':s.get('pupil')} or inv['clock']!=s.get('clock')
                or s.get('phase') not in ('practice','boundary','leaving','awaiting_reply','heard','closed')
                or type(s.get('attempts')) is not int or not 0<=s['attempts']<=3 or type(s.get('demos')) is not int or not 0<=s['demos']<=3
                or not isinstance(s.get('commands'),list) or len(s['commands'])!=len(set(s['commands']))
                or not isinstance(s.get('rows'),list) or not isinstance(s.get('row_hashes'),dict) or set(s['rows'])!=set(s['row_hashes'])
                or proof is None or proof['kind']!='mentor_lesson_state' or proof['roles']!=inv['roles']
                or proof['metadata'].get('snapshot')!={k:v for k,v in s.items() if k!='state_proof'}):raise ValueError('A mentorship record differs from its completed steps.')
        for key in s['rows']:
            row=saved.records.get(key);source=events.get(key)
            if (row is None or source is None or journal.digest(row)!=s['row_hashes'][key] or row.get('roles')!=inv['roles'] or source['roles']!=inv['roles']
                    or row.get('mentor_lesson',{}).get('session')!=uid or row['mentor_lesson'].get('event')!=key
                    or row['mentor_lesson'].get('clock')!=source['clock']):raise ValueError('A mentorship record contains unrelated dialogue.')
        from .mentor_contexts import validate
        validate(value,s)
        from .mentor_trust import validate as validate_trust
        validate_trust(value,s,saved)
    return value


def roles(one,two):
    for teacher,pupil in ((one,two),(two,one)):
        if current_pair(teacher,pupil) and str(pupil.status.rank)=='apprentice' and teacher.moons>=12 and pupil.moons>=6:
            return teacher,pupil
    return None


def participants(game,teacher,pupil):
    if getattr(game.clan,'_ww_campaign',None):return 'Use the lessons provided by this campaign.'
    if game.clan.your_cat not in (teacher,pupil) or roles(teacher,pupil)!=(teacher,pupil):return 'Choose the apprentice and their currently assigned mentor.'
    if writing.available(game,teacher,pupil) is None or social.away(game,teacher) or social.away(game,pupil):return 'Both cats must be available in camp with a working Clan journal.'
    if not all(str(b.ID) in a.relationships for a,b in ((teacher,pupil),(pupil,teacher))):return 'The mentorship relationship records need review.'
    data(game);return ''


def reason(game,one,two):
    pair=roles(one,two)
    if pair is None:return 'Choose the apprentice and their currently assigned mentor.'
    error=participants(game,*pair)
    if error:return error
    player=game.clan.your_cat;other=two if player is one else one
    return social.reason(game,player,other,'visit')


def review(game,one,two):
    error=reason(game,one,two)
    if error:raise ValueError(error)
    teacher,pupil=roles(one,two)
    return dict(clan=game.clan,player=game.clan.your_cat,mentor=teacher,pupil=pupil,
        fingerprint=journal.digest([social.context(game,teacher,pupil),teacher.apprentice,pupil.mentor,data(game),camp.scene(game)]))


def event(value,game,teacher,pupil,kind,meta=None,*,sources=(),observers=None,outcome='completed'):
    return core.record(value['receipts'],kind,{'actor':str(teacher.ID),'target':str(pupil.ID)},list(social.clock(game)),outcome,
        [str(teacher.ID),str(pupil.ID)] if observers is None else observers,sources=sources,metadata=meta)


def seal(value,game,s,teacher,pupil):
    proof=event(value,game,teacher,pupil,'mentor_lesson_state',dict(snapshot={k:deepcopy(v) for k,v in s.items() if k!='state_proof'}),sources=[s['invitation']],
        observers=[str(c.ID) for c in (teacher,pupil) if social.present(game,c)])
    s['state_proof']=proof['uid']


def pending(game,teacher,pupil):
    from .mentor_contexts import can_reopen
    return next((s['uid'] for s in reversed(list(data(game)['sessions'].values())) if s['mentor']==str(teacher.ID) and s['pupil']==str(pupil.ID) and (s['phase']!='closed' or can_reopen(game,s))),None)


def eligible(guard,f):
    if guard.startswith('trust_'):
        from .mentor_trust import eligible as trust_eligible
        return trust_eligible(guard,f)
    retry=f.get('missed') and f.get('retry_offered')
    apology=f.get('apology_spoken') and f.get('listener_consented') and f.get('harsh_source')
    return {
        'retry_needed':retry,'rushed_turn':retry and f.get('good_first_step') and f.get('rushed_turn'),
        'bramble_hit':retry and f.get('bramble_brushed'),'movement_known':retry and f.get('movement_completed_before'),
        'together_offered':f.get('together_offered') and f.get('missed'),
        'choice_of_instruction':retry and f.get('observed_error') and f.get('live_instruction_choices'),
        'almost_landed':retry and f.get('outcome')=='almost','back_paws_first':retry and f.get('back_paws_first'),
        'hesitation_observed':retry and f.get('hesitation_seen'),'worry_heard_demo':f.get('worry_heard') and f.get('movement_demonstrated'),
        'next_landing':f.get('next_landing_chosen') and f.get('missed'),
        'daylight_retry':retry and f.get('time_of_day')=='day',
        'pushed_after_warning':apology and f.get('pressed_after_warning'),
        'struggle_seen_continued':apology and f.get('misses',0)>=2 and f.get('strict_method_chosen') and f.get('pressed_after_warning'),
        'shouted_not_demonstrated':apology and f.get('shout_before_demo'),
        'bad_judgment':apology and f.get('pressed_after_warning'),
        'fright_observed':apology and f.get('fright_seen'),
        'own_frustration_disclosed':apology and f.get('own_frustration_shared'),
        'bad_lesson':apology and f.get('pressed_after_warning'),
        'ordinary_error_harsh_response':apology and f.get('ordinary_error') and f.get('shouted'),
        'stop_warning_acknowledged':apology and f.get('stop_warning_shared') and f.get('pressed_after_warning'),
        'cruel_pressure':apology and f.get('shouted') and f.get('pressed_after_warning'),
        'fear_memory_concern':apology and f.get('fright_seen') and f.get('teaching_goal_recorded'),
        'departing_apology':apology and f.get('pupil_leaving'),
        'touch_cue':f.get('missed') and f.get('tail_touch_consented') and f.get('hindleg_cue_completed'),
        'moving_target_question':f.get('missed') and f.get('moving_leaf_observed') and f.get('movement_question_asked'),
        'climb_retry_requested':f.get('first_climb_completed') and f.get('short_of_breath') and f.get('pupil_requested_retry'),
        'pupil_scent_first':f.get('pupil_reported_scent') and f.get('pupil_detected_first') and f.get('mentor_acknowledged'),
        'flinch_then_quieter':f.get('flinched') and f.get('shouted') and f.get('quiet_retry_completed'),
        'trail_account_heard':f.get('pupil_chose_trail') and f.get('account_heard_before_correction') and f.get('other_tracks_shown'),
        'turn_back_lesson':f.get('turn_back_discussed') and f.get('missed'),
        'repeat_prepared':retry and f.get('pupil_set_paws'),
        'wind_bent_branches':f.get('weather')=='wind' and f.get('bent_branches_observed'),
        'private_practice_place':f.get('quiet_patch_reached') and f.get('no_audience'),
        'wind_noticed':f.get('pupil_noticed_wind') and f.get('weather')=='wind',
        'shout_apology_look_away':apology and f.get('shouted') and f.get('looked_away_before_answer'),
        'empty_return_with_plan':f.get('returned_to_camp') and f.get('carried_prey')==0 and f.get('next_lesson_plan_agreed'),
        'completed_turn_after_misses':f.get('outcome')=='success' and f.get('earlier_misses',0)>0 and f.get('mentor_nodded'),
        'dusk_repeat_failure':f.get('time_of_day')=='dusk' and f.get('misses',0)>=2 and f.get('another_attempt_requested'),
        'injured_paw_hesitation':f.get('visible_paw_condition') and f.get('hesitation_before') and f.get('hesitation_increased') and f.get('order_given_no_forced_attempt'),
        'cleaner_turn_retried':f.get('cleaner_turn_requested') and f.get('pupil_grumbled') and f.get('higher_tail_retry_completed'),
        'harsh_apology':apology,
        'break_before_requested':f.get('break_called_by_mentor') and not f.get('pupil_requested_break') and f.get('pupil_noticed_break'),
        'learning_boundary':f.get('learning_goal_recorded') and f.get('harsh_source') and f.get('pupil_chose_boundary'),
        'den_account_invitation':f.get('harsh_source') and f.get('outside_apprentice_den') and f.get('account_invitation_accepted') and f.get('even_voice'),
        'real_hunt_planned':f.get('native_hunt_prepared') and f.get('no_departure_yet'),
        'muddy_return_seen_by_peers':f.get('rainy_training_walk_completed') and f.get('mud_on_whiskers') and f.get('mud_on_belly') and f.get('peer_count',0)>=2 and f.get('all_peers_stifled_laughter'),
        'younger_peer_help_observed':f.get('peer_help_completed') and f.get('younger_age',99)<f.get('pupil_age',0) and f.get('mentor_waited_until_finished') and f.get('praise_offered'),
        'whole_patrol_watched_stance':f.get('real_patrol_present') and f.get('all_members_watched') and f.get('pupil_bristled'),
        'whole_patrol_public_objection':f.get('actual_public_correction') and f.get('pupil_chose_objection'),
        'actual_comparison_objected_to':f.get('actual_comparison') and f.get('pupil_chose_objection'),
        'actual_witness_intervened':f.get('witness_intervened') and f.get('witness_saw_order') and f.get('intervenor'),
        'avoidance_after_silent_leader':f.get('pupil_chose_avoidance') and f.get('real_pile_reached') and f.get('separate_leader_present') and f.get('leader_observed_order') and f.get('leader_chose_silence'),
    }.get(guard,False)


def emit(value,saved,game,s,teacher,pupil,stage,text,facts=None,*,observers=None,writing_target=None,context_text=None):
    f=dict(s['facts'],time_of_day=s['scene']['time_of_day'],weather=s['scene']['weather'],**(facts or {}))
    source=event(value,game,teacher,pupil,'mentor_lesson_'+stage,dict(session=s['uid'],facts=f),sources=[s['invitation']],observers=observers)
    options=[key for key,row in writing.candidates().items() if row['route']=='mentor_lesson_'+stage and eligible(row['guard'],f)]
    target=writing_target or pupil
    if target is not pupil:
        from .mentor_contexts import here
        if stage!='intervention' or not f.get('witness_intervened') or f.get('intervenor')!=str(target.ID) or str(target.ID) not in source['observers'] or not here(game,target):raise ValueError('The intervention lost its actual speaker.')
    chosen=writing.select(game,saved,dict(kind='mentor_lesson',uid=source['uid'],event=deepcopy(source)),teacher,target,options)
    display=(text+'\n'+chosen['text'] if writing.candidates()[chosen['candidate']].get('spoken') else chosen['text']) if chosen else text
    if chosen and context_text:display=context_text+'\n\n'+display
    from scripts.cat.cats import Cat
    actors=[teacher,pupil]+[Cat.all_cats[key] for key in source['observers'] if key not in (str(teacher.ID),str(pupil.ID)) and key in Cat.all_cats]
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=source['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,
        category='Mentor lesson',text=display,
        cats=[str(c.ID) for c in actors],roles=source['roles'],actors={str(c.ID):journal.actor_snapshot(c) for c in actors},
        types=['interaction_result','mentor_lesson'],mentor_lesson=dict(session=s['uid'],event=source['uid'],clock=list(social.clock(game)),stage=stage))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;s['rows'].append(row['uid']);s['row_hashes'][row['uid']]=journal.digest(row)
    for c in actors:
        if c.history.beginning is None:c.history.beginning={}
        c.history.beginning.setdefault(KEY,[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),stage=stage))
    return row


def choose(game,s,label,options,decision):
    answer=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,s['uid'],label])[:8],16)%len(options)]
    if answer not in options:raise ValueError('That teaching response is unavailable.')
    return answer


def begin(game,proposal,*,decision=None,checkpoint=None):
    teacher,pupil=proposal['mentor'],proposal['pupil']
    if game.clan is not proposal['clan'] or game.clan.your_cat is not proposal['player'] or review(game,teacher,pupil)['fingerprint']!=proposal['fingerprint']:
        raise ValueError('The mentor assignment or time changed. Ask again.')
    def operation(value,saved):
        player=game.clan.your_cat;other=pupil if player is teacher else teacher
        accepted=social.willing(player,other,'mentor_lesson',list(social.clock(game)),game.clan.name)
        inv=event(value,game,teacher,pupil,'mentor_lesson_invitation',dict(requested_by=str(player.ID),accepted=accepted,
            current_mentor=str(pupil.mentor),mentor_apprentices=list(teacher.apprentice)),outcome='accepted' if accepted else 'declined')
        s=dict(uid=inv['uid'],invitation=inv['uid'],mentor=str(teacher.ID),pupil=str(pupil.ID),player=str(player.ID),
            clock=list(social.clock(game)),phase='practice' if accepted else 'closed',attempts=0,demos=0,rows=[],row_hashes={},commands=[],
            facts=dict(misses=0,teaching_goal_recorded=accepted,learning_goal_recorded=accepted,carried_prey=0),
            scene=dict(place='camp_training_hollow',weather=camp.scene(game)['weather'],time_of_day='day',
                origin='new_local_mentoring_scene_v1',native_calendar_advanced=False),private_facts={})
        value['sessions'][s['uid']]=s
        if accepted:event(value,game,teacher,pupil,'lesson_goals_agreed',dict(session=s['uid'],mentor_wants_learning=True,pupil_wants_learning=True,three_attempt_limit=True),sources=[inv['uid']])
        emit(value,saved,game,s,teacher,pupil,'opening',f'{teacher.name} and {pupil.name} '+('agree to practise turns in the camp training hollow. Either can stop; the lesson allows three attempts.' if accepted else 'leave the lesson for another time.'))
        budget=social.ledger(game);budget['last'][str(player.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        seal(value,game,s,teacher,pupil);return s['uid']
    return confidence.transaction(game,teacher,pupil,operation,checkpoint,namespace=KEY,reader=data)


def perform_attempt(value,saved,game,s,teacher,pupil,decision):
    f=s['facts'];uid=s['uid'];extra={}
    old_misses=f['misses'];known=f.get('movement_completed',False)
    result=choose(game,s,'pupil_attempt_'+str(s['attempts']),('rushed','almost','misordered','bramble','hesitant','success'),decision);s['attempts']+=1
    f.update(outcome=result,missed=result!='success',misses=old_misses+(result!='success'),earlier_misses=old_misses,
        movement_completed_before=known,movement_completed=known or result=='success',good_first_step=result=='rushed',
        rushed_turn=result=='rushed',bramble_brushed=result=='bramble',back_paws_first=result=='misordered',
        hesitation_seen=result=='hesitant',observed_error=result!='success',retry_offered=s['attempts']<3,
        live_instruction_choices=s['attempts']<3,ordinary_error=not pupil.not_working(),moving_leaf_observed=True)
    body=f'{pupil.name} '+{'rushed':'starts well but rushes the turn and misses the landing.',
        'almost':'almost reaches the marked landing, falling just short.',
        'misordered':'moves their back paws before their shoulders and misses the turn.',
        'bramble':'turns too far and brushes the dry bramble beside the practice marker.',
        'hesitant':'pauses with a paw raised, looking from the mentor to the landing before making an uncertain leap.',
        'success':'completes the turn and lands on the marked patch.'}[result]
    event(value,game,teacher,pupil,'pupil_turn_attempted',dict(session=uid,attempt=s['attempts'],outcome=result,
        no_injury_or_experience_awarded=True,mentor_observed=True),sources=[uid]);emit(value,saved,game,s,teacher,pupil,'attempt_action',body)
    if result=='success':
        stage='success';extra=dict(mentor_nodded=True);body=f'{teacher.name} gives a small approving nod.'
    else:stage='correction';body=f'{teacher.name} studies the paw marks beside the landing patch.'
    if f['misses']>=2:
        f['warning_noticed']=True
        if 'stop_warning' not in s['private_facts']:private(value,game,s,teacher,pupil,'stop_warning',dict(teacher_knew_a_break_was_needed=True))
    return stage,extra,body


def visible_paw(pupil):
    return any(row.get('revealed',True) is True and any(word in key for word in ('paw','sprain','leg','joint')) for key,row in pupil.injuries.items())


def action_reason(game,teacher,pupil,s,command):
    from .mentor_trust import reason as trust_reason,ACTIONS as TRUST_ACTIONS
    error=trust_reason(game,teacher,pupil,s,command)
    if error:return error
    if command=='begin_patrol':
        from .mentor_contexts import reason
        return reason(game,teacher,pupil,s,command)
    if s['phase']=='closed':return 'This lesson has ended.'
    if command=='end':return ''
    if s['phase']=='heard':return 'Give them the space they asked for.'
    if s['clock']!=list(social.clock(game)):return 'Time has moved on. End this lesson and ask again later.'
    error=participants(game,teacher,pupil)
    if error:return error
    if s['player']!=str(game.clan.your_cat.ID):return 'The active player changed. End the lesson.'
    if command in TRUST_ACTIONS:
        return '' if s['phase']=='practice' else 'Leave the learning conversation for another time.'
    from .mentor_contexts import ACTIONS as CONTEXT_ACTIONS,reason as context_reason
    if command in CONTEXT_ACTIONS:
        if s['phase'] not in ('practice','boundary'):return 'Finish the current conversation before starting another lesson scene.'
        if s['phase']=='boundary' and command not in ('public_objection','comparison_objection','intervention','pile_avoidance'):return 'Let them rest before planning more practice.'
        return context_reason(game,teacher,pupil,s,command)
    if s['phase']=='awaiting_reply':return '' if command in REPLIES and game.clan.your_cat is pupil else 'Choose how to answer the apology, or end the conversation.'
    if command in REPLIES:return 'There is no unanswered apology.'
    if s['phase']=='leaving' and command not in ('apology','return','den_talk'):return 'Let them leave, ask to apologize, or talk later at the den.'
    if s['phase']=='boundary' and command not in ('apology','leave','return','quiet_retry','break','press','den_talk'):return 'Respect the boundary, discuss it, or end this lesson.'
    if command in PHYSICAL and any(c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) for c in (teacher,pupil)):return 'Choose a conversation or a break while either cat needs to rest.'
    if command=='attempt' and (s['demos']==0 or s['attempts']>=3):return 'Watch a demonstration first; this lesson allows three attempts.'
    if command=='demo' and s['demos']>=3:return 'Three demonstrations are enough for this lesson.'
    f=s['facts']
    if command in ('together','tail_cue','movement_question','repeat','landing','risk','demand') and not f.get('missed'):return 'Observe a missed attempt before discussing this correction.'
    if command=='worry_demo' and not f.get('worry_heard'):return 'Hear their concern before responding to it.'
    if command=='climb_request' and not f.get('first_climb_completed'):return 'Finish a first climb before asking for another.'
    if command in ('weather','wind') and s['scene']['weather']!='wind':return 'Watch for a day when wind is bending the branches.'
    if command=='press' and not f.get('warning_noticed'):return 'There is no observed warning to ignore.'
    if command=='injured_command' and not visible_paw(pupil):return 'This scene needs an actually visible sore paw or leg.'
    if command=='quiet_retry' and not f.get('flinched'):return 'There was no observed flinch after a sharp order.'
    if command in ('apology','den_talk','boundary') and not f.get('harsh_source'):return 'There is no recorded harsh teaching event to discuss.'
    if command=='apology' and f.get('apology_spoken'):return 'One apology is enough for this conversation.'
    if command not in ('attempt','demo') and command in s['commands']:return 'That choice has already been made this lesson.'
    return ''


def private(value,game,s,teacher,pupil,topic,payload):
    source=event(value,game,teacher,pupil,'mentor_private_reflection',dict(session=s['uid'],topic=topic),sources=[s['invitation']],observers=[str(teacher.ID)])
    fact=core.declare(value['receipts'],str(teacher.ID),journal.digest([s['uid'],topic]),payload,source['uid']);s['private_facts'][topic]=fact['uid']


def advance(game,teacher,pupil,uid,command,*,decision=None,checkpoint=None):
    from .mentor_trust import ACTIONS as TRUST_ACTIONS,advance as trust_advance
    if command in TRUST_ACTIONS:return trust_advance(game,teacher,pupil,uid,command,decision=decision,checkpoint=checkpoint)
    from .mentor_contexts import ACTIONS as CONTEXT_ACTIONS,advance as context_advance
    if command in CONTEXT_ACTIONS:return context_advance(game,teacher,pupil,uid,command,decision=decision,checkpoint=checkpoint)
    if command not in (*ACTIONS,'end'):raise ValueError('Choose a teaching action.')
    if game.clan.your_cat not in (teacher,pupil):raise ValueError('The active player changed.')
    def operation(value,saved):
        s=value['sessions'].get(uid)
        if s is None or (s['mentor'],s['pupil'])!=(str(teacher.ID),str(pupil.ID)):raise ValueError('That lesson is unavailable.')
        error=action_reason(game,teacher,pupil,s,command)
        if error:raise ValueError(error)
        f=s['facts'];body='';stage=command;extra={};public_observers=None
        marker=command+':'+str(s['attempts'] if command=='attempt' else s['demos']) if command in ('attempt','demo') else command
        def consent(who,label):return who is game.clan.your_cat or social.willing(game.clan.your_cat,who,label,list(social.clock(game)),game.clan.name)
        def harsh_agreed(label):
            if teacher is game.clan.your_cat:return True
            if not consent(teacher,label):return False
            soft=str(teacher.personality.trait) in ('compassionate','responsible','patient','gentle','faithful')
            options=('decline','decline','agree') if soft else ('decline','agree')
            return choose(game,s,'mentor_harsh_response:'+label,options,decision)=='agree'
        if command=='end':
            event(value,game,teacher,pupil,'mentor_lesson_ended',dict(session=uid),sources=[uid],observers=[str(c.ID) for c in (teacher,pupil) if social.present(game,c)]);s['phase']='closed'
            s.get('trust',{}).pop('waiting_advice',None)
        elif command in REPLIES:
            event(value,game,teacher,pupil,'mentor_apology_answered',dict(session=uid,reply=command,pupil_chose=True),sources=[uid],outcome='accepted' if command=='forgive' else 'declined')
            s['phase']='closed' if command=='forgive' else 'heard';body=f'{pupil.name} '+('accepts the apology, though they do not begin another turn.' if command=='forgive' else 'hears the apology and asks to finish the conversation for today.' if command=='hear_only' else 'asks for more time before they talk again.')
        elif command=='demo':
            if not consent(teacher,'mentor_demo:'+str(s['demos'])):s['phase']='closed';stage='refusal';body=f'{teacher.name} would rather stop the lesson.'
            else:
                wrong=choose(game,s,'mentor_demo_'+str(s['demos']),('wrong','clear'),decision)=='wrong';s['demos']+=1
                event(value,game,teacher,pupil,'mentor_movement_demonstrated',dict(session=uid,wrong_step=wrong,pupil_watched=True),sources=[uid])
                body=f'{teacher.name} demonstrates the turn around a marked landing, '+('but sets a back paw too early and misses the moving leaf.' if wrong else 'showing how to set their paws and follow the moving leaf.')
                if wrong and choose(game,s,'own_reaction',('angry_self','patient'),decision)=='angry_self' and 'frustration' not in s['private_facts']:
                    private(value,game,s,teacher,pupil,'frustration',dict(angry_with_own_mistake=True))
        elif command=='attempt':
            if not consent(pupil,'pupil_attempt:'+str(s['attempts'])):
                f.update(pupil_requested_break=True,warning_noticed=True);s['phase']='boundary';body=f'{pupil.name} declines another attempt and asks for a break. {teacher.name} hears the request.'
            else:
                stage,extra,body=perform_attempt(value,saved,game,s,teacher,pupil,decision)
        elif command=='shout':
            if not harsh_agreed('mentor_sharp_order'):stage='refusal';body=f'{teacher.name} keeps their voice level instead.'
            else:
                before=pupil.relationships[str(teacher.ID)].trust;pupil.relationships[str(teacher.ID)].trust=before-1
                response=choose(game,s,'sharp_reaction',('flinch','bristle','quiet'),decision)
                from .mentor_contexts import audience
                watchers=audience(game,s)
                if watchers:public_observers=[str(teacher.ID),str(pupil.ID),*[str(c.ID) for c in watchers]]
                harm=event(value,game,teacher,pupil,'sharp_teaching_order',dict(session=uid,native_trust_before=before,native_trust_after=pupil.relationships[str(teacher.ID)].trust,
                    observable_response=response,command_only_no_forced_attempt=True),sources=[uid],observers=public_observers)
                f.update(harsh_source=harm['uid'],shouted=True,shout_before_demo=s['demos']==0,flinched=response=='flinch',fright_seen=response=='flinch')
                body=f'{teacher.name} raises their voice with a sharp order. {pupil.name} '+('flinches and lowers their ears.' if response=='flinch' else 'bristles.' if response=='bristle' else 'falls quiet.')
        elif command=='press':
            if not harsh_agreed('mentor_press_after_warning'):body=f'{teacher.name} respects the warning and ends the lesson.';s['phase']='closed'
            else:
                before=pupil.relationships[str(teacher.ID)].trust;pupil.relationships[str(teacher.ID)].trust=before-1
                source=event(value,game,teacher,pupil,'warning_ignored',dict(session=uid,strict_method_chosen=True,
                    teacher_had_seen_warning=True,command_only_no_forced_attempt=True,native_trust_before=before,native_trust_after=pupil.relationships[str(teacher.ID)].trust),sources=[uid])
                f.update(harsh_source=f.get('harsh_source') or source['uid'],pressed_after_warning=True,strict_method_chosen=True)
                extra['another_attempt_requested']=True;body=f'{teacher.name} sees the warning but insists on another attempt, hoping stricter teaching will help. {pupil.name} can still refuse or leave.'
        elif command=='apology':
            listener_agrees=consent(pupil,'mentor_apology_listen');mentor_agrees=consent(teacher,'mentor_own_apology')
            from .mentor_contexts import audience
            watchers=audience(game,s)
            if watchers:
                listener_agrees=listener_agrees and consent(pupil,'mentor_apology_quiet_place')
                mentor_agrees=mentor_agrees and consent(teacher,'mentor_apology_quiet_place')
            event(value,game,teacher,pupil,'mentor_apology_invitation',dict(session=uid,listener_consented=listener_agrees,mentor_chose_apology=mentor_agrees),sources=[f['harsh_source']],outcome='accepted' if listener_agrees and mentor_agrees else 'declined')
            if not listener_agrees or not mentor_agrees:s['phase']='heard';stage='refusal';body=f'{teacher.name} and {pupil.name} leave the conversation for another time.'
            else:
                if watchers:
                    event(value,game,teacher,pupil,'mentor_apology_moved_aside',dict(session=uid,destination='quiet_practice_patch',both_agreed=True),sources=[uid],observers=[str(teacher.ID),str(pupil.ID),*[str(c.ID) for c in watchers]])
                    s['scene']['place']='quiet_practice_patch'
                event(value,game,teacher,pupil,'mentor_apology_begun',dict(session=uid),sources=[f['harsh_source']])
                looked=choose(game,s,'apology_body',('look_away','stay'),decision)=='look_away'
                if looked:event(value,game,teacher,pupil,'pupil_looked_away_before_answer',dict(session=uid),sources=[uid])
                f.update(apology_spoken=True,listener_consented=True,looked_away_before_answer=looked)
                shared=[]
                for topic,fact_id in s['private_facts'].items():
                    if not consent(teacher,'mentor_share_'+topic):continue
                    fact=value['receipts']['facts'][fact_id]
                    disclosure=event(value,game,teacher,pupil,'private_disclosure',dict(fact=fact_id,owner_chose_share=True,listener_consented=True,stage='disclosure'),sources=[fact['created_by'],uid])
                    core.disclose(value['receipts'],fact_id,str(pupil.ID),disclosure['uid']);shared.append(topic)
                f.update(own_frustration_shared='frustration' in shared,stop_warning_shared='stop_warning' in shared)
                body=f'{teacher.name} takes a breath, then apologizes to {pupil.name} for how they handled the lesson.'
                if 'frustration' in shared:body+=' They admit being angry with their own mistake.'
                if 'stop_warning' in shared:body+=' They acknowledge knowing they should have stopped.'
                emit(value,saved,game,s,teacher,pupil,'apology',body)
                if game.clan.your_cat is pupil:s['phase']='awaiting_reply'
                else:
                    reply=choose(game,s,'forgiveness',REPLIES,decision);s['phase']='closed' if reply=='forgive' else 'heard'
                    event(value,game,teacher,pupil,'mentor_apology_answered',dict(session=uid,reply=reply,pupil_chose=True),sources=[uid],outcome='accepted' if reply=='forgive' else 'declined')
                    emit(value,saved,game,s,teacher,pupil,'answer',f'{pupil.name} '+('accepts the apology, though they do not begin another turn.' if reply=='forgive' else 'hears the apology and asks to finish the conversation for today.' if reply=='hear_only' else 'asks for more time before they talk again.'))
                body=None
        else:
            if command in ('together','tail_cue','repeat','demand','climb') and not consent(pupil,'mentor_'+command):
                f.update(pupil_requested_break=True,warning_noticed=True);s['phase']='boundary';stage='refusal';body=f'{pupil.name} declines and asks for a break.'
            elif command=='together':extra=dict(together_offered=True);body=f'{teacher.name} moves beside {pupil.name} and offers to repeat the movement together. The learner can choose whether to try.'
            elif command=='worry':
                if consent(pupil,'pupil_share_worry'):f['worry_heard']=True;body=f'{pupil.name} says they are worried about getting the turn wrong. {teacher.name} listens.'
                else:body=f'{pupil.name} would rather keep their thoughts private.'
            elif command=='worry_demo':extra=dict(movement_demonstrated=True);body=f'{teacher.name} shows their paw placement slowly after hearing the worry. {pupil.name} can watch or stop.'
            elif command=='landing':extra=dict(next_landing_chosen=True);body=f'{teacher.name} marks a new landing and asks {pupil.name} to think about the next leap.'
            elif command=='tail_cue':extra=dict(tail_touch_consented=True,hindleg_cue_completed=True);body=f'{pupil.name} accepts a balance cue. {teacher.name} lightly taps their hindleg with a tail, then moves away.'
            elif command=='movement_question':extra=dict(movement_question_asked=True);body=f'{teacher.name} asks where the moving leaf was heading when {pupil.name} struck.'
            elif command=='repeat':extra=dict(pupil_set_paws=True);body=f'{pupil.name} agrees to prepare another attempt and sets their paws. The next leap is still their choice.'
            elif command=='quiet_place':s['scene']['place']='quiet_practice_patch';extra=dict(quiet_patch_reached=True,no_audience=True);body=f'{teacher.name} and {pupil.name} move to a quieter patch with no spectators.'
            elif command=='wind':extra=dict(pupil_noticed_wind=True);body=f'{pupil.name} points out the bending branches and shifting wind before choosing speed. {teacher.name} acknowledges the observation.'
            elif command=='weather':extra=dict(bent_branches_observed=True);body=f'{teacher.name} looks at the wind-bent branches and reconsiders the lesson.'
            elif command=='climb':f.update(first_climb_completed=True,short_of_breath=True);body=f'{pupil.name} climbs a low branch under supervision, comes back down safely and pauses to catch their breath.'
            elif command=='climb_request':
                ask=consent(pupil,'pupil_requests_second_climb');extra=dict(pupil_requested_retry=ask);body=f'{pupil.name} '+('asks to try again, looking toward the first branch before their breathing has settled. No second climb starts yet.' if ask else 'chooses to rest instead of climbing again.')
            elif command=='scent':
                first=choose(game,s,'scent_order',('pupil','mentor'),decision)=='pupil';extra=dict(pupil_reported_scent=True,pupil_detected_first=first,mentor_acknowledged=True)
                event(value,game,teacher,pupil,'training_scent_noticed',dict(session=uid,first=str(pupil.ID) if first else str(teacher.ID),
                    source='new_local_scent_trail_observation_v1',pupil_reported=True,private_history_inferred=False),sources=[uid])
                body=f'{pupil.name if first else teacher.name} notices a fresh scent first along the short camp trail. {pupil.name} describes what they noticed; {teacher.name} listens.'
            elif command=='trail':extra=dict(pupil_chose_trail=True,account_heard_before_correction=True,other_tracks_shown=True);body=f'{pupil.name} chooses one of two practice trails and explains why. {teacher.name} listens, then points out the tracks along the other path.'
            elif command=='risk':extra=dict(turn_back_discussed=True);body=f'{teacher.name} discusses why knowing when to turn back matters more than trying to look brave.'
            elif command=='dusk':s['scene']['time_of_day']='dusk';body=f'{teacher.name} and {pupil.name} wait while daylight fades from the training hollow and shadows cover the practice marker.'
            elif command=='demand':
                if not harsh_agreed('mentor_cleaner_turn'):stage='refusal';body=f'{teacher.name} offers an ordinary correction instead of a demand.'
                else:
                    f['warning_noticed']=True;extra=dict(cleaner_turn_requested=True,pupil_grumbled=True,higher_tail_retry_completed=True)
                    body=f'{teacher.name} demands a cleaner turn. {pupil.name} grumbles but agrees to try once with their tail higher. The movement is rehearsed on the ground, without another leap.'
            elif command=='injured_command':
                if not harsh_agreed('mentor_order_despite_injury'):body=f'{teacher.name} sees the sore paw and calls a rest instead.'
                else:
                    before=pupil.relationships[str(teacher.ID)].trust;pupil.relationships[str(teacher.ID)].trust=before-1
                    proof=event(value,game,teacher,pupil,'injured_learner_ordered',dict(session=uid,native_trust_before=before,native_trust_after=pupil.relationships[str(teacher.ID)].trust,forced_attempt=False),sources=[uid])
                    f.update(harsh_source=f.get('harsh_source') or proof['uid'],warning_noticed=True)
                    extra=dict(visible_paw_condition=True,hesitation_before=True,hesitation_increased=True,order_given_no_forced_attempt=True)
                    body=f'{pupil.name} hesitates before lifting the visibly sore paw. {teacher.name} orders them to continue, and they hesitate longer. No attempt is forced.'
            elif command=='quiet_retry':extra=dict(quiet_retry_completed=True);body=f'{teacher.name} notices the flinch, takes a breath and repeats the instruction without raising their voice.'
            elif command=='boundary':
                shares=consent(pupil,'pupil_learning_boundary');extra=dict(pupil_chose_boundary=shares);body=f'{pupil.name} '+('says they want to learn but cannot continue with the lesson like this.' if shares else 'does not want to discuss the lesson yet.');s['phase']='boundary'
            elif command=='break':
                initiated=game.clan.your_cat is teacher;f['pupil_requested_break']=f.get('pupil_requested_break',False) or not initiated
                extra=dict(break_called_by_mentor=initiated,pupil_noticed_break=True);body=f'{teacher.name} calls a break. Both stop practising.';s['phase']='boundary'
            elif command=='leave':f['pupil_leaving']=True;s['phase']='leaving';body=f'{pupil.name} begins to leave. {teacher.name} gives them room.'
            elif command=='den_talk':
                accepted=consent(pupil,'apprentice_den_account');extra=dict(outside_apprentice_den=True,account_invitation_accepted=accepted,even_voice=True)
                s['scene']['place']='outside_apprentice_den';body=f'{teacher.name} waits outside the apprentice den and asks in an even voice whether {pupil.name} wants to talk. '+('They agree to hear the question.' if accepted else 'They decline, and are left alone.')
                if not accepted:s['phase']='heard'
            elif command=='return':
                agreed=consent(pupil,'tomorrow_training_plan');extra=dict(returned_to_camp=True,next_lesson_plan_agreed=agreed)
                s['scene']['place']='camp_clearing';s['phase']='closed';body=f'{teacher.name} and {pupil.name} return to the clearing without prey. '+('They agree to practise a slower turn next time.' if agreed else 'They leave the next lesson undecided.')
        if command!='end' and body is not None:emit(value,saved,game,s,teacher,pupil,stage,body,extra,observers=public_observers)
        s['commands'].append(marker);seal(value,game,s,teacher,pupil);return deepcopy(s)
    from .mentor_contexts import audience,transaction
    watchers=audience(game,data(game)['sessions'].get(uid,{}))
    if watchers:return transaction(game,teacher,pupil,operation,watchers,checkpoint)
    return confidence.transaction(game,teacher,pupil,operation,checkpoint,namespace=KEY,reader=data)


def view(game,teacher,pupil,uid):
    s=data(game)['sessions'].get(uid)
    if s is None or (s['mentor'],s['pupil'])!=(str(teacher.ID),str(pupil.ID)):raise ValueError('That mentorship lesson is unavailable.')
    saved=social.state(game);return dict(session=s,text='\n\n'.join(saved.records[key]['text'] for key in s['rows']))


from .mentor_contexts import ACTIONS as CONTEXT_ACTIONS
ACTIONS.update(CONTEXT_ACTIONS)

from .mentor_trust import ACTIONS as TRUST_ACTIONS
ACTIONS.update(TRUST_ACTIONS)

from wilder_worlds_core.mentor_lesson_schedule import install as _ww_reserved_mentor_lesson
_ww_reserved_mentor_lesson(__import__('sys').modules[__name__])
from wilder_worlds_core.mentor_lesson_menu import install as _ww_mentor_menu_read
_ww_mentor_menu_read(__import__('sys').modules[__name__])
