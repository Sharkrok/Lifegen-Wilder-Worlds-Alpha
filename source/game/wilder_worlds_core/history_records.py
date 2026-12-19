"""Keep extension records when native code refreshes beginning metadata."""
from copy import deepcopy

NATIVE_BEGINNING_KEYS = frozenset({'moon', 'age', 'clan_born', 'birth_season'})


def preserve_beginning(previous, native):
    result = {key: deepcopy(value) for key, value in (previous or {}).items()
              if key not in NATIVE_BEGINNING_KEYS}
    result.update(deepcopy(native))
    return result
