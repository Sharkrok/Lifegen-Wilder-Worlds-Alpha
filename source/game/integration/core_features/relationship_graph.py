"""Stage revived links, neutral missing records and native family caches off-line."""
from contextlib import contextmanager
from copy import copy,deepcopy
from dataclasses import dataclass
import hashlib,json
from pathlib import Path
from . import relationship_consistency as repair,native_projection as projection


def evidence(cat):
    return dict(alive=not cat.dead and not cat.faded,group=cat.status.group_ID,moons=cat.moons,
        parents=[str(v) for v in (cat.parent1,cat.parent2,*cat.adoptive_parents) if v is not None and v!=''],
        mentor=cat.mentor,apprentice=list(cat.apprentice),mate=list(cat.mate),
        former_mentor=list(cat.former_mentor),former_apprentices=list(cat.former_apprentices))


def inputs(game,original,lifecycle):
    from scripts.cat.cats import Cat
    from scripts.housekeeping.datadir import get_save_dir
    root=Path(get_save_dir()).resolve();folder=(root/game.clan.name/'relationships').resolve()
    if not folder.is_relative_to(root):raise ValueError('The relationship save folder is invalid.')
    records={}
    missing=set();sources={};retained=deepcopy(getattr(original,'_ww_retained_relationships',[]))
    if (not isinstance(retained,list) or any(not isinstance(row,dict) or not isinstance(row.get('cat_to_id'),str) for row in retained)
            or len({row['cat_to_id'] for row in retained})!=len(retained)):
        raise ValueError('Retained relationship records need review before link repair.')
    for i,cat in Cat.all_cats.items():
        if cat.dead and i!=original.ID:continue
        path=(folder/(i+'_relations.json')).resolve()
        if not path.is_relative_to(folder):raise ValueError('A relationship record path is invalid.')
        exists=path.exists();sources[i]=dict(exists=exists)
        if not exists:missing.add(i)
        if i!=original.ID or not exists or cat.relationships:continue
        try:
            raw=path.read_bytes();rows=json.loads(raw.decode('utf-8'))
            if not isinstance(rows,list) or not all(isinstance(r,dict) and isinstance(r.get('cat_to_id'),str) for r in rows):
                raise ValueError('Malformed saved relationships.')
            seen=set();saved={}
            for row in rows:
                other=row['cat_to_id']
                if other in seen:raise ValueError('Duplicate saved relationships require review.')
                seen.add(other)
                if other not in Cat.all_cats or other==i:
                    previous=next((saved for saved in retained if saved['cat_to_id']==other),None)
                    if previous is not None and previous!=row:raise ValueError('Loaded and saved retained records disagree.')
                    if previous is None:retained.append(deepcopy(row))
                else:saved[other]=deepcopy(row)
            records[i]=saved;sources[i]['sha256']=hashlib.sha256(raw).hexdigest()
        except (OSError,ValueError,UnicodeError) as exc:
            raise ValueError('Saved revival relationships could not be read. Their file was left unchanged.') from exc
    living={i for i,c in Cat.all_cats.items() if not c.dead and not c.faded}|{original.ID}
    for i,cat in Cat.all_cats.items():
        if i in records:continue
        if i==original.ID:peers=set(cat.relationships)
        elif i in living:peers=living if i in missing else {original.ID,*missing}
        else:continue
        records[i]={j:deepcopy(r.to_dict()) for j,r in cat.relationships.items() if j in peers}
    actors=dict(Cat.all_cats);actors[original.ID]=lifecycle.cat
    state={i:evidence(c) for i,c in actors.items()}
    def valid(student,teacher):
        a,b=actors[student],actors[teacher]
        return (student!=teacher and not a.dead and not b.dead and not a.faded and not b.faded
            and not a.status.is_outsider and not a.status.is_shunned() and a.is_valid_mentor(b))
    return repair.plan(state,original.ID,records,missing,valid),sources,retained


@contextmanager
def graph(lifecycle):
    from scripts.cat.cats import Cat
    from scripts.cat_relations.inheritance import Inheritance
    with projection.isolated_generation([],0):
        old=Inheritance.all_inheritances
        clones={i:copy(c) for i,c in Cat.all_cats.items()};clones[lifecycle.cat.ID]=copy(lifecycle.cat)
        memo={id(c):clones[i] for i,c in Cat.all_cats.items()}
        try:
            cached={}
            for i,value in old.items():
                clone=copy(value);clone.cat=clones.get(i,copy(value.cat))
                for k,v in vars(value).items():
                    if k!='cat':setattr(clone,k,deepcopy(v,memo))
                cached[i]=clone
            Inheritance.all_inheritances=cached
            for i,cat in clones.items():
                cat.relationships=dict(Cat.all_cats[i].relationships);cat.inheritance=cached.get(i)
                cat.name=copy(cat.name);cat.name.cat=cat
            Cat.all_cats=clones;Cat.all_cats_list=[clones[c.ID] for c in Cat.all_cats_list]
            Cat.ordered_cat_list=[clones[c.ID] for c in Cat.ordered_cat_list]
            Cat.outside_cats={i:clones.get(i,copy(c)) for i,c in Cat.outside_cats.items()}
            yield clones
        finally:Inheritance.all_inheritances=old


@dataclass
class RelationshipLinks:
    lifecycle: object
    actor_changes: dict
    relationships: dict
    added: int
    repaired: int
    sources: dict
    retained_unresolved: list
    inheritances: dict
    cat: object


def refresh_family(actors):
    """Rebuild existing actors as native loading does, without newborn updates."""
    from scripts.cat_relations.inheritance import Inheritance
    # Preserve caches for unavailable faded actors; current actors receive fresh
    # constructors. The surrounding graph context restores the live cache map.
    Inheritance.all_inheritances={i:c for i,c in Inheritance.all_inheritances.items() if i not in actors}
    current=list(actors.values())
    for cat in current:cat.inheritance=None
    for cat in current:cat.inheritance=Inheritance(cat)


def stage(game,original,*,lifecycle,living_only=False,record_overrides=None):
    from scripts.cat_relations.relationship import Relationship
    from scripts.cat_relations.inheritance import Inheritance
    plan,sources,retained=inputs(game,original,lifecycle)
    if living_only:
        from scripts.cat.cats import Cat
        living={i for i,c in Cat.all_cats.items() if not c.dead and not c.faded}
        plan.relationships={i:{j:r for j,r in rows.items() if j in living} for i,rows in plan.relationships.items() if i in living}
    for owner,rows in (record_overrides or {}).items():
        for other,saved in rows.items():
            row=plan.relationships.get(owner,{}).get(other)
            if row is not None:
                for field in (*repair.STATS,'log','no_longer_neutral'):row[field]=deepcopy(saved[field])
                from integration.quarter_moon.social import KEY as weekly_key
                if weekly_key in saved:row[weekly_key]=deepcopy(saved[weekly_key])
                else:row.pop(weekly_key,None)
    # A living review without mate changes does not change family ties.
    # Mentor and apprentice links are not part of native inheritance. Rebuilding every cat's inheritance graph here is unnecessary
    # and blocks the profile for large saves. Native materialization still
    # validates every changed relationship at commit time.
    if living_only and not any('mate' in changes for changes in plan.actors.values()):
        from .interaction_repair import relation as validate_relation
        for owner, rows in plan.relationships.items():
            for other, row in rows.items():
                validate_relation(row, owner, other)
        for field, value in plan.actors.get(original.ID, {}).items():
            setattr(lifecycle.cat, field, deepcopy(value))
        return RelationshipLinks(lifecycle, plan.actors, plan.relationships, plan.added,
            plan.repaired, sources, retained, {}, lifecycle.cat)
    with graph(lifecycle) as actors:
        for i,changes in plan.actors.items():
            for field,value in changes.items():setattr(actors[i],field,deepcopy(value))
        made={}
        for owner,rows in plan.relationships.items():
            made[owner]={}
            for other,row in rows.items():
                previous=actors[owner].relationships.get(other)
                relation=copy(previous) if previous is not None else Relationship(actors[owner],actors[other])
                relation._ww_weekly_social=deepcopy(getattr(relation,'_ww_weekly_social',None))
                relation.cat_from=actors[owner];relation.cat_to=actors[other]
                relation.mate=row['mates'];relation.family=row['family']
                # Native setters append tier metadata and can adjust neutral
                # scores. Load the reviewed values before restoring that metadata.
                relation.no_longer_neutral=[]
                for field in repair.STATS:setattr(relation,field,row[field])
                relation.log=deepcopy(row['log']);relation.no_longer_neutral=deepcopy(row['no_longer_neutral'])
                from integration.quarter_moon.social import restore as restore_weekly_social
                restore_weekly_social(relation,row)
                if relation.to_dict()!=row:raise ValueError('A relationship did not round-trip with the native schema. Its source was preserved.')
                made[owner][other]=relation;actors[owner].relationships[other]=relation
        for owner,rows in made.items():
            for other,relation in rows.items():
                relation.opposite_relationship=made.get(other,{}).get(owner)
                if not actors[owner].dead and not actors[other].dead and relation.opposite_relationship is None:
                    raise ValueError('A living relationship repair is not reciprocal.')
        target=actors[original.ID];refresh_family(actors)
        return RelationshipLinks(lifecycle,plan.actors,plan.relationships,plan.added,plan.repaired,sources,retained,
            dict(Inheritance.all_inheritances),target)


def materialize(plan, registry):
    from scripts.cat_relations.relationship import Relationship
    result = {}
    for owner, targets in plan.relationships.items():
        result[owner] = {}
        for other, row in targets.items():
            relation = Relationship(registry[owner], registry[other], mates=row['mates'], family=row['family'], **{field: row[field] for field in ('romance', 'like', 'respect', 'comfort', 'trust')}, log=deepcopy(row['log']))
            relation.no_longer_neutral = deepcopy(row['no_longer_neutral'])
            from integration.quarter_moon.social import restore as restore_weekly_social
            restore_weekly_social(relation,row)
            if relation.to_dict() != row:
                raise ValueError('A reviewed relationship could not be installed exactly.')
            result[owner][other] = relation
    for owner, targets in result.items():
        for other, relation in targets.items():
            relation.opposite_relationship = result.get(other, {}).get(owner)
    return result
