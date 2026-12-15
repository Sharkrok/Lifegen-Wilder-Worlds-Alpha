
from copy import deepcopy
from . import journal,lesson_support as social,camp_activities as camp
from wilder_worlds_core import knowledge_receipts as receipts
from .activity_supplies import home, site_id, scope

KINDS={'camp':'Talk in camp','meal':'Ask to eat first','walk':'Share on a quiet walk','bedding':'Sort bedding, then talk'}


def reason(game,one,two,kind):
    if kind not in KINDS:return 'Choose where to have this conversation.'
    if kind=='camp':return ''
    if kind=='meal':return ''
    error=camp.reason(game,one,two,'short_walk' if kind=='walk' else 'bedding')
    if error:return error
    if kind=='walk':
        site=camp.data(game)['sites'].get('fern_bank',{})
        if (site.get('id')!=site_id(game,'fern_bank')
                or not {str(one.ID),str(two.ID)}<=set(site.get('known_by',()))):
            return 'Take a short walk to discover the fern-bank route together first.'
    return ''


def fingerprint(game,kind):
    return None if kind=='camp' else journal.digest([camp.data(game),home(game)])


def proof(store,game,one,two,kind,metadata,*,sources=()):
    observers=[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp] if kind in ('mouse_offer_ended','bedding_work_left_unfinished') else [str(one.ID),str(two.ID)]
    return receipts.record(store,kind,{'actor':str(one.ID),'target':str(two.ID)},list(social.clock(game)),
        'completed',observers,sources=sources,metadata=metadata)


def bridge(store,game,one,two,kind,resource,session,*,causes=(),**details):
    return proof(store,game,one,two,kind,dict(session=session['uid'],camp_receipt=resource['uid'],
        camp_digest=journal.digest(resource),resource_group=session['resource_group'],**details),sources=[session['invitation'],*causes])


def start(game,saved,session,one,two,store,emit):
    kind=session.get('context_kind','camp')
    if kind=='camp':return
    accepted=social.willing(one,two,'confidence_'+kind,list(social.clock(game)),game.clan.name)
    decision=proof(store,game,one,two,'confidence_context_response',dict(session=session['uid'],
        resource_group=session['resource_group'],context_kind=kind,player_requested=True,npc_accepted=accepted),sources=[session['invitation']])['uid']
    session['context']=dict(kind=kind,status='declined',decision=decision)
    if not accepted:
        emit('context',f'{two.name} prefers to stay and talk. {one.name} settles beside them.')
        return
    if kind=='walk':
        site=deepcopy(camp.data(game,session['resource_group'])['sites']['fern_bank'])
        session['context']=dict(kind=kind,status='ready',decision=decision,site=site,
            home=home(game))
        event=proof(store,game,one,two,'quiet_walk_accepted',dict(session=session['uid'],site=site,
            player_chose_walk=True,npc_accepted=True,return_without_further_discussion=True),sources=[session['invitation']])
        session['context']['plan']=event['uid']
        emit('context',f'{two.name} agrees to a quiet walk to the fern bank when {one.name} is ready to share.')
        return
    value=camp.data(game,session['resource_group'])
    if kind=='meal':
        items=[item for item in camp.held_prey(value,two.ID,receipts.tick(list(social.clock(game))),'mouse') if item['remaining']==1.0]
        if not items:
            session['context']['status']='unavailable'
            session['context']['unavailable']=proof(store,game,one,two,'mouse_offer_unavailable',
                dict(session=session['uid'],npc_checked_owned_fresh_mouse=True,available=False),sources=[decision])['uid']
            emit('context',f'{two.name} has no fresh mouse to offer. They settle down to talk instead.')
            return
        item=items[0]
        resource=camp.event(value,game,one,two,'owned_prey_reserved',dict(item=item['id'],session=session['uid'],owner=str(two.ID)))
        item.update(reserved=session['uid'],location='conversation')
        camp.store(game,value,session['resource_group'])
        event=bridge(store,game,one,two,'owned_mouse_presented',resource,session,item=item['id'],owner=str(two.ID),
            player_chose_meal=True,npc_offered=True,physically_present=True)
        session['context']=dict(kind='meal',status='offered',decision=decision,item=item['id'],offer=event['uid'])
        emit('meal_offer',f'{two.name} brings their mouse and offers to share it before talking.',
            metadata=dict(mouse_offer=event['uid']),sources=[session['invitation'],event['uid']])
    else:
        camp.material_change(value,game,one,two,{'moss':-1},'bedding_material_allocated',session=session['uid'])
        resource=camp.event(value,game,one,two,'bedding_paused',dict(session=session['uid'],material='moss',
            soft_moss_bottom=False,sorting_started=True,work_paused_for_conversation=True,completed_parts=1,total_parts=3))
        value['facilities']['bedding']=dict(status='paused',material='moss',soft_moss_bottom=False,job=session['uid'])
        camp.store(game,value,session['resource_group'])
        event=bridge(store,game,one,two,'bedding_work_paused',resource,session,actual_sorting_started=True)
        session['context']=dict(kind='bedding',status='paused',decision=decision,start=event['uid'])
        emit('context',f'{one.name} and {two.name} begin sorting the moss, then put their work aside to talk.')


def release_food(game,saved,session,one,two,store,why):
    context=session.get('context',{})
    if context.get('kind')!='meal' or context.get('status')!='offered':return
    value=camp.data(game,session['resource_group']);item=value['prey'][context['item']]
    if item['reserved']!=session['uid']:raise ValueError('This meal no longer belongs to the conversation.')
    resource=camp.event(value,game,one,two,'owned_prey_released',dict(item=item['id'],session=session['uid'],reason=why))
    item.update(reserved=None,location='camp');camp.store(game,value,session['resource_group'])
    context['end']=bridge(store,game,one,two,'mouse_offer_ended',resource,session,item=item['id'],reason=why,
        causes=[context['offer']])['uid']
    context['status']='eaten' if why=='eaten' else 'not_eaten'


def eat(game,saved,session,one,two,store,emit):
    context=session.get('context',{})
    if session['phase']!='awaiting' or context.get('kind')!='meal' or context.get('status')!='offered':
        raise ValueError('There is no accepted mouse offer waiting for this conversation.')
    value=camp.data(game,session['resource_group']);item=value['prey'][context['item']];now=receipts.tick(list(social.clock(game)))
    if item['reserved']!=session['uid'] or item['remaining']!=1.0 or item['expires']<=now:
        raise ValueError('That mouse is no longer available to eat. End the offer and keep talking.')
    from .owned_prey import consume
    for eater in (one,two):
        native=consume(game,eater,.5,max(1,min(4,(item['expires']-now+3)//4)))
        resource=camp.event(value,game,one,two,'owned_prey_consumed',dict(item=item['id'],session=session['uid'],
            eater=str(eater.ID),amount=.5,native=native))
        item['remaining']=round(item['remaining']-.5,2)
        bridge(store,game,one,two,'shared_mouse_portion_eaten',resource,session,item=item['id'],eater=str(eater.ID),amount=.5)
    camp.store(game,value,session['resource_group'])
    release_food(game,saved,session,one,two,store,'eaten')
    emit('meal_eaten',f'{one.name} and {two.name} each eat half the offered mouse. The conversation can wait.')


def before_share(game,saved,session,one,two,store,emit):
    release_food(game,saved,session,one,two,store,'share_instead')
    context=session.get('context',{})
    if context.get('kind')!='walk' or context.get('status')!='ready':return


    site=camp.data(game,session['resource_group'])['sites'].get('fern_bank',{})
    if (site!=context['site'] or context['home']!=home(game)
            or one.not_working() or two.not_working() or not camp.supervised(one,two)):
        raise ValueError('The planned walk is no longer available. End this conversation and review another setting.')
    one.in_camp=two.in_camp=0
    departed=proof(store,game,one,two,'confidence_walk_departed',dict(session=session['uid'],path=site['path'],
        before='camp',after='fern_bank',native_in_camp=[False,False]),sources=[context['plan']])
    context.update(status='at_fern_bank',departure=departed['uid'])
    emit('walk_arrived',f'{one.name} and {two.name} follow the familiar path to the fern bank.')


def after_share(game,saved,session,one,two,store,emit,disclosure):
    context=session.get('context',{})
    if context.get('kind')!='walk' or context.get('status')!='at_fern_bank':return
    one.in_camp=two.in_camp=1
    event=proof(store,game,one,two,'confidence_walk_returned',dict(session=session['uid'],
        path=list(reversed(context['site']['path'])),before='fern_bank',after='camp',
        native_in_camp=[True,True],no_further_secret_discussion=True),sources=[context['departure'],disclosure])
    context.update(status='returned',returned=event['uid'])


def end_work(game,saved,session,one,two,store,emit,resume=False):
    context=session.get('context',{})
    if context.get('kind')!='bedding' or context.get('status')!='paused':
        if resume:raise ValueError('No bedding was paused for this conversation.')
        return
    value=camp.data(game,session['resource_group']);bed=value['facilities']['bedding']
    if bed.get('status')!='paused' or bed.get('job')!=session['uid']:raise ValueError('The paused bedding work changed.')
    accepted=bool(resume and social.willing(one,two,'resume_confidence_bedding',list(social.clock(game)),game.clan.name))
    closer=bool(accepted and social.willing(one,two,'closer_bedding_work',list(social.clock(game)),game.clan.name))
    kind='bedding_completed' if accepted else 'bedding_abandoned'
    resource=camp.event(value,game,one,two,kind,dict(session=session['uid'],material='moss',soft_moss_bottom=False,
        actor_chose_resume=resume,npc_accepted=accepted,target_worked_closer=closer,
        completed_parts=3 if accepted else 1,total_parts=3,no_secret_discussion=True))
    value['facilities']['bedding']=dict(status='completed' if accepted else 'abandoned',material='moss',soft_moss_bottom=False)
    camp.store(game,value,session['resource_group'])
    event=bridge(store,game,one,two,'bedding_work_resumed' if accepted else 'bedding_work_left_unfinished',resource,session,causes=[context['start']],
        actor_chose_resume=resume,npc_accepted=accepted,target_worked_closer=closer,no_secret_discussion=True,
        prior_phase=session['phase'],start=context['start'])
    context.update(status='completed' if accepted else 'abandoned',end=event['uid'])
    if all(not c.dead and not c.faded and c.in_camp for c in (one,two)):
        emit('resumed_work' if accepted else 'work_left',
            f'{one.name} and {two.name} return to sorting the bedding.' if accepted else 'They leave the partially sorted bedding unfinished.',
            metadata=dict(work_resumed=event['uid']),sources=[event['uid'],session['invitation']])


def validate(game,session,store):
    kind=session.get('context_kind','camp')
    invitation=store['events'][session['invitation']]
    if kind not in KINDS or kind!=invitation['metadata'].get('context_kind','camp'):
        raise ValueError('The saved conversation setting needs review.')
    scope(game,session.get('resource_group'))
    context=session.get('context',{})
    if kind=='camp':
        if context:raise ValueError('An ordinary conversation contains an unexpected physical task.')
        return
    if not context:
        if session['phase'] in ('postponed','declined','closed'):return
        raise ValueError('The chosen conversation setting lost its outcome.')
    allowed={'meal':{'declined','unavailable','offered','eaten','not_eaten'},'walk':{'declined','ready','returned'},
        'bedding':{'declined','paused','completed','abandoned'}}
    if context.get('kind')!=kind or context.get('status') not in allowed[kind]:
        raise ValueError('A saved conversation task needs review.')
    roles={'actor':session['actor'],'target':session['target']}
    decision=store['events'].get(context.get('decision'),{})
    if (decision.get('kind')!='confidence_context_response' or decision.get('roles')!=roles
            or decision.get('metadata',{}).get('session')!=session['uid']
            or decision['metadata'].get('resource_group')!=session.get('resource_group')
            or decision['metadata'].get('context_kind')!=kind or decision['metadata'].get('player_requested') is not True
            or decision['metadata'].get('npc_accepted') is not (context['status']!='declined')):
        raise ValueError('The saved activity no longer matches the NPC response.')
    if context['status']=='declined':return
    required={'offered':('offer','item'),'eaten':('offer','item','end'),'not_eaten':('offer','item','end'),
        'unavailable':('unavailable',),'ready':('plan','site','home'),'returned':('plan','site','home','departure','returned'),
        'paused':('start',),'completed':('start','end'),'abandoned':('start','end')}[context['status']]
    if any(name not in context for name in required):raise ValueError('A saved conversation task lost a required physical step.')
    resources=None
    for name in ('offer','start','end','plan','departure','returned','unavailable'):
        if name not in context:continue
        event=store['events'].get(context[name])
        if event is None or event['roles']!={'actor':session['actor'],'target':session['target']} or event['metadata'].get('session')!=session['uid']:
            raise ValueError('A physical conversation task lost its participants or source.')
        meta=event['metadata']
        if 'camp_receipt' in meta:
            if meta.get('resource_group')!=session['resource_group']:raise ValueError('The conversation lost its original camp.')
            resources=resources or camp.data(game,session['resource_group'])
            original=resources['receipts']['events'].get(meta['camp_receipt'])
            if original is None or journal.digest(original)!=meta.get('camp_digest'):
                raise ValueError('A conversation no longer matches its original resource receipt.')
    if context['status']=='unavailable':
        unavailable=store['events'][context['unavailable']]
        if unavailable['kind']!='mouse_offer_unavailable' or unavailable['metadata'].get('available') is not False:
            raise ValueError('An unavailable offer lost the NPC answer.')
    if kind=='walk':
        plan=store['events'][context['plan']]
        if plan['kind']!='quiet_walk_accepted' or plan['metadata'].get('site')!=context['site']:
            raise ValueError('The saved walk changed its accepted destination.')
        if context['status']=='returned':
            departure=store['events'][context['departure']];returned=store['events'][context['returned']]
            if (departure['kind']!='confidence_walk_departed' or returned['kind']!='confidence_walk_returned'
                    or departure['metadata'].get('path')!=context['site']['path']
                    or returned['metadata'].get('path')!=list(reversed(context['site']['path']))
                    or departure['uid'] not in returned['sources']):
                raise ValueError('The saved walk lost its actual outward and return path.')
    if kind=='meal' and context.get('status') not in ('declined','unavailable'):
        resources=resources or camp.data(game,session['resource_group']);item=resources['prey'].get(context.get('item'))
        if item is None or item['owner']!=session['target'] or item['species']!='mouse':raise ValueError('The saved mouse offer lost its catcher.')
        offer=store['events'][context['offer']]
        if offer['kind']!='owned_mouse_presented' or offer['metadata'].get('item')!=item['id']:
            raise ValueError('The saved mouse offer lost its physical presentation.')
        if context['status']=='offered' and item['reserved']!=session['uid']:raise ValueError('The saved mouse offer lost its reservation.')
        if context['status'] in ('eaten','not_eaten'):
            end=store['events'][context['end']]
            if (end['kind']!='mouse_offer_ended' or context['offer'] not in end['sources']
                    or (end['metadata'].get('reason')=='eaten')!=(context['status']=='eaten')):
                raise ValueError('The saved meal no longer matches its ending.')
    if kind=='bedding' and context.get('status')=='paused':
        resources=resources or camp.data(game,session['resource_group'])
        if resources['facilities']['bedding'].get('job')!=session['uid']:raise ValueError('The paused bedding lost its conversation.')
