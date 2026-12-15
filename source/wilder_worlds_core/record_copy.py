from copy import deepcopy
import pickle

_ATOMIC = frozenset((type(None), str, int, float, bool, bytes, complex))
_MISSING = object()


def copy_json_record(value):
    return pickle.loads(pickle.dumps(value, protocol=5))


def copy_records(value):

    return _copy(value, {})


def _copy(value, memo):
    kind = type(value)
    if kind in _ATOMIC:
        return value
    previous = memo.get(id(value), _MISSING)
    if previous is not _MISSING:
        return previous
    if kind is dict:
        result = {}
        memo[id(value)] = result
        for key, entry in value.items():
            copied = entry if type(entry) in _ATOMIC else _copy(entry, memo)
            result[key if type(key) in _ATOMIC else deepcopy(key, memo)] = copied
    elif kind is list:
        result = []
        memo[id(value)] = result
        for entry in value:
            result.append(entry if type(entry) in _ATOMIC else _copy(entry, memo))
    else:
        return deepcopy(value, memo)

    memo.setdefault(id(memo), []).append(value)
    return result
