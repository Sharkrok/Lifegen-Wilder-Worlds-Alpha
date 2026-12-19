ROUTINE_GATHERING_KINDS = ('Gathering', 'Gathering report', 'Gathering attendance', 'Gathering interaction')

def routine_gathering(kind, details):
    if details.get('major_life_event'):
        return False
    if kind in ROUTINE_GATHERING_KINDS:
        return True
    if kind != 'Gathering leadership exchange':
        return False
    if details.get('major_life_event') is False:
        return True
    group, report = (details.get('clan_group'), details.get('gathering_report'))
    changes = details.get('relationship_changes')
    if not isinstance(group, str) or not group or (not isinstance(report, str)) or (not report) or (not isinstance(changes, list)) or (not changes):
        return False
    counts = set()
    for row in changes:
        if not isinstance(row, dict) or row.get('group') != group or type(row.get('count')) is not int:
            return False
        counts.add(row['count'])
    return len(counts) == 1 and counts <= {1, 3, 5}

def brook_record_life(cats, moon, clan, kind, text, details=None, key=None, *, recipients=None, observers=None):
    import copy
    unique = {str(c.ID): c for c in cats if c is not None}
    details = details or {}
    if 'tick' in str(kind).lower() and 'duty' in str(kind).lower():
        return
    if kind in ROUTINE_GATHERING_KINDS and (not details.get('major_life_event')):
        return
    routine = routine_gathering(kind, details)
    additions = []
    if details.get('kinship'):
        additions.append('Family connection: ' + str(details['kinship']) + '.')
    if 'bond_sessions' in details or 'session' in details:
        additions.append('Deliberate bonding sessions: ' + str(details.get('bond_sessions', details.get('session'))) + '.')
    if 'target_opinion' in details:
        additions.append('Younger/approached relative feelings: ' + ', '.join((k + ' ' + str(v) for k, v in details['target_opinion'].items())) + '.')
    if 'required_opinion' in details:
        additions.append('Required bond: 3 sessions; liking 70, trust 70, comfort 60.')
    if details.get('cultivation_required'):
        additions.append('The older-relative route required deliberate cultivation and a high bond before agreement.')
    if 'attempt' in details:
        additions.append('Persuasion attempt ' + str(details['attempt']) + '.')
    if 'actual_change' in details:
        additions.append('Feelings toward the responsible leader changed: ' + ', '.join((k + ' ' + str(v) for k, v in details['actual_change'].items())) + '.')
    if 'native_penalty_reversed' in details:
        additions.append('Resentment penalties were waived for the injured cat; the injury itself remained.')
    if 'pact_started' in details:
        additions.append('The secret pact began in moon ' + str(details['pact_started']) + '. The sign grants twice the deputy selection weight, without guaranteeing office.')
    narrative = str(text) + ' ' + ' '.join(additions)
    event_key = str(key or str(clan) + '|' + str(moon) + '|' + kind + '|' + '|'.join(unique) + '|' + text)
    targets = list(dict.fromkeys(unique if recipients is None else recipients))
    if any((not isinstance(ident, str) or ident not in unique for ident in targets)):
        raise ValueError('Life history recipients must be registered event participants.')
    witnessed = observers if observers is not None else targets if recipients is not None else None
    if witnessed is not None:
        witnessed = list(dict.fromkeys(witnessed))
        if any((not isinstance(ident, str) or ident not in unique for ident in witnessed)):
            raise ValueError('Knowledge observers must be actual event participants.')
    from .personal_history import WITNESSES, remember
    for ident in targets:
        cat = unique[ident]
        history = cat.history
        if history.beginning is None:
            history.beginning = {}
        if not routine:
            events = history.beginning.setdefault('brook_life_events', [])
            if any((e.get('key') == event_key for e in events)):
                continue
        row = {'key': event_key, 'moon': int(moon), 'clan': str(clan), 'kind': kind, 'text': narrative, 'involved': list(unique), 'participants': [{'id': str(c.ID), 'name': str(c.name), 'age': getattr(c, 'moons', None), 'trait': str(c.personality.trait), 'dead': getattr(c, 'dead', None)} for c in unique.values()], 'details': copy.deepcopy(details or {})}
        if witnessed is not None:
            row[WITNESSES] = dict(schema=1, ids=witnessed)
        if not routine:
            events.append(row)
        remember(cat, row, int(moon))
from wilder_worlds_core import remembrance as _ww_remembrance
brook_record_life = _ww_remembrance.life_recorder(brook_record_life)
