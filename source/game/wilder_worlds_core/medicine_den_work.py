from . import medicine_knowledge as medicine
from .recovery_moments import present
from .services import rank


def staff(owner, game):
    return [
        cat
        for cat in medicine.staff(owner, game, game.clan.your_cat, working=True)
        if present(cat, owner, game)
    ]


def mentor(actor, people):
    return next(
        (
            cat
            for cat in people
            if cat.ID == str(actor.mentor)
            and rank(cat) == "medicine cat"
            and cat is not actor
        ),
        None,
    )


def choices(owner, game):

    from .medical_care import residents

    actor = game.clan.your_cat
    if not present(actor, owner, game):
        return {}
    people = staff(owner, game)
    result = {}

    def add(operation, provider, illness, target=None):
        action = operation, provider.ID, illness, target.ID if target else None
        result["|".join(str(value or "") for value in action)] = action

    doctor = actor in people and rank(actor) == "medicine cat"
    teacher = (
        mentor(actor, people) if rank(actor) == "medicine cat apprentice" else None
    )
    supervised = actor in people and teacher is not None
    if doctor or supervised:
        topics = medicine.known(actor)
        patients = [
            cat for cat in residents(owner, game, actor) if present(cat, owner, game)
        ]
        can_study = (
            medicine.state(actor)["learning"].get("moon") != medicine.stamp(game).moon
        )
        for illness, recipe in medicine.RECIPES.items():
            if "remedy:" + illness not in topics:
                if not can_study:
                    continue
                if doctor and all(
                    "herb:" + herb in topics for herb in recipe["ingredients"]
                ):
                    add("learn", actor, illness)
                for other in people:
                    if (
                        other is not actor
                        and rank(other) == "medicine cat"
                        and (doctor or other is teacher)
                        and "remedy:" + illness in medicine.known(other)
                    ):
                        add("learn", actor, illness, other)
            else:
                for patient in patients:
                    if (
                        (doctor or "remedy:" + illness in medicine.known(teacher))
                        and illness in patient.illnesses
                        and medicine.key(game, patient, illness)
                        not in medicine.state(patient)["received_attempts"]
                    ):
                        add("treat", actor, illness, patient)
                if doctor:
                    for pupil in people:
                        if (
                            rank(pupil) == "medicine cat apprentice"
                            and str(pupil.mentor) == actor.ID
                            and "remedy:" + illness not in medicine.known(pupil)
                            and medicine.state(pupil)["learning"].get("moon")
                            != medicine.stamp(game).moon
                        ):
                            add("teach", pupil, illness, actor)

    for illness in actor.illnesses:
        if (
            illness not in medicine.RECIPES
            or medicine.key(game, actor, illness)
            in medicine.state(actor)["received_attempts"]
        ):
            continue
        for provider in people:
            if (
                provider is not actor
                and rank(provider) == "medicine cat"
                and "remedy:" + illness in medicine.known(provider)
            ):
                add("request", provider, illness, actor)
    return result


def category(action):
    return "treat" if action[0] in ("treat", "request") else "learn"


def schedule(action, owner, game, *, source=None, expected=None, summary=None):

    operation, identifier, _, target_id = action
    if operation == "request":
        return dict(period=None, assignment=None), [], ""
    actor = game.clan.your_cat
    provider = owner.all_cats[identifier]
    people = {actor.ID: actor, provider.ID: provider}
    if category(action) == "learn" and target_id is not None:
        teacher = owner.all_cats[target_id]
        people[teacher.ID] = teacher
    elif rank(provider) == "medicine cat apprentice":
        teacher = mentor(provider, staff(owner, game))
        if teacher is None:
            return (
                None,
                [],
                "Your actual medicine-cat mentor must be available to supervise this work.",
            )
        people[teacher.ID] = teacher
    from .medicine_rounds import timetable

    timing, reason = timetable(
        owner,
        game,
        list(people.values()),
        source=source,
        expected=expected,
        summary=summary,
    )
    return timing, list(people), reason


def practice_lines(action, owner, game):
    from . import clinical_progress as practice

    operation, identifier, _, target_id = action
    if operation == "request":
        return []
    learner = owner.all_cats[identifier]
    teacher = (
        owner.all_cats.get(target_id)
        if category(action) == "learn"
        else practice.supervisor(learner, owner, game)
    )
    label = "Remedy study" if category(action) == "learn" else "Prepared treatment"
    good = practice.preview(learner, game, label, teacher=teacher)
    lines = [
        str(learner.name)
        + f": +{good['experience_gain']:g} general experience; +{good['gain']:g} Healer practice."
    ]
    if category(action) == "treat":
        bad = practice.preview(learner, game, label, teacher=teacher, successful=False)
        lines[0] = "Successful treatment — " + lines[0]
        lines.append(
            f"If treatment brings no improvement: +{bad['experience_gain']:g} experience; +{bad['gain']:g} Healer practice."
        )
    lines.append(
        f"Clinical allowance left this week: {good['experience_left']:g} experience and {good['points_left']:g} practice points. Normal total caps also apply."
    )
    if good["skill_kind"] == "separate":
        lines.append(
            "Healer practice is recorded separately from existing specialties."
        )
    elif good["skill_kind"] == "interest":
        lines.append(
            "Practice adds points to the existing Healer interest; becoming a trained specialty follows its usual rules."
        )
    if (
        category(action) == "learn"
        and teacher is not None
        and rank(teacher) == "medicine cat"
    ):
        shown = practice.preview(teacher, game, "Remedy instruction")
        lines.append(
            str(teacher.name)
            + f" earns up to +{shown['experience_gain']:g} experience and +{shown['gain']:g} Healer practice for teaching."
        )
    return lines


def describe(action, owner, game, *, include_schedule=True):
    operation, identifier, illness, target_id = action
    provider = owner.all_cats[identifier]
    target = owner.all_cats.get(target_id)
    treating = category(action) == "treat"
    title = (
        str(target.name) + ": " + illness
        if treating
        else medicine.RECIPES[illness]["name"]
    )
    sub = (
        ("Ask " if operation == "request" else "Healer: ") + str(provider.name)
        if treating
        else "Teach " + str(provider.name)
        if operation == "teach"
        else "Study with " + str(target.name)
        if target
        else "Your study"
    )
    detail = [("Healer: " if treating else "Learner: ") + str(provider.name)]
    if target:
        detail.append(("Patient: " if treating else "Teacher: ") + str(target.name))
    if operation == "treat" and rank(provider) == "medicine cat apprentice":
        teacher = mentor(provider, staff(owner, game))
        detail.append("Supervising mentor: " + str(teacher.name))
    label = (
        "Ask for this treatment"
        if operation == "request"
        else "Treat patient"
        if treating
        else "Teach your apprentice"
        if operation == "teach"
        else "Ask for instruction"
        if target
        else "Study this remedy"
    )
    timing, crew, reason = (
        schedule(action, owner, game)
        if include_schedule
        else (dict(period=None, assignment=None), [], "")
    )
    if reason:
        detail.append(reason)
    elif timing.get("period"):
        detail.append(
            ("Continue the " if timing.get("session") else "Set aside the ")
            + timing["period"]
            + " clinic session."
        )
        detail.append(
            "Several treatments, study and patient rounds with this team can share the session. Each remedy still has its own study and treatment limits."
        )
    if include_schedule:
        detail.extend(practice_lines(action, owner, game))
    return dict(
        title=title,
        sub=sub,
        lines=detail,
        label=label,
        available=not reason,
        timing=timing,
        crew=crew,
    )


def perform(key, owner, game, rng, *, expected=None):
    from integration.quarter_moon.acute_boundary import world_lock
    from .services import history_beginning

    if getattr(game, "_ww_weekly_turn_processing", False):
        raise medicine.MedicineError("Wait for this week to finish.")
    with world_lock(game), medicine.transaction(owner, game, rng):
        action = choices(owner, game).get(key)
        if action is None:
            raise medicine.MedicineError(
                "Your role, condition or available company changed. Choose an action again."
            )
        operation, identifier, illness, target_id = action
        provider, target = owner.all_cats[identifier], owner.all_cats.get(target_id)
        teacher = (
            mentor(provider, staff(owner, game))
            if operation == "treat" and rank(provider) == "medicine cat apprentice"
            else None
        )
        timing, crew, reason = schedule(action, owner, game)
        if reason:
            raise medicine.MedicineError(reason)
        if expected is not None and expected != dict(
            key=key, tick=medicine.stamp(game).tick, timing=timing, crew=crew
        ):
            raise medicine.MedicineError(
                "The clinic team or available time changed. Review the action before beginning."
            )
        if operation != "request":
            timing, crew, reason = schedule(
                action,
                owner,
                game,
                source="clinic-action|"
                + str(medicine.stamp(game).tick)
                + "|"
                + game.clan.your_cat.ID
                + "|"
                + key,
                expected=timing,
                summary=("Study: " if category(action) == "learn" else "Patient care: ")
                + medicine.RECIPES[illness]["name"]
                + ".",
            )
            if reason:
                raise medicine.MedicineError(reason)
        text = (
            medicine.treat(provider, target, illness, owner, game, rng)
            if category(action) == "treat"
            else medicine.learn(provider, illness, owner, game, target)
        )
        if category(action) == "learn" and target is not None:
            from .leadership_journey import change

            change(provider, target, (("trust", 1), ("respect", 1)), text)
            change(target, provider, (("respect", 1),), text)

        receipt = dict(
            schema=1,
            tick=medicine.stamp(game).tick,
            action=operation,
            actor=game.clan.your_cat.ID,
            provider=identifier,
            target=target_id,
            illness=illness,
            supervisor=teacher.ID if teacher else None,
            timing=timing,
            crew=crew,
        )
        book = history_beginning(game.clan.your_cat)
        actions = book.get("ww_clinic_actions", [])
        if not isinstance(actions, list):
            raise medicine.MedicineError(
                "Your clinic-action record needs review. Its original data has been preserved."
            )
        book.setdefault("ww_clinic_actions", []).append(receipt)
        return (
            text
            + (" " + str(teacher.name) + " supervised your work." if teacher else "")
            + (
                " This work is recorded in the " + timing["period"] + " clinic session."
                if timing.get("period")
                else ""
            )
        )
