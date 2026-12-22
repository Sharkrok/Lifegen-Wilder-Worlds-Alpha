"""Archive native events at stable moon/save boundaries; no frame polling."""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, field
import hashlib
import json
import logging
from pathlib import Path
from threading import RLock
from .clan_records import residence_key, residence_labels
logger = logging.getLogger(__name__)
SCHEMA = 1

def _native_date_label(row):
    return f"Moon {row['moon']}" if row['moon'] is not None else f"Observed at Moon {row['observed_moon']}"

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()

def actor_snapshot(cat):
    return {'name': str(cat.name), 'genderalign': cat.genderalign, 'pronouns': deepcopy(getattr(cat, '_pronouns', None) or {})}

def population(cats, labels=None):
    from .health import snapshot as health_snapshot
    rows = {}
    for identifier, cat in cats.copy().items():
        if cat.moons < 0:
            continue
        birth = cat.history.beginning or {}
        key = residence_key(cat)
        rows[str(identifier)] = {'name': str(cat.name), 'rank': str(cat.status.rank), 'residence': key, 'residence_name': (labels or {}).get(key, 'an unrecorded residence'), 'birth': birth.get('moon') if birth.get('clan_born') is True and (birth.get('age') == 0 or cat.moons == 0) else None, 'health': health_snapshot(cat)}
    return rows

@dataclass
class State:
    clan: str
    records: dict = field(default_factory=dict)
    snapshot: dict = field(default_factory=dict)
    loaded_events: tuple = ()
    loaded_moon: int = 0
    dirty: bool = False
    error: str = ''
    backup: dict | None = None
    extra: dict = field(default_factory=dict)
    save_error: str = ''
    lock: object = field(default_factory=RLock, repr=False, compare=False)
    snapshot_moon: int = 0

def _native_decode(data, clan, moon, snapshot):
    if not isinstance(data, dict) or type(data.get('schema')) is not int or data['schema'] != SCHEMA or (data.get('clan') != clan) or (not isinstance(data.get('records'), list)):
        raise ValueError('Journal schema or clan identity differs')
    from .health import valid_snapshot
    if type(data.get('health_sequence', 0)) is not int or data.get('health_sequence', 0) < 0:
        raise ValueError('Malformed health observation ordering')
    records = {}
    for row in data['records']:
        if isinstance(row, dict) and 'interaction_sequence' in row and (type(row['interaction_sequence']) is not int or row['interaction_sequence'] < 1):
            raise ValueError('Malformed interaction ordering')
        if not isinstance(row, dict) or not isinstance(row.get('uid'), str) or type(row.get('observed_moon')) is not int or (row['observed_moon'] < 0) or (row.get('moon') is not None and (type(row['moon']) is not int or row['moon'] < 0)) or (not isinstance(row.get('text'), str)) or (not isinstance(row.get('category'), str)) or (not isinstance(row.get('cats'), list)) or (not all((isinstance(i, str) for i in row['cats']))) or (not isinstance(row.get('actors', {}), dict)) or (not isinstance(row.get('roles', {}), dict)):
            raise ValueError('Malformed journal record')
        if not isinstance(row.get('types'), list) or not all((isinstance(t, str) for t in row['types'])) or (not all((isinstance(k, str) and isinstance(v, str) for k, v in row.get('roles', {}).items()))):
            raise ValueError('Malformed journal metadata')
        if 'health_change' in row['types']:
            change = row.get('health_change')
            if not isinstance(change, dict) or type(change.get('sequence')) is not int or change['sequence'] < 1 or (not all((isinstance(change.get(k), str) for k in ('key', 'category', 'text')))) or any((change.get(k) is not None and (not valid_snapshot({'condition': change[k]})) for k in ('before', 'after'))):
                raise ValueError('Malformed health change record')
        for value in row.get('actors', {}).values():
            if not isinstance(value, dict) or not isinstance(value.get('name'), str) or (not isinstance(value.get('pronouns', {}), dict)):
                raise ValueError('Malformed historical actor')
            if value.get('genderalign') is not None and (not isinstance(value['genderalign'], str)):
                raise ValueError('Malformed historical gender alignment')
            for sets in value.get('pronouns', {}).values():
                if sets is not None and (not isinstance(sets, list) or not all((isinstance(item, dict) for item in sets))):
                    raise ValueError('Malformed historical pronoun selection')
        if row['uid'] in records and records[row['uid']] != row:
            raise ValueError('Conflicting journal record identity')
        records[row['uid']] = deepcopy(row)
    previous = data.get('snapshot', snapshot)
    previous_moon = data.get('snapshot_moon', 0)
    if not isinstance(previous, dict) or type(previous_moon) is not int or previous_moon < 0 or any((not isinstance(value, dict) or any((not isinstance(value.get(k), str) for k in ('name', 'rank', 'residence'))) for value in previous.values())):
        raise ValueError('Malformed journal population snapshot')
    if any(('health' in value and (not valid_snapshot(value['health'])) for value in previous.values())):
        raise ValueError('Malformed journal health snapshot')
    future = previous_moon > moon or any((row['observed_moon'] > moon for row in records.values()))
    if future:
        records = {key: row for key, row in records.items() if row['observed_moon'] < moon}
    return State(clan, records, snapshot if future else deepcopy(previous), dirty=future, backup=deepcopy(data) if future else None, snapshot_moon=moon if future else previous_moon, extra={key: deepcopy(value) for key, value in data.items() if key not in ('schema', 'clan', 'records', 'snapshot', 'snapshot_moon')})

def encode(state):
    return {**deepcopy(state.extra), 'schema': SCHEMA, 'clan': state.clan, 'records': list(state.records.values()), 'snapshot': deepcopy(state.snapshot), 'snapshot_moon': state.snapshot_moon}

def _native_event_rows(events, cats, clan, state):
    counts, rows = (Counter(), [])
    for event in tuple(events):
        text = event.text
        if isinstance(text, list):
            text = '\n'.join((part for part in text if isinstance(part, str)))
        if not isinstance(text, str):
            continue
        declared = list(dict.fromkeys((str(i) for i in event.cats_involved if type(i) in (str, int))))
        ids = list(declared)
        roles = {str(key): str(getattr(value, 'ID', value)) for key, value in event.cat_dict.items() if hasattr(value, 'ID') or type(value) in (str, int)}
        ids = list(dict.fromkeys([*ids, *roles.values()]))
        types = [str(value) for value in event.types]
        if types and all((value.isdecimal() for value in types)):
            ids = list(dict.fromkeys([*ids, *types]))
        payload = {'text': text, 'types': types, 'cats': ids, 'roles': roles}
        key = digest({'text': text, 'types': types, 'declared_cats': declared})
        counts[key] += 1
        initial = clan.age == state.loaded_moon and any((event is old for old in state.loaded_events))
        actors = {identifier: actor_snapshot(cats[identifier]) for identifier in ids if identifier in cats}
        player = getattr(clan, 'your_cat', None)
        if not initial and player is not None:
            roles = {**roles, 'y_c': str(player.ID)}
            actors[str(player.ID)] = actor_snapshot(player)
        rows.append({'uid': digest(['event', clan.age, key, counts[key]]), 'moon': None if initial else clan.age, 'observed_moon': clan.age, 'category': 'Event', **payload, 'roles': roles, 'actors': actors, 'clan_displayname': str(clan.displayname)})
    return rows

def _native_changes(previous, current, moon, health_sequence=0):
    rows = []
    if not previous:
        return rows
    for identifier, new in current.items():
        old = previous.get(identifier)
        updates = []
        if old is None:
            kind = 'Birth' if type(new.get('birth')) is int and new['birth'] == moon else 'New record'
            updates.append((kind, f"{new['name']} was {('born' if kind == 'Birth' else 'newly recorded')}."))
        else:
            if old['name'] != new['name']:
                updates.append(('Name change', f"{old['name']} is now named {new['name']}."))
            if old['rank'] != new['rank']:
                kind = 'Retirement' if new['rank'] == 'elder' else 'Promotion' if new['rank'] in ('leader', 'deputy') else 'Graduation' if 'apprentice' in old['rank'] and 'apprentice' not in new['rank'] else 'Apprenticeship' if 'apprentice' in new['rank'] else 'Role change'
                updates.append((kind, f"{new['name']}: {old['rank']} to {new['rank']}."))
            if old['residence'] != new['residence']:
                kind = 'Death' if new['residence'] in ('2', '3', '4') and old['residence'] not in ('2', '3', '4') else 'Residence change'
                updates.append((kind, f"{new['name']}: {old.get('residence_name', 'an unrecorded residence')} to {new.get('residence_name', 'an unrecorded residence')}."))
            if 'health' in old and 'health' in new:
                from .health import changes as health_changes
                for change in health_changes(old['health'], new['health'], health_sequence):
                    health_sequence = change['sequence']
                    rows.append({'uid': digest(['health-change', moon, identifier, change]), 'moon': None, 'observed_moon': moon, 'category': change['category'], 'text': new['name'] + ': ' + change['text'], 'cats': [identifier], 'types': ['observed_change', 'health_change'], 'roles': {}, 'actors': {}, 'health_change': change, 'interaction_sequence': change['sequence']})
        for kind, text in updates:
            rows.append({'uid': digest(['change', moon, identifier, kind, old, new]), 'moon': None, 'observed_moon': moon, 'category': kind, 'text': text, 'cats': [identifier], 'types': ['observed_change'], 'roles': {}, 'actors': {}, 'before': deepcopy(old), 'after': deepcopy(new)})
    return rows

def merged(records, fresh):
    result = dict(records)
    for row in fresh:
        result.setdefault(row['uid'], row)
    return result

def legacy_rows(entries):
    """Preserve Companion's native-save observations without guessing dates or names."""
    if not isinstance(entries, list):
        raise ValueError('Companion event archive must be a list')
    counters, rows = (Counter(), [])
    for entry in entries:
        moon = entry.get('moon') if isinstance(entry, dict) else None
        if type(moon) is not int or moon < 0:
            raise ValueError('Companion observation has no valid moon')
        text = entry.get('text')
        grouped = isinstance(text, list)
        if grouped:
            if not all((isinstance(part, str) for part in text)):
                raise ValueError('Companion grouped entry contains invalid text')
            text = '\n\n'.join(text)
        if not isinstance(text, str):
            raise ValueError('Companion event has invalid text')
        declared = list(dict.fromkeys((str(i) for i in entry.get('cats_involved') or [] if type(i) in (str, int))))
        raw_roles = entry.get('cat_dict') or {}
        if not isinstance(raw_roles, dict):
            raise ValueError('Companion event aliases have invalid metadata')
        roles = {str(key): str(value) for key, value in raw_roles.items() if type(value) in (str, int)}
        raw_types = entry.get('types') or []
        types = [raw_types] if isinstance(raw_types, str) else [str(value) for value in raw_types]
        ids = list(dict.fromkeys([*declared, *roles.values(), *(types if types and all((t.isdecimal() for t in types)) else [])]))
        key = digest({'text': text, 'types': types, 'declared_cats': declared})
        counters[moon, key] += 1
        rows.append({'uid': digest(['event', moon, key, counters[moon, key]]), 'moon': None, 'observed_moon': moon, 'category': 'Legacy grouped entry' if grouped else 'Legacy event', 'text': text, 'types': types, 'cats': ids, 'roles': roles, 'actors': {identifier: {'name': f'Recorded cat #{identifier}', 'genderalign': 'default', 'pronouns': {}} for identifier in roles.values()}, 'clan_displayname': 'the recorded ', 'origin': 'Brook Companion native-save archive'})
    return rows

def journal_path(game):
    from scripts.housekeeping.datadir import get_save_dir
    root = Path(get_save_dir()).resolve()
    name = game.clan.name
    if not isinstance(name, str) or not name or '/' in name or ('\\' in name) or (name in ('.', '..')):
        raise ValueError('Invalid clan save identity')
    path = (root / name / 'ww-native-journal.json').resolve()
    if not path.is_relative_to(root):
        raise ValueError('Journal path leaves the save directory')
    return path

def _native_load(game, from_save=True):
    from scripts.cat.cats import Cat
    snapshot = population(Cat.all_cats, residence_labels(game.clan))
    state = State(game.clan.name, snapshot=snapshot, snapshot_moon=game.clan.age, dirty=True)
    try:
        path = journal_path(game)
        if path.exists():
            state = decode(json.loads(path.read_text(encoding='utf-8')), game.clan.name, game.clan.age, snapshot, week=calendar_week(game.clan))
        if path.exists():
            sequence = max(state.extra.get('health_sequence', 0), state.extra.get('interaction_sequence', 0))
            observed = changes(state.snapshot, snapshot, game.clan.age, sequence, week=calendar_week(game.clan))
            count = sum(('health_change' in r['types'] for r in observed))
            if count:
                state.extra['health_sequence'] = state.extra['interaction_sequence'] = sequence + count
            state.records = merged(state.records, observed)
            state.dirty |= bool(observed) or state.snapshot != snapshot or state.snapshot_moon != game.clan.age
            state.snapshot, state.snapshot_moon = (snapshot, game.clan.age)
    except (OSError, ValueError, TypeError) as error:
        state.error = 'The saved journal could not be loaded. Its file has been left unchanged.'
        logger.warning('Native journal load failed: %s', error)
    state.loaded_moon = game.clan.age
    state.loaded_events = tuple(game.cur_events_list) if from_save else ()
    game.clan._ww_journal = state
    return state

def activate(game):
    try:
        return load(game)
    except Exception:
        logger.exception('Native journal could not be initialized')
        game.clan._ww_journal = State(game.clan.name, error='The journal could not be initialized. Existing files were left unchanged.')
        return game.clan._ww_journal

def _native_capture(game):
    if not getattr(game, 'clan', None):
        return
    try:
        from scripts.cat.cats import Cat
        state = getattr(game.clan, '_ww_journal', None) or load(game, from_save=False)
        if state.error:
            return
        with state.lock:
            current = population(Cat.all_cats, residence_labels(game.clan))
            sequence = max(state.extra.get('health_sequence', 0), state.extra.get('interaction_sequence', 0))
            fresh = event_rows(game.cur_events_list, Cat.all_cats, game.clan, state) + changes(state.snapshot, current, game.clan.age, sequence, week=calendar_week(game.clan))
            count = sum(('health_change' in r['types'] for r in fresh))
            if count:
                state.extra['health_sequence'] = state.extra['interaction_sequence'] = sequence + count
            combined = merged(state.records, fresh)
            state.dirty |= len(combined) != len(state.records) or state.snapshot != current or state.snapshot_moon != game.clan.age
            state.records, state.snapshot, state.snapshot_moon = (combined, current, game.clan.age)
            if game.clan.age > state.loaded_moon:
                state.loaded_events = ()
    except Exception:
        logger.exception('Native journal capture failed')

def save(game):
    from expansions.echoes_and_embers.vengeance_weekly import ensure_idle as _ww_vengeance_idle
    from scripts.game_structure import game as _ww_vengeance_game
    _ww_vengeance_idle(_ww_vengeance_game)
    from expansions.echoes_and_embers.encounters import ensure as _ww_embers_encounter_check
    from scripts.game_structure import game as _ww_embers_game
    _ww_embers_encounter_check(_ww_embers_game)
    capture(game)
    state = getattr(game.clan, '_ww_journal', None)
    if state is None or state.error or (not state.dirty):
        return
    try:
        from scripts.game_structure.game.save_load import safe_save
        with state.lock:
            path = journal_path(game)
            if state.backup is not None:
                branch = path.with_name('ww-native-journal.branch-' + digest(state.backup)[:16] + '.json')
                safe_save(branch, state.backup)
            safe_save(path, json.dumps(encode(state), ensure_ascii=False, separators=(',', ':')))
            state.dirty, state.backup, state.save_error = (False, None, '')
    except Exception:
        state.save_error = 'Pending journal records could not be saved. They remain available in memory.'
        logger.exception('Native journal save failed; retaining pending records')
        raise

_CHANGE_TYPES = frozenset({
    "observed_change", "appearance_edit", "body_edit", "accessory_edit",
    "personal_edit", "kit_creation", "revival", "revival_reconciliation",
    "legacy_queue_edit", "legacy_queue_cancel", "legacy_queue_repair",
    "interaction_repair",
})
_JOURNAL_TYPES = {
    "Other clans": "other_clans",
    "Interactions": "interaction_result",
    "Patrols": "patrol_result",
    "Deputies": "deputy_appointment",
}


def _matches_category(row, category):
    if category == "All":
        return True
    if category == "Health":
        from .health import is_health_record
        return is_health_record(row)
    types = row.get("types", ())
    if category == "Changes":
        return not _CHANGE_TYPES.isdisjoint(types)
    return _JOURNAL_TYPES.get(category) in types


def _journal_sort(row):
    week = row.get("observed_week")
    return (-row["observed_moon"], -(week if week is not None else -1),
            -row.get("interaction_sequence", 0), row["category"], row["text"], row["uid"])


def view(game, cat_id=None, category='All'):
    """Read and filter journal entries without saving or capturing new events."""
    from scripts.cat.cats import Cat
    from expansions.interwoven_fates.event_visibility import visible_journal

    state = getattr(game.clan, "_ww_journal", None)
    if state is None:
        state = State(game.clan.name, snapshot=population(Cat.all_cats, residence_labels(game.clan)))
    fresh = event_rows(game.cur_events_list, Cat.all_cats, game.clan, state)
    viewer = game.clan.your_cat
    rows = (row for row in merged(state.records, fresh).values()
            if (cat_id is None or str(cat_id) in row["cats"])
            and _matches_category(row, category)
            and visible_journal(row, viewer))
    return tuple(sorted(rows, key=_journal_sort))


def calendar_week(clan):
    from integration.quarter_moon.clock import Calendar
    clock = getattr(clan, '_ww_weekly_clock', None)
    return Calendar.load(clan.age, clock).week if clock is not None else None

def valid_week(value):
    return value is None or (type(value) is int and 0 <= value < 4)

def date_label(row):
    observed = row['moon'] is None
    moon = row['observed_moon'] if observed else row['moon']
    week = row.get('observed_week' if observed else 'week')
    return ('Observed at ' if observed else '') + f'Moon {moon}' + (f', week {week + 1}' if week is not None else '')

def decode(data, clan, moon, snapshot, week=None):
    if not valid_week(data.get('snapshot_week')) or any((not valid_week(row.get('week')) or not valid_week(row.get('observed_week')) for row in data.get('records', ()) if isinstance(row, dict))):
        raise ValueError('Malformed journal week')
    state = _native_decode(data, clan, moon, snapshot)
    current = (moon, week if week is not None else -1)
    future = (data.get('snapshot_moon', 0), data.get('snapshot_week') if data.get('snapshot_week') is not None else -1) > current or any(((row['observed_moon'], row.get('observed_week') if row.get('observed_week') is not None else -1) > current for row in state.records.values()))
    if future:
        state.backup = deepcopy(data)
        state.records = {key: row for key, row in state.records.items() if (row['observed_moon'], row.get('observed_week') if row.get('observed_week') is not None else -1) < current}
        state.snapshot, state.snapshot_moon, state.dirty = (deepcopy(snapshot), moon, True)
        state.extra['snapshot_week'] = week
    return state

def event_rows(events, cats, clan, state):
    from scripts.cat.cats import Cat
    from wilder_worlds_core.afterlife_notices import repair
    events = tuple(events)
    repair(events, Cat)
    events = tuple(events)
    rows = _native_event_rows(events, cats, clan, state)
    _ww_leader_news.archive(events, rows, clan)
    week = calendar_week(clan)
    if week is not None:
        for row in rows:
            row['observed_week'] = week
            row['week'] = week if row['moon'] is not None else None
            row['uid'] = digest(['weekly-event', row['uid'], week])
    _ww_pregnancy_news.archive(events, rows, cats, clan)
    return rows

def changes(previous, current, moon, health_sequence=0, week=None):
    rows = _native_changes(previous, current, moon, health_sequence)
    if week is not None:
        for row in rows:
            row['observed_week'] = week
            row['uid'] = digest(['weekly-change', row['uid'], week])
    return rows

def load(game, from_save=True):
    state = _native_load(game, from_save)
    state.loaded_week = calendar_week(game.clan)
    return state

def capture(game):
    _native_capture(game)
    state = getattr(getattr(game, 'clan', None), '_ww_journal', None)
    if state is not None and (not state.error):
        week = calendar_week(game.clan)
        if state.extra.get('snapshot_week') != week:
            state.extra['snapshot_week'], state.dirty = (week, True)
from .gift_history import install_journal
install_journal(__import__('sys').modules[__name__])
_ww_journal_birth_history = True
from .litter_experiences import install_journal as _ww_observe_litter_experiences
_ww_observe_litter_experiences(__import__('sys').modules[__name__])
from expansions.echoes_of_the_clans import pregnancy_news as _ww_pregnancy_news
from wilder_worlds_core import leader_event_privacy as _ww_leader_news
_view_with_gifts = view

def _view_with_privacy(game, cat_id=None, category='All'):
    from wilder_worlds_core.nursery_patrols import journal
    visible = (row for row in _view_with_gifts(game, cat_id, category) if _ww_leader_news.visible_journal(row, game))
    return tuple(journal(visible, game))


view = _view_with_privacy
