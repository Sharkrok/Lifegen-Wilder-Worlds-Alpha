from copy import deepcopy

from wilder_worlds_core.hearing_jurisdiction import current_group
from . import activities, assessment_choices as choices
from .assessments import ASSESSMENT_HISTORY, wt_fit

FOCUS = "training progress check"
ANCHOR = "brook_training_check_start"


def note_lesson(pupil, mentor, game):
    from wilder_worlds_core.services import history_beginning

    data = history_beginning(pupil)
    old = data.get(ANCHOR, {})
    if old.get("mentor") != mentor.ID:
        data[ANCHOR] = dict(mentor=mentor.ID, tick=activities.tick(game))


def due(game, mentor, pupil, *, prior_teacher=False):
    if str(pupil.status.rank) != "apprentice" or not 7 <= pupil.moons < 10:
        return False
    state = (pupil.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    if state.get("passed"):
        return False
    previous = [
        row["week_tick"] - (3 if row.get("outcome") == "withdrawn" else 0)
        for row in state.get("progress_checks", [])
        if prior_teacher
        or row.get("mentor") == mentor.ID
        or row.get("assessor") == mentor.ID
    ]
    data = pupil.history.beginning or {}
    anchor = data.get(ANCHOR, {})
    if (prior_teacher or anchor.get("mentor") == mentor.ID) and type(
        anchor.get("tick")
    ) is int:
        previous.append(anchor["tick"])
    if not previous:
        lessons = [
            data.get(key, {}) for key in ("training_hollow", "mentor_field_lesson")
        ]
        previous = [
            row["week_tick"]
            for row in lessons
            if (prior_teacher or row.get("mentor") == mentor.ID)
            and type(row.get("week_tick")) is int
        ]
    if not previous:
        return False
    last = max(previous)
    return activities.tick(game) - last >= 4


def scheduled(game, mentor, pupils, *, row=None, owner=None):

    if (
        not 1 <= len(pupils) <= 5
        or game.clan.your_cat is not mentor
        and game.clan.your_cat not in pupils
    ):
        return False
    from .training_cohort import supervised

    for pupil in pupils:
        temporary = pupil.mentor != mentor.ID
        if temporary and (
            row is None or owner is None or not supervised(row, pupil, owner, game)
        ):
            return False
        if not due(game, mentor, pupil, prior_teacher=temporary):
            return False
    return True


def party(owner, game, identifier, revision):
    row = activities.plan(game, identifier, revision)
    if row["kind"] != "hunting" or row["focus"] != FOCUS or row["status"] != "planned":
        raise choices.AssessmentError(
            "That mentor-planned training check is no longer available."
        )
    if row.get("progress_review_order"):
        from .progress_orders import live as ordered_live

        error = ordered_live(row, owner, game)
        if error:
            raise choices.AssessmentError(error)
    controller = game.clan.your_cat
    mentor = owner.all_cats.get(row["leader"])
    from .training_cohort import pupils as members, supervised

    pupils = members(row, owner)
    if (
        not 1 <= len(pupils) <= 5
        or set(row["participants"]) != {row["leader"], *(cat.ID for cat in pupils)}
        or controller is not mentor
        and controller not in pupils
        or any(
            str(pupil.status.rank) != "apprentice"
            or not supervised(row, pupil, owner, game)
            for pupil in pupils
        )
        or not activities.live(row, owner, game)
    ):
        raise choices.AssessmentError(
            "The current mentor, apprentice or assigned group has changed."
        )
    if row["period"] == "night":
        raise choices.AssessmentError("This progress check needs daylight.")
    return row, mentor, controller if controller in pupils else pupils[0]


def preview(owner, game, identifier, revision):
    controller = game.clan.your_cat
    current = choices.session(controller)
    from .training_cohort import pending, preview as group_preview

    if (
        current
        and (current["status"] == "active" or pending(current))
        and current["plan"].get("source_assignment") != identifier
    ):
        raise choices.AssessmentError(
            "Finish or end the current assessment before opening another training check."
        )
    if current and current["plan"].get("source_assignment") == identifier:
        if pending(current):
            return group_preview(current, owner, game)
        return dict(session=deepcopy(current), reason="")
    row, mentor, pupil = party(owner, game, identifier, revision)
    from .assessment_native import field_context
    from . import activity_weather

    if activity_weather.announced(game, row["group"]):
        raise choices.AssessmentError(
            "The weather warning has postponed outdoor training checks."
        )
    people = {i: owner.all_cats[i] for i in row["participants"]}
    permanent = owner.all_cats[pupil.mentor]
    plan = field_context(
        pupil,
        permanent,
        mentor,
        None,
        people,
        game,
        row["group"],
        row["period"],
        [row["id"]],
        None,
        assignment=row,
        kind="progress",
        controller=controller,
    )
    plan.update(source_assignment=row["id"], source_revision=row["revision"])
    from .training_cohort import pupils as members, bind

    if (
        len(members(row, owner)) > 1
        or row.get("mentor_cover")
        or row.get("progress_review_order")
    ):
        plan = bind(plan, row, owner, game)
    return dict(plan=plan, session=None, reason="")


def begin(owner, game, identifier, revision, expected, *, rng, readiness):
    value = preview(owner, game, identifier, revision)
    if value["session"] is not None and value["session"]["status"] == "active":
        return value["session"]
    plan = value.get("plan")
    if plan is None:
        raise choices.AssessmentError("This training check has already ended.")

    def admission(controller, world, cats, options):
        party(cats, world, identifier, revision)
        return ""

    from .assessment_native import reserve

    return choices.begin(
        game.clan.your_cat,
        game,
        owner,
        plan,
        expected,
        rng=rng,
        readiness=readiness,
        reserve=lambda value: reserve(game, owner, value),
        admission=admission,
    )


def live(row, game, owner):
    if row["plan"].get("cohort_check"):
        from .training_cohort import live as group_live

        return group_live(row, owner, game)
    from . import time_slots

    plan = row["plan"]
    controller = game.clan.your_cat
    if controller.ID != plan.get("controller") or activities.tick(game) != plan["tick"]:
        return "The character or week has changed. End the interrupted training check."
    mentor, pupil = (owner.all_cats.get(plan[key]) for key in ("assessor", "actor"))
    if (
        mentor is None
        or pupil is None
        or pupil.mentor != mentor.ID
        or str(pupil.status.rank) != "apprentice"
        or not wt_fit(pupil, game)
        or not wt_fit(mentor, game)
        or any(
            current_group(cat, game.clan) != plan["group"] for cat in (mentor, pupil)
        )
    ):
        return "The assigned mentor or apprentice can no longer continue this check safely."
    booking = next(
        (r for r in time_slots.personal(game) if r["id"] == row["booking"]), None
    )
    if booking is None or booking["status"] != "active":
        return "The training check’s time reservation is no longer active."
    return ""
