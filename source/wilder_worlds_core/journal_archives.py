"""Inspect immutable journal branches without rewriting historical identities."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from . import save_transaction

PREFIX = 'ww-native-journal.branch-'
PATTERN = re.compile(r'ww-native-journal\.branch-([0-9a-f]{16})\.json')


def is_archive(name):
    return isinstance(name, str) and PATTERN.fullmatch(name) is not None


def inspect_archives(save_directory, *, decoder=None):
    """Verify content addresses and, in a native worker, the full journal schema.

    Decode at the branch's own latest observation, not the current save date.
    A retained future belongs to its historical owner even after a save copy.
    """
    root = Path(save_directory).absolute()
    if root.resolve() != root:
        raise ValueError('Linked journal archive directory requires review')
    receipts = []
    for candidate in sorted(root.iterdir()):
        if not candidate.name.startswith(PREFIX):
            continue
        match = PATTERN.fullmatch(candidate.name)
        if match is None:
            raise ValueError('Unsupported journal archive filename')
        path = save_transaction.checked(root, candidate.name)
        if not path.is_file():
            raise ValueError('Journal archive is not a regular file')
        raw = path.read_bytes()

        def pairs(rows):
            result = {}
            for key, value in rows:
                if key in result:
                    raise ValueError('Duplicate journal archive fields')
                result[key] = value
            return result

        def invalid(value):
            raise ValueError('Invalid journal archive number')

        document = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=invalid)
        canonical = json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if hashlib.sha256(canonical).hexdigest()[:16] != match[1]:
            raise ValueError('Journal archive content does not match its filename')
        if (not isinstance(document, dict) or type(document.get('schema')) is not int or document['schema'] != 1
                or not isinstance(document.get('clan'), str) or not document['clan']
                or not isinstance(document.get('records'), list)):
            raise ValueError('Unsupported journal archive schema or owner')
        clock = [document.get('snapshot_moon', 0)]
        for row in document['records']:
            if not isinstance(row, dict):
                raise ValueError('Malformed journal archive record')
            clock.append(row.get('observed_moon'))
        if any(type(moon) is not int or moon < 0 for moon in clock):
            raise ValueError('Malformed journal archive observation date')
        if decoder is not None:
            # Native decoder owns health, actors, roles, ordering and week rules.
            state = decoder(deepcopy(document), document['clan'], max(clock),
                            deepcopy(document.get('snapshot', {})), week=3)
            if state.error or state.backup is not None:
                raise ValueError('Journal archive could not be validated without trimming history')
        receipts.append(dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest(),
                             clan=document['clan'], records=len(document['records'])))
    return receipts
