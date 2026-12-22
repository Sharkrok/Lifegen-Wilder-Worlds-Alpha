"""Check the chosen encounter against the actual patrol before showing its intro."""

from copy import copy


def relationship_effects(blocks):
    effects = []
    for block in blocks:
        sources = block.get("cats_from")
        if (
            block.get("mutual")
            and sources
            and sources == block.get("cats_to")
            and all(role in ("patrol", "app1", "app2", "app3", "app4", "app5", "app6") for role in sources)
            and not (block.get("log") or {}).get("cats_to")
        ):
            block = dict(block, mutual=False)
        effects.append(block)
    return effects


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
        # Encounter templates can be shared by other teams.
        event = copy(event)
        from integration.core_features.patrol_choices import apply_outcome_subset

        apply_outcome_subset(event, {"antag_success_outcomes": [], "antag_fail_outcomes": []})
    return event


def select(patrol, preferred, normal, choices, project):
    from .kittypet_search import trap_patrol

    extra = trap_patrol(patrol, preferred)
    if extra is not None and (ready := available(patrol, extra, project)) is not None:
        return ready
    # Keep the original draw, including romance, when it works. Only check
    # additional candidates when the selected story cannot finish.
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
        intro_text="The trail narrows to a whisker's breadth and bends out of sight. There's a rustle just around the bend.",
        decline_text="The rustling fades as the patrol doubles back.",
        success_outcomes=[outcome_class(text="A dry leaf skitters across the trail. All that creeping about for a leaf!")],
        fail_outcomes=[outcome_class(success=False, text="The trail ends in a snarl of thorns. Whatever made that noise is quiet now.")],
    )
