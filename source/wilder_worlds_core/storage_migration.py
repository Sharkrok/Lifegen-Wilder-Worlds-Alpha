"""Copy explicitly selected legacy sidecars without overwriting either location."""
import hashlib
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_path(root, name):
    root = Path(root).resolve()
    if not name or Path(name).name != name or '/' in name or '\\' in name or ':' in name or name in ('.', '..'):
        raise ValueError('Sidecar names must be plain filenames')
    path = root / name
    if path.is_symlink() or path.resolve().parent != root:
        raise ValueError('Linked sidecar refused')
    return path


def plan(source, destination, names):
    """Hash current data and report conflicts; a plan never changes files."""
    rows = []
    for name in sorted(set(names)):
        old, new = checked_path(source, name), checked_path(destination, name)
        if not old.is_file():
            rows.append({'name': name, 'status': 'missing_source'})
            continue
        expected = digest(old.read_bytes())
        state = 'copy'
        if new.exists():
            state = 'already_present' if new.is_file() and digest(new.read_bytes()) == expected else 'conflict'
        rows.append({'name': name, 'status': state, 'source_sha256': expected})
    return rows


def copy_verified(source, destination, rows):
    """Apply a reviewed plan, refusing stale sources and conflicting destinations.

    Callers must stop all writers before planning/applying, and switch every
    consumer together after this returns successfully.
    Existing destination files and original source files are never overwritten.
    """
    if any(row['status'] in ('conflict', 'missing_source') for row in rows):
        raise ValueError('Migration has missing sources or destination conflicts')
    payloads = []
    for row in rows:
        if row['status'] not in ('copy', 'already_present'):
            raise ValueError('Unknown migration status')
        old, new = checked_path(source, row['name']), checked_path(destination, row['name'])
        data = old.read_bytes()
        if digest(data) != row['source_sha256']:
            raise ValueError('Source changed after migration planning')
        if new.exists():
            if not new.is_file() or digest(new.read_bytes()) != row['source_sha256']:
                raise ValueError('Destination changed after migration planning')
        else:
            payloads.append((new, data))
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for path, data in payloads:
            # Exclusive creation also refuses another writer appearing after preflight.
            with path.open('xb') as stream:
                created.append(path)
                stream.write(data)
            if digest(path.read_bytes()) != digest(data):
                raise OSError('Copied sidecar failed verification')
        for row in rows:
            old = checked_path(source, row['name'])
            if digest(old.read_bytes()) != row['source_sha256']:
                raise ValueError('Source changed during migration')
    except BaseException:
        for path in reversed(created):
            path.unlink()
        raise
    return {'copied': [p.name for p in created], 'sources_preserved': True}
