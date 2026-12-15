from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from . import coat_effects, genetics, pedigree_runtime
from .births import KEY
from . import pattern_observation

DIRECTORY = "ww-genetics-recovery"


def recovery_files(save_directory):
    root = pedigree_runtime.direct(save_directory)
    folder = pedigree_runtime.direct(root / DIRECTORY)
    if not folder.exists():
        return []
    if not folder.is_dir():
        raise ValueError("The family-gene recovery directory is unsupported")
    files = []
    for path in sorted(folder.iterdir()):
        path = pedigree_runtime.record_path(path)
        files.append((path, pedigree_runtime.read(path)))
    return files


def copy_records(save_directory, source_id, destination_id, *, mode):
    if mode not in ("convert", "reload"):
        raise ValueError("Unsupported Colors copy phase")
    records = recovery_files(save_directory)
    expected = source_id if mode == "convert" else destination_id
    if any(record["save_id"] != expected for path, record in records):
        raise ValueError("A family-gene recovery record belongs to a different save")
    receipts = []
    if mode == "reload" or source_id == destination_id:
        return receipts

    for path, record in records:
        before = path.read_bytes()
        updated = deepcopy(record)
        updated["save_id"] = destination_id
        pedigree_runtime.write(path, updated)
        receipts.append(
            dict(
                file=DIRECTORY + "/" + path.name,
                rule="colors-of-the-clans.copied-recovery-owner",
                source_id=source_id,
                destination_id=destination_id,
                before_sha256=sha256(before).hexdigest(),
                after_sha256=sha256(path.read_bytes()).hexdigest(),
            )
        )
    return receipts


def issues(cats, *, save_directory=None):
    found = []
    for cat in cats:
        beginning = cat.history.beginning
        if beginning is None:
            continue
        if not isinstance(beginning, dict):
            found.append(dict(cat=str(cat.ID), field="history.beginning"))
            continue
        for key, validator, schemas in (
            (KEY, genetics.validate, (1, 2, 3, 4)),
            (coat_effects.KEY, coat_effects.validate, (1,)),
            (pattern_observation.KEY, pattern_observation.validate, (1,)),
        ):
            if key not in beginning:
                continue
            record = beginning[key]
            try:
                if (
                    not isinstance(record, dict)
                    or type(record.get("schema")) is not int
                    or record["schema"] not in schemas
                ):
                    raise ValueError("Unsupported Colors record schema")
                validator(record)
                if key == KEY and record["schema"] in (3, 4):
                    from .coat import domains

                    domains(cat, True, constrain_artwork=True)
                if key == KEY:
                    if "biological_parents" in record and (
                        not isinstance(record["biological_parents"], list)
                        or len(record["biological_parents"]) != 2
                        or any(
                            value is not None and not isinstance(value, str)
                            for value in record["biological_parents"]
                        )
                    ):
                        raise ValueError("Malformed saved gene parents")
                    if "unmapped_traits" in record and (
                        not isinstance(record["unmapped_traits"], list)
                        or any(
                            not isinstance(value, str)
                            for value in record["unmapped_traits"]
                        )
                    ):
                        raise ValueError("Malformed unmapped gene traits")
            except (ValueError, TypeError, KeyError):
                found.append(dict(cat=str(cat.ID), field="history.beginning." + key))
    if save_directory is None:
        found.append(
            dict(field="colors.recovery", issue="missing_isolated_save_directory")
        )
    else:
        try:
            for path, record in recovery_files(save_directory):
                if record["save_id"] != Path(save_directory).name:
                    found.append(
                        dict(
                            field=DIRECTORY + "/" + path.name,
                            issue="wrong_recovery_owner",
                        )
                    )
        except (ValueError, OSError, TypeError, KeyError):
            found.append(
                dict(field="colors.recovery", issue="unsupported_recovery_record")
            )
    return found
