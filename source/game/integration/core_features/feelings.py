"""Read existing directional opinions without creating relationship records."""
from dataclasses import dataclass

METRICS = ('romance', 'like', 'respect', 'trust', 'comfort')
LABELS = ('Romance', 'Like / dislike', 'Respect', 'Trust', 'Comfort')


@dataclass(frozen=True)
class Opinions:
    source: str
    target: str
    values: tuple | None


def opinions(source, target):
    """Missing or mismatched data stays unknown, rather than becoming neutral."""
    source_id, target_id = str(source.ID), str(target.ID)
    record = source.relationships.get(target.ID)
    valid = (record is not None
             and str(record.cat_from.ID) == source_id
             and str(record.cat_to.ID) == target_id)
    values = tuple(getattr(record, key) for key in METRICS) if valid else None
    return Opinions(source_id, target_id, values)


def pair(source, target):
    return opinions(source, target), opinions(target, source)


def differences(current, previous):
    if ((current.source, current.target) != (previous.source, previous.target)
            or current.values is None or previous.values is None):
        return None
    return tuple(now - before for now, before in zip(current.values, previous.values))
