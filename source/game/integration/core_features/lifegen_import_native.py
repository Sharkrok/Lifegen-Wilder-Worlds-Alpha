"""Convert and re-load only staged copies through separate native processes."""
from datetime import datetime, timezone
from pathlib import Path
import json, os, shutil, subprocess, uuid
from . import lifegen_import as transfer

def rejection_message(report):
    """Give the player bounded compatibility facts, without private tracebacks."""

    def label(value):
        return ''.join((char for char in str(value) if ord(char) >= 32))[:100]
    details = []
    for row in report.get('unknown_cat_fields', [])[:3]:
        if isinstance(row, dict):
            details.append('Cat ' + label(row.get('cat', 'unknown')) + ': unsupported field ' + label(row.get('field', 'unknown')) + '.')
    for field in report.get('unknown_clan_fields', [])[:max(0, 3 - len(details))]:
        details.append('Unsupported Clan field: ' + label(field) + '.')
    for field in report.get('unknown_clan_settings_fields', [])[:max(0, 3 - len(details))]:
        details.append('Unsupported Clan setting: ' + label(field) + '.')
    for field in report.get('unknown_event_fields', []):
        if len(details) >= 3:
            break
        parts = str(field).split('.')
        context = 'Saved event'
        if len(parts) > 1 and parts[0] == 'events' and parts[1].isdecimal():
            context = 'Event ' + str(int(parts[1]) + 1)
            parts = parts[2:]
        elif len(parts) > 1 and parts[0] == 'archive':
            if len(parts[1]) == 12 and all((char in '0123456789abcdef' for char in parts[1])):
                context = 'Retained event'
                parts = parts[2:]
            else:
                context = 'Event archive'
                parts = parts[1:]
        value = '.'.join(parts)
        if value == 'unsupported-record':
            message = context + ': unsupported record.'
        elif value.startswith('cat_dict.'):
            message = context + ': unavailable participant for role ' + label(value.removeprefix('cat_dict.')) + '.'
        else:
            message = context + ': unsupported field ' + label(value) + '.'
        if message not in details:
            details.append(message)
    for relative in report.get('unsupported_files', [])[:max(0, 3 - len(details))]:
        path = Path(str(relative))
        if not path.is_absolute() and '..' not in path.parts:
            details.append('Unsupported save file: ' + label(relative) + '.')
    if not details:
        for row in report.get('cat_differences', [])[:3]:
            if isinstance(row, dict):
                details.append('Cat ' + label(row.get('cat', 'unknown')) + ': ' + label(row.get('field') or 'saved record') + ' would change.')
    return ' '.join([str(report.get('error') or 'Native import validation failed.')[:240], *details])

def worker(executable, data, save_id, mode, *, source_kind='lifegen'):
    env = dict(os.environ)
    for key in list(env):
        if key.startswith('WW_CORE_') or key.startswith('WW_CONTRIBUTOR_'):
            env.pop(key)
    env.update(WW_CONTRIBUTOR_CHECK_ROOT=str(data), WW_CORE_IMPORT_WORKER_ID=save_id, WW_CORE_IMPORT_VALIDATE_MODE=mode, WW_CORE_IMPORT_SOURCE_KIND=source_kind)
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    with (data / 'worker.log').open('w', encoding='utf-8') as log:
        from wilder_worlds_core.copy_worker import command
        process = subprocess.Popen(command(executable, env), env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        try:
            process.wait(timeout=600)
        except subprocess.TimeoutExpired:
            process.terminate()
            process.wait(timeout=30)
            raise ValueError('Native import validation timed out. The isolated copy was retained.')
    path = data / 'native-import-validation.json'
    if not path.is_file():
        raise ValueError('The native validator did not return a report. The isolated copy was retained.')
    report = transfer.decode(path.read_bytes())
    if process.returncode or report.get('error'):
        raise ValueError(rejection_message(report))
    return report

def validate(working, save_id, *, executable):
    working = transfer.direct(working)
    save_id = transfer.name(save_id)
    area = working.parent
    run = area / 'v'
    run.mkdir()
    transaction = transfer.decode((area / 'transaction.json').read_bytes())
    source_id = transfer.name(transaction['source_id'])
    source_kind = transaction.get('source_kind', 'lifegen')
    if source_kind not in ('lifegen', 'wilder-worlds-copy'):
        raise ValueError('Unsupported native save validation flow.')
    original = area / 'original'
    if transfer.files(original, source_id) != transaction['inventory']:
        raise ValueError('The retained original changed before native validation.')
    from wilder_worlds_core.import_origin import previous_origins as _ww_previous_origins
    prior_origins = _ww_previous_origins(original / source_id, source_id)
    convert = run / 'c'
    convert.mkdir()
    shutil.copytree(original, convert / 'saves')
    native_saves = convert / 'saves'
    os.rename(native_saves / source_id, native_saves / save_id)
    source = transfer.decode((native_saves / (source_id + 'clan.json')).read_bytes())
    from wilder_worlds_core.copy_identity import census
    copied_census = source_kind == 'wilder-worlds-copy' and census(source, source_id, save_id)
    source['clanname'] = save_id
    source['displayname'] = source.get('displayname') or source_id
    transfer.write_json(native_saves / (save_id + 'clan.json'), source)
    (native_saves / (source_id + 'clan.json')).unlink()
    from wilder_worlds_core.copy_identity import sidecars
    copied_owners = (sidecars(native_saves / save_id, source_id, save_id, transfer.decode, transfer.write_json)
                     if source_kind == 'wilder-worlds-copy' else [])
    from wilder_worlds_core.journal_import import remap as _ww_import_journal_identity
    journal_identity = _ww_import_journal_identity(native_saves / save_id, source_id, save_id)
    from wilder_worlds_core.journal_birth_import import normalize as _ww_import_journal_birth
    journal_birth = _ww_import_journal_birth(native_saves / save_id, save_id)
    from wilder_worlds_core.journal_archives import inspect_archives as _ww_journal_archives
    archive_receipts = _ww_journal_archives(native_saves / save_id)
    transfer.write_json(convert / 'native-copy-context.json', dict(schema=1, source_id=source_id, destination_id=save_id))
    first = worker(executable, convert, save_id, 'convert', source_kind=source_kind)
    if not first.get('conversion_verified') or first.get('preservation_verified') is not True:
        raise ValueError('The native conversion did not verify preservation.')
    reload = run / 'r'
    reload.mkdir()
    shutil.copytree(convert / 'saves', reload / 'saves')
    shutil.copy2(convert / 'native-import-state.json', reload / 'native-import-state.json')
    second = worker(executable, reload, save_id, 'reload', source_kind=source_kind)
    if _ww_journal_archives(reload / 'saves' / save_id) != archive_receipts:
        raise ValueError('Native conversion changed retained journal archives')
    from wilder_worlds_core.import_profiles import require_matching_reports
    validated_profile = require_matching_reports(first, second, source_kind=source_kind)
    if second.get('playable') is not True or second.get('preservation_verified') is not True or (not second.get('reload_verified')) or (first['state_sha256'] != second.get('state_sha256')):
        raise ValueError('The converted save did not survive native reload.')
    preserved = area / 'before'
    had_working = working.exists()
    if had_working:
        os.rename(working, preserved)
    try:
        shutil.copytree(reload / 'saves', working)
    except BaseException:
        if working.exists():
            os.rename(working, area / ('partial-converted-' + uuid.uuid4().hex))
        if had_working:
            os.rename(preserved, working)
        raise
    transaction = transfer.decode((area / 'transaction.json').read_bytes())
    source_header = transfer.decode((area / 'original' / (transaction['source_id'] + 'clan.json')).read_bytes())
    origin = dict(schema=1, game='Wilder Worlds' if transaction.get('source_kind') == 'wilder-worlds-copy' else 'LifeGen', format='native save format 4', source_save_id=transaction['source_id'], source_clan_name=source_header.get('displayname') or transaction['source_id'], destination_save_id=save_id, imported_at=datetime.now(timezone.utc).isoformat(), source_inventory_sha256=transfer.digest(json.dumps(transaction['inventory'], sort_keys=True).encode()), source_kind=transaction.get('source_kind', 'lifegen'))
    if copied_census:
        origin['starting_households'] = dict(source_id=source_id, destination_id=save_id)
    if journal_birth is not None:
        origin['journal_birth_normalization'] = journal_birth
    if prior_origins:
        origin['previous_origins'] = prior_origins
    transfer.write_json(working / save_id / 'ww-import-origin.json', origin)
    return dict(playable=True, preservation_verified=True, native_reload_verified=True, state_sha256=second['state_sha256'], destination_inventory=transfer.files(working, save_id), origin=origin, runtime_profile=validated_profile, runtime_source_snapshot=first['runtime_source_snapshot'], identity_normalizations=copied_owners + ([journal_identity] if journal_identity is not None else []), journal_archives=archive_receipts, owned_identity_normalizations=first.get('owned_identity_normalizations', []), record_normalizations=[journal_birth] if journal_birth is not None else [])
