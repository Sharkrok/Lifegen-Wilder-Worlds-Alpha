
from copy import deepcopy
from functools import wraps
import logging
from . import lesson_support as social,journal
from wilder_worlds_core import event_receipts as core

KEY='ww_mentor_graduation'
ADULT_RANKS=frozenset(('warrior','deputy','leader','elder','mediator'))
log=logging.getLogger(__name__)


def fresh(clan):return dict(schema=1,clan=str(clan),receipts=core.fresh(clan),promotions={},ceremonies={},certificates={},departures={},results={})


def data(game):
    old=social.state(game).extra.get(KEY)
    if old is None:return fresh(game.clan.name)
    if not isinstance(old,dict) or type(old.get('schema')) is not int or old['schema']!=1 or old.get('clan')!=str(game.clan.name):raise ValueError('Saved graduation observations need review.')
    value=deepcopy(old);value['receipts']=core.read(old['receipts'],game.clan.name)
    for field,kinds in (('promotions',('native_warrior_promotion',)),('ceremonies',('native_apprentice_ceremony',)),
            ('certificates',('native_graduation_certified','native_saved_graduation_imported')),
            ('departures',('native_post_graduation_departure',)),('results',('native_post_graduation_result','native_post_graduation_gap'))):
        if not isinstance(value.get(field),dict):raise ValueError('A graduation observation lost its source map.')
        for ident,row in value[field].items():
            event=value['receipts']['events'].get(row.get('source')) if isinstance(row,dict) else None
            if event is None or event['kind'] not in kinds or row!={'source':event['uid'],**event['metadata']}:
                raise ValueError('A graduation observation differs from its native source.')
            if field in ('promotions','ceremonies','certificates') and ident!=row.get('graduate'):raise ValueError('A graduation source belongs to another cat.')
            if field=='departures' and ident!=row['source']:raise ValueError('A departure lost its own source identity.')
            if field=='results' and ident!=row.get('departure'):raise ValueError('A result belongs to another departure.')
            if field=='certificates' and row.get('coverage')=='observed':
                promotion=value['receipts']['events'].get(row.get('promotion'))
                ceremony=value['receipts']['events'].get(row.get('ceremony_source'))
                if not promotion or promotion['kind']!='native_warrior_promotion' or not ceremony or ceremony['kind']!='native_apprentice_ceremony':raise ValueError('An observed graduation lost its promotion or ceremony.')
    return value


def enabled(game):
    clan=getattr(game,'clan',None);saved=getattr(clan,'_ww_journal',None)
    return bool(clan and not getattr(clan,'_ww_campaign',None) and saved and not saved.error and not saved.save_error and saved.clan==str(clan.name))


def registered(cat):
    from scripts.cat.cats import Cat
    return cat is not None and Cat.all_cats.get(str(cat.ID)) is cat and not cat.faded


def pair(teacher,graduate):
    return (registered(teacher) and registered(graduate) and teacher is not graduate
        and str(teacher.ID) in set(map(str,getattr(graduate,'former_mentor',())))
        and str(graduate.ID) in set(map(str,getattr(teacher,'former_apprentices',())))
        and str(graduate.status.rank) in ADULT_RANKS and graduate.mentor is None)


def ceremony(cat):
    row=getattr(cat.history,'app_ceremony',None)
    if (not isinstance(row,dict) or type(row.get('moon')) is not int or type(row.get('graduation_age')) is not int
            or row['moon']<0 or not 6<=row['graduation_age']<=cat.moons or not isinstance(row.get('honor'),str)):
        return None
    return deepcopy(row)


def record(value,game,teacher,graduate,kind,metadata,*,sources=(),observers=None):
    event=core.record(value['receipts'],kind,{'actor':str(teacher.ID),'target':str(graduate.ID)},list(social.clock(game)),
        'completed',[str(teacher.ID),str(graduate.ID)] if observers is None else observers,sources=sources,metadata=metadata)
    return dict(source=event['uid'],**deepcopy(event['metadata']))


def native_events(game):
    result=[]
    for event in getattr(game,'cur_events_list',()):
        ids=list(dict.fromkeys([*map(str,getattr(event,'cats_involved',()) or ()),
            *(str(getattr(c,'ID',c)) for c in (getattr(event,'cat_dict',{}) or {}).values())]))
        kinds=list(map(str,getattr(event,'types',()) or ()))
        result.append(dict(uid=journal.digest([getattr(event,'text',''),ids,kinds]),cats=ids,types=kinds))
    return result


def prior_shared_activity(game,certificate,teacher,graduate):
    ids={str(teacher.ID),str(graduate.ID)};baseline=certificate.get('journal_sequence',0)
    for row in social.state(game).records.values():
        if row.get('interaction_sequence',0)<=baseline or not ids<=set(map(str,row.get('cats',()))):continue
        activity=row.get('camp_activity',{})
        if activity.get('action') in ('mouse_hunt','fish') and activity.get('accepted') is True:return True
    previous={row['uid'] for row in certificate.get('native_events',())}
    return any(ids<=set(row['cats']) and row['uid'] not in previous and 'ceremony' not in row['types']
        for row in native_events(game))


def commit(game,teacher,graduate,operation):
    saved=social.state(game)
    with saved.lock:
        before=saved.extra,saved.dirty
        try:
            value=data(game);result=operation(value,saved)
            saved.extra={**saved.extra,KEY:value};saved.dirty=True
            from scripts.game_structure.game.switches import Switch,switch_set_value
            switch_set_value(Switch.saved_clan,False)
            return result
        except Exception:
            saved.extra,saved.dirty=before
            raise


def certify(value,game,teacher,graduate):
    current=ceremony(graduate);promotion=value['promotions'].get(str(graduate.ID));spoken=value['ceremonies'].get(str(graduate.ID))
    if (not pair(teacher,graduate) or current is None or not promotion or not spoken
            or promotion['clock']!=list(social.clock(game)) or spoken['clock']!=promotion['clock']
            or spoken['native_ceremony']!=current or current['moon']!=game.clan.age
            or current['graduation_age']!=graduate.moons or promotion['mentor']!=str(teacher.ID)):
        return None
    previous=value['certificates'].get(str(graduate.ID))
    if previous and previous.get('promotion')==promotion['source'] and previous.get('ceremony_source')==spoken['source']:return previous
    ranks=promotion['before'].get('rank_history')
    first_life=(isinstance(ranks,list) and bool(ranks) and not any(row.get('rank') in ADULT_RANKS for row in ranks)
        and not spoken.get('had_previous_ceremony',True) and previous is None)
    fields=dict(graduate=str(graduate.ID),mentor=str(teacher.ID),former_mentors=list(dict.fromkeys(map(str,graduate.former_mentor))),
        native_ceremony=current,coverage='observed',clock=list(social.clock(game)),promotion=promotion['source'],ceremony_source=spoken['source'],
        first_warrior_life=first_life,journal_sequence=max(social.state(game).extra.get('interaction_sequence',0),social.state(game).extra.get('health_sequence',0)),native_events=native_events(game))
    row=record(value,game,teacher,graduate,'native_graduation_certified',fields,sources=[promotion['source'],spoken['source']])
    value['certificates'][str(graduate.ID)]=row
    return row


def observe_promotion(game,teacher,graduate,before):
    if not enabled(game) or not pair(teacher,graduate) or before.get('rank')!='apprentice' or str(graduate.status.rank)!='warrior':return None
    def operation(value,saved):
        fields=dict(graduate=str(graduate.ID),mentor=str(teacher.ID),before=before,after_rank='warrior',
            reciprocal_former_relation=True,clock=list(social.clock(game)))
        value['promotions'][str(graduate.ID)]=record(value,game,teacher,graduate,'native_warrior_promotion',fields)
        return certify(value,game,teacher,graduate)
    return commit(game,teacher,graduate,operation)


def observe_ceremony(game,teacher,graduate,*,previous_native=None):
    current=ceremony(graduate)
    if not enabled(game) or not registered(teacher) or not registered(graduate) or current is None:return None
    if current['moon']!=game.clan.age or current['graduation_age']!=graduate.moons:return None
    def operation(value,saved):
        fields=dict(graduate=str(graduate.ID),mentor=str(teacher.ID),native_ceremony=current,had_previous_ceremony=bool(previous_native),clock=list(social.clock(game)))
        value['ceremonies'][str(graduate.ID)]=record(value,game,teacher,graduate,'native_apprentice_ceremony',fields)
        return certify(value,game,teacher,graduate)
    return commit(game,teacher,graduate,operation)


def ensure_certificate(game,teacher,graduate):
    if not enabled(game) or not pair(teacher,graduate):return None
    old=data(game)['certificates'].get(str(graduate.ID))
    if old and str(teacher.ID) in old['former_mentors']:return old
    current=ceremony(graduate)
    if current is None or current['moon']>game.clan.age:return None


    def operation(value,saved):
        observed=certify(value,game,teacher,graduate)
        if observed:return observed
        if str(graduate.ID) in value['promotions'] or str(graduate.ID) in value['ceremonies']:return None
        fields=dict(graduate=str(graduate.ID),mentor=str(teacher.ID),former_mentors=list(dict.fromkeys(map(str,graduate.former_mentor))),
            native_ceremony=current,coverage='historical',clock=list(social.clock(game)),source_field='native History.app_ceremony')
        row=record(value,game,teacher,graduate,'native_saved_graduation_imported',fields)
        value['certificates'][str(graduate.ID)]=row;return row
    return commit(game,teacher,graduate,operation)


def shared_departures(game,teacher,graduate):
    certificate=ensure_certificate(game,teacher,graduate)
    if certificate is None:return []
    return [row for row in data(game)['departures'].values() if row['certificate']==certificate['source']
        and {str(teacher.ID),str(graduate.ID)}<=set(row['participants'])]


def observe_departure(game,patrol,kind):
    if not enabled(game) or getattr(patrol,'patrol_event',None) is None:return []
    from scripts.cat.cats import Cat
    ids=[str(c.ID) for c in patrol.patrol_cats if registered(c)]
    types=set(getattr(patrol.patrol_event,'types',()) or ())
    mode='hunting' if kind=='hunting' or 'hunting' in types else 'not_hunting' if kind in ('training','border','med','date','df') else 'unknown'
    certificates=data(game)['certificates'];result=[]
    for certificate in certificates.values():
        graduate=Cat.all_cats.get(certificate['graduate'])
        if graduate is None or str(graduate.ID) not in ids:continue
        for mentor_id in certificate['former_mentors']:
            teacher=Cat.all_cats.get(mentor_id)
            if teacher is None or mentor_id not in ids or not pair(teacher,graduate):continue
            def operation(value,saved):
                prior=[row for row in value['departures'].values() if row['graduate']==str(graduate.ID)
                    and {mentor_id,str(graduate.ID)}<=set(row['participants']) and row['kind'] in ('hunting','unknown')]
                fields=dict(graduate=str(graduate.ID),mentor=mentor_id,certificate=certificate['source'],participants=ids,kind=mode,
                    native_event=str(patrol.patrol_event.patrol_id),native_type=kind,clock=list(social.clock(game)),
                    first_possible_hunt=certificate['coverage']=='observed' and certificate.get('first_warrior_life') is True and certificate['clock']==list(social.clock(game))
                        and mode=='hunting' and not prior and not prior_shared_activity(game,certificate,teacher,graduate))
                row=record(value,game,teacher,graduate,'native_post_graduation_departure',fields,sources=[certificate['source']],observers=ids)
                value['departures'][row['source']]=row;return row['source']
            result.append(commit(game,teacher,graduate,operation))
    return result


def first_completed_hunt(game,departure):
    value=data(game);row=value['departures'].get(departure);result=value['results'].get(departure)
    if not row or row.get('first_possible_hunt') is not True or not result or not result['source_available'] or result['path']=='decline':return False
    native=social.state(game).records.get(result['native_record'])
    return bool(native and native.get('patrol')==result['native_patrol'] and set(row['participants'])<=set(native.get('cats',())))


def observe_result(game,patrol,departures,before_uid,path):
    if not enabled(game):return []
    from scripts.cat.cats import Cat
    native=social.state(game).records.get(getattr(patrol,'_ww_patrol_record',None))
    actual=bool(native and native['uid']!=before_uid and 'patrol_result' in native.get('types',())
        and native.get('patrol',{}).get('path')==path)
    result=[]
    for ident in departures:
        dep=data(game)['departures'].get(ident)
        if not dep or ident in data(game)['results']:continue
        matches=bool(actual and native.get('patrol',{}).get('id')==dep['native_event']
            and set(dep['participants'])<=set(native.get('cats',())))
        teacher,graduate=Cat.all_cats.get(dep['mentor']),Cat.all_cats.get(dep['graduate'])
        if teacher is None or graduate is None:continue
        def operation(value,saved):
            fields=dict(departure=ident,graduate=str(graduate.ID),mentor=str(teacher.ID),native_record=native['uid'] if matches else None,
                native_patrol=deepcopy(native.get('patrol')) if matches else None,path=path,source_available=matches,clock=list(social.clock(game)))
            observers=[str(c.ID) for c in patrol.patrol_cats if registered(c) and not c.dead]
            row=record(value,game,teacher,graduate,'native_post_graduation_result' if matches else 'native_post_graduation_gap',fields,sources=[ident],observers=observers)
            value['results'][ident]=row;return row['source']
        result.append(commit(game,teacher,graduate,operation))
    return result


def install_cat(cls):
    if getattr(cls,'_ww_graduation_observer',False):return
    from scripts.cat.history import History
    original=cls.rank_change
    @wraps(original)
    def changing(cat,*args,**kwargs):
        from scripts.game_structure import game
        before=dict(rank=str(cat.status.rank),mentor=str(cat.mentor) if cat.mentor else None,age=cat.moons)
        history=getattr(cat.status,'group_history',None)
        before['rank_history']=[dict(group=str(r.get('group')),rank=str(r.get('rank')),moons_as=r.get('moons_as')) for r in history] if isinstance(history,list) and all(isinstance(r,dict) for r in history) else None
        teacher=cls.all_cats.get(before['mentor'])
        result=original(cat,*args,**kwargs)
        if teacher is not None and before['rank']=='apprentice' and str(cat.status.rank)=='warrior':
            try:observe_promotion(game,teacher,cat,before)
            except (ValueError,KeyError,TypeError,AttributeError,OSError):log.exception('Native promotion succeeded; its optional graduation observation is unavailable.')
        return result
    cls.rank_change=changing;cls._ww_graduation_observer=True
    if getattr(History,'_ww_graduation_observer',False):return
    original_ceremony=History.add_app_ceremony
    @wraps(original_ceremony)
    def celebrated(history,*args,**kwargs):
        from scripts.game_structure import game
        cat=history.cat;mentor=cat.mentor;previous=deepcopy(getattr(history,'app_ceremony',None))
        result=original_ceremony(history,*args,**kwargs)
        ids=[str(mentor)] if mentor else list(reversed(list(map(str,getattr(cat,'former_mentor',())))))
        teacher=next((cls.all_cats.get(i) for i in ids if cls.all_cats.get(i) is not None),None)
        if teacher is not None:
            try:observe_ceremony(game,teacher,cat,previous_native=previous)
            except (ValueError,KeyError,TypeError,AttributeError,OSError):log.exception('Native ceremony succeeded; its optional graduation observation is unavailable.')
        return result
    History.add_app_ceremony=celebrated;History._ww_graduation_observer=True


def install_patrol(cls):
    if getattr(cls,'_ww_graduate_patrol_observer',False):return
    setup,proceed=cls.setup_patrol,cls.proceed_patrol
    @wraps(setup)
    def starting(patrol,cats,kind,*args,**kwargs):
        patrol._ww_graduate_departures=[];result=setup(patrol,cats,kind,*args,**kwargs)
        from scripts.game_structure import game
        try:patrol._ww_graduate_departures=observe_departure(game,patrol,kind)
        except (ValueError,KeyError,TypeError,AttributeError,OSError):log.exception('Native patrol started; its optional graduation observation is unavailable.')
        return result
    @wraps(proceed)
    def completing(patrol,path,*args,**kwargs):
        before=getattr(patrol,'_ww_patrol_record',None);result=proceed(patrol,path,*args,**kwargs)
        from scripts.game_structure import game
        try:observe_result(game,patrol,getattr(patrol,'_ww_graduate_departures',()),before,path)
        except (ValueError,KeyError,TypeError,AttributeError,OSError):log.exception('Native patrol completed; its optional graduation observation is unavailable.')
        return result
    cls.setup_patrol=starting;cls.proceed_patrol=completing;cls._ww_graduate_patrol_observer=True
