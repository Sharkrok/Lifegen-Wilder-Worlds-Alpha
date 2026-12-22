"""Pure, reviewed consistency for links and directional living-cat records."""
from copy import deepcopy
from dataclasses import dataclass
import math

STATS=('romance','like','respect','comfort','trust')
LINKS=('mentor','apprentice','mate','former_mentor','former_apprentices')

@dataclass
class InteractionPlan:
    actors: dict
    relationships: dict
    added: int
    repaired: int


def unique(values):return list(dict.fromkeys(values))


def plan(actors,target,records,missing_owners,valid_mentor):
    if target not in actors or not actors[target]['alive']:raise ValueError('Interaction repair requires a projected living cat.')
    desired={i:{k:deepcopy(a[k]) for k in LINKS} for i,a in actors.items()}
    actor=actors[target];living=[i for i,a in actors.items() if a['alive']]
    def remove_mentor(student):
        old=desired[student]['mentor'];desired[student]['mentor']=None
        if old in actors:
            desired[old]['apprentice']=[v for v in desired[old]['apprentice'] if v!=student]
            if actors[student]['moons']>6:
                desired[student]['former_mentor']=unique([*desired[student]['former_mentor'],old])
                desired[old]['former_apprentices']=unique([*desired[old]['former_apprentices'],student])
    mentor=desired[target]['mentor']
    if mentor is not None and (mentor not in actors or not actors[mentor]['alive'] or not valid_mentor(target,mentor)):
        remove_mentor(target)
    mentor=desired[target]['mentor']
    for owner in actors:
        if owner!=mentor:desired[owner]['apprentice']=[v for v in desired[owner]['apprentice'] if v!=target]
    if mentor is not None:desired[mentor]['apprentice']=unique([*desired[mentor]['apprentice'],target])
    desired[target]['apprentice']=[i for i in unique(desired[target]['apprentice']) if i in actors and
        actors[i]['alive'] and desired[i]['mentor']==target and valid_mentor(i,target)]
    for student in living:
        if student==target or desired[student]['mentor']!=target:continue
        if valid_mentor(student,target):desired[target]['apprentice']=unique([*desired[target]['apprentice'],student])
        else:remove_mentor(student)
    desired[target]['mate']=[i for i in unique(desired[target]['mate']) if i in actors and i!=target and target in desired[i]['mate']]
    for owner in living:
        if owner!=target and target in desired[owner]['mate'] and owner not in desired[target]['mate']:
            desired[owner]['mate']=[i for i in desired[owner]['mate'] if i!=target]
    changes={i:{k:v for k,v in row.items() if v!=actors[i][k]} for i,row in desired.items()}
    changes={i:row for i,row in changes.items() if row}
    result={target:{}};added=0;repaired=0
    def relation(owner,other):
        nonlocal added,repaired
        old=records.get(owner,{}).get(other)
        row=deepcopy(old) if old is not None else dict(log=[],no_longer_neutral=[])
        if 'platonic_like' in row:raise ValueError('Legacy relationship metrics require native import review.')
        if not isinstance(row.get('log',[]),list) or not isinstance(row.get('no_longer_neutral',[]),list):
            raise ValueError('Relationship history is malformed; no repair was applied.')
        for field in STATS:
            value=row.get(field)
            if value is None:value=0
            if type(value) not in (int,float) or not math.isfinite(value) or not (0 if field=='romance' else -100)<=value<=100:
                raise ValueError('A relationship score is invalid; no repair was applied.')
            row[field]=value
        a=set(actors[owner]['parents']);b=set(actors[other]['parents'])
        row.update(cat_from_id=owner,cat_to_id=other,mates=other in desired[owner]['mate'] and owner in desired[other]['mate'],
            family=bool(row.get('family')) or other in a or owner in b or bool(a&b))
        row.setdefault('log',[]);row.setdefault('no_longer_neutral',[])
        if old is None:added+=1
        elif row!=old:repaired+=1
        return row
    for other in records.get(target,{}):
        if other in actors and other!=target and other not in living:result[target][other]=relation(target,other)
    for owner in living:
        peers=[i for i in living if i!=owner] if owner==target or owner in missing_owners else [target]
        for other in peers:
            if other!=owner:result.setdefault(owner,{})[other]=relation(owner,other)
    # Missing-owner repair also needs its reverse edges even when the peer's
    # file already exists. Keep every pre-existing directional value.
    for owner,peers in list(result.items()):
        for other in list(peers):
            if actors.get(owner,{}).get('alive') and actors.get(other,{}).get('alive') and owner not in result.get(other,{}):
                result.setdefault(other,{})[owner]=relation(other,owner)
    return InteractionPlan(changes,result,added,repaired)
