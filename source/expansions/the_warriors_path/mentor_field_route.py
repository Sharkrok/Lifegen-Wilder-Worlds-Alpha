from copy import deepcopy
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import rank
from . import activities, time_slots, activity_native

FIELD = "mentor_lesson"


def shape(row):
    ref = row.get(FIELD)
    if (
        not isinstance(ref, dict)
        or set(ref) != {"schema", "session", "mentor", "learner", "formation"}
        or type(ref["schema"]) is not int
        or ref["schema"] != 1
        or any(
            not isinstance(ref[key], str) or not ref[key]
            for key in ("session", "mentor", "learner")
        )
        or ref["formation"] is not None
        and (not isinstance(ref["formation"], str) or not ref["formation"])
        or row["kind"] not in ("hunting", "training")
        or row["leader"] != ref["mentor"]
        or row["decided_by"] != ref["mentor"]
        or row["mentors"].get(ref["learner"]) != ref["mentor"]
        or not {ref["mentor"], ref["learner"]} <= set(row["participants"])
        or not row.get("optional")
    ):
        raise activities.ActivityError(
            "The extra mentor outing lost its agreed party or lesson."
        )
    return ref


def preview(game, teacher, pupil, people=None):
    owner, actual = activity_native.environment()
    if game is not actual or game.clan.your_cat not in (teacher, pupil):
        raise activities.ActivityError(
            "This outing belongs to a different mentoring pair."
        )
    people = tuple(people or (teacher, pupil))
    group = current_group(pupil, game.clan)
    if (
        group is None
        or rank(teacher) not in ("leader", "deputy", "warrior")
        or rank(pupil) != "apprentice"
        or str(pupil.mentor) != teacher.ID
        or pupil.ID not in teacher.apprentice
        or len(people) > 6
        or len({cat.ID for cat in people}) != len(people)
        or not {teacher.ID, pupil.ID} <= {cat.ID for cat in people}
    ):
        raise activities.ActivityError(
            "Use the current mentor and apprentice with their agreed companions."
        )
    value = activities.current(game)
    if value is None:
        raise activities.ActivityError(
            "Review This week before arranging the field lesson."
        )
    appointments = [row for cat in people for row in time_slots.appointments(cat, game)]
    if any(
        row["status"] == "active"
        or row["status"] == "planned"
        and not row.get("optional")
        for row in appointments
    ):
        raise activities.ActivityError(
            "The whole group must finish its assigned duties before this extra outing."
        )
    order = {period: index for index, period in enumerate(time_slots.PERIODS)}
    latest = max(
        (order[row["period"]] for row in appointments if row["status"] == "completed"),
        default=-1,
    )
    for period in ("dawn", "daytime", "dusk"):
        if order[period] <= latest:
            continue
        if any(
            time_slots.error(cat, period, game)
            or time_slots.field_used(cat, period, game)
            for cat in people
        ):
            continue
        if any(not activities.fit(cat, group, game) for cat in people):
            continue
        if any(
            activities.apprentice(cat) and str(cat.mentor) != teacher.ID
            for cat in people
        ):
            continue
        return dict(
            tick=value["tick"],
            group=group,
            period=period,
            participants=[cat.ID for cat in people],
        )
    raise activities.ActivityError(
        "The agreed group has no shared training time left this week."
    )


def party_current(row, owner, game):
    ref = shape(row)
    teacher = owner.all_cats.get(ref["mentor"])
    pupil = owner.all_cats.get(ref["learner"])
    return (
        teacher is not None
        and pupil is not None
        and rank(teacher) in ("warrior", "deputy", "leader")
        and rank(pupil) == "apprentice"
        and str(pupil.mentor) == teacher.ID
        and pupil.ID in teacher.apprentice
        and all(
            activities.fit(owner.all_cats.get(i), row["group"], game)
            for i in row["participants"]
        )
        and all(
            str(owner.all_cats[i].mentor) == mentor
            for i, mentor in row["mentors"].items()
        )
    )


def unavailable_reason(row, owner):
    ref = shape(row)
    pupil = owner.all_cats.get(ref["learner"])
    teacher_name = row["names"][ref["mentor"]]
    pupil_name = row["names"][ref["learner"]]
    if pupil is not None and str(pupil.mentor) != ref["mentor"]:
        current = owner.all_cats.get(str(pupil.mentor))
        detail = (
            str(current.name) + " is now " + pupil_name + "’s mentor."
            if current is not None
            else pupil_name + " is no longer assigned to " + teacher_name + "."
        )
        return (
            detail + " The extra outing agreed with " + teacher_name + " is cancelled."
        )
    return (
        "The group agreed with "
        + teacher_name
        + " for "
        + pupil_name
        + " cannot all attend this outing. "
        "Arrange another outing when the cats are available."
    )


def booking(game, s, reference):
    owner, _ = activity_native.environment()
    row = activities.plan(game, reference["id"], reference["revision"])
    ref = shape(row)
    plan = s.get("social", {}).get("patrol", {})
    teacher, pupil = (owner.all_cats.get(ref[key]) for key in ("mentor", "learner"))
    if (
        reference
        != dict(
            id=row["id"],
            revision=row["revision"],
            tick=row["tick"],
            period=row["period"],
        )
        or ref["session"] != s["uid"]
        or ref["mentor"] != s["mentor"]
        or ref["learner"] != s["pupil"]
        or ref["formation"] != plan.get("source")
        or row["kind"] != plan.get("kind")
        or set(row["participants"]) != set(plan.get("formation", {}).get("members", ()))
        or teacher is None
        or pupil is None
        or rank(teacher) not in ("warrior", "deputy", "leader")
        or rank(pupil) != "apprentice"
        or str(pupil.mentor) != teacher.ID
        or pupil.ID not in teacher.apprentice
        or row["tick"] != activities.tick(game)
        or row["status"] != "planned"
        or not activities.live(row, owner, game)
    ):
        raise activities.ActivityError(
            "The mentor outing changed. Review its actual group and time in This week."
        )
    return row


def route(
    action,
    game,
    teacher=None,
    pupil=None,
    *,
    people=None,
    party=None,
    session=None,
    kind=None,
    reference=None,
    source=None,
    screen=None,
):
    owner, actual = activity_native.environment()
    if game is not actual:
        raise activities.ActivityError("This outing belongs to a different game.")
    if action == "preview":
        return preview(game, teacher, pupil, people)
    if action == "form":
        timing = preview(game, teacher, pupil, people)
        if kind not in ("training", "hunting"):
            raise activities.ActivityError("Choose hunting or a field lesson.")
        row = activities._plan(
            game,
            timing["group"],
            teacher,
            people,
            kind,
            "Footwork" if kind == "training" else "Hunting techniques",
            timing["period"],
            reason=str(teacher.name)
            + " and "
            + str(pupil.name)
            + " agreed to an extra mentor outing.",
        )
        row.update(id="mentor_field|" + session["uid"] + "|" + kind, optional=True)
        row[FIELD] = dict(
            schema=1,
            session=session["uid"],
            mentor=teacher.ID,
            learner=pupil.ID,
            formation=None,
        )
        shape(row)
        value = deepcopy(activities.current(game))
        if any(item["id"] == row["id"] for item in value["plans"]):
            raise activities.ActivityError(
                "This lesson has already prepared its field outing."
            )
        value["plans"].append(row)
        time_slots.validate(value)
        activities._write(game, value)
        activities.request(owner, game, row["id"], row["revision"])
        row = activities.plan(game, row["id"], row["revision"])
        if row["requests"].get(game.clan.your_cat.ID, {}).get("status") != "approved":
            raise activities.ActivityError("The extra outing was not approved.")
        activity_native.bind(party, row["id"], row["revision"], owner, game)
        token = activity_native.EXECUTING.set(row)
        try:
            try:
                activity_native.prepare_destination(party, row, people, game)
            except RuntimeError as error:
                raise activities.ActivityError(str(error)) from error
            party.add_patrol_cats(list(people), game.clan, kind)
        finally:
            activity_native.EXECUTING.reset(token)
        party._ww_mentor_field_booking = dict(
            id=row["id"],
            revision=row["revision"],
            tick=row["tick"],
            period=row["period"],
        )
        return
    if action == "seal":
        row = activities.plan(game, reference["id"], reference["revision"])
        ref = shape(row)
        if ref["formation"] is not None or ref["session"] != session["uid"]:
            raise activities.ActivityError(
                "This mentor outing already has a different formation."
            )
        value = deepcopy(activities.current(game))
        updated = next(item for item in value["plans"] if item["id"] == row["id"])
        if (
            not isinstance(people, list)
            or len(people) != len(row["participants"])
            or set(people) != set(row["participants"])
        ):
            raise activities.ActivityError(
                "The recorded formation differs from its reserved group."
            )
        updated[FIELD]["formation"] = source
        updated["participants"] = list(people)
        activities._write(game, value)
        return
    row = booking(game, session, reference)
    if action == "reason":
        return ""
    if action == "open":
        pending = getattr(game, "_ww_activity_to_open", None)
        request = (game.clan, game.clan.your_cat, row["id"], row["revision"])
        if pending is not None and pending != request:
            raise activities.ActivityError(
                "Another assigned outing is already opening."
            )
        game._ww_activity_to_open = request
        return
    if action == "applied":
        bound = activity_native._bound(screen.patrol_obj, owner, game)
        return (
            bound is row
            and len(screen.current_patrol) == len(row["participants"])
            and {cat.ID for cat in screen.current_patrol} == set(row["participants"])
            and screen.patrol_type == row["kind"]
            and screen.patrol_stage == "choose_cats"
        )
    raise activities.ActivityError("Choose an available mentor outing action.")
