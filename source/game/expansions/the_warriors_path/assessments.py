from wilder_worlds_core.services import history_beginning, rank
from wilder_worlds_core.hearing_jurisdiction import shunned
from .training import WARRIOR_MENTOR_RANKS, tick_duty_active


ASSESSMENT_TASKS = {
    "track and catch prey without directions": ("lost_trail", "startled_prey"),
    "follow a scent trail and bring back a clean catch": (
        "lost_trail",
        "startled_prey",
    ),
    "choose a safe approach and hunt independently": (
        "startled_prey",
        "unsafe_approach",
    ),
}
FAILURE_TEXT = {
    "lost_trail": "loses the scent trail.",
    "startled_prey": "startles the prey before they can pounce.",
    "unsafe_approach": "approaches from an exposed spot, and the prey escapes.",
}
ASSESSMENT_HISTORY = "brook_warrior_assessment"


def hunting_target(cat, game, recovery):
    from wilder_worlds_core.clan_relations import groups
    from wilder_worlds_core.social_news import seal, tick
    from wilder_worlds_core.wildlife_habitats import profile

    territory = groups(game.clan).get(str(cat.status.group_ID))
    biome = getattr(territory, "override_biome", None) or getattr(territory, "biome", "")
    habitat = profile(biome, getattr(territory, "camp_bg", ""))
    if not habitat:
        return None
    # A short return-to-duty hunt stays on the ground. The same apprentice
    # gets the same quarry if the player reloads before this week's assessment.
    small = ("mouse", "vole", "shrew", "pika", "lemming", "gerbil", "chipmunk")
    other = ("rabbit", "cottontail", "squirrel", "pigeon", "sparrow", "quail",
             "lark", "grouse", "thrush", "robin", "sandpiper", "plover", "blackbird")
    targets = [name for name in habitat["prey"] if name.endswith(
        small if recovery is not None else small + other
    )]
    if not targets:
        return None
    seed = seal([str(getattr(game.clan, "name", "")), cat.ID, tick(game), habitat["theme"]])
    return targets[int(seed[:8], 16) % len(targets)]


def experience_target(cat, mentor):

    base = getattr(cat, "experience_levels_range", {}).get("prepared", (51, 110))[0]
    trait = str(getattr(getattr(mentor, "personality", None), "trait", ""))
    target = base + (
        15
        if trait in ("strict", "disciplined")
        else 10
        if trait in ("careful", "methodical")
        else 0
    )
    previous = (cat.history.beginning or {}).get("training_hollow", {})
    saved = (
        previous.get("assessment_goal")
        if isinstance(previous, dict) and previous.get("mentor") == mentor.ID
        else None
    )
    cap = getattr(cat, "experience_levels_range", {}).get("master", (0, 321))[1]
    return saved if type(saved) is int and base <= saved <= cap else min(cap, target)


def assessment_member(cat):
    if (
        cat is None
        or cat.dead
        or getattr(cat, "faded", False)
        or cat.moons < 6
        or getattr(cat.status, "is_outsider", False)
    ):
        return False
    group = str(cat.status.group_ID)
    if shunned(cat, group):
        return False
    lost = getattr(cat.status, "is_lost", False)
    if callable(lost):
        lost = lost(group) if hasattr(cat.status, "get_standing_with_group") else lost()
    is_exiled = getattr(cat.status, "is_exiled", None)
    exiled = is_exiled(group) if callable(is_exiled) else getattr(cat, "exiled", False)
    return not (lost or exiled)


def wt_fit(cat, game=None):
    return (
        assessment_member(cat)
        and not cat.illnesses
        and not cat.not_working()
        and not tick_duty_active(cat, game)
    )


def qualified_mentor(mentor, apprentice):
    return (
        mentor is not apprentice
        and assessment_member(mentor)
        and str(mentor.status.group_ID) == str(apprentice.status.group_ID)
        and rank(mentor) in WARRIOR_MENTOR_RANKS
    )


def clan_leader(apprentice, game, owner):
    group = str(apprentice.status.group_ID)
    if group == "1":
        leader = getattr(game.clan, "leader", None)
    else:
        leaders = [
            cat
            for cat in owner.all_cats_list
            if str(cat.status.rank) == "leader"
            and str(cat.status.group_ID) == group
            and not cat.dead
        ]
        leader = leaders[0] if len(leaders) == 1 else None
    if (
        leader is not None
        and str(leader.status.rank) == "leader"
        and str(leader.status.group_ID) == group
        and wt_fit(leader, game)
    ):
        return leader
    return None


def illness_episodes(mentor):
    return {
        name: row.get("ww_weekly_recovery", {})
        .get("recovery", {})
        .get("onset", (row.get("moon_start") or 0) * 4)
        for name, row in mentor.illnesses.items()
    }


def recorded_permission(apprentice, mentor, leader):
    state = (apprentice.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    permission = state.get("leader_permission", {})
    if (
        not isinstance(permission, dict)
        or permission.get("mentor") != str(mentor.ID)
        or permission.get("leader") != str(leader.ID)
    ):
        return False
    active = illness_episodes(mentor)
    episodes = permission.get("illnesses")
    if not isinstance(episodes, dict):
        return False
    return any(
        name in active and active[name] == onset for name, onset in episodes.items()
    )


def died_in_apprentice_clan(mentor, apprentice):
    return (
        mentor is not None
        and mentor.dead
        and str(mentor.status.get_last_living_group())
        == str(apprentice.status.group_ID)
    )


def deceased_mentor(apprentice, owner):
    former = getattr(apprentice, "former_mentor", ())
    previous = owner.fetch_cat(former[-1]) if former else None
    return previous if died_in_apprentice_clan(previous, apprentice) else None


def assessment_lead(apprentice, game, owner):
    assigned = owner.fetch_cat(apprentice.mentor) if apprentice.mentor else None
    qualified = qualified_mentor(assigned, apprentice)
    if qualified and wt_fit(assigned, game):
        return assigned, assigned, None
    if assigned is None and not apprentice.mentor:
        assigned = deceased_mentor(apprentice, owner)
    if assigned is None:
        return None, None, None

    leader = clan_leader(apprentice, game, owner)
    if leader is None or leader is assigned:
        return assigned, None, None
    if assigned.dead:
        if died_in_apprentice_clan(assigned, apprentice):
            return assigned, leader, "mentor_died"
        return assigned, None, None
    if not qualified or not assigned.illnesses:
        return assigned, None, None
    approved = recorded_permission(apprentice, assigned, leader)
    if not approved and assigned is not game.clan.your_cat:
        opinion = getattr(assigned, "relationships", {}).get(leader.ID)
        approved = opinion is not None and opinion.trust >= 30
    if approved:
        return assigned, leader, "mentor_approved_while_sick"
    return assigned, None, None


def delegation_leader(apprentice, game, owner):
    mentor = game.clan.your_cat
    if (
        not qualified_mentor(mentor, apprentice)
        or not mentor.illnesses
        or apprentice.dead
        or str(apprentice.status.rank) != "apprentice"
        or apprentice.moons < 10
        or apprentice.mentor != mentor.ID
    ):
        return None
    leader = clan_leader(apprentice, game, owner)
    return leader if leader is not mentor else None


def delegate_assessment(apprentice, game, owner):
    mentor = game.clan.your_cat
    leader = delegation_leader(apprentice, game, owner)
    if leader is None:
        return (
            False,
            "Only a sick assigned mentor can ask their Clan leader to run the assessment.",
        )
    state = (apprentice.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    if state.get("passed"):
        return False, f"{apprentice.name} has already passed the warrior assessment."
    if recorded_permission(apprentice, mentor, leader):
        return (
            False,
            f"{leader.name} already has permission to assess {apprentice.name}.",
        )
    state = history_beginning(apprentice).setdefault(
        ASSESSMENT_HISTORY, {"attempts": [], "passed": False}
    )
    state["leader_permission"] = {
        "mentor": str(mentor.ID),
        "leader": str(leader.ID),
        "illnesses": illness_episodes(mentor),
    }
    return True, f"You ask {leader.name} to assess {apprentice.name} while you recover."


def readiness_reason(cat, game, owner, readiness=None):

    state = (cat.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    if not isinstance(state, dict):
        return "The saved assessment record needs review."
    if state.get("passed"):
        return "Assessment passed. Your warrior ceremony follows when the graduation requirements are met."
    if str(cat.status.rank) != "apprentice" or cat.moons < 10:
        return "The final assessment is available to apprentices from ten moons old."
    from wilder_worlds_core.recovery_history import assessment_reason

    recovery_reason = assessment_reason(cat, game)
    if recovery_reason:
        return recovery_reason
    from integration.quarter_moon.clock import Calendar

    now = Calendar.load(
        int(game.clan.age), getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    if state.get("retry_week_tick", state.get("retry_moon", 0) * 4) > now:
        return "Your mentor wants more practice before another final assessment."
    attempts = state.get("attempts", [])
    if attempts and attempts[-1].get("week_tick", attempts[-1]["moon"] * 4) == now:
        return "You have already attempted a final assessment this week."
    mentor, assessor, _ = assessment_lead(cat, game, owner)
    if not wt_fit(cat, game) or assessor is None:
        return "You and an authorized assessor must be fit and available before the final assessment."
    options = readiness() if readiness else {}
    if options.get("fixed_age"):
        return (
            ""
            if cat.moons >= 12
            else "The selected age-based graduation setting requires twelve moons."
        )
    goal = experience_target(cat, mentor)
    if cat.moons < max(10, options.get("minimum_age", 10)) or cat.experience < goal:
        return f"{mentor.name} wants {goal} experience before your assessment ({cat.experience}/{goal})."
    return ""


def wt_assess(
    cat, game, owner, rng, manual=False, *, event_factory, visible=True, readiness=None
):
    state = (cat.history.beginning or {}).get(
        ASSESSMENT_HISTORY, {"attempts": [], "passed": False}
    )
    moon = int(game.clan.age)
    weekly = getattr(game, "_ww_weekly_loop_enabled", False) is True
    if weekly:
        from integration.quarter_moon.clock import Calendar

        tick = Calendar.load(moon, game.clan._ww_weekly_clock).tick
    if state.get("passed"):
        return True, str(cat.name) + " has already passed the warrior assessment."
    if str(cat.status.rank) != "apprentice" or cat.moons < 10:
        return False, "An apprentice needs more training before a final assessment."
    from wilder_worlds_core.recovery_history import assessment_reason

    recovery_reason = assessment_reason(cat, game)
    if recovery_reason:
        return False, recovery_reason
    if weekly:
        due = state.get("retry_week_tick", state.get("retry_moon", 0) * 4)
        if due > tick:
            remaining = due - tick
            return False, str(cat.name) + f" needs {remaining} more " + (
                "week" if remaining == 1 else "weeks"
            ) + " of practice before another assessment."
        if state["attempts"]:
            previous = state["attempts"][-1]
            if previous.get("week_tick", previous["moon"] * 4) == tick:
                return False, "Only one warrior assessment can be attempted in a week."
    else:
        if state.get("retry_moon", -1) > moon:
            return False, str(
                cat.name
            ) + " needs more practice before another assessment next moon."
        if state["attempts"] and state["attempts"][-1]["moon"] == moon:
            return False, "Only one warrior assessment can be attempted each moon."
    mentor, assessor, reason = assessment_lead(cat, game, owner)
    if not wt_fit(cat, game) or assessor is None:
        return (
            False,
            "A fit apprentice needs their assigned mentor or an authorized Clan leader for the assessment.",
        )
    if manual:
        player = game.clan.your_cat
        if player is not cat and player is not assessor:
            return (
                False,
                "You can take your own assessment or run an assessment you are authorized to give.",
            )
    options = readiness() if readiness is not None else {}
    if options.get("fixed_age"):
        if cat.moons < 12:
            return (
                False,
                "The selected age-based graduation setting requires twelve moons before the final assessment.",
            )
    else:
        target = experience_target(cat, mentor)
        minimum = max(10, options.get("minimum_age", 10))
        if cat.moons < minimum or cat.experience < target:
            return False, (
                f"{mentor.name} wants {cat.name} to reach {target} experience before the final assessment "
                f"({cat.experience}/{target}). Continue the assigned training."
            )
    if weekly and cat is game.clan.your_cat:
        return (
            False,
            "Your final assessment needs your decisions. Open Warrior assessment from Clan activities or the Training hollow.",
        )
    skills = [s for s in (cat.skills.primary, cat.skills.secondary) if s]
    hunting = max(
        [
            getattr(s, "tier", 0)
            for s in skills
            if str(s.path).upper().split(".")[-1]
            in ("HUNTER", "TRACKER", "AMBUSHER", "RUNNER")
        ]
        + [0]
    )
    practice = min(6, len(state["attempts"]))
    chance = min(
        0.95,
        max(
            0.25,
            0.42
            + min(200, cat.experience) / 600
            + 0.035 * hunting
            + 0.045 * practice
            + 0.015 * max(0, cat.moons - 12),
        ),
    )
    from wilder_worlds_core.recovery_history import recent as recent_recovery

    recovery = recent_recovery(cat, game)
    quarry = hunting_target(cat, game, recovery)
    passed = rng.random() < chance
    task = rng.choice(tuple(ASSESSMENT_TASKS))
    outcome = "passed" if passed else rng.choice(ASSESSMENT_TASKS[task])
    opening = f"{assessor.name} sets {cat.name} a final warrior assessment. The task is to {task}. "
    if reason == "mentor_died":
        text = f"After {mentor.name}'s death, Clan leader {opening}"
    elif reason == "mentor_approved_while_sick":
        text = (
            f"Too sick to give the final warrior assessment, {mentor.name} asks Clan leader "
            f"{assessor.name} to stand in. {cat.name} must {task}. "
        )
    else:
        text = opening
    if recovery is not None:
        text += f"With {cat.name}’s recent {recovery['source']['name']} healed, {assessor.name} keeps this assessment to a short ground-level route, without climbing or swimming. "
    if quarry:
        text += f"{cat.name} picks up the scent of a {quarry}. "
    history_beginning(cat)[ASSESSMENT_HISTORY] = state
    state.pop("leader_permission", None)
    if passed:
        state["passed"] = True
        state["passed_moon"] = moon
        text += (
            f"{cat.name} catches the {quarry}. " if quarry
            else f"{cat.name} succeeds, showing the judgment and hunting skills expected of a warrior. "
        )
        text += f"{assessor.name} confirms they are ready for their warrior ceremony."
    else:
        state["retry_moon"] = moon + 1
        if weekly:
            state["retry_week_tick"] = tick + 4
            state["retry_moon"] = (tick + 7) // 4
        wait = "four more weeks" if weekly else "another moon"
        text += (
            f"{cat.name} {FAILURE_TEXT[outcome]} {assessor.name} explains what needs practice. "
            f"{cat.name} must wait at least {wait} before another assessment."
        )
    state["attempts"].append(
        {
            "moon": moon,
            "mentor": str(mentor.ID),
            "assessor": str(assessor.ID),
            "assessor_reason": reason,
            "passed": passed,
            "task": task,
            "outcome": outcome,
            "chance": chance,
            "text": text,
            "manual": manual,
        }
    )
    if weekly:
        state["attempts"][-1]["week_tick"] = tick
    attempts = []
    if quarry:
        attempts.append(dict(
            id="independent_hunt", prey=quarry, success=passed, food=True,
            witnesses=[cat.ID, assessor.ID],
        ))
        state["attempts"][-1]["exercise_attempts"] = attempts
        if passed:
            from wilder_worlds_core.clan_relations import groups

            home = groups(game.clan).get(str(cat.status.group_ID))
            pile = getattr(home, "freshkill_pile", None)
            if pile is not None:
                pile.add_freshkill(1)
                state["attempts"][-1]["prey"] = 1
    cat.experience += 6 if passed else 2
    actors = (cat, mentor) if assessor is mentor else (cat, assessor, mentor)
    if visible:
        game.cur_events_list.append(
            event_factory(text, ["ceremony"], [actor.ID for actor in actors])
        )
    for actor in actors:
        if actor.history.beginning is None:
            actor.history.beginning = {}
        actor.history.beginning.setdefault(
            "brook_warrior_assessment_records", []
        ).append(
            {
                "apprentice": str(cat.ID),
                "moon": moon,
                "passed": passed,
                "outcome": outcome,
                "assessor": str(assessor.ID),
                "assessor_reason": reason,
                "text": text,
            }
        )
    from .assessment_news import record as record_account
    from wilder_worlds_core.social_news import tick as news_tick

    when = news_tick(game)
    feedback = (
        f"{assessor.name} confirms that {cat.name} demonstrated the judgment and hunting skills needed for a warrior ceremony."
        if passed
        else f"{cat.name} {FAILURE_TEXT[outcome]} "
        + {
            "lost_trail": "Practise checking the wind and following the trail before choosing a pounce.",
            "startled_prey": "Practise a quiet approach and waiting until the prey is within reach.",
            "unsafe_approach": "Practise choosing cover before approaching prey.",
        }[outcome]
    )

    record_account(
        cat,
        assessor,
        [cat, assessor],
        dict(
            task=task,
            passed=passed,
            outcome=outcome,
            exercise_attempts=attempts,
            retry_week_tick=when if passed else state.get("retry_week_tick", when + 4),
        ),
        f"final-assessment|{cat.ID}|{when}|{len(state['attempts'])}",
        owner,
        game,
        feedback=feedback,
    )
    return passed, text

from integration.core_features.mentor_assessment import decorate as _ww_mentor_assessment_dialogue
wt_assess = _ww_mentor_assessment_dialogue(wt_assess)
