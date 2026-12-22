"""First-save weekly migration and recovery through the native save writers."""
from functools import wraps
import json
from pathlib import Path
from . import activation
from wilder_worlds_core import save_transaction as transaction

def selected_name():
    from scripts.game_structure.game.switches import Switch, switch_get_value
    values = switch_get_value(Switch.clan_list)
    value = values[0] if values else switch_get_value(Switch.clan_name)
    return transaction.plain_name(value)

def locations(name):
    from scripts.housekeeping.datadir import get_save_dir
    from wilder_worlds_core.storage_paths import data_root
    root = Path(get_save_dir()).resolve()
    name = transaction.plain_name(name)
    values = transaction.scopes([dict(name='clan', path=str(root / name), directory=True), dict(name='metadata', path=str(root / (name + 'clan.json')), directory=False), dict(name='sidecars', path=str(data_root()), directory=True)])
    return (values, root.parent / 'weekly-update-backups')

def recover_pending(name):
    values, parent = locations(name)
    recovered = []
    if not parent.exists():
        return recovered
    with transaction.locked(parent):
        for folder in sorted(parent.iterdir()):
            if not folder.is_dir() or len(folder.name) != 32 or any((c not in '0123456789abcdef' for c in folder.name)):
                continue
            manifest = transaction.checked(parent, folder.name + '/migration.json')
            if not manifest.is_file():
                continue
            record = json.loads(manifest.read_text(encoding='utf-8'))
            label = record.get('label')
            if not isinstance(label, str) or not label.startswith('weekly-first-save:'):
                continue
            recovery_name = transaction.plain_name(label.removeprefix('weekly-first-save:'))
            recovery_values, recovery_parent = locations(recovery_name)
            if recovery_parent != parent:
                raise ValueError('A migration journal changed its backup directory')
            if record.get('status') in ('writing', 'rolling_back'):
                recovered.append(transaction.restore(manifest, recovery_values))
    return recovered

def save_native(game):
    from scripts.cat.cats import Cat
    from scripts.cat.save_load import save_cats
    save_cats(game.clan.name, Cat, game)
    game.clan.save_clan()
    game.clan.save_pregnancy(game.clan)
    game.save_events()

def ensure_active(game, *, load_events=None):
    if not isinstance(getattr(game, '_ww_weekly_release', None), activation.ReleaseContract):
        raise ValueError('Production migration requires a configured release')
    if getattr(game, '_ww_weekly_migration_failed', False):
        raise ValueError('Reload the Clan after the failed weekly migration before continuing')
    from wilder_worlds_core.feature_routes import available as feature_available
    from scripts.housekeeping.datadir import get_save_dir
    campaign_needed = getattr(game.clan, '_ww_campaign_checkpoint', None) is not None or (Path(get_save_dir()) / game.clan.name / 'campaign.json').is_file()
    if campaign_needed and (not feature_available('campaign.activate')):
        raise ValueError('Campaign data has been kept. The matching Campaign feature is required to continue this save.')
    if getattr(game, '_ww_weekly_active_clan_id', None) == id(game.clan):
        return load_events() if load_events else None
    from scripts.cat.cats import Cat
    from .localization import require_supported
    require_supported()
    values, parent = locations(game.clan.name)
    from wilder_worlds_core.first_save import is_creating
    creating = is_creating(values[0]['path'])
    preflight = activation.prepare(game, Cat.all_cats)
    first = any((change.owner is not game for change in preflight.changes))
    plans = []

    def activate():
        result = load_events() if load_events else None
        plan = activation.prepare(game, Cat.all_cats)
        plans.append(plan)
        plan.commit()
        if getattr(game, '_ww_weekly_campaign_active_clan_id', None) != id(game.clan):
            checkpoint = getattr(game.clan, '_ww_campaign_checkpoint', None)
            campaign_folder = None
            if checkpoint is None:
                try:
                    from scripts.housekeeping.datadir import get_save_dir
                    campaign_folder = Path(get_save_dir()) / game.clan.name
                except ModuleNotFoundError:
                    pass
            if checkpoint is not None or (campaign_folder is not None and (campaign_folder / 'campaign.json').is_file()):
                from wilder_worlds_core.feature_routes import dispatch
                dispatch('campaign.activate')
                game._ww_weekly_campaign_active_clan_id = id(game.clan)
        if first and not creating and Path(values[1]['path']).is_file():
            save_native(game)
        return result
    try:
        if first and not creating and Path(values[1]['path']).is_file():
            receipt = transaction.run(values, parent, activate, label='weekly-first-save:' + game.clan.name)
            game._ww_weekly_migration_receipt = receipt
            return receipt['result']
        return activate()
    except BaseException:
        for plan in reversed(plans):
            plan.rollback()
        game._ww_weekly_migration_failed = True
        raise

def install_game(game, contract):
    activation.configure(game, contract)
    original = game.load_events

    @wraps(original)
    def load():
        return ensure_active(game, load_events=original)
    game.load_events = load

def rebuild_outside_index(owner):
    planned = {}
    for identifier, cat in owner.all_cats.items():
        if identifier != cat.ID:
            raise ValueError('Loaded cat registry identity needs review')
        if cat.dead or cat.faded:
            continue
        group = cat.status.group_ID
        if group is None:
            if not cat.status.is_outsider:
                raise ValueError('Loaded Clan cat affiliation needs review')
            planned[identifier] = cat
            continue
        if not isinstance(group, str) or not group:
            raise ValueError('Loaded cat affiliation needs review')
        if group != '1':
            planned[identifier] = cat
    owner.outside_cats.clear()
    owner.outside_cats.update(planned)

def install_loaders(owner, game):
    original = owner.load_cats

    @wraps(original)
    def load(*args, **kwargs):
        from scripts.housekeeping.datadir import get_save_dir
        from wilder_worlds_core import manual_save, optional_save_policies

        name = selected_name()
        manual_save.recover(get_save_dir(), name)
        optional_save_policies.before_load(game, locations(name)[0])
        recover_pending(name)
        game._ww_weekly_health_enabled = False
        game._ww_weekly_loop_enabled = False
        game._ww_weekly_active_clan_id = None
        game._ww_weekly_campaign_active_clan_id = None
        game._ww_weekly_turn_failed = False
        game._ww_weekly_migration_failed = False
        game._ww_weekly_turn_processing = False
        game._ww_weekly_health_processing = False
        game._ww_weekly_health_selection = None
        game._ww_pending_acute = []
        game._ww_acute_scan_needed = True
        game._ww_acute_scanned_clan_id = None
        game._ww_acute_boundary_failed = False
        result = original(*args, **kwargs)
        from scripts.cat.cats import Cat
        rebuild_outside_index(Cat)
        game._ww_manual_save_failed = False
        return result
    owner.load_cats = load
_ww_policy_core_ensure_active = ensure_active

@wraps(_ww_policy_core_ensure_active)
def ensure_active(game, *, load_events=None):
    from wilder_worlds_core import optional_save_policies
    values, _ = locations(game.clan.name)
    optional_save_policies.validate_loaded(game, values)
    result = _ww_policy_core_ensure_active(game, load_events=load_events)
    optional_save_policies.after_activation(game, values, lambda: save_native(game))
    return result
