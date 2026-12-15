
import re

CONFLICT = re.compile(r'\b(?:battles?|raids?|skirmish(?:es)?|war|ambush(?:ed|es)?|attack(?:ed|s|ing)?)\b', re.I)


def mentions(records, name, *, conflict=False, since=None):
    if not isinstance(name, str) or not name.strip() or name == 'Clan':
        return ()
    pattern = re.compile(r'(?<!\w)' + re.escape(name) + r'(?!\w)', re.I)
    rows = []
    for row in records:
        text = row.get('text')
        if not isinstance(text, str) or not pattern.search(text):
            continue
        if conflict and not CONFLICT.search(text):
            continue
        date = row['moon'] if row.get('moon') is not None else row['observed_moon']
        if since is not None and date < since:
            continue
        rows.append(row)
    return tuple(sorted(rows, key=lambda row: (-(row['moon'] if row.get('moon') is not None else row['observed_moon']),
                    -row.get('interaction_sequence', 0), row['uid'])))
