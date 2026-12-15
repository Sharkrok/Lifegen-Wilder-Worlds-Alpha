from copy import deepcopy
import json
from pathlib import Path

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core import save_transaction as transaction
from .lifespan import MAX_MOONS, MAX_WEEKS, POLICY_VERSION

FILENAME = "wilder-worlds-lifespan.json"
FIELDS = dict(
    schema=1,
    expansion="a-thousand-moons",
    policy=POLICY_VERSION,
    maximum_moons=MAX_MOONS,
    maximum_game_weeks=MAX_WEEKS,
)


def _scopes(root, metadata, extra_scopes=()):
    return transaction.scopes(
        [
            dict(name="clan", path=str(Path(root).absolute()), directory=True),
            dict(name="metadata", path=str(Path(metadata).absolute()), directory=False),
            *extra_scopes,
        ]
    )


def _pending(root, metadata, backup_parent, extra_scopes=()):
    values = _scopes(root, metadata, extra_scopes)
    parent = Path(backup_parent).absolute()
    if parent.resolve() != parent:
        raise ValueError("Linked lifespan backup directory requires review")
    label = "lifespan-policy:" + transaction.plain_name(Path(root).name)
    found = []
    if parent.exists():
        for candidate in sorted(parent.glob("*/migration.json")):
            path = transaction.checked(parent, candidate.relative_to(parent).as_posix())
            record = json.loads(path.read_text(encoding="utf-8"))
            if record.get("label") != label:
                continue
            if record.get("scopes") != values:
                raise ValueError(
                    "Lifespan recovery paths differ from the selected save"
                )
            if record.get("status") in ("writing", "rolling_back"):
                found.append(path)
    return values, parent, found


def recover_pending(save_directory, metadata_file, backup_parent, *, extra_scopes=()):

    values, parent, pending = _pending(
        save_directory, metadata_file, backup_parent, extra_scopes
    )
    if not pending:
        return []
    with transaction.locked(parent):
        _, _, pending = _pending(
            save_directory, metadata_file, backup_parent, extra_scopes
        )
        return [
            transaction.restore(
                path, values, reason="interrupted lifespan policy activation"
            )
            for path in pending
        ]


def read_policy(path):
    path = Path(path)
    if not path.exists():
        return None
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise ValueError("Linked lifespan policy requires review")
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict) or any(
        type(value.get(key)) is not type(expected) or value[key] != expected
        for key, expected in FIELDS.items()
    ):
        raise ValueError(
            "Saved lifespan policy needs a matching version before continuing. Original data has been kept."
        )
    return deepcopy(value)


def _ages(actors):
    rows = []
    for cat in actors:
        if type(cat.moons) is not int or cat.moons < -1:
            raise ValueError("Saved biological age needs review")
        present = hasattr(cat, "_ww_weekly_age")
        value = deepcopy(getattr(cat, "_ww_weekly_age", None))
        if value is not None:
            Calendar.load(cat.moons, value)
        rows.append((cat, cat.moons, present, value))
    return rows


def _same_ages(rows):
    return all(
        cat.moons == moons
        and hasattr(cat, "_ww_weekly_age") == present
        and getattr(cat, "_ww_weekly_age", None) == value
        for cat, moons, present, value in rows
    )


def activate(
    save_directory, metadata_file, backup_parent, actors, writer, *, extra_scopes=()
):

    root, metadata = Path(save_directory).absolute(), Path(metadata_file).absolute()
    values, _, pending = _pending(root, metadata, backup_parent, extra_scopes)
    if pending:
        raise ValueError(
            "Recover the interrupted lifespan transition before loading and continuing this save"
        )
    path = transaction.checked(root, FILENAME)
    actors = tuple(actors)
    rows = _ages(actors)
    previous = read_policy(path)
    if previous is not None:
        return dict(status="already_active", result=writer(), policy=previous)

    def write():
        if path.exists():
            raise ValueError("Lifespan policy changed before the transition")
        result = writer()
        if not _same_ages(rows):
            raise ValueError(
                "Lifespan activation must preserve biological ages and personal weeks"
            )
        transaction.write_json(path, FIELDS)
        return result

    try:
        from wilder_worlds_core.first_save import is_creating

        if is_creating(root):
            # The first-save transaction owns this empty save slot. Creating
            # its policy here avoids treating a new world as an older save.
            receipt = dict(status="created", result=write())
        else:
            receipt = transaction.run(
                values,
                backup_parent,
                write,
                label="lifespan-policy:" + transaction.plain_name(root.name),
            )
    except BaseException:
        for cat, moons, present, value in rows:
            cat.moons = moons
            if present:
                cat._ww_weekly_age = deepcopy(value)
            elif hasattr(cat, "_ww_weekly_age"):
                del cat._ww_weekly_age
        raise
    receipt["policy"] = deepcopy(FIELDS)
    receipt["preserved_over_cap_cats"] = [
        str(cat.ID) for cat, moons, _, _ in rows if moons >= MAX_MOONS and not cat.dead
    ]
    return receipt
