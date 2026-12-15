
from copy import deepcopy

from integration.quarter_moon.social import KEY as WEEKLY_PROGRESS


KNOWN = frozenset((
    'cat_from_id', 'cat_to_id', 'mates', 'family', 'romance', 'like',
    'respect', 'comfort', 'trust', 'log', 'no_longer_neutral',
    WEEKLY_PROGRESS, 'platonic_like', 'romantic_love',
    'comfortable', 'dislike', 'admiration', 'jealousy',
))
PLAYED_FIELDS = ('romance', 'like', 'respect', 'comfort', 'trust',
                 'log', 'no_longer_neutral', WEEKLY_PROGRESS)
RETAINED_SNAPSHOTS = 'ww_retained_relationship_snapshots'


def retain(cat, rows, registry):
    if not isinstance(rows, list):
        raise ValueError('Malformed relationship records.')
    retained, seen, unknown = [], set(), {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('cat_to_id'), str):
            raise ValueError('Malformed relationship record.')
        identifier = row['cat_to_id']
        if identifier in seen:
            raise ValueError('Duplicate relationship records require review.')
        seen.add(identifier)
        if any(not isinstance(key, str) for key in row):
            raise ValueError('Relationship fields must have names.')
        extra = {key: deepcopy(value) for key, value in row.items() if key not in KNOWN}
        if extra:
            unknown[identifier] = extra
        if identifier not in registry or identifier == cat.ID:
            retained.append(deepcopy(row))
    cat._ww_retained_relationships = retained
    cat._ww_relationship_unknown_fields = unknown


def _merge_metadata(active, stored, *, keep_snapshot):
    old = {key: value for key, value in stored.items() if key not in KNOWN}
    result = {**old, **active}
    if any(key in active and active[key] != value for key, value in old.items()
           if key != RETAINED_SNAPSHOTS):
        keep_snapshot = True
    snapshots = []
    for source in (active, old):
        history = source.get(RETAINED_SNAPSHOTS, [])
        for snapshot in history if isinstance(history, list) else [history]:
            if snapshot not in snapshots:
                snapshots.append(snapshot)
    if keep_snapshot:
        snapshot = {key: value for key, value in stored.items() if key != RETAINED_SNAPSHOTS}
        if snapshot not in snapshots:
            snapshots.append(snapshot)
    if snapshots:
        result[RETAINED_SNAPSHOTS] = snapshots
    return deepcopy(result)


def recover_retained(cat, other, stored, live=None):

    from .interaction_repair import saved_relation

    if stored.get('cat_from_id', cat.ID) != cat.ID or stored['cat_to_id'] != other:
        raise ValueError('Retained relationship has a different owner or target.')
    active = getattr(cat, '_ww_relationship_unknown_fields', {}).get(other, {})
    if live is not None:
        active = {**active, **{key: value for key, value in live.items() if key not in KNOWN}}
    try:
        row = saved_relation({key: value for key, value in stored.items() if key in KNOWN}, cat.ID, other)
    except (TypeError, ValueError):
        if live is None:
            raise
        return None, _merge_metadata(active, stored, keep_snapshot=True)
    if live is not None:
        if all(live.get(key) == row.get(key) for key in PLAYED_FIELDS):
            return None, _merge_metadata(active, stored, keep_snapshot=False)
        if any(live.get(key) for key in PLAYED_FIELDS):
            return None, _merge_metadata(active, stored, keep_snapshot=True)
    return row, _merge_metadata(active, stored, keep_snapshot=False)


def saving(cat, rows):
    result = deepcopy(rows)
    active = {row['cat_to_id']: row for row in result}
    for peer, row in active.items():
        for key, value in getattr(cat, '_ww_relationship_unknown_fields', {}).get(peer, {}).items():
            if key not in KNOWN and key not in row:
                row[key] = deepcopy(value)
    seen = set()
    for stored in getattr(cat, '_ww_retained_relationships', ()):
        peer = stored['cat_to_id']
        if peer in seen:
            raise ValueError('Duplicate retained relationships require review.')
        seen.add(peer)
        current = active.get(peer)
        if current is None:
            result.append(deepcopy(stored))
            continue
        if current.get('cat_from_id') != cat.ID or peer == cat.ID:
            raise ValueError('A retained relationship conflicts with an unverified current record.')
        restored, extra = recover_retained(cat, peer, stored, current)
        if restored is not None:
            restored.update(mates=current['mates'], family=current['family'] or restored['family'])
            current.clear()
            current.update(restored)
        current.update(extra)
    return result


def tiers(relation, row):
    if 'no_longer_neutral' in row:
        if not isinstance(row['no_longer_neutral'], list):
            raise ValueError('Malformed relationship tier history.')
        relation.no_longer_neutral = deepcopy(row['no_longer_neutral'])


def unknown_fields(cat):
    return {identifier: frozenset(key for key in fields if key not in KNOWN)
            for identifier, fields in getattr(cat, '_ww_relationship_unknown_fields', {}).items()
            if any(key not in KNOWN for key in fields)}
