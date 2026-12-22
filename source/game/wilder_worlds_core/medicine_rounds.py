from copy import deepcopy
from html import escape
import random

from . import medicine_knowledge as medicine
from .medicine_den_work import staff, mentor
from .recovery_moments import present, conditions
from .services import rank, history_beginning

KEY = "ww_medicine_rounds"


def require(value, message):
    if not value:
        raise medicine.MedicineError(message)


def read(actor):
    value = (actor.history.beginning or {}).get(KEY, dict(schema=1, rounds=[]))
    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and isinstance(value.get("rounds"), list),
        "Your patient-rounds record needs review. Its original data has been preserved.",
    )
    previous = -1
    for row in value["rounds"]:
        require(
            isinstance(row, dict)
            and type(row.get("tick")) is int
            and row["tick"] > previous
            and isinstance(row.get("source"), str)
            and isinstance(row.get("group"), str)
            and isinstance(row.get("crew"), list)
            and actor.ID in row["crew"]
            and all(isinstance(i, str) for i in row["crew"])
            and isinstance(row.get("patients"), list)
            and isinstance(row.get("text"), str)
            and row.get("choice") in ("practise", "watch", "review", "explain")
            and isinstance(row.get("changes"), dict)
            and isinstance(row.get("experience"), dict),
            "A patient-rounds receipt needs review. Its original data has been preserved.",
        )
        previous = row["tick"]
    return deepcopy(value)


def team(owner, game):
    actor = game.clan.your_cat
    people = staff(owner, game)
    if actor not in people:
        return []
    if rank(actor) == "medicine cat apprentice":
        teacher = mentor(actor, people)
        return [actor, teacher] if teacher else []
    if rank(actor) == "medicine cat":
        return [actor] + [
            cat
            for cat in people
            if rank(cat) == "medicine cat apprentice" and str(cat.mentor) == actor.ID
        ]
    return []


def timetable(owner, game, people, *, source=None, expected=None, summary=None):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.clinic-time"
    callback = (
        runtime.get(key)
        if runtime is not None and key in runtime.capabilities
        else None
    )
    if callback is None:
        return dict(period=None, assignment=None), ""
    try:
        return callback(
            game,
            people,
            identifier=source,
            expected=expected,
            summary=summary,
            reuse=True,
        )
    except ValueError as error:
        raise medicine.MedicineError(str(error)) from error


def compare_conditions(active, previous):
    severity = {"minor": 0, "major": 1, "severe": 2}
    old = {(row["kind"], row["name"]): row for row in previous if isinstance(row, dict)
           and isinstance(row.get("kind"), str) and isinstance(row.get("name"), str)
           and isinstance(row.get("severity"), str)}
    changes = []
    for row in active:
        before = old.pop((row["kind"], row["name"]), None)
        status = "new"
        if before is not None:
            if type(row.get("onset")) is int and type(before.get("onset")) is int:
                if row["onset"] == before["onset"]:
                    difference = severity.get(row["severity"], 0) - severity.get(before["severity"], 0)
                    status = "worsened" if difference > 0 else "improved" if difference < 0 else "continuing"
                else:
                    status = "new episode"
            else:
                status = "seen again"
        changes.append(dict(row, status=status))
    for row in old.values():
        changes.append(dict(row, status="resolved"))
    return changes


def followup_patients(record, residents, owner, game, group, now):
    previous = {}
    for round_ in reversed(record["rounds"]):
        if round_["group"] != group or not 0 < now - round_["tick"] <= 4:
            continue
        for case in round_["patients"]:
            if isinstance(case, dict) and isinstance(case.get("cat"), str) and isinstance(case.get("conditions"), list):
                previous.setdefault(case["cat"], case["conditions"])
    result = []
    for patient in residents:
        if not present(patient, owner, game):
            continue
        active = conditions(patient)
        old = previous.get(patient.ID, [])
        if active or old:
            result.append(dict(cat=patient.ID, conditions=active, followups=compare_conditions(active, old)))
    return result


def case_summary(patient):
    changes = patient.get("followups")
    if changes is None:
        return ", ".join(condition["name"] for condition in patient["conditions"])
    labels = {
        "new": "first check", "new episode": "new episode", "seen again": "seen again",
        "continuing": "ongoing", "improved": "less severe", "worsened": "more severe", "resolved": "no longer present",
    }
    return ", ".join(f"{row['name']} ({labels[row['status']]})" if row["status"] == "resolved"
                     else f"{row['name']} ({row['severity']}; {labels[row['status']]})" for row in changes)


def proposal(owner, game):
    from .medical_care import residents

    actor = game.clan.your_cat
    now = medicine.stamp(game).tick
    record = read(actor)
    completed = next(
        (row for row in reversed(record["rounds"]) if row["tick"] == now), None
    )
    if completed:
        return dict(completed=True, memory=completed), ""
    people = team(owner, game)
    if not people:
        return None, (
            "Patient rounds are work for a medicine cat, or a medicine-cat apprentice "
            "with their actual mentor present and fit for duty. You can request your own care or use Your recovery instead."
        )
    timing, reason = timetable(owner, game, people)
    if reason:
        return None, reason
    group = str(actor.status.group_ID)
    patients = followup_patients(record, residents(owner, game, actor), owner, game, group, now)
    if not patients:
        return (
            None,
            "No local patient with an active illness or injury is here for rounds. Remedy study and gathering are separate duties.",
        )
    return dict(
        completed=False,
        tick=now,
        group=group,
        actor=actor.ID,
        crew=[cat.ID for cat in people],
        patients=patients,
        timing=timing,
        pupil=rank(actor) == "medicine cat apprentice",
    ), ""


def options(value):
    if value["pupil"]:
        return (
            ("practise", "Examine patients with your mentor", 6),
            ("watch", "Ask your mentor to demonstrate", 3),
        )
    return (
        (
            ("review", "Check symptoms and discuss rest", 3),
            ("explain", "Talk through each case with your apprentice", 3),
        )
        if len(value["crew"]) > 1
        else (("review", "Check symptoms and discuss rest", 3),)
    )


def practice_case(value, choice, cat, owner):
    if rank(cat) == "medicine cat apprentice":
        teacher = owner.all_cats.get(str(cat.mentor))
        require(
            teacher is not None and teacher.ID in value["crew"],
            "The patient-rounds lesson needs its actual medicine-cat mentor.",
        )
        label = (
            "Patient examination"
            if value["pupil"] and cat.ID == value["actor"] and choice == "practise"
            else "Bedside demonstration"
        )
        return label, teacher
    return "Clinical review", None


def practice_preview(value, choice, cat, owner, game):
    from . import clinical_progress

    label, teacher = practice_case(value, choice, cat, owner)
    return clinical_progress.preview(cat, game, label, teacher=teacher)


def narrative(value, choice, owner):
    if value["pupil"]:
        teacher = owner.all_cats[value["crew"][1]]
        text = f"You make the rounds beside {teacher.name}. " + (
            f"{teacher.name} guides you as you ask about symptoms and carefully check each patient. "
            if choice == "practise"
            else f"You ask {teacher.name} to demonstrate how a patient’s symptoms guide their care. "
        )
    else:
        text = (
            "You review the patients’ symptoms and ask how they have been resting. "
            if choice == "review"
            else "You ask your apprentice to describe the changes they notice, then explain what to watch for and when to call you. "
        )
    text += " You record the findings from each check."
    for patient in value["patients"]:
        name = owner.all_cats[patient["cat"]].name
        text += f" {name}: {case_summary(patient)}."
    text += (
        "The lesson gives you practice observing real cases. " if value["pupil"] else ""
    )
    text += "These checks support recovery; they do not replace needed herbs, prey or further treatment."
    return text


def commit(owner, game, shown, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from .leadership_journey import change
    from .life_events import brook_record_life
    from .personal_knowledge import learn
    from .recovery_care import BEDSIDE_KEY
    from scripts.event_class import Single_Event

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for this week to finish.",
    )
    with world_lock(game), medicine.transaction(owner, game, random):
        current, reason = proposal(owner, game)
        require(
            current == shown and current is not None and not current["completed"],
            reason
            or "The patients, mentor or available time changed. Review your rounds again.",
        )
        selected = next((row for row in options(current) if row[0] == choice), None)
        require(selected is not None, "Choose one of the approaches shown.")
        actor = game.clan.your_cat
        crew = [owner.all_cats[i] for i in current["crew"]]
        source = f"medicine-rounds|{actor.ID}|{current['tick']}"
        text = narrative(current, choice, owner)
        timing, blocked = timetable(
            owner,
            game,
            crew,
            source=source,
            expected=current["timing"],
            summary="Patient rounds in the medicine den.",
        )
        require(not blocked, blocked)
        from . import clinical_progress

        effects = {}
        experience = {}
        practice = {}
        for cat in crew:
            label, teacher = practice_case(current, choice, cat, owner)
            receipt = clinical_progress.reward(
                cat, owner, game, source + "|" + cat.ID, label, teacher=teacher
            )
            practice[cat.ID] = receipt
            experience[cat.ID] = receipt["progress"]["experience_gain"]
            text += " " + clinical_progress.describe(cat, receipt)
            for patient in current["patients"]:
                topics = [
                    "care-observation:" + condition["kind"] + ":" + condition["name"]
                    for condition in patient["conditions"]
                ]
                topics.extend("care-followup:" + condition["kind"] + ":" + condition["name"] + ":" + condition["status"]
                              for condition in patient["followups"])
                require(
                    learn(
                        cat,
                        topics,
                        game.clan.age,
                        source + "|" + patient["cat"],
                        dict(
                            method="personally attended patient rounds",
                            patient=patient["cat"],
                            tick=current["tick"],
                            supervisor=crew[1].ID if current["pupil"] else actor.ID,
                            conditions=deepcopy(patient["conditions"]),
                            followups=deepcopy(patient["followups"]),
                        ),
                        preserve_history=True,
                    ),
                    "The observation notes could not be recorded. Your original data has been preserved.",
                )
        for other in crew:
            if other is actor:
                continue
            effects[other.ID] = dict(
                actor=change(actor, other, (("trust", 2), ("respect", 1)), text),
                other=change(other, actor, (("trust", 1), ("respect", 1)), text),
            )
        for patient in current["patients"]:
            cat = owner.all_cats[patient["cat"]]
            for condition in patient["conditions"]:
                row = (
                    cat.illnesses if condition["kind"] == "illness" else cat.injuries
                )[condition["name"]]
                episode = row.get("ww_weekly_recovery", {}).get("recovery", {})
                if type(episode.get("onset")) is int:
                    row[BEDSIDE_KEY] = dict(
                        schema=1,
                        tick=current["tick"],
                        source=source,
                        episode={
                            key: episode.get(key) for key in ("kind", "name", "onset")
                        },
                    )
        patient_changes = {}
        for patient in current["patients"]:
            cat = owner.all_cats[patient["cat"]]
            if cat.moons < 2:
                continue
            changes = {}
            for healer in crew:
                if healer is cat:
                    continue
                opinion = cat.relationships.get(healer.ID)
                if opinion is not None and opinion.like < -20:
                    continue
                recovered = any(item["status"] in ("resolved", "improved") for item in patient["followups"])
                changes[healer.ID] = change(cat, healer, (("trust", 2 if recovered else 1),),
                                            f"{healer.name} checked {cat.name}'s condition during medicine-den rounds.")
            if changes:
                patient_changes[cat.ID] = changes
        row = dict(
            schema=1,
            tick=current["tick"],
            source=source,
            group=current["group"],
            crew=current["crew"],
            patients=deepcopy(current["patients"]),
            choice=choice,
            timing=timing,
            text=text,
            experience=experience,
            changes=effects,
            patient_changes=patient_changes,
            clinical_practice=practice,
        )
        history_beginning(actor).setdefault(KEY, dict(schema=1, rounds=[]))[
            "rounds"
        ].append(row)
        patients = [owner.all_cats[p["cat"]] for p in current["patients"]]
        participants = list({cat.ID: cat for cat in [*crew, *patients]}.values())
        brook_record_life(
            participants,
            game.clan.age,
            "Medicine den",
            "Patient rounds",
            text,
            dict(
                private=True,
                ww_tick=current["tick"],
                clinic_rounds=source,
                experience=experience,
                clinical_practice=deepcopy(practice),
                relationship_changes=effects,
            ),
            key=source,
            recipients=current["crew"],
            observers=current["crew"],
        )
        for case in current["patients"]:
            patient = owner.all_cats[case["cat"]]
            people = list({cat.ID: cat for cat in [*crew, patient]}.values())
            if len(people) < 2:
                continue
            clinicians = ", ".join(str(cat.name) for cat in crew if cat is not patient)
            account = f"{clinicians} checked on {patient.name}: {case_summary(case)}."
            brook_record_life(people, game.clan.age, game.clan.name, "Patient check-in", account,
                              dict(ww_tick=current["tick"], patient=patient.ID, crew=current["crew"],
                                   followups=deepcopy(case["followups"]), private=True,
                                   relationship_changes=patient_changes.get(patient.ID, {})),
                              key=source + "|case|" + patient.ID, observers=[cat.ID for cat in people])
        event = Single_Event(escape(text), ["health"], [cat.ID for cat in participants])
        event._ww_event_unknown_fields = {"ww_clinic_witnesses": current["crew"]}
        game.cur_events_list.append(event)
        return deepcopy(row)
