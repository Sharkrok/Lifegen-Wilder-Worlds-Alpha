from copy import deepcopy

PERIODS = ("dawn", "daytime", "dusk", "night")
LABELS = dict(zip(PERIODS, ("Dawn", "Day", "Dusk", "Night")))


def reserved(row):
    return row["status"] != "cancelled" and (
        not row.get("optional")
        or any(
            answer.get("status") == "approved" for answer in row["requests"].values()
        )
    )


def validate(value):
    from .activities import ActivityError

    seen = {}
    legacy = set(value.get("legacy_completed_ids", ()))
    for row in value["plans"] + value.get("personal_outings", []):
        if row.get("period") not in PERIODS:
            raise ActivityError(
                "A saved activity has an unknown time. Its original record was preserved."
            )
        if reserved(row):
            if row["status"] == "completed" and value.get("slots_version") != 1:
                continue
            for identifier in row["participants"]:
                key = identifier, row["period"]
                old = seen.get(key)
                if old is not None and not (
                    row["status"] == old["status"] == "completed"
                    and row["id"] in legacy
                    and old["id"] in legacy
                ):
                    raise ActivityError(
                        "A cat has two activities in the same weekly time slot."
                    )
                seen[key] = row


def upgrade(value, game):
    if value is None or value.get("slots_version") == 1:
        return value, False
    updated = deepcopy(value)
    updated.update(
        slots_version=1,
        legacy_completed_ids=[
            row["id"] for row in value["plans"] if row["status"] == "completed"
        ],
    )
    after_weather(
        updated,
        game,
        reason="This time was already spent under the earlier weekly schedule. Choose another free time.",
    )
    validate(updated)
    return updated, True


def after_weather(value, game, *, reason=None):

    actor = game.clan.your_cat

    def priority(row):
        fixed = row["status"] in ("completed", "active")
        mandatory = row.get("mentors", {}).get(actor.ID) == row["decided_by"]
        moved = bool(row.get("weather_changes"))
        return not fixed, not mandatory, moved

    people = {
        identifier
        for row in value["plans"] + value.get("personal_outings", [])
        for identifier in row["participants"]
    }
    used = {
        (identifier, row["period"])
        for identifier in people
        for row in external_appointments(identifier, game)
    }
    for row in sorted(value["plans"] + value.get("personal_outings", []), key=priority):
        if not reserved(row):
            continue
        clashes = [
            identifier
            for identifier in row["participants"]
            if (identifier, row["period"]) in used
        ]
        if clashes and row["status"] == "planned":
            row.setdefault("time_conflicts", []).append(
                deepcopy(
                    dict(
                        period=row["period"],
                        participants=row["participants"],
                        requests=row["requests"],
                        mentor_cover=row.get("mentor_cover", {}),
                    )
                )
            )
            explanation = (
                reason
                or LABELS[row["period"]]
                + " is already committed after the weather changed the schedule."
            )
            if row["leader"] in clashes:
                row.update(status="cancelled", reason=explanation)
            else:
                row["participants"] = [
                    identifier
                    for identifier in row["participants"]
                    if identifier not in clashes
                ]
                row["mentors"] = {
                    identifier: mentor
                    for identifier, mentor in row["mentors"].items()
                    if identifier not in clashes
                }
                for identifier in clashes:
                    if identifier in row["requests"]:
                        row["requests"][identifier] = dict(
                            row["requests"][identifier],
                            status="declined",
                            text=explanation,
                        )
                row["reason"] = explanation
                if row["kind"] == "training" and not row["mentors"]:
                    row["status"] = "cancelled"
        if "mentor_cover" in row:
            from .mentor_cover import prune

            prune(row)
        if reserved(row):
            used.update(
                (identifier, row["period"]) for identifier in row["participants"]
            )


def external_appointments(cat, game):
    from wilder_worlds_core.allegiance import contact_appointments
    from wilder_worlds_core.refuge_tasks import appointments_for
    from wilder_worlds_core.refuge_move import appointments as refuge_moves
    from wilder_worlds_core.refuge_family import appointments as refuge_family_times

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "interwoven-fates.trial-appointments"
    trials = (
        runtime.get(key)(cat, game)
        if key in getattr(runtime, "capabilities", {})
        else []
    )
    return (
        trials
        + contact_appointments(cat, game)
        + appointments_for(cat, game)
        + refuge_moves(cat, game)
        + refuge_family_times(cat, game)
    )


def appointments(cat, game):
    from .activities import current

    value = current(game)
    local = (
        [
            row
            for row in value["plans"] + value.get("personal_outings", [])
            if cat.ID in row["participants"] and reserved(row)
        ]
        if value
        else []
    )
    return local + external_appointments(cat, game)


def occupant(cat, period, game, *, exclude=None):
    return next(
        (
            row
            for row in sorted(
                appointments(cat, game),
                key=lambda row: (
                    row["status"] != "active",
                    row["status"] != "completed",
                ),
            )
            if row["period"] == period and row["id"] != exclude
        ),
        None,
    )


def field_used(cat, period, game):

    if cat.ID not in getattr(game, "patrolled", ()):
        return False
    known = [
        row
        for row in appointments(cat, game)
        if row["status"] in ("active", "completed")
        and row["kind"]
        in ("hunting", "border", "med", "general", "training", "territory", "df")
        and row.get("native_patrol", row.get("source_id"))
    ]
    return not known or any(row["period"] == period for row in known)


def error(cat, period, game, *, exclude=None):
    from .activities import ActivityError

    if period not in PERIODS:
        raise ActivityError("Choose Dawn, Day, Dusk or Night.")
    row = occupant(cat, period, game, exclude=exclude)
    if row is None:
        return ""
    state = "already spent" if row["status"] == "completed" else "reserved"
    return f"{LABELS[period]} is {state} for {row['focus']}. Choose another free time."


def departure_error(cat, period, game, *, include_field=True):
    return error(cat, period, game) or (
        "That patrol time is already spent." if include_field and field_used(cat, period, game) else ""
    )


def mentor_period(mentor, kind, rng):
    strict = str(mentor.personality.trait) in (
        "strict",
        "disciplined",
        "fierce",
        "bloodthirsty",
        "vengeful",
    )
    return (
        rng.choice(("dawn", "daytime", "daytime"))
        if kind == "training" and strict
        else "daytime"
    )


def personal(game):
    from .activities import current

    value = current(game)
    return value.get("personal_outings", []) if value else []


def check_personal(row, week):
    from .activities import ActivityError

    if (
        not isinstance(row, dict)
        or row.get("tick") != week
        or row.get("period") not in PERIODS
        or row.get("status") not in ("active", "completed")
        or row.get("optional")
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in ("id", "leader", "group", "focus", "kind")
        )
        or not isinstance(row.get("participants"), list)
        or not row["participants"]
        or any(not isinstance(identifier, str) for identifier in row["participants"])
        or len(set(row["participants"])) != len(row["participants"])
        or row["leader"] not in row["participants"]
        or row.get("requests") != {}
    ):
        raise ActivityError(
            "A saved personal activity needs review. Its original record was preserved."
        )
    if "mentor_rest" in row:
        from .mentor_feedback import valid_booking

        if not valid_booking(row):
            raise ActivityError(
                "A saved mentor-agreed rest period needs review. Its original record was preserved."
            )
    if "assessment_contact" in row:
        from .assessment_acquaintance import valid_booking

        if not valid_booking(row):
            raise ActivityError(
                "A saved training-route encounter needs review. Its original record was preserved."
            )
    if "receipt_version" in row and (
        type(row["receipt_version"]) is not int
        or row["receipt_version"] != 1
        or not isinstance(row.get("source_id"), str)
        or not row["source_id"]
        or not isinstance(row.get("mentors"), dict)
        or any(
            app not in row["participants"] or mentor not in row["participants"]
            for app, mentor in row["mentors"].items()
        )
        or row["status"] == "completed"
        and row.get("native_patrol") != row["source_id"]
    ):
        raise ActivityError(
            "A saved patrol departure needs review. Its original record was preserved."
        )
    from .activities import check_field_site

    check_field_site(row)


def reserve(patrol, people, kind, game):

    from . import activities

    actor = game.clan.your_cat
    period = getattr(patrol, "_ww_activity_period", None)
    period = period or ("night" if kind == "df" else "daytime")
    for cat in people:
        reason = error(cat, period, game)
        if reason:
            raise activities.ActivityError(str(cat.name) + ": " + reason)
    party = list(patrol.patrol_cats)
    if (
        len(party) != len(people)
        or {id(cat) for cat in party} != {id(cat) for cat in people}
        or len({cat.ID for cat in party}) != len(party)
        or patrol.patrol_leader not in party
    ):
        raise activities.ActivityError(
            "The native patrol party changed before departure. Choose the team again."
        )
    value = deepcopy(activities.current(game))
    if value is None:
        raise activities.ActivityError("Review This week before starting an outing.")

    team_key = (
        actor.ID
        if actor in party
        else "npc:" + ",".join(sorted(cat.ID for cat in party))
    )
    row = dict(
        id=f"personal_activity|{activities.tick(game)}|{team_key}|{period}",
        receipt_version=1,
        source_id=patrol.patrol_event.patrol_id,
        tick=activities.tick(game),
        revision=0,
        group=str(actor.status.group_ID),
        leader=patrol.patrol_leader.ID,
        decided_by=actor.ID,
        participants=[cat.ID for cat in party],
        mentors={
            cat.ID: str(cat.mentor)
            for cat in party
            if activities.apprentice(cat)
            and str(cat.mentor) in {person.ID for person in party}
        },
        requests={},
        names={cat.ID: str(cat.name) for cat in party},
        period=period,
        kind=kind,
        focus={
            "df": "Dark Forest visit",
            "date": "date with companions"
            if actor not in party
            else "time with your companion",
            "lifegen": "personal outing",
        }.get(kind, kind.title() + " patrol"),
        status="active",
    )
    if kind in ("hunting", "border", "med", "general"):
        from wilder_worlds_core.ground_conditions import snapshot, heat_evidence
        from wilder_worlds_core.hearing_jurisdiction import current_group
        from .activity_native import border_context, field_site

        if any(current_group(cat, game.clan) != row["group"] for cat in party):
            raise activities.ActivityError(
                "The field patrol must use its actual Clan territory and members."
            )
        observer = actor if actor in party else patrol.patrol_leader
        row["ground_conditions"] = snapshot(game, row["group"], observer)
        row["heat_conditions"] = heat_evidence(observer, game)
        from wilder_worlds_core.field_conflict import capture

        row["conflict_context"] = capture(game, row["group"], row["tick"])
        border = border_context(patrol, row, game)
        if border is not None:
            row["border_context"] = border
        route = getattr(patrol, "_ww_territory_route", None)
        if route is not None:
            if (
                route["category"] != "clangen"
                or route["residence"]["group"] != row["group"]
            ):
                raise activities.ActivityError(
                    "The patrol destination belongs to a different departure."
                )
            site = route["site"]
            row["destination"] = dict(id=site["id"], name=site.get("name", site["id"]))
            row["field_site"] = field_site(patrol, row, game)
    value.setdefault("personal_outings", []).append(row)
    activities._write(game, value)
    activities.read(game)
    for key in (
        "_ww_personal_execution",
        "_ww_personal_time_result",
        "_ww_time_response",
    ):
        patrol.__dict__.pop(key, None)
    patrol._ww_personal_time_slot = row["id"]
    patrol._ww_personal_departure = dict(
        world=game.clan, player=actor, tick=row["tick"], people=tuple(party)
    )
    return row


def personal_row(patrol, game):
    from . import activities

    binding = getattr(patrol, "_ww_personal_departure", None)
    if (
        binding is None
        or binding["world"] is not game.clan
        or binding["player"] is not game.clan.your_cat
        or binding["tick"] != activities.tick(game)
    ):
        raise activities.ActivityError(
            "This patrol belongs to an earlier departure. Review This week again."
        )
    row = next(
        (row for row in personal(game) if row["id"] == patrol._ww_personal_time_slot),
        None,
    )
    if row is None or [cat.ID for cat in binding["people"]] != row["participants"]:
        raise activities.ActivityError("This patrol no longer matches its saved party.")
    return row


def complete(patrol, result, game, *, effects=None, relationships=None):
    from . import activities

    identifier = getattr(patrol, "_ww_personal_time_slot", None)
    if identifier is None:
        return
    row = personal_row(patrol, game)
    if row["status"] == "completed":
        return
    if (
        not isinstance(result, (tuple, list))
        or not result
        or not isinstance(result[0], str)
        or patrol.patrol_event.patrol_id != row["source_id"]
    ):
        raise activities.ActivityError(
            "The patrol result does not match its recorded departure. Reload your last save."
        )
    updated = dict(
        row,
        status="completed",
        summary=result[0],
        native_patrol=row["source_id"],
        response=getattr(patrol, "_ww_time_response", "proceed"),
        outcome=[
            part if isinstance(part, (str, int, float, bool, type(None))) else None
            for part in result
        ],
        effects=deepcopy(effects or {}),
        native_relationships=deepcopy(relationships or {}),
    )
    book = activities.journal(game)
    check_personal(updated, row["tick"])
    row.update(updated)
    book.dirty = True
