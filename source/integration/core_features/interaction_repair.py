"""Current-life interaction repairs projected through native links and caches."""
from contextlib import contextmanager
from copy import copy,deepcopy
from types import SimpleNamespace
import hashlib,json,math
from . import relationship_graph as revival_links,native_projection as creation_runtime,journal
revival_preview=creation_runtime

STATS=('romance','like','respect','comfort','trust')
LINKS=('mentor','apprentice','mate','former_mentor','former_apprentices')
REL_FIELDS={'cat_from_id','cat_to_id','mates','family',*STATS,'log','no_longer_neutral'}
from integration.quarter_moon.social import KEY as WEEKLY_KEY,validate as validate_weekly_progress
REL_ALLOWED=REL_FIELDS|{WEEKLY_KEY}


def canonical(value):return json.loads(json.dumps(value,ensure_ascii=False,allow_nan=False))


def cat_data(cat):
    # Native get_save_dict otherwise initializes missing pronouns through RNG.
    view=copy(cat);view._pronouns=deepcopy(getattr(cat,'_pronouns',None))
    if view._pronouns is None:view._pronouns={}
    raw=view.get_save_dict();raw['pronouns']=deepcopy(getattr(cat,'_pronouns',None))
    return canonical(raw)


def relation(row,owner,other):
    if not isinstance(row,dict) or not REL_FIELDS<=set(row)<=REL_ALLOWED or row['cat_from_id']!=owner or row['cat_to_id']!=other:
        raise ValueError('Relationship identity or native fields need review.')
    if any(type(row[k]) is not bool for k in ('mates','family')) or any(not isinstance(row[k],list) for k in ('log','no_longer_neutral')):
        raise ValueError('Relationship flags or history need review.')
    for field in STATS:
        value=row[field]
        if type(value) not in (int,float) or not math.isfinite(value) or not (0 if field=='romance' else -100)<=value<=100:
            raise ValueError('A native relationship score needs review.')
    if WEEKLY_KEY in row:
        actor=SimpleNamespace(cat_from=SimpleNamespace(ID=owner),cat_to=SimpleNamespace(ID=other),
                              **{field:row[field] for field in STATS})
        validate_weekly_progress(actor,row[WEEKLY_KEY])
        if any(field not in set(STATS)-{'romance'} for field in row['no_longer_neutral']):
            raise ValueError('Weekly relationship tier history needs review.')
    return row


def saved_relation(row,owner,other):
    if set(row)-REL_ALLOWED:raise ValueError('Saved legacy relationship metrics need native import review.')
    result=dict(cat_from_id=owner,cat_to_id=other,mates=bool(row.get('mates')),family=bool(row.get('family')),
        log=deepcopy(row.get('log',[])),no_longer_neutral=deepcopy(row.get('no_longer_neutral',[])))
    result.update({k:row.get(k,0) for k in STATS})
    if WEEKLY_KEY in row:result[WEEKLY_KEY]=deepcopy(row[WEEKLY_KEY])
    return relation(result,owner,other)


def files(game):
    from scripts.cat.cats import Cat
    folder=(journal.journal_path(game).parent/'relationships').resolve();result={}
    for identifier,cat in Cat.all_cats.items():
        if cat.dead or cat.faded:continue
        source=(folder/(identifier+'_relations.json')).resolve()
        if not source.is_relative_to(folder):raise ValueError('A relationship save path needs review.')
        try:
            if not source.exists():result[identifier]=dict(exists=False,sha256=None);continue
            raw=source.read_bytes();rows=json.loads(raw.decode('utf-8-sig'))
            if not isinstance(rows,list):raise ValueError('Relationship file is not a list.')
            seen=set();unloaded={}
            for row in rows:
                if (not isinstance(row,dict) or not isinstance(row.get('cat_to_id'),str)
                        or row['cat_to_id'] in seen):
                    raise ValueError('Ambiguous, duplicate or legacy relationship rows need native import review.')
                seen.add(row['cat_to_id'])
                if row['cat_to_id'] not in cat.relationships:unloaded[row['cat_to_id']]=deepcopy(row)
                if row['cat_to_id'] not in Cat.all_cats:continue
                if set(row)-REL_ALLOWED:raise ValueError('Legacy saved relationship fields need native import review.')
                if not isinstance(row.get('log',[]),list) or not isinstance(row.get('no_longer_neutral',[]),list):raise ValueError('Malformed saved relationship history.')
                for field in STATS:
                    value=row.get(field,0)
                    if type(value) not in (int,float) or not math.isfinite(value) or not (0 if field=='romance' else -100)<=value<=100:
                        raise ValueError('Invalid saved relationship score.')
            for row in rows:
                if row['cat_to_id'] in Cat.all_cats and WEEKLY_KEY in row:saved_relation(row,identifier,row['cat_to_id'])
            result[identifier]=dict(exists=True,sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows),unloaded=unloaded)
        except (OSError,ValueError,UnicodeError) as exc:raise ValueError('Saved relationship files need review. They were left unchanged.') from exc
    return result


def source(game,target=None):
    from scripts.cat.cats import Cat
    from scripts.cat_relations.inheritance import Inheritance
    saved=files(game);missing={i for i,info in saved.items() if not info['exists']}
    relationships={}
    for i,c in Cat.all_cats.items():
        peers=None if target is None or i==target.ID or i in missing else {target.ID,*missing}
        relationships[i]={j:r.to_dict() for j,r in c.relationships.items() if peers is None or j in peers}
    return canonical(dict(moon=game.clan.age,weekly_clock=deepcopy(getattr(game.clan,'_ww_weekly_clock',None)),clan=game.clan.name,roster=game.clan.clan_cats,
        cats={i:cat_data(c) for i,c in Cat.all_cats.items()},histories={i:c.history.make_dict() for i,c in Cat.all_cats.items()},
        conditions={i:{k:getattr(c,k) for k in ('illnesses','injuries','permanent_condition')} for i,c in Cat.all_cats.items()},
        relationships=relationships,
        retained={i:getattr(c,'_ww_retained_relationships',[]) for i,c in Cat.all_cats.items()},files=saved,
        offices=revival_preview.offices(game),groups={i:str(v) for i,v in game.used_group_IDs.items()},
        family=creation_runtime.cache_data(Inheritance.all_inheritances)))


@contextmanager
def action_lock(game):
    from integration.quarter_moon.acute_boundary import world_lock
    lock=world_lock(game)
    if not lock.acquire(blocking=False):
        raise ValueError('Wait for the current turn to finish before reviewing or applying relationship fixes.')
    try:
        if any(getattr(game,key,False) for key in ('_ww_acute_boundary_failed','_ww_weekly_turn_failed','_ww_weekly_migration_failed')):
            raise ValueError('Reload the Clan before reviewing or applying relationship fixes.')
        yield
    finally:lock.release()


def stage(game,target):
    with action_lock(game):return _stage(game,target)


def _stage(game,target):
    from scripts.cat.cats import Cat
    if Cat.all_cats.get(target.ID) is not target or target.dead or target.faded:
        raise ValueError('Interaction repair requires the original living cat.')
    before=source(game,target);offices=revival_preview.offices(game)
    lifecycle=SimpleNamespace(cat=creation_runtime.clone_actor(target),offices_before=offices,offices_after=deepcopy(offices))
    overrides={};retained={}
    for owner,info in before['files'].items():
        rows=deepcopy(before['retained'].get(owner,[]));indexed={r['cat_to_id']:r for r in rows}
        for other,row in info.get('unloaded',{}).items():
            if other in indexed and indexed[other]!=row:raise ValueError('Loaded and saved retained relationships disagree. Their data was preserved.')
            if other not in indexed:rows.append(deepcopy(row));indexed[other]=row
        retained[owner]=rows
        for row in rows:
            other=row['cat_to_id']
            if other in Cat.all_cats and not Cat.all_cats[other].dead and not Cat.all_cats[other].faded and other not in Cat.all_cats[owner].relationships:
                overrides.setdefault(owner,{})[other]=saved_relation(row,owner,other)
    plan=revival_links.stage(game,target,lifecycle=lifecycle,living_only=True,record_overrides=overrides)
    pairs={}
    for owner,rows in plan.relationships.items():
        for other,row in rows.items():
            relation(row,owner,other)
            if before['relationships'].get(owner,{}).get(other)!=row:pairs.setdefault(owner,{})[other]=deepcopy(row)
    # Install both native directional objects when either edge changes, so
    # opposite_relationship never points at an obsolete object.
    for owner,rows in list(pairs.items()):
        for other in list(rows):
            reverse=plan.relationships.get(other,{}).get(owner)
            if reverse is None:raise ValueError('The reviewed living repair is not reciprocal.')
            pairs.setdefault(other,{})[owner]=deepcopy(reverse)
    plan.relationships=pairs
    plan.retained_by_owner={}
    for owner,rows in retained.items():
        # Native save retains opaque/unloaded rows that this operation does not
        # materialize. Promotion to a native edge keeps saved values above.
        after=[r for r in rows if r['cat_to_id'] not in pairs.get(owner,{})]
        if after!=before['retained'].get(owner,[]):plan.retained_by_owner[owner]=after
    plan.retained_unresolved=deepcopy(plan.retained_by_owner.get(target.ID,before['retained'].get(target.ID,[])))
    plan.added=sum(before['relationships'].get(i,{}).get(j) is None for i,rows in pairs.items() for j in rows)
    plan.repaired=sum(before['relationships'].get(i,{}).get(j) is not None and before['relationships'][i][j]!=r for i,rows in pairs.items() for j,r in rows.items())
    if before!=source(game,target):raise ValueError('Native state changed during interaction repair review.')
    return plan,before


def payload(plan):
    return canonical(dict(cat=cat_data(plan.cat),actors=plan.actor_changes,relationships=plan.relationships,
        family=creation_runtime.cache_data(plan.inheritances),retained=plan.retained_unresolved,retained_by_owner=plan.retained_by_owner))


def snapshots(plan,before,target):
    old=dict(cat=before['cats'][target.ID],history=before['histories'][target.ID],conditions=before['conditions'][target.ID],
        actors={i:{k:before['cats'][i]['current_apprentice' if k=='apprentice' else k] for k in fields} for i,fields in plan.actor_changes.items()},
        relationships={i:{j:before['relationships'].get(i,{}).get(j) for j in rows} for i,rows in plan.relationships.items()},
        files=before['files'],retained={i:before['retained'].get(i,[]) for i in plan.retained_by_owner})
    new=deepcopy(old);new.update(cat=cat_data(plan.cat),actors=deepcopy(plan.actor_changes),relationships=deepcopy(plan.relationships),retained=deepcopy(plan.retained_by_owner))
    from .record_paths import difference
    changes=[c for i,fields in new['actors'].items() for c in difference(old['actors'][i],fields,('actors',i))]
    changes.extend(c for i,rows in new['relationships'].items() for c in difference(old['relationships'][i],rows,('relationships',i)))
    changes.extend(difference(old['retained'],new['retained'],('retained',)))
    return canonical(old),canonical(new),changes
