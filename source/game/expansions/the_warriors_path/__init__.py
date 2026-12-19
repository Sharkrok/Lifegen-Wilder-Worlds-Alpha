from .assessments import deceased_mentor, wt_assess
from .training import th_available, th_pairs, th_partner, th_session
from .duty import DutyRules, tick_duty_active, patrol_allowed, duty_summary


def register_import_review(core):
    from .import_records import issues

    core.provide("the-warriors-path", "the-warriors-path.import-records", issues)


def register_duty(core, *, owner, event_factory):
    if (
        not callable(getattr(owner, "fetch_cat", None))
        or not hasattr(owner, "all_cats_list")
        or not callable(event_factory)
    ):
        raise ValueError(
            "Tick-duty registration needs the cat repository and native event adapter"
        )
    rules = DutyRules(owner, event_factory)
    for name, provider in (
        ("duty-active", tick_duty_active),
        ("duty-patrol-allowed", patrol_allowed),
        ("duty-summary", duty_summary),
        ("duty-assign", rules.assign),
        ("duty-expire", rules.expire),
        ("duty-count", rules.count),
    ):
        core.provide("the-warriors-path", "the-warriors-path." + name, provider)


def register_training(core, *, owner, skill_factory, drills, skill_labels):

    if not callable(getattr(owner, "fetch_cat", None)) or not hasattr(
        owner, "all_cats_list"
    ):
        raise ValueError("Training registration needs the game cat repository")
    drills = tuple(drills)
    if (
        not callable(skill_factory)
        or not drills
        or any(
            not isinstance(label, str)
            or not label
            or path not in skill_labels
            or not isinstance(skill_labels[path], str)
            or not skill_labels[path]
            for label, path in drills
        )
        or len({label for label, _ in drills}) != len(drills)
    ):
        raise ValueError("Training registration needs native skill and drill adapters")
    labels = {path: skill_labels[path] for _, path in drills}

    def session(game, focus, learn=False):
        return th_session(
            game,
            focus,
            learn,
            owner=owner,
            skill_factory=skill_factory,
            drills=drills,
            skill_labels=labels,
        )

    core.provide("the-warriors-path", "the-warriors-path.training-session", session)
    core.provide(
        "the-warriors-path",
        "the-warriors-path.training-partner",
        lambda game: th_partner(game, owner=owner),
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.training-drills", lambda: drills
    )
    from .training import practice_records

    core.provide(
        "the-warriors-path", "the-warriors-path.training-progress", practice_records
    )
    from .activities import (
        current,
        completed_outing,
        completed_camp_work,
        active_outside,
    )

    core.provide("the-warriors-path", "the-warriors-path.weekly-activities", current)
    from .time_slots import departure_error

    core.provide(
        "the-warriors-path", "the-warriors-path.time-slot-error", departure_error
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.outdoor-context", completed_outing
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.camp-work-context", completed_camp_work
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.active-outside", active_outside
    )
    from .activity_native import (
        free_outing_error,
        assigned_patrol_execution,
        origin_search_time,
        clinic_time,
    )
    from .activity_native import participant_time_error, refuge_task_time

    core.provide(
        "the-warriors-path",
        "the-warriors-path.participant-time-error",
        participant_time_error,
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.refuge-task-time", refuge_task_time
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.free-outing-error", free_outing_error
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.assigned-patrol-execution",
        assigned_patrol_execution,
    )
    core.provide(
        "the-warriors-path", "the-warriors-path.origin-search-time", origin_search_time
    )
    core.provide("the-warriors-path", "the-warriors-path.clinic-time", clinic_time)
    from .nursery_work_time import reserve as nursery_work_time

    core.provide(
        "the-warriors-path", "the-warriors-path.nursery-work-time", nursery_work_time
    )
    from .patient_rest_time import reserve as patient_rest_time

    core.provide(
        "the-warriors-path", "the-warriors-path.patient-rest-time", patient_rest_time
    )
    from .mentor_lesson_time import reserve as mentor_lesson_time

    core.provide(
        "the-warriors-path", "the-warriors-path.mentor-lesson-time", mentor_lesson_time
    )
    from .mentor_field_route import route as mentor_field_route

    core.provide(
        "the-warriors-path", "the-warriors-path.mentor-field-route", mentor_field_route
    )
    from .nursery_lessons import offers as nursery_lessons

    core.provide(
        "the-warriors-path", "the-warriors-path.nursery-lessons", nursery_lessons
    )


def register_assessments(core, *, owner, rng, event_factory, readiness=None):
    if not callable(getattr(owner, "fetch_cat", None)) or not hasattr(
        owner, "all_cats_list"
    ):
        raise ValueError("Assessment registration needs the game cat repository")
    if (
        not callable(event_factory)
        or not callable(getattr(rng, "random", None))
        or not callable(getattr(rng, "choice", None))
    ):
        raise ValueError("Assessment registration needs event and randomness adapters")

    def assess(cat, game, manual=False):
        return wt_assess(
            cat,
            game,
            owner,
            rng,
            manual,
            event_factory=event_factory,
            readiness=readiness,
        )

    def gate(cat, new_rank, game, *, background=False):
        if (
            str(new_rank) != "warrior"
            or str(cat.status.rank) != "apprentice"
            or cat.dead
            or not getattr(game, "clan", None)
        ):
            return True
        if (
            str(cat.status.group_ID) != "1"
            and not cat.mentor
            and deceased_mentor(cat, owner) is None
            and hasattr(cat, "update_mentor")
        ):
            cat.update_mentor()
        return wt_assess(
            cat,
            game,
            owner,
            rng,
            event_factory=event_factory,
            visible=not background,
            readiness=readiness,
        )[0]

    core.provide("the-warriors-path", "the-warriors-path.assessment", assess)
    core.provide("the-warriors-path", "the-warriors-path.promotion-assessment", gate)
    core.provide(
        "the-warriors-path", "the-warriors-path.training-availability", th_available
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.training-pairs",
        lambda game: th_pairs(game, owner=owner),
    )
    from .assessment_native import register as register_choices

    register_choices(
        core, owner=owner, rng=rng, event_factory=event_factory, readiness=readiness
    )
    from .assessment_news import catch_story, facts as assessment_facts

    core.provide(
        "the-warriors-path", "the-warriors-path.assessment-catch",
        lambda hunter, game, retold=False: catch_story(hunter, owner, game, retold=retold),
    )

    def conversation_news(speaker):
        from scripts.game_structure import game

        return assessment_facts(speaker, owner, game)

    core.provide(
        "the-warriors-path", "the-warriors-path.conversation-news", conversation_news
    )

    def assessment_readiness(learner):
        from scripts.game_structure import game
        from .assessments import readiness_reason

        return readiness_reason(learner, game, owner, readiness)

    core.provide(
        "the-warriors-path",
        "the-warriors-path.assessment-readiness",
        assessment_readiness,
    )
    core.provide(
        "the-warriors-path",
        "the-warriors-path.assessment-options",
        lambda: dict(readiness() if readiness is not None else {}),
    )
