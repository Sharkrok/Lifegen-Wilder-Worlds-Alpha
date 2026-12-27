from wilder_worlds_core.lesson_progress import practice_records


def competence(cat, path):
    values = [
        getattr(skill, "tier", 0)
        for skill in (cat.skills.primary, cat.skills.secondary)
        if skill is not None and skill.path == path and not skill.interest_only
    ]
    row = practice_records(cat).get(path.name)
    if row and row["points"]:
        values.append(3 * row["points"] / row["skill_cap"])
    return max(values, default=0)


def prepare(learner, mentor, path, ground, *, field=None):

    from math import isfinite

    pupil = competence(learner, path)
    teacher = competence(mentor, path)
    edge = learner.relationships.get(mentor.ID)
    trust = getattr(edge, "trust", 0)
    trust = (
        max(-100, min(100, trust))
        if type(trust) in (int, float) and isfinite(trust)
        else 0
    )
    personality = learner.personality
    limits = personality.facet_range
    lo, hi = limits
    steadiness = (
        max(-1, min(1, 2 * (personality.stability - lo) / (hi - lo) - 1))
        if hi > lo
        else 0
    )
    rows = [
        dict(
            name=str(learner.name) + ": relevant practice",
            change=0.025 * pupil,
            cat=learner.ID,
        ),
        dict(
            name=str(mentor.name) + ": relevant guidance",
            change=0.05 * teacher,
            cat=mentor.ID,
        ),
        dict(
            name="Trust in " + str(mentor.name),
            change=0.05 * trust / 100,
            cat=learner.ID,
        ),
        dict(
            name=str(learner.name) + ": composure",
            change=0.02 * steadiness,
            cat=learner.ID,
        ),
    ]
    if field:
        from wilder_worlds_core.field_conditions import LEVELS, catch_adjustment

        rows.append(dict(name="Prey availability: " + LEVELS[field["prey_level"]],
                         change=catch_adjustment(field) / 120))
    if ground["snow"] or ground["frozen"]:
        rows.append(dict(name="Snow or frozen footing", change=-0.05))
    elif ground["wet"]:
        rows.append(dict(name="Wet footing", change=-0.025))

    return _chance(dict(
        schema=1,
        learner=learner.ID,
        learner_name=str(learner.name),
        mentor=mentor.ID,
        mentor_name=str(mentor.name),
        path=path.name,
        components=rows,
    ))


def _chance(preparation):
    chance = max(0.20, min(0.95, 0.60 + sum(row["change"] for row in preparation["components"])))
    threshold = round(120 * chance)
    return dict(preparation, threshold=threshold, success_chance=threshold / 120)


def childhood_practice(preparation):
    # One relevant game counts like one tier of practice for this attempt.
    bonus = dict(name="Practice in the nursery", change=0.025, cat=preparation["learner"])
    return _chance(dict(preparation, components=[*preparation["components"], bonus]))


def native_chance(patrol):
    event = patrol.patrol_event
    preparation = event._ww_lesson_preparations[event._ww_lesson_learner]
    return (
        preparation["threshold"],
        "",
        (),
        dict(lesson=preparation, size=len(patrol.patrol_cats)),
    )


def install_influence():

    from functools import wraps
    from scripts.cat.cats import Cat
    from scripts.events_module.patrol.patrol_outcome import PatrolOutcome

    if PatrolOutcome.__dict__.get("_ww_explicit_lesson_influence", False):
        return
    original = PatrolOutcome._handle_mentor_app

    @wraps(original)
    def influence(outcome, patrol):
        if not getattr(patrol.patrol_event, "_ww_mentor_lesson", False):
            return original(outcome, patrol)

        for cat in patrol.patrol_cats:
            mentor = Cat.fetch_cat(cat.mentor)
            if mentor in patrol.patrol_cats:
                changed = cat.personality.mentor_influence(mentor.personality)
                if changed:
                    cat.history.add_facet_mentor_influence(
                        mentor.ID, changed[0], changed[1]
                    )
        return ""

    PatrolOutcome._handle_mentor_app = influence
    PatrolOutcome._ww_explicit_lesson_influence = True
