"""Preserve an imported save's provenance as a flat, ordered lineage."""
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
import re
from . import save_transaction

FILENAME = 'ww-import-origin.json'


def _leaf(value):
    if not isinstance(value, dict) or 'previous_origins' in value:
        raise ValueError('Import origin lineage must contain flat records')
    if type(value.get('schema')) is not int or value['schema'] != 1:
        raise ValueError('Unsupported import origin schema')
    if value.get('game') not in ('LifeGen', 'Wilder Worlds') or value.get('format') != 'native save format 4':
        raise ValueError('Unsupported import origin format')
    for key in ('source_save_id', 'destination_save_id'):
        if not isinstance(value.get(key), str) or not re.fullmatch(r'[\w -]{1,80}', value[key]):
            raise ValueError('Unsupported import origin save identity')
    if not isinstance(value.get('source_clan_name'), str) or not value['source_clan_name']:
        raise ValueError('Malformed import origin Clan name')
    digest = value.get('source_inventory_sha256')
    if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Malformed import origin inventory digest')
    stamp = value.get('imported_at')
    try:
        if not isinstance(stamp, str) or datetime.fromisoformat(stamp).utcoffset() is None:
            raise ValueError()
    except (ValueError, TypeError):
        raise ValueError('Malformed import origin timestamp') from None
    kind = value.get('source_kind', 'lifegen' if value['game'] == 'LifeGen' else None)
    if kind != {'LifeGen': 'lifegen', 'Wilder Worlds': 'wilder-worlds-copy'}[value['game']]:
        raise ValueError('Inconsistent import origin source kind')


def previous_origins(save_directory, source_id):
    """Read only; refuse unknown or broken lineage before native conversion."""
    root = Path(save_directory).absolute()
    if root.resolve() != root:
        raise ValueError('Linked import origin directory requires review')
    path = save_transaction.checked(root, FILENAME)
    if not path.exists():
        return []

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError('Duplicate import origin field')
            result[key] = value
        return result

    def invalid(value):
        raise ValueError('Invalid import origin number')

    document = json.loads(path.read_bytes().decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=invalid)
    if not isinstance(document, dict):
        raise ValueError('Malformed import origin record')
    leaf = deepcopy(document)
    earlier = leaf.pop('previous_origins', [])
    if not isinstance(earlier, list):
        raise ValueError('Malformed import origin lineage')
    lineage = [*earlier, leaf]
    for row in lineage:
        _leaf(row)
    for first, second in zip(lineage, lineage[1:]):
        if first['destination_save_id'] != second['source_save_id']:
            raise ValueError('Disconnected import origin lineage')
    if leaf['destination_save_id'] != source_id:
        raise ValueError('Import origin does not belong to the copied save')
    return lineage
