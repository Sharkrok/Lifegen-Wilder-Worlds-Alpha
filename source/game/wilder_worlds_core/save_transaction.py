from contextlib import contextmanager
import hashlib
import json
import logging
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import threading
import time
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


def direct_path(value):
    # A short Windows name and its full spelling can point at the same
    # folder. Check the path for links before expanding the existing part.
    path = Path(value).absolute()
    if ".." in path.parts:
        raise ValueError("Save migration scopes must be direct absolute paths")

    existing = None
    for entry in (path, *path.parents):
        try:
            info = io_path(entry).lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or (
            os.name == "nt"
            and getattr(info, "st_reparse_tag", 0) == stat.IO_REPARSE_TAG_MOUNT_POINT
        ):
            raise ValueError("Linked save paths require review")
        if existing is None:
            existing = entry

    if existing is None:
        raise ValueError("The drive containing your saves is unavailable.")
    # The Clan folder and its metadata need not exist on the first save.
    return existing.resolve(strict=True) / path.relative_to(existing)


def scopes(values):
    result = []
    for value in values:
        name = plain_name(value["name"])
        path = direct_path(value["path"])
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


def _inventory_files(scope, root, directory, names, batch):
    for name in names:
        relative = (directory / name).relative_to(root).as_posix()
        path = checked(root, relative)
        batch.append(dict(scope=scope, relative=relative, sha256=digest(path)))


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
            directory = Path(current)
            # Validate every directory before allowing the walk to descend.
            for name in directories:
                checked(root, (directory / name).relative_to(root).as_posix())
            if len(files) < 48:
                _inventory_files(scope["name"], root, directory, files, result)
                continue
            # Keep the three independent reads of the save. Parallelise only
            # within this directory, with a private result list for each job.
            batches = []
            with file_batch(workers=4) as schedule:
                for start in range(0, len(files), 16):
                    batch = []
                    batches.append(batch)
                    schedule(_inventory_files, scope["name"], root, directory,
                             files[start:start + 16], batch)
            for batch in batches:
                result.extend(batch)
    return sorted(result, key=lambda row: (row["scope"], row["relative"]))


def source_path(values, row):
    scope = next(v for v in values if v["name"] == row["scope"])
    root = Path(scope["path"])
    if not scope["directory"]:
        if row["relative"] != "value":
            raise ValueError("Invalid metadata snapshot path")
        return root
    return checked(root, row["relative"])


def _replace(source, target):
    # Windows may still have a handle open on a freshly written backup.
    # Retry just the rename. Running the save again could advance the Clan twice.
    for delay in (0.02, 0.05, 0.1, 0.2):
        try:
            return os.replace(source, target)
        except OSError as error:
            if getattr(error, "winerror", None) not in (5, 32, 33):
                raise
            time.sleep(delay)
    os.replace(source, target)


def write_json(path, value):
    path = io_path(path)
    temporary = path.with_name(path.name + ".pending-" + uuid.uuid4().hex)
    with temporary.open("xb") as stream:
        stream.write((json.dumps(value, indent=2) + "\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())
    _replace(temporary, path)


def _pump_window():
    # A manual save runs on the display thread. Let Windows repaint while
    # the disk is busy, but leave game input for the next frame.
    if threading.current_thread() is threading.main_thread():
        pygame = sys.modules.get("pygame")
        if pygame is not None and pygame.display.get_init():
            pygame.event.pump()


@contextmanager
def file_batch(*, workers=12, consume=None):
    """Run bounded file jobs and consume results in order on the caller's thread."""
    from concurrent.futures import ThreadPoolExecutor, wait
    from collections import deque

    pending = deque()

    def finish_one():
        job = pending.popleft()
        _pump_window()
        while not job.done():
            wait((job,), timeout=0.08)
            if not job.done():
                _pump_window()
        result = job.result()
        if consume is not None:
            consume(result)

    def schedule(callback, *args):
        if len(pending) >= 24:
            finish_one()
        pending.append(pool.submit(callback, *args))

    # All disk writes must stop before the surrounding transaction can
    # compare files or put the original save back after an error.
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="ClanSave") as pool:
        try:
            yield schedule
            while pending:
                finish_one()
        finally:
            for job in pending:
                job.cancel()


@contextmanager
def cat_files(writer, encode, relationships=None):
    stale = set(relationships.glob("*.json")) if relationships is not None else set()

    def write_changed(path, text):
        try:
            previous = io_path(path).read_bytes()
        except FileNotFoundError:
            pass
        else:
            if previous == text.replace("\n", os.linesep).encode("utf-8"):
                return
        writer(path, text)

    with file_batch() as schedule:
        def save_file(path, record):
            # Relationships and histories can change as we move to the next
            # cat. Only send the finished text to the disk workers.
            text = record if type(record) is str else encode(record, indent=4)
            stale.discard(Path(path))
            schedule(write_changed, path, text)

        yield save_file
    for path in stale:
        io_path(path).unlink()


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


def _save_snapshot(folder, values, rows):
    from zipfile import ZipFile

    # Only the caller writes to the archive. Keep at most 24 small reads
    # in flight and stream larger files, including unrecognized save data.
    limit = 256 * 1024

    def read_entry(index, row):
        source = io_path(source_path(values, row))
        with source.open("rb") as handle:
            payload = handle.read(limit + 1)
        return str(index), source, payload if len(payload) <= limit else None

    def append_entry(entry):
        name, source, payload = entry
        if payload is None:
            archive.write(source, name)
        else:
            archive.writestr(name, payload)

    # Manual saves discard the backup on success. One uncompressed file
    # lets the disk commit the whole snapshot in a single flush.
    path = io_path(checked(folder, "snapshot.zip"))
    with path.open("xb") as stream:
        with ZipFile(stream, "w") as archive, file_batch(workers=4, consume=append_entry) as schedule:
            for index, row in enumerate(rows):
                schedule(read_entry, index, row)
        stream.flush()
        os.fsync(stream.fileno())
    with ZipFile(path) as archive:
        for index, row in enumerate(rows):
            with archive.open(str(index)) as saved:
                if hashlib.file_digest(saved, "sha256").hexdigest() != row["sha256"]:
                    raise ValueError("Save data changed while preparing the Clan backup")


def _open_snapshot(folder, values, rows):
    from zipfile import ZIP_STORED, ZipFile

    snapshot = checked(folder, "snapshot")
    if io_path(snapshot).exists():
        return
    # Recovery can be interrupted too. Publish a complete directory only
    # after all files have been read. The normal recovery checks follow.
    scratch = checked(folder, "unpacking-" + uuid.uuid4().hex)
    io_path(scratch).mkdir()
    with ZipFile(io_path(checked(folder, "snapshot.zip"))) as archive:
        if len(archive.infolist()) != len(rows):
            raise ValueError("Incomplete Clan backup")
        for index, row in enumerate(rows):
            source_path(values, row)
            path = io_path(checked(scratch, row["scope"] + "/" + row["relative"]))
            path.parent.mkdir(parents=True, exist_ok=True)
            entry = archive.getinfo(str(index))
            if entry.compress_type != ZIP_STORED:
                raise ValueError("Unexpected Clan backup format")
            with archive.open(entry) as saved, path.open("xb") as target:
                shutil.copyfileobj(saved, target)
                target.flush()
                os.fsync(target.fileno())
    _replace(io_path(scratch), io_path(snapshot))


def restore(record_path, expected_scopes, *, reason="interrupted migration"):
    record_path = direct_path(record_path)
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
    if record.get("snapshot") == "zip":
        _open_snapshot(folder, values, rows)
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
        _replace(temporary, target)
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
    backup_parent = direct_path(backup_parent)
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
        if not retain_committed and label.startswith("manual-save:") and len(before) >= 16:
            _save_snapshot(folder, values, before)
            record["snapshot"] = "zip"
        else:
            with file_batch() as schedule:
                for row in before:
                    schedule(
                        copy_verified,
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
