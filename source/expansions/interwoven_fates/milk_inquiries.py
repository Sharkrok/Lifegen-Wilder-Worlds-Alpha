from copy import deepcopy

from . import parentage_records as records


def lesson_chance(learner, medic):
    relation = medic.relationships.get(learner.ID)
    return max(
        0.05,
        min(
            0.85,
            0.18
            + sum(getattr(relation, field, 0) for field in ("like", "trust", "respect"))
            / 450,
        ),
    )


def experience(medic):
    tenure = sum(
        max(0, row.get("moons_as", 0))
        for row in medic.status.group_history
        if str(row.get("rank")) == "medicine cat" and type(row.get("moons_as")) is int
    )
    return tenure, max(0, float(medic.experience))


def detection_chance(medic, failures):
    tenure, practiced = experience(medic)
    return min(
        0.85,
        0.06
        + min(practiced, 400) / 1000
        + min(tenure, 100) / 400
        + min(max(0, failures - 1), 4) * 0.035,
    )


def memories(medic, game):
    from . import cross_clan_records
    from wilder_worlds_core.personal_history import witnesses

    reasons = []
    if any(
        not pair["revealed"] and pair["stage"] in ("secret_meetings", "secret_mates")
        for pair in cross_clan_records.mapping(medic).values()
    ):
        reasons.append("personal secret relationship")
    if any(
        plan["stage"] in ("hidden", "exposed")
        for plan in records.plans(medic)["plans"].values()
    ):
        reasons.append("personal concealed parentage")
    rows = (medic.history.beginning or {}).get("brook_life_events", ())
    for row in rows:
        if (
            not isinstance(row, dict)
            or medic.ID not in witnesses(row)
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= game.clan.age
        ):
            continue
        kind = row.get("kind")
        if kind == "Parentage cover agreement" and medic.ID in {
            row.get("details", {}).get(key)
            for key in ("mother_id", "father_id", "caregiver_id")
        }:
            reasons.append("personal concealed parentage")
        if kind in (
            "Murder witnessed",
            "Murder evidence",
            "Murder confession",
            "parentage_cover_exposed",
        ):
            reasons.append("past betrayal or violence")
        elif kind in (
            "Death vigil",
            "Death vigil attendance",
            "Grief over a known death",
        ):
            reasons.append("past vigils and grief")
    return list(dict.fromkeys(reasons))


def failed(plan, learner, medic, owner, game, rng):
    previous = plan["findings"].get(medic.ID, {})
    if previous.get("level") == "plan":
        return
    failures = previous.get("failures", 0) + 1
    tenure, practiced = experience(medic)
    finding = dict(
        previous,
        failures=failures,
        moon=game.clan.age,
        learner=learner.ID,
        tenure=tenure,
        experience=practiced,
        chance=detection_chance(medic, failures),
        level=previous.get("level", "none"),
    )
    plan["findings"][medic.ID] = finding
    if rng.random() >= finding["chance"]:
        return
    finding["level"] = "surface"
    text = (
        f"{records.name(medic)} notices {records.name(learner)} steering casual questions "
        "toward drying a queen’s milk. They ask whether an expected litter is the reason."
    )
    records.emit(
        owner,
        game,
        [medic, learner],
        "Milk-herb inquiry suspicion",
        text,
        dict(plan_key=plan["key"], level="surface"),
        observers=[medic, learner],
    )
    full = min(
        0.9,
        0.22
        + min(practiced, 400) / 1200
        + min(tenure, 100) / 500
        + min(failures - 1, 4) * 0.08,
    )
    finding["plan_chance"] = full
    if rng.random() >= full:
        return
    finding["level"] = "plan"
    actors = [
        owner.all_cats[plan[key]] for key in ("mother_id", "father_id", "caregiver_id")
    ]
    closeness = sum(
        (
            getattr(medic.relationships.get(cat.ID), "like", 0)
            + getattr(medic.relationships.get(cat.ID), "trust", 0)
        )
        / 2
        for cat in actors
    ) / len(actors)
    trait = str(medic.personality.trait)
    history = memories(medic, game)
    strict = trait in ("strict", "righteous", "loyal", "disciplined")
    gentle = trait in ("compassionate", "gentle", "empathetic", "loving", "benevolent")
    severe = trait in ("bloodthirsty", "vengeful", "cold", "manipulative", "ambitious")
    expose = 0.25 + 0.35 * strict - 0.20 * gentle + 0.15 * severe - closeness / 200
    expose -= 0.20 * any(reason.startswith("personal ") for reason in history)
    expose += 0.15 * ("past betrayal or violence" in history)
    expose -= 0.10 * ("past vigils and grief" in history)
    expose = max(0.03, min(0.95, expose))
    finding.update(
        trait=trait, closeness=closeness, history=history, exposure_chance=expose
    )
    text = (
        f"{records.name(medic)} presses {records.name(learner)} about the inconsistencies "
        "until the staged-parentage plan becomes clear. "
    )
    text += (
        "They insist the Clan deserves an honest account. "
        if strict
        else "They ask first whether the kits will be fed and cared for. "
        if gentle
        else "They weigh the power this secret gives them over the cats involved. "
        if severe
        else "They question the risks to the kits and the trust placed in the cats involved. "
    )
    if closeness >= 60:
        text += "Their affection for the cats involved makes the conversation gentler. "
    elif closeness <= -20:
        text += "Existing distrust makes their questioning sharply accusatory. "
    for reason, words in (
        (
            "personal secret relationship",
            "Their own secret bond makes them hesitate before condemning anyone. ",
        ),
        (
            "personal concealed parentage",
            "Their own experience of concealed parentage shapes their advice. ",
        ),
        (
            "past betrayal or violence",
            "Their memories of betrayal or violence make this harder to accept. ",
        ),
        (
            "past vigils and grief",
            "Their memories of loss bring their concern back to the kits. ",
        ),
    ):
        if reason in history:
            text += words
    if medic is game.clan.your_cat:
        finding["reaction"] = "pending"
        text += "They must decide whether to keep the confidence or tell the Clan."
    elif rng.random() < expose:
        finding["reaction"] = "expose"
        text += "They refuse to conceal what they have learned."
    elif (
        closeness >= 40
        or gentle
        or any(reason.startswith("personal ") for reason in history)
    ):
        finding["reaction"] = "support"
        text += "They keep the confidence and offer to help protect the kits."
    else:
        finding["reaction"] = "refuse"
        text += (
            "They keep the conversation private but refuse to help with the deception."
        )
    records.emit(
        owner,
        game,
        [medic, learner, *actors],
        "Parentage inquiry discovery",
        text,
        dict(plan_key=plan["key"], finding=deepcopy(finding)),
        observers=[medic, learner],
    )


def teach(plan, mother, owner, game, rng):
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from wilder_worlds_core.personal_knowledge import learn

    book = deepcopy(records.lesson_book(mother))
    if records.knows(mother, game.clan.age) or str(game.clan.age) in book["attempts"]:
        return False
    teachers = [
        cat
        for cat in owner.all_cats.values()
        if records.present(cat, owner, game)
        and current_group(cat, game.clan) == plan["group"]
        and cat is not mother
        and str(cat.status.rank) == "medicine cat"
        and not cat.not_working()
        and plan["findings"].get(cat.ID, {}).get("level") != "plan"
    ]
    if not teachers:
        return False
    medic = max(teachers, key=lambda cat: lesson_chance(mother, cat))
    learner = mother
    proxies = [
        cat
        for cat in owner.all_cats.values()
        if records.present(cat, owner, game)
        and current_group(cat, game.clan) == plan["group"]
        and cat not in (mother, medic)
        and cat.moons >= 15
        and not cat.not_working()
        and records.helpers(mother, cat, owner)
        and lesson_chance(cat, medic) > lesson_chance(mother, medic)
    ]
    if proxies and rng.random() < 0.10:
        learner = max(proxies, key=lambda cat: lesson_chance(cat, medic))
    success = rng.random() < lesson_chance(learner, medic)
    book["attempts"][str(game.clan.age)] = dict(
        teacher=medic.ID,
        learner=learner.ID,
        plan=plan["key"],
        success=success,
        chance=lesson_chance(learner, medic),
    )
    if mother.history.beginning is None:
        mother.history.beginning = {}
    mother.history.beginning[records.LESSONS] = book
    if success:
        for cat in {mother.ID: mother, learner.ID: learner}.values():
            learn(
                cat,
                [records.TOPIC],
                game.clan.age,
                f"milk-lesson:{plan['key']}:{game.clan.age}",
                dict(
                    method="milk-herb instruction",
                    teacher_id=medic.ID,
                    via_id=learner.ID,
                ),
                preserve_history=True,
            )
            if not records.knows(cat, game.clan.age):
                raise ValueError("The milk-herb lesson could not be retained.")
    text = (
        f"{records.name(learner)} asks {records.name(medic)} about herbs used after kitting. "
        + (
            "They learn how milk-drying herbs work."
            if success
            else "They leave without understanding enough to use them safely."
        )
    )
    records.emit(
        owner,
        game,
        [learner, medic],
        "Milk-herb lesson",
        text,
        dict(plan_key=plan["key"], success=success),
        observers=[learner, medic],
    )
    if learner is not mother:
        text = (
            f"{records.name(learner)} reports back to {records.name(mother)} after asking about milk-drying herbs. "
            + (
                "They pass on what they learned."
                if success
                else "They could not learn enough to help."
            )
        )
        records.emit(
            owner,
            game,
            [mother, learner],
            "Milk-herb proxy report",
            text,
            dict(plan_key=plan["key"], success=success),
            observers=[mother, learner],
        )
    if not success:
        failed(plan, learner, medic, owner, game, rng)
    return True
