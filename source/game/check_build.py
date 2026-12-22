
import json
import os
from pathlib import Path
import random
import threading
from types import SimpleNamespace


def main():


    save_id = os.environ.get('WW_CORE_IMPORT_WORKER_ID')
    mode = os.environ.get('WW_CORE_IMPORT_VALIDATE_MODE')
    raw_data = os.environ.get('WW_CONTRIBUTOR_CHECK_ROOT')
    if not save_id or mode not in ('convert', 'reload') or not raw_data:
        raise ValueError('Native import requires an isolated copy and a supported validation mode.')
    data = Path(raw_data)
    if not data.is_absolute() or not data.is_dir():
        raise ValueError('Native import requires an existing absolute data directory.')
    data = data.resolve()
    from core_source_snapshot import validate
    from wilder_worlds_core.copy_worker import snapshot
    before = snapshot(validate)
    os.environ['WILDER_WORLDS_DATA_DIR'] = str(data)
    random.seed(314159)
    import init
    import pygame
    try:
        from scripts.game_structure import game
        from scripts.cat.sprites.load_sprites import sprites
        from scripts.screens import all_screens
        from scripts.game_structure.audio.audio_manager import AudioManager
        from scripts.housekeeping.datadir import get_data_dir
        if Path(get_data_dir()).resolve() != data:
            raise ValueError('Native import data isolation failed.')
        from wilder_worlds_core.import_profiles import profile
        try:
            source_kind = os.environ.get('WW_CORE_IMPORT_SOURCE_KIND', 'lifegen')
            runtime_profile = profile(game._wilder_worlds_runtime, source_kind=source_kind)
            if source_kind == 'wilder-worlds-copy':
                from integration.core_features.lifegen_import import decode
                from wilder_worlds_core.save_selection import require_match
                require_match(data / 'saves' / save_id, runtime_profile, decode)
        except ValueError as error:
            (data / 'native-import-validation.json').write_text(json.dumps(dict(
                playable=False, preservation_verified=False, error=str(error))), encoding='utf-8')
            raise
        game.rpc = SimpleNamespace(update_rpc=threading.Event())
        game.audio = AudioManager()
        game.audio.disabled = game.audio.muted = True
        game.audio.sound.muted = True
        sprites.load_all()
        from integration.core_features.lifegen_import_worker import run
        from integration.core_features.journal import decode as decode_journal
        from wilder_worlds_core.journal_archives import inspect_archives
        try:
            archives = inspect_archives(data / 'saves' / save_id, decoder=decode_journal)
        except (ValueError, TypeError, KeyError, OSError) as error:
            report = dict(error='A retained journal archive could not be validated. The isolated copy was retained.',
                          archive_error=str(error), playable=False, preservation_verified=False,
                          conversion_verified=False, phase='unsupported_journal_archive')
        else:
            from wilder_worlds_core.copy_context import apply as apply_copy_context
            try:
                owned_normalizations = apply_copy_context(game._wilder_worlds_runtime,data,save_id,mode)
            except (ValueError,TypeError,KeyError,OSError) as error:
                report = dict(error='The saved feature records could not be copied safely. The isolated copy was retained.',
                    owned_copy_error=str(error),playable=False,preservation_verified=False,conversion_verified=False,
                    phase='unsupported_owned_copy_records')
            else:
                report = run(data)
                report['owned_identity_normalizations'] = owned_normalizations
            report['journal_archives'] = archives
        if not report.get('error') and (data / 'saves' / save_id / 'ww-native-journal.json').is_file():
            state = getattr(game.clan, '_ww_journal', None)
            if state is None or state.error or state.save_error:
                report.update(error='The saved native journal could not be validated. The isolated copy was retained.',
                    playable=False, preservation_verified=False, conversion_verified=False, phase='unsupported_native_journal')
        if not report.get('error'):
            from scripts.cat.cats import Cat
            from wilder_worlds_core.import_profiles import record_issues
            issues = record_issues(game._wilder_worlds_runtime, Cat.all_cats.values(), save_directory=data / 'saves' / save_id,current_moon=game.clan.age,source_kind=source_kind)
            if issues:
                report.setdefault('unknown_cat_fields', []).extend(issues)
                lifespan = runtime_profile['selected_expansions'] == ['a-thousand-moons']
                colors = runtime_profile['selected_expansions'] == ['colors-of-the-clans']
                interwoven = runtime_profile['selected_expansions'] == ['interwoven-fates']
                echoes = runtime_profile['selected_expansions'] == ['echoes-of-the-clans']
                combined = len(runtime_profile['selected_expansions']) > 1
                core = any(issue.get('core_record') is True for issue in issues)
                report.update(error=('Some saved history or condition records need review. The isolated copy was retained.' if core else
                                     'This save has unsupported Gathering records. The isolated copy was retained.' if echoes else
                                     'This save has unsupported partnership records. The isolated copy was retained.' if interwoven else
                                     'This save has unsupported Colors gene or coat records. The isolated copy was retained.' if colors else
                                     'This save has unsupported selected-expansion records. The isolated copy was retained.' if combined else
                                     'This save has unsupported lifespan records. The isolated copy was retained.' if lifespan
                                     else 'This save has unsupported Warrior history records. The isolated copy was retained.'),
                              playable=False, preservation_verified=False, conversion_verified=False,
                              phase='unsupported_core_records' if core else 'unsupported_echoes_records' if echoes else 'unsupported_interwoven_records' if interwoven else 'unsupported_colors_records' if colors else 'unsupported_combined_records' if combined else 'unsupported_lifespan_records' if lifespan else 'unsupported_warrior_records')
        report['runtime_profile'] = runtime_profile
        report['runtime_source_snapshot'] = snapshot(validate)
        if report['runtime_source_snapshot'] != before:
            raise ValueError('Game files changed during the save check. Restart the game and try again.')
        (data / 'native-import-validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        if report.get('error'):
            raise ValueError('Native import validation failed; see the isolated report.')
    finally:
        pygame.quit()


if __name__ == '__main__':
    main()
