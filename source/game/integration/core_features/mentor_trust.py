
from copy import deepcopy
from functools import wraps
import logging
from . import journal,lesson_support as social,mentor_contexts as context

ACTIONS={'trust_own_way':'Let the learner try their way','trust_why':'Discuss why the lesson matters',
    'trust_wind_first':'Compare who noticed the wind','trust_route':'Offer the final patrol stretch',
    'trust_morning_reset':"Return after a night's rest",'trust_assessment_worry':'Hear assessment worries',
    'trust_dusk_walk':'Walk home and compare routes','trust_own_error':'Acknowledge your demonstration error',
    'trust_peer_offer':'Watch an offer to help a younger cat','trust_footing':'Discuss the corrected footing',
    'trust_confidence':'Ask to speak without a lecture','trust_waited_retry':'Watch a retry without correcting',
    'trust_advice':'Ask whether advice is wanted','trust_lost_scent':'Follow the practice scent trail',
    'trust_familiar_trail':'Let the learner lead the familiar trail','trust_coach':'Coach through the ground movement',
    'trust_interrupt_objection':'Hear an objection to interruptions','trust_stream':'Talk beside the camp stream',
    'trust_privacy':'Agree how to discuss mistakes','trust_sharing':'Discuss who needs to hear a correction'}


def host():
    from . import mentor_lessons
    return mentor_lessons


def key(teacher,pupil):return str(teacher.ID)+':'+str(pupil.ID)


def validate(value,s,saved):
    trust=s.get('trust',{})
    if not isinstance(trust,dict):raise ValueError('Saved learning choices need their original records.')
    if trust.get('route_lead'):
        lead=value['receipts']['events'].get(trust['route_lead'])
        if lead is None or lead['kind']!='mentor_final_stretch_offered' or lead['metadata'].get('session')!=s['uid']:
            raise ValueError('The learner lost the agreed patrol role.')
    if trust.get('return_record'):
        row=saved.records.get(trust['return_record'],{});event=value['receipts']['events'].get(row.get('uid'),{})
        source=value['receipts']['events'].get(event.get('metadata',{}).get('facts',{}).get('trust_source'),{})
        meta=source.get('metadata',{});native=saved.records.get(meta.get('native_record'),{})
        if (source.get('kind')!='mentor_native_patrol_returned' or meta.get('session')!=s['uid']
                or native.get('patrol')!=meta.get('native_patrol') or native.get('cats')!=meta.get('actual_participants')):
            raise ValueError('The final stretch lost its completed native patrol.')
    for pair,policy in value.get('trust_policies',{}).items():
        proof=value['receipts']['events'].get(policy.get('source')) if isinstance(policy,dict) else None
        if (proof is None or proof['kind']!='mentor_privacy_agreed' or pair!=proof['roles']['actor']+':'+proof['roles']['target']
                or policy!={'source':proof['uid'],'private_first':True}):raise ValueError('A teaching privacy agreement lost its actual speakers.')


def eligible(guard,f):
    name=guard.removeprefix('trust_')
    return bool(f.get('trust_'+name)) if guard.startswith('trust_') else False


def observations(value,s,kind):
    return [e for e in value['receipts']['events'].values() if e['kind']==kind and e['metadata'].get('session')==s['uid']]


def failed_assessments(pupil,teacher):
    rows=(pupil.history.beginning or {}).get('brook_warrior_assessment',{}).get('attempts',[])
    return [r for r in rows if isinstance(r,dict) and r.get('passed') is False and str(r.get('mentor'))==str(teacher.ID)]


def stream_here(game):
    from wilder_worlds_core.player_clan import camp_biome
    world = game.clan
    return (str(camp_biome(world)).lower() == 'forest' and world.camp_bg == 'camp3'
            and str(getattr(world, 'override_biome', None) or camp_biome(world)).lower() == 'forest')


def reason(game,teacher,pupil,s,command):
    value=host().data(game);trust=s.get('trust',{});f=s['facts']
    if trust.get('waiting_advice') and s['phase']!='closed' and command not in ('trust_advice','end','break','leave'):
        return 'Let the learner ask for advice, take a break or finish.'
    if command not in ACTIONS:
        public=(command=='public_stance' or command=='compare_peer' or command=='shout' and context.audience(game,s))
        if public and f.get('missed') and key(teacher,pupil) in value.get('trust_policies',{}):
            errors=observations(value,s,'pupil_turn_attempted')
            if not errors or trust.get('sharing',{}).get('attempt')!=errors[-1]['uid'] or trust['sharing'].get('public') is not True:
                return 'Discuss this mistake privately and agree who needs to hear it first.'
        return ''
    if command in s['commands']:return 'That conversation has already happened during this lesson.'
    if command=='trust_wind_first' and s['scene']['weather']!='wind':return 'Wait for actual shifting wind.'
    if command=='trust_route' and s.get('social',{}).get('patrol',{}).get('status')!='prepared':return 'Prepare a native hunting or training patrol first.'
    if command=='trust_morning_reset' and (not f.get('harsh_source') or s['scene']['time_of_day']!='dusk'):return 'This fresh start needs an actual harsh lesson followed by dusk and a night of rest.'
    if command=='trust_assessment_worry' and not context.assessment_feature(game):return 'Warrior assessments are not active in this configuration.'
    if command=='trust_dusk_walk' and (s['attempts']<1 or s['scene']['time_of_day']!='dusk'):return 'Finish some practice and wait until dusk before walking home.'
    if command=='trust_dusk_walk' and (f.get('harsh_source') or not all(a.relationships[str(b.ID)].like>=30 and a.relationships[str(b.ID)].trust>=30 for a,b in ((teacher,pupil),(pupil,teacher)))):return 'Choose quiet company while the lesson is still a sore subject.'
    if command=='trust_own_error' and not any(e['metadata'].get('wrong_step') is True for e in observations(value,s,'mentor_movement_demonstrated')):return 'The mentor must first have made an observed demonstration mistake.'
    if command=='trust_peer_offer' and not context.candidates(game,teacher,pupil,rank='apprentice',younger=True):return 'A present younger apprentice is needed for this offer.'
    if command=='trust_footing' and not any(e['metadata'].get('outcome')=='misordered' for e in observations(value,s,'pupil_turn_attempted')):return 'Observe the reversed paw placement before discussing that correction.'
    if command=='trust_waited_retry' and not 0<s['attempts']<3:return 'Watch an initial turn first; the lesson still has a three-attempt limit.'
    if command=='trust_advice' and not trust.get('waiting_advice'):return 'There is no waiting request for advice.'
    if command=='trust_familiar_trail' and 'trail' not in s['commands']:return 'Walk and discuss the practice trails first.'
    if command=='trust_interrupt_objection' and len(trust.get('interruptions',[]))<2:return 'There have not been repeated interruptions in this lesson.'
    if command=='trust_stream' and (not stream_here(game) or s['attempts']<1):return 'This conversation needs completed practice beside the actual Forest stream camp.'
    if command=='trust_sharing' and (key(teacher,pupil) not in value.get('trust_policies',{}) or not observations(value,s,'pupil_turn_attempted')):return 'Make a privacy agreement and observe an actual turn first.'
    if command in ('trust_own_way','trust_waited_retry','trust_footing','trust_lost_scent','trust_familiar_trail','trust_coach','trust_dusk_walk','trust_stream'):
        if any(c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) for c in (teacher,pupil)):return 'Choose quiet company while either cat needs rest.'
    return ''


def advance(game,teacher,pupil,uid,command,*,decision=None,checkpoint=None):
    h=host();value=h.data(game);session=value['sessions'].get(uid,{})
    watchers=context.audience(game,session)
    younger=context.candidates(game,teacher,pupil,rank='apprentice',younger=True)[:1] if command=='trust_peer_offer' else []
    extras=list({str(c.ID):c for c in (*watchers,*younger)}.values())
    def operation(value,saved):
        s=value['sessions'].get(uid)
        if s is None or (s['mentor'],s['pupil'])!=(str(teacher.ID),str(pupil.ID)):raise ValueError('That learning conversation is unavailable.')
        error=h.action_reason(game,teacher,pupil,s,command)
        if error:raise ValueError(error)
        t=s.setdefault('trust',{});f=s['facts'];flags={};sources=[uid];stage=command.removeprefix('trust_');seen=list(watchers);intro=None
        def choose(label,options):return h.choose(game,s,'trust_'+label,options,decision)
        def willing(cat,label):return cat is game.clan.your_cat or social.willing(game.clan.your_cat,cat,'mentor_trust_'+label,list(social.clock(game)),game.clan.name)
        if not all(willing(c,command) for c in (teacher,pupil)):
            text='They leave that part of the lesson for another time.';stage='refusal'
        else:
            private=command in ('trust_why','trust_morning_reset','trust_assessment_worry','trust_own_error','trust_footing','trust_confidence','trust_privacy','trust_sharing')
            if private:
                if watchers:
                    h.event(value,game,teacher,pupil,'mentor_conversation_moved_aside',dict(session=uid,witnesses_left_behind=[str(c.ID) for c in watchers]),sources=[uid],observers=[str(teacher.ID),str(pupil.ID),*[str(c.ID) for c in watchers]])
                seen=[];s['scene']['place']='quiet_mentor_conversation_'+str(len(s['commands']))
        if stage=='refusal':pass
        elif command=='trust_own_way':
            choice=choose('own_method',('slow_steps','wide_turn'));t['own_method']=choice
            flags['trust_own_way']=True;text=f'{pupil.name} chooses '+('slower pawsteps' if choice=='slow_steps' else 'a wider turn')+f' for a ground rehearsal. {teacher.name} stays nearby, lets them finish, then asks what they noticed.'
        elif command=='trust_why':flags['trust_why']=True;text=f'{pupil.name} asks why the turn matters. {teacher.name} explains how keeping balance helps when a target changes direction, without ordering a repetition.'
        elif command=='trust_wind_first':
            first=choose('wind_observer',('pupil','mentor'));flags['trust_wind_first']=first=='pupil'
            text=f'{pupil.name if first=="pupil" else teacher.name} notices the branches change direction first. '+(f'{teacher.name} acknowledges that {pupil.name} noticed before they did.' if first=='pupil' else f'{teacher.name} points out the change before {pupil.name} notices it.')
        elif command=='trust_route':
            if all(willing(c,'learner_final_stretch') for c in watchers):
                proof=h.event(value,game,teacher,pupil,'mentor_final_stretch_offered',dict(session=uid,pupil_agreed=True,mentor_agreed=True,party_agreed=[str(c.ID) for c in (teacher,pupil,*watchers)]),sources=[s['social']['patrol']['source']],observers=[str(c.ID) for c in (teacher,pupil,*watchers)])
                t['route_lead']=proof['uid'];text=f'{teacher.name} offers to let {pupil.name} lead the final stretch back after their planned patrol. Everyone in the prepared party agrees; the patrol has not departed yet.'
            else:stage='refusal';text='A patrolmate would rather leave the return route undecided. No learner-led stretch is arranged.'
        elif command=='trust_morning_reset':
            proof=h.event(value,game,teacher,pupil,'mentor_local_overnight_completed',dict(session=uid,after_harsh=f['harsh_source'],local_days=1,native_calendar_advanced=False,both_rested=True),sources=[f['harsh_source']])
            sources.append(proof['uid']);s['scene'].update(time_of_day='morning',place='quiet_practice_patch');t['local_day']=t.get('local_day',0)+1
            flags['trust_morning_reset']=True;text=f'They stop practising and rest in their own nests through the night. The following morning, {teacher.name} and {pupil.name} agree to discuss a fresh start. The learner can still ask for space.'
            intro='They end practice at dusk and rest in their own nests through the night. The following morning, they meet again in a quiet patch.'
        elif command=='trust_assessment_worry':
            failures=failed_assessments(pupil,teacher);flags.update(trust_assessment_worry=True,trust_failed_assessment_worry=bool(failures))
            if failures:
                proof=h.event(value,game,teacher,pupil,'mentor_failed_assessment_recalled',dict(session=uid,attempt=deepcopy(failures[-1]),source='native_apprentice_assessment_history'),sources=[uid]);sources.append(proof['uid'])
            text=f'{pupil.name} admits being frightened of '+('failing another assessment' if failures else 'failing an assessment')+f'. {teacher.name} listens, then asks which part they would like to practise.'
        elif command=='trust_dusk_walk':
            a=choose('pupil_route',('long_loop','short_grass'));b=choose('mentor_route',('short_grass','long_loop'))
            flags['trust_dusk_walk']=a!=b;s['scene']['place']='camp_clearing'
            text=f'After practising until dusk, {pupil.name} and {teacher.name} walk home. '+('They cheerfully argue for different hunting routes.' if a!=b else 'They agree on the same hunting route.')
        elif command=='trust_own_error':
            sources.extend(e['uid'] for e in observations(value,s,'mentor_movement_demonstrated') if e['metadata'].get('wrong_step'))
            flags['trust_own_error']=True;text=f'{teacher.name} points out the misplaced paw in their own earlier demonstration and asks {pupil.name} to speak up rather than copy an error.'
        elif command=='trust_peer_offer':
            young=younger[0]
            if not context.here(game,young):raise ValueError('The younger learner moved away.')
            accepted=willing(young,'younger_peer_offer');seen=list({str(c.ID):c for c in (*seen,young)}.values())
            flags['trust_peer_offer']=accepted
            text=f'{pupil.name} offers to help {young.name} practise paw placement. '+(f'{teacher.name} watches from the edge while the younger cat agrees to try.' if accepted else 'The younger cat declines, and the offer ends there.')
            if accepted:intro=f'{young.name}, the younger apprentice, agrees to practise paw placement with {pupil.name}.'
        elif command=='trust_footing':
            error=next(e for e in reversed(observations(value,s,'pupil_turn_attempted')) if e['metadata'].get('outcome')=='misordered');sources.append(error['uid'])
            correct=choose('corrected_footing',('completed','still_uncertain'))=='completed';flags['trust_footing']=correct
            text=f'{teacher.name} shows how to move the shoulders before the back paws. {pupil.name} rehearses on the ground '+('and gets the order right, then acknowledges the correction.' if correct else 'but is still uncertain about the order.')
            if correct:intro=f'{teacher.name} demonstrates moving the shoulders first. {pupil.name} rehearses on the ground and gets the order of their paws right.'
        elif command=='trust_confidence':
            t['confidence_invited']=True;flags['trust_confidence']=True
            text=f'{pupil.name} asks to speak without another lecture. They move aside together; {teacher.name} nods and waits.'
            intro='They step away from the busy clearing to talk in a quiet patch.'
        elif command=='trust_waited_retry':
            h.perform_attempt(value,saved,game,s,teacher,pupil,decision)
            t['waiting_advice']=True;flags['trust_waited_retry']=True
            text=f'{teacher.name} watches the whole repeated turn without interrupting or correcting it. {pupil.name} can ask for advice or finish the lesson.'
        elif command=='trust_advice':
            asks=choose('ask_advice',('ask','finish'))=='ask';t['waiting_advice']=False
            text=f'{pupil.name} '+('asks for advice. The mentor explains the turn after hearing the request.' if asks else 'chooses to finish without advice. The mentor respects the choice.')
            if not asks:s['phase']='closed'
        elif command=='trust_lost_scent':
            lost=choose('tracking_outcome',('lost','followed'))=='lost';flags['trust_lost_scent']=lost
            text=f'They follow a short fresh scent trail from the camp entrance. {pupil.name} '+('loses it at a dry patch and admits where the scent disappeared. The mentor marks that spot as the next starting point.' if lost else 'follows it to the end and describes the route.')
            if lost:intro=f'The scent trail begins by the camp entrance. At a dry patch, {pupil.name} stops and casts about, unable to find where it continues.'
        elif command=='trust_familiar_trail':
            flags['trust_familiar_trail']=True;text=f'{pupil.name} takes the lead along the same practice trail they chose and explained earlier. {teacher.name} follows at a distance, ready to help without directing each pawstep.'
        elif command=='trust_coach':
            rows=[]
            for step in range(3):
                if not willing(pupil,'continue_ground_step_'+str(step)):break
                interrupts=choose('coach_step_'+str(step),('interrupt','wait'))=='interrupt'
                proof=h.event(value,game,teacher,pupil,'mentor_ground_step_coached',dict(session=uid,step=step,interrupted_before_finished=interrupts,no_leap_or_experience=True),sources=[uid])
                if interrupts:rows.append(proof['uid'])
            t['interruptions']=t.get('interruptions',[])+rows
            text=f'They rehearse the turn on the ground. {teacher.name} '+('watches without breaking in.' if not rows else 'breaks in with a correction before the learner has finished.' if len(rows)==1 else 'interrupts '+('twice' if len(rows)==2 else 'three times')+' with corrections before the learner has finished moving.')
        elif command=='trust_interrupt_objection':
            agrees=choose('mentor_hears_objection',('agree','decline'))=='agree';flags['trust_interrupt_objection']=agrees;sources.extend(t['interruptions'])
            text=f'{pupil.name} objects to the repeated interruptions. '+(f'{teacher.name} acknowledges the objection and watches the entire next ground movement without interrupting.' if agrees else f'{teacher.name} is not ready to discuss it; they stop practising.')
            if not agrees:s['phase']='boundary'
        elif command=='trust_stream':
            flags['trust_stream']=True;s['scene']['place']='camp_stream_bank'
            text=f'After training, they walk to the stream in their Forest camp and sit on the bank. {pupil.name} talks about the nest and familiar voices they come home to, while the mentor listens without interrupting.'
        elif command=='trust_privacy':
            proof=h.event(value,game,teacher,pupil,'mentor_privacy_agreed',dict(session=uid,private_first=True,both_agreed=True),sources=[uid])
            value.setdefault('trust_policies',{})[key(teacher,pupil)]=dict(source=proof['uid'],private_first=True)
            flags['trust_privacy']=True;text=f'They agree to discuss a mistake privately before deciding together who else needs to hear about it.'
            intro='They step away from the busy clearing to talk in a quiet patch.'
        elif command=='trust_sharing':
            error=observations(value,s,'pupil_turn_attempted')[-1];allow=choose('sharing_permission',('private','patrol'))=='patrol'
            t['sharing']=dict(attempt=error['uid'],public=allow);sources.append(error['uid'])
            text=f'They discuss the observed turn privately first. '+('Both agree that the assembled training patrol may hear the correction.' if allow else 'The learner asks to keep this correction between them; the mentor agrees.')
            if allow and s.get('social',{}).get('audience'):
                s['scene']['place']=s['social']['audience_place']
        else:raise ValueError('Choose a learning conversation.')
        proof=h.event(value,game,teacher,pupil,'mentor_trust_action',dict(session=uid,command=command,facts=flags),sources=sources,observers=[str(teacher.ID),str(pupil.ID),*[str(c.ID) for c in seen]])
        flags['trust_source']=proof['uid']
        h.emit(value,saved,game,s,teacher,pupil,'trust_'+stage,text,flags,observers=[str(teacher.ID),str(pupil.ID),*[str(c.ID) for c in seen]],context_text=intro)
        s['commands'].append(command);h.seal(value,game,s,teacher,pupil);return deepcopy(s)
    return context.transaction(game,teacher,pupil,operation,extras,checkpoint)


def install_patrol(cls):
    if getattr(cls,'_ww_mentor_return',False):return
    original=cls.proceed_patrol
    @wraps(original)
    def completed(self,path,*args,**kwargs):
        before=getattr(self,'_ww_patrol_record',None);result=original(self,path,*args,**kwargs)
        ticket=getattr(self,'_ww_mentor_trust_ticket',None)
        from wilder_worlds_core.clan_stories import safe_return
        if ticket and path=='proceed' and safe_return(self, hunt=True) and getattr(self,'_ww_patrol_record',None) not in (None,before):
            try:
                addition=returning(self,ticket)
                if addition and isinstance(result,tuple) and len(result)==4:result=(result[0]+'\n\n'+addition,*result[1:])
            except (ValueError,KeyError,TypeError,AttributeError,OSError):logging.getLogger(__name__).exception('The completed patrol remains recorded; its mentor conversation is unavailable.')
        self._ww_mentor_trust_ticket=None
        return result
    cls.proceed_patrol=completed;cls._ww_mentor_return=True


def returning(patrol,ticket,*,checkpoint=None):
    from scripts.game_structure import game
    from scripts.cat.cats import Cat
    h=host();teacher,pupil=(Cat.all_cats.get(ticket.get(k)) for k in ('mentor','pupil'))
    if ticket.get('clan') is not game.clan or ticket.get('clock')!=list(social.clock(game)) or teacher is None or pupil is None:return None
    if any(not context.here(game,c) or c.not_working() for c in (teacher,pupil)) or h.roles(teacher,pupil)!=(teacher,pupil):return None
    saved=social.state(game);native=saved.records.get(getattr(patrol,'_ww_patrol_record',None));value=h.data(game);s=value['sessions'].get(ticket['session'])
    if not native or native.get('patrol',{}).get('path')=='decline' or 'patrol_result' not in native.get('types',[]) or not s or not s.get('trust',{}).get('route_lead'):return None
    plan=s.get('social',{}).get('patrol',{})
    if (plan.get('status')!='started' or ticket.get('source')!=plan.get('source')
            or set(ticket.get('members',()))!=set(plan.get('formation',{}).get('members',()))):return None
    if not set(ticket['members'])<={str(c.ID) for c in patrol.patrol_cats} or not set(ticket['members'])<=set(native.get('cats',[])):return None
    from wilder_worlds_core.clan_stories import willing_pair
    if not willing_pair(teacher, pupil) or not any(c is game.clan.your_cat for c in (teacher, pupil)):return None
    if not all(any(c is p for c in patrol.patrol_cats) for p in (teacher, pupil)):return None
    witnesses=[c for c in patrol.patrol_cats if context.here(game,c)];observers=[str(c.ID) for c in witnesses]
    def operation(value,saved):
        s=value['sessions'][ticket['session']];t=s['trust']
        if t.get('return_record'):return None
        source=h.event(value,game,teacher,pupil,'mentor_native_patrol_returned',dict(session=s['uid'],native_record=native['uid'],native_patrol=deepcopy(native['patrol']),actual_participants=list(native['cats']),learner_led_final_stretch=True,mentor_watched_without_interrupting=True),sources=[t['route_lead'],s['social']['patrol']['source']],observers=observers)
        row=h.emit(value,saved,game,s,teacher,pupil,'trust_patrol_return',f'{pupil.name} takes the lead on the way back to camp. For once, {teacher.name} follows without a word.',dict(trust_patrol_return=True,trust_source=source['uid']),observers=observers)
        t['return_record']=row['uid'];h.seal(value,game,s,teacher,pupil)
        saved.records[native['uid']]=deepcopy(saved.records[native['uid']])
        saved.records[native['uid']]['text']+='\n\n'+row['text']
        return row['text']
    return context.transaction(game,teacher,pupil,operation,[c for c in witnesses if c not in (teacher,pupil)],checkpoint)
