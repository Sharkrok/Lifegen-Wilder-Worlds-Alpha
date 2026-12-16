
from copy import deepcopy
from .timeline import recorded_moon
from .murders import identifier, disclosed


def is_health_record(row):
    tags = row.get('types', ())
    return (isinstance(tags, (list, tuple)) and all(isinstance(tag, str) for tag in tags)
            and bool({'health', 'health_change'} & set(tags)))


def history_rows(records, cat_id=None):

    target = identifier(cat_id)
    return tuple(sorted((row for row in records if is_health_record(row)
                        and (cat_id is None or target is not None and target in row.get('cats', ()))),
                        key=lambda row: (-row['observed_moon'], -row.get('interaction_sequence', 0),
                                         row['category'], row['text'], row['uid'])))


def history_heading(row):
    from .journal import date_label
    return date_label(row) + ' - ' + row['category']


def valid_snapshot(value):
    return isinstance(value, dict) and all(isinstance(key, str) and isinstance(row, dict)
        and all(isinstance(row.get(k), str) for k in ('kind', 'name', 'severity'))
        and type(row.get('born_with')) is bool
        and (row.get('moon_start') is None or recorded_moon(row['moon_start']) is not None)
        and all(row.get(k) is None or isinstance(row[k], str) for k in ('grief_cat', 'complication'))
        for key, row in value.items())


def snapshot(cat):
    result = {}
    for field, kind in (('illnesses', 'Illness'), ('injuries', 'Injury'), ('permanent_condition', 'Permanent condition')):
        for name, entry in (getattr(cat, field, None) or {}).items():
            if field == 'illnesses' and name in ('an infected wound', 'a festering wound'):
                continue
            if field == 'permanent_condition' and entry.get('born_with') and entry.get('moons_until') != -2:
                continue
            result[field + ':' + name] = {'kind': kind, 'name': name, 'severity': str(entry.get('severity', 'not recorded')),
                'moon_start': recorded_moon(entry.get('moon_start')), 'born_with': entry.get('born_with') is True,
                'grief_cat': identifier(entry.get('grief_cat')),
                'complication': str(entry['complication']) if entry.get('complication') is not None else None}
    return result


def nursery_entry(name, before, after):
    condition = after or before
    if not isinstance(condition, dict):
        return None
    if condition.get("name") == "pregnant":
        if after is None:
            return "Pregnancy", f"{name}'s pregnancy is no longer listed."
        if not before:
            return "Pregnancy", f"{name} is expecting kits."
        return "Pregnancy", f"{name}'s pregnancy record changed."
    if condition.get("name") == "recovering from birth":
        if after is None:
            return "After birth", f"{name} is no longer listed as recovering from birth."
        return "After birth", f"{name} is recovering from giving birth."
    return None


def describe(row, moon):
    if row['name'] in ('pregnant', 'recovering from birth'):
        lines = ['Pregnancy' if row['name'] == 'pregnant' else 'Recovering from birth']
    else:
        lines = [row['kind'] + ': ' + row['name'], 'Severity: ' + row['severity']]
    if row['born_with']:
        lines.append('Born with this condition; the saved start moon may be its discovery date.')
    start = row['moon_start']
    lines.append('Start moon not recorded.' if start is None else
                 f'Recorded start: Moon {start} (ahead of the current save).' if start > moon else
                 f'Recorded start: Moon {start} | {moon - start} moons since the recorded start.')
    if row['complication']:
        lines.append('Recorded complication: ' + row['complication'])
    return '\n'.join(lines)


def potential(row, history, viewer_id, *, spoilers=False):

    if row['kind'] != 'Injury' or row['severity'] == 'minor':
        return ()
    murders = history.murder if isinstance(history.murder, dict) else {}
    for record in (() if spoilers else murders.get('is_victim', [])):
        if isinstance(record, dict) and not disclosed(record, viewer_id, record.get('murderer')):
            date = recorded_moon(record.get('moon'))
            if date is None or row['moon_start'] is None or date == row['moon_start']:
                return (('Unavailable context', 'The cause is not known to your cat.', None),)
    context = (history.possible_history or {}).get(row['name'], {})
    other = identifier(context.get('other_cat', context.get('involved')))
    rows = []
    for key, label in (('scar_text', 'Possible scar outcome'), ('death_text', 'Possible fatal outcome')):
        text = context.get(key)
        if isinstance(text, str) and text.strip():
            rows.append((label, text, other))
    return tuple(rows)


def changes(old, new, sequence=0):

    rows = []
    for key in sorted(old.keys() | new.keys()):
        before, after = old.get(key), new.get(key)
        if before == after:
            continue
        value = after or before
        kind = 'Condition now recorded' if before is None else 'Condition no longer recorded' if after is None else 'Condition record changed'
        detail = (f"Severity: {after['severity']}." if before is None else
                  'This does not establish recovery or the reason it was removed.' if after is None else
                  f"Severity: {before['severity']} to {after['severity']}." if before['severity'] != after['severity'] else
                  'Its saved date, complication or context changed.')
        if value['name'] in ('pregnant', 'recovering from birth'):
            text = 'Pregnancy' if value['name'] == 'pregnant' else 'Recovering from birth'
            text += ' no longer listed.' if after is None else ' recorded.' if before is None else ' updated.'
        else:
            text = value['kind'] + ': ' + value['name'] + '. ' + detail
        rows.append({'key': key, 'sequence': sequence + len(rows) + 1, 'category': kind,
                     'text': text,
                     'before': deepcopy(before), 'after': deepcopy(after)})
    return rows
