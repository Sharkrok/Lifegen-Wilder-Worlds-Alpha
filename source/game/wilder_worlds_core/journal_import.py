from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from . import save_transaction

FILENAME = "ww-native-journal.json"


def remap(save_directory, source_id, destination_id):
    for value in (source_id, destination_id):
        if not isinstance(value, str) or not re.fullmatch(r"[\w -]{1,80}", value):
            raise ValueError("Unsupported journal save identity")
    root = Path(save_directory).absolute()
    if root.resolve() != root:
        raise ValueError("Linked journal import directory requires review")
    path = save_transaction.checked(root, FILENAME)
    if not path.exists():
        return None
    raw = path.read_bytes()

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError("Duplicate journal fields require review")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Invalid journal number")

    document = json.loads(
        raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_constant=invalid
    )
    if (
        not isinstance(document, dict)
        or type(document.get("schema")) is not int
        or document["schema"] != 1
        or document.get("clan") != source_id
        or not isinstance(document.get("records"), list)
    ):
        raise ValueError(
            "The copied native journal has an unsupported schema or Clan identity"
        )
    if source_id == destination_id:
        return None
    updated = deepcopy(document)
    updated["clan"] = destination_id
    if "ww_mentor_graduation" in updated:
        from .copy_identity import graduation
        graduation(updated["ww_mentor_graduation"], source_id, destination_id)
    save_transaction.write_json(path, updated)
    return dict(
        file=FILENAME,
        rule="copied_native_journal_save_identity",
        source_id=source_id,
        destination_id=destination_id,
        before_sha256=hashlib.sha256(raw).hexdigest(),
        after_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )
