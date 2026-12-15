from copy import deepcopy
import random

from wilder_worlds_core import social_news as news, social_news_ui as talk
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning, rank
from . import activities
from .assessments import (
    ASSESSMENT_HISTORY,
    experience_target,
    qualified_mentor,
    readiness_reason,
)

KEY = "ww_mentor_conferences"
REPLIES = ("hunt", "technique", "continue", "thanks")


def read(cat):
    beginning = news.history(cat)
    if beginning is None:
        raise ValueError("The training discussion history needs review.")
    value = beginning.get(KEY, dict(schema=1, talks=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("talks"), list)
    ):
        raise ValueError("The training discussion history needs review.")
    for row in value["talks"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("source"), dict)
            or not isinstance(row.get("id"), str)
            or row.get("seal") != news.seal(row["source"])
            or row["id"] != identity(row["source"])
            or row.get("heard") not in ("readiness", "goal", "both")
            or row.get("reply") not in (None, *REPLIES)
            or row.get("accepted") not in (None, True, False)
            or row.get("reply") is None
            and row.get("accepted") is not None
            or not isinstance(row.get("text"), str)
        ):
            raise ValueError(
                "A training discussion needs review. Its original record has been preserved."
            )
    return value


def identity(source):
    if (
        not isinstance(source, dict)
        or type(source.get("tick")) is not int
        or source["tick"] < 0
        or any(
            not isinstance(source.get(key), str) or not source[key]
            for key in ("mentor", "learner", "world", "group")
        )
        or source["mentor"] == source["learner"]
    ):
        raise ValueError("The training discussion source needs review.")
    return str(source["tick"]) + "|" + source["mentor"] + "|" + source["learner"]


def pair(speaker, player, owner, game):
    from wilder_worlds_core.recovery_moments import present, contagious

    if player is not game.clan.your_cat or speaker is player:
        return None
    group = current_group(player, game.clan)
    if group is None or current_group(speaker, game.clan) != group:
        return None
    if any(
        not present(cat, owner, game)
        or cat.not_working()
        or contagious(cat)
        or cat.status.is_shunned(group)
        for cat in (speaker, player)
    ):
        return None
    for pupil, teacher in ((player, speaker), (speaker, player)):
        if (
            rank(pupil) == "apprentice"
            and pupil.moons >= 6
            and str(pupil.mentor) == teacher.ID
            and qualified_mentor(teacher, pupil)
        ):
            return pupil, teacher, group
    return None


def snapshot(speaker, player, owner, game):
    people = pair(speaker, player, owner, game)
    if people is None:
        return None
    pupil, teacher, group = people
    state = (pupil.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    if not isinstance(state, dict):
        raise ValueError("The saved assessment record needs review.")
    options = {}
    runtime = game._wilder_worlds_runtime
    capability = "the-warriors-path.assessment-readiness"
    reason = (
        runtime.get(capability)(pupil)
        if capability in runtime.capabilities
        else readiness_reason(pupil, game, owner)
    )

    if "the-warriors-path.assessment-options" in runtime.capabilities:
        options = runtime.get("the-warriors-path.assessment-options")()
    goal = state.get("progress_goal", {})
    if not isinstance(goal, dict):
        raise ValueError("The recorded practice goal needs review.")
    if goal and goal.get("assessor", goal.get("mentor")) != teacher.ID:
        from .assessment_reports import known_goal

        goal = known_goal(teacher, pupil, game) or {}
    current = activities.current(game)
    plans = [
        deepcopy(row)
        for row in (current or {}).get("plans", ())
        if row["group"] == group
        and row["status"] == "planned"
        and not row.get("private")
        and {teacher.ID, pupil.ID} <= set(row["participants"])
        and row.get("mentors", {}).get(pupil.ID) == teacher.ID
    ]
    source = dict(
        world=str(game.clan.name),
        group=group,
        tick=activities.tick(game),
        learner=pupil.ID,
        mentor=teacher.ID,
        names={pupil.ID: str(pupil.name), teacher.ID: str(teacher.name)},
        age=pupil.moons,
        experience=pupil.experience,
        experience_goal=experience_target(pupil, teacher),
        experience_cap=getattr(pupil, "experience_levels_range", {}).get(
            "master", (0, 321)
        )[1],
        fixed_age=bool(options.get("fixed_age")),
        minimum_age=12
        if options.get("fixed_age")
        else max(10, options.get("minimum_age", 10)),
        readiness=reason,
        passed=bool(state.get("passed")),
        goal=deepcopy(goal),
        plans=plans,
        mentor_trait=str(teacher.personality.trait),
        trust=getattr(teacher.relationships.get(pupil.ID), "trust", 0),
    )
    return source


def ticket(source, speaker, player, game):
    return dict(
        mode="readiness",
        record=identity(source),
        speaker=speaker.ID,
        listener=player.ID,
        label="How is my training going?"
        if player.ID == source["learner"]
        else "Let’s discuss your training.",
        signature=news.seal(
            dict(
                world=id(game.clan),
                source=source,
                speaker=speaker.ID,
                listener=player.ID,
            )
        ),
    )


def offer(speaker, player, owner, game):
    try:
        source = snapshot(speaker, player, owner, game)
        if source is None:
            return None
        if any(
            row["id"] == identity(source)
            for cat in (speaker, player)
            for row in read(cat)["talks"]
        ):
            return None
        return ticket(source, speaker, player, game)
    except (ValueError, TypeError, KeyError):
        return None


def resolve(speaker, player, owner, game, offered):
    try:
        source = snapshot(speaker, player, owner, game)
        return (
            source
            if source is not None and ticket(source, speaker, player, game) == offered
            else None
        )
    except (ValueError, TypeError, KeyError):
        return None


def readiness(source):
    name = source["names"][source["learner"]]
    if source["passed"]:
        return (
            name
            + " has passed the final assessment. The warrior ceremony is a separate step."
        )
    if source["age"] < source["minimum_age"]:
        return (
            name
            + " is "
            + str(source["age"])
            + " moons old. The selected graduation rules allow the final assessment from "
            + str(source["minimum_age"])
            + " moons."
        )
    if not source["fixed_age"] and source["experience"] < source["experience_goal"]:
        return (
            name
            + " needs more training experience before the final assessment can be arranged."
        )
    if not source["readiness"]:
        return (
            name
            + " meets the current assessment requirements. A fit authorized assessor and a suitable shared time are still needed."
        )
    return "The current guidance for " + name + " is: “" + source["readiness"] + "”"


def next_goal(source):
    name = source["names"][source["learner"]]
    teacher = source["names"][source["mentor"]]
    if source["passed"]:
        return (
            name
            + " has already demonstrated readiness in the final assessment. Keep practising while waiting for the ceremony."
        )
    description = source["goal"].get("description")
    text = (
        "The recorded next practice goal is " + description + ". "
        if isinstance(description, str) and description
        else "There is no specific progress-check goal recorded between "
        + teacher
        + " and "
        + name
        + " yet. "
    )
    if source["plans"]:
        row = sorted(
            source["plans"],
            key=lambda row: (
                ("dawn", "daytime", "dusk", "night").index(row["period"]),
                row["id"],
            ),
        )[0]
        text += (
            "Your posted shared assignment is "
            + row["focus"].lower()
            + " "
            + {
                "dawn": "at dawn",
                "daytime": "during the day",
                "dusk": "at dusk",
                "night": "at night",
            }[row["period"]]
            + ". "
        )
        where = (row.get("destination") or {}).get("name")
        if where:
            text += "The assigned destination is " + where + ". "
    else:
        text += (
            "There is no unstarted shared assignment posted for this pair right now. "
        )
    return (
        text
        + "You can discuss a focus for the coming moon’s plans; this does not replace an existing assignment or reserve another time slot."
    )


def open_topic(speaker, player, owner, game, offered):
    source = resolve(speaker, player, owner, game, offered)
    if source is None:
        return dict(
            block={
                talk.META: {},
                "intro": [
                    "We need to review the current training situation before discussing that."
                ],
            },
            actors=[],
        )
    learner_view = player.ID == source["learner"]
    intro = (
        "What would you like to go through about your training?"
        if learner_view
        else "Could we talk about how my training is going?"
    )
    experience = (
        "Training experience: "
        + str(source["experience"])
        + " / "
        + str(source["experience_goal"])
        + " toward this mentor’s assessment target. The overall experience cap is "
        + str(source["experience_cap"])
        + "."
    )
    if source["fixed_age"]:
        experience += " The selected age-based graduation setting does not require this experience target."
    status = "[" + readiness(source) + " " + experience + "]"
    follow = {
        "goal": talk.choice(
            "What should I work on next?"
            if learner_view
            else "Discuss the next practice goal.",
            "goal",
        ),
        "thanks": talk.choice(
            "Thank you for explaining." if learner_view else "Offer encouragement.",
            "thanks",
        ),
    }
    block = {
        talk.META: dict(
            lesson=deepcopy(offered), conference=True, conference_finished=False
        ),
        "intro": [intro],
        "intro_choices": {
            "readiness": talk.choice(
                "Am I ready for my final assessment?"
                if learner_view
                else "Review assessment readiness.",
                "readiness",
            ),
            "goal": talk.choice(
                "What should I work on next?"
                if learner_view
                else "Discuss the next practice goal.",
                "goal",
            ),
            "later": talk.choice("We can talk later.", "later"),
        },
        "readiness": [status],
        "readiness_choices": follow,
        "goal": ["[" + next_goal(source) + "]"],
        "goal_choices": {
            "hunt": talk.choice(
                "Could we focus on hunting?"
                if learner_view
                else "Give hunting more attention in future plans.",
                "hunt",
            ),
            "technique": talk.choice(
                "Could we practise more at the hollow?"
                if learner_view
                else "Give hollow practice more attention in future plans.",
                "technique",
            ),
            "continue": talk.choice(
                "I will keep working on our current plans."
                if learner_view
                else "Keep the existing training balance.",
                "continue",
            ),
        },
        "thanks": ["Thank you for talking it through."],
        "continue": ["We will keep working through the planned duties."],
        "hunt": ["[Discussing the request.]"],
        "technique": ["[Discussing the request.]"],
        "later": ["We can talk another time."],
    }
    if source["passed"]:
        block["goal_choices"] = {
            "thanks": talk.choice(
                "Thank you for helping me get this far."
                if learner_view
                else "Encourage continued practice.",
                "thanks",
            )
        }
    ids = list(
        dict.fromkeys(
            [
                source["learner"],
                source["mentor"],
                *(i for row in source["plans"] for i in row["participants"]),
            ]
        )
    )
    return dict(block=block, actors=ids)


def acceptance(source, request, player, rng):
    if player.ID == source["mentor"]:
        return True
    trait = source["mentor_trait"]
    chance = 0.72
    if trait in ("patient", "thoughtful", "kind", "compassionate"):
        chance += 0.12
    if trait in ("strict", "disciplined", "stubborn"):
        chance -= 0.12
    chance += 0.1 if source["trust"] >= 40 else -0.2 if source["trust"] <= -20 else 0
    goal = source["goal"].get("goal")
    if goal in ("quiet_stalk", "independent_hunt"):
        chance += 0.15 if request == "hunt" else -0.2
    return rng.random() < max(0.25, min(0.95, chance))


def act(speaker, player, owner, game, destination, block):
    meta = block[talk.META]
    if (
        not meta.get("conference")
        or meta.get("conference_finished")
        or destination == "later"
    ):
        return
    if destination not in ("readiness", "goal", *REPLIES):
        return
    source = resolve(speaker, player, owner, game, meta["lesson"])
    if source is None:
        block[destination] = [
            "Our training situation has changed. Let’s review it another time."
        ]
        block.pop(destination + "_choices", None)
        meta["conference_finished"] = True
        return
    from wilder_worlds_core.leadership_journey import savepoint, change
    from wilder_worlds_core.life_events import brook_record_life

    with savepoint(owner, game, random):
        previous = [
            next(
                (row for row in read(cat)["talks"] if row["id"] == identity(source)),
                None,
            )
            for cat in (speaker, player)
        ]
        if any(row is not None and row["reply"] is not None for row in previous):
            return
        if (previous[0] is None) != (previous[1] is None) or previous[0] != previous[1]:
            raise ValueError(
                "The two training discussion records do not agree. Their original data has been preserved."
            )
        row = (
            deepcopy(previous[0])
            if previous[0] is not None
            else dict(
                id=identity(source),
                source=deepcopy(source),
                seal=news.seal(source),
                heard="goal" if destination == "goal" else "readiness",
                reply=None,
                accepted=None,
                text="",
            )
        )
        if row["source"] != source:
            raise ValueError(
                "The training discussion has changed. Review the new situation."
            )
        if destination in ("readiness", "goal"):
            if row["heard"] != destination:
                row["heard"] = "both"
        else:
            row["reply"] = destination
            if destination in ("hunt", "technique"):
                accepted = acceptance(source, destination, player, random)
                row["accepted"] = accepted
                focus = (
                    "hunting"
                    if destination == "hunt"
                    else "practice at the training hollow"
                )
                if accepted:
                    row["text"] = (
                        "I will be ready for that practice. [You agree to give "
                        + focus
                        + " more attention in the coming moon’s plans. Posted duties still stand.]"
                        if player.ID == source["mentor"]
                        else "We can give "
                        + focus
                        + " more attention in the coming moon’s plans. Our posted duties still stand."
                    )
                else:
                    description = source["goal"].get("description")
                    row["text"] = (
                        "For now, I want us to keep working on "
                        + description
                        + ". Our posted duties still stand."
                        if isinstance(description, str) and description
                        else "For now, I want to keep a mix of hunting, border work and lessons. Our posted duties still stand."
                    )
            else:
                row["text"] = block[destination][0]
            for first, second in ((speaker, player), (player, speaker)):
                change(
                    first,
                    second,
                    (("trust", 1), ("respect", 1)),
                    "You discussed actual training needs and future practice.",
                )
            heard = (
                readiness(source)
                if row["heard"] in ("readiness", "both")
                else "They discuss their actual practice goals and posted assignments."
            )
            text = (
                source["names"][source["mentor"]]
                + " and "
                + source["names"][source["learner"]]
                + " discuss training. "
                + heard
                + " "
                + row["text"]
            )
            brook_record_life(
                [speaker, player],
                int(game.clan.age),
                str(game.clan.name),
                "Training discussion",
                text,
                dict(
                    private=True,
                    ww_tick=source["tick"],
                    response=destination,
                    accepted=row["accepted"],
                ),
                key="mentor-conference|" + row["id"],
                recipients=[speaker.ID, player.ID],
            )
        for cat in (speaker, player):
            value = deepcopy(read(cat))
            value["talks"] = [
                item for item in value["talks"] if item["id"] != row["id"]
            ] + [deepcopy(row)]
            history_beginning(cat)[KEY] = value
    if destination in REPLIES:
        block[destination] = [row["text"]]
        meta["conference_finished"] = True


def planning_weights(mentor, pupils, game):

    result = []
    now = activities.tick(game)
    for pupil in pupils:
        if rank(pupil) != "apprentice" or str(pupil.mentor) != mentor.ID:
            continue
        rows = [
            row
            for row in read(pupil)["talks"]
            if row["accepted"] is True
            and row["reply"] in ("hunt", "technique")
            and row["source"]["mentor"] == mentor.ID
            and row["source"]["learner"] == pupil.ID
            and row["source"]["world"] == str(game.clan.name)
            and row["source"]["group"] == current_group(pupil, game.clan)
            and 0 < now - row["source"]["tick"] <= 4
        ]
        if rows:
            row = max(rows, key=lambda item: item["source"]["tick"])
            result.extend(["hunting" if row["reply"] == "hunt" else "training"] * 4)
    return result
