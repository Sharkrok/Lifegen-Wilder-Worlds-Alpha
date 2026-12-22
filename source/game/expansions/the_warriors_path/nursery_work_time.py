from copy import deepcopy

from wilder_worlds_core.hearing_jurisdiction import current_group
from . import activities, time_slots


def reserve(game, people, *, kit, identifier=None, expected=None, summary=None):
    from .activity_native import environment

    owner, actual = environment()
    actor = people[0] if people else None
    if (
        game is not actual
        or actor is None
        or len({cat.ID for cat in people}) != len(people)
        or any(owner.all_cats.get(cat.ID) is not cat for cat in people)
    ):
        return (
            None,
            "The nursery caregiver and supervisor must be your actual available team.",
        )
    value = activities.current(game)
    if value is None:
        return None, "Review This week before beginning nursery work."
    group = current_group(actor, game.clan)
    if (
        group is None
        or group != current_group(game.clan.your_cat, game.clan)
        or any(not activities.fit(cat, group, game, allow_duty=True) for cat in people)
    ):
        return None, "Everyone helping with nursery work must be present and fit."
    from wilder_worlds_core.nursery_activities import activity_kit
    from wilder_worlds_core.childhood import present
    from wilder_worlds_core.recovery_moments import contagious

    if (
        kit in people
        or not activity_kit(kit, group)
        or not present(kit, owner, game)
        or kit.not_working()
        or contagious(kit)
    ):
        return (
            None,
            "The kit must be present and well enough to join the nursery activity.",
        )
    participants = [*people, kit]
    if any(
        row["status"] == "active"
        for cat in participants
        for row in time_slots.appointments(cat, game)
    ):
        return None, "Finish the current outing before beginning nursery work."
    crew = {cat.ID for cat in people}
    compatible = [
        row
        for row in value["plans"]
        if row["status"] == "planned"
        and row["kind"] == "camp"
        and not row.get("camp_watch")
        and not row.get("optional")
        and set(row["participants"]) == crew
        and row["leader"] in crew
        and activities.live(row, owner, game)
        and all(
            not time_slots.error(cat, row["period"], game, exclude=row["id"])
            for cat in participants
        )
    ]
    assignment = compatible[0] if compatible else None
    if assignment is not None:
        timing = dict(
            period=assignment["period"],
            assignment=assignment["id"],
            revision=assignment["revision"],
        )
    else:
        required = [
            row
            for cat in people
            if activities.apprentice(cat)
            for row in time_slots.appointments(cat, game)
            if row["status"] == "planned" and row.get("mentors", {}).get(cat.ID) in crew
        ]
        if required:
            return (
                None,
                "Complete your assigned outing first, or use a shared camp-duty assignment for nursery work.",
            )
        period = next(
            (
                period
                for period in ("daytime", "dusk", "dawn")
                if all(
                    time_slots.occupant(cat, period, game) is None
                    and not time_slots.field_used(cat, period, game)
                    for cat in participants
                )
            ),
            None,
        )
        if period is None:
            return (
                None,
                "There is no shared daytime, dusk or dawn slot left for nursery work this week.",
            )
        timing = dict(period=period, assignment=None)
    if identifier is None:
        return timing, ""
    if not isinstance(identifier, str) or not identifier or expected != timing:
        raise activities.ActivityError(
            "The nursery-work time changed. Review the activity again."
        )
    updated = deepcopy(value)
    if assignment is not None:
        row = next(row for row in updated["plans"] if row["id"] == assignment["id"])
        row.update(
            status="completed",
            revision=row["revision"] + 1,
            summary=summary,
            native_patrol=identifier,
            nursery_source=identifier,
        )
        row["participants"].append(kit.ID)
        row["names"][kit.ID] = str(kit.name)
    else:
        if any(row["id"] == identifier for row in updated.get("personal_outings", [])):
            raise activities.ActivityError(
                "This nursery activity has already used its time."
            )
        row = dict(
            id=identifier,
            receipt_version=1,
            source_id=identifier,
            tick=activities.tick(game),
            revision=0,
            group=group,
            leader=people[-1].ID,
            decided_by=actor.ID,
            participants=[cat.ID for cat in participants],
            requests={},
            mentors={
                cat.ID: str(cat.mentor) for cat in people if activities.apprentice(cat)
            },
            names={cat.ID: str(cat.name) for cat in participants},
            period=timing["period"],
            kind="camp",
            focus="supervised nursery work" if len(people) > 1 else "nursery work",
            status="completed",
            nursery_source=identifier,
            native_patrol=identifier,
            summary=summary,
        )
        time_slots.check_personal(row, updated["tick"])
        updated.setdefault("personal_outings", []).append(row)
    time_slots.validate(updated)
    activities._write(game, updated)
    return timing, ""
