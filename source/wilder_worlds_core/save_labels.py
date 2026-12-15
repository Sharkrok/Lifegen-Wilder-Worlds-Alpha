"""Read-only labels that distinguish original, imported and copied Clans."""
from collections import defaultdict
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import json
import re
from . import save_transaction
from .import_origin import previous_origins


def catalogue(save_directory, save_ids):
    root = Path(save_directory).absolute()
    if root.resolve() != root:
        raise ValueError('Linked save label directory requires review')
    rows = {}
    for save_id in sorted(set(save_ids)):
        row = dict(name=save_id, kind='original', tag='', source='', created='')
        rows[save_id] = row
        try:
            if not isinstance(save_id, str) or not re.fullmatch(r'[\w -]{1,80}', save_id):
                raise ValueError('Unsupported save identity')
            path = save_transaction.checked(root, save_id + 'clan.json')
            header = json.loads(path.read_bytes().decode('utf-8-sig'))
            name = header.get('displayname') or save_id
            if not isinstance(name, str):
                raise ValueError('Malformed save display name')
            row['name'] = name
            origins = previous_origins(root / save_id, save_id)
            if origins:
                last = origins[-1]
                row.update(kind='copy' if last['game'] == 'Wilder Worlds' else 'import',
                           source=last['source_clan_name'], created=last['imported_at'])
        except (ValueError, TypeError, AttributeError, OSError):
            row['kind'] = 'unverified'
    groups = defaultdict(list)
    for save_id, row in rows.items():
        groups[row['name'].casefold()].append(save_id)
    for group in groups.values():
        kinds = defaultdict(list)
        for save_id in group:
            kinds[rows[save_id]['kind']].append(save_id)
        for kind, identifiers in kinds.items():
            def ordering(save_id):
                stamp = rows[save_id]['created']
                return (datetime.fromisoformat(stamp).astimezone(timezone.utc) if stamp else
                        datetime.min.replace(tzinfo=timezone.utc), save_id)
            for index, save_id in enumerate(sorted(identifiers, key=ordering), 1):
                if kind == 'copy':
                    tag = f'Copy {index}'
                elif kind == 'import':
                    tag = f'Import {index}'
                elif kind == 'unverified':
                    tag = 'Info unavailable' + (f' {index}' if len(identifiers) > 1 else '')
                elif len(group) > 1:
                    tag = ('Original' if len(kinds) > 1 else 'Save') + (f' {index}' if len(identifiers) > 1 else '')
                else:
                    tag = ''
                rows[save_id]['tag'] = tag
    return rows


def label(display_name, row, *, max_name=None):
    if max_name is not None and len(display_name) > max_name:
        display_name = display_name[:max_name-1] + '\u2026'
    return (row['tag'] + ': ' if row['tag'] else '') + display_name


def details(save_id, row):
    if row['kind'] == 'unverified':
        text = 'Saved origin information could not be verified.'
    elif row['kind'] in ('copy', 'import'):
        verb = 'Copied from' if row['kind'] == 'copy' else 'Imported from'
        stamp = datetime.fromisoformat(row['created']).astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
        text = f"{verb} {row['source']} on {stamp}."
    else:
        text = 'Original save.'
    return escape(row['name']) + '<br>' + escape(text) + '<br>Save: ' + escape(save_id)
