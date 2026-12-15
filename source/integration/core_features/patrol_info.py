"""Read-only conditional ranges through the game's shared chance methods."""
from dataclasses import dataclass
from math import ceil
from collections import Counter
from copy import copy
from types import MethodType


@dataclass(frozen=True)
class PatrolRange:
    action: str
    minimum: float
    maximum: float
    pairs: int
    context: dict
    low_members: tuple
    high_members: tuple
    weighted: float | None = None
    eligible: tuple = ()


def outcome_pair_weights(successes, failures, initial_frequencies, fallback):
    """Follow the native retained-choice frequency walk without random draws."""
    combined = Counter()
    for initial, mass in initial_frequencies.items():
        frequency, used = initial, set()
        chosen_success, chosen_failure = None, None
        while chosen_success is None or chosen_failure is None:
            if frequency in used:
                raise ValueError('Native frequency fallback cannot reach both outcome pools')
            if chosen_success is None:
                chosen_success = [i for i, outcome in enumerate(successes) if outcome.frequency == frequency] or None
            if chosen_failure is None:
                chosen_failure = [i for i, outcome in enumerate(failures) if outcome.frequency == frequency] or None
            if chosen_success is None or chosen_failure is None:
                used.add(frequency)
                frequency = fallback(used)
        for indices, outcomes in ((chosen_success, successes), (chosen_failure, failures)):
            if any(outcomes[i].weight < 0 for i in indices) or sum(outcomes[i].weight for i in indices) <= 0:
                raise ValueError('Native outcome weights are not valid probabilities')
        success_total = sum(successes[i].weight for i in chosen_success)
        failure_total = sum(failures[i].weight for i in chosen_failure)
        for success in chosen_success:
            for failure in chosen_failure:
                weight = mass * successes[success].weight / success_total * failures[failure].weight / failure_total
                if weight:
                    combined[(success, failure)] += weight
    return dict(combined)


def eligible_projection(patrol, successes, failures):
    """Run native eligibility on private lists/outcomes, using a candidate witness."""
    from scripts.events_module.patrol.patrol_outcome import PatrolOutcome
    shadow = copy(patrol)
    shadow.patrol_cats = list(patrol.patrol_cats)
    def witness(outcome, projected):
        candidates = outcome._companion_stat_candidates(projected)
        if candidates:
            outcome.stat_cat = candidates[0]
    def cloned(outcomes):
        rows = []
        for outcome in outcomes:
            item = copy(outcome)
            item._get_stat_cat = MethodType(witness, item)
            rows.append(item)
        return rows
    allowed_success = PatrolOutcome.prepare_allowed_outcomes(cloned(successes), shadow)
    allowed_failure = PatrolOutcome.prepare_allowed_outcomes(cloned(failures), shadow)
    return shadow, allowed_success, allowed_failure


def weighted_ranges(patrol, category, forced=None):
    from scripts.events_module.event_filters import _companion_frequency, find_new_frequency
    initial = {key: count / 10 for key, count in Counter(_companion_frequency(roll) for roll in range(1, 11)).items()}
    event = patrol.patrol_event
    rows = []
    for label, successes, failures in (('Proceed', event.success_outcomes, event.fail_outcomes),
                                      ('Antagonize', event.antag_success_outcomes, event.antag_fail_outcomes)):
        if not successes or not failures:
            continue
        shadow, successes, failures = eligible_projection(patrol, successes, failures)
        weights = outcome_pair_weights(successes, failures, initial, find_new_frequency)
        evaluated, weighted = [], 0.0
        for (success, failure), weight in weights.items():
            chance, _, members, context = shadow._companion_chance(successes[success], failures[failure])
            chances = [chance] if category != 'date' else [shadow._companion_date_chance(jitter) for jitter in range(-20, 21)]
            probabilities = [roll_probability(shadow._companion_chance_limit(value)[0]) for value in chances]
            if type(forced) is bool:
                probabilities = [100.0 if forced else 0.0]
            weighted += weight * sum(probabilities) / len(probabilities)
            evaluated.append((min(probabilities), max(probabilities), members, context))
        low, high = min(evaluated, key=lambda row: row[0]), max(evaluated, key=lambda row: row[1])
        rows.append(PatrolRange(label, low[0], high[1], len(weights), low[3], tuple(low[2]), tuple(high[2]),
                                max(0.0, min(100.0, weighted)), (len(successes), len(failures))))
    return tuple(rows)


def reachable_outcomes(patrol, successes, failures):
    """Private eligible outcomes reachable through native frequency/weight rules."""
    from scripts.events_module.event_filters import _companion_frequency, find_new_frequency
    initial = {key: count / 10 for key, count in Counter(_companion_frequency(roll) for roll in range(1, 11)).items()}
    _, successes, failures = eligible_projection(patrol, successes, failures)
    if not successes or not failures:
        return []
    pairs = outcome_pair_weights(successes, failures, initial, find_new_frequency)
    return ([successes[i] for i in sorted({pair[0] for pair in pairs})]
            + [failures[i] for i in sorted({pair[1] for pair in pairs})])


def roll_probability(threshold):
    # Native roll: int(random.random() * 120) < threshold.
    return max(0, min(120, ceil(threshold))) / 120 * 100


def conditional_ranges(patrol, category, forced=None):
    if patrol.patrol_event is None or not patrol.patrol_cats:
        return ()
    event = patrol.patrol_event
    rows = []
    for label, successes, failures in (
        ('Proceed', event.success_outcomes, event.fail_outcomes),
        ('Antagonize', event.antag_success_outcomes, event.antag_fail_outcomes)):
        if not successes or not failures:
            continue
        evaluated = []
        for success in successes:
            for failure in failures:
                chance, _, members, context = patrol._companion_chance(success, failure)
                chances = [chance]
                if category == 'date':
                    chances = [patrol._companion_date_chance(jitter) for jitter in range(-20, 21)]
                probabilities = [roll_probability(patrol._companion_chance_limit(value)[0]) for value in chances]
                if type(forced) is bool:
                    probabilities = [100.0 if forced else 0.0]
                evaluated.append((min(probabilities), max(probabilities), members, context))
        low = min(evaluated, key=lambda row: row[0])
        high = max(evaluated, key=lambda row: row[1])
        rows.append(PatrolRange(label, low[0], high[1], len(evaluated), low[3],
                                tuple(low[2]), tuple(high[2])))
    return tuple(rows)
