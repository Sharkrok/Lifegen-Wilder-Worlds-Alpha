from copy import deepcopy
from hashlib import sha256
import json, re
from pathlib import Path
from . import save_transaction

FILENAME = "ww-native-journal.json"


def read(path):
    raw = path.read_bytes()

    def pairs(items):
        value = {}
        for key, entry in items:
            if key in value:
                raise ValueError("Duplicate birth evidence fields need review")
            value[key] = entry
        return value

    def invalid(value):
        raise ValueError("Invalid number in saved birth evidence")

    return raw, json.loads(
        raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_constant=invalid
    )


def normalize(save_directory, save_id):
    root = Path(save_directory).absolute()
    if root.resolve() != root:
        raise ValueError("Linked birth evidence directory requires review")
    path = save_transaction.checked(root, FILENAME)
    if not path.exists():
        return None
    raw, journal = read(path)
    if (
        not isinstance(journal, dict)
        or type(journal.get("schema")) is not int
        or journal["schema"] != 1
        or journal.get("clan") != save_id
        or not isinstance(journal.get("snapshot"), dict)
        or type(journal.get("snapshot_moon")) is not int
        or journal["snapshot_moon"] < 0
    ):
        raise ValueError("The copied journal birth snapshot needs review")
    cats_path = save_transaction.checked(root, "clan_cats.json")
    cats_raw, cats = read(cats_path)
    if not isinstance(cats, list):
        raise ValueError("Saved birth identities need review")
    registry = {}
    for cat in cats:
        if (
            not isinstance(cat, dict)
            or not isinstance(cat.get("ID"), str)
            or cat["ID"] in registry
        ):
            raise ValueError("Saved birth identities need review")
        registry[cat["ID"]] = cat
    updated = deepcopy(journal)
    changes = []
    for identifier, row in journal["snapshot"].items():
        if identifier not in registry:
            continue
        if not isinstance(row, dict) or not re.fullmatch(
            r"[A-Za-z0-9_-]{1,80}", identifier
        ):
            raise ValueError("The copied journal birth identity needs review")
        relative = "history/" + identifier + "_history.json"
        history_path = save_transaction.checked(root, relative)
        if not history_path.exists():
            continue
        history_raw, history = read(history_path)
        birth = history.get("beginning") if isinstance(history, dict) else None

        if (
            not isinstance(birth, dict)
            or birth.get("clan_born") is not True
            or type(birth.get("age")) is not int
            or birth["age"] != 0
        ):
            continue
        moon = birth.get("moon")
        if type(moon) is not int or not 0 <= moon <= journal["snapshot_moon"]:
            raise ValueError("The saved journal birth date needs review")
        old = row.get("birth")
        if old is not None:
            if type(old) is not int or old != moon:
                raise ValueError("The journal birth date conflicts with saved history")
            continue
        updated["snapshot"][identifier]["birth"] = moon
        changes.append(
            dict(
                cat=identifier,
                before_present="birth" in row,
                before=None,
                after=moon,
                history_file=relative,
                history_sha256=sha256(history_raw).hexdigest(),
                evidence=dict(clan_born=True, age=0, moon=moon),
            )
        )
    if not changes:
        return None

    save_transaction.write_json(path, updated)
    return dict(
        schema=1,
        file=FILENAME,
        rule="recorded_birth_snapshot_v1",
        stage="before_native_conversion",
        before_sha256=sha256(raw).hexdigest(),
        after_sha256=sha256(path.read_bytes()).hexdigest(),
        cats_sha256=sha256(cats_raw).hexdigest(),
        changes=changes,
    )
