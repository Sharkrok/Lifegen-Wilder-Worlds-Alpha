"""Read-only Core family disclosure records within the selected save."""
from dataclasses import dataclass
from pathlib import Path
import json

def identifier(value):
    return str(value) if type(value) in (str, int) and str(value) else None

def recorded_moon(value):
    return value if type(value) is int and value >= 0 else None

def save_root(game):
    from scripts.housekeeping.datadir import get_save_dir
    root = Path(get_save_dir()).resolve()
    name = game.clan.name
    if not isinstance(name, str) or not name or '/' in name or '\\' in name or name in ('.', '..'):
        raise ValueError('Invalid Clan save identity')
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError('Family records leave the save directory')
    return path

def private_births(game):
    path = save_root(game) / 'ww-private-records.json'
    if not path.exists():
        return (), False
    try:
        _, births, status = decode(json.loads(path.read_text(encoding='utf-8-sig')), game.clan.name, game.clan.age)
        return births, bool(status)
    except (OSError, ValueError, TypeError, KeyError):
        # An unreadable snapshot cannot establish public biological ancestry.
        return (), True

@dataclass(frozen=True)
class Pair:
    cats: tuple
    state: str
    hidden_mate: bool
    revealed: bool
    since: int | None
    discovered: int | None
    eloped: int | None

    def known_to(self, viewer):
        return self.revealed or self.state == 'eloped' or identifier(viewer) in self.cats

@dataclass(frozen=True)
class Birth:
    kit: str
    moon: int | None
    biological: tuple
    medical: tuple
    adoptive: tuple
    origin: str

def ids(values):
    if not isinstance(values, list) or any((identifier(value) is None for value in values)):
        raise ValueError('Invalid private record IDs')
    return tuple(dict.fromkeys((identifier(value) for value in values)))

def date(record, key):
    value = record.get(key)
    if value is not None and recorded_moon(value) is None:
        raise ValueError('Invalid private record date')
    return value

def pairs(data):
    if not isinstance(data, dict):
        raise ValueError('Invalid private pair collection')
    result = []
    for key, record in data.items():
        if not isinstance(record, dict):
            raise ValueError('Invalid private pair')
        cats = tuple(sorted(ids(record.get('cats'))))
        if len(cats) != 2 or key != '|'.join(cats):
            raise ValueError('Private pair identity differs')
        state = record.get('state', 'secret')
        if state not in ('secret', 'revealed', 'eloped'):
            raise ValueError('Unknown private pair state')
        if any((type(record.get(k, False)) is not bool for k in ('hidden_mate', 'revealed'))):
            raise ValueError('Invalid private disclosure flag')
        result.append(Pair(cats, state, record.get('hidden_mate', False), record.get('revealed', False), date(record, 'since'), date(record, 'discovered_moon'), date(record, 'eloped_moon')))
        for field in ('last_moon', 'last_contact'):
            date(record, field)
    return tuple(result)

def birth(kit, record, origin):
    if identifier(kit) is None or not isinstance(record, dict):
        raise ValueError('Invalid private birth')
    result = Birth(identifier(kit), date(record, 'moon'), ids(record.get('biological_parents', [])), ids(record.get('medicine_parents', [])), ids(record.get('adoptive_parents', [])), origin)
    if result.kit in (*result.biological, *result.medical, *result.adoptive):
        raise ValueError('A private birth cannot list the kit as its own parent')
    return result

def decode(value, clan, moon):
    if not isinstance(value, dict) or type(value.get('schema')) is not int or value['schema'] != 1 or (value.get('clan') != clan) or (recorded_moon(value.get('snapshot_moon')) is None) or (not isinstance(value.get('data'), dict)):
        raise ValueError('Private snapshot schema or clan differs')
    data = value['data']
    relationships = pairs(data.get('pairs', {}))
    kits = data.get('secret_kits', {})
    if not isinstance(kits, dict):
        raise ValueError('Invalid private birth collection')
    births = tuple((birth(kit, record, 'Imported snapshot') for kit, record in kits.items()))
    dates = [value for row in relationships for value in (row.since, row.discovered, row.eloped)]
    dates += [row.moon for row in births]
    dates += [date(row, key) for row in data.get('pairs', {}).values() for key in ('last_moon', 'last_contact')]
    snapshot_moon = value['snapshot_moon']
    if any((recorded is not None and recorded > snapshot_moon for recorded in dates)):
        raise ValueError('Private record date exceeds its snapshot')
    if value['snapshot_moon'] > moon:
        return ((), (), 'This private snapshot belongs to a later save. Its records are withheld.')
    return (relationships, births, '')
