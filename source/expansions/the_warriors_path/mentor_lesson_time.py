from copy import deepcopy

from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import rank
from . import activities, time_slots


def reserve(
    game, teacher, pupil, *, identifier=None, expected=None, period=None, summary=None
):
    from .activity_native import environment

    owner, actual = environment()
    if game is not actual or game.clan.your_cat not in (teacher, pupil):
        return None, "This mentorship lesson belongs to a different character."
    group = current_group(pupil, game.clan)
    if (
        group is None
        or rank(pupil) != "apprentice"
        or rank(teacher) not in ("warrior", "deputy", "leader")
        or str(pupil.mentor) != teacher.ID
        or pupil.ID not in teacher.apprentice
        or any(not activities.fit(cat, group, game) for cat in (teacher, pupil))
    ):
        return (
            None,
            "The assigned mentor and apprentice must both be fit and available in camp.",
        )
    value = activities.current(game)
    if value is None:
        return None, "Open This week before requesting an extra mentor lesson."
    appointments = [
        row for cat in (teacher, pupil) for row in time_slots.appointments(cat, game)
    ]
    if any(row["status"] == "active" for row in appointments):
        return None, "Finish the current outing before starting an extra lesson."
    if any(
        row["status"] == "planned" and not row.get("optional") for row in appointments
    ):
        return (
            None,
            "Complete the assigned duties first. Assigned training begins from This week; this is an extra camp lesson.",
        )
    strict = str(teacher.personality.trait) in (
        "strict",
        "disciplined",
        "fierce",
        "bloodthirsty",
        "vengeful",
    )
    candidates = (
        (period,)
        if period is not None
        else ("dawn", "daytime", "dusk")
        if strict
        else ("daytime", "dusk", "dawn")
    )
    order = {name: n for n, name in enumerate(time_slots.PERIODS)}
    latest = max(
        (order[row["period"]] for row in appointments if row["status"] == "completed"),
        default=-1,
    )
    chosen = next(
        (
            item
            for item in candidates
            if item in time_slots.PERIODS
            and order[item] > latest
            and all(
                not time_slots.error(cat, item, game)
                and not time_slots.field_used(cat, item, game)
                for cat in (teacher, pupil)
            )
        ),
        None,
    )
    if chosen is None:
        return (
            None,
            "The mentor and apprentice have no shared free training time left. Choose another week.",
        )
    timing = dict(
        tick=value["tick"],
        period=chosen,
        group=group,
        mentor=teacher.ID,
        learner=pupil.ID,
        names={teacher.ID: str(teacher.name), pupil.ID: str(pupil.name)},
    )
    if identifier is None:
        return timing, ""
    if not isinstance(identifier, str) or not identifier or timing != expected:
        raise activities.ActivityError(
            "The extra lesson time changed. Review the request again."
        )
    updated = deepcopy(value)
    if any(row["id"] == identifier for row in updated.get("personal_outings", [])):
        raise activities.ActivityError(
            "This lesson has already used its reserved time."
        )
    row = dict(
        id=identifier,
        receipt_version=1,
        source_id=identifier,
        tick=value["tick"],
        revision=0,
        group=group,
        leader=teacher.ID,
        decided_by=teacher.ID,
        participants=[teacher.ID, pupil.ID],
        requests={},
        mentors={pupil.ID: teacher.ID},
        names=timing["names"],
        period=chosen,
        kind="camp",
        focus="extra mentor lesson",
        status="completed",
        native_patrol=identifier,
        summary=summary
        or str(teacher.name)
        + " and "
        + str(pupil.name)
        + " set aside this period for a camp lesson.",
    )
    time_slots.check_personal(row, updated["tick"])
    updated.setdefault("personal_outings", []).append(row)
    time_slots.validate(updated)
    activities._write(game, updated)
    return timing, ""
