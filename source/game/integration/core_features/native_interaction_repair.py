"""Native relationship repair receipts, guarded commit and passive prior history."""
from copy import deepcopy
from dataclasses import dataclass
from . import native_repair_format as queue,interaction_repair as repair,journal


def path(game):return journal.journal_path(game).with_name('ww-imported-interaction-recovery.json')


def native_source(clan,identifier,moon,sequence):
    if type(sequence) is not int or sequence<0:raise ValueError('Invalid native interaction request sequence.')
    request='native-repair-'+journal.digest([clan,identifier,moon,sequence])
    data=dict(clan=clan,origin='native_interaction_check',request_sequence=sequence,
        operations=[dict(id=request,kind='repair_interactions',cat_id=identifier,clan_moon=moon)])
    return queue.imported(data,moon,journal.digest(data))


def native(row):
    if not isinstance(row,dict):return False
    meta=row.get('queue_repair');source=meta.get('source_queue') if isinstance(meta,dict) else None
    data=source.get('data') if isinstance(source,dict) else None
    return row.get('types')==['interaction_repair'] or isinstance(data,dict) and data.get('origin')=='native_interaction_check' 


def link(field,value,unique=True):
    if field=='mentor':valid=value is None or isinstance(value,str)
    else:valid=isinstance(value,list) and all(isinstance(v,str) for v in value) and (not unique or len(value)==len(set(value)))
    if not valid:raise ValueError('Malformed native interaction link.')


def changes(before,after):
    from .record_paths import difference
    result=[c for section,prefix in (('actors','actors'),('relationships','relationships'))
        for owner,values in after[section].items() for c in difference(before[section][owner],values,(prefix,owner))]
    result.extend(difference(before.get('retained',{}),after.get('retained',{}),('retained',)))
    return result


def _validate(row):
    if not isinstance(row,dict) or not isinstance(row.get('queue_repair'),dict):raise ValueError('Malformed transferred interaction repair.')
    meta=row['queue_repair'];source=meta.get('source_queue')
    if not isinstance(source,dict):raise ValueError('Missing interaction repair source.')
    if not native(row):raise ValueError('This receipt belongs to an optional transferred workflow.')
    data=source.get('data');queue.validate(data)
    queue.validate_collection(dict(schema=1,clan=data['clan'],queues=[source]),data['clan'])
    op=next((o for o in data['operations'] if o['id']==meta.get('operation_id')),None)
    before,after=meta.get('before'),meta.get('after')
    if (op is None or op['kind']!='repair_interactions' or not isinstance(before,dict) or not isinstance(after,dict)
            or any(not isinstance(side.get(k),dict) for side in (before,after) for k in ('cat','history','conditions','actors','relationships','files'))
            or row.get('cats')!=[op['cat_id']] or any(side['cat'].get('ID')!=op['cat_id'] for side in (before,after))):
        raise ValueError('Interaction repair identity or snapshots differ.')
    allowed={'mentor','current_apprentice','mate','former_mentor','former_apprentices'}
    if any(not isinstance(info,dict) or not isinstance(info.get('unloaded',{}),dict) for side in (before,after) for info in side['files'].values()):
        raise ValueError('Malformed saved relationship file evidence.')
    if (set(before['cat'])!=set(after['cat']) or any(before['cat'][k]!=after['cat'][k] for k in before['cat'] if k not in allowed)
            or before['history']!=after['history'] or before['conditions']!=after['conditions'] or before['files']!=after['files']
            or set(before['actors'])!=set(after['actors']) or set(before['relationships'])!=set(after['relationships'])):
        raise ValueError('Interaction repair changes unrelated native data.')
    for owner,fields in after['actors'].items():
        if not isinstance(fields,dict) or set(fields)!=set(before['actors'][owner]) or set(fields)-set(repair.LINKS):raise ValueError('Unsupported actor repair scope.')
        for field,value in fields.items():
            link(field,value);link(field,before['actors'][owner][field],False)
            if owner==op['cat_id'] and after['cat'].get('current_apprentice' if field=='apprentice' else field)!=value:raise ValueError('Target actor links differ from its native snapshot.')
    for owner,targets in after['relationships'].items():
        if not isinstance(targets,dict) or set(targets)!=set(before['relationships'][owner]):raise ValueError('Relationship repair scope differs.')
        for other,value in targets.items():
            repair.relation(value,owner,other);old=before['relationships'][owner][other]
            if old is not None:
                repair.relation(old,owner,other)
                if (any(old[k]!=value[k] for k in (*repair.STATS,'log','no_longer_neutral')) or old.get(repair.WEEKLY_KEY)!=value.get(repair.WEEKLY_KEY)):raise ValueError('Existing relationship scores or history were changed.')
            else:
                saved=before['files'].get(owner,{}).get('unloaded',{}).get(other)
                if saved is None:saved=next((r for r in before.get('retained',{}).get(owner,[]) if r['cat_to_id']==other),None)
                if saved is not None:
                    saved=repair.saved_relation(saved,owner,other)
                    if (any(value[k]!=saved[k] for k in (*repair.STATS,'log','no_longer_neutral')) or value.get(repair.WEEKLY_KEY)!=saved.get(repair.WEEKLY_KEY)):raise ValueError('Saved relationship values or history were changed.')
                elif any(value[k]!=0 for k in repair.STATS) or value['log'] or value['no_longer_neutral'] or repair.WEEKLY_KEY in value:
                    raise ValueError('A missing relationship must start neutral, without invented history.')
            if after['relationships'].get(other,{}).get(owner) is None:raise ValueError('A living interaction repair lacks its reciprocal edge.')
    if set(before.get('retained',{}))!=set(after.get('retained',{})):raise ValueError('Retained relationship scope differs.')
    for owner,rows in after.get('retained',{}).items():
        old=before['retained'][owner];saved=before['files'].get(owner,{}).get('unloaded',{})
        if not isinstance(rows,list) or not isinstance(old,list) or any(not isinstance(r,dict) or not isinstance(r.get('cat_to_id'),str) for r in [*old,*rows]):raise ValueError('Malformed retained relationship data.')
        if len({r['cat_to_id'] for r in rows})!=len(rows):raise ValueError('Duplicate retained relationship identities.')
        if any(r not in old and saved.get(r['cat_to_id'])!=r for r in rows):raise ValueError('Retained relationship data was invented or changed.')
        for row_before in old:
            if row_before not in rows:
                peer=row_before['cat_to_id'];promoted=after['relationships'].get(owner,{}).get(peer)
                expected=repair.saved_relation(row_before,owner,peer)
                if promoted is None or (any(promoted[k]!=expected[k] for k in (*repair.STATS,'log','no_longer_neutral')) or promoted.get(repair.WEEKLY_KEY)!=expected.get(repair.WEEKLY_KEY)):raise ValueError('A retained relationship was dropped instead of restored.')
    if 'week' in row or 'observed_week' in row:
        if ('week' not in row or 'observed_week' not in row or not journal.valid_week(row['week'])
                or row['week']!=row['observed_week']):
            raise ValueError('Interaction repair weekly dates need review.')
    direct=data.get('origin')=='native_interaction_check';kind='interaction_repair' if direct else 'legacy_queue_repair'
    if direct and source!=native_source(data['clan'],op['cat_id'],row.get('moon'),data.get('request_sequence')):
        raise ValueError('The native interaction request identity differs.')
    if (row.get('types')!=[kind] or row.get('category')!=('Interaction repair' if direct else 'Transferred interaction repair')
            or type(row.get('moon')) is not int or row['moon']<source['imported_moon'] or row.get('observed_moon')!=row['moon']
            or type(row.get('interaction_sequence')) is not int or row['interaction_sequence']<1
            or not isinstance(row.get('text'),str) or meta.get('changes')!=changes(before,after)
            or meta.get('result_sha256')!=journal.digest(after)
            or row.get('uid')!=journal.digest([kind,{k:v for k,v in row.items() if k!='uid'}])):
        raise ValueError('Interaction repair receipt identity or result differs.')
    return row


def validate(row):
    try:return _validate(row)
    except (KeyError,TypeError,AttributeError) as exc:raise ValueError('Malformed transferred interaction repair data.') from exc


def referenced(row):
    validate(row);meta=row['queue_repair'];result=set(queue.referenced(meta['source_queue']['data']))
    for side in (meta['before'],meta['after']):
        result.update(side['actors']);result.update(side['relationships'])
        for owner,peers in side['relationships'].items():result.update(peers)
        for rows in side.get('retained',{}).values():result.update(r['cat_to_id'] for r in rows)
        for info in side['files'].values():result.update(info.get('unloaded',{}))
        for fields in side['actors'].values():
            for value in fields.values():result.update([value] if isinstance(value,str) else value or [])
        for field in ('parent1','parent2'):result.add(side['cat'].get(field))
        result.update(side['cat'].get('adoptive_parents',[]))
    return {i for i in result if queue.identifier(i)}


def read_path(source,clan):
    try:
        data=queue.decode(source.read_bytes()) if source.exists() else dict(schema=1,clan=clan,records=[])
        if (not isinstance(data,dict) or type(data.get('schema')) is not int or data['schema']!=1
                or data.get('clan')!=clan or not isinstance(data.get('records'),list)):
            raise ValueError('Unknown interaction repair format.')
        seen=set()
        for row in data['records']:
            validate(row) if native(row) else validate_passive(row,clan)
            if row['uid'] in seen or row['queue_repair']['source_queue']['data']['clan']!=clan:raise ValueError('Duplicate or mismatched repair receipt.')
            seen.add(row['uid'])
        return data
    except (OSError,ValueError,TypeError,KeyError) as exc:raise ValueError('Interaction recovery copies need review. Their file was left unchanged.') from exc


def read(game):return read_path(path(game),game.clan.name)


@dataclass
class Review:
    clan: object
    target: object
    moon: int
    state: object
    sequence: int
    health_sequence: int
    collection: dict
    plan: object
    fingerprint: str
    payload_fingerprint: str
    row: dict
    row_digest: str




def prepare_native(game,target,checked=None):
    from scripts.cat.cats import Cat
    if Cat.all_cats.get(target.ID) is not target:raise ValueError('The original cat is unavailable.')
    state=game.clan._ww_journal
    source=native_source(game.clan.name,target.ID,game.clan.age,int(state.extra.get('interaction_sequence',0)))
    return prepare_source(game,source,source['data']['operations'][0],None,checked)


def later_save(row,clan):
    current=journal.calendar_week(clan)
    week=row.get('week')
    return row['moon']>clan.age or (row['moon']==clan.age and week is not None and (current is None or week>current))


def prepare_source(game,source,op,collection,checked=None):
    from scripts.cat.cats import Cat
    if collection is not None or source.get('data',{}).get('origin')!='native_interaction_check':raise ValueError('Transferred repair queues require their matching optional feature.')
    if op.get('clan_moon',game.clan.age)>game.clan.age:raise ValueError('The queued repair belongs to a later moon.')
    target=Cat.all_cats.get(op['cat_id'])
    if target is None:raise ValueError('The original queued cat ID is unavailable.')
    plan,world=checked if checked is not None else repair.stage(game,target)
    before,after,diff=repair.snapshots(plan,world,target)
    state=game.clan._ww_journal;sequence=int(state.extra.get('interaction_sequence',0));health=int(state.extra.get('health_sequence',0))
    data=read(game)
    if any(later_save(r,game.clan) for r in data['records']):raise ValueError('Interaction recovery contains a later save.')
    counter=max(sequence,health,max((r['interaction_sequence'] for r in data['records']),default=0))+1
    # Reopening an unchanged failed attempt must reuse its durable receipt.
    fingerprint=journal.digest(world)
    pending=next((r for r in reversed(data['records']) if r['queue_repair']['source_queue']==source
        and r['queue_repair']['operation_id']==op['id'] and r['queue_repair']['source_fingerprint']==fingerprint
        and r['moon']==game.clan.age and r['interaction_sequence']>max(sequence,health)),None)
    if pending is not None:counter=pending['interaction_sequence']
    direct=source['data'].get('origin')=='native_interaction_check';kind='interaction_repair' if direct else 'legacy_queue_repair'
    row=dict(moon=game.clan.age,observed_moon=game.clan.age,week=journal.calendar_week(game.clan),observed_week=journal.calendar_week(game.clan),interaction_sequence=counter,cats=[target.ID],
        actors={target.ID:journal.actor_snapshot(target)},roles={},types=[kind],category='Interaction repair' if direct else 'Transferred interaction repair',
        text=('Repaired interactions for ' if direct else 'Repaired transferred interactions for ')+str(target.name)+'.\n'+str(plan.added)+' missing directional records; '+str(len(diff))+' native link/record changes.',
        queue_repair=dict(source_queue=deepcopy(source),operation_id=op['id'],before=before,after=after,
            source_fingerprint=fingerprint,result_sha256=journal.digest(after),changes=deepcopy(diff)))
    row['uid']=journal.digest([kind,row]);validate(row)
    result=Review(game.clan,target,game.clan.age,state,sequence,health,collection,plan,fingerprint,journal.digest(repair.payload(plan)),row,journal.digest(row))
    guard(game,result);return result


def guard(game,review):
    from scripts.cat.cats import Cat
    if review.collection is not None:raise ValueError('Transferred repair queues require their matching optional feature.')
    if (game.clan is not review.clan or game.clan.age!=review.moon or review.row.get('week')!=journal.calendar_week(game.clan) or Cat.all_cats.get(review.target.ID) is not review.target
            or review.target.dead or review.target.faded or game.clan._ww_journal is not review.state
            or int(review.state.extra.get('interaction_sequence',0))!=review.sequence
            or int(review.state.extra.get('health_sequence',0))!=review.health_sequence):raise ValueError('The Clan, cat or journal changed. Review the repair again.')
    if review.state.error or review.state.save_error:raise ValueError('The native journal needs review.')
    if (journal.digest(repair.source(game,review.target))!=review.fingerprint
            or journal.digest(repair.payload(review.plan))!=review.payload_fingerprint or journal.digest(review.row)!=review.row_digest):
        raise ValueError('Native records, saved relationships or the reviewed repair changed.')
    validate(review.row);meta=review.row['queue_repair'];source=meta['source_queue']
    if native(review.row):
        if review.collection is not None or source!=native_source(game.clan.name,review.target.ID,game.clan.age,review.sequence):
            raise ValueError('The native interaction request changed.')
        if review.row['uid'] in review.state.records:raise ValueError('This native interaction review is already recorded.')
        return
    raise ValueError('Transferred repair queues require their matching optional feature.')


def apply(game,review):
    with repair.action_lock(game):return _apply(game,review)


def _apply(game,review):
    from scripts.cat.cats import Cat
    from scripts.cat_relations.inheritance import Inheritance
    from scripts.game_structure.game.save_load import safe_save
    from scripts.game_structure.game.switches import Switch,switch_get_value,switch_set_value
    from .relationship_graph import materialize
    with review.state.lock:
        guard(game,review);data=read(game)
        if any(later_save(r,game.clan) for r in data['records']):raise ValueError('Interaction recovery contains a later save.')
        existing=next((r for r in data['records'] if r['uid']==review.row['uid']),None)
        if existing is not None and existing!=review.row:raise ValueError('The kept interaction repair copy differs.')
        if existing is None:
            data['records'].append(deepcopy(review.row));queue.encode(data)
            try:
                from .identity_reservations import keep
                keep(game,referenced(review.row))
                safe_save(path(game),queue.encode(data),check_integrity=True)
            except (OSError,ValueError,RuntimeError) as exc:raise ValueError('The interaction repair copy could not be saved. No gameplay changes were applied.') from exc
            if read(game)!=data:raise ValueError('The interaction repair copy could not be verified.')
        guard(game,review);pairs=materialize(review.plan,Cat.all_cats)
        originals={i:dict(vars(c)) for i,c in Cat.all_cats.items()};cache=Inheritance.all_inheritances
        state=review.state;records=dict(state.records);extra=deepcopy(state.extra);dirty=state.dirty;saved=switch_get_value(Switch.saved_clan)
        try:
            for owner,fields in review.plan.actor_changes.items():
                for field,value in fields.items():setattr(Cat.all_cats[owner],field,deepcopy(value))
            for owner,rows in pairs.items():
                actor=Cat.all_cats[owner];actor.relationships=dict(actor.relationships);actor.relationships.update(rows)
            for owner,rows in review.plan.retained_by_owner.items():Cat.all_cats[owner]._ww_retained_relationships=deepcopy(rows)
            creation_runtime=repair.creation_runtime
            creation_runtime.install_caches(review.plan,Cat.all_cats)
            after=review.row['queue_repair']['after']
            if repair.cat_data(review.target)!=after['cat'] or any(getattr(Cat.all_cats[i],k)!=v for i,fields in after['actors'].items() for k,v in fields.items()):
                raise ValueError('The repaired native links did not round-trip exactly.')
            if any(Cat.all_cats[i].relationships[j].to_dict()!=v for i,rows in after['relationships'].items() for j,v in rows.items()):
                raise ValueError('The repaired native relationships did not round-trip exactly.')
            state.records[review.row['uid']]=deepcopy(review.row);state.extra['interaction_sequence']=review.row['interaction_sequence'];state.dirty=True
            switch_set_value(Switch.saved_clan,False)
        except Exception as exc:
            for owner,values in originals.items():vars(Cat.all_cats[owner]).clear();vars(Cat.all_cats[owner]).update(values)
            Inheritance.all_inheritances=cache
            state.records.clear();state.records.update(records);state.extra.clear();state.extra.update(extra);state.dirty=dirty
            switch_set_value(Switch.saved_clan,saved)
            raise ValueError('Interaction repair was rolled back. '+str(exc)) from exc
    return review.target



def validate_passive(row,clan):
    """Check common receipt integrity without interpreting optional operations."""
    if not isinstance(row,dict) or row.get('types')!=['legacy_queue_repair']:raise ValueError('Unsupported repair history record.')
    meta=row.get('queue_repair');source=meta.get('source_queue') if isinstance(meta,dict) else None
    data=source.get('data') if isinstance(source,dict) else None
    if not isinstance(data,dict) or data.get('clan')!=clan or data.get('origin')=='native_interaction_check':raise ValueError('Transferred repair history identity differs.')
    if (source.get('uid')!=journal.digest(['legacy_queue',data]) or type(source.get('imported_moon')) is not int or source['imported_moon']<0 or not isinstance(source.get('source_sha256'),str) or len(source['source_sha256'])!=64):raise ValueError('Transferred repair source integrity differs.')
    if (type(row.get('moon')) is not int or row['moon']<source['imported_moon'] or row.get('observed_moon')!=row['moon'] or type(row.get('interaction_sequence')) is not int or row['interaction_sequence']<1 or not isinstance(row.get('cats'),list) or len(row['cats'])!=1 or not all(queue.identifier(i) for i in row['cats']) or not isinstance(row.get('text'),str)):
        raise ValueError('Transferred repair history metadata needs review.')
    if ('week' in row or 'observed_week' in row) and (not journal.valid_week(row.get('week')) or row.get('week')!=row.get('observed_week')):raise ValueError('Transferred repair history date needs review.')
    if not isinstance(meta.get('before'),dict) or not isinstance(meta.get('after'),dict) or not isinstance(meta.get('changes'),list):raise ValueError('Transferred repair snapshots need review.')
    if any(not isinstance(change,dict) or not isinstance(change.get('path'),str) or 'before' not in change or 'after' not in change for change in meta['changes']):raise ValueError('Transferred repair changes need review.')
    if not isinstance(row.get('actors',{}),dict) or any(not isinstance(actor,dict) for actor in row.get('actors',{}).values()):raise ValueError('Transferred repair actor history needs review.')
    if meta.get('result_sha256')!=journal.digest(meta['after']) or row.get('uid')!=journal.digest(['legacy_queue_repair',{key:value for key,value in row.items() if key!='uid'}]):raise ValueError('Transferred repair receipt integrity differs.')
    return row
