
from copy import deepcopy
from . import journal, lesson_support as social, lesson_dialogue as writing
from . import lesson_support as confidence, lesson_support as camp
from wilder_worlds_core import event_receipts as core

KEY='ww_parent_lessons'
ACTIONS={'demo':'Show a leaf pounce','warmup':'Try a new leaf-toss pattern','self_account':'Talk about those practice misses',
    'prepare':'Set paws and watch the leaf','try_leaf':'Try the leaf pounce','explain':'Offer another explanation',
    'tale':'Talk about the messy leap','crouch':'Show a quiet hunting crouch','recall':'Remember the crouching lesson',
    'balance':'Balance on a low branch','tail':'Play with a tail in the moss','twig':'Admire a twig catch',
    'reassure':'Talk about feeling safe','stop':'Stop and rest after a stumble'}
PHYSICAL={'demo','warmup','prepare','try_leaf','crouch','recall','balance','tail','twig'}


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),sessions={})


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or not isinstance(old.get('sessions'),dict)):raise ValueError('Saved family lessons need review. Their records have been preserved.')
    result=deepcopy(old);result['receipts']=core.read(old['receipts'],game.clan.name);events=result['receipts']['events']
    for uid,s in result['sessions'].items():
        inv=events.get(s.get('invitation')) if isinstance(s,dict) else None
        proof=events.get(s.get('state_proof')) if isinstance(s,dict) else None
        if (inv is None or uid!=inv['uid'] or uid!=s.get('uid') or inv['kind']!='parent_lesson_invitation'
                or inv['roles']!={'actor':s.get('parent'),'target':s.get('kit')} or inv['clock']!=s.get('clock')
                or s.get('phase') not in ('lesson','closed') or type(s.get('attempts')) is not int or not 0<=s['attempts']<=3
                or type(s.get('demos')) is not int or not 0<=s['demos']<=3 or not isinstance(s.get('commands'),list)
                or len(s['commands'])!=len(set(s['commands'])) or not isinstance(s.get('rows'),list)
                or not isinstance(s.get('row_hashes'),dict) or set(s['row_hashes'])!=set(s['rows'])
                or proof is None or proof['kind']!='parent_lesson_state' or proof['roles']!=inv['roles']
                or proof['metadata'].get('snapshot')!={k:v for k,v in s.items() if k!='state_proof'}):
            raise ValueError('A family lesson differs from its last completed step.')
        for key in s['rows']:
            row=saved.records.get(key);source=events.get(key)
            if (row is None or source is None or journal.digest(row)!=s['row_hashes'][key] or row.get('roles')!=inv['roles'] or source['roles']!=inv['roles']
                    or row.get('parent_lesson',{}).get('session')!=uid or row['parent_lesson'].get('event')!=key
                    or row['parent_lesson'].get('clock')!=source['clock']):raise ValueError('A family lesson contains unrelated dialogue.')
    return result


def roles(one,two):
    from wilder_worlds_core.affectionate_gifts import public_parents
    for parent,kit in ((one,two),(two,one)):
        if parent.moons>=12 and 1<=kit.moons<6 and str(parent.ID) in set(map(str,public_parents(kit))):return parent,kit
    return None


def participants(game, one, two):
    import i18n
    from scripts.cat.cats import Cat
    from wilder_worlds_core.hearing_jurisdiction import current_group, member, shunned

    if game.clan.your_cat not in (one, two) or one is two or roles(one, two) is None:
        return 'Choose a known parent and their kit, aged one to five moons.'
    if getattr(game, '_ww_weekly_turn_processing', False):
        return 'Wait for the current week to finish.'
    if i18n.config.get('locale') != 'en' or social.state(game).clan != str(game.clan.name):
        return 'The English Clan journal must be available for this lesson.'
    group = current_group(game.clan.your_cat, game.clan)
    runtime = game._wilder_worlds_runtime
    duty = runtime.get('the-warriors-path.duty-active') if 'the-warriors-path.duty-active' in runtime.capabilities else None
    for cat in (one, two):
        if (Cat.all_cats.get(str(cat.ID)) is not cat or cat.dead or cat.faded
                or group is None or not member(cat, group) or cat.status.is_lost(group)
                or shunned(cat, group) or social.away(game, cat)):
            return 'Both family members must be available in camp.'
        if duty is not None and duty(cat, game):
            return 'Wait until both family members are off duty.'
    if not all(str(b.ID) in a.relationships for a, b in ((one, two), (two, one))):
        return 'The family relationship records need review.'
    data(game)
    return '' 


def reason(game,one,two):
    error=participants(game,one,two)
    if error:return error
    last=social.ledger(game)['last'].get(str(game.clan.your_cat.ID));now=list(social.clock(game))
    if last is not None and (last[0]!=now[0] or last[1]>=now[1]):return 'You have already asked to spend time with someone in this period.'
    return ''


def review(game,one,two):
    error=reason(game,one,two)
    if error:raise ValueError(error)
    parent,kit=roles(one,two)
    return dict(clan=game.clan,player=game.clan.your_cat,parent=parent,kit=kit,
        fingerprint=journal.digest([social.context(game,parent,kit),[str(c.ID) for c in roles(parent,kit)],data(game)]))


def event(value,game,parent,kit,kind,meta=None,*,sources=(),outcome='completed',observers=None):
    return core.record(value['receipts'],kind,{'actor':str(parent.ID),'target':str(kit.ID)},list(social.clock(game)),outcome,
        [str(parent.ID),str(kit.ID)] if observers is None else observers,sources=sources,metadata=meta)


def seal(value,game,s,parent,kit):
    proof=event(value,game,parent,kit,'parent_lesson_state',dict(snapshot={k:deepcopy(v) for k,v in s.items() if k!='state_proof'}),
        sources=[s['invitation']],observers=[str(c.ID) for c in (parent,kit) if not c.dead and not c.faded and c.in_camp])
    s['state_proof']=proof['uid']


def pending(game,parent,kit):
    return next((s['uid'] for s in reversed(list(data(game)['sessions'].values()))
        if s['parent']==str(parent.ID) and s['kit']==str(kit.ID) and s['phase']=='lesson'),None)


def eligible(guard,f):
    return {
        'retry_grounded':f.get('missed') and f.get('retry_offered') and f.get('paws_grounded'),
        'near_slip':f.get('outcome')=='near' and f.get('paw_slipped'),
        'tumbled_leaf':f.get('outcome')=='tumble' and f.get('soft_landing'),
        'balanced_preparation':f.get('paws_set') and f.get('balance_demonstrated'),
        'improved_attempt':f.get('improved'),
        'repeat_demonstration_offer':f.get('repeat_demo_offered'),
        'quicker_sunny':f.get('quicker') and f.get('weather')=='sun',
        'raised_root_instruction':f.get('raised_root_observed') and f.get('weight_demonstrated'),
        'parent_uncertain':f.get('parent_own_uncertainty') and f.get('reexplanation_offered'),
        'messy_tale':f.get('messy_tale_begun') and f.get('missed'),
        'retry_landing':f.get('missed') and f.get('retry_offered') and f.get('landing_marked'),
        'near_turning_leaf':f.get('outcome')=='near' and f.get('leaf_turned'),
        'ground_pounce':f.get('outcome')=='tumble' and f.get('ground_pounced'),
        'set_paws':f.get('paws_set') and f.get('landing_marked'),
        'unhurried_offer':f.get('unhurried') and f.get('stop_permitted'),
        'parent_learning_misses':f.get('parent_learning_misses',0)>=3 and f.get('own_misses_account') and f.get('no_mocking_promised'),
        'successful_leap':f.get('outcome')=='catch' and f.get('retry_offered'),
        'early_shadow':f.get('outcome')=='early' and f.get('leaf_shadow_observed'),
        'parent_demonstrated_wrong':f.get('parent_demo_wrong') and f.get('parent_owned_error') and f.get('reexplanation_offered'),
        'escaped_leaf':f.get('missed') and f.get('leaf_escaped'),
        'moving_leaf_offer':f.get('leaf_moving') and f.get('stop_permitted'),
        'crouch_taught':f.get('crouch_demonstrated') and f.get('wind_observed') and f.get('quiet_grass_step'),
        'leaf_presented':f.get('outcome')=='catch' and f.get('leaf_presented'),
        'branch_balance':f.get('low_branch') and f.get('parent_beside') and f.get('one_paw_steps'),
        'stumbled_stop':f.get('stumbled') and f.get('rest_started'),
        'tail_pounce':f.get('tail_lowered') and f.get('kit_pounced_tail'),
        'twig_presented':f.get('crooked_twig_presented') and f.get('parent_admired'),
        'forest_reassurance':f.get('kit_asked_safety') and f.get('parent_offered_help'),
        'backward_recall':f.get('earlier_crouch_taught') and f.get('kit_recalled_backwards'),
    }.get(guard,False)


def emit(value,saved,game,s,parent,kit,stage,text,facts):
    proof=event(value,game,parent,kit,'parent_lesson_'+stage,dict(session=s['uid'],facts=facts),sources=[s['invitation']])
    options=[key for key,row in writing.candidates().items() if row['route']=='parent_lesson_'+stage and eligible(row['guard'],facts)]
    chosen=writing.select(game,saved,dict(kind='parent_lesson',uid=proof['uid'],event=deepcopy(proof)),parent,kit,options)
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=proof['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,
        category='Family lesson',text=(text+'\n'+chosen['text'] if writing.candidates()[chosen['candidate']].get('spoken') else chosen['text']) if chosen else text,
        cats=[str(parent.ID),str(kit.ID)],roles=proof['roles'],
        actors={str(c.ID):journal.actor_snapshot(c) for c in (parent,kit)},types=['interaction_result','parent_lesson'],
        parent_lesson=dict(session=s['uid'],event=proof['uid'],stage=stage,clock=list(social.clock(game))))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;s['rows'].append(row['uid']);s['row_hashes'][row['uid']]=journal.digest(row)
    for c in (parent,kit):
        if c.history.beginning is None:c.history.beginning={}
        c.history.beginning.setdefault(KEY,[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),stage=stage))
    return row


def begin(game,proposal,*,checkpoint=None):
    parent,kit=proposal['parent'],proposal['kit']
    if game.clan is not proposal['clan'] or game.clan.your_cat is not proposal['player'] or review(game,parent,kit)['fingerprint']!=proposal['fingerprint']:
        raise ValueError('The family or time changed. Ask again.')
    def operation(value,saved):
        requester=game.clan.your_cat;other=kit if requester is parent else parent
        accepted=social.willing(requester,other,'parent_lesson',list(social.clock(game)),game.clan.name)
        inv=event(value,game,parent,kit,'parent_lesson_invitation',dict(requested_by=str(requester.ID),accepted=accepted,
            known_parent=str(parent.ID),kit_age=kit.moons,parent_age=parent.moons),outcome='accepted' if accepted else 'declined')
        s=dict(uid=inv['uid'],invitation=inv['uid'],parent=str(parent.ID),kit=str(kit.ID),clock=list(social.clock(game)),
            player=str(requester.ID),phase='lesson' if accepted else 'closed',attempts=0,demos=0,rows=[],row_hashes={},commands=[],
            scene=dict(location='nursery_edge',props=['curled_leaf','low_root','soft_moss','low_fallen_branch'],
                origin='new_supervised_camp_lesson_v1',weather=camp.scene(game)['weather'],time_of_day='day'),
            facts=dict(stop_permitted=True),outcomes=[])
        value['sessions'][inv['uid']]=s
        emit(value,saved,game,s,parent,kit,'opening',f'{parent.name} and {kit.name} '+('agree to a short lesson by the nursery. Either can stop at any time.' if accepted else 'leave the lesson for another time.'),{})
        budget=social.ledger(game);budget['last'][str(requester.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        seal(value,game,s,parent,kit);return s['uid']
    return confidence.transaction(game,parent,kit,operation,checkpoint,namespace=KEY,reader=data)


def action_reason(game,parent,kit,s,command):
    if s['phase']=='closed':return 'This lesson has ended.'
    if command=='end':return ''
    if s['clock']!=list(social.clock(game)):return 'Time has moved on. End this lesson and ask again later.'
    error=participants(game,parent,kit)
    if error:return error
    if s['player']!=str(game.clan.your_cat.ID):return 'The active player changed. End this lesson.'
    if command in PHYSICAL:
        if any(c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) for c in (parent,kit)):return 'Choose a quiet conversation while either family member needs to rest.'
        if kit.moons<3 and command!='tail':return 'Wait until the kit is at least three moons old for this lesson.'
    if command=='try_leaf' and (s['demos']==0 or s['attempts']>=3):return 'Watch a demonstration first; each lesson allows three pounces.'
    if command=='demo' and s['demos']>=3:return 'Three demonstrations are enough for this lesson.'
    if command=='prepare' and s['demos']==0:return 'Watch a demonstration before setting up a pounce.'
    if command=='explain' and s['demos']==0:return 'Begin with a demonstration before offering another explanation.'
    if command=='recall' and not s['facts'].get('crouch_demonstrated'):return 'Learn the crouch before trying to remember it.'
    if command=='tale' and not s['facts'].get('missed'):return 'This lesson has no missed leap to discuss.'
    if command=='stop' and not s['facts'].get('stumbled'):return 'This lesson has no observed stumble to rest after.'
    if command=='self_account' and not s['facts'].get('parent_learning_misses'):return 'Try the new pattern before talking about your own practice misses.'
    if command not in ('demo','try_leaf') and command in s['commands']:return 'That choice has already been made this lesson.'
    return ''


def draw(game,s,label,options,decision):
    result=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,s['uid'],label])[:8],16)%len(options)]
    if result not in options:raise ValueError('That lesson outcome is unavailable.')
    return result


def advance(game,parent,kit,uid,command,*,decision=None,checkpoint=None):
    if command not in (*ACTIONS,'end'):raise ValueError('Choose a lesson action.')
    if game.clan.your_cat not in (parent,kit):raise ValueError('The active player changed.')
    def operation(value,saved):
        s=value['sessions'].get(uid)
        if s is None or (s['parent'],s['kit'])!=(str(parent.ID),str(kit.ID)):raise ValueError('That lesson is unavailable.')
        error=action_reason(game,parent,kit,s,command)
        if error:raise ValueError(error)
        f=s['facts'];body='';stage=command
        marker=command+':'+str(s['demos'] if command=='demo' else s['attempts']) if command in ('demo','try_leaf') else command
        if command=='end':
            event(value,game,parent,kit,'parent_lesson_ended',dict(session=uid),sources=[uid],
                observers=[str(c.ID) for c in (parent,kit) if not c.dead and not c.faded and c.in_camp]);s['phase']='closed'
        else:
            performer=kit if command in ('try_leaf','tail','balance','twig','recall') else parent
            requester=game.clan.your_cat
            consent=performer is requester or social.willing(requester,performer,'parent_lesson_'+command+':'+str(s['attempts'])+':'+str(s['demos']),list(social.clock(game)),game.clan.name)
            event(value,game,parent,kit,'lesson_choice_response',dict(session=uid,command=command,asked_by=str(requester.ID),performer=str(performer.ID),accepted=consent),sources=[uid],outcome='accepted' if consent else 'declined')
            if not consent:
                s['phase']='closed';emit(value,saved,game,s,parent,kit,'refusal',f'{performer.name} would rather stop. The lesson ends without another attempt.',{})
                s['commands'].append(marker);seal(value,game,s,parent,kit);return deepcopy(s)
            if command=='demo':
                if s['demos']:
                    emit(value,saved,game,s,parent,kit,'demo_offer',f'{parent.name} offers to demonstrate once more.',dict(repeat_demo_offered=True))
                outcome=draw(game,s,'parent_demo_'+str(s['demos']),('clear','wrong'),decision);s['demos']+=1
                f['parent_demo_wrong']=outcome=='wrong'
                event(value,game,parent,kit,'leaf_demonstrated',dict(session=uid,number=s['demos'],outcome=outcome,
                    wrong_step_shown=outcome=='wrong',kit_watched=True,numeric_skill_award=False),sources=[uid])
                body=f'{parent.name} tosses a curled leaf over the soft moss and demonstrates the pounce while {kit.name} watches.'
                if outcome=='wrong':body+=f' {parent.name} sets a back paw too early and misses the leaf.'
            elif command=='warmup':
                misses=0
                for i in range(3):
                    outcome=draw(game,s,'parent_practice_'+str(i),('miss','catch'),decision);misses+=outcome=='miss'
                    event(value,game,parent,kit,'parent_pattern_practice',dict(session=uid,attempt=i+1,outcome=outcome,
                        learning_new_toss_pattern=True,kit_witnessed=True),sources=[uid])
                f['parent_learning_misses']=misses;body=f'{parent.name} tries a new way of tossing the leaf before teaching it. {kit.name} watches the three practice pounces; {parent.name} misses {misses} of them.'
            elif command=='self_account':
                stage='self_account';body=f'{parent.name} talks about the misses {kit.name} just watched and promises not to mock a missed attempt.'
            elif command=='prepare':
                stage='preparation';body=f'{parent.name} shows how to set their paws beside the raised root and mark a landing place. The turning leaf casts a shadow on the moss. {kit.name} can take their time or stop.'
            elif command=='try_leaf':
                outcome=draw(game,s,'kit_attempt_'+str(s['attempts']),('tumble','near','catch','early','miss'),decision)
                previous=s['outcomes'][-1] if s['outcomes'] else None;s['attempts']+=1;s['outcomes'].append(outcome)
                scores={'tumble':0,'miss':0,'early':0,'near':1,'catch':2}
                current=dict(outcome=outcome,missed=outcome!='catch',paw_slipped=outcome=='near',soft_landing=outcome=='tumble',
                    ground_pounced=outcome=='tumble',leaf_turned=True,leaf_shadow_observed=outcome=='early',leaf_escaped=outcome!='catch',
                    paws_grounded=True,retry_offered=s['attempts']<3,landing_marked=True,
                    improved=previous is not None and scores[outcome]>scores[previous],
                    quicker=previous is not None and outcome=='catch' and previous!='catch',weather=s['scene']['weather'],
                    stumbled=outcome in ('tumble','near'))
                f.update(current)
                event(value,game,parent,kit,'kit_leaf_attempt',dict(session=uid,attempt=s['attempts'],**current,
                    supervised_by=str(parent.ID),injury_awarded=False,numeric_skill_award=False),sources=[uid])
                body=f'{kit.name} '+{'tumble':'pounces past the leaf and tumbles into the soft moss.',
                    'near':'nearly catches the turning leaf, but a paw slips on the low root.',
                    'catch':'leaps after the leaf and catches it between their paws.',
                    'early':'jumps before the leaf reaches its shadow and misses it.',
                    'miss':'pounces after the leaf, which turns out of reach.'}[outcome]

                emit(value,saved,game,s,parent,kit,'attempt_action',body,{})
                stage='attempt';body=f'{parent.name} watches the landing and offers '+('another try, without hurrying the kit.' if s['attempts']<3 else 'a rest after the third attempt.')
                if outcome=='catch':
                    emit(value,saved,game,s,parent,kit,'leaf_catch',f'{kit.name} carries the captured leaf to {parent.name}, who admires it.',dict(current,leaf_presented=True))
            elif command=='explain':
                unsure=draw(game,s,'own_explanation',('uncertain','clear'),decision)=='uncertain'
                f['parent_own_uncertainty']=unsure;body=f'{parent.name} considers their own demonstration and offers to explain again. {kit.name} can accept another demonstration or finish here.'
            elif command=='tale':body=f'{kit.name} begins an elaborate account of the messy leap. {parent.name} asks to see the movement again rather than the perfect version in the tale.'
            elif command=='crouch':
                f['crouch_demonstrated']=True
                event(value,game,parent,kit,'hunting_crouch_shown',dict(session=uid,wind_direction_checked=True,quiet_grass_step=True,
                    actual_mouse_hunt=False),sources=[uid]);body=f'{parent.name} checks the breeze and demonstrates a low, quiet step through the grass beside the nursery.'
            elif command=='recall':
                backward=draw(game,s,'kit_recall',('backward','correct'),decision)=='backward'
                f['kit_recalled_backwards']=backward;body=f'{kit.name} repeats the crouching lesson '+('with the steps almost entirely backward.' if backward else 'in the same order they were shown.')
            elif command=='balance':body=f'{parent.name} stays beside the low fallen branch while {kit.name} balances along it, one paw at a time. Both return to the ground safely.'
            elif command=='tail':body=f'{parent.name} lowers their tail into the moss. {kit.name} makes a wobbly pounce after it.'
            elif command=='twig':body=f'{kit.name} brings a crooked fallen twig to {parent.name}, who carefully admires the pretend catch.'
            elif command=='reassure':body=f'{kit.name} asks whether the forest is safe. {parent.name} promises to listen and help if something frightens them.'
            elif command=='stop':
                if not f.get('stumbled'):raise ValueError('There was no observed stumble to rest after.')
                s['phase']='closed';body=f'{parent.name} notices the stumbling paws and ends the lesson. They settle together to rest.'
            details=dict(f)
            details.update({'self_account':dict(own_misses_account=True,no_mocking_promised=True),
                'prepare':dict(paws_set=True,balance_demonstrated=True,raised_root_observed=True,weight_demonstrated=True,
                    landing_marked=True,unhurried=True,stop_permitted=True,leaf_moving=True),
                'explain':dict(reexplanation_offered=True,parent_owned_error=bool(f.get('parent_demo_wrong'))),
                'tale':dict(messy_tale_begun=True),
                'crouch':dict(wind_observed=True,quiet_grass_step=True),
                'recall':dict(earlier_crouch_taught=True),
                'balance':dict(low_branch=True,parent_beside=True,one_paw_steps=True),
                'tail':dict(tail_lowered=True,kit_pounced_tail=True),
                'twig':dict(crooked_twig_presented=True,parent_admired=True),
                'reassure':dict(kit_asked_safety=True,parent_offered_help=True),
                'stop':dict(rest_started=True)}.get(command,{}))
            emit(value,saved,game,s,parent,kit,stage,body,details)
        s['commands'].append(marker);seal(value,game,s,parent,kit);return deepcopy(s)
    return confidence.transaction(game,parent,kit,operation,checkpoint,namespace=KEY,reader=data)


def view(game,parent,kit,uid):
    s=data(game)['sessions'].get(uid)
    if s is None or (s['parent'],s['kit'])!=(str(parent.ID),str(kit.ID)):raise ValueError('That family lesson is unavailable.')
    saved=social.state(game)
    return dict(session=s,text='\n\n'.join(saved.records[key]['text'] for key in s['rows']))
