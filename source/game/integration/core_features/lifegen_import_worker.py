"""Isolated native compatibility probe; differences hold import for an adapter."""
from pathlib import Path
import json, os, traceback

def run(data):
    from scripts.game_structure import game
    from scripts.game_structure.game.switches import Switch, switch_set_value, switch_get_value
    from scripts.clan import Afterlife, clan_class
    from scripts.cat.cats import Cat
    from wilder_worlds_core.opaque_records import captured_keys
    from scripts.clan_package.settings.clan_settings import preserved_clan_setting_fields
    from integration.core_features.relationship_persistence import unknown_fields as relationship_unknown_fields
    from wilder_worlds_core.condition_records import unknown_fields as condition_unknown_fields
    from scripts.game_structure.load_cat import load_cats, version_convert
    from integration.core_features import lifegen_import as importing, cat_rendering
    from scripts.housekeeping.datadir import get_save_dir
    data = Path(data)
    save_id = importing.name(os.environ['WW_CORE_IMPORT_WORKER_ID'])
    report = dict(playable=False, preservation_verified=False, save_id=save_id, phase='native_load')
    try:
        root = Path(get_save_dir()).resolve()
        if root != data.resolve() / 'saves':
            raise ValueError('The import worker is outside its isolated data root.')
        header = importing.decode((root / (save_id + 'clan.json')).read_bytes())
        raw = importing.decode((root / save_id / 'clan_cats.json').read_bytes())
        before = importing.files(root, save_id)
        original_bytes = {row['path']: (root / row['path']).read_bytes() for row in before}
        switch_set_value(Switch.clan_list, [save_id])
        switch_set_value(Switch.clan_name, save_id)
        game.starclan, game.dark_forest = (Afterlife(), Afterlife())
        load_cats()
        version = clan_class.load_clan()
        version_convert(version)
        game.load_events()
        from .native_copy_defaults import NativeCopyDefaults, nutrition_records, retain_saved_pronouns
        same_game_copy = os.environ.get('WW_CORE_IMPORT_SOURCE_KIND') == 'wilder-worlds-copy'
        defaults = NativeCopyDefaults(game.clan) if same_game_copy else None

        def canonical(value):
            return json.loads(json.dumps(value))
        differences = []
        unknown = []
        from wilder_worlds_core.event_records import unsupported_fields as event_unsupported_fields
        unknown_events = event_unsupported_fields(root / save_id, set(Cat.all_cats), field_review=_ww_event_review(game))
        from wilder_worlds_core.nutrition_records import unknown_fields as nutrition_unknown_fields
        for identifier, fields in sorted(nutrition_unknown_fields(root / save_id).items()):
            for field in sorted(fields):
                unknown.append(dict(cat=identifier, field='nutrition.' + field))
        unknown_clan = sorted(captured_keys(game.clan, 'clan'))
        unknown_settings = sorted(preserved_clan_setting_fields())
        for record in raw:
            identifier = record['ID']
            cat = Cat.all_cats.get(identifier)
            if cat is None:
                differences.append(dict(cat=identifier, error='Cat missing after native load.'))
                continue
            current = canonical(cat.get_save_dict())
            passive = captured_keys(cat, 'cat')
            for field in sorted(condition_unknown_fields(root / save_id / 'conditions' / (identifier + '_conditions.json'))):
                unknown.append(dict(cat=identifier, field='conditions.' + field))
            for target, fields in sorted(relationship_unknown_fields(cat).items()):
                for field in sorted(fields):
                    unknown.append(dict(cat=identifier, field='relationship.' + target + '.' + field))
            for field in sorted(captured_keys(cat.skills, 'skills')):
                unknown.append(dict(cat=identifier, field='skill_dict.' + field))
            for field in sorted(captured_keys(cat.history, 'history')):
                unknown.append(dict(cat=identifier, field='history.' + field))
            for key, value in record.items():
                if key in passive or key not in current:
                    unknown.append(dict(cat=identifier, field=key))
                elif value != current[key]:
                    if key == 'pronouns' and defaults and defaults.default_pronouns_added(record, current[key]):
                        continue
                    differences.append(dict(cat=identifier, field=key, before=value, after=current[key]))
            if not cat.faded:
                cat_rendering.render_all(cat)
        faded_checks = []
        for identifier in str(header.get('faded_cats') or '').split(','):
            if not identifier:
                continue
            original = importing.decode((root / save_id / 'faded_cats' / (identifier + '.json')).read_bytes())
            before_ids = set(Cat.all_cats)
            archived = Cat.load_faded_cat(identifier)
            if not archived or set(Cat.all_cats) != before_ids:
                raise ValueError('An archived cat could not be read without registering it live.')
            observed = archived.get_save_dict(faded=True)
            known = set(observed) - set(captured_keys(archived, 'cat'))
            if set(original) - known:
                unknown.append(dict(cat=identifier, field='Unsupported archived fields: ' + ', '.join(sorted(set(original) - known))))
            for key, value in original.items():
                if key in observed and canonical(observed[key]) != value:
                    differences.append(dict(cat=identifier, field=key, before=value, after=canonical(observed[key])))
            faded_checks.append(dict(id=identifier, loaded=True, registered_live=False))
        extra = sorted(set(Cat.all_cats) - {r['ID'] for r in raw})
        from integration.core_features import lifegen_format4 as adapter

        def compare(first, last, relative):
            if defaults is None:
                return adapter.compare(first, last, relative, save_id)
            return defaults.compare(adapter, first, last, relative, save_id)
        record_differences = []
        normalizations = []
        unsupported = []
        for relative, raw_bytes in original_bytes.items():
            path = root / relative
            if not adapter.supported_file(relative, save_id):
                unsupported.append(relative)
            if not path.is_file():
                record_differences.append(dict(path=relative, issue='missing_file'))
                continue
            if relative.endswith('.json'):
                changed, rules = compare(importing.decode(raw_bytes), importing.decode(path.read_bytes()), relative)
                record_differences.extend(changed)
                normalizations.extend(rules)
            elif path.read_bytes() != raw_bytes:
                record_differences.append(dict(path=relative, issue='changed_binary_or_text'))
        receipt = getattr(game, '_ww_weekly_migration_receipt', None)
        report.update(phase='loaded_and_rendered', loaded_cats=len(Cat.all_cats), source_cats=len(raw), cat_differences=differences, unknown_cat_fields=unknown, unknown_clan_fields=unknown_clan, unknown_clan_settings_fields=unknown_settings, unknown_event_fields=unknown_events, extra_cat_ids=extra, faded_checks=faded_checks, native_format=version, clan_age=game.clan.age, source_clan_age=header['clanage'], player_id=game.clan.your_cat.ID, weekly_clock=getattr(game.clan, '_ww_weekly_clock', None), working_copy_unchanged=importing.files(root, save_id) == before, source_record_differences=record_differences, normalizations=normalizations, unsupported_files=unsupported, weekly_migration_receipt=receipt, remaining=['Complete header/relationship/history/condition/pregnancy/faded-record comparison and converted-save/reload.', 'Resolve any field differences with an explicit version adapter; no native import approval is issued by this probe.'])
        validation = os.environ.get('WW_CORE_IMPORT_VALIDATE_MODE')
        if validation:
            from integration.quarter_moon.production import save_native
            import hashlib

            def state():
                histories = {key: cat.history.make_dict() for key, cat in Cat.all_cats.items()}

                def rel(value):
                    row = value.to_dict()
                    row['no_longer_neutral'] = sorted(row.get('no_longer_neutral', []))
                    return row
                cats = {key: cat.get_save_dict() for key, cat in Cat.all_cats.items()}
                extra_state = {}
                if defaults is not None:
                    cats = {key: defaults.with_default_pronouns(cat) for key, cat in cats.items()}
                    extra_state['nutrition'] = nutrition_records(game.clan)
                return canonical(dict(save_id=save_id, clock=game.clan._ww_weekly_clock, action_budgets=dict(patrolled=list(game.patrolled), dated=list(game.dated_cats), categories=list(switch_get_value(Switch.patrolled))), cats=cats, history=histories, relationships={key: {other: rel(value) for other, value in cat.relationships.items()} for key, cat in Cat.all_cats.items()}, conditions={key: dict(illnesses=cat.illnesses, injuries=cat.injuries, permanent_condition=cat.permanent_condition) for key, cat in Cat.all_cats.items()}, pregnancy=game.clan.pregnancy_data, **extra_state))
            state_path = data / 'native-import-state.json'
            if validation == 'convert':
                state()
                save_native(game)
                changed = []
                rules = []
                for relative, raw_bytes in original_bytes.items():
                    path = root / relative
                    if not path.is_file():
                        changed.append(dict(path=relative, issue='missing_file'))
                        continue
                    if relative.endswith('.json'):
                        changes, allowed = compare(importing.decode(raw_bytes), importing.decode(path.read_bytes()), relative)
                        changed.extend(changes)
                        rules.extend(allowed)
                    elif path.read_bytes() != raw_bytes:
                        changed.append(dict(path=relative, issue='changed_binary_or_text'))
                report.update(source_record_differences=changed, normalizations=rules)
                if differences or unknown or unknown_clan or unknown_settings or unknown_events or extra or changed or unsupported:
                    raise ValueError('This save has unsupported fields, records or conversion differences.')
                if defaults is not None:
                    roster = root / save_id / 'clan_cats.json'
                    converted = importing.decode(roster.read_bytes())
                    sparse = retain_saved_pronouns(raw, converted)
                    if sparse != converted:
                        importing.write_json(roster, sparse)
                state_path.write_text(json.dumps(state(), sort_keys=True), encoding='utf-8')
                report.update(conversion_verified=True, preservation_verified=True, state_sha256=hashlib.sha256(state_path.read_bytes()).hexdigest(), phase='converted', remaining=[])
            elif validation == 'reload':
                expected = importing.decode(state_path.read_bytes())
                if state() != expected:
                    raise ValueError('The converted save changed across native process reload.')
                report.update(playable=True, preservation_verified=True, reload_verified=True, state_sha256=hashlib.sha256(state_path.read_bytes()).hexdigest(), phase='validated_reload', remaining=[])
            else:
                raise ValueError('Unknown native import validation mode.')
    except Exception as exc:
        report.update(error=str(exc), traceback=traceback.format_exc())
    (data / 'native-import-validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('CORE_NATIVE_IMPORT_PROBE ' + report['phase'], flush=True)
    return report
from wilder_worlds_core.event_records import review_for_game as _ww_event_review
