from expansions.echoes_of_the_clans import settings as _ww_echoes_settings
'Explicit format-four preservation comparisons; no broad field-loss exemptions.'
import re as _ww_copy_re
from wilder_worlds_core.journal_archives import is_archive as _ww_journal_archive
from collections import Counter
from pathlib import PurePosixPath
from wilder_worlds_core import turn_actions
HEADER_ADDITIONS = {'ww_quarter_moon_clock', 'ww_weekly_player_flavor', 'ww_weekly_narrative_world', 'ww_weekly_reward_carry'}
CAT_ADDITIONS = {'ww_quarter_moon_age', 'ww_weekly_birth_cooldown', 'ww_weekly_reward_carry', 'ww_weekly_narrative'}
ROOT_FILES = {'clan_cats.json', 'clan_settings.json', 'events.json', 'freshkill_pile.json', 'nutrition_info.json', 'pregnancy.json', 'herb_supply.json', 'future_events.json', 'disasters.json', 'wilder-worlds-lifespan.json', 'ww-native-journal.json', 'ww-import-origin.json', 'ww-save-selection.json', 'ww-event-records.json'}
DIRECTORIES = {'conditions', 'history', 'relationships', 'faded_cats', 'notes', 'disasters'}

def supported_file(relative, save_id):
    path = PurePosixPath(relative)
    if relative == save_id + 'clan.json':
        return True
    if len(path.parts) < 2 or path.parts[0] != save_id:
        return False
    if len(path.parts) == 2:
        return path.name in ROOT_FILES or _ww_journal_archive(path.name)
    if len(path.parts) == 3 and path.parts[1] == 'ww-genetics-recovery':
        return _ww_copy_re.fullmatch('[0-9a-f]{32}\\.json', path.name) is not None
    return len(path.parts) == 3 and path.parts[1] in DIRECTORIES and (path.suffix in ('.json', '.txt'))

def compare(first, last, relative, save_id):
    """All old fields remain equal, apart from named unordered relationship flags."""
    differences = []
    normalizations = []

    def check(old, new, path):
        if path == save_id + 'clan.json/faded_cats':
            from wilder_worlds_core.faded_records import parse_ids
            try:
                first_ids = parse_ids(old)
                last_ids = parse_ids(new)
            except ValueError:
                differences.append(dict(path=path, issue='invalid_archived_cat_listing'))
                return
            if set(first_ids) != set(last_ids):
                differences.append(dict(path=path, issue='changed_archived_cat_identities'))
            elif old != new:
                normalizations.append(dict(path=path, rule='archived_cat_listing_order_only'))
            return
        if path == save_id + 'clan.json/version_commit' and isinstance(old, str) and (new == 'v0.7.7.5-core-preview'):
            if old != new:
                normalizations.append(dict(path=path, rule='native_build_version_marker'))
            return
        if path == save_id + 'clan.json/source_build' and type(old) is bool and (new is True):
            if old != new:
                normalizations.append(dict(path=path, rule='native_source_build_marker'))
            return
        if isinstance(old, dict) and isinstance(new, dict):
            for key, value in old.items():
                if key not in new:
                    differences.append(dict(path=path + '/' + key, issue='missing_field'))
                else:
                    check(value, new[key], path + '/' + key)
            allowed = HEADER_ADDITIONS if path == save_id + 'clan.json' else CAT_ADDITIONS if relative.endswith('/clan_cats.json') and path.count('/') == 2 else set()
            if '/conditions/' in relative:
                allowed = allowed | {'ww_weekly_recovery'}
            if relative.endswith('/pregnancy.json'):
                allowed = allowed | {'ww_weekly_gestation'}
            for key in set(new) - set(old):
                if path == save_id + 'clan.json' and key == turn_actions.KEY:
                    try:
                        expected = turn_actions.snapshot(turn_actions.restore(old, player_id=old.get('your_cat')))
                        observed = turn_actions.snapshot(turn_actions.restore({key: new[key]}))
                        valid = observed == expected
                    except (ValueError, TypeError):
                        valid = False
                    if valid:
                        normalizations.append(dict(path=path + '/' + key, rule='initialize_recorded_turn_action_limits'))
                    else:
                        differences.append(dict(path=path + '/' + key, issue='unreviewed_added_action_budget'))
                elif path == save_id + 'clan.json' and key == 'dated_cats':
                    if isinstance(new[key], list) and (not new[key]):
                        normalizations.append(dict(path=path + '/' + key, rule='initialize_empty_date_participants'))
                    else:
                        differences.append(dict(path=path + '/' + key, issue='unreviewed_added_date_participants'))
                elif key in allowed:
                    normalizations.append(dict(path=path + '/' + key, rule='added_native_weekly_metadata'))
                elif _ww_echoes_settings.added_manual_preference(path, save_id, key, new[key]):
                    normalizations.append(dict(path=path + '/' + key, rule='echoes-of-the-clans.initialize_manual_gathering_preference'))
                else:
                    differences.append(dict(path=path + '/' + key, issue='unreviewed_added_field'))
        elif isinstance(old, list) and isinstance(new, list):
            identity = 'ID' if relative.endswith('/clan_cats.json') and path == relative else 'cat_to_id' if '/relationships/' in relative and path == relative else None
            if identity:
                valid = lambda rows: all((isinstance(row, dict) and isinstance(row.get(identity), str) for row in rows)) and len({row[identity] for row in rows}) == len(rows)
                if not valid(old) or not valid(new):
                    differences.append(dict(path=path, issue='invalid_record_identities'))
                    return
                a = {row[identity]: row for row in old}
                b = {row[identity]: row for row in new}
                if a.keys() != b.keys():
                    differences.append(dict(path=path, issue='changed_record_identities'))
                    return
                if list(a) != list(b):
                    normalizations.append(dict(path=path, rule='record_order_only'))
                for key, row in a.items():
                    check(row, b[key], path + '/' + key)
            elif '/relationships/' in relative and path.endswith('/no_longer_neutral'):
                known = {'romance', 'like', 'respect', 'trust', 'comfort'}
                if all((isinstance(v, str) and v in known for v in old + new)) and len(set(old)) == len(old) and (len(set(new)) == len(new)) and (Counter(old) == Counter(new)):
                    if old != new:
                        normalizations.append(dict(path=path, rule='unordered_relationship_flags'))
                else:
                    differences.append(dict(path=path, issue='changed_relationship_flags'))
            elif len(old) != len(new):
                differences.append(dict(path=path, issue='changed_list_length'))
            else:
                for index, (a, b) in enumerate(zip(old, new)):
                    check(a, b, path + '/' + str(index))
        elif (
            relative == save_id + '/nutrition_info.json'
            and path.count('/') == 3 and path.endswith('/percentage')
            and {type(old), type(new)} == {int, float}
            and old == new and 0 <= old <= 100
        ):
            normalizations.append(dict(path=path, rule='nutrition_percentage_representation'))
        elif old != new or type(old) is not type(new):
            differences.append(dict(path=path, issue='changed_value', before=old, after=new))
    check(first, last, relative)
    return (differences, normalizations)
