from copy import deepcopy
from html import escape

from wilder_worlds_core.hearing_jurisdiction import current_group, official, member
from wilder_worlds_core.services import history_beginning, rank
from wilder_worlds_core.social_news import seal
from . import activities, assessment_choices as choices, training_checks

KEY = "progress_review_order"
HISTORY = "progress_review_orders"
FIELDS = {
    "schema",
    "world",
    "group",
    "tick",
    "assignment",
    "revision",
    "issuer",
    "role",
    "supervisor",
    "learners",
    "mentors",
    "before",
    "names",
    "replaces",
    "seal",
}


def shape(row):
    if not isinstance(row.get(HISTORY, []), list):
        raise activities.ActivityError(
            "The training review instructions need attention."
        )
    orders = [*row.get(HISTORY, []), *([row[KEY]] if KEY in row else [])]
    previous = -1
    for order in orders:
        if (
            not isinstance(order, dict)
            or set(order) != FIELDS
            or type(order["schema"]) is not int
            or order["schema"] != 1
            or type(order["tick"]) is not int
            or order["tick"] != row["tick"]
            or order["group"] != row["group"]
            or order["assignment"] != row["id"]
            or type(order["revision"]) is not int
            or not previous < order["revision"] <= row["revision"]
            or order["role"] not in ("leader", "deputy")
            or any(
                not isinstance(order[key], str) or not order[key]
                for key in ("world", "issuer", "supervisor")
            )
            or not isinstance(order["learners"], list)
            or not 1 <= len(order["learners"]) <= 5
            or len(set(order["learners"])) != len(order["learners"])
            or any(not isinstance(i, str) or not i for i in order["learners"])
            or order is row.get(KEY)
            and (
                order["supervisor"] != row["leader"]
                or set(row["participants"]) != {order["supervisor"], *order["learners"]}
            )
            or not isinstance(order["mentors"], dict)
            or set(order["mentors"]) != set(order["learners"])
            or any(not isinstance(i, str) or not i for i in order["mentors"].values())
            or not isinstance(order["before"], dict)
            or set(order["before"]) != {"kind", "focus", "period"}
            or order["before"]["kind"] != "hunting"
            or not isinstance(order["before"]["focus"], str)
            or order["before"]["period"] not in ("dawn", "daytime", "dusk")
            or not isinstance(order["names"], dict)
            or set(order["names"])
            != {
                order["issuer"],
                order["supervisor"],
                *order["learners"],
                *order["mentors"].values(),
            }
            or any(
                not isinstance(name, str) or not name
                for name in order["names"].values()
            )
            or order["replaces"] is not None
            and not isinstance(order["replaces"], str)
            or order["seal"]
            != seal({key: value for key, value in order.items() if key != "seal"})
        ):
            raise activities.ActivityError(
                "A saved training review instruction needs attention. Its original record has been preserved."
            )
        previous = order["revision"]


def retire(row):
    if KEY in row:
        row.setdefault(HISTORY, []).append(row.pop(KEY))
        row["progress_review_retired_reason"] = (
            "The assigned group or its supervision changed before this review."
        )


def actor_role(actor, owner, game, group):
    return next(
        (
            role
            for role in ("leader", "deputy")
            if rank(actor) == role and official(owner, game.clan, group, role) is actor
        ),
        None,
    )


def experienced(pupil, game):
    data = pupil.history.beginning or {}
    now = activities.tick(game)
    for key in (training_checks.ANCHOR, "training_hollow", "mentor_field_lesson"):
        row = data.get(key, {})
        if isinstance(row, dict) and type(row.get("tick", row.get("week_tick"))) is int:
            when = row.get("tick", row.get("week_tick"))
            if 0 <= when <= now:
                return True
    from .training import practice_records

    return any(row.get("experience", 0) > 0 for row in practice_records(pupil).values())


def editable(row, owner, game):
    player = game.clan.your_cat
    role = actor_role(player, owner, game, row["group"])
    if role is None or row["status"] != "planned" or player.ID in row["participants"]:
        return False
    return role == "leader" or row.get(KEY, {}).get("role") != "leader"


def reason(row, owner, game):
    if not editable(row, owner, game):
        return "Only the current leader or deputy can request this review; a leader’s instruction takes priority."
    if row["kind"] != "hunting" or row["period"] == "night":
        return "Choose an existing daylight hunting group with apprentices and a fixed route."
    from .training_cohort import pupils, supervised

    learners = pupils(row, owner)
    teacher = owner.all_cats.get(row["leader"])
    if (
        not 1 <= len(learners) <= 5
        or set(row["participants"]) != {row["leader"], *(cat.ID for cat in learners)}
        or teacher is None
        or rank(teacher) not in activities.WARRIORS
        or not activities.live(row, owner, game)
    ):
        return "The review needs the actual fit supervisor and only the apprentices already assigned to that group."
    if any(
        rank(cat) != "apprentice"
        or not supervised(row, cat, owner, game)
        or not experienced(cat, game)
        for cat in learners
    ):
        return "Every pupil needs actual training to review and their permanent mentor or authorized temporary supervisor."
    if any(
        any(
            item.get("week_tick") == activities.tick(game)
            for item in (cat.history.beginning or {})
            .get("brook_warrior_assessment", {})
            .get("progress_checks", [])
        )
        for cat in learners
    ):
        return "An apprentice in this group already had a progress review this week. Use the recorded feedback for their next lesson."
    return ""


def available(row, owner, game):
    return bool(
        row
        and (KEY in row and editable(row, owner, game) or not reason(row, owner, game))
    )


def describe(row):
    order = row.get(KEY)
    if order is None:
        return ""
    return (
        order["names"][order["issuer"]]
        + " requested a progress review from "
        + order["names"][order["supervisor"]]
        + ". "
        "The assigned apprentices keep this hunting group, route and time. The supervisor must report what actually happened; this does not approve a warrior ceremony."
    )


def request(owner, game, identifier, revision):
    row = activities.plan(game, identifier, revision)
    error = reason(row, owner, game)
    if error:
        raise activities.ActivityError(error)
    player = game.clan.your_cat
    role = actor_role(player, owner, game, row["group"])
    old = row.get(KEY)
    if old is not None and old["issuer"] == player.ID:
        return old
    from .training_cohort import pupils

    learners = pupils(row, owner)
    order = dict(
        schema=1,
        world=str(game.clan.name),
        group=row["group"],
        tick=row["tick"],
        assignment=row["id"],
        revision=row["revision"] + 1,
        issuer=player.ID,
        role=role,
        supervisor=row["leader"],
        learners=[cat.ID for cat in learners],
        mentors={cat.ID: cat.mentor for cat in learners},
        before=deepcopy(old["before"])
        if old
        else {key: row[key] for key in ("kind", "focus", "period")},
        names={
            i: str(owner.all_cats[i].name)
            for i in {
                player.ID,
                row["leader"],
                *(cat.ID for cat in learners),
                *(cat.mentor for cat in learners),
            }
        },
        replaces=old["seal"] if old else None,
    )
    order["seal"] = seal(order)
    current = deepcopy(activities.current(game))
    updated = next(item for item in current["plans"] if item["id"] == identifier)
    if old:
        updated.setdefault(HISTORY, []).append(deepcopy(old))
    updated.update(focus=training_checks.FOCUS, revision=order["revision"])
    updated[KEY] = order
    for answer in updated["requests"].values():
        answer["revision"] = updated["revision"]
    shape(updated)
    activities._write(game, current)
    return deepcopy(order)


def withdraw(owner, game, identifier, revision):
    row = activities.plan(game, identifier, revision)
    if KEY not in row or not editable(row, owner, game):
        raise activities.ActivityError(
            "This review instruction can no longer be withdrawn by the current character."
        )
    shape(row)
    order = row[KEY]
    current = deepcopy(activities.current(game))
    updated = next(item for item in current["plans"] if item["id"] == identifier)
    updated.setdefault(HISTORY, []).append(updated.pop(KEY))
    updated.update(order["before"])
    updated["revision"] += 1
    for answer in updated["requests"].values():
        answer["revision"] = updated["revision"]
    from .activity_weather import adjust

    weather = adjust(updated, game)
    if weather:
        updated.update(weather)
    activities._write(game, current)
    return "The review request was withdrawn. The group’s earlier hunting plan remains, subject to current weather and availability."


def live(source, owner, game):
    shape(source)
    order = source.get(KEY)
    if order is None:
        return "There is no recorded request for this training review."
    issuer = owner.all_cats.get(order["issuer"])
    if (
        order["world"] != str(game.clan.name)
        or order["tick"] != activities.tick(game)
        or not member(issuer, order["group"])
        or actor_role(issuer, owner, game, order["group"]) != order["role"]
    ):
        return (
            "The recorded officer or Clan can no longer authorize this training review."
        )
    from .training_cohort import pupils, supervised

    learners = pupils(source, owner)
    if [cat.ID for cat in learners] != order["learners"] or any(
        cat.mentor != order["mentors"][cat.ID]
        or not supervised(source, cat, owner, game)
        for cat in learners
    ):
        return "The assigned learners or their supervision changed before the requested review."
    return ""


def recipient(order, owner, game):
    target = owner.all_cats.get(order["issuer"])
    return (
        target
        if member(target, order["group"])
        and actor_role(target, owner, game, order["group"]) is not None
        else None
    )


def report(row, owner, game):

    from . import assessment_news, assessment_reports
    from .assessment_reports import present

    source = row["plan"]["cohort"]["source"]
    order = source.get(KEY)
    teacher = owner.all_cats.get(row["plan"]["assessor"])
    if (
        order is None
        or teacher is None
        or teacher is game.clan.your_cat
        or not present(teacher, owner, game)
    ):
        return []
    target = recipient(order, owner, game)
    if target is None:
        return []
    reports = []
    for account in assessment_news.recent(teacher, owner, game):
        if (
            account["origin"]["record"] != row["booking"]
            or account["account"]["learner"] not in order["learners"]
        ):
            continue
        receipt = assessment_reports.record(
            teacher, target, account, "training", owner, game
        )
        if receipt is None:
            continue
        text = (
            assessment_reports.summary(account["account"])
            + " "
            + assessment_reports.details(account["account"])
        )
        reports.append(
            dict(
                id=receipt["id"],
                recipient=target.ID,
                reporter=teacher.ID,
                detail="training",
                text=str(teacher.name)
                + " reports to "
                + str(target.name)
                + ": “"
                + text
                + "”",
            )
        )
    return reports


def execute(owner, game, identifier, revision, *, rng, event_factory):

    source = activities.plan(game, identifier, revision)
    error = live(source, owner, game)
    if error:
        raise activities.ActivityError(error)
    if (
        source["status"] != "planned"
        or source["focus"] != training_checks.FOCUS
        or not activities.live(source, owner, game)
    ):
        raise activities.ActivityError("The ordered review is no longer available.")
    if game.clan.your_cat.ID in source["participants"]:
        raise activities.ActivityError(
            "The MC’s own review needs their decisions in the training check."
        )
    from . import (
        assessment_native as native,
        training_cohort as cohort,
        assessment_news,
    )
    from .activity_weather import announced
    from wilder_worlds_core.recovery_moments import present

    if announced(game, source["group"]):
        raise activities.ActivityError(
            "The weather warning postponed the requested review."
        )
    teacher = owner.all_cats[source["leader"]]
    learners = cohort.pupils(source, owner)
    people = {i: owner.all_cats[i] for i in source["participants"]}
    issuer = owner.all_cats[source[KEY]["issuer"]]
    with choices.transaction(owner, game, [*people.values(), issuer], rng):
        pupil = learners[0]
        permanent = owner.all_cats[pupil.mentor]
        plan = native.field_context(
            pupil,
            permanent,
            teacher,
            None,
            people,
            game,
            source["group"],
            source["period"],
            [source["id"]],
            None,
            assignment=source,
            kind="progress",
            controller=teacher,
        )
        plan.update(source_assignment=source["id"], source_revision=source["revision"])
        plan = cohort.bind(plan, source, owner, game, controller=teacher)
        booking = native.reserve(game, owner, plan)
        row = dict(plan=plan, booking=booking, cohort_reviews=[])
        for learner in learners:
            other, result = cohort.npc_review(
                row,
                learner,
                owner,
                game,
                rng,
                lambda attempt, passed, outcome: native.complete(
                    attempt,
                    passed,
                    outcome,
                    game,
                    owner,
                    event_factory,
                    defer_group=True,
                ),
            )
            cohort.add_review(row, result, learner=learner.ID)
        current = deepcopy(activities.current(game))
        entry = next(
            item for item in current["personal_outings"] if item["id"] == booking
        )
        entry["status"] = "completed"
        activities._write(game, current)
        returned = [
            cat
            for cat in people.values()
            if present(cat, owner, game) and member(cat, plan["group"])
        ]
        food = (
            sum(item["result"]["prey"] for item in row["cohort_reviews"])
            if teacher in returned
            else 0
        )
        pile = getattr(game.clan, "freshkill_pile", None)
        if food and pile is not None:
            pile.add_freshkill(food)
        for item in row["cohort_reviews"]:
            learner = owner.all_cats[item["learner"]]
            if learner not in returned or teacher not in returned:
                continue
            result = dict(
                item["result"], observation_sources={"mouse": [learner.ID, teacher.ID]}
            )
            assessment_news.record(
                learner,
                teacher,
                returned,
                result,
                booking,
                owner,
                game,
                feedback=result["feedback"],
            )
        reports = report(row, owner, game)
        public = (
            str(teacher.name)
            + " returned from the requested training progress review. This was not a final warrior assessment."
        )
        visible_reports = [
            item for item in reports if item["recipient"] == game.clan.your_cat.ID
        ]
        if visible_reports:
            text = " ".join(item["text"] for item in visible_reports)
            event = event_factory(
                text,
                ["patrol"],
                list(dict.fromkeys([teacher.ID, *source[KEY]["learners"], issuer.ID])),
            )
            event._ww_event_unknown_fields = {"ww_weekly_activity": source["id"]}
            game.cur_events_list.append(event)
        else:
            text = public
        current = deepcopy(activities.current(game))
        entry = next(
            item for item in current["personal_outings"] if item["id"] == booking
        )
        entry.update(
            summary=escape(text),
            assessment_result=dict(
                training_check=True,
                cohort=True,
                reviews=deepcopy(row["cohort_reviews"]),
                prey=food,
                ordered_by=issuer.ID,
                reports=reports,
                text=public,
            ),
        )

        original = next(item for item in current["plans"] if item["id"] == source["id"])
        original.update(
            status="cancelled",
            reason="This plan was carried out as the recorded training review.",
            summary=escape(text),
            review_booking=booking,
        )
        activities._write(game, current)
        from wilder_worlds_core.life_events import brook_record_life

        for item in row["cohort_reviews"]:
            for person in returned:
                history_beginning(person).setdefault(
                    "brook_warrior_assessment_records", []
                ).append(dict(apprentice=item["learner"], **deepcopy(item["result"])))
        brook_record_life(
            returned,
            game.clan.age,
            str(game.clan.name),
            "Training progress check",
            public,
            dict(
                ww_tick=plan["tick"],
                case="ordered_group_progress",
                assessor=teacher.ID,
                ordered_by=issuer.ID,
            ),
            key=booking,
            recipients=[cat.ID for cat in returned],
        )
        return deepcopy(row)
