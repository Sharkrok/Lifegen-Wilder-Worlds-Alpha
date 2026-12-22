from copy import deepcopy
from wilder_worlds_core.hearing_jurisdiction import current_group
from . import activities, time_slots


def reserve(game, actor, *, identifier=None, expected=None, summary=None):
    from .activity_native import environment
    from wilder_worlds_core.recovery_moments import present
    from wilder_worlds_core.patient_rest import recoverable

    owner, actual = environment()
    if (
        actual is not game
        or actor is not game.clan.your_cat
        or not present(actor, owner, game)
        or not recoverable(actor)
    ):
        return None, "Only your current patient can set aside this rest time."
    value = activities.current(game)
    if value is None:
        return None, "Review This week before setting aside recovery time."
    appointments = time_slots.appointments(actor, game)
    if any(row["status"] == "active" for row in appointments):
        return None, "Finish your current activity before settling down to rest."
    group = current_group(actor, game.clan)
    assignments = [
        row
        for row in value["plans"]
        if row["status"] == "planned"
        and row["kind"] == "rest"
        and row["participants"] == [actor.ID]
        and row["group"] == group
        and not time_slots.error(actor, row["period"], game, exclude=row["id"])
        and not time_slots.field_used(actor, row["period"], game)
    ]
    assignment = assignments[0] if assignments else None
    latest = max(
        (
            time_slots.PERIODS.index(row["period"])
            for row in appointments
            if row["status"] == "completed"
        ),
        default=-1,
    )
    if (
        assignment is not None
        and time_slots.PERIODS.index(assignment["period"]) <= latest
    ):
        assignment = None
    period = (
        assignment["period"]
        if assignment
        else next(
            (
                period
                for period in ("daytime", "dusk", "night", "dawn")
                if time_slots.PERIODS.index(period) > latest
                and not time_slots.departure_error(actor, period, game)
            ),
            None,
        )
    )
    if period is None:
        return (
            None,
            "All remaining activity time is committed this week. Your existing care continues; choose rest again next week.",
        )
    timing = dict(
        tick=value["tick"],
        group=group,
        period=period,
        assignment=assignment["id"] if assignment else None,
    )
    if assignment:
        timing["revision"] = assignment["revision"]
    if identifier is None:
        return timing, ""
    if not isinstance(identifier, str) or not identifier or timing != expected:
        raise activities.ActivityError(
            "Your recovery time changed. Review the rest choice again."
        )
    updated = deepcopy(value)
    if assignment:
        row = next(row for row in updated["plans"] if row["id"] == assignment["id"])
        row.update(
            status="completed",
            revision=row["revision"] + 1,
            summary=summary,
            patient_rest_source=identifier,
        )
    else:
        if any(row["id"] == identifier for row in updated.get("personal_outings", ())):
            raise activities.ActivityError("This recovery time has already been used.")
        row = dict(
            id=identifier,
            receipt_version=1,
            source_id=identifier,
            tick=value["tick"],
            revision=0,
            group=group,
            leader=actor.ID,
            decided_by=actor.ID,
            participants=[actor.ID],
            requests={},
            mentors={},
            names={actor.ID: str(actor.name)},
            period=period,
            kind="rest",
            focus="patient rest",
            status="completed",
            patient_rest_source=identifier,
            native_patrol=identifier,
            summary=summary,
        )
        time_slots.check_personal(row, updated["tick"])
        updated.setdefault("personal_outings", []).append(row)
    from wilder_worlds_core.recovery_care import record_activity

    for earlier in value["plans"] + value.get("personal_outings", []):
        if (
            earlier["status"] == "completed"
            and earlier["kind"] != "rest"
            and actor.ID in earlier["participants"]
        ):
            record_activity(game, actor, earlier)
    time_slots.validate(updated)
    activities._write(game, updated)
    return timing, ""
