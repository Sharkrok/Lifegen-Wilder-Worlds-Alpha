"""Whole-save staging and commit; playable compatibility requires a native adapter."""
from dataclasses import dataclass
from pathlib import Path
import hashlib, json, os, re, shutil, uuid
MAX_FILE = 64 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def name(value):
    if not isinstance(value, str) or not re.fullmatch('[\\w -]{1,80}', value) or value in ('.', '..'):
        raise ValueError('The save identity is unsupported.')
    return value

def direct(path):
    path = Path(path).absolute()
    if path.resolve() != path or any((p.is_symlink() or getattr(p, 'is_junction', lambda: False)() for p in (path, *path.parents))):
        raise ValueError('Linked save locations require a separate import review.')
    return path

def decode(data):

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError('A save record has duplicate fields.')
            result[key] = value
        return result
    return json.loads(data.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=lambda value: (_ for _ in ()).throw(ValueError('A save record has an invalid number.')))

def files(root, save_id, *, require_header=True):
    root = direct(root)
    name(save_id)
    header = direct(root / (save_id + 'clan.json'))
    folder = direct(root / save_id)
    if require_header and (not header.is_file()) or not folder.is_dir():
        raise ValueError('The complete Clan header and folder are required.')
    paths = [header] if header.is_file() else []
    total = 0
    def unreadable(error):
        raise ValueError('A save folder could not be read completely.') from error
    for current, dirs, names in os.walk(folder, followlinks=False, onerror=unreadable):
        for entry in dirs + names:
            direct(Path(current) / entry)
        paths.extend((Path(current) / entry for entry in names))
    result = []
    for path in sorted(paths):
        if not path.is_file():
            raise ValueError('A save entry is not a regular file.')
        size = path.stat().st_size
        total += size
        if size > MAX_FILE or total > MAX_TOTAL:
            raise ValueError('This save exceeds the supported import size.')
        raw = path.read_bytes()
        if len(raw) != size:
            raise ValueError('A source file changed during import review.')
        result.append(dict(path=path.relative_to(root).as_posix(), size=size, sha256=digest(raw)))
    return result

@dataclass(frozen=True)
class Review:
    source_root: str
    source_id: str
    destination_root: str
    destination_id: str
    inventory: tuple
    format: int
    clan_name: str
    cat_ids: tuple
    source_kind: str = 'lifegen'

def _review(source_root, source_id, destination_root, *, destination_id=None, source_kind, copy_profile=None):
    """Read and fingerprint all records; this does not certify playable compatibility."""
    if source_kind not in ('lifegen', 'wilder-worlds-copy'):
        raise ValueError('Unsupported source save flow')
    source = direct(source_root)
    destination = direct(destination_root)
    source_id = name(source_id)
    prefix = 'WW' if source_kind == 'wilder-worlds-copy' else 'Imported'
    destination_id = name(destination_id or prefix + uuid.uuid4().hex[:16])
    if destination_id == source_id:
        raise ValueError('The imported copy needs a separate save identity.')
    if destination == source:
        if source_kind != 'wilder-worlds-copy':
            raise ValueError('Source and destination save roots must be separate.')
    elif source.is_relative_to(destination) or destination.is_relative_to(source):
        raise ValueError('Source and destination save roots must be separate.')
    if (destination / destination_id).exists() or (destination / (destination_id + 'clan.json')).exists():
        raise ValueError('The destination save identity is already in use.')
    if source_kind == 'wilder-worlds-copy' and (source / source_id / 'campaign.json').exists():
        raise ValueError('Campaign saves require their matching copy flow.')
    inventory = files(source, source_id)
    header = decode((source / (source_id + 'clan.json')).read_bytes())
    if not isinstance(header, dict) or header.get('clanname') != source_id or type(header.get('version_name')) is not int or (header['version_name'] != 4):
        raise ValueError('A matching native format-four Clan record is required; other formats need their own adapter.')
    if source_kind == 'lifegen':
        if '_ww_campaign' in header or any((k.startswith('ww_') for k in header)):
            raise ValueError('This is already a Wilder Worlds save and needs its own copy flow.')
    else:
        if any((key.startswith('_ww_campaign') for key in header)):
            raise ValueError('Campaign saves require their matching copy flow.')
        if not any((key.startswith('ww_') for key in header)):
            raise ValueError('Use the LifeGen import flow for an unmodified native save.')
        if copy_profile is not None:
            from wilder_worlds_core.save_selection import require_match
            require_match(source / source_id, copy_profile, decode)
    if header.get('displayname') is not None and (not isinstance(header['displayname'], str)):
        raise ValueError('The source Clan display name is invalid.')
    cats = decode((source / source_id / 'clan_cats.json').read_bytes())
    if not isinstance(cats, list) or not cats:
        raise ValueError('The source roster is missing or invalid.')
    ids = []
    for cat in cats:
        if not isinstance(cat, dict) or not isinstance(cat.get('ID'), str) or (not re.fullmatch('[\\w-]{1,80}', cat['ID'])) or (cat['ID'] in ids):
            raise ValueError('The source roster contains invalid or duplicate cat identities.')
        ids.append(cat['ID'])
    if header.get('your_cat') not in ids:
        raise ValueError('The saved player cat is not present in the roster.')
    for row in inventory:
        if row['path'].endswith('.json'):
            decode((source / row['path']).read_bytes())
    if files(source, source_id) != inventory:
        raise ValueError('The source changed during import review.')
    return Review(str(source), source_id, str(destination), destination_id, tuple(inventory), 4, str(header.get('displayname') or source_id), tuple(ids), source_kind=source_kind)

def write_json(path, value):
    temporary = path.with_name('.' + uuid.uuid4().hex[:16])
    with temporary.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)

def verify_source(plan):
    if files(Path(plan.source_root), plan.source_id) != list(plan.inventory):
        raise ValueError('The source changed after review. Review it again.')

def stage(plan):
    """Retain a complete original and a separate mutable working copy, unpublished."""
    verify_source(plan)
    destination = direct(plan.destination_root)
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / plan.destination_id).exists() or (destination / (plan.destination_id + 'clan.json')).exists():
        raise ValueError('The destination changed after review.')
    area = destination / ('.import-' + uuid.uuid4().hex[:16])
    area.mkdir()
    write_json(area / 'transaction.json', dict(schema=1, status='copying', destination_id=plan.destination_id, source_id=plan.source_id, inventory=list(plan.inventory), source_kind=plan.source_kind))
    original = area / 'original'
    working = area / 'working'
    original.mkdir()
    working.mkdir()
    try:
        for row in plan.inventory:
            raw = (Path(plan.source_root) / row['path']).read_bytes()
            if digest(raw) != row['sha256']:
                raise ValueError('The source changed during copying.')
            path = original / row['path']
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
        if files(original, plan.source_id) != list(plan.inventory):
            raise ValueError('The retained original copy differs from the source.')
        shutil.copytree(original / plan.source_id, working / plan.destination_id)
        header = decode((original / (plan.source_id + 'clan.json')).read_bytes())
        header['clanname'] = plan.destination_id
        header['displayname'] = plan.clan_name
        write_json(working / (plan.destination_id + 'clan.json'), header)
        verify_source(plan)
        write_json(area / 'transaction.json', dict(schema=1, status='awaiting_native_validation', destination_id=plan.destination_id, source_id=plan.source_id, inventory=list(plan.inventory), source_kind=plan.source_kind))
        return area
    except BaseException:
        write_json(area / 'transaction.json', dict(schema=1, status='failed_copy', destination_id=plan.destination_id, source_id=plan.source_id, inventory=list(plan.inventory), source_kind=plan.source_kind))
        raise

def commit_import(plan, area, native_validate):
    """Expose a complete copy only after a caller-supplied native adapter passes.

    The adapter must load/validate/convert only area/working, including every
    supported record and asset. Retained original bytes are not compatibility.
    """
    destination = direct(plan.destination_root)
    area = direct(area)
    if area.parent != destination or not area.name.startswith('.import-'):
        raise ValueError('Invalid import transaction location.')
    transaction = decode((area / 'transaction.json').read_bytes())
    if transaction.get('status') != 'awaiting_native_validation' or transaction.get('inventory') != list(plan.inventory) or transaction.get('destination_id') != plan.destination_id:
        raise ValueError('The import transaction changed or is not ready.')
    verify_source(plan)
    report = native_validate(area / 'working', plan.destination_id)
    if not isinstance(report, dict) or report.get('playable') is not True or report.get('preservation_verified') is not True:
        raise ValueError('Native compatibility and preservation validation did not pass.')
    if files(area / 'original', plan.source_id) != list(plan.inventory):
        raise ValueError('The retained originals changed during validation.')
    verify_source(plan)
    folder = destination / plan.destination_id
    header = destination / (plan.destination_id + 'clan.json')
    if folder.exists() or header.exists():
        raise ValueError('The destination save identity is already in use.')
    working = area / 'working'
    checked_inventory = files(working, plan.destination_id)
    if 'destination_inventory' in report and checked_inventory != report['destination_inventory']:
        raise ValueError('The converted copy changed after native validation.')
    converted_header = decode((working / (plan.destination_id + 'clan.json')).read_bytes())
    converted_cats = decode((working / plan.destination_id / 'clan_cats.json').read_bytes())
    if not isinstance(converted_header, dict) or converted_header.get('clanname') != plan.destination_id or (not isinstance(converted_cats, list)) or (len(converted_cats) != len(plan.cat_ids)) or any((not isinstance(cat, dict) or not isinstance(cat.get('ID'), str) for cat in converted_cats)) or (sorted((cat['ID'] for cat in converted_cats)) != sorted(plan.cat_ids)):
        raise ValueError('Native conversion changed the import identity or cat identities.')
    lock = destination / ('.import-lock-' + plan.destination_id)
    moved = False
    registered = False
    held = lock.open('x')
    try:
        held.write(json.dumps(dict(pid=os.getpid(), destination_id=plan.destination_id)))
        held.flush()
        os.fsync(held.fileno())
        if folder.exists() or header.exists():
            raise ValueError('The destination changed before commit.')
        transaction.update(status='committing', native_report=report)
        write_json(area / 'transaction.json', transaction)
        os.rename(working / plan.destination_id, folder)
        moved = True
        os.link(working / (plan.destination_id + 'clan.json'), header)
        registered = True
        (working / (plan.destination_id + 'clan.json')).unlink()
    except BaseException:
        if moved and (not registered):
            os.rename(folder, working / plan.destination_id)
            transaction['status'] = 'awaiting_native_validation'
            write_json(area / 'transaction.json', transaction)
        raise
    finally:
        held.close()
        lock.unlink(missing_ok=True)
    transaction['status'] = 'committed'
    receipt_warning = None
    try:
        write_json(area / 'transaction.json', transaction)
    except OSError:
        receipt_warning = 'The complete imported save exists, but the transaction receipt needs recovery.'
    return dict(save_id=plan.destination_id, original_archive=str(area / 'original'), report=report, receipt_warning=receipt_warning)

def review(source_root, source_id, destination_root, *, destination_id=None):
    return _review(source_root, source_id, destination_root, destination_id=destination_id, source_kind='lifegen')

def review_wilder_worlds_copy(source_root, source_id, destination_root, *, destination_id=None, copy_profile=None):
    return _review(source_root, source_id, destination_root, destination_id=destination_id,
                   source_kind='wilder-worlds-copy', copy_profile=copy_profile)

def commit_wilder_worlds_copy(plan, area, native_validate):
    if plan.source_kind != 'wilder-worlds-copy':
        raise ValueError('This is not a reviewed Wilder Worlds copy plan')
    return commit_import(plan, area, native_validate)
