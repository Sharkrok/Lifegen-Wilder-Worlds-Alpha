from copy import deepcopy
import random

from wilder_worlds_core import social_news, social_news_ui
from wilder_worlds_core.services import (
    history_beginning,
    register_optional_callbacks,
    optional_callback,
    rank,
)
from . import assessment_news

KEY = "ww_assessment_discussions"
META = social_news_ui.META


def read(cat):
    beginning = social_news.history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, talks=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("talks"), list)
        or any(
            not isinstance(row, dict)
            or not isinstance(row.get("record"), str)
            or not isinstance(row.get("listener"), str)
            or not isinstance(row.get("speaker"), str)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or row.get("choice") not in ("feedback", "next", "support")
            for row in value["talks"]
        )
    ):
        return None
    return value


def ticket(speaker, player, owner, game, row):
    from .activity_conversation import available

    if (
        not available(speaker, player, owner, game)
        or read(speaker) is None
        or read(player) is None
        or {speaker.ID, player.ID}
        != {row["account"]["learner"], row["account"]["assessor"]}
    ):
        return None
    if any(
        item["record"] == row["id"]
        and {item["speaker"], item["listener"]} == {speaker.ID, player.ID}
        for item in read(player)["talks"]
    ):
        return None
    source = dict(
        world=id(game.clan),
        tick=social_news.tick(game),
        speaker=speaker.ID,
        listener=player.ID,
        account=row,
    )
    return dict(
        record=row["id"],
        tick=source["tick"],
        speaker=speaker.ID,
        listener=player.ID,
        label="About our progress check..."
        if row["account"]["training_check"]
        else "About our assessment...",
        signature=social_news.seal(source),
    )


def offer(speaker, player, owner, game):
    from .assessment_loyalty import offer as greeting_offer

    greeting = greeting_offer(speaker, player, owner, game)
    if greeting is not None:
        return greeting
    from .assessment_setbacks import offer as setback_offer

    setback = setback_offer(speaker, player, owner, game)
    if setback is not None:
        return setback
    for row in sorted(
        assessment_news.recent(speaker, owner, game),
        key=lambda row: (-row["origin"]["tick"], row["id"]),
    ):
        if {speaker.ID, player.ID} == {
            row["account"]["learner"],
            row["account"]["assessor"],
        }:
            value = ticket(speaker, player, owner, game, row)
            if value is not None:
                return value
            break
    from .assessment_reports import offer as report_offer

    report = report_offer(speaker, player, owner, game)
    if report is not None:
        return report
    from .mentor_feedback import offer as work_offer

    work = work_offer(speaker, player, owner, game)
    if work is not None:
        return work
    from .mentor_conference import offer as conference_offer

    return conference_offer(speaker, player, owner, game)


def resolve(speaker, player, owner, game, offered):
    if not isinstance(offered, dict):
        return None
    return next(
        (
            row
            for row in assessment_news.recent(speaker, owner, game)
            if row["id"] == offered.get("record")
            and ticket(speaker, player, owner, game, row) == offered
        ),
        None,
    )


def next_step(account, learner, owner, game):
    assessor = account["names"][account["assessor"]]
    if rank(learner) != "apprentice":
        return "That check belongs to your apprenticeship. You can keep practising the technique in your current role."
    if account["training_check"]:
        goal = account["goal"] or "repeating the technique with fewer reminders"
        return (
            "The next goal recorded after this check was "
            + goal
            + ". It was a practice check; your final assessment is separate."
        )
    if account["passed"]:
        return (
            assessor
            + " recommended your warrior ceremony. Passing the assessment does not itself change your name or rank; the ceremony follows when the graduation requirements are met."
        )
    remaining = max(0, account["retry_tick"] - social_news.tick(game))
    wait = (
        "There "
        + ("is " if remaining == 1 else "are ")
        + str(remaining)
        + " more "
        + ("week" if remaining == 1 else "weeks")
        + " before the recorded retry date. "
        if remaining
        else "The recorded waiting period is over. "
    )
    from .assessments import readiness_reason

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.assessment-readiness"
    reason = (
        runtime.get(capability)(learner)
        if runtime is not None and capability in runtime.capabilities
        else readiness_reason(learner, game, owner)
    )
    return wait + (
        reason
        or "You can arrange another assessment when you and an authorized assessor are available."
    )


def open_topic(speaker, player, owner, game, offered):
    if isinstance(offered, dict) and offered.get("mode") == "hunting_setback":
        from .assessment_setbacks import open_topic as setback_topic

        return setback_topic(speaker, player, owner, game, offered)
    if isinstance(offered, dict) and offered.get("mode") == "training_greeting":
        from .assessment_loyalty import open_topic as greeting_topic

        return greeting_topic(speaker, player, owner, game, offered)
    if isinstance(offered, dict) and offered.get("mode") == "after_duties":
        from .mentor_feedback import open_topic as work_topic

        return work_topic(speaker, player, owner, game, offered)
    if isinstance(offered, dict) and offered.get("mode") == "readiness":
        from .mentor_conference import open_topic as conference_topic

        return conference_topic(speaker, player, owner, game, offered)
    if isinstance(offered, dict) and offered.get("mode") in (
        "report",
        "receive_report",
    ):
        from .assessment_reports import open_topic as report_topic

        return report_topic(speaker, player, owner, game, offered)
    row = resolve(speaker, player, owner, game, offered)
    if row is None:
        return dict(
            block={META: {}, "intro": ["We cannot revisit that assessment right now."]},
            actors=[],
        )
    account = row["account"]
    learner = owner.all_cats[account["learner"]]
    assessor = owner.all_cats[account["assessor"]]
    pupil_view = player is learner
    exercise = "progress check" if account["training_check"] else "final assessment"
    status = (
        "The check ended early, and the practice already completed was kept."
        if account["outcome"] == "withdrawn"
        else "We postponed the remaining exercise and kept the completed practice. This was not a failed technique."
        if account["outcome"] == "recovery_review"
        else "We recorded a next practice goal; this was not a final assessment."
        if account["training_check"]
        else "You earned a recommendation for your warrior ceremony."
        if account["passed"] and pupil_view
        else "I earned your recommendation for my warrior ceremony."
        if account["passed"]
        else "There is more to demonstrate before a warrior ceremony can be recommended."
    )
    opening = (
        "We can talk through your " + exercise + ": " + account["task"] + ". "
        if pupil_view
        else "Could we talk through the "
        + exercise
        + " you gave me: "
        + account["task"]
        + "? "
    ) + status

    feedback = (
        "Here is what we recorded after the exercise: “" + account["feedback"] + "”"
        if pupil_view
        else "You and "
        + str(learner.name)
        + " revisit the recorded feedback: “"
        + account["feedback"]
        + "”"
    )
    support = (
        "You do not need to get everything right on the first attempt. The useful thing is to practise what the check actually showed."
        if not account["passed"] or account["training_check"]
        else "You demonstrated the work I needed to see. Keep asking for help when a task is unfamiliar."
    )
    if not pupil_view:
        support = (
            str(learner.name)
            + " listens as you separate what went well from what still needs practice. You agree that a check is useful when it gives a clear next step."
        )
    next_text = next_step(account, learner, owner, game)
    if not pupil_view:
        next_text = (
            "You discuss the next step for "
            + str(learner.name)
            + ": “"
            + next_text
            + "”"
        )
    block = {
        META: dict(lesson=deepcopy(offered), lesson_completed=False),
        "intro": [opening],
        "intro_choices": {
            "feedback": social_news_ui.choice(
                "What did the check show?"
                if pupil_view
                else "Go through the feedback together.",
                "feedback",
            ),
            "next": social_news_ui.choice(
                "What should I work on next?"
                if pupil_view
                else "Discuss the next step.",
                "next",
            ),
            "support": social_news_ui.choice(
                "Thank you for helping me learn."
                if pupil_view
                else "Offer encouragement.",
                "support",
            ),
        },
        "feedback": [feedback],
        "next": [next_text],
        "support": [support],
        "feedback_scene_effects": social_news_ui.effects("trust", "respect"),
        "next_scene_effects": social_news_ui.effects("trust", "respect"),
        "support_scene_effects": social_news_ui.effects("like", "comfort"),
    }
    from .assessment_checkin import attach as attach_checkin

    references = attach_checkin(block, row, speaker, player, owner, game)
    return dict(
        block=block, actors=list(dict.fromkeys([learner.ID, assessor.ID, *references]))
    )


def apply(dialogue, scene, block, cast, native_effects, owner, game):
    meta = block[META]
    if meta.get("lesson", {}).get("mode") == "hunting_setback":
        from .assessment_setbacks import apply as setback_apply

        return setback_apply(dialogue, scene, block, owner, game)
    if meta.get("lesson", {}).get("mode") == "training_greeting":
        from .assessment_loyalty import apply as greeting_apply

        return greeting_apply(dialogue, scene, block, owner, game)
    if "grief_checkin" in meta and scene.startswith("grief_"):
        from .assessment_checkin import apply as apply_checkin

        return apply_checkin(dialogue, scene, block, owner, game)
    if meta.get("conference"):
        return
    if meta.get("lesson", {}).get("mode") in ("report", "receive_report"):
        from .assessment_reports import apply as apply_report

        return apply_report(dialogue, scene, block, cast, native_effects, owner, game)
    if scene not in ("feedback", "next", "support") or meta.get("lesson_completed"):
        return
    speaker, player = dialogue.cat, dialogue.you
    row = resolve(speaker, player, owner, game, meta.get("lesson"))
    if row is None:
        return
    from wilder_worlds_core.leadership_journey import savepoint
    from wilder_worlds_core.life_events import brook_record_life

    with savepoint(owner, game, random):
        native_effects(dialogue, scene, block, cast)
        receipt = dict(
            record=row["id"],
            tick=social_news.tick(game),
            speaker=speaker.ID,
            listener=player.ID,
            choice=scene,
        )
        for cat in (speaker, player):
            value = deepcopy(read(cat))
            value["talks"].append(deepcopy(receipt))
            history_beginning(cat)[KEY] = value
        text = (
            str(player.name)
            + " and "
            + str(speaker.name)
            + " revisit their "
            + row["account"]["task"]
            + ". "
            + block[scene][0]
        )
        brook_record_life(
            [speaker, player],
            int(game.clan.age),
            str(game.clan.name),
            "Assessment follow-up",
            text,
            dict(
                private=True,
                ww_tick=receipt["tick"],
                assessment=row["id"],
                response=scene,
            ),
            key="assessment-follow-up|" + row["id"] + "|" + player.ID,
            recipients=[speaker.ID, player.ID],
        )
    meta["lesson_completed"] = True
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def register(game, owner):
    if optional_callback(game, "native.social.lesson.offer") is not None:
        return
    register_optional_callbacks(
        game,
        {
            "native.social.lesson.offer": lambda speaker, player: offer(
                speaker, player, owner, game
            ),
            "native.social.lesson.open": lambda speaker, player, offered: open_topic(
                speaker, player, owner, game, offered
            ),
            "native.social.lesson.apply": lambda dialogue, scene, block, cast, effects: (
                apply(dialogue, scene, block, cast, effects, owner, game)
            ),
            "native.social.lesson.act": lambda speaker, player, destination, block: (
                conference_act(speaker, player, owner, game, destination, block)
            ),
            "native.social.lesson.scene-act": lambda dialogue, destination, block: (
                checkin_act(dialogue, destination, block, owner, game)
            ),
        },
    )


def conference_act(speaker, player, owner, game, destination, block):
    if block[META].get("work_feedback"):
        from .mentor_feedback import act as work_act

        return work_act(speaker, player, owner, game, destination, block)
    from .mentor_conference import act

    return act(speaker, player, owner, game, destination, block)


def checkin_act(dialogue, destination, block, owner, game):
    if block[META].get("lesson", {}).get("mode") == "hunting_setback":
        from .assessment_setbacks import apply as setback_apply

        return setback_apply(dialogue, destination, block, owner, game)
    if block[META].get("lesson_action"):
        from .assessment_checkin import apply as apply_checkin

        return apply_checkin(dialogue, destination, block, owner, game)
