from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank as gv_rank, history_beginning
from .duty import tick_duty_active
from copy import deepcopy


WARRIOR_MENTOR_RANKS = frozenset(("warrior", "deputy", "leader"))
DRILL_SKILLS = {
    "Sparring": "Fighting",
    "Footwork": "Running",
    "Ambush": "Ambushing",
    "Brawling": "Brawling",
    "Climbing": "Climbing",
}

from wilder_worlds_core.lesson_progress import (
    LESSONS,
    PRACTICE,
    practice_records,
    lesson_estimate,
    lesson_reward,
)


def lesson_preview(game, owner, identifier, revision, *, focus=None):

    from . import activities

    row = activities.plan(game, identifier, revision)
    player = game.clan.your_cat
    focus = row["focus"] if focus is None else focus
    from .climbing import problem

    if blocked := problem({**row, "focus": focus}, owner, game):
        raise activities.ActivityError(blocked)
    if (
        row["kind"] != "training"
        or row["status"] != "planned"
        or player.ID not in row["participants"]
        or not activities.live(
            row, owner, game, allow_unsafe_lesson=focus != row["focus"]
        )
    ):
        raise activities.ActivityError(
            "This training group is no longer available. Review this week’s plans."
        )
    if focus != row["focus"] and row["leader"] != player.ID:
        raise activities.ActivityError(
            "Your mentor has chosen " + row["focus"] + " for this session."
        )
    if focus != row["focus"] and (
        any(i != player.ID for i in row["requests"])
        or any(i != player.ID for i in row["mentors"].values())
    ):
        raise activities.ActivityError(
            "This group is already committed to its assigned drill. Review that lesson instead."
        )
    from .activity_native import drills

    path = dict(drills(game)).get(focus)
    if path is None:
        raise activities.ActivityError("Choose an available training exercise.")
    from .mentor_outings import learners, lesson_signal
    from .lesson_outcomes import prepare
    from wilder_worlds_core.ground_conditions import snapshot

    ground = snapshot(game, row["group"], player)
    pupils = []
    for cat in learners(row, owner):
        mentor = owner.all_cats[row["mentors"][cat.ID]]
        skill = next(
            (
                s
                for s in (cat.skills.primary, cat.skills.secondary)
                if s and s.path == path
            ),
            None,
        )
        estimate = lesson_estimate(focus, cat, mentor, skill, path=path)
        from .assessments import experience_target

        pupils.append(
            dict(
                cat=cat,
                mentor=mentor,
                estimate=estimate,
                signal=lesson_signal(mentor, cat) if player is mentor or player is cat else None,
                preparation=prepare(cat, mentor, path, ground),
                assessment_goal=experience_target(cat, mentor)
                if str(cat.status.rank) == "apprentice"
                else None,
                separate=skill is None
                and cat.skills.primary is not None
                and cat.skills.secondary is not None,
            )
        )
    if not pupils:
        raise activities.ActivityError(
            "There are no assigned apprentices for this lesson."
        )
    from .activity_native import start_allowed

    start_allowed({**row, "focus": focus}, game, owner=owner)
    reason = activities.request_error(owner, game, row)
    if not reason and not any(
        any(v[k] > 0 for k in ("gain", "experience_gain", "practice_experience_gain"))
        for pupil in pupils
        for v in pupil["estimate"]["outcomes"].values()
    ):
        reason = "These apprentices have reached this drill’s practice limits. Choose another exercise."
    return dict(row=row, focus=focus, path=path, pupils=pupils, reason=reason)


def scheduled(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return (
        runtime is not None
        and "the-warriors-path.weekly-activities" in runtime.capabilities
    )


def th_available(cat, game):
    group = current_group(game.clan.your_cat, game.clan)
    if not member(cat, group) or cat.moons < 6 or cat.illnesses or cat.not_working():
        return False
    status = cat.status
    if (
        status.is_shunned(group)
        or status.is_lost(group)
        or status.is_exiled(group)
        or tick_duty_active(cat, game)
    ):
        return False
    if scheduled(game):
        from .activities import assigned

        row = assigned(cat, game)
        if row is not None and (
            row["kind"] != "training" or row["status"] != "planned"
        ):
            return False
    return True


def th_pairs(game, *, owner):
    if scheduled(game):
        from .activities import training_pairs

        return training_pairs(owner, game)
    pairs = []
    for app in owner.all_cats_list:
        if gv_rank(app) != "apprentice" or not th_available(app, game):
            continue
        mentor = owner.fetch_cat(app.mentor)
        if (
            not th_available(mentor, game)
            or gv_rank(mentor) not in WARRIOR_MENTOR_RANKS
        ):
            continue
        pairs.append((mentor, app))
    mc = game.clan.your_cat
    pairs.sort(key=lambda pair: (mc not in pair, str(pair[0].ID), str(pair[1].ID)))
    return pairs


def th_partner(game, *, owner):
    mc = game.clan.your_cat
    pairs = [pair for pair in th_pairs(game, owner=owner) if mc in pair]
    selected = getattr(game, "_wt_apprentice", None)
    return next(
        (pair for pair in pairs if str(pair[1].ID) == str(selected)),
        pairs[0] if pairs else None,
    )


def th_session(game, focus, learn=False, *, owner, skill_factory, drills, skill_labels):

    pair = th_partner(game, owner=owner)
    solo = pair is None
    mentor, actor = (None, game.clan.your_cat) if solo else pair
    if scheduled(game) and pair is None:
        return (
            False,
            "Training needs your assigned mentor or apprentice group. Open This week to review the available lessons.",
        )
    if scheduled(game) and pair is not None:
        if focus not in dict(drills):
            return False, "Choose a training exercise."
        from . import activities, activity_native

        row = activities.assigned(actor, game)
        if row is None or row["kind"] != "training":
            return (
                False,
                "Your mentor has not scheduled training this week. Open This week to see their plans.",
            )
        if focus != row["focus"]:
            if row["leader"] != game.clan.your_cat.ID:
                return False, "Your mentor has chosen " + row[
                    "focus"
                ] + " for this session."
            row = activities.change_own_plan(
                owner, game, row["id"], row["revision"], "training", focus
            )
        decision = activity_native.request(
            row["id"], row["revision"], owner=owner, game=game
        )
        if decision["status"] != "approved":
            return False, decision["text"]
        return activity_native.train(
            game,
            owner,
            row["id"],
            row["revision"],
            skill_factory=skill_factory,
            learn=learn,
            learner=actor,
        )
    if solo and (
        not th_available(actor, game)
        or gv_rank(actor) not in ("warrior", "leader", "deputy")
    ):
        return (
            False,
            "You must be fit for training, or accompany your available mentor.",
        )
    month = int(game.clan.age)
    history = actor.history.beginning or {}
    previous = history.get("training_hollow", {})
    if not isinstance(previous, dict):
        raise ValueError("The saved training session needs review.")
    if previous.get("moon") == month:
        return (
            False,
            "Your training session is complete for this moon. You can stay and watch.",
        )
    path = dict(drills).get(focus)
    if path is None:
        return False, "Choose a training exercise."
    skill = next(
        (
            value
            for value in (actor.skills.primary, actor.skills.secondary)
            if value is not None and value.path == path
        ),
        None,
    )
    if skill is None:
        if actor.skills.primary is None:
            slot = "primary"
        elif actor.skills.secondary is None:
            slot = "secondary"
        elif not learn:
            return False, "Choose Learn to confirm replacing the secondary skill."
        else:
            slot = "secondary"
        skill = skill_factory(path, 0, interest_only=True)
        setattr(actor.skills, slot, skill)
    if skill.points >= skill.point_range[1]:
        return False, "This skill has reached its maximum. Choose another drill."
    mentor_skill = (
        None
        if solo
        else next(
            (
                value
                for value in (mentor.skills.primary, mentor.skills.secondary)
                if value is not None and value.path == path
            ),
            None,
        )
    )
    before_points, before_experience = skill.points, actor.experience
    skill.points += (
        3 if solo else 4 + (mentor_skill.tier if mentor_skill is not None else 0)
    )
    actor.experience += 3 if solo else 4
    gained_points = skill.points - before_points
    gained_experience = actor.experience - before_experience
    record = dict(previous)
    record.update(
        moon=month,
        mentor=None if solo else str(mentor.ID),
        focus=focus,
        gain=gained_points,
        points=skill.points,
        experience_gain=gained_experience,
    )
    if solo:
        record["solo"] = True
    else:
        record.pop("solo", None)
    history_beginning(actor)["training_hollow"] = record
    label = skill_labels[path]
    text = (
        str(actor.name) + " practices " + focus.lower() + " at the hollow."
        if solo
        else str(mentor.name)
        + " guides "
        + str(actor.name)
        + " through "
        + focus.lower()
        + "."
    )
    return True, (
        text
        + " "
        + str(actor.name)
        + " gains "
        + str(gained_points)
        + " "
        + label
        + " skill points and "
        + str(gained_experience)
        + " experience. Rest until next moon before another session."
    )
