"""Check the chosen encounter against the actual patrol before showing its intro."""

from copy import copy


def available(patrol, event, project):
    if not event.success_outcomes or not event.fail_outcomes:
        return None
    trial = copy(patrol)
    trial.patrol_event = event
    if trial.random_cat is None and trial.patrol_cats:
        trial.random_cat = (trial.patrol_leader if trial.patrol_leader in trial.patrol_cats
                            else trial.patrol_cats[0])
    _, wins, losses = project(trial, event.success_outcomes, event.fail_outcomes)
    if not wins or not losses:
        return None
    if event.antag_success_outcomes or event.antag_fail_outcomes:
        if event.antag_success_outcomes and event.antag_fail_outcomes:
            _, wins, losses = project(trial, event.antag_success_outcomes, event.antag_fail_outcomes)
            if wins and losses:
                return event
        event = copy(event)
        event.antag_success_outcomes = []
        event.antag_fail_outcomes = []
    return event


def select(patrol, preferred, normal, choices, project):
    if preferred is not None:
        ready = available(patrol, preferred, project)
        if ready is not None:
            return ready
    remaining = [item for item in normal if item is not preferred and item.weight > 0]
    while remaining:
        candidate = choices(remaining, weights=[item.weight for item in remaining])[0]
        ready = available(patrol, candidate, project)
        if ready is not None:
            return ready
        remaining = [item for item in remaining if item is not candidate]
    return None


def quiet_patrol(event_class, outcome_class):
    return event_class(
        patrol_id="ww_quiet_path",
        intro_text="The path ahead is quiet. Should the patrol keep going?",
        decline_text="The patrol turns back toward camp.",
        success_outcomes=[outcome_class(text="The patrol follows the path to its end and heads home.")],
        fail_outcomes=[outcome_class(success=False, text="The path disappears into thick brush. The patrol turns back.")],
    )
