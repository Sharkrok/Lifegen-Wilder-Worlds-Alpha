
from dataclasses import dataclass
from collections.abc import Mapping


TYPE_DANGER = {
    'training': 10, 'med': 15, 'herb_gathering': 15, 'general': 25,
    'hunting': 30, 'border': 45, 'investigation': 30, 'scouting': 35,
    'skirmish': 65, 'diplomacy': 25, 'lifegen': 20, 'date': 10, 'df': 60,
}
COLORS = {'Low': '#73bfa5', 'Guarded': '#b7c86c', 'Moderate': '#dfb95f',
          'High': '#ed945f', 'Severe': '#df7384', 'Unknown': '#a6aaa9'}
SEVERITY = {'minor': 35, 'major': 65, 'severe': 80}


def field(record, key, default=None):
    return record.get(key, default) if isinstance(record, Mapping) else getattr(record, key, default)


@dataclass(frozen=True)
class Danger:
    score: int | None
    label: str
    basis: str

    @property
    def color(self):
        return COLORS[self.label]


def rating(score, basis):
    if score is None:
        return Danger(None, 'Unknown', basis)
    score = max(0, min(100, round(score)))
    label = ('Low' if score < 20 else 'Guarded' if score < 40 else 'Moderate' if score < 60
             else 'High' if score < 80 else 'Severe')
    return Danger(score, label, basis)


def type_danger(patrol_type, category='clangen'):
    key = category if category in ('date', 'df', 'lifegen') else patrol_type
    return rating(TYPE_DANGER.get(key), 'Patrol type estimate; the encounter has not been selected.')


def condition_danger(block, conditions, groups):

    if not isinstance(block, Mapping):
        return 55
    if not block.get('cats'):
        return 0
    result = 0
    for tag in block.get('injuries', ()):
        if tag == 'non_lethal':
            continue
        names = groups.get(tag, (tag,))
        for name in names:
            condition = conditions.get(name)
            result = max(result, SEVERITY.get(field(condition, 'severity'), 55))
    if block.get('scars') and block.get('injuries'):
        result = max(result, 35)
    return result


def outcome_danger(outcome, conditions, groups):
    if field(outcome, 'dead_cats') or field(outcome, 'murder'):
        return 95
    score = 80 if field(outcome, 'lost_cats') else 0
    for block in field(outcome, 'injury', ()) or ():
        score = max(score, condition_danger(block, conditions, groups))
    return score


def event_danger(event, patrol_type, outcomes, *, category='clangen', conditions=None, groups=None):






    if outcomes is None:
        return rating(None, 'Current encounter eligibility could not be evaluated.')
    usable = [row for row in outcomes if field(row, 'weight', 1) > 0]
    if not usable:
        return rating(None, 'No eligible outcomes for this decision.')
    base = type_danger(patrol_type, category).score

    event_types = field(event, 'types', ()) or ()
    if category == 'clangen':
        bases = [TYPE_DANGER[key] for key in event_types if key in TYPE_DANGER]
        if base is not None:
            bases.append(base)
        base = max(bases) if bases else None
    if base is None:
        return rating(None, 'This patrol type needs an authored danger estimate.')
    harm = max(outcome_danger(row, conditions or {}, groups or {}) for row in usable)
    return rating(harm,
                  'Potential harm in eligible encounter outcomes; not injury or death odds.')
