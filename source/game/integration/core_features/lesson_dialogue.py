"""Reviewed lesson selection with saved voices and recorded context."""
from copy import deepcopy
from hashlib import sha256
import json

KEY = 'ww_writing_dialogue'

PROFILES = frozenset({'clipped', 'rambling', 'wry', 'ceremonial', 'gentle',
    'guarded', 'boisterous', 'scholarly', 'hesitant', 'blunt_affectionate',
    'storyteller', 'restless'})

def candidates():
    from dialogue.writing_parent_lessons import CANDIDATES as family
    from dialogue.writing_mentor_lessons import CANDIDATES as mentor
    from dialogue.writing_mentor_peers import CANDIDATES as peers
    from dialogue.writing_family_names import CANDIDATES as names
    from dialogue.writing_repair import CANDIDATES as repair
    from dialogue.writing_siblings import CANDIDATES as siblings
    from dialogue.writing_activities import CANDIDATES as activities
    from dialogue.writing_confidence import CANDIDATES as confidence
    from dialogue.writing_visits import CANDIDATES as visits
    return dict(family, **mentor, **peers, **names, **repair, **siblings, **activities, **confidence, **visits)

def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
        separators=(',', ':')).encode('utf-8')).hexdigest()

def voice(cat):

    from dialogue.voices import voice as traits
    tags = traits(cat.personality.trait)
    trait = str(cat.personality.trait).lower()
    if tags & {'shy', 'insecure'}: return 'hesitant'
    if tags & {'gentle', 'compassionate'}: return 'gentle'
    if trait in {'methodical', 'thoughtful', 'know-it-all', 'obsessive'}: return 'scholarly'
    if trait in {'responsible', 'righteous', 'disciplined', 'justified', 'faithful'}: return 'ceremonial'
    if tags & {'reserved', 'dark_minded'}: return 'guarded'
    if tags & {'clever'}: return 'wry'
    if trait in {'impulsive', 'spontaneous', 'energetic', 'rebellious'}: return 'restless'
    if tags & {'playful', 'bold'}: return 'boisterous'
    if tags & {'sociable'}: return 'rambling'
    if tags & {'eccentric', 'wise'}: return 'storyteller'
    if trait in {'grumpy', 'strict', 'confident', 'honest', 'sincere'}: return 'blunt_affectionate'
    return 'clipped'

def compatible(candidate,profiles):
    return (profiles[candidate['speaker']] in candidate['styles']
        and all(profiles[role] in styles for role,styles in candidate.get('other_styles',{}).items()))

def rendered(candidate, names):
    bindings = dict(names)
    bindings.update({key: names[value] for key, value in candidate.get('roles', {}).items()})
    text = candidate['text'].format(**bindings)
    if candidate.get('spoken'): text = names[candidate['speaker']] + ': ' + text
    if candidate.get('stage') == 'departure': text = 'Before the patrol, ' + text
    return text

def select(game, state, receipt, actor, target, options):

    from dialogue.writing_parent_lessons import HISTORICAL_TEXTS, REVISION
    CANDIDATES=candidates()
    with state.lock:
        old = state.extra.get(KEY, {'schema': 1, 'voices': {}, 'episodes': {}})
        if (not isinstance(old, dict) or type(old.get('schema')) is not int
                or old['schema'] != 1 or not isinstance(old.get('voices'), dict)
                or not isinstance(old.get('episodes'), dict)): return None
        if any(not isinstance(k, str) or not isinstance(v, str) or v not in PROFILES
               for k, v in old['voices'].items()): return None
        if not options or any(i not in CANDIDATES for i in options): return None
        uid = digest([str(game.clan.name), receipt])
        existing = old['episodes'].get(uid)
        if existing is not None:
            if (not isinstance(existing, dict) or existing.get('receipt') != receipt
                    or existing.get('actor') != str(actor.ID) or existing.get('target') != str(target.ID)
                    or existing.get('candidate') not in options
                    or not isinstance(existing.get('text'), str)
                    or not isinstance(existing.get('names'), dict)
                    or set(existing['names']) != {'actor', 'target'}
                    or not all(isinstance(v, str) for v in existing['names'].values())): return None
            identifier = existing['candidate']; names = existing['names']
            if existing.get('revision') is None:


                historic = HISTORICAL_TEXTS.get(identifier)
                if historic is None: return None
                expected = historic['text'].format(**names)
                if historic['spoken']: expected = names['actor'] + ': ' + expected
            elif existing['revision'] == REVISION:
                candidate = CANDIDATES[identifier]; expected = rendered(candidate, names)
                speaker = actor if candidate['speaker'] == 'actor' else target
                if (existing.get('speaker') != str(speaker.ID)
                        or old['voices'].get(str(speaker.ID)) not in candidate['styles']
                        or existing.get('voice') != old['voices'].get(str(speaker.ID))): return None
                profiles={role:old['voices'].get(str(cat.ID)) for role,cat in (('actor',actor),('target',target))}
                if not compatible(candidate,profiles):return None
            else: return None
            if existing['text'] != expected:
                # A saved scene can predate a wording change. Match its exact former
                # line with the original names, after checking the speaker and voice.
                if existing.get('revision') != REVISION or 'previous_text' not in candidate:
                    return None
                previous = dict(candidate, text=candidate['previous_text'])
                if existing['text'] != rendered(previous, names):
                    return None
            if (not isinstance(existing.get('knowledge'), dict)
                    or set(existing['knowledge']) != {str(actor.ID), str(target.ID)}
                    or any(not isinstance(v, dict) or v.get('source') != 'direct_participation'
                           for v in existing['knowledge'].values())): return None
            return deepcopy(existing)
        data = deepcopy(old)


        profiles = {role: data['voices'].setdefault(str(cat.ID), voice(cat)) if cat.moons>=6 else None
                    for role, cat in (('actor', actor), ('target', target))}
        eligible = [i for i in options if compatible(CANDIDATES[i],profiles)]
        from .lesson_support import clock
        stamp = list(clock(game))
        if receipt.get('kind') in ('social_action','confidence_scene','camp_activity','visit_scene','repair_scene','sibling_scene','parent_lesson','mentor_lesson','mentor_peer','family_names'):



            now = stamp[1] if stamp[0] == 'week' else stamp[1] * 4
            recent = set()
            for row in data['episodes'].values():
                if not isinstance(row,dict) or row.get('actor')!=str(actor.ID) or row.get('target')!=str(target.ID):continue
                source = row.get('receipt',{})
                if (not isinstance(source,dict) or not isinstance(row.get('candidate'),str)
                        or not isinstance(source.get('uid'),str)):continue
                record = state.records.get(source.get('uid'))
                if not isinstance(record,dict):continue
                if source.get('kind')=='social_action':
                    if record.get('interaction_sequence')!=source.get('sequence'):continue
                elif source.get('kind')=='confidence_scene':
                    evidence=record.get('confidence',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='camp_activity':
                    evidence=record.get('camp_activity',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='visit_scene':
                    evidence=record.get('visit',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='repair_scene':
                    evidence=record.get('repair',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='sibling_scene':
                    evidence=record.get('sibling',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='parent_lesson':
                    evidence=record.get('parent_lesson',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='mentor_lesson':
                    evidence=record.get('mentor_lesson',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='mentor_peer':
                    evidence=record.get('mentor_peer',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                elif source.get('kind')=='family_names':
                    evidence=record.get('family_names',{})
                    if not isinstance(evidence,dict) or evidence.get('event')!=source['uid']:continue
                else:continue
                knowledge = row.get('knowledge',{})
                if not isinstance(knowledge,dict) or not isinstance(knowledge.get(str(actor.ID)),dict):continue
                learned = knowledge[str(actor.ID)].get('learned_at')
                if (not isinstance(learned,list) or len(learned)!=2 or learned[0] not in ('week','moon')
                        or type(learned[1]) is not int):continue
                then = learned[1] if learned[0]=='week' else learned[1]*4
                if 0 <= now-then < 8:recent.add(row.get('candidate'))
            eligible = [i for i in eligible if i not in recent]
        if not eligible: return None
        previous = [row['candidate'] for row in data['episodes'].values()
                    if isinstance(row, dict) and row.get('actor') == str(actor.ID)
                    and row.get('target') == str(target.ID) and row.get('candidate') in eligible]
        avoid = previous[-(len(eligible)-1):] if len(eligible) > 1 else []
        choices = [i for i in eligible if i not in avoid] or eligible
        identifier = choices[int(uid[:16], 16) % len(choices)]; candidate = CANDIDATES[identifier]
        names = {'actor': str(actor.name), 'target': str(target.name)}
        speaker = actor if candidate['speaker'] == 'actor' else target
        row = dict(receipt=deepcopy(receipt), candidate=identifier, text=rendered(candidate, names),
                   actor=str(actor.ID), target=str(target.ID), speaker=str(speaker.ID),
                   voice=profiles[candidate['speaker']], revision=REVISION, names=names,
                   knowledge={str(cat.ID): dict(source='direct_participation', learned_at=stamp)
                              for cat in (actor, target)})
        data['episodes'][uid] = row; state.extra[KEY] = data; state.dirty = True
        return deepcopy(row)


def available(game,one,two):
    from .lesson_support import available as current
    return current(game,one,two)


def route(name):
    return [key for key, row in candidates().items() if row['route'] == name]

def assessment_text(game, apprentice, mentor, attempt):
    state = available(game,mentor,apprentice)
    if state is None or str(apprentice.mentor) != str(mentor.ID): return None
    attempts = (apprentice.history.beginning or {}).get('brook_warrior_assessment',{}).get('attempts',[])
    if (not attempts or attempts[-1] is not attempt or attempt.get('mentor') != str(mentor.ID)
            or attempt.get('moon') != game.clan.age or type(attempt.get('passed')) is not bool): return None
    from .lesson_support import clock
    stamp = clock(game)
    if stamp[0] == 'week' and attempt.get('week_tick') != stamp[1]: return None
    options = route('assessment_passed' if attempt['passed'] else 'assessment_failed')
    from .mentor_contexts import assessment_delay_eligible
    if assessment_delay_eligible(game,apprentice,attempt):options+=route('assessment_delay_response')
    relationships = [a.relationships.get(str(b.ID)) for a,b in ((mentor,apprentice),(apprentice,mentor))]
    if not all(r is not None and r.like >= 30 and r.trust >= 30 for r in relationships):
        options = [i for i in options if i != 'WW_B013_WARRIOR_ASSESSMENT_09']
    receipt = dict(kind='warrior_assessment',apprentice=str(apprentice.ID),mentor=str(mentor.ID),index=len(attempts)-1,source=deepcopy(attempt))
    chosen = select(game,state,receipt,mentor,apprentice,options)
    return chosen['text'] if chosen else None
