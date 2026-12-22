
from copy import deepcopy
from . import journal,lesson_support as social,lesson_dialogue as writing
from wilder_worlds_core import event_receipts as core
from wilder_worlds_core import family_childhood as childhood
from wilder_worlds_core import family_response_choices as player_responses

KEY='ww_family_names'
ACTIONS = {
    'welcome': 'Tell them they belong', 'origins': 'Invite questions about the past',
    'feelings': 'Ask how they feel', 'unknown_history': 'Share what you remember',
    'offer_name': 'Offer a name', 'try_name': 'Hear them try it',
    'mother': 'Talk about their mother', 'gather_moss': 'Gather moss',
    'nest': 'Make a nest for two', 'settle': 'Invite them to share',
    'give_spot': 'Give them your spot', 'return_nest': 'Offer the nest again',
    'quiet_family': 'Listen for a quiet reply', 'younger_question': 'Talk about being siblings',
    'origin_touch': 'Offer comfort', 'call_stranger': 'Call them a stranger',
    'stranger_regret': 'Talk about what you said', 'plan_gathering': 'Plan an introduction',
    'gathering_introduce': 'Let them introduce you', 'close': 'Finish talking',
}


def introduction_line(one, two, word):
    if word == str(one.name):
        line = f"This is {one.name}."
    elif word == "family":
        line = f"This is {one.name}. We’re family."
    else:
        line = f"This is my {word}, {one.name}."
    return f'“{line}” {two.name} turns to let {one.name} join the conversation.'


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),sessions={},words={},nests={},plans={})


def child_pair(game,one,two):
    return childhood.young(__import__('sys').modules[__name__],game,one,two)


def available_actions(game,one,two):
    allowed=childhood.commands(two) if child_pair(game,one,two) else set(ACTIONS)
    return [(key,label) for key,label in ACTIONS.items() if key in allowed]


def data(game):
    saved=social.state(game);old=saved.extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if (not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name)
            or any(not isinstance(old.get(k),dict) for k in ('sessions','words','nests','plans'))):raise ValueError('These family conversations need review. Their records are preserved.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name);events=value['receipts']['events']
    for uid,s in value['sessions'].items():
        inv=events.get(s.get('invitation')) if isinstance(s,dict) else None;proof=events.get(s.get('state_proof')) if isinstance(s,dict) else None
        if (not inv or uid!=inv['uid'] or uid!=s.get('uid') or inv['kind']!='family_names_invitation' or inv['roles']!={'actor':s.get('actor'),'target':s.get('target')}
                or inv['clock']!=s.get('clock') or s.get('phase') not in ('talking','closed') or not isinstance(s.get('commands'),list)
                or len(s['commands'])!=len(set(s['commands'])) or not isinstance(s.get('rows'),list) or not isinstance(s.get('row_hashes'),dict)
                or set(s['rows'])!=set(s['row_hashes']) or not proof or proof['kind']!='family_names_state' or proof['roles']!=inv['roles']
                or proof['metadata'].get('snapshot')!={k:v for k,v in s.items() if k!='state_proof'}):raise ValueError('A family conversation lost its completed choices.')
        for key in s['rows']:
            row=saved.records.get(key);source=events.get(key)
            if (not row or not source or source['roles']!=inv['roles'] or row.get('roles')!=inv['roles'] or journal.digest(row)!=s['row_hashes'][key]
                    or row.get('family_names',{}).get('session')!=uid or row['family_names'].get('event')!=key):raise ValueError('A family conversation lost its dialogue source.')
    for field,kinds in (('words',('family_word_chosen',)),('nests',('family_nest_prepared','family_nest_offered','family_nest_answered','family_spot_given')),
            ('plans',('family_introduction_planned','family_introduction_completed'))):
        for key,entry in value[field].items():
            e=events.get(entry.get('source')) if isinstance(entry,dict) else None
            if not e or e['kind'] not in kinds or key!=pair_key(e['roles']['actor'],e['roles']['target']) or entry!={'source':e['uid'],**e['metadata']}:
                raise ValueError('A family choice no longer matches what happened.')
    if value['nests']:
        from . import family_materials as camp
        for entry in value['nests'].values():
            materials=camp.events(game,entry.get('group'))
            source=materials.get(entry.get('moss_source'));family_source=events[entry['source']]
            if (not source or source['kind']!='family_nest_moss_used' or source['roles']!=family_source['roles']
                    or source['metadata'].get('materials_delta')!={'moss':-1} or journal.digest(source)!=entry.get('moss_digest')):
                raise ValueError('The family nest lost the moss it actually used.')
    return value


def pair_key(one,two):return str(getattr(one,'ID',one))+':'+str(getattr(two,'ID',two))


def public_family(game):
    from scripts.cat.cats import Cat
    from .family_visibility import display_edges
    from wilder_worlds_core.affectionate_gifts import public_parents
    hidden=display_edges(Cat.all_cats)
    return {str(c.ID):dict(blood=[] if str(c.ID) in hidden else sorted(
        map(str, public_parents(c)-set(c.adoptive_parents))),
        adopted=[str(i) for i in c.adoptive_parents if i is not None]) for c in Cat.all_cats.values()}


def relation(game,one,two):
    if one is two:return None
    family=public_family(game);a=family.get(str(one.ID));b=family.get(str(two.ID))
    if not a or not b:return None
    if str(one.ID) in b['adopted']:return dict(kind='parent',actor=str(one.ID),target=str(two.ID),public_parent=str(one.ID))
    if str(two.ID) in a['adopted']:return dict(kind='parent',actor=str(two.ID),target=str(one.ID),public_parent=str(two.ID))
    shared=set(a['blood']+a['adopted'])&set(b['blood']+b['adopted'])
    if shared and shared&(set(a['adopted'])|set(b['adopted'])):
        actor,target=sorted((str(one.ID),str(two.ID)))
        return dict(kind='siblings',actor=actor,target=target,public_parent=sorted(shared)[0])
    return None


def roles(game,one,two):
    from scripts.cat.cats import Cat
    info=relation(game,one,two)
    return (Cat.all_cats[info['actor']],Cat.all_cats[info['target']]) if info else None


def gathering_api(game):
    from .family_gathering import api
    return api(game)


def meeting(game):
    from .family_gathering import meeting as current
    return current(game)


def participants(game,one,two):
    import i18n
    from scripts.cat.cats import Cat
    if child_pair(game,one,two):
        error=childhood.participants(__import__('sys').modules[__name__],game,one,two)
        if error:return error
        data(game);return ''
    if roles(game,one,two)!=(one,two) or min(one.moons,two.moons)<6 or game.clan.your_cat not in (one,two):
        return 'Choose recorded adoptive kin, aged six moons or older.'
    if relation(game,one,two)['kind']=='parent' and one.moons<12:
        return 'This conversation needs an adult adoptive parent.'
    saved=social.state(game);report=meeting(game)
    if (i18n.config.get('locale')!='en' or saved.clan!=str(game.clan.name)
            or getattr(game,'_ww_weekly_turn_processing',False)):
        return 'Wait until the English Clan journal is available.'
    if report:
        ids=gathering_api(game).gv_ids(report)
        if any(Cat.all_cats.get(str(c.ID)) is not c or c.dead or c.faded or str(c.ID) not in ids for c in (one,two)):
            return 'Both family members must attend this Gathering.'
    elif writing.available(game,one,two) is None:
        return 'Both family members must be available in camp with a working English Clan journal.'
    if any(str(b.ID) not in a.relationships for a,b in ((one,two),(two,one))):
        return 'Their relationship records need review.'
    data(game);return '' 


def pending(game,one,two):
    return next((s['uid'] for s in reversed(list(data(game)['sessions'].values())) if (s['actor'],s['target'],s['player'])==(str(one.ID),str(two.ID),str(game.clan.your_cat.ID))
        and s['clock']==list(social.clock(game)) and s['phase']=='talking'),None)


def reason(game,first,second):
    pair=roles(game,first,second)
    if not pair:return 'Choose recorded adoptive kin.'
    error=participants(game,*pair)
    if error:return error
    report=meeting(game)
    if report:
        return introduction_reason(game,*pair,report)
    api=gathering_api(game)
    if api and api.gv_active(game):return 'Finish the Gathering before starting a camp conversation.'
    if pending(game,*pair):return ''
    if child_pair(game,*pair):return childhood.reason(__import__('sys').modules[__name__],game)
    player=game.clan.your_cat
    return social.reason(game,player,second if player is first else first,'visit')


def transaction(game,one,two,operation,checkpoint=None,extras=(),reports=()):
    saved=social.state(game)
    with saved.lock:
        before=saved.extra,saved.records,saved.dirty
        cats=list({str(c.ID):c for c in (one,two,*extras)}.values());histories=[(c.history,c.history.beginning) for c in cats]
        relations=[(r,r._trust,deepcopy(r.no_longer_neutral),deepcopy(r.log),hasattr(r,'_ww_weekly_social'),deepcopy(getattr(r,'_ww_weekly_social',None)))
            for c in cats for other in cats if c is not other and (r:=c.relationships.get(str(other.ID))) is not None]
        external=[(r,deepcopy(r)) for r in reports];memo={id(r):r for r in reports}
        try:
            saved.extra=deepcopy(saved.extra);saved.records=deepcopy(saved.records)
            for history,old in histories:history.beginning=deepcopy(old,memo)
            result=operation(data(game),saved)
            value,result=result;saved.extra[KEY]=value;saved.dirty=True
            if checkpoint:checkpoint()
            from scripts.game_structure.game.switches import Switch,switch_set_value
            switch_set_value(Switch.saved_clan,False);return result
        except Exception:
            saved.extra,saved.records,saved.dirty=before
            for history,old in histories:history.beginning=old
            for r,trust,neutral,log,existed,weekly in relations:
                r._trust,r.no_longer_neutral,r.log=trust,neutral,log
                if existed:r._ww_weekly_social=weekly
                elif hasattr(r,'_ww_weekly_social'):del r._ww_weekly_social
            for r,old in external:r.clear();r.update(old)
            raise


def event(value,game,one,two,kind,meta=None,*,sources=(),observers=None,outcome='completed'):
    return core.record(value['receipts'],kind,{'actor':str(one.ID),'target':str(two.ID)},list(social.clock(game)),outcome,
        [str(one.ID),str(two.ID)] if observers is None else observers,sources=sources,metadata=meta)


def seal(value,game,s,one,two):
    e=event(value,game,one,two,'family_names_state',dict(snapshot={k:deepcopy(v) for k,v in s.items() if k!='state_proof'}),sources=[s['invitation']]);s['state_proof']=e['uid']


def eligible(guard,facts):
    # Check what the cats actually chose before giving the scene a spoken line.
    answers = facts.get("response_decisions", {})
    if guard == "unknown_history":
        return facts.get("early_history", {}).get("source", {}).get("kind") == "unestablished"
    if guard == "try_name":
        return answers.get("target_name_pause") == "pause" and facts.get("new_word")
    if guard == "settle":
        return (
            answers.get("target_nest_choice_settle") == "hesitate_then_settle"
            and answers.get("target_nest_distance") == "near"
        )
    if guard == "origin_touch":
        return facts.get("shoulder_touch_consented") is True
    if guard == "stranger_regret":
        return answers.get("guardian_regret") == "regret"
    return {'nest_right':facts.get('nest_prepared'),'space_offered':facts.get('nest_prepared'),
        'fresh_soft_moss':facts.get('fresh_soft_moss'),'new_nest':facts.get('new_nest')}.get(guard,True)


def emit(value,saved,game,s,one,two,stage,text,*,facts=None,context='',witnesses=()):
    facts=facts or {};actors=list({str(c.ID):c for c in (one,two,*witnesses)}.values())
    source=event(value,game,one,two,'family_names_'+stage,dict(session=s['uid'],facts=facts),sources=[s['invitation']],observers=[str(c.ID) for c in actors])
    options=[k for k,row in writing.candidates().items() if row['route']=='family_names_'+stage and eligible(row['guard'],facts)]
    chosen=None if child_pair(game,one,two) or not options else writing.select(game,saved,dict(kind='family_names',uid=source['uid'],event=deepcopy(source)),one,two,options)
    display=childhood.render(stage,one,two,text,s) if child_pair(game,one,two) else chosen['text'] if chosen else text
    if stage == 'return_nest' and chosen:
        display = ' '.join(part for part in (display, context, text) if part)
    elif context:
        # Put the actual introduction after the moment of waiting for it.
        if stage == 'gathering_introduce':
            display = display + '\n\n' + context if chosen else context
        else:
            display = context + '\n\n' + display
    sequence=max(saved.extra.get('interaction_sequence',0),saved.extra.get('health_sequence',0))+1
    row=dict(uid=source['uid'],moon=game.clan.age,observed_moon=game.clan.age,interaction_sequence=sequence,category='Adoptive family',text=display,
        cats=[str(c.ID) for c in actors],roles=source['roles'],actors={str(c.ID):journal.actor_snapshot(c) for c in actors},types=['interaction_result','family_names'],
        family_names=dict(session=s['uid'],event=source['uid'],clock=list(social.clock(game)),stage=stage))
    if chosen:row['writing_dialogue']=chosen
    saved.records[row['uid']]=row;saved.extra['interaction_sequence']=sequence;s['rows'].append(row['uid']);s['row_hashes'][row['uid']]=journal.digest(row)
    for c in actors:
        if c.history.beginning is None:c.history.beginning={}
        c.history.beginning.setdefault(KEY,[]).append(dict(uid=row['uid'],clock=list(social.clock(game)),stage=stage))
    return row


def begin(game,first,second):
    error=reason(game,first,second)
    if error:raise ValueError(error)
    one,two=roles(game,first,second);old=pending(game,one,two)
    if old:return old
    def operation(value,saved):
        player=game.clan.your_cat;other=two if player is one else one
        accepted=social.willing(player,other,'family_names_conversation',list(social.clock(game)),game.clan.name)
        inv=event(value,game,one,two,'family_names_invitation',dict(accepted=accepted,public_family=relation(game,one,two)),outcome='accepted' if accepted else 'declined')
        s=dict(uid=inv['uid'],invitation=inv['uid'],actor=str(one.ID),target=str(two.ID),player=str(player.ID),clock=list(social.clock(game)),
            phase='talking' if accepted else 'closed',commands=[],rows=[],row_hashes={});value['sessions'][s['uid']]=s
        opening = (
            f'{one.name} and {two.name} find a quiet spot to talk.'
            if accepted else f'“Can we talk later?” {other.name} asks.'
        )
        emit(value,saved,game,s,one,two,'opening',opening)
        if meeting(game) is None:
            budget=social.ledger(game);budget['last'][str(player.ID)]=list(social.clock(game));saved.extra[social.KEY]=budget
        seal(value,game,s,one,two);return value,s['uid']
    report=meeting(game)
    return transaction(game,one,two,operation,reports=(report,) if report else ())


def mothers(game,one,two):
    from scripts.cat.cats import Cat
    parents=public_family(game)[str(two.ID)]
    return [Cat.all_cats[i] for i in dict.fromkeys(parents['blood']+parents['adopted']) if i!=str(one.ID) and i in Cat.all_cats]


def younger(game,one,two):
    from scripts.cat.cats import Cat
    return [c for c in Cat.all_cats.values() if c not in (one,two) and 6<=c.moons<min(one.moons,two.moons)
        and writing.available(game,one,c) is not None and not social.away(game,c)
        and all(str(b.ID) in a.relationships for a,b in ((one,c),(two,c),(c,one),(c,two)))]


def introduction_reason(game,one,two,report):
    api=gathering_api(game);plan=data(game)['plans'].get(pair_key(one,two))
    if not plan or plan.get('completed'):return 'Agree in camp to make an introduction at the next shared Gathering.'
    if not data(game)['words'].get(pair_key(one,two),{}).get('word'):return 'Let them choose the word for this introduction first.'
    if core.tick(plan['clock'])>=core.tick(list(social.clock(game))):return 'Wait for the next shared Gathering.'
    if not {str(one.ID),str(two.ID)}<=api.gv_ids(report):return 'Both family members must attend this Gathering.'
    from scripts.cat.cats import Cat
    if not any(key not in (str(one.ID),str(two.ID)) and key in Cat.all_cats and not Cat.all_cats[key].dead for key in api.gv_ids(report)):
        return 'Another attending cat is needed for an introduction.'
    return ''


def action_reason(game,one,two,s,command):
    if command not in ACTIONS:return 'Choose a family conversation action.'
    error=participants(game,one,two)
    if error:return error
    if child_pair(game,one,two) and command not in childhood.commands(two):
        return 'Choose one of this kit’s age-appropriate family conversations.'
    if (s['actor'],s['target'],s['player'])!=(str(one.ID),str(two.ID),str(game.clan.your_cat.ID)) or s['clock']!=list(social.clock(game)):
        return 'The participants or time changed. Reopen the conversation.'
    if s['phase']!='talking':return 'This conversation has finished.'
    if command in s['commands'] and command!='settle':return 'That choice has already been made.'
    report=meeting(game)
    if report:
        if command not in ('gathering_introduce','close'):return 'Leave the camp conversation until after this Gathering.'
        if command=='gathering_introduce':return introduction_reason(game,one,two,report)
    elif command=='gathering_introduce':return 'Make this introduction at an active Gathering, with both family members attending.'
    key=pair_key(one,two);value=data(game);nest=value['nests'].get(key)
    from wilder_worlds_core.hearing_jurisdiction import current_group
    if nest and nest.get('group')!=current_group(game.clan.your_cat,game.clan):nest=None
    if command=='try_name' and not value['words'].get(key,{}).get('word'):return 'Offer a free choice of family word first.'
    if command=='mother' and relation(game,one,two)['kind']!='parent':return 'This statement is for an adoptive parent and their child.'
    if command=='mother' and not mothers(game,one,two):return 'This statement needs another publicly known parent whom they choose to call mother.'
    if command=='nest':
        if nest:return 'A family nest has already been prepared.'
        from . import family_materials as camp
        if camp.data(game)['materials']['moss']<1:return 'Gather a moss bundle before preparing this nest.'
    if command=='gather_moss':
        from . import camp_work,spend_time
        from wilder_worlds_core.hearing_jurisdiction import current_group
        stamp=spend_time.calendar(game)
        reason=camp_work.CampWork.load(social.state(game),stamp,current_group(game.clan.your_cat,game.clan)).reason('gather',stamp)
        if reason:return reason
    if command=='gather_moss' and any(c.not_working() or bool(getattr(c.pelt,'paralyzed',False)) for c in (one,two)):
        return 'Leave gathering until both cats are well enough to go.'
    if command in ('settle','give_spot','return_nest') and not nest:return 'Prepare the moss nest first.'
    if command=='settle' and nest and nest.get('settled'):return 'They are already settled in the nest.'
    if command=='settle' and nest and nest.get('refused_clock')==list(social.clock(game)):return 'Respect their answer for this period.'
    if command=='give_spot' and nest and not nest.get('guardian_spot'):return 'Your spot has already been given to them.'
    if command=='return_nest' and nest and (not nest.get('refused') or nest.get('settled')):return 'This return needs their earlier refusal to share the nest.'
    if command=='return_nest' and nest and nest.get('refused_clock')==list(social.clock(game)) and game.clan.your_cat is not two:return 'Let them return freely, or leave the invitation until another period.'
    if command=='younger_question' and (relation(game,one,two)['kind']!='siblings' or not younger(game,one,two)):
        return 'This question needs adoptive siblings and an available younger cat who knows them both.'
    if command=='stranger_regret' and not any(e['kind']=='family_stranger_spoken' and e['roles']=={'actor':str(one.ID),'target':str(two.ID)} for e in value['receipts']['events'].values()):
        return 'Discuss this word only if it was actually spoken between these cats.'
    if command=='plan_gathering':
        if gathering_api(game) is None:return 'Gathering introductions are unavailable in this game configuration.'
        if not value['words'].get(key,{}).get('word'):return 'Let them choose the family word first.'
        if key in value['plans'] and not value['plans'][key].get('completed'):return 'An introduction is already planned.'
    return ''


def decide(game,s,label,options,decision=None):
    result=decision(label,tuple(options)) if decision else options[int(journal.digest([game.clan.name,s['uid'],label])[:8],16)%len(options)]
    if result not in options:raise ValueError('That family response is unavailable.')
    return result


def questioner_for(game,one,two,command,identifier=None):
    if command!='younger_question':return None
    pool=younger(game,one,two)
    cat=next((cat for cat in pool if cat.ID==identifier),None) if identifier is not None else next(iter(pool),None)
    if cat is None:raise ValueError('The younger cat is no longer available. Review the conversation again.')
    return cat


def advance(game,one,two,uid,command,*,word='family',mother=None,responses=None,questioner=None,decision=None,checkpoint=None):
    from scripts.cat.cats import Cat
    asked_cat=questioner_for(game,one,two,command,questioner)
    responses=player_responses.validate(game,one,two,command,responses,questioner=asked_cat)
    report=meeting(game);extras=[asked_cat] if asked_cat is not None else []
    if command=='gathering_introduce' and report:
        extras=[Cat.all_cats[k] for k in sorted(gathering_api(game).gv_ids(report)) if k not in (str(one.ID),str(two.ID)) and k in Cat.all_cats and not Cat.all_cats[k].dead][:2]
    def operation(value,saved):
        s=value['sessions'].get(uid)
        if s is None:raise ValueError('That conversation is unavailable.')
        error=action_reason(game,one,two,s,command)
        if error:raise ValueError(error)
        key=pair_key(one,two);player=game.clan.your_cat;other=two if player is one else one
        decisions={}
        def choose(label,options):
            selected=responses[label] if label in responses else decide(game,s,label,options,decision)
            if selected not in options:raise ValueError('That family response is unavailable.')
            decisions[label]=selected
            return selected
        def willing(a,b,label):return b is player or social.willing(a,b,label,list(social.clock(game)),game.clan.name)
        accepted=command=='close' or willing(player,other,'family_names_'+command)
        stage=command;facts={};context='';witnesses=[];text=''
        def remember(field,kind,details):
            e=event(value,game,one,two,kind,details,sources=[uid]);entry={'source':e['uid'],**e['metadata']};value[field][key]=entry;return entry
        if command=='close':s['phase']='closed';text=f'{one.name} and {two.name} finish talking.'
        elif not accepted:stage='boundary';text=f'“Can we leave that for now?” {other.name} asks.'
        elif command=='welcome':text=f'“Of course you belong here, {two.name},” {one.name} says. “You’re family.”'
        elif command=='origins':text=f'“Ask me, {two.name},” {one.name} says. “If I don’t know, I’ll tell you.”'
        elif command=='feelings':text=f'“Do you feel like talking about where you came from, {two.name}?” {one.name} asks.'
        elif command=='unknown_history':
            from wilder_worlds_core import family_origin_accounts
            account=family_origin_accounts.recollection(one,two,Cat,game)
            facts=dict(early_history=account);text=account['text']
            family_origin_accounts.remember(two,account,game)
        elif command=='offer_name':
            if word not in ('family','parent','sibling','mother','father','name'):raise ValueError('Choose an offered family word or their own name.')
            info=relation(game,one,two)
            if word in ('parent','mother','father') and info['kind']!='parent' or word=='sibling' and info['kind']!='siblings':raise ValueError('That family word does not fit their recorded relationship.')
            selected=word if two is player else choose('target_family_word',(word,'name'))
            remember('words','family_word_chosen',dict(word=str(one.name) if selected=='name' else selected,chosen_by=str(two.ID),clock=list(social.clock(game)),guardian_waits=True))
            word_used = value['words'][key]['word']
            context = (
                f'{two.name} decides to stick with {one.name}’s name.'
                if selected == 'name' else f'{two.name} chooses “{word_used}”.'
            )
            text = f'“I like the sound of that,” {one.name} says.'
        elif command=='try_name':
            selected = value['words'][key]
            spoken = selected['word']
            if spoken == str(one.name):
                context = f'“{spoken}?” {two.name} calls softly.'
            elif spoken == 'family':
                context = f'“We’re family,” {two.name} says to {one.name}.'
            else:
                context = f'“You’re my {spoken},” {two.name} says to {one.name}.'
            facts["new_word"] = selected["word"] != str(one.name)
            pause=choose('target_name_pause',('pause','keep_talking'))=='pause'
            text=f'{two.name} falls quiet. {one.name} waits without asking them to try again.' if pause else f'{one.name} listens as {two.name} keeps talking.'
        elif command=='mother':
            choices=mothers(game,one,two)
            chosen=next((c for c in choices if str(c.ID)==str(mother)),None)
            if chosen is None:raise ValueError('Choose the existing public parent they call mother.')
            if two is not player and choose('target_existing_mother',(chosen.ID,'decline'))=='decline':
                accepted=False;text=f'“I’d rather not talk about that,” {two.name} says. {one.name} lets it drop.'
            else:
                facts=dict(existing_parent=str(chosen.ID),chosen_word='mother',chosen_by=str(two.ID))
                if value['words'].get(key,{}).get('word') in (None,'mother'):
                    remember('words','family_word_chosen',dict(word=None,declined_word='mother',chosen_by=str(two.ID),clock=list(social.clock(game)),guardian_waits=True))
                context=f'{two.name} brings up {chosen.name}.'
                text=f'“That’s who I call Mother,” {two.name} says. “I’d like to keep it that way.” {one.name} nods.'
        elif command=='gather_moss':
            from . import family_materials as camp
            resource=camp.data(game);facts=camp.perform(resource,game,one,two,'gather')
            camp.store(game,resource);text=f'{one.name} and {two.name} go looking for moss together.'
        elif command=='nest':
            from . import family_materials as camp
            resource=camp.data(game);fresh_moss=camp.fresh_moss(game)
            paid=camp.material_change(resource,game,one,two,dict(moss=-1),'family_nest_moss_used',family_session=uid)
            camp.store(game,resource)
            remember('nests','family_nest_prepared',dict(moss_source=paid['uid'],moss_digest=journal.digest(paid),warm=True,soft_moss=True,refused=False,settled=False,
                guardian_spot=True,child_spot=True,group=resource['group'],prepared_clock=list(social.clock(game))))
            facts=dict(nest_prepared=True,new_nest=True,fresh_soft_moss=fresh_moss)
            text=f'{one.name} pats down the moss, then scoops out a second hollow for {two.name}.'
        elif command in ('settle','return_nest'):
            nest=value['nests'][key];reply=choose('target_nest_choice_'+command,('hesitate_then_settle','refuse','settle'))
            if reply=='refuse':
                previous={k:v for k,v in nest.items() if k!='source'};previous.update(refused=True,settled=False,refused_clock=list(social.clock(game)))
                remember('nests','family_nest_answered',previous)
                accepted=False;text=f'“I’d rather sleep on my own,” {two.name} says. {one.name} leaves the other half of the nest empty.'
            else:
                old={k:v for k,v in nest.items() if k!='source'};old.update(settled=True,settled_distance=choose('target_nest_distance',('near','own_space')))
                remember('nests','family_nest_answered',old)
                accepted=True
                if reply == 'hesitate_then_settle':
                    context = f'{two.name} pauses at the edge of the nest.'
                text = (
                    f'{two.name} curls up beside {one.name}.'
                    if old['settled_distance'] == 'near'
                    else f'{two.name} settles on the far side of the moss, leaving a little space between them.'
                )
        elif command=='give_spot':
            nest=value['nests'][key];details={k:v for k,v in nest.items() if k!='source'};details.update(guardian_spot=False,child_spot=True)
            remember('nests','family_spot_given',details);text=f'“Here, {two.name}. Take mine.” {one.name} moves over.'
        elif command=='quiet_family':
            accepted=choose('target_quiet_word',('whisper_family','not_ready'))=='whisper_family'
            text=f'“We’re family,” {two.name} whispers. {one.name} smiles.' if accepted else f'{two.name} starts to speak, then shakes their head.'
        elif command=='younger_question':
            younger_cat=extras[0];asked=willing(one,younger_cat,'ask_adoptive_sibling_question')
            accepted=asked and choose('target_sibling_answer',('learning','not_ready'))=='learning'
            if asked:
                witnesses=[younger_cat];facts=dict(younger=str(younger_cat.ID),actual_public_family=relation(game,one,two))
                context=f'“So are you two siblings?” {younger_cat.name} asks.'
                text=f'“We are,” {two.name} says. “We’re still getting the hang of it.”' if accepted else f'“Maybe I’ll tell you another time,” {two.name} says.'
            else:text='They leave the question for another time.'
        elif command=='origin_touch':
            touch=choose('player_origin_touch',('touch','listen'))=='touch'
            consent=touch and willing(one,two,'family_shoulder_touch') and willing(two,one,'family_shoulder_touch')
            if consent:facts=dict(target_chose_origin_concern=True,shoulder_touch_consented=True,shoulder_brushed=True);text=f'“I want to remember,” {two.name} murmurs. {one.name} presses a shoulder against {two.name}’s.'
            else:facts=dict(shoulder_touch_consented=False);text=f'{one.name} leaves room between them and listens as {two.name} talks.'
        elif command=='call_stranger':
            accepted=one is player or choose('guardian_angry_word',('decline','stranger'))=='stranger'
            if accepted:
                before=two.relationships[str(one.ID)].trust;two.relationships[str(one.ID)].trust=before-1
                event(value,game,one,two,'family_stranger_spoken',dict(angry=True,word='stranger',native_trust_before=before,native_trust_after=two.relationships[str(one.ID)].trust),sources=[uid])
                text=f'“You’re a stranger to me!” {one.name} snaps. {two.name} goes still.'
            else:text=f'{one.name} bites back an angry reply.'
        elif command=='stranger_regret':
            regret=choose('guardian_regret',('regret','stand_by'))=='regret'
            accepted=regret and willing(one,two,'discuss_stranger_word')
            if not regret:
                text = f'“I meant it,” {one.name} says. “I’m not taking it back.”'
            elif accepted:
                text = f'“I shouldn’t have called you a stranger,” {one.name} says. {two.name} asks, “Then why did you?”'
            else:
                text = f'“I’m sorry I called you a stranger,” {one.name} says. “I heard you,” {two.name} replies. “I need some time.”'
        elif command=='plan_gathering':
            remember('plans','family_introduction_planned',dict(word=value['words'][key]['word'],chosen_by=str(two.ID),clock=list(social.clock(game)),completed=False))
            text=f'“Next time we’re both at a Gathering,” {one.name} says, “you can introduce me.”'
        elif command=='gathering_introduce':
            plan=value['plans'][key];word_choice=value['words'][key];actual_word=word_choice['word']
            witnesses=extras;facts=dict(meeting=report['id'],attending=[str(c.ID) for c in (one,two,*extras)],word=actual_word,word_source=word_choice['source'],chosen_by=str(two.ID),guardian_waited=True)
            context=introduction_line(one, two, actual_word)
            text=''
            remember('plans','family_introduction_completed',dict(word=actual_word,chosen_by=str(two.ID),clock=plan['clock'],completed=True,meeting=report['id']))
        if decisions:facts['response_decisions']=deepcopy(decisions)
        if not accepted:stage='boundary'
        row=emit(value,saved,game,s,one,two,stage,text,facts=facts,context=context,witnesses=witnesses)
        if command=='gathering_introduce' and accepted:
            from .family_gathering import record
            record(game,report,row)
        if command!='settle' or accepted:s['commands'].append(command)
        seal(value,game,s,one,two);return value,deepcopy(s)
    return transaction(game,one,two,operation,checkpoint,extras=extras,reports=(report,) if report else ())
