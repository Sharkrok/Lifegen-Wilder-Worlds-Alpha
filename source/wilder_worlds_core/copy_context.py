from pathlib import Path, PurePosixPath
import json, re

FILENAME = "native-copy-context.json"
OWNED_DIRECTORIES = {"ww-genetics-recovery": "colors-of-the-clans"}


def apply(runtime, data, save_id, mode):
    if mode not in ("convert", "reload"):
        raise ValueError("Unsupported native copy phase")
    data = Path(data)
    context = data / FILENAME
    source_id = save_id
    if context.exists():

        def pairs(rows):
            result = {}
            for key, value in rows:
                if key in result:
                    raise ValueError("Duplicate native copy context field")
                result[key] = value
            return result

        def invalid(value):
            raise ValueError("Invalid native copy context number")

        row = json.loads(
            context.read_bytes().decode("utf-8-sig"),
            object_pairs_hook=pairs,
            parse_constant=invalid,
        )
        if (
            not isinstance(row, dict)
            or type(row.get("schema")) is not int
            or row["schema"] != 1
            or row.get("destination_id") != save_id
        ):
            raise ValueError("Native copy context does not match the isolated save")
        source_id = row.get("source_id")
    for value in (source_id, save_id):
        if not isinstance(value, str) or not re.fullmatch(r"[\w -]{1,80}", value):
            raise ValueError("Unsupported native copy identity")
    folder = data / "saves" / save_id
    for directory, owner in OWNED_DIRECTORIES.items():
        if (
            folder / directory
        ).exists() and owner + ".copy-records" not in runtime.capabilities:
            raise ValueError(
                "This save needs " + owner + " to preserve its recovery records"
            )
    receipts = []
    for owner in sorted(runtime.selected):
        capability = owner + ".copy-records"
        if capability not in runtime.capabilities:
            continue
        rows = runtime.get(capability)(folder, source_id, save_id, mode=mode)
        if not isinstance(rows, list):
            raise ValueError("Invalid owner copy receipt")
        for row in rows:
            path = (
                PurePosixPath(row.get("file", ""))
                if isinstance(row, dict)
                else PurePosixPath("")
            )
            if (
                not isinstance(row, dict)
                or path.is_absolute()
                or ".." in path.parts
                or not path.parts
                or row.get("source_id") != source_id
                or row.get("destination_id") != save_id
                or not isinstance(row.get("rule"), str)
                or not row["rule"].startswith(owner + ".")
                or any(
                    not isinstance(row.get(key), str)
                    or not re.fullmatch("[0-9a-f]{64}", row[key])
                    for key in ("before_sha256", "after_sha256")
                )
            ):
                raise ValueError("Invalid owner copy receipt")
            receipts.append(row)
    return receipts
