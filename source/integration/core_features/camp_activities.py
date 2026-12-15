






from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,lesson_support as confidence
from wilder_worlds_core import knowledge_receipts as receipts

KEY='ww_camp_activities'
ACTIONS={'gather':'Gather bedding materials','inspect_den':'Inspect the communal den',
    'repair_den':'Patch the drafty den','bedding':'Make moss bedding','sort_leaves':'Sort leaf bedding outside',
    'practice':'Practice hunting turns','birds':'Listen for birds','squirrels':'Watch squirrels',
    'pebbles':'Sort pebbles together','leaf_game':'Play a leaf game','short_walk':'Take a short walk',
    'explore_water':'Look for a calm pool','skip_stones':'Skip stones','fish':'Try fishing',
    'mouse_hunt':'Hunt a mouse together','groom':'Offer grooming help','count_prey':'Count the freshkill pile',
    'night_watch':'Request a shared night watch','climb':'Try climbing a branch','border_walk':'Walk toward the scent line'}
MATERIALS=('moss','branches','leaves')
OUTDOOR={'gather','short_walk','explore_water','skip_stones','fish','mouse_hunt','climb','border_walk'}
LIGHT={'pebbles','groom','bedding','count_prey'}


def fresh(clan):
    return dict(schema=1,clan=str(clan),receipts=receipts.fresh(clan),materials={k:0 for k in MATERIALS},
        patches={},facilities=dict(den=dict(inspected=False,drafty=None),bedding=dict(status='unstarted',material=None)),
        sites={},prey={},body={},attempts={})


def _stored_data(game,group=None):
    saved=social.state(game);old=saved.extra.get(state_key(game,KEY,group))
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1
            or old.get('clan')!=str(game.clan.name)
            or not isinstance(old.get('receipts'),dict)
            or any(not isinstance(old.get(k),dict) for k in ('materials','patches','facilities','sites','prey','body','attempts'))
            or set(old['materials'])!=set(MATERIALS)
            or any(type(v) is not int or v<0 for v in old['materials'].values())):
        raise ValueError('Saved camp activity resources need review. They have been preserved.')
    result=deepcopy(old);result['receipts']=receipts.read(old.get('receipts'),game.clan.name)
    balance={key:0 for key in MATERIALS}
    patches={};sites={};body={};facilities=fresh(game.clan.name)['facilities']
    for event in sorted(result['receipts']['events'].values(),key=lambda e:e['sequence']):
        delta=event['metadata'].get('materials_delta',{})
        if not isinstance(delta,dict) or set(delta)-set(MATERIALS):raise ValueError('A material receipt needs review.')
        for key,amount in delta.items():
            if type(amount) is not int:raise ValueError('A material quantity needs review.')
            balance[key]+=amount
            if key=='leaves' and balance[key]<0:raise ValueError('A camp task consumed unavailable materials.')
        meta=event['metadata']
        if event['kind']=='material_patch_observed':
            if (not isinstance(meta.get('patch'),str) or meta['patch'] in patches
                    or not isinstance(meta.get('supplies'),dict) or set(meta['supplies'])!=set(MATERIALS)
                    or any(type(n) is not int or not 0<=n<=2 for n in meta['supplies'].values())):
                raise ValueError('A saved material patch needs review.')
            patches[meta['patch']]=deepcopy(meta['supplies'])
        elif event['kind']=='materials_gathered':
            patch=patches.get(meta.get('patch'))
            if patch is None:raise ValueError('Collected materials have no observed source patch.')
            for key,amount in delta.items():
                if amount<0 or patch[key]<amount:raise ValueError('A camp patch was gathered beyond its observed supply.')
                patch[key]-=amount
        elif event['kind']=='communal_den_inspected':facilities['den']=dict(inspected=True,drafty=meta['drafty'])
        elif event['kind']=='den_gap_patched':facilities['den']['drafty']=False
        elif event['kind'] in ('bedding_completed','bedding_interrupted','bedding_argument','bedding_paused','bedding_abandoned'):
            status=event['kind'].split('_',1)[1]
            facilities['bedding']=dict(status=status,material=meta['material'],soft_moss_bottom=meta.get('soft_moss_bottom',False))
            if status=='paused':facilities['bedding']['job']=meta['session']
        elif event['kind'] in ('calm_pool_discovered','fern_bank_walk_completed'):
            key='calm_pool' if event['kind']=='calm_pool_discovered' else 'fern_bank'
            sites[key]=dict(meta['site'],discovered_by=event['uid'])
            if key=='fern_bank':sites[key]['occupants']=[]
        elif event['kind']=='calm_pool_visited':
            if 'calm_pool' not in sites or sites['calm_pool']['id']!=meta.get('site'):
                raise ValueError('A pool visit lost its discovered location.')
            sites['calm_pool']['known_by']=sorted(set(sites['calm_pool']['known_by'])|set(event['observers']))
        elif event['kind']=='grooming_reach_attempt':
            key=meta['actor']+':'+':'.join(map(str,event['clock']))
            body[key]=dict(joint_stiffness=meta['joint_stiffness'])
    if balance['leaves']!=result['materials']['leaves']:raise ValueError('Saved materials do not match their collection and use receipts.')
    if patches!=result['patches'] or facilities['bedding']!=result['facilities']['bedding']:raise ValueError('Saved camp work no longer matches its task receipts.')
    if sites!=result['sites'] or body!=result['body']:raise ValueError('Saved locations or grooming attempts need their original receipts.')
    from .owned_prey import validate_items
    validate_items(result)
    for uid,attempt in result['attempts'].items():
        proof=result['receipts']['events'].get(uid)
        if (not isinstance(attempt,dict) or attempt.get('uid')!=uid or attempt.get('action') not in ACTIONS
                or attempt.get('rows')!=[uid] or uid not in saved.records or proof is None
                or proof['kind']!='camp_activity_result' or proof['metadata'].get('activity')!=attempt['action']
                or proof['metadata'].get('facts')!=attempt.get('facts')):
            raise ValueError('A saved activity needs review.')
        row=saved.records[uid];evidence=row.get('camp_activity',{})
        if (not isinstance(evidence,dict) or evidence.get('event')!=uid or row.get('roles')!=proof['roles']
                or set(row.get('cats',()))!=set(proof['roles'].values())
                or evidence.get('action')!=attempt['action'] or evidence.get('facts')!=attempt['facts']
                or evidence.get('accepted')!=proof['metadata'].get('accepted') or evidence.get('clock')!=proof['clock']):
            raise ValueError('An activity journal entry no longer matches its committed outcome.')
    return result


def period(game):return list(social.clock(game))


def scene(game):
    from .activity_supplies import scene as current
    return current(game)


def roll(game,one,two,action,label):
    return int(journal.digest([game.clan.name,period(game),str(one.ID),str(two.ID),action,label])[:8],16)/0xffffffff


def leader(game):
    return social.leader(game)


def youngsters(game):
    from scripts.cat.cats import Cat
    return [str(c.ID) for c in Cat.all_cats.values() if social.present(game,c) and 1<=c.moons<6]


def supervised(one,two):
    return min(one.moons,two.moons)>=12 or (one.moons>=12 and str(getattr(two,'mentor',None))==str(one.ID)) or (two.moons>=12 and str(getattr(one,'mentor',None))==str(two.ID))


def reason(game,one,two,action):
    if action not in ACTIONS:return 'Choose a camp activity.'
    error=social.reason(game,one,two,'visit')
    if error:return error
    value=data(game);conditions=scene(game);biome=conditions['biome']
    if action=='gather':
        from .activity_supplies import gather_reason
        unavailable=gather_reason(game)
        if unavailable:return unavailable
    patch=value['patches'].get(':'.join(map(str,period(game))))
    if action=='gather' and patch is not None and not any(patch.values()):return 'The nearby material patch has already been gathered for this period.'
    if action in OUTDOOR and not supervised(one,two):return 'An apprentice needs their current mentor for this outing.'
    if action in OUTDOOR and (one.not_working() or two.not_working()):return 'Choose a resting activity while either cat needs to recover.'
    if action in ('gather','birds','squirrels','short_walk','climb') and biome not in ('forest','wetlands','mountainous'):
        return 'This activity needs a suitable wooded camp area.'
    if action=='repair_den':
        if not value['facilities']['den']['inspected'] or value['facilities']['den']['drafty'] is not True:return 'Inspect a drafty den first.'
        if value['materials']['moss']<1 or value['materials']['branches']<1:return 'Collect a moss bundle and a branch first.'
    if action in ('bedding','sort_leaves'):
        if value['facilities']['bedding']['status']=='paused':return 'Finish or leave the bedding already paused for a conversation first.'
        required='moss' if action=='bedding' else 'leaves'
        if value['materials'][required]<1:return 'Collect the bedding material first.'
    if action=='practice' and not supervised(one,two):return 'Choose an adult practice partner or your current mentor.'
    if action=='birds':
        deaf={'deaf','deafness','partial hearing loss'}
        if conditions['weather']=='rain' or any(deaf.intersection(getattr(c,'permanent_condition',{})) for c in (one,two)):
            return 'Choose a different quiet activity for this pair today.'
    if action=='leaf_game' and conditions['season']!='leaf-fall':return 'This leaf game is available in leaf-fall.'
    if action in ('skip_stones','fish') and 'calm_pool' not in value['sites']:return 'Discover a calm, accessible pool first.'
    if action in ('skip_stones','fish') and value['sites']['calm_pool'].get('home')!=activity_home(game):
        return 'Rediscover an accessible pool in your current home territory first.'
    if action in ('skip_stones','fish') and not {str(one.ID),str(two.ID)}.intersection(value['sites']['calm_pool']['known_by']):
        return 'Choose a companion who knows the way to the calm pool, or discover it together first.'
    if action=='explore_water':
        from .activity_supplies import has_water as home_water
        if not home_water(game):return 'No suitable significant water is recorded in your current home territory.'
    if action=='mouse_hunt' and biome not in ('forest','wetlands','plains'):return 'Choose a habitat that supports this mouse hunt.'
    if action=='count_prey' and (leader(game) is None or not youngsters(game) or getattr(game.clan,'freshkill_pile',None) is None):
        return 'This stock-count task needs a Clan leader, a real freshkill pile and young cats present.'
    if action=='night_watch' and (min(one.moons,two.moons)<12 or leader(game) is None
            or any(str(c.status.rank) not in ('warrior','deputy','leader') for c in (one,two))):
        return 'A shared night watch needs two adult guards and an available Clan leader.'
    if action in ('mouse_hunt','fish','practice','leaf_game','climb') and any(bool(getattr(getattr(c,'pelt',None),'paralyzed',False)) for c in (one,two)):
        return 'Choose a supported resting activity for this pair.'
    if action=='night_watch':
        if any((c.history.beginning or {}).get('brook_tick_duty',{}).get('status')=='active' for c in (one,two)):
            return 'Finish the current assigned duty before requesting another watch.'
        if {'deaf','deafness'}.intersection(getattr(one,'permanent_condition',{})) or {'blind','blindness'}.intersection(getattr(two,'permanent_condition',{})):
            return 'Choose a different supported guard assignment for this pair.'
    if action=='squirrels' and any({'deaf','deafness'}.intersection(getattr(c,'permanent_condition',{})) for c in (one,two)):
        return 'Choose a different supported activity for this pair.'
    return ''


def review(game,one,two,action):
    error=reason(game,one,two,action)
    if error:raise ValueError(error)
    return dict(clan=game.clan,actor=one,target=two,action=action,
        fingerprint=journal.digest([social.context(game,one,two),data(game),scene(game)]))


def event(value,game,one,two,kind,metadata,*,outcome='completed',sources=()):
    observers=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp] if kind in ('owned_prey_released','bedding_abandoned') else [str(one.ID),str(two.ID)]
    return receipts.record(value['receipts'],kind,{'actor':str(one.ID),'target':str(two.ID)},period(game),outcome,
        observers,metadata=metadata,sources=sources)


def material_change(value,game,one,two,delta,kind,**details):
    from .activity_supplies import material_change as current
    return current(value,game,one,two,delta,kind,**details)


def held_prey(value,owner,now,species=None):
    return [item for item in value['prey'].values() if item['owner']==str(owner) and item['remaining']>0
        and item['expires']>now and not item.get('reserved') and (species is None or item['species']==species)]


def caught(value,game,one,two,species):
    from .owned_prey import produce
    production=produce()
    proof=event(value,game,one,two,'individual_prey_caught',dict(species=species,catcher=str(two.ID),flusher=str(one.ID),
        native_food_units=production['amount'],native_production=production,
        producer='native_shared_hunt_v1',ordinary_patrol_probability_claimed=False))
    uid=journal.digest(['individual_catch',proof['uid']])
    value['prey'][uid]=dict(id=uid,species=species,owner=str(two.ID),caught_by=proof['uid'],produced=1.0,
        remaining=1.0,expires=(receipts.tick(period(game))//4+4)*4,location='camp',reserved=None)
    return uid


def perform(value,game,one,two,action,draw):
    conditions=scene(game);facts=dict(action=action,completed=False,conditions=conditions)
    event(value,game,one,two,'activity_conditions_observed',conditions)
    moved=action in OUTDOOR
    if moved:
        one.in_camp=two.in_camp=0
        event(value,game,one,two,'camp_activity_departed',dict(destination='local_camp_surroundings',native_in_camp=[False,False]))
    try:
        if action in ('skip_stones','fish'):
            site=value['sites']['calm_pool']
            event(value,game,one,two,'calm_pool_visited',dict(site=site['id'],guide_known=True))
            site['known_by']=sorted(set(site['known_by'])|{str(one.ID),str(two.ID)})
        if action=='gather':
            key=':'.join(map(str,period(game)))
            if key not in value['patches']:
                supplies=dict(moss=2,branches=2,leaves=2 if conditions['season']=='leaf-fall' else 0)
                event(value,game,one,two,'material_patch_observed',dict(patch=key,supplies=supplies,origin='new_local_material_patch_v1'))
                value['patches'][key]=deepcopy(supplies)
            patch=value['patches'][key]
            gathered={k:min(1,patch[k]) for k in MATERIALS}
            if not any(gathered.values()):raise ValueError('The nearby material patch has already been gathered for this period.')
            for k,n in gathered.items():patch[k]-=n
            material_change(value,game,one,two,gathered,'materials_gathered',patch=key,new_current_collection=True)
            facts.update(completed=True,collected=gathered)
        elif action=='inspect_den':
            den=value['facilities']['den'];den['inspected']=True
            if den['drafty'] is None:den['drafty']=draw('den_gap')<.8
            event(value,game,one,two,'communal_den_inspected',dict(drafty=den['drafty']))
            facts.update(completed=True,den_drafty=den['drafty'])
        elif action=='repair_den':
            material_change(value,game,one,two,dict(moss=-1,branches=-1),'den_materials_used')
            value['facilities']['den']['drafty']=False
            event(value,game,one,two,'den_gap_patched',dict(branch_braced_by=str(one.ID),moss_placed_by=str(two.ID),draft_stopped=True))
            facts.update(completed=True,draft_stopped=True,gust_checked=conditions['weather']=='wind')
        elif action in ('bedding','sort_leaves'):
            material='moss' if action=='bedding' else 'leaves'
            material_change(value,game,one,two,{material:-1},'bedding_material_allocated')
            conflict=draw('coordination')<.2
            rain=action=='sort_leaves' and (conditions['weather']=='rain' or draw('shower')<.25)
            status='interrupted' if rain else 'argument' if conflict else 'completed'
            soft=material=='moss' and status=='completed' and draw('bedding_preference')<.85
            if soft:event(value,game,one,two,'bedding_layout_requested',dict(requested_by=str(two.ID),base='soft_moss',actor_tried_layout=True))
            if conflict and not rain:
                for attempt in range(2):event(value,game,one,two,'bedding_reordered',dict(actor=str(one.ID),target_previous_work=True,attempt=attempt+1))
            value['facilities']['bedding']=dict(status=status,material=material,soft_moss_bottom=soft)
            event(value,game,one,two,'bedding_'+status,dict(material=material,
                actor_reordered_target_work=2 if conflict and not rain else 0,rain_scattered_leaves=rain,soft_moss_bottom=soft))
            facts.update(completed=status=='completed',bedding_status=status,bedding_material=material,
                soft_moss_bottom=soft)
        elif action=='practice':
            completed=draw('coordination')>=.35
            event(value,game,one,two,'practice_turns',dict(completed_turns=3 if completed else 0,
                target_sprang_early=not completed,actor_offered_retry=not completed,supervised=supervised(one,two),numeric_skill_award=False))
            facts.update(completed=completed,turns_matched=completed,target_sprang_early=not completed)
        elif action=='mouse_hunt':
            chance=min(.9,.5+min(200,float(getattr(two,'experience',0)))/1000)
            success=draw('catch')<chance
            if success:
                uid=caught(value,game,one,two,'mouse')
                credit=draw('credit')<.85
                if credit:event(value,game,one,two,'catch_credit_acknowledged',dict(item=uid,credited=str(one.ID),acknowledged_by=str(two.ID)))
                facts.update(completed=True,item=uid,mouse_caught=True,credit_acknowledged=credit)
            else:facts.update(mouse_caught=False)
        elif action=='explore_water':
            site=dict(id=site_id(game,'calm_pool'),
                name='the calm pool',kind='calm_shallow_pool',calm=True,accessible_bank=True,
                home=activity_home(game),
                source='new_local_water_observation_v1',known_by=[str(one.ID),str(two.ID)])
            proof=event(value,game,one,two,'calm_pool_discovered',dict(site=site))
            value['sites']['calm_pool']=dict(site,discovered_by=proof['uid']);facts.update(completed=True,pool_discovered=True)
        elif action=='skip_stones':
            target_skipped=draw('target_skip')<.75;actor_skipped=draw('actor_skip')<.5
            event(value,game,one,two,'stones_thrown',dict(site=value['sites']['calm_pool']['id'],
                target_skipped=target_skipped,actor_skipped=actor_skipped))
            facts.update(completed=True,target_skipped=target_skipped,actor_sank=not actor_skipped)
        elif action=='fish':
            success=draw('catch')<.45
            if success:facts.update(completed=True,item=caught(value,game,one,two,'fish'),fish_caught=True)
            else:
                event(value,game,one,two,'fishing_miss',dict(site=value['sites']['calm_pool']['id'],target_lunged_at_surface=True,
                    floating_leaf_splashed_actor=True,prey_produced=0))
                facts.update(fish_caught=False,wet_leaf_splash=True)
        elif action=='birds':
            event(value,game,one,two,'bird_calls_listened_to',dict(duration='afternoon',
                friendly_call_identification_debate=True,species_identification_not_awarded=True))
            facts.update(completed=True,birdsong_heard=True)
        elif action=='squirrels':
            funny=draw('squirrel')<.7
            event(value,game,one,two,'squirrel_observed',dict(species='squirrel',squirrel_scolded=funny,
                actor_scolded_back=funny,target_laughed_off_balance_in_fern=funny,prey_captured=False))
            facts.update(completed=True,squirrel_exchange=funny)
        elif action=='leaf_game':
            missed=draw('leaf_catch')<.6
            event(value,game,one,two,'leaf_game_played',dict(curled_leaf_tossed=True,target_caught_leaf=not missed,target_pounced_shadow=missed))
            facts.update(completed=True,leaf_missed=missed)
        elif action=='pebbles':
            limiting={'sprain','broken leg','dislocated joint','torn leg muscle'}
            sore=any(name in limiting and row.get('revealed',True) is True for name,row in two.injuries.items())
            sore=sore and bool(two.not_working())
            event(value,game,one,two,'pebbles_sorted',dict(color_sorting_only=True,running_restriction_observed=sore,physical_running_ability_inferred=False))
            facts.update(completed=True,run_restricted=sore)
        elif action=='short_walk':
            site=dict(id=site_id(game,'fern_bank'),name='the fern bank',
                kind='quiet_fern_clearing',path=['camp','camp_edge','fern_bank'],accessible=True,known_by=[str(one.ID),str(two.ID)])
            proof=event(value,game,one,two,'fern_bank_walk_completed',dict(site=site,target_requested_stop=True,request_respected=True))
            value['sites']['fern_bank']=dict(site,discovered_by=proof['uid'],occupants=[])
            facts.update(completed=True,fern_bank_reached=True,target_elder=str(two.status.rank)=='elder' and two.moons>=120)
        elif action=='groom':
            key=str(two.ID)+':'+':'.join(map(str,period(game)))
            body=value['body'].setdefault(key,dict(joint_stiffness=two.moons>=120 and draw('reach')<.6))
            difficulty=body['joint_stiffness']
            event(value,game,one,two,'grooming_reach_attempt',dict(actor=str(two.ID),joint_stiffness=difficulty,
                shoulder_reached_without_help=not difficulty,origin='new_functional_grooming_attempt_v1',medical_diagnosis_claimed=False))
            if difficulty:
                event(value,game,one,two,'grooming_assistance',dict(help_welcomed=True,shoulder_groomed=True,joint_stiffness_cured=False))
            facts.update(completed=difficulty,joint_difficulty=difficulty,grooming_help=difficulty,target_elder=str(two.status.rank)=='elder' and two.moons>=120)
        elif action=='count_prey':
            pile=game.clan.freshkill_pile;before=deepcopy(pile.active_pile)
            counted_first=sum(pile.active_pile.values());counted_second=sum(pile.active_pile.values())
            event(value,game,one,two,'stock_count_authorized',dict(leader=str(leader(game).ID),youngsters=youngsters(game),
                count_by=str(two.ID),youngsters_kept_clear_by=str(one.ID),counted_twice=[counted_first,counted_second],
                pile_before=before,pile_after=deepcopy(pile.active_pile)))
            facts.update(completed=True,stock_counted=True,youngsters_present=True)
        elif action=='night_watch':
            event(value,game,one,two,'night_watch_authorized',dict(leader=str(leader(game).ID),duration='dusk_to_dawn',
                actor_listened=True,target_watched=True,completed=True,extra_metabolic_intervals=0))
            facts.update(completed=True,night_watch_complete=True)
        elif action=='climb':
            rotten=draw('branch_condition')<.5
            event(value,game,one,two,'climbing_branch_inspected',dict(rotten=rotten,target_refused_climb=rotten,climb_started=False))
            if not rotten:event(value,game,one,two,'safe_branch_climbed',dict(before='ground',via='low_branch',after='ground'))
            facts.update(completed=not rotten,rotten_branch_refused=rotten)
        elif action=='border_walk':
            pickup=event(value,game,one,two,'pebble_picked_up',dict(holder=str(one.ID),origin='local_ground',individual_item=True))
            event(value,game,one,two,'scent_line_reached',dict(home_clan=str(game.clan.name),border_crossed=False,
                target_refused_further_travel=True,carried_pebble_dropped=True,pebble_pickup=pickup['uid']),sources=[pickup['uid']])
            facts.update(border_stop=True,completed=False)
    finally:
        if moved:
            one.in_camp=two.in_camp=1
            event(value,game,one,two,'camp_activity_returned',dict(native_in_camp=[True,True]))
    return facts


def eligible(name,facts):
    return {
        'draft_gust':facts.get('draft_stopped') and facts.get('gust_checked'),
        'draft_stopped':facts.get('draft_stopped'),
        'stone_skip_miss':facts.get('target_skipped') and facts.get('actor_sank'),
        'leaf_rain_interruption':facts.get('bedding_status')=='interrupted' and facts.get('bedding_material')=='leaves',
        'credited_mouse':facts.get('mouse_caught') and facts.get('credit_acknowledged'),
        'soft_moss_bottom':facts.get('soft_moss_bottom'),
        'turns_matched':facts.get('turns_matched'),
        'early_spring':facts.get('target_sprang_early'),
        'birdsong':facts.get('birdsong_heard'),
        'welcomed_joint_help':facts.get('joint_difficulty') and facts.get('grooming_help') and facts.get('target_elder'),
        'authorized_stock_count':facts.get('stock_counted') and facts.get('youngsters_present'),
        'failed_fish_leaf':facts.get('fish_caught') is False and facts.get('wet_leaf_splash'),
        'squirrel_exchange':facts.get('squirrel_exchange'),
        'accessible_pebbles':facts.get('run_restricted'),
        'rotten_branch':facts.get('rotten_branch_refused'),
        'leaf_shadow':facts.get('leaf_missed'),
        'border_limit':facts.get('border_stop'),
        'elder_walk':facts.get('fern_bank_reached') and facts.get('target_elder'),
        'bedding_argument':facts.get('bedding_status')=='argument',
        'night_watch':facts.get('night_watch_complete'),
    }.get(name,False)


def commit(game,proposal,*,checkpoint=None,draw=None):
    one,two,action=proposal['actor'],proposal['target'],proposal['action']
    if game.clan is not proposal['clan']:raise ValueError('The active Clan changed.')
    current=review(game,one,two,action)
    if current['fingerprint']!=proposal['fingerprint']:raise ValueError('The cats, supplies or activity conditions changed. Review the activity again.')
    def operation(value,saved):
        first_sequence=value['receipts']['sequence']
        accepted=social.willing(one,two,'camp_'+action,period(game),game.clan.name)
        facts=perform(value,game,one,two,action,draw or (lambda label:roll(game,one,two,action,label))) if accepted else dict(action=action,completed=False)
        outcome='completed' if facts['completed'] else 'unfinished' if accepted else 'declined'
        causes=[e['uid'] for e in value['receipts']['events'].values() if e['sequence']>first_sequence]
        proof=event(value,game,one,two,'camp_activity_result',dict(activity=action,accepted=accepted,facts=facts),outcome=outcome,sources=causes)
        options=[key for key,row in writing.candidates().items() if row['route']=='camp_activity' and eligible(row['guard'],facts)]
        chosen=writing.select(game,saved,dict(kind='camp_activity',uid=proof['uid'],event=deepcopy(proof)),one,two,options)
        text=chosen['text'] if chosen else (f'{one.name} and {two.name} spend time together. '+{
            'gather':'They bring the collected bedding materials back to camp.',
            'inspect_den':'They finish checking the den for gaps.',
            'repair_den':'Their patch holds, keeping the draft outside.',
            'bedding':'They settle the last piece of moss into the bedding.',
            'sort_leaves':'The leaf bedding is ready to use.',
            'practice':'Their practice turns grow steadier.',
            'birds':'They listen quietly for the next bird call.',
            'squirrels':'They watch a squirrel moving through the branches.',
            'pebbles':'They arrange the pebbles in small groups of color.',
            'leaf_game':'They take turns tossing the curled leaf.',
            'short_walk':'They return to camp after stopping at the fern bank.',
            'explore_water':'They find a calm pool with a bank they can reach.',
            'skip_stones':'Their thrown pebbles ripple the pool.',
            'fish':f'{two.name} brings the caught fish back to camp.',
            'mouse_hunt':f'{two.name} brings the caught mouse back to camp.',
            'groom':f'{one.name} helps groom the fur {two.name} could not reach.',
            'count_prey':'They finish counting the freshkill pile.',
            'night_watch':'Their watch ends at dawn.',
            'climb':'They climb the low branch and return to the ground.',
        }.get(action,'They finish the activity.') if facts['completed'] else
            f'{one.name} and {two.name} leave the activity unfinished.' if accepted else f'{two.name} declines the activity. {one.name} respects the answer.')
        sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
        row=dict(uid=proof['uid'],moon=game.clan.age,observed_moon=game.clan.age,category=ACTIONS[action],
            text=text,types=['interaction_result','camp_activity'],roles={'actor':str(one.ID),'target':str(two.ID)},
            cats=[str(one.ID),str(two.ID)],actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},
            interaction_sequence=sequence,camp_activity=dict(group=scope(game),action=action,accepted=accepted,facts=facts,event=proof['uid'],clock=period(game)))
        if chosen:row['writing_dialogue']=chosen
        saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence
        budget=social.ledger(game);budget['last'][str(one.ID)]=period(game);saved.extra[social.KEY]=budget
        value['attempts'][row['uid']]=dict(uid=row['uid'],action=action,rows=[row['uid']],facts=facts)
        from .activity_stories import save_activity_story
        save_activity_story(game,saved,one,two,row,proof)
        for a,b in ((one,two),(two,one)):
            relation=a.relationships[str(b.ID)]
            if facts['completed']:relation.like+=1;relation.trust+=1
            relation.log.append(text)
        store(game,value)
        return dict(uid=row['uid'],accepted=accepted,completed=facts['completed'],text=text)
    return confidence.transaction(game,one,two,operation,checkpoint,namespace=state_key(game,KEY),reader=data)


from .activity_supplies import state_key, home as activity_home, site_id, scope

def data(game,group=None):
    from .activity_supplies import read
    return read(game,_stored_data(game,group),group)

def store(game,value,group=None):
    from .activity_supplies import store as current
    return current(game,value,KEY,group)
