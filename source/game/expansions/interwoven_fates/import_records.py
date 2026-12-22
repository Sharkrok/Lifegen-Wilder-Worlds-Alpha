from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from integration.quarter_moon.clock import Calendar, KEY as CLOCK_KEY
from wilder_worlds_core import save_transaction
from . import autonomy, qpr

FILENAME = "ww-native-journal.json"
WORLD_KEY = "qpr_world"


def archived_participant(root, header, identifier):

    import re
    from types import SimpleNamespace

    if not isinstance(identifier, str) or not re.fullmatch("[0-9]{1,80}", identifier):
        return None
    declared = header.get("faded_cats", "")
    if not isinstance(declared, str) or identifier not in declared.split(","):
        return None
    marker = read_json(
        save_transaction.checked(root, "faded_cats/" + identifier + ".json")
    )
    if not isinstance(marker, dict) or marker.get("ID") != identifier:
        raise ValueError("Archived partnership identity needs review")
    history = read_json(
        save_transaction.checked(root, "history/" + identifier + "_history.json")
    )
    if not isinstance(history, dict):
        raise ValueError("Archived partnership history needs review")
    archived = SimpleNamespace(
        ID=identifier,
        dead=True,
        faded=True,
        history=SimpleNamespace(beginning=history.get("beginning")),
        parent1=marker.get("parent1"),
        parent2=marker.get("parent2"),
    )
    qpr.read(archived)
    return archived


def read_json(path):
    import json

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError("Duplicate partnership save field")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Invalid partnership save number")

    return json.loads(
        path.read_bytes().decode("utf-8-sig"),
        object_pairs_hook=pairs,
        parse_constant=invalid,
    )


def world(save_directory, expected_id):
    root = Path(save_directory).absolute()
    if root.resolve() != root:
        raise ValueError("Linked partnership save directories need review")
    path = save_transaction.checked(root, FILENAME)
    if not path.exists():
        return path, None, None
    document = read_json(path)
    if not isinstance(document, dict):
        raise ValueError("Invalid partnership journal")
    if WORLD_KEY not in document:
        return path, document, None
    if document[WORLD_KEY] is None:
        raise ValueError("Invalid saved partnership world")
    header = read_json(save_transaction.checked(root.parent, root.name + "clan.json"))
    tick = Calendar.load(header["clanage"], header.get(CLOCK_KEY)).tick
    value = autonomy.decode(document[WORLD_KEY], expected_id, tick)
    return path, document, value


def copy_records(save_directory, source_id, destination_id, *, mode):
    if mode not in ("convert", "reload"):
        raise ValueError("Unsupported partnership copy phase")
    path, document, value = world(
        save_directory, source_id if mode == "convert" else destination_id
    )
    if value is None or mode == "reload" or source_id == destination_id:
        return []
    before = path.read_bytes()
    updated = deepcopy(document)
    updated[WORLD_KEY]["save_id"] = destination_id
    save_transaction.write_json(path, updated)
    return [
        dict(
            file=FILENAME,
            rule="interwoven-fates.copied-partnership-world-owner",
            source_id=source_id,
            destination_id=destination_id,
            before_sha256=sha256(before).hexdigest(),
            after_sha256=sha256(path.read_bytes()).hexdigest(),
        )
    ]


def issues(cats, *, save_directory=None):
    cats = {str(cat.ID): cat for cat in cats}
    found = []
    for identifier, cat in cats.items():
        try:
            record = qpr.read(cat)
            for peer in record["partners"]:
                if peer in cats:
                    qpr.state(cat, cats[peer])
        except (ValueError, TypeError, KeyError):
            found.append(dict(cat=identifier, field="history.beginning." + qpr.KEY))
    if save_directory is None:
        found.append(
            dict(
                field="interwoven.partnership_world",
                issue="missing_isolated_save_directory",
            )
        )
    else:
        try:
            root = Path(save_directory).absolute()
            _, document, _ = world(root, root.name)
            if document is not None and "ww_writing_dialogue" in document:
                from .dialogue_records import validate

                header = read_json(
                    save_transaction.checked(root.parent, root.name + "clan.json")
                )
                tick = Calendar.load(header["clanage"], header.get(CLOCK_KEY)).tick
                try:
                    validate(
                        document["ww_writing_dialogue"],
                        cats,
                        tick,
                        resolve=lambda identifier: archived_participant(
                            root, header, identifier
                        ),
                    )
                except (ValueError, TypeError, KeyError):
                    found.append(
                        dict(
                            field="interwoven.partnership_dialogue",
                            issue="unsupported_saved_dialogue",
                        )
                    )
        except (ValueError, TypeError, KeyError, OSError):
            found.append(
                dict(
                    field="interwoven.partnership_world",
                    issue="unsupported_saved_world",
                )
            )
    return found
