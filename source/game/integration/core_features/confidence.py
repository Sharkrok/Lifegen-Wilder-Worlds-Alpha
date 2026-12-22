
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing,spend_time
from wilder_worlds_core import knowledge_receipts as receipts

KEY='ww_confidences'
FEELINGS={'worried':'worried','uncertain':'uncertain','grateful':'grateful','surprised':'surprised'}
PHASES={'awaiting','shared','postponed','declined','closed'}


def first_for_pair(store,one,two,before):
    pair={one,two}
    for fact in store['facts'].values():
        for listener,knowledge in fact['known'].items():
            if listener==fact['owner']:continue
            event=store['events'][knowledge['event']]
            if event['sequence']<before and set(event['roles'].values())==pair:return False
    return True


def data(game):
    value=social.state(game).extra.get(KEY)
    if value is None:return dict(schema=1,receipts=receipts.fresh(game.clan.name),sessions={})
    if (not isinstance(value,dict) or type(value.get('schema')) is not int or value['schema']!=1
            or not isinstance(value.get('sessions'),dict) or not isinstance(value.get('receipts'),dict)):
        raise ValueError('Saved conversations need review. They have been preserved.')
    result=deepcopy(value);result['receipts']=receipts.read(value.get('receipts'),game.clan.name)
    for uid,session in result['sessions'].items():
        if (not isinstance(session,dict) or session.get('uid')!=uid or session.get('phase') not in PHASES
                or not all(receipts.identifier(session.get(k)) for k in ('actor','target','topic','fact','invitation'))
                or session['fact'] not in result['receipts']['facts']
                or session['invitation'] not in result['receipts']['events']
                or not isinstance(session.get('rows'),list)
                or any(not isinstance(row,str) or row not in social.state(game).records for row in session['rows'])
                or not isinstance(session.get('commands'),list)
                or not all(isinstance(c,str) and c in ('share','pause','joke','relief','reciprocate','finish','eat','skip_food','resume_bedding') for c in session['commands'])
                or len(set(session['commands']))!=len(session['commands'])
                or any(type(session.get(k)) is not bool for k in ('private','touch','listener_only','clearing_empty','source_owned_action','first_confidence'))):
            raise ValueError('A saved conversation needs review. Its records have been preserved.')
        receipts.tick(session.get('clock'))
        invitation=result['receipts']['events'][session['invitation']]
        fact=result['receipts']['facts'][session['fact']]
        roles={'actor':session['actor'],'target':session['target']}
        if (uid!=session['invitation'] or invitation['kind']!='confidence_invitation'
                or invitation['roles']!=roles or invitation['clock']!=session['clock']
                or fact['owner']!=session['actor'] or fact['topic']!=session['topic']
                or invitation['metadata'].get('private')!=session['private']
                or session['first_confidence']!=first_for_pair(result['receipts'],session['actor'],session['target'],invitation['sequence'])):
            raise ValueError('A saved conversation has mismatched identities or source facts.')
        if (type(session.get('first_thought',False)) is not bool
                or session.get('first_thought',False)!=invitation['metadata'].get('first_thought',False)):
            raise ValueError('The saved personal reaction no longer matches the chosen conversation.')
        for key in session['rows']:
            row=social.state(game).records[key];event=result['receipts']['events'].get(key)
            proof=row.get('confidence',{})
            if (not isinstance(proof,dict) or proof.get('session')!=uid or proof.get('fact')!=fact['uid']
                    or row.get('roles')!=roles or event is None or event['roles']!=roles):
                raise ValueError('A saved conversation has an unrelated scene record.')
        from .confidence_contexts import validate
        validate(game,session,result['receipts'])
    return result


def role_news(row,one):

    if (not isinstance(row,dict) or row.get('types')!=['observed_change']
            or row.get('cats')!=[str(one.ID)] or not isinstance(row.get('before'),dict)
            or not isinstance(row.get('after'),dict) or type(row.get('observed_moon')) is not int):return None
    before,after=row['before'],row['after'];old,new=before.get('rank'),after.get('rank')
    if not isinstance(old,str) or not isinstance(new,str) or old==new:return None
    kind=('Retirement' if new=='elder' else 'Promotion' if new in ('leader','deputy')
        else 'Graduation' if 'apprentice' in old and 'apprentice' not in new
        else 'Apprenticeship' if 'apprentice' in new else 'Role change')
    if row.get('category')!=kind or row.get('uid')!=journal.digest(['change',row['observed_moon'],str(one.ID),kind,before,after]):return None
    return dict(kind='role_news',subject=str(one.ID),source=row['uid'],before=old,after=new)


def source_stamp(row):
    action=row.get('social_action',row.get('camp_activity',{}))
    return list(action['clock']) if isinstance(action,dict) and 'clock' in action else ['moon',row['observed_moon']]


def camp_source(row,one,two,game=None):
    proof=row.get('camp_activity',{}) if isinstance(row,dict) else {}
    matches=(isinstance(proof,dict) and proof.get('accepted') is True and proof.get('event')==row.get('uid')
        and row.get('roles')=={'actor':str(one.ID),'target':str(two.ID)}
        and set(row.get('cats',()))=={str(one.ID),str(two.ID)}
        and {'camp_activity','interaction_result'}<=set(row.get('types',())))
    if not matches or game is None:return False
    from .camp_activities import data as camp_data
    store=camp_data(game,proof.get('group','1'))
    event=store['receipts']['events'].get(row['uid'])
    return (event is not None and row['uid'] in store['attempts']
        and event['kind']=='camp_activity_result' and event['roles']==row['roles']
        and event['clock']==proof.get('clock') and event['metadata'].get('accepted') is True
        and event['metadata'].get('facts')==proof.get('facts')
        and event['metadata'].get('activity')==proof.get('action'))


def source_valid(row,one,two,game=None):
    if not isinstance(row,dict):return False
    if role_news(row,one) is not None:return True
    if camp_source(row,one,two,game):return True
    action=row.get('social_action',{})
    if not isinstance(action,dict):return False
    if 'visit_episode' in action:
        if game is None:return False
        from .visit_records import data as visits_data
        episode=visits_data(game)['sessions'].get(action['visit_episode'])
        if episode is None or episode['uid']!=row.get('uid') or episode['accepted'] is not True:return False
    stamp=action.get('clock')
    try:receipts.tick(stamp)
    except ValueError:return False
    if not isinstance(row.get('cats'),list) or not isinstance(row.get('types'),list):return False
    return (row.get('uid')==journal.digest([social.KEY,str(one.ID),stamp])
        and row.get('roles')=={'actor':str(one.ID),'target':str(two.ID)}
        and set(row.get('cats',()))=={str(one.ID),str(two.ID)}
        and {'social_action','interaction_result'}<=set(row.get('types',()))
        and action.get('accepted') is True and action.get('action') in spend_time.ACTIONS
        and type(row.get('interaction_sequence')) is int and row['interaction_sequence']>0)


def knows_role_news(game,topic,cat_id):

    from scripts.cat.cats import Cat
    row=social.state(game).records.get(topic)
    if not isinstance(row,dict) or not isinstance(row.get('cats'),list) or len(row['cats'])!=1:return False
    owner=Cat.all_cats.get(row['cats'][0])
    detail=role_news(row,owner) if owner is not None else None
    if detail is None:return False
    if str(cat_id)==str(owner.ID):return True
    store=data(game)['receipts'];roles={'actor':str(owner.ID),'target':str(cat_id)}
    for event in store['events'].values():
        meta=event['metadata']
        if (event['kind']!='own_role_news_reported' or event['outcome']!='completed'
                or event['roles']!=roles or set(event['observers'])!=set(roles.values())
                or meta.get('topic')!=topic or meta.get('role_news')!=detail
                or meta.get('owner_chose_report') is not True or meta.get('listener_consented') is not True):continue
        causes=[store['events'][key] for key in event['sources']]
        if (any(e['kind']=='own_role_news_verified' and e['metadata'].get('journal_uid')==topic
                and e['metadata'].get('native_digest')==journal.digest(row) for e in causes)
                and any(e['kind']=='confidence_invitation' and e['outcome']=='accepted'
                    and e['roles']==roles and e['metadata'].get('listener_consented') is True for e in causes)):
            return True
    return False


def participants(game,one,two):
    if one is not game.clan.your_cat or writing.available(game,one,two) is None:
        raise ValueError('Choose two available cats in your Clan camp.')
    if social.away(game,one) or social.away(game,two):raise ValueError('Both cats must be available in camp.')
    for a,b in ((one,two),(two,one)):
        relation=a.relationships.get(str(b.ID))
        if relation is None or relation.like<30 or relation.trust<30:
            raise ValueError('Confiding needs friendship and trust in both directions.')


def topics(game,one,two):
    participants(game,one,two);saved=social.state(game)
    now=receipts.tick(list(social.clock(game)))
    return sorted((row for row in saved.records.values() if source_valid(row,one,two,game)
        and (receipts.tick(source_stamp(row))<=now if role_news(row,one) else receipts.tick(source_stamp(row))<now)),
        key=lambda row:(row['observed_moon'],row.get('interaction_sequence',0)),reverse=True)


def fingerprint(game,one,two,topic,context_kind='camp'):
    from .confidence_contexts import fingerprint as physical_fingerprint
    return journal.digest([social.context(game,one,two),topic,data(game),context_kind,physical_fingerprint(game,context_kind)])


def review(game,one,two,topic,feeling='worried',*,private=True,touch=False,listener_only=True,first_thought=False,context_kind='camp'):
    error=social.reason(game,one,two,'visit')
    if error:raise ValueError(error)
    from .confidence_contexts import reason as context_reason
    error=context_reason(game,one,two,context_kind)
    if error:raise ValueError(error)
    choices={row['uid']:row for row in topics(game,one,two)}
    if topic not in choices:raise ValueError('Choose a recorded experience available to this conversation.')
    if feeling not in FEELINGS or any(type(v) is not bool for v in (private,touch,listener_only,first_thought)):
        raise ValueError('Review the conversation choices again.')
    store=data(game)['receipts']
    fact_uid=receipts.digest(['private_fact',str(game.clan.name),str(one.ID),topic,{'feeling':feeling}])
    if receipts.knows(store,fact_uid,str(two.ID)):
        raise ValueError('You have already shared that feeling about this experience with this friend.')
    return dict(clan=game.clan,actor=one,target=two,topic=topic,feeling=feeling,
        private=private,touch=touch,listener_only=listener_only,first_thought=first_thought,
        context_kind=context_kind,fingerprint=fingerprint(game,one,two,choices[topic],context_kind))


def transaction(game,one,two,operation,checkpoint=None,*,namespace=KEY,reader=None):
    saved=social.state(game)
    with saved.lock:
        before=saved.extra,saved.records,saved.dirty
        histories=[(c.history,c.history.beginning) for c in (one,two)]
        relations=[(r,r._like,r._trust,r.no_longer_neutral,r.log)
            for a,b in ((one,two),(two,one)) if (r:=a.relationships.get(str(b.ID))) is not None]
        weekly=[(r,hasattr(r,'_ww_weekly_social'),deepcopy(getattr(r,'_ww_weekly_social',None)))
            for r,*_ in relations]
        marker=object()
        native=[(cat,{key:deepcopy(getattr(cat,key)) if hasattr(cat,key) else marker
            for key in ('in_camp','did_activity','experience')}) for cat in (one,two)]
        nutrition=[]
        pile=getattr(game.clan,'freshkill_pile',None)
        for cat in (one,two):
            value=getattr(pile,'nutrition_info',{}).get(str(cat.ID))
            if value is not None:nutrition.append((value,deepcopy(vars(value))))
        try:
            saved.extra=deepcopy(saved.extra);saved.records=dict(saved.records)
            for history,beginning in histories:history.beginning=deepcopy(beginning)
            for r,*_ in relations:r.no_longer_neutral=list(r.no_longer_neutral);r.log=list(r.log)
            value=(reader or data)(game);result=operation(value,saved)
            saved.extra[namespace]=value;saved.dirty=True
            if checkpoint:checkpoint()
            from scripts.game_structure.game.switches import Switch,switch_set_value
            switch_set_value(Switch.saved_clan,False)
            return result
        except Exception:
            saved.extra,saved.records,saved.dirty=before
            for history,beginning in histories:history.beginning=beginning
            for r,like,trust,neutral,log in relations:
                r._like,r._trust,r.no_longer_neutral,r.log=like,trust,neutral,log
            for r,existed,progress in weekly:
                if existed:r._ww_weekly_social=progress
                elif hasattr(r,'_ww_weekly_social'):del r._ww_weekly_social
            for cat,values in native:
                for key,old in values.items():
                    if old is marker:
                        if hasattr(cat,key):delattr(cat,key)
                    else:setattr(cat,key,old)
            for obj,values in nutrition:vars(obj).clear();vars(obj).update(values)
            raise


def guard(name,session,store,event):
    metadata=event['metadata'];phase=metadata.get('stage')
    fact=store['facts'][session['fact']]
    private=session['private'] is True
    invitation=store['events'][session['invitation']]
    consent=(invitation['outcome']=='accepted' and invitation['metadata'].get('listener_consented') is True)
    new_shared=(phase=='disclosure' and receipts.disclosure_proves(event,fact,session['target'])
        and fact['known'].get(session['target'],{}).get('event')==event['uid'])
    gesture=store['events'].get(metadata.get('gesture'),{})
    news=store['events'].get(session.get('news_report'),{})
    context=session.get('context',{})
    mouse=store['events'].get(metadata.get('mouse_offer'),{})
    returned=store['events'].get(context.get('returned'),{})
    work=store['events'].get(metadata.get('work_resumed'),{})
    start=store['events'].get(context.get('start'),{})
    shared=store['events'].get(fact['known'].get(session['target'],{}).get('event'),{})
    real_shared=receipts.disclosure_proves(shared,fact,session['target'])
    real_touch=(gesture.get('kind')=='friendly_shoulder_bump' and gesture.get('outcome')=='completed'
        and gesture.get('roles')=={'actor':session['target'],'target':session['actor']}
        and gesture.get('metadata',{}).get('player_welcomed') is True
        and gesture['metadata'].get('npc_chose_gesture') is True)
    checks={
        'first_and_empty_clearing':phase=='opening' and private and session['clearing_empty']
            and set(fact['known'])=={session['actor']} and consent,
        'private_invitation':phase=='invitation' and private and session['phase']=='awaiting' and consent,
        'paused':phase=='hesitation' and private and session['phase']=='awaiting' and metadata.get('paused') is True,
        'paused_openings':new_shared and private and any(store['events'].get(key,{}).get('metadata',{}).get('started_sentences')==2
            for key in session['rows']),
        'owned_action_shared':new_shared and session['source_owned_action'] is True,
        'public_postponement':phase=='postponed' and not private and session['phase']=='postponed',
        'public_secrecy_refusal':phase=='postponed' and not private and session['phase']=='postponed'
            and invitation['metadata'].get('public_secrecy_refused') is True,
        'failed_joke_permitted_touch':phase=='joke' and metadata.get('failed_joke') is True
            and session['touch'] is True and real_touch and consent and session['phase']=='awaiting',
        'private_worry':phase=='opening' and private and fact['payload']['feeling']=='worried' and consent,
        'new_disclosure':new_shared,
        'chosen_relief':phase=='relief' and session['phase']=='shared' and metadata.get('owner_chose_relief') is True,
        'chosen_listener_only':new_shared and session['listener_only'] is True,
        'chosen_reciprocity':phase=='reciprocity' and session['phase']=='shared' and metadata.get('owner_chose_to_listen') is True,
        'first_thought_after_news':new_shared and session.get('first_thought') is True
            and fact['payload']['feeling']=='surprised' and news.get('kind')=='own_role_news_reported'
            and news.get('outcome')=='completed' and news.get('roles')=={'actor':session['actor'],'target':session['target']}
            and news.get('metadata',{}).get('topic')==session['topic']
            and news['metadata'].get('owner_chose_report') is True,
        'real_mouse_offer':phase=='meal_offer' and session['phase']=='awaiting' and consent
            and context.get('kind')=='meal' and context.get('status')=='offered'
            and context.get('offer')==mouse.get('uid') and mouse.get('kind')=='owned_mouse_presented'
            and mouse.get('metadata',{}).get('owner')==session['target']
            and mouse['metadata'].get('npc_offered') is True and mouse['metadata'].get('physically_present') is True,
        'quiet_return_chosen_relief':phase=='relief' and metadata.get('owner_chose_relief') is True and real_shared
            and context.get('kind')=='walk' and context.get('status')=='returned'
            and returned.get('kind')=='confidence_walk_returned' and shared.get('uid') in returned.get('sources',())
            and returned.get('metadata',{}).get('no_further_secret_discussion') is True,
        'bedding_resumed_after_disclosure':phase=='resumed_work' and real_shared and session['phase']=='shared'
            and context.get('kind')=='bedding' and context.get('status')=='completed'
            and work.get('kind')=='bedding_work_resumed' and start.get('kind')=='bedding_work_paused'
            and work.get('metadata',{}).get('start')==start.get('uid') and start.get('metadata',{}).get('actual_sorting_started') is True
            and all(work['metadata'].get(key) is True for key in ('actor_chose_resume','npc_accepted','target_worked_closer','no_secret_discussion')),
    }
    return checks.get(name,False)


def emit(game,value,saved,session,one,two,stage,fallback,*,metadata=None,kind='confidence_scene',sources=()):
    store=value['receipts'];details=dict(metadata or {},stage=stage,session=session['uid'])
    event=receipts.record(store,kind,{'actor':str(one.ID),'target':str(two.ID)},list(social.clock(game)),
        'completed',[str(one.ID),str(two.ID)],sources=sources or [session['invitation']],metadata=details)
    return emit_event(game,value,saved,session,one,two,event,stage,fallback)


# Recall what the pair tried, even if the hunt or search came up empty.
CAMP_MEMORIES = {
    'gather': 'when we went looking for bedding',
    'inspect_den': 'when we checked the den',
    'repair_den': 'when we worked on that draft in the den',
    'bedding': 'when we made the nests',
    'sort_leaves': 'when we sorted leaves for the nests',
    'practice': 'when we practiced those hunting turns',
    'birds': 'when we listened for birds',
    'squirrels': 'when we watched for squirrels',
    'pebbles': 'when we sorted pebbles',
    'leaf_game': 'when we played in the leaves',
    'short_walk': 'that little walk we took',
    'explore_water': 'when we went looking for a quiet pool',
    'skip_stones': 'when we tried skipping stones',
    'fish': 'when we tried fishing',
    'mouse_hunt': 'when we went after a mouse',
    'groom': 'when we sat down for a wash',
    'count_prey': 'when we counted the fresh-kill',
    'night_watch': 'when we asked to stand watch together',
    'climb': 'when we tried to climb that branch',
    'border_walk': 'when we headed toward the border',
}


def confide(one, topic, feeling):
    news = role_news(topic, one)
    if news:
        change = f"from {news['before']} to {news['after']}"
        return {
            'worried': f"I went {change}. What if I’m no good at it?",
            'uncertain': f"I thought I knew how I’d feel going {change}. I still can’t tell.",
            'grateful': f"Going {change} was a big step for me. I’m glad I can talk to you about it.",
            'surprised': f"I went {change}. Can you believe it? I still can’t.",
        }[feeling]

    if 'camp_activity' in topic:
        memory = CAMP_MEMORIES.get(topic['camp_activity']['action'], 'that time we spent together')
    else:
        action = topic['social_action']['action']
        if action == 'comfort':
            return {
                'worried': "I keep wondering if I helped at all when we sat together. I’m worried I let you down.",
                'uncertain': "I couldn’t tell if you wanted company when I sat with you.",
                'grateful': "I’m glad you let me sit with you. I needed the company, too.",
                'surprised': "I sat down with you to help you feel better. I didn’t expect it to help me, too.",
            }[feeling]
        memory = {'visit': 'that visit we had', 'activity': 'that time we spent together',
                  'practice': 'when we practiced together'}[action]
    return {
        'worried': f"I keep thinking about {memory}. I’m worried I got on your nerves.",
        'uncertain': f"Remember {memory}? I wanted to ask if we could do it again. I wasn’t sure you’d want to.",
        'grateful': f"Remember {memory}? That was the best part of my day. Thanks for making time for me.",
        'surprised': f"You know what surprised me about {memory}? How fast it went. I wanted a little longer.",
    }[feeling]


def friend_reply(one, two, feeling, topic):
    news = role_news(topic, one)
    comfort = topic.get("social_action", {}).get("action") == "comfort"
    bond = two.relationships[str(one.ID)]
    if bond.like >= 60 and bond.trust >= 50:
        if comfort:
            return {
                'worried': "You stayed. That helped more than anything you could’ve said.",
                'uncertain': "I did want you there. I just didn’t feel much like talking.",
                'grateful': "Good. I was hoping you’d stay a little longer.",
                'surprised': "Maybe we both needed a bit of company.",
            }[feeling]
        if news:
            return {
                'worried': "You can come to me when you don’t know. Even if it’s the middle of the night.",
                'uncertain': "I’ll ask you again in a moon. You can give me a different answer every day till then.",
                'grateful': "You know where to find me. Even if you have to dig me out of my nest.",
                'surprised': "Say it again. I like the sound of it.",
            }[feeling]
        return {
            'worried': "You didn’t. I liked having you there.",
            'uncertain': "I like having you around. Let’s do it again.",
            'grateful': "You can come find me whenever you want company.",
            'surprised': "Then we’ll have to make more time for each other.",
        }[feeling]
    if news:
        return {
            'worried': "Give yourself a chance. You can ask for help.",
            'uncertain': "You’ve got time to figure it out.",
            'grateful': "I’m glad you came to tell me.",
            'surprised': "I can believe it. Give it a few sunrises.",
        }[feeling]
    if comfort:
        return {
            'worried': "You didn’t let me down.",
            'uncertain': "I was glad you stayed.",
            'grateful': "We can sit together again, if you like.",
            'surprised': "Funny how that happens.",
        }[feeling]
    return {
        'worried': "You weren’t in my way.",
        'uncertain': "I’d like that. Ask me next time.",
        'grateful': "I enjoyed it too.",
        'surprised': "We can stay a little longer next time.",
    }[feeling]


def emit_event(game,value,saved,session,one,two,event,stage,fallback):
    store=value['receipts'];bank=writing.candidates()
    options=[key for key,row in bank.items() if row['route']=='confidence_'+stage
        and (row.get('milestone')!='pair_first_confidence' or session['first_confidence'])
        and guard(row['guard'],session,store,event)]
    chosen=writing.select(game,saved,dict(kind='confidence_scene',uid=event['uid'],
        event=deepcopy(event),fact=session['fact']),one,two,options)
    text=chosen['text'] if chosen else fallback
    if stage=='disclosure':
        feeling=FEELINGS[store['facts'][session['fact']]['payload']['feeling']]
        topic = saved.records[session['topic']]
        line = confide(one, topic, feeling)
        reply = friend_reply(one, two, feeling, topic)
        voice = bank[chosen['candidate']] if chosen else {}
        if (voice.get('guard') != 'first_thought_after_news'
                and guard('first_thought_after_news', session, store, event)):
            line += " You were the first cat I thought of."
        lead = f'{one.name} says, "{line}"'
        if voice.get('speaker') == 'actor':
            lead += ' ' + text
        if voice.get('speaker') == 'target':
            answer = f'{text} "{reply}"'
        else:
            answer = f'{two.name} replies, "{reply}"'
        text = lead + '\n\n' + answer
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=event['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,
        category='Private conversation',text=text,types=['interaction_result','confidence'],
        cats=[str(one.ID),str(two.ID)],roles={'actor':str(one.ID),'target':str(two.ID)},
        actors={str(c.ID):journal.actor_snapshot(c) for c in (one,two)},
        confidence=dict(session=session['uid'],event=event['uid'],stage=stage,fact=session['fact']))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence
    session['rows'].append(row['uid'])
    for cat in (one,two):
        if cat.history.beginning is None:cat.history.beginning={}
        cat.history.beginning.setdefault('ww_confidence_history',[]).append(dict(uid=row['uid'],
            session=session['uid'],clock=list(event['clock']),stage=stage))
    return row


def begin(game,proposal,*,checkpoint=None):
    one,two=proposal['actor'],proposal['target']
    if game.clan is not proposal['clan']:raise ValueError('The active Clan changed. Reopen the conversation.')
    reviewed=review(game,one,two,proposal['topic'],proposal['feeling'],private=proposal['private'],
        touch=proposal['touch'],listener_only=proposal['listener_only'],first_thought=proposal.get('first_thought',False),context_kind=proposal.get('context_kind','camp'))
    if reviewed['fingerprint']!=proposal['fingerprint']:raise ValueError('The cats or shared experience changed. Review the conversation again.')
    def operation(value,saved):
        from scripts.cat.cats import Cat
        audience=[str(c.ID) for c in Cat.all_cats.values() if not c.dead and not c.faded
            and social.present(game,c)]
        empty_clearing=set(audience)<={str(one.ID),str(two.ID)}
        private=proposal['private'] or empty_clearing
        stamp=list(social.clock(game));store=value['receipts'];topic=saved.records[proposal['topic']]
        news=role_news(topic,one)
        source=receipts.record(store,'own_role_news_verified' if news else 'native_social_source_verified',{'actor':str(one.ID),'target':str(two.ID)},
            stamp,'verified',[str(one.ID)] if news else [str(one.ID),str(two.ID)],metadata=dict(journal_uid=topic['uid'],
                native_digest=journal.digest(topic),origin_clock=source_stamp(topic),role_news=news))
        accepted=social.willing(one,two,'confidence',stamp,game.clan.name)
        invitation=receipts.record(store,'confidence_invitation',{'actor':str(one.ID),'target':str(two.ID)},
            stamp,'accepted' if accepted and private else 'postponed' if accepted else 'declined',
            [str(one.ID),str(two.ID)],sources=[source['uid']],
            metadata=dict(private=private,listener_consented=bool(accepted and private),nearby_cats=audience,
                first_thought=proposal.get('first_thought',False),context_kind=proposal.get('context_kind','camp'),
                public_secrecy_refused=bool(not private and proposal['listener_only'] and len(audience)>2)))
        fact=receipts.declare(store,str(one.ID),topic['uid'],dict(feeling=proposal['feeling']),invitation['uid'])
        from .activity_supplies import scope
        session=dict(resource_group=scope(game),uid=invitation['uid'],invitation=invitation['uid'],actor=str(one.ID),target=str(two.ID),
            topic=topic['uid'],fact=fact['uid'],clock=stamp,private=private,touch=proposal['touch'],
            listener_only=proposal['listener_only'],clearing_empty=empty_clearing,source_owned_action=news is None,
            first_thought=proposal.get('first_thought',False),source_verified=source['uid'],
            context_kind=proposal.get('context_kind','camp'),
            first_confidence=first_for_pair(store,str(one.ID),str(two.ID),invitation['sequence']),
            phase='awaiting' if accepted and private else 'postponed' if accepted else 'declined',rows=[],commands=[])
        value['sessions'][session['uid']]=session
        budget=social.ledger(game);budget['last'][str(one.ID)]=stamp;saved.extra[social.KEY]=budget
        if session['phase']=='awaiting':
            if proposal['private'] and not empty_clearing:
                emit(game,value,saved,session,one,two,'setting',f'{one.name} and {two.name} find a quiet corner of camp to talk.',
                    kind='private_place_found',metadata=dict(location='quiet_camp_corner',audience=[str(one.ID),str(two.ID)]))
            openings = (
                f'{one.name} lowers their voice. "Can we talk? Just us."',
                f'"Have you got a moment, {two.name}?" {one.name} asks.',
                f'{one.name} draws close. "There’s something I’d like to tell you."',
                f'"Mind if I sit with you for a bit?" {one.name} asks.',
            )
            opening = openings[int(journal.digest([session['uid'], 'opening'])[:8], 16) % len(openings)]
            emit(game,value,saved,session,one,two,'opening',opening)
            emit(game,value,saved,session,one,two,'invitation',f'{two.name} makes room beside them. "Go on. I’m listening."')
            from .confidence_contexts import start
            start(game,saved,session,one,two,store,lambda stage,text,**kw:emit(game,value,saved,session,one,two,stage,text,**kw))
        elif session['phase']=='postponed':
            emit(game,value,saved,session,one,two,'postponed',f'{two.name} flicks an ear at the cats nearby. "Later, when it’s quieter."')
        else:emit(game,value,saved,session,one,two,'declined',f'{two.name} shakes their head. "I can’t talk right now."')
        return session['uid']
    return transaction(game,one,two,operation,checkpoint)


def advance(game,one,two,uid,command,*,checkpoint=None,roll=None):
    if one is not game.clan.your_cat:raise ValueError('The active player changed.')
    if command not in ('share','pause','joke','relief','reciprocate','finish','eat','skip_food','resume_bedding'):raise ValueError('Unknown conversation choice.')
    def operation(value,saved):
        session=value['sessions'].get(uid)
        if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):
            raise ValueError('The selected conversation changed.')
        if session['phase']=='closed':raise ValueError('This conversation has already ended.')
        if command!='finish':
            participants(game,one,two)
            if session['clock']!=list(social.clock(game)):raise ValueError('Time has moved on. End this conversation before asking again.')
            if command in session['commands']:raise ValueError('That part of the conversation has already happened.')
        store=value['receipts'];fact=store['facts'][session['fact']]
        from . import confidence_contexts as physical
        render=lambda stage,text,**kw:emit(game,value,saved,session,one,two,stage,text,**kw)
        if command=='finish':
            physical.release_food(game,saved,session,one,two,store,'conversation_ended')
            physical.end_work(game,saved,session,one,two,store,render)
            if all(not c.dead and not c.faded and c.in_camp for c in (one,two)):
                emit(game,value,saved,session,one,two,'closed',f'{one.name} dips their head to {two.name} and slips away.')
            else:
                receipts.record(store,'confidence_closed_unobserved',{'actor':str(one.ID),'target':str(two.ID)},
                    list(social.clock(game)),'completed',[str(c.ID) for c in (one,two) if not c.dead and not c.faded and c.in_camp],
                    sources=[session['invitation']],metadata=dict(session=session['uid'],cleanup=True))
            session['phase']='closed'
        elif command=='eat':physical.eat(game,saved,session,one,two,store,render)
        elif command=='skip_food':
            if session['phase']!='awaiting' or session.get('context',{}).get('status')!='offered':raise ValueError('There is no mouse offer to end.')
            physical.release_food(game,saved,session,one,two,store,'player_skipped')
            render('meal_declined',f'{one.name} leaves the mouse untouched. "I’d rather talk first."')
        elif command=='resume_bedding':
            if session['phase']!='shared':raise ValueError('Share the confidence before choosing its aftermath.')
            physical.end_work(game,saved,session,one,two,store,render,resume=True)
            session['phase']='closed'
        elif command in ('pause','joke','share'):
            if session['phase']!='awaiting' or not session['private']:raise ValueError('Private conversation has not been accepted.')
            if command=='pause':
                emit(game,value,saved,session,one,two,'hesitation',f'{one.name} tries twice to find the words. "Take your time," {two.name} murmurs.',metadata=dict(paused=True,started_sentences=2))
            elif command=='joke':
                draw=roll() if roll else int(journal.digest([uid,'joke'])[:8],16)/0xffffffff
                if not isinstance(draw,(int,float)) or not 0<=draw<=1:raise ValueError('The conversation outcome could not be resolved.')
                failed=draw<.5
                touch=(session['touch'] and failed and two.relationships[str(one.ID)].like>=60
                    and two.relationships[str(one.ID)].trust>=50 and social.willing(one,two,'friendly_touch',
                        list(social.clock(game)),game.clan.name))
                gesture=None
                if touch:
                    gesture=receipts.record(store,'friendly_shoulder_bump',{'actor':str(two.ID),'target':str(one.ID)},
                        list(social.clock(game)),'completed',[str(one.ID),str(two.ID)],sources=[session['invitation']],
                        metadata=dict(player_welcomed=True,npc_chose_gesture=True))['uid']
                joke = (f'"So a mouse walks into camp and... oh, fox dung. I forgot the rest." {one.name} scuffs a paw.'
                        if failed else f'"Know any good ways to start a conversation?" {one.name} asks. {two.name} laughs. "That worked."')
                if touch:
                    joke += f' {two.name} nudges their shoulder.'
                emit(game,value,saved,session,one,two,'joke',joke,
                    metadata=dict(failed_joke=failed,gesture=gesture))
            else:
                if not source_valid(saved.records.get(session['topic']),one,two,game):raise ValueError('The original shared experience is no longer verified.')
                if receipts.knows(store,fact['uid'],str(two.ID)):raise ValueError('This confidence has already been shared.')
                physical.before_share(game,saved,session,one,two,store,render)
                news=role_news(saved.records[session['topic']],one)
                if news:
                    verified=store['events'].get(session.get('source_verified'),{})
                    if verified.get('kind')!='own_role_news_verified' or verified.get('metadata',{}).get('role_news')!=news:
                        raise ValueError('The original role-change news is no longer verified.')
                    session['news_report']=receipts.record(store,'own_role_news_reported',{'actor':str(one.ID),'target':str(two.ID)},
                        list(social.clock(game)),'completed',[str(one.ID),str(two.ID)],sources=[session['invitation'],verified['uid']],
                        metadata=dict(topic=session['topic'],role_news=news,owner_chose_report=True,listener_consented=True))['uid']
                event=receipts.record(store,'private_disclosure',{'actor':str(one.ID),'target':str(two.ID)},
                    list(social.clock(game)),'completed',[str(one.ID),str(two.ID)],
                    sources=list(dict.fromkeys([session['invitation'],fact['created_by'],*([session['news_report']] if news else []),
                        *([session['context']['departure']] if session.get('context',{}).get('status')=='at_fern_bank' else [])])),
                    metadata=dict(fact=fact['uid'],owner_chose_share=True,listener_consented=True,stage='disclosure'))
                receipts.disclose(store,fact['uid'],str(two.ID),event['uid']);session['phase']='shared'
                emit_event(game,value,saved,session,one,two,event,'disclosure','')
                for a,b in ((one,two),(two,one)):
                    relation=a.relationships[str(b.ID)];relation.like+=1;relation.trust+=1
                    relation.log.append(saved.records[session['rows'][-1]]['text'])
                physical.after_share(game,saved,session,one,two,store,render,event['uid'])
        else:
            if session['phase']!='shared':raise ValueError('Share the confidence before choosing its aftermath.')
            if command=='relief':emit(game,value,saved,session,one,two,'relief',f'{one.name} uncurls their tail. "I’m glad I told you."',metadata=dict(owner_chose_relief=True))
            else:emit(game,value,saved,session,one,two,'reciprocity',f'{one.name} catches {two.name}’s eye. "If you ever need someone to listen, come find me."',metadata=dict(owner_chose_to_listen=True))
        session['commands'].append(command)
        return deepcopy(session)
    return transaction(game,one,two,operation,checkpoint)


def view(game,one,two,uid):
    value=data(game);session=value['sessions'].get(uid)
    if session is None or session['actor']!=str(one.ID) or session['target']!=str(two.ID):raise ValueError('That conversation is unavailable.')
    return dict(session=deepcopy(session),text='\n\n'.join(social.state(game).records[key]['text'] for key in session['rows']),
        topic_label=social.state(game).records[session['topic']]['category'].lower(),
        feeling=value['receipts']['facts'][session['fact']]['payload']['feeling'],
        shared=receipts.knows(value['receipts'],session['fact'],str(two.ID)))
