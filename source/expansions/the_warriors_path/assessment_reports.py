from copy import deepcopy
import random

from wilder_worlds_core import social_news as news, social_news_ui as ui
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.services import history_beginning, rank
from . import assessment_news, activities

KEY = "ww_assessment_reports"


def read(cat):
    beginning = news.history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, reports=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("reports"), list)
    ):
        return None
    return value


def valid(row):
    if not isinstance(row, dict) or not isinstance(row.get("source"), dict):
        return False
    source = row["source"]
    if not assessment_news.valid(source.get("account")):
        return False
    origin = source["account"]["origin"]
    return (
        set(source)
        == {
            "world",
            "group",
            "reporter",
            "recipient",
            "recipient_role",
            "tick",
            "detail",
            "account",
        }
        and assessment_news.valid(source["account"])
        and source.get("world") == origin.get("world")
        and source.get("group") == origin.get("group")
        and type(source.get("tick")) is int
        and source["tick"] >= origin["tick"]
        and source.get("detail") in ("summary", "training")
        and source.get("recipient_role")
        in (
            "leader",
            "deputy",
            "assigned_mentor",
            "current_mentor",
            "temporary_supervisor",
        )
        and isinstance(source.get("reporter"), str)
        and isinstance(source.get("recipient"), str)
        and source["reporter"]
        in (
            source["account"]["account"]["learner"],
            source["account"]["account"]["assessor"],
        )
        and source["recipient"] not in source["account"]["account"]["participants"]
        and row.get("id") == news.seal(source)
    )


def present(cat, owner, game):
    if (
        cat is None
        or owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or cat.faded
        or not cat.in_camp
        or current_group(cat, game.clan) is None
        or cat.status.is_lost(cat.status.group_ID)
        or cat.status.is_exiled(cat.status.group_ID)
    ):
        return False
    from .activity_conversation import physical_presence

    return physical_presence(owner, game)(cat)


def recipient_role(recipient, row, owner, game):
    group = row["origin"]["group"]
    account = row["account"]
    if (
        current_group(recipient, game.clan) != group
        or recipient.ID in account["participants"]
    ):
        return None
    for role in ("leader", "deputy"):
        if (
            official(owner, game.clan, group, role) is recipient
            and rank(recipient) == role
        ):
            return role
    if recipient.ID == account.get("mentor"):
        return "assigned_mentor"
    pupil = owner.all_cats.get(account["learner"])
    if (
        pupil is not None
        and rank(pupil) == "apprentice"
        and pupil.mentor == recipient.ID
        and rank(recipient) in ("warrior", "deputy", "leader")
    ):
        return "current_mentor"
    if pupil is not None:
        from .mentor_cover import live_for

        current = activities.current(game)
        for plan in (current or {}).get("plans", []):
            cover = plan.get("mentor_cover", {}).get(pupil.ID)
            if (
                cover
                and cover["supervisor"] == recipient.ID
                and plan["status"] in ("planned", "active")
                and live_for(plan, pupil, owner, game)
            ):
                return "temporary_supervisor"
    return None


def delivery_level(reporter, recipient, row):
    level = 0
    for cat in (reporter, recipient):
        book = read(cat)
        if book is None or any(not valid(old) for old in book["reports"]):
            return 2
        for old in book["reports"]:
            source = old["source"]
            if (
                source["reporter"] in (reporter.ID, row["account"]["assessor"])
                and source["recipient"] == recipient.ID
                and source["account"]["id"] == row["id"]
            ):
                level = max(level, 2 if source["detail"] == "training" else 1)
    return level


def can_report(reporter, recipient, row, owner, game):
    if not assessment_news.valid(row):
        return False
    return (
        reporter is not recipient
        and reporter.ID in (row["account"]["learner"], row["account"]["assessor"])
        and row in assessment_news.recent(reporter, owner, game)
        and row["origin"]["world"] == str(game.clan.name)
        and 0 <= news.tick(game) - row["origin"]["tick"] <= news.MAX_NEWS_AGE
        and current_group(reporter, game.clan) == row["origin"]["group"]
        and present(reporter, owner, game)
        and present(recipient, owner, game)
        and recipient_role(recipient, row, owner, game) is not None
        and delivery_level(reporter, recipient, row) < 2
    )


def ticket(speaker, player, row, owner, game):
    if player is not game.clan.your_cat:
        return None
    if can_report(player, speaker, row, owner, game):
        reporter, recipient, mode = player, speaker, "report"
    elif can_report(speaker, player, row, owner, game):
        reporter, recipient, mode = speaker, player, "receive_report"
    else:
        return None
    known = delivery_level(reporter, recipient, row) > 0
    source = dict(
        world=id(game.clan),
        tick=news.tick(game),
        reporter=reporter.ID,
        recipient=recipient.ID,
        role=recipient_role(recipient, row, owner, game),
        record=row,
    )
    return dict(
        mode=mode,
        record=row["id"],
        speaker=speaker.ID,
        listener=player.ID,
        tick=source["tick"],
        signature=news.seal(source),
        result_known=known,
        label=(
            "Ask about the recorded training feedback..."
            if known
            else "Ask for the assessment report..."
        )
        if mode == "receive_report"
        else "Discuss training feedback..."
        if known
        else "Report the "
        + (
            "progress check..." if row["account"]["training_check"] else "assessment..."
        ),
    )


def offer(speaker, player, owner, game):
    seen = set()
    rows = {
        row["id"]: row
        for person in (player, speaker)
        for row in assessment_news.recent(person, owner, game)
    }
    for row in sorted(
        rows.values(), key=lambda row: (-row["origin"]["tick"], row["id"])
    ):
        if row["account"]["learner"] in seen:
            continue
        seen.add(row["account"]["learner"])
        value = ticket(speaker, player, row, owner, game)
        if value is not None:
            return value
    return None


def resolve(speaker, player, owner, game, offered):
    if not isinstance(offered, dict):
        return None
    return next(
        (
            row
            for person in (player, speaker)
            for row in assessment_news.recent(person, owner, game)
            if row["id"] == offered.get("record")
            and ticket(speaker, player, row, owner, game) == offered
        ),
        None,
    )


def summary(account, *, first_person=False):
    name = "I" if first_person else account["names"][account["learner"]]
    needs = " need" if first_person else " needs"
    if account["training_check"]:
        return (
            name
            + " completed a training progress check. "
            + (
                "The session ended early and completed practice was kept."
                if account["outcome"] == "withdrawn"
                else (
                    "The catch was demonstrated. "
                    if account["passed"]
                    else "The catch still needs practice. "
                )
                + "The check recorded a next practice goal; it was not a final warrior assessment."
            )
        )
    if account["outcome"] == "recovery_review":
        return (
            name
            + " paused the final assessment for a recovery review. Completed practice was kept."
        )
    if account["outcome"] == "withdrawn":
        return name + " ended the final assessment early. Completed practice was kept."
    if account["passed"]:
        return (
            name
            + " passed the final assessment and received the assessor’s recommendation for a warrior ceremony."
        )
    if account["outcome"] == "deferred":
        return (
            name
            + needs
            + " to demonstrate the catch in better conditions before the assessor can recommend a ceremony."
        )
    return (
        name
        + needs
        + " more practice before another final assessment. Completed progress was kept."
    )


def details(account):
    if account["training_check"]:
        return (
            "The recorded next training goal is " + account["goal"] + "."
            if account["goal"]
            else "No additional practice goal was recorded."
        )
    return account["feedback"]


def record(reporter, recipient, row, detail, owner, game):

    if detail not in ("summary", "training") or not can_report(
        reporter, recipient, row, owner, game
    ):
        return None
    if detail == "summary" and delivery_level(reporter, recipient, row) > 0:
        return None
    source = dict(
        world=str(game.clan.name),
        group=row["origin"]["group"],
        reporter=reporter.ID,
        recipient=recipient.ID,
        recipient_role=recipient_role(recipient, row, owner, game),
        tick=news.tick(game),
        detail=detail,
        account=deepcopy(row),
    )
    receipt = dict(id=news.seal(source), source=source)
    if not valid(receipt):
        return None
    for cat in (reporter, recipient):
        book = deepcopy(read(cat))
        book["reports"].append(deepcopy(receipt))
        history_beginning(cat)[KEY] = book
    return receipt


def facts(speaker, owner, game):
    value = read(speaker)
    if value is None:
        return []
    result = []
    now = news.tick(game)
    for receipt in value["reports"]:
        if not valid(receipt):
            continue
        source = receipt["source"]
        row = source["account"]
        if (
            source["recipient"] != speaker.ID
            or source["world"] != str(game.clan.name)
            or not 0 <= source["tick"] <= now
            or not 0 <= now - row["origin"]["tick"] <= news.MAX_NEWS_AGE
        ):
            continue
        reporter = owner.all_cats.get(source["reporter"])
        if reporter is None or getattr(reporter, "faded", False):
            continue
        fact = dict(
            schema=1,
            uid=row["id"],
            origin=deepcopy(row["origin"]),
            world=source["world"],
            kind="assessment",
            private=False,
            tick=row["origin"]["tick"],
            actors=list(row["account"]["participants"]),
            title=row["account"]["names"][row["account"]["learner"]]
            + "’s assessment report",
            statement=str(reporter.name) + " reported: " + summary(row["account"]),
            source_text="I heard the assessment report from "
            + str(reporter.name)
            + ".",
            chain=[reporter.ID],
            firsthand=False,
            topic="assessment",
            subject=row["account"]["learner"],
            passed=row["account"]["passed"],
            training_check=row["account"]["training_check"],
            witnesses=list(row["account"]["participants"]),
            speaker=speaker.ID,
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def known_goal(mentor, pupil, game):

    if rank(pupil) != "apprentice":
        return None
    value = read(mentor)
    if value is None:
        return None
    candidates = [
        receipt
        for receipt in value["reports"]
        if valid(receipt)
        and receipt["source"]["world"] == str(game.clan.name)
        and receipt["source"]["recipient"] == mentor.ID
        and receipt["source"]["group"]
        == current_group(mentor, game.clan)
        == current_group(pupil, game.clan)
        and receipt["source"]["tick"] <= news.tick(game)
        and receipt["source"]["account"]["account"]["learner"] == pupil.ID
    ]
    if not candidates:
        return None
    latest_tick = max(row["source"]["account"]["origin"]["tick"] for row in candidates)
    detailed = [
        row
        for row in candidates
        if row["source"]["account"]["origin"]["tick"] == latest_tick
        and row["source"]["detail"] == "training"
    ]
    if not detailed:
        return None
    latest = max(detailed, key=lambda row: (row["source"]["tick"], row["id"]))["source"]
    account = latest["account"]["account"]
    goal = account.get("goal_code")
    if (
        latest["detail"] != "training"
        or not account["training_check"]
        or goal
        not in (
            "quiet_stalk",
            "independent_hunt",
            "route_instructions",
            "repeat_consistently",
        )
    ):
        return None
    current = (
        (pupil.history.beginning or {})
        .get("brook_warrior_assessment", {})
        .get("progress_goal", {})
    )
    if current.get("week_tick", -1) > account["tick"]:
        return None
    return dict(
        mentor=mentor.ID,
        goal=goal,
        description=account["goal"],
        week_tick=account["tick"],
        source_report=latest["account"]["id"],
    )


def open_topic(speaker, player, owner, game, offered):
    row = resolve(speaker, player, owner, game, offered)
    if row is None:
        return dict(
            block={ui.META: {}, "intro": ["That report is no longer available."]},
            actors=[],
        )
    account = row["account"]
    pupil = account["names"][account["learner"]]
    receiving = offered.get("mode") == "receive_report"
    own = not receiving and player.ID == account["learner"]
    status = summary(account, first_person=own)
    practice = details(account)
    report = (
        (
            f"{speaker.name} reports to you: “"
            if receiving
            else f"You report to {speaker.name}: “"
        )
        + status
        + "”"
    )
    block = {
        ui.META: dict(lesson=deepcopy(offered), lesson_completed=False),
        "intro": [
            (
                "You have your own completed check to report: "
                if own
                else f"You have a completed check to report about {pupil}: "
            )
            + account["task"]
            + ". "
            "You can give the result, discuss the recorded training needs, or leave it for another conversation."
        ],
        "intro_choices": {
            "summary": ui.choice("Report the actual result.", "summary"),
            "training": ui.choice(
                "Report the result and next training needs.", "training"
            ),
            "later": ui.choice("Leave the report for another time.", "later"),
        },
        "summary": [report + f" {speaker.name} acknowledges the account."],
        "training": [
            report
            + " You discuss the recorded feedback: “"
            + practice
            + "” "
            + f"{speaker.name} now has that information for future training decisions."
        ],
        "later": ["You leave the report for another conversation."],
        "summary_scene_effects": ui.effects("trust", "respect"),
        "training_scene_effects": ui.effects("trust", "respect"),
    }
    if receiving:
        block["intro"] = [
            f"{speaker.name} can report the completed "
            + account["task"]
            + " for "
            + pupil
            + ". You can ask for the result, the recorded training needs, or leave the report for later."
        ]
        block["intro_choices"]["summary"]["text"] = "Ask for the actual result."
        block["intro_choices"]["training"]["text"] = (
            "Ask for the result and next training needs."
        )
        block["summary"] = [report + " You acknowledge the account."]
        block["training"] = [
            report
            + " You discuss the recorded feedback: “"
            + practice
            + "” You can use that received information in future training decisions."
        ]
    if offered.get("result_known"):
        block["intro"] = [
            (
                "You already have the result of this check. "
                if receiving
                else f"{speaker.name} already has the result of this check. "
            )
            + "You can discuss the recorded feedback and training needs."
        ]
        block["intro_choices"].pop("summary")
        block["intro_choices"]["training"]["text"] = (
            "Discuss the recorded training feedback."
        )
    return dict(
        block=block,
        actors=list(dict.fromkeys([*account["participants"], speaker.ID, player.ID])),
    )


def apply(dialogue, scene, block, cast, native_effects, owner, game):
    meta = block[ui.META]
    if scene not in ("summary", "training", "later") or meta.get("lesson_completed"):
        return
    speaker, player = dialogue.cat, dialogue.you
    row = resolve(speaker, player, owner, game, meta.get("lesson"))
    if row is None:
        return
    reporter, recipient = (
        (speaker, player)
        if meta["lesson"].get("mode") == "receive_report"
        else (player, speaker)
    )
    from wilder_worlds_core.leadership_journey import savepoint
    from wilder_worlds_core.life_events import brook_record_life

    with savepoint(owner, game, random):
        if scene != "later":
            native_effects(dialogue, scene, block, cast)
            receipt = record(reporter, recipient, row, scene, owner, game)
            if receipt is None:
                raise ValueError("The assessment report could not be recorded.")
            brook_record_life(
                [reporter, recipient],
                int(game.clan.age),
                str(game.clan.name),
                "Assessment report",
                block[scene][0],
                dict(
                    private=True,
                    ww_tick=news.tick(game),
                    assessment=row["id"],
                    report=receipt["id"],
                ),
                key="assessment-report|" + receipt["id"],
                recipients=[reporter.ID, recipient.ID],
            )
    meta["lesson_completed"] = True
    if scene != "later":
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)


def on_return(learner, assessor, identifier, owner, game):

    if (
        assessor is None
        or assessor is game.clan.your_cat
        or learner is not game.clan.your_cat
        or not present(learner, owner, game)
    ):
        return None
    row = next(
        (
            row
            for row in assessment_news.recent(assessor, owner, game)
            if row["origin"]["record"] == identifier
            and row["account"]["learner"] == learner.ID
        ),
        None,
    )
    value = activities.current(game)
    booking = next(
        (
            item
            for item in (value or {}).get("personal_outings", [])
            if item["id"] == identifier and item["status"] == "completed"
        ),
        None,
    )
    if row is None or booking is None:
        return None
    for role in ("leader", "deputy"):
        recipient = official(owner, game.clan, row["origin"]["group"], role)
        if (
            recipient is None
            or recipient.not_working()
            or not can_report(assessor, recipient, row, owner, game)
        ):
            continue
        detail = "training" if row["account"]["training_check"] else "summary"
        receipt = record(assessor, recipient, row, detail, owner, game)
        if receipt is not None:
            account = summary(row["account"]) + (
                " " + details(row["account"]) if detail == "training" else ""
            )
            from .assessment_loyalty import on_report

            greeting = on_report(learner, assessor, recipient, receipt, owner, game)
            return dict(
                id=receipt["id"],
                recipient=recipient.ID,
                reporter=assessor.ID,
                detail=detail,
                text=f"Back in camp, {assessor.name} reports the assessment result to {recipient.name}: “"
                + account
                + "”"
                + greeting,
            )
    return None
