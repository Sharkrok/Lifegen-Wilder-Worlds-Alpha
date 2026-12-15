"""Retain passive condition-file root fields without restoring cleared conditions."""
from pathlib import Path
from copy import deepcopy
import json

KNOWN=frozenset(('illnesses','injuries','permanent conditions'))


def read_unknown(path):
    path=Path(path)
    try:
        text=path.read_text(encoding='utf-8')
    except FileNotFoundError:
        return {}
    except (OSError,UnicodeError) as error:
        raise RuntimeError('Saved condition data needs review before saving this Clan.') from error
    try:
        data=json.loads(text)
        if not isinstance(data,dict) or any(not isinstance(key,str) for key in data):
            raise ValueError('Condition records must contain named fields.')
    except (ValueError,UnicodeError) as error:
        raise RuntimeError('Saved condition data needs review before saving this Clan.') from error
    return {key:deepcopy(value) for key,value in data.items() if key not in KNOWN}


def merged(native,passive):
    result={key:deepcopy(value) for key,value in passive.items() if key not in KNOWN}
    result.update(deepcopy(native))
    return result


def unknown_fields(path):
    return frozenset(read_unknown(path))
