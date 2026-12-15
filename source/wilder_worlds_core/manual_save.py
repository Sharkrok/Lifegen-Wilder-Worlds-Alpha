import json
from pathlib import Path
from . import save_transaction

class ReloadRequired(RuntimeError):

    def __init__(self):
        super().__init__('The save did not finish. Choose Continue to reload the last completed save. Changes since that save will be lost.')

def locations(root, name):
    name = save_transaction.plain_name(name)
    root = Path(root).absolute()
    paths = {'clan': name, 'header': name + 'clan.json', 'header_pending': name + 'clan.json.tmp', 'legacy_header': name + 'clan.txt'}
    values = [dict(name=scope, path=save_transaction.checked(root, path), directory=scope == 'clan') for scope, path in paths.items()]
    parent = save_transaction.checked(root.parent, 'clan-save-recovery/' + name)
    return (values, parent)

def pending(parent):
    records = []
    for folder in parent.iterdir():
        if len(folder.name) != 32 or any((c not in '0123456789abcdef' for c in folder.name)):
            continue
        manifest = save_transaction.checked(parent, folder.name + '/migration.json')
        if not manifest.is_file():
            continue
        record = json.loads(manifest.read_text(encoding='utf-8'))
        if record.get('status') in ('writing', 'rolling_back'):
            records.append(manifest)
    if len(records) > 1:
        raise ValueError('More than one interrupted save needs recovery for this Clan.')
    return records

def recover(root, name):
    values, parent = locations(root, name)
    if parent.exists():
        with save_transaction.locked(parent):
            for manifest in pending(parent):
                save_transaction.restore(manifest, values, reason='interrupted Clan save')

def write(game, name, root, writer):
    if game.clan is None or game.clan.name != name or getattr(game, '_ww_manual_save_failed', False):
        raise ReloadRequired()
    values, parent = locations(root, name)
    started = False

    def refuse_pending():
        if pending(parent):
            raise ReloadRequired()

    def write_clan():
        nonlocal started
        started = True
        return writer()
    try:
        save_transaction.run(values, parent, write_clan, label='manual-save:' + name, before_write=refuse_pending, retain_committed=False)
    except Exception as exc:
        if started or isinstance(exc, ReloadRequired):
            game._ww_manual_save_failed = True
            if not isinstance(exc, ReloadRequired):
                raise ReloadRequired() from exc
        raise

def write_clan(game, name, save_cats, *, autosave=False):
    from expansions.the_warriors_path.activity_native import save_guard
    save_guard()
    from scripts.cat.cats import Cat
    from scripts.housekeeping.datadir import get_save_dir

    def native_writers():
        save_cats(name, Cat, game)
        game.clan.save_clan()
        game.save_events()
    try:
        write(game, name, get_save_dir(), native_writers)
    except ReloadRequired:
        raise
    except (OSError, RuntimeError, ValueError) as exc:
        if not autosave:
            raise
        game._ww_manual_save_failed = True
        raise ReloadRequired() from exc

def reload_before_continue(game):
    if not getattr(game, '_ww_manual_save_failed', False):
        return False
    from scripts.game_structure.game.switches import Switch, switch_set_value
    switch_set_value(Switch.switch_clan, True)
    return True
