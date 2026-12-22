from copy import deepcopy
import json
from pathlib import Path
from . import save_transaction
from .faded_records import parse_ids


def preserve(cat, clanname, save_root, write, *, known_fields):
    if not cat.dead:
        raise ValueError("A living cat cannot be archived as faded")
    identifier = str(cat.ID)
    parse_ids(identifier)
    if (
        not isinstance(clanname, str)
        or not clanname
        or "/" in clanname
        or "\\" in clanname
    ):
        raise ValueError("The fading save identity needs review")
    root = Path(save_root).absolute()
    clan = save_transaction.checked(root, clanname)
    path = save_transaction.checked(clan, "history/" + identifier + "_history.json")
    data = deepcopy(cat.history.make_dict())
    if not isinstance(data, dict):
        raise ValueError("The fading history needs review")

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError("Duplicate history fields need review before fading")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Invalid saved history number")

    if path.exists():
        previous = json.loads(
            path.read_bytes().decode("utf-8-sig"),
            object_pairs_hook=pairs,
            parse_constant=invalid,
        )
        if not isinstance(previous, dict):
            raise ValueError("The saved fading history needs review")
        for key, value in previous.items():
            if key in known_fields:
                continue
            if key in data and data[key] != value:
                raise ValueError("Retained history metadata changed before fading")
            data.setdefault(key, deepcopy(value))
    expected = json.loads(json.dumps(data, ensure_ascii=False, allow_nan=False))
    path.parent.mkdir(parents=True, exist_ok=True)

    write(path, expected, check_integrity=True)
    actual = json.loads(
        path.read_bytes().decode("utf-8-sig"),
        object_pairs_hook=pairs,
        parse_constant=invalid,
    )
    if actual != expected:
        raise ValueError("The fading history did not survive its write")
