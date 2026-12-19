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
from .assessment_scenes import SCENES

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
    if rank(learner) != "apprentice":
        return "You’ve come a long way since then. What would you tell an apprentice trying it for the first time?"
    if account["training_check"]:
        goal = account["goal"].rstrip(".")
        if not goal:
            return "We’ll pick up where we left off when you’re ready."
        return f"Let’s work on {goal}. We’ve got time before your final assessment."
    if account["passed"]:
        return "I’ve put your name forward. The Clan leader will call you up when it’s time for your ceremony."

    remaining = max(0, account["retry_tick"] - social_news.tick(game))
    if remaining:
        wait = "another week" if remaining == 1 else f"another {remaining} weeks"
        if account["outcome"] == "recovery_review":
            return "Let’s give it another week at least. Speak to the medicine cats before you go out again."
        return f"Give it {wait} before you try again. Want to go over it together in the meantime?"
    from .assessments import readiness_reason

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.assessment-readiness"
    reason = (
        runtime.get(capability)(learner)
        if runtime is not None and capability in runtime.capabilities
        else readiness_reason(learner, game, owner)
    )
    if reason:
        return f"Let’s see what you still need before you can try again. [{reason}]"
    return "You can try again. We just need to find a time when you and the cat who’ll assess you are both free."


_LESSONS = {
    "withdrawn": (
        "We stopped early. I hope you know the work you did still counts.",
        "We stopped early. Does the part I finished still count?",
        "Of course it counts. I haven’t forgotten how far you got.",
    ),
    "recovery_review": (
        "I’m glad we stopped when we did. How are you feeling now?",
        "Did I ruin my chances by asking to stop?",
        "Of course you didn’t. I’d much rather you told me when it hurt.",
    ),
    "deferred": (
        "It was bitterly cold out there. You deserve another chance.",
        "What if I come back empty-pawed again?",
        "Then we’ll find out where the mice have been hiding together.",
    ),
    "boundary_breach": (
        "What do you think would’ve happened if a patrol had found you across the border?",
        "Are you still angry with me for crossing the border?",
        "I need to know you’ll turn back next time. Can you promise me that?",
    ),
    "safety": (
        "You gave me a fright out there. I’d like to go over it with you.",
        "Was that why you stopped me? You thought I’d get hurt?",
        "I did. I’d rather turn round a dozen times than see you hurt once.",
    ),
    "coordination": (
        "How was your partner supposed to know what you were about to do?",
        "I thought we both knew the plan. Where did we get muddled?",
        "Try agreeing on a tail signal. It took me ages to get that right.",
    ),
    "observation": (
        "Let’s take another look. Where were you standing when you last checked?",
        "What did I miss? I keep going over it in my head.",
        "We’ll walk it again together. You take one side and I’ll take the other.",
    ),
    "control": (
        "You need to be able to stop a blow as quickly as you can strike one.",
        "Can you show me how to pull back in time?",
        "Of course. We’ll go slowly until you’ve got the feel of it.",
    ),
    "combat_accuracy": (
        "The hunt went well. Want to try that counter again?",
        "I can manage the hunt. How do I time that counter?",
        "Watch my paws this time. I’ll show you where the opening is.",
    ),
    "hunting_accuracy": (
        "I want to see two catches on the same outing. What’s giving you trouble?",
        "Two catches in one hunt sounds so easy when you say it.",
        "I know it’s hard. Let’s take it one stalk at a time.",
    ),
    "judgment": (
        "Tell me what you were thinking out there. Is there anything you’d do differently?",
        "I keep wondering what I should’ve done instead.",
        "So did I after my first try. Talking it through helped.",
    ),
}


def debrief(account, pupil_view):
    """The two cats who took part can talk about the exercise in private."""
    pair = _LESSONS.get(account["outcome"])
    if account["outcome"] == "coordination" and account.get("task") == SCENES["follow_practice_trail"]["title"]:
        pair = (
            "I waited for your signal. What happened?",
            "I got so caught up in the trail. Were you waiting for my signal?",
            "I was. Next time, give the signal as soon as you’re sure.",
        )
    if account["training_check"] and account["outcome"] == "judgment":
        pair = (
            "Let’s talk about the moment the shrew went still. What did you do then?",
            "I thought I could get a little closer. Should I have waited?",
            "Yes. I know how hard it is to hold still when you’re that close.",
        )
    if pair is None and account["training_check"]:
        pair = (
            "You made the catch! What do you think went well?",
            "I made the catch! Is there anything you’d change?",
            "You did well. We’ll try it again and see what comes naturally.",
        ) if account["passed"] else (
            "You look like you’re still stalking that prey in your head.",
            "Can we try that stalk again? I keep thinking about the last step.",
            "Of course. Take the lead this time. I’ll follow in your pawsteps.",
        )
    if pair is None and account["passed"]:
        pair = (
            "You passed! I’ve put your name forward for your warrior ceremony.",
            "You really think I’m ready for my warrior name?",
            "I do. I’ve already put your name forward.",
        )
    if pair is None:
        pair = (
            "I’d like you to try again. Which part felt hardest?",
            "Where did I go wrong? I thought I was ready.",
            "One rough day doesn’t decide what kind of warrior you’ll be.",
        )
    return (pair[0] if pupil_view else pair[1]), pair[2]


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
            block={META: {}, "intro": ["Can we talk about that another time?"]},
            actors=[],
        )
    account = row["account"]
    learner = owner.all_cats[account["learner"]]
    assessor = owner.all_cats[account["assessor"]]
    pupil_view = player is learner
    exercise = "practice hunt" if account["training_check"] else "final assessment"
    status, support = debrief(account, pupil_view)
    subject = "your" if pupil_view else "my"
    opening = f"About {subject} {exercise}… {status}"
    feedback = account["feedback"]
    prefix = f'{assessor.name} tells {learner.name}, “'
    if feedback.startswith(prefix) and feedback.endswith("”"):
        feedback = feedback[len(prefix):-1]
        if not pupil_view:
            feedback = f"“{feedback}” you tell {learner.name}."
    else:
        feedback = f"[{feedback}]"
    next_text = next_step(account, learner, owner, game)
    if not pupil_view:
        speech, _, note = next_text.partition(" [")
        next_text = f"“{speech}” you tell {learner.name}."
        if note:
            next_text += " [" + note
        support = f"“{support}” you tell {learner.name}."
    elif account["outcome"] in ("withdrawn", "recovery_review"):
        support = "We’ll pick it up again when you’re ready."
    elif account["passed"] and not account["training_check"]:
        support = "When the Clan calls out your new name, listen for my voice."
    else:
        support = "You can always ask me to slow down and show you again."
    if rank(learner) != "apprentice":
        opening = (
            f"Remember your {exercise}? It seems like only yesterday."
            if pupil_view else f"Do you remember my {exercise} back when I was an apprentice?"
        )
        feedback = f"[{account['feedback']}]"
        support = "I’m glad we had that time together." if pupil_view else "“I remember it well,” you say."
    block = {
        META: dict(lesson=deepcopy(offered), lesson_completed=False),
        "intro": [opening],
        "intro_choices": {
            "feedback": social_news_ui.choice(
                "What stood out to you?"
                if pupil_view
                else "Go over the exercise together.",
                "feedback",
            ),
            "next": social_news_ui.choice(
                "What comes next?"
                if pupil_view
                else "Talk about what comes next.",
                "next",
            ),
            "support": social_news_ui.choice(
                "Thanks for taking the time."
                if pupil_view
                else "Reassure them.",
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
    from . import practice_requests

    register_optional_callbacks(
        game,
        {
            "native.social.practice.offer": lambda speaker, player: practice_requests.offer(
                speaker, player, owner, game
            ),
            "native.social.practice.open": lambda speaker, player, ticket: practice_requests.open_topic(
                speaker, player, owner, game, ticket
            ),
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
    if block[META].get("lesson", {}).get("mode") == "practice":
        from .practice_requests import act as reply

        return reply(speaker, player, owner, game, destination, block)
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
