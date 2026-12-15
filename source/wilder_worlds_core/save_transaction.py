from contextlib import contextmanager
import hashlib
import json
import logging
import os
from pathlib import Path, PurePosixPath
import shutil
import uuid

logger = logging.getLogger(__name__)


def io_path(path):

    path = Path(path)
    if os.name != "nt":
        return path
    value = str(path.absolute())
    if value.startswith("\\\\?\\"):
        return path
    if value.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + value[2:])
    return Path("\\\\?\\" + value)


def digest(path):
    return hashlib.sha256(io_path(path).read_bytes()).hexdigest()


def plain_name(value):
    if (
        not isinstance(value, str)
        or not value
        or any(not (c.isalnum() or c in "_-") for c in value)
    ):
        raise ValueError("Invalid save transaction scope name")
    return value


def checked(root, relative):
    parts = PurePosixPath(relative)
    if (
        not relative
        or parts.is_absolute()
        or "\\" in relative
        or ":" in relative
        or any(p in ("", ".", "..") for p in relative.split("/"))
    ):
        raise ValueError("Invalid save snapshot path")
    path = root.joinpath(*parts.parts)
    target, boundary = io_path(path), io_path(root)
    if not target.resolve().is_relative_to(boundary.resolve()):
        raise ValueError("Save snapshot path escaped its scope")
    for entry in (target, *target.parents):
        if entry.is_symlink() or getattr(entry, "is_junction", lambda: False)():
            raise ValueError("Linked save paths require review")
        if entry == boundary:
            break
    return path


def scopes(values):
    result = []
    for value in values:
        name = plain_name(value["name"])
        path = Path(value["path"]).absolute()
        if (
            path.resolve() != path
            or path.is_symlink()
            or getattr(path, "is_junction", lambda: False)()
        ):
            raise ValueError("Save migration scopes must be direct absolute paths")
        result.append(
            dict(name=name, path=str(path), directory=bool(value["directory"]))
        )
    if len({r["name"] for r in result}) != len(result):
        raise ValueError("Duplicate save migration scopes")
    for index, first in enumerate(result):
        for second in result[index + 1 :]:
            a, b = Path(first["path"]), Path(second["path"])
            if a.is_relative_to(b) or b.is_relative_to(a):
                raise ValueError("Overlapping save migration scopes")
    return result


def inventory(values):
    def unreadable(error):
        # A skipped folder would look like a deletion during rollback.
        raise error

    result = []
    for scope in values:
        root = io_path(scope["path"])
        if not root.exists():
            continue
        if not scope["directory"]:
            if not root.is_file():
                raise ValueError("Expected a save metadata file")
            result.append(
                dict(scope=scope["name"], relative="value", sha256=digest(root))
            )
            continue
        if not root.is_dir():
            raise ValueError("Expected a save directory")
        for current, directories, files in os.walk(root, onerror=unreadable, followlinks=False):
            for name in directories + files:
                path = Path(current) / name
                checked(root, path.relative_to(root).as_posix())
            for name in sorted(files):
                path = Path(current) / name
                result.append(
                    dict(
                        scope=scope["name"],
                        relative=path.relative_to(root).as_posix(),
                        sha256=digest(path),
                    )
                )
    return sorted(result, key=lambda row: (row["scope"], row["relative"]))


def source_path(values, row):
    scope = next(v for v in values if v["name"] == row["scope"])
    root = Path(scope["path"])
    if not scope["directory"]:
        if row["relative"] != "value":
            raise ValueError("Invalid metadata snapshot path")
        return root
    return checked(root, row["relative"])


def write_json(path, value):
    path = io_path(path)
    temporary = path.with_name(path.name + ".pending-" + uuid.uuid4().hex)
    with temporary.open("xb") as stream:
        stream.write((json.dumps(value, indent=2) + "\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def copy_verified(source, target, expected):
    source, target = io_path(source), io_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as incoming, target.open("xb") as outgoing:
        while block := incoming.read(1024 * 1024):
            outgoing.write(block)
        outgoing.flush()
        os.fsync(outgoing.fileno())
    if digest(source) != expected or digest(target) != expected:
        raise ValueError("Save data changed while creating its verified snapshot")


@contextmanager
def locked(parent):
    io_path(parent).mkdir(parents=True, exist_ok=True)
    lock = checked(parent, "migration.lock")
    with io_path(lock).open("a+b") as stream:
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def restore(record_path, expected_scopes, *, reason="interrupted migration"):
    record_path = Path(record_path).resolve()
    values = scopes(expected_scopes)
    record = json.loads(io_path(record_path).read_text(encoding="utf-8"))
    if record.get("schema") != 1 or record.get("scopes") != values:
        raise ValueError("Save recovery manifest does not match the selected data")
    folder = record_path.parent
    if record.get("status") not in ("writing", "rolling_back"):
        raise ValueError("This save transaction does not require recovery")
    rows = record["before"]
    identities = [(r["scope"], r["relative"]) for r in rows]
    if len(set(identities)) != len(identities):
        raise ValueError("Duplicate save recovery entries")
    for row in rows:
        source_path(values, row)
        backup = checked(folder, "snapshot/" + row["scope"] + "/" + row["relative"])
        if digest(backup) != row["sha256"]:
            raise ValueError("The original save snapshot failed verification")
    current = inventory(values)
    old = {(r["scope"], r["relative"]): r for r in rows}
    current_by_path = {(r["scope"], r["relative"]): r for r in current}
    evidence_id = uuid.uuid4().hex

    interrupted = []
    for row in current:
        if old.get((row["scope"], row["relative"]), {}).get("sha256") == row["sha256"]:
            continue
        target = checked(
            folder,
            "interrupted-state/"
            + evidence_id
            + "/"
            + row["scope"]
            + "/"
            + row["relative"],
        )
        copy_verified(source_path(values, row), target, row["sha256"])
        interrupted.append(row)
    record["status"] = "rolling_back"
    record["reason"] = reason
    record.setdefault("preserved_interrupted_states", []).append(
        dict(id=evidence_id, files=interrupted)
    )
    write_json(record_path, record)
    for row in rows:
        if current_by_path.get((row["scope"], row["relative"])) == row:
            continue
        target = io_path(source_path(values, row))
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + ".restore-" + uuid.uuid4().hex)
        copy_verified(
            checked(folder, "snapshot/" + row["scope"] + "/" + row["relative"]),
            temporary,
            row["sha256"],
        )
        os.replace(temporary, target)
    for row in current:
        if (row["scope"], row["relative"]) not in old:
            target = source_path(values, row)

            if digest(target) != row["sha256"]:
                raise ValueError(
                    "A concurrent writer changed a new save during recovery"
                )
            io_path(target).unlink()
    if inventory(values) != rows:
        raise ValueError("Restored saves differ from the original snapshot")
    record["status"] = "rolled_back"
    write_json(record_path, record)
    return dict(
        status="rolled_back",
        manifest=str(record_path),
        preserved_changed_files=len(interrupted),
    )


def run(
    values, backup_parent, writer, *, label, before_write=None, retain_committed=True
):
    values = scopes(values)
    backup_parent = Path(backup_parent).absolute()
    if backup_parent.resolve() != backup_parent:
        raise ValueError("Linked backup directory refused")
    if any(backup_parent.is_relative_to(Path(s["path"])) for s in values):
        raise ValueError("Migration backups must be outside all data scopes")
    with locked(backup_parent):
        if before_write is not None:
            before_write()
        folder = checked(backup_parent, uuid.uuid4().hex)
        io_path(folder).mkdir()
        manifest = folder / "migration.json"
        before = inventory(values)
        record = dict(
            schema=1, label=label, scopes=values, before=before, status="preparing"
        )
        write_json(manifest, record)
        for row in before:
            copy_verified(
                source_path(values, row),
                checked(folder, "snapshot/" + row["scope"] + "/" + row["relative"]),
                row["sha256"],
            )
        if inventory(values) != before:
            raise ValueError("Save data changed while preparing migration")
        record["status"] = "writing"
        write_json(manifest, record)
        try:
            result = writer()
            record["after"] = inventory(values)
            record["status"] = "committed"
            write_json(manifest, record)
        except BaseException as exc:
            restore(manifest, values, reason=type(exc).__name__)
            raise
        if not retain_committed:
            try:
                if (
                    checked(backup_parent, folder.name).resolve().parent
                    != backup_parent
                ):
                    raise ValueError("Committed backup left the recovery directory")
                # A short recovery folder can contain much longer cat history
                # paths. Use the same Windows path form we used to copy them.
                shutil.rmtree(io_path(folder))
            except (OSError, ValueError):
                logger.warning(
                    "Committed save snapshot could not be removed: %s",
                    folder,
                    exc_info=True,
                )
        return dict(
            status="committed",
            manifest=str(manifest),
            before_files=len(before),
            after_files=len(record["after"]),
            result=result,
        )
