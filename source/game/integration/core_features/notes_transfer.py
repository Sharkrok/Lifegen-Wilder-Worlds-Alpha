"""Explicit Clan/ID-bound transfers from the Companion's plain-text catalogue."""
from copy import deepcopy
import hashlib, json, re

LIMIT = 8 * 1024 * 1024
MARKER = '[Imported Companion notes]'


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,80}', value) is not None


def clan_name(value):
    return (isinstance(value,str) and 0<len(value)<=100 and value not in ('.','..')
        and not value.endswith((' ','.')) and not any(ord(c)<32 or c in '/\\<>:"|?*' for c in value))


def decode(raw):
    if len(raw) > LIMIT: raise ValueError('The notes transfer is too large.')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise ValueError('Duplicate JSON keys require review.')
            result[key] = value
        return result
    try: return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)
    except (UnicodeError, ValueError) as exc: raise ValueError('The notes file is not valid unambiguous UTF-8 JSON.') from exc


def validate(data):
    if (not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != 1
            or data.get('kind') != 'brook_companion_notes' or not clan_name(data.get('clan'))
            or not isinstance(data.get('source'), dict) or not isinstance(data.get('notes'), list)):
        raise ValueError('Unsupported notes transfer format or Clan.')
    for field in ('catalogue_sha256', 'cats_sha256'):
        if not isinstance(data['source'].get(field), str) or not re.fullmatch('[0-9a-f]{64}', data['source'][field]):
            raise ValueError('The source snapshot identity is missing.')
    seen = set()
    for row in data['notes']:
        if (not isinstance(row, dict) or not identifier(row.get('cat')) or row['cat'] in seen
                or not isinstance(row.get('name'), str) or not isinstance(row.get('text'), str)
                or not row['text'].strip() or len(row['text']) > 100000
                or type(row.get('source_cat_known')) is not bool):
            raise ValueError('Malformed or duplicate cat notes in the transfer.')
        seen.add(row['cat'])
    return data


def export(catalogue_raw, cats_raw, clan):
    if not clan_name(clan): raise ValueError('Invalid source Clan.')
    catalogue, cats = decode(catalogue_raw), decode(cats_raw)
    if not isinstance(catalogue, dict) or not isinstance(cats, list): raise ValueError('Unsupported source catalogue or roster.')
    registry = {}
    for cat in cats:
        if not isinstance(cat, dict) or not identifier(cat.get('ID')) or cat['ID'] in registry:
            raise ValueError('The source roster has malformed or duplicate IDs.')
        registry[cat['ID']] = cat
    notes = []
    for cat_id, entry in catalogue.items():
        if not identifier(cat_id) or not isinstance(entry, dict) or not isinstance(entry.get('notes', ''), str):
            raise ValueError('The catalogue has malformed notes or cat IDs.')
        text = entry.get('notes', '')
        if not text.strip(): continue
        cat = registry.get(cat_id)
        name = str(cat.get('name_prefix', '')) + str(cat.get('name_suffix', '')) if cat else 'Unresolved cat'
        notes.append(dict(cat=cat_id, name=name, text=text, source_cat_known=cat is not None))
    return validate(dict(schema=1, kind='brook_companion_notes', clan=clan,
        source=dict(catalogue_sha256=hashlib.sha256(catalogue_raw).hexdigest(), cats_sha256=hashlib.sha256(cats_raw).hexdigest()),
        notes=notes))


def proposal(data, clan, cat_id, current, append=False):
    validate(data)
    if data['clan'] != clan: raise ValueError('This transfer belongs to a different Clan.')
    row = next((r for r in data['notes'] if r['cat'] == cat_id), None)
    if row is None: raise ValueError('This transfer has no notes for the selected cat ID.')
    if not row['source_cat_known']: raise ValueError('The source cat ID is unresolved. Its notes remain in the transfer.')
    if current is not None and not isinstance(current, str): raise ValueError('The existing native notes need review.')
    imported = row['text']; block = MARKER + '\n' + imported
    if current == imported or current and block in current:
        return deepcopy(row), current, 'Already present'
    if current and not append: return deepcopy(row), None, 'Existing notes preserved'
    return deepcopy(row), current + '\n\n' + block if current else imported, 'Append' if current else 'Import'
