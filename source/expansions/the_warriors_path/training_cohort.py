from copy import deepcopy
from html import escape

from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import history_beginning, rank
from wilder_worlds_core.social_news import seal
from . import activities, assessment_choices as choices, time_slots
from .assessment_scenes import SCENES, VERSION, verdict
from .assessments import ASSESSMENT_HISTORY, wt_fit


def pupils(source, owner):
    return [
        owner.all_cats[i]
        for i in source["participants"]
        if i in owner.all_cats
        and i in source["mentors"]
        and source["mentors"][i] == source["leader"]
    ]


def supervised(source, pupil, owner, game):
    if pupil.mentor == source["leader"]:
        return True
    from .mentor_cover import live_for

    return live_for(source, pupil, owner, game)


def pending(row):
    return bool(
        row and row["plan"].get("cohort_check") and not row.get("cohort_finished")
    )


def contract(plan):
    value = plan.get("cohort")
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "source", "learners", "mentors", "seal"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or not isinstance(value["source"], dict)
        or not isinstance(value["learners"], list)
        or not 1 <= len(value["learners"]) <= 5
        or any(not isinstance(i, str) for i in value["learners"])
        or len(value["learners"]) != len(set(value["learners"]))
        or not isinstance(value["mentors"], dict)
        or set(value["mentors"]) != set(value["learners"])
        or any(not isinstance(i, str) or not i for i in value["mentors"].values())
        or value["seal"]
        != seal({key: item for key, item in value.items() if key != "seal"})
    ):
        raise choices.AssessmentError(
            "The saved group training assignment needs review. Its original record has been preserved."
        )
    source = value["source"]
    if (
        source.get("group") != plan["group"]
        or source.get("tick") != plan["tick"]
        or source.get("leader") != plan["assessor"]
        or source.get("id") != plan.get("source_assignment")
        or source.get("revision") != plan.get("source_revision")
        or source.get("participants") != plan["participants"]
        or set(source["participants"]) != {source["leader"], *value["learners"]}
        or plan["actor"] not in value["learners"]
        or plan["mentor"] != value["mentors"][plan["actor"]]
    ):
        raise choices.AssessmentError(
            "The recorded training group no longer matches this check."
        )
    return value


def reviews(row):
    value = contract(row["plan"])
    result = row.get("cohort_reviews", [])
    if not isinstance(result, list):
        raise choices.AssessmentError("The individual training reviews need attention.")
    seen = set()
    for entry in result:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"learner", "result", "seal"}
            or entry["learner"] not in value["learners"]
            or entry["learner"] in seen
            or not isinstance(entry["result"], dict)
            or entry["seal"]
            != seal({key: item for key, item in entry.items() if key != "seal"})
        ):
            raise choices.AssessmentError(
                "The individual training reviews need attention. Their original records have been preserved."
            )
        saved = entry["result"]
        if (
            saved.get("training_check") is not True
            or saved.get("week_tick") != row["plan"]["tick"]
            or saved.get("assessor") != row["plan"]["assessor"]
            or saved.get("mentor") != value["mentors"][entry["learner"]]
            or type(saved.get("prey")) is not int
            or saved["prey"] < 0
        ):
            raise choices.AssessmentError(
                "An individual review does not match the assigned group."
            )
        seen.add(entry["learner"])
    return result


def remaining(row):
    value = contract(row["plan"])
    done = {entry["learner"] for entry in reviews(row)}
    return [i for i in value["learners"] if i not in done]


def live(row, owner, game, *, fit=True):
    plan = row["plan"]
    value = contract(plan)
    source = value["source"]
    if (
        game.clan.your_cat.ID != plan["controller"]
        or activities.tick(game) != plan["tick"]
    ):
        return (
            "The active character or week has changed. End the interrupted group check."
        )
    booking = next(
        (item for item in time_slots.personal(game) if item["id"] == row["booking"]),
        None,
    )
    if (
        booking is None
        or booking["status"] != "active"
        or booking["participants"] != plan["participants"]
    ):
        return "The group check’s time reservation is no longer active."
    if not fit:
        return ""
    if source.get("progress_review_order"):
        from .progress_orders import live as ordered_live

        error = ordered_live(source, owner, game)
        if error:
            return error
    if current_group(game.clan.your_cat, game.clan) != plan["group"]:
        return "The active Clan has changed. End this group check; completed reviews will be kept."
    for identifier in plan["participants"]:
        cat = owner.all_cats.get(identifier)
        if (
            cat is None
            or current_group(cat, game.clan) != plan["group"]
            or not wt_fit(cat, game)
        ):
            return "A named member of this group can no longer continue safely. Completed reviews will be kept."
    teacher = owner.all_cats[plan["assessor"]]
    if rank(teacher) not in activities.WARRIORS:
        return "The assigned supervisor can no longer conduct this check."
    for identifier in value["learners"]:
        pupil = owner.all_cats[identifier]
        if (
            rank(pupil) != "apprentice"
            or pupil.mentor != value["mentors"][identifier]
            or not supervised(source, pupil, owner, game)
        ):
            return (
                "The recorded mentor or temporary supervision for "
                + str(pupil.name)
                + " has changed. End the group check for review."
            )
    from .activity_weather import announced

    if announced(game, plan["group"]):
        return "The current weather warning has interrupted this outdoor group check."
    return ""


def make_plan(template, learner, controller, owner, game, done):
    from .assessment_native import aptitudes

    plan = deepcopy(template)
    value = contract(template)
    source = value["source"]
    teacher = owner.all_cats[source["leader"]]
    plan.update(
        actor=learner.ID,
        mentor=value["mentors"][learner.ID],
        assessor=teacher.ID,
        controller=controller.ID,
        observer=controller is teacher,
        helper_id=None,
        helper=False,
        qualified_helper=False,
        cohort_check=True,
        cohort_reviews=deepcopy(done),
        **aptitudes(learner),
    )
    plan["case"] = (
        "group_progress_observe" if controller is teacher else "group_progress_hunt"
    )
    from wilder_worlds_core.litter_news import joined_names

    names = joined_names([str(owner.all_cats[i].name) for i in value["learners"]])
    briefing = (
        str(teacher.name)
        + " is checking the training of "
        + names
        + ". This is progress feedback, not a final warrior assessment."
    )
    from .mentor_cover import describe

    cover = describe(source)
    if cover:
        briefing += " " + cover
    plan["cohort_briefing"] = briefing
    plan["cohort_return_note"] = (
        "The other apprentices’ results will be discussed when the group returns."
        if len(value["learners"]) > 1
        else "Your supervisor will review your result when you return."
    )
    return plan


def bind(plan, source, owner, game, *, controller=None):
    learners = pupils(source, owner)
    value = dict(
        schema=1,
        source=deepcopy(source),
        learners=[cat.ID for cat in learners],
        mentors={cat.ID: cat.mentor for cat in learners},
    )
    value["seal"] = seal(value)
    plan = deepcopy(plan)
    plan["cohort"] = value
    controller = controller or game.clan.your_cat
    learner = controller if controller in learners else learners[0]
    return make_plan(plan, learner, controller, owner, game, [])


def next_plan(row, owner, game):
    reason = live(row, owner, game)
    if reason:
        raise choices.AssessmentError(reason)
    if row["status"] == "active":
        raise choices.AssessmentError("Complete the current apprentice’s review first.")
    if game.clan.your_cat.ID != row["plan"]["assessor"]:
        raise choices.AssessmentError(
            "The assigned supervisor makes the remaining observation decisions."
        )
    todo = remaining(row)
    if not todo:
        raise choices.AssessmentError(
            "Every apprentice in this group has been reviewed."
        )
    return make_plan(
        row["plan"],
        owner.all_cats[todo[0]],
        game.clan.your_cat,
        owner,
        game,
        reviews(row),
    )


def preview(row, owner, game):
    value = dict(session=deepcopy(row), reason="", interrupted=live(row, owner, game))
    if not value["interrupted"] and row["status"] != "active" and remaining(row):
        value["cohort_next_plan"] = next_plan(row, owner, game)
    return value


def begin_next(owner, game, expected, *, rng):
    controller = game.clan.your_cat
    row = choices.session(controller)
    if not pending(row):
        raise choices.AssessmentError("There is no unfinished group check to continue.")
    plan = next_plan(row, owner, game)

    def admission(cat, world, cats, readiness):
        reason = live(row, cats, world)
        return reason

    return choices.begin(
        controller,
        game,
        owner,
        plan,
        expected,
        rng=rng,
        readiness=None,
        reserve=lambda value: row["booking"],
        admission=admission,
    )


def add_review(row, result, *, learner=None):
    entry = dict(learner=learner or row["plan"]["actor"], result=deepcopy(result))
    entry["seal"] = seal(entry)
    if entry["learner"] in {old["learner"] for old in reviews(row)}:
        raise choices.AssessmentError("This apprentice’s review is already recorded.")
    row.setdefault("cohort_reviews", []).append(entry)


def npc_review(template, learner, owner, game, rng, single):

    teacher = owner.all_cats[template["plan"]["assessor"]]
    plan = make_plan(template["plan"], learner, teacher, owner, game, reviews(template))
    row = dict(
        version=VERSION,
        case=plan["case"],
        actor=teacher.ID,
        status="active",
        revision=0,
        stage=0,
        plan=plan,
        booking=template["booking"],
        evidence={},
        checks={},
        log=[],
        npc_controlled=True,
    )
    sociability = getattr(teacher.personality, "sociability", 8)
    lawfulness = getattr(teacher.personality, "lawfulness", 8)
    selected = {
        "follow": "track" if lawfulness >= 8 else "call",
        "observe": "guide" if learner.moons < 8 and sociability >= 6 else "watch",
        "review": "specific"
        if sociability >= 6 or lawfulness >= 10
        else "verdict_only",
    }
    names = dict(candidate=str(learner.name), assessor=str(teacher.name))
    for step in SCENES[row["case"]]["stages"]:
        choice = next(
            item for item in step["choices"] if item["id"] == selected[step["id"]]
        )
        for key, amount in choice["changes"].items():
            row["evidence"][key] = row["evidence"].get(key, 0) + amount
        check = (
            choices.attempt(row, choice["check"], names, rng)
            if choice.get("check")
            else None
        )
        if check:
            row["checks"][choice["check"]["id"]] = check

        account = choice["account"].format(**names)
        if account.startswith("You "):
            account = str(teacher.name) + " " + account[4:]
        row["log"].append(
            dict(
                stage=step["id"],
                choice=choice["id"],
                account=account,
                check=deepcopy(check),
            )
        )
    passed, outcome = verdict(SCENES[row["case"]], row["evidence"], row["checks"])
    return row, single(row, passed, outcome)


def finish(row, owner, game, event_factory):
    if row.get("cohort_finished"):
        return
    reason = live(row, owner, game, fit=False)
    if reason:
        raise choices.AssessmentError(reason)
    plan = row["plan"]
    value = contract(plan)
    done = reviews(row)
    todo = remaining(row)
    teacher = owner.all_cats.get(plan["assessor"])
    current = deepcopy(activities.current(game))
    booking = next(
        item for item in current["personal_outings"] if item["id"] == row["booking"]
    )
    booking["status"] = "completed"
    activities._write(game, current)
    from wilder_worlds_core.recovery_moments import present

    returned = [
        owner.all_cats[i]
        for i in plan["participants"]
        if i in owner.all_cats
        and member(owner.all_cats[i], plan["group"])
        and present(owner.all_cats[i], owner, game)
    ]
    return_confirmed = teacher in returned and game.clan.your_cat in returned
    food = sum(entry["result"]["prey"] for entry in done) if return_confirmed else 0
    pile = getattr(game.clan, "freshkill_pile", None)
    if food and pile is not None:
        pile.add_freshkill(food)
    from wilder_worlds_core.litter_news import joined_names

    text = "The training progress outing ends. "
    if return_confirmed:
        text += (
            str(teacher.name)
            + " brings the returning group back for a shared debrief. "
        )
        absent = [
            plan["names"][i]
            for i in plan["participants"]
            if i not in {cat.ID for cat in returned}
        ]
        if absent:
            text += "Not present for this debrief: " + joined_names(absent) + ". "
    else:
        text += "There is no confirmed shared return; completed individual learning is kept. "
    for entry in done:
        learner = owner.all_cats.get(entry["learner"])
        result = entry["result"]
        name = (
            str(learner.name)
            if learner is not None
            else plan["names"][entry["learner"]]
        )
        text += name + (
            " ended their check early. "
            if result["outcome"] == "withdrawn"
            else " demonstrated the catch. "
            if result["passed"]
            else " still needs practice with the catch. "
        )
        goal = result.get("progress_goal", {}).get("description")
        if goal:
            text += "Next practice: " + goal + ". "
        text += "Experience gained: +" + str(result["experience_gain"]) + ". "
        for practice in result["skill_practice"]:
            label = {
                "HUNTER": "Hunting",
                "FIGHTER": "Fighting",
                "SENSE": "Observation",
            }[practice["path"]]
            text += (
                label
                + " practice: +"
                + str(practice["gain"])
                + " ("
                + str(practice["points"])
                + "/"
                + str(practice["cap"])
                + " points). "
            )
        for first, second, effects in (
            (teacher, learner, result["relationship_changes"]),
            (learner, teacher, result.get("learner_response", {})),
        ):
            if first is not None and second is not None and effects:
                text += (
                    str(first.name)
                    + " toward "
                    + str(second.name)
                    + ": "
                    + ", ".join(
                        key + " " + format(amount, "+g")
                        for key, amount in effects.items()
                        if amount
                    )
                    + ". "
                )
        if return_confirmed and learner in returned:
            from .assessment_news import record

            observations = (
                {"mouse": [learner.ID, teacher.ID]}
                if any(item.get("check") for item in result["choices"])
                else {}
            )
            source = dict(result, observation_sources=observations)
            record(
                learner,
                teacher,
                returned,
                source,
                row["booking"],
                owner,
                game,
                feedback=result["feedback"],
            )
    if todo:
        text += (
            "Not yet reviewed: " + joined_names([plan["names"][i] for i in todo]) + ". "
        )
    text += "This was a progress check, not approval for any warrior ceremony."
    if food:
        text += " Prey brought back: " + str(food) + "."
    booking.update(
        status="completed",
        summary=escape(text),
        assessment_result=dict(
            training_check=True,
            cohort=True,
            reviews=deepcopy(done),
            unreviewed=todo,
            prey=food,
            text=text,
        ),
    )
    activities._write(game, current)
    row["cohort_finished"] = True
    row["cohort_summary"] = text
    from .assessment_reports import on_return

    player = game.clan.your_cat
    reports = []
    order = value["source"].get("progress_review_order")
    if return_confirmed and order:
        from .progress_orders import (
            report as ordered_report,
            recipient as ordered_recipient,
        )

        reports = ordered_report(row, owner, game)
        if teacher is player:
            recipient = ordered_recipient(order, owner, game)
            text += (
                " "
                + str(recipient.name)
                + " requested the review. You can report these actual results to them in Talk."
                if recipient is not None
                else " The original officer’s request is no longer active. Completed individual reviews are kept."
            )
    elif return_confirmed and player.ID in value["learners"]:
        report = on_return(player, teacher, row["booking"], owner, game)
        if report:
            reports = [report]
    for report in reports:
        text += " " + report["text"]
    if reports or return_confirmed and order and teacher is player:
        row["cohort_summary"] = text
        current = deepcopy(activities.current(game))
        booking = next(
            item for item in current["personal_outings"] if item["id"] == row["booking"]
        )
        booking["summary"] = escape(text)
        booking["assessment_result"]["text"] = text
        activities._write(game, current)
    people = returned or [player]
    involved = [i for i in plan["participants"] if i in owner.all_cats] + [
        report["recipient"] for report in reports
    ]
    game.cur_events_list.append(
        event_factory(text, ["patrol"], list(dict.fromkeys(involved)))
    )
    from wilder_worlds_core.life_events import brook_record_life

    for person in people:
        for entry in done:
            history_beginning(person).setdefault(
                "brook_warrior_assessment_records", []
            ).append(dict(apprentice=entry["learner"], **deepcopy(entry["result"])))
    brook_record_life(
        people,
        game.clan.age,
        str(game.clan.name),
        "Training progress check",
        text,
        dict(
            ww_tick=plan["tick"],
            case="group_progress",
            assessor=plan["assessor"],
            cohort=True,
            reviewed=[entry["learner"] for entry in done],
        ),
        key=row["booking"],
        recipients=[person.ID for person in people],
    )


def complete(row, passed, outcome, owner, game, event_factory, *, rng, single):
    reason = live(row, owner, game, fit=outcome != "withdrawn")
    if reason:
        raise choices.AssessmentError(reason)
    result = single(row, passed, outcome)
    add_review(row, result)
    if outcome == "withdrawn":
        finish(row, owner, game, event_factory)
    elif game.clan.your_cat.ID == row["plan"]["assessor"]:
        if not remaining(row):
            finish(row, owner, game, event_factory)
    else:
        for identifier in remaining(row):
            other, result_other = npc_review(
                row, owner.all_cats[identifier], owner, game, rng, single
            )
            add_review(row, result_other, learner=identifier)
        finish(row, owner, game, event_factory)
    return result


def end(owner, game, event_factory, revision, *, rng):
    controller = game.clan.your_cat
    row = choices.session(controller)
    if not pending(row) or row["status"] == "active" or row["revision"] != revision:
        raise choices.AssessmentError(
            "Complete or stop the current individual review first."
        )
    people = [
        owner.all_cats[i] for i in row["plan"]["participants"] if i in owner.all_cats
    ]
    with choices.transaction(owner, game, people, rng):
        finish(row, owner, game, event_factory)
