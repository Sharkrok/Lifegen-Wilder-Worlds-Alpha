from copy import deepcopy
from html import escape
from math import isfinite
import random

from wilder_worlds_core import social_news as news, social_news_ui as talk
from wilder_worlds_core.services import history_beginning
from wilder_worlds_core.hearing_jurisdiction import current_group
from . import activities, time_slots

KEY = "ww_mentor_work_feedback"
REPLIES = ("thanks", "respect", "press", "take_rest", "keep_free")
LATE = ("dusk", "night")


def identity(source):
    return str(source["tick"]) + "|" + source["mentor"] + "|" + source["learner"]


def valid_source(source):
    if (
        not isinstance(source, dict)
        or set(source)
        != {
            "world",
            "group",
            "tick",
            "mentor",
            "learner",
            "names",
            "work",
            "rest",
            "pending",
            "mentor_trait",
            "learner_trait",
            "mentor_trust",
            "learner_trust",
            "uid",
        }
        or any(
            not isinstance(source[k], str) or not source[k]
            for k in (
                "world",
                "group",
                "mentor",
                "learner",
                "mentor_trait",
                "learner_trait",
            )
        )
        or source["mentor"] == source["learner"]
        or type(source["tick"]) is not int
        or source["tick"] < 0
        or not isinstance(source["names"], dict)
        or set(source["names"]) != {source["mentor"], source["learner"]}
        or any(not isinstance(v, str) or not v for v in source["names"].values())
        or any(
            type(source[k]) not in (int, float)
            or not isfinite(source[k])
            or not -100 <= source[k] <= 100
            for k in ("mentor_trust", "learner_trust")
        )
        or not isinstance(source["work"], list)
        or not source["work"]
        or not isinstance(source["pending"], list)
        or not isinstance(source["rest"], dict)
        or set(source["rest"]) != set(LATE)
        or any(not isinstance(v, str) for v in source["rest"].values())
    ):
        return False
    seen = set()
    for row in source["work"]:
        if (
            not isinstance(row, dict)
            or set(row)
            != {
                "id",
                "revision",
                "period",
                "kind",
                "focus",
                "participants",
                "observed",
                "outcome",
            }
            or any(not isinstance(row[k], str) or not row[k] for k in ("id", "focus"))
            or type(row["revision"]) is not int
            or row["revision"] < 0
            or row["id"] in seen
            or row["period"] not in time_slots.PERIODS
            or row["kind"] not in ("training", "hunting", "border", "camp")
            or not isinstance(row["participants"], list)
            or source["learner"] not in row["participants"]
            or any(not isinstance(i, str) or not i for i in row["participants"])
            or len(set(row["participants"])) != len(row["participants"])
            or type(row["observed"]) is not bool
            or row["observed"] != (source["mentor"] in row["participants"])
            or row["outcome"] not in (None, "success", "practice")
        ):
            return False
        seen.add(row["id"])
    for row in source["pending"]:
        if (
            not isinstance(row, dict)
            or set(row) != {"id", "period", "focus", "issuer"}
            or row["period"] not in time_slots.PERIODS
            or any(
                not isinstance(row[k], str) or not row[k]
                for k in ("id", "focus", "issuer")
            )
        ):
            return False
    return source["uid"] == news.seal({k: v for k, v in source.items() if k != "uid"})


def read(cat):
    data = news.history(cat)
    if data is None:
        raise ValueError("The mentor feedback history needs review.")
    value = data.get(KEY, dict(schema=1, talks=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("talks"), list)
    ):
        raise ValueError("The mentor feedback history needs review.")
    seen = set()
    for row in value["talks"]:
        if (
            not isinstance(row, dict)
            or set(row)
            != {
                "id",
                "source",
                "stage",
                "period",
                "accepted",
                "reply",
                "text",
                "changes",
                "booking",
            }
            or not valid_source(row["source"])
            or row["id"] != identity(row["source"])
            or row["id"] in seen
            or row["stage"] not in ("heard", "decided", "finished")
            or row["period"] not in (None, *LATE)
            or row["accepted"] is not None
            and type(row["accepted"]) is not bool
            or row["reply"] not in (None, *REPLIES)
            or not isinstance(row["text"], str)
            or not row["text"]
            or cat.ID not in (row["source"]["mentor"], row["source"]["learner"])
            or not isinstance(row["changes"], dict)
            or row["booking"] is not None
            and not isinstance(row["booking"], str)
            or (
                row["stage"] == "heard"
                and (row["period"] is not None or row["accepted"] is not None)
            )
            or (
                row["stage"] == "decided"
                and (row["period"] is None or row["accepted"] is None)
            )
            or (row["stage"] == "finished") != (row["reply"] is not None)
            or (row["booking"] is not None) != (row["reply"] == "take_rest")
            or row["reply"] == "thanks"
            and (row["accepted"] is not None or row["period"] is not None)
            or row["reply"] in ("respect", "press")
            and (row["accepted"] is not False or row["period"] not in LATE)
            or row["reply"] in ("take_rest", "keep_free")
            and (row["accepted"] is not True or row["period"] not in LATE)
            or row["booking"] is not None
            and row["booking"] != "mentor-rest|" + row["id"] + "|" + row["period"]
        ):
            raise ValueError(
                "A saved mentor feedback conversation needs review. Its original data is preserved."
            )
        seen.add(row["id"])
    return value


def completed(pupil, teacher, game):
    value = activities.current(game)
    if value is None:
        return []
    history = (pupil.history.beginning or {}).get("brook_life_events", [])
    if not isinstance(history, list):
        raise ValueError("The completed duty history needs review.")
    result = []
    for row in value["plans"]:
        if (
            row["status"] != "completed"
            or row["tick"] != activities.tick(game)
            or row["group"] != current_group(pupil, game.clan)
            or pupil.ID not in row["participants"]
            or row.get("private")
            or row["kind"] not in ("training", "hunting", "border", "camp")
        ):
            continue
        receipt = next(
            (
                entry
                for entry in history
                if isinstance(entry, dict)
                and entry.get("key") == row["id"] + "|completed"
                and entry.get("kind") == "Weekly activity"
                and isinstance(entry.get("details"), dict)
                and entry.get("details", {}).get("activity") == row["id"]
                and entry["details"].get("ww_tick") == row["tick"]
                and entry["details"].get("kind") == row["kind"]
                and entry["details"].get("focus") == row["focus"]
                and entry["details"].get("participants") == row["participants"]
                and pupil.ID in entry.get("involved", ())
            ),
            None,
        )
        if receipt is None:
            continue
        lessons = row.get("lessons", [])
        if not isinstance(lessons, list) or any(
            not isinstance(item, dict) for item in lessons
        ):
            raise ValueError(
                "The completed lesson receipts need review. Their original records are preserved."
            )
        lesson = next((item for item in lessons if item.get("cat") == pupil.ID), None)
        if row["kind"] == "training":
            if not lesson or lesson.get("outcome") not in ("success", "practice"):
                continue
        elif row["kind"] != "camp" and (
            row.get("response") != "proceed" or not row.get("native_patrol")
        ):
            continue
        result.append(
            dict(
                id=row["id"],
                revision=row["revision"],
                period=row["period"],
                kind=row["kind"],
                focus=row["focus"],
                participants=list(row["participants"]),
                observed=teacher.ID in row["participants"],
                outcome=lesson.get("outcome") if lesson else None,
            )
        )
    return sorted(
        result, key=lambda row: (time_slots.PERIODS.index(row["period"]), row["id"])
    )


def snapshot(speaker, player, owner, game):
    from .mentor_conference import pair

    people = pair(speaker, player, owner, game)
    if people is None:
        return None
    pupil, teacher, group = people
    if any(
        row["status"] == "active"
        for cat in (pupil, teacher)
        for row in time_slots.appointments(cat, game)
    ):
        return None
    work = completed(pupil, teacher, game)
    if not work:
        return None
    value = activities.current(game)
    pending = [
        dict(
            id=row["id"],
            period=row["period"],
            focus=row["focus"],
            issuer=row["decided_by"],
        )
        for row in value["plans"]
        if pupil.ID in row["participants"]
        and row["status"] in ("planned", "active")
        and time_slots.reserved(row)
        and row["kind"] not in ("rest", "meeting")
        and not row.get("optional")
    ]
    last = max(time_slots.PERIODS.index(row["period"]) for row in work)
    rest = {}
    for period in LATE:
        rest[period] = (
            "A posted duty still needs completing or review by the cat who assigned it."
            if pending
            else "That time has already passed in the completed work."
            if time_slots.PERIODS.index(period) <= last
            else time_slots.error(pupil, period, game)
            or (
                "That patrol time is already spent."
                if time_slots.field_used(pupil, period, game)
                else ""
            )
        )
    source = dict(
        world=str(game.clan.name),
        group=group,
        tick=activities.tick(game),
        mentor=teacher.ID,
        learner=pupil.ID,
        names={cat.ID: str(cat.name) for cat in (teacher, pupil)},
        work=work,
        rest=rest,
        pending=pending,
        mentor_trait=str(teacher.personality.trait),
        learner_trait=str(pupil.personality.trait),
        mentor_trust=getattr(teacher.relationships.get(pupil.ID), "trust", 0),
        learner_trust=getattr(pupil.relationships.get(teacher.ID), "trust", 0),
    )
    source["uid"] = news.seal(source)
    if not valid_source(source):
        raise ValueError("The completed duties need review before this conversation.")
    return source


def ticket(source, speaker, player, game):
    return dict(
        mode="after_duties",
        record=identity(source),
        speaker=speaker.ID,
        listener=player.ID,
        label="About the duties I finished..."
        if player.ID == source["learner"]
        else "About your finished duties...",
        signature=news.seal(
            dict(
                world=id(game.clan),
                source=source,
                speaker=speaker.ID,
                listener=player.ID,
            )
        ),
    )


def existing(source, speaker, player):
    rows = [
        next((row for row in read(cat)["talks"] if row["id"] == identity(source)), None)
        for cat in (speaker, player)
    ]
    if rows[0] != rows[1]:
        raise ValueError(
            "The two mentor feedback records disagree. Their original data is preserved."
        )
    row = rows[0]
    if row is not None and row["source"] != source:
        raise ValueError(
            "The work or available time changed. The earlier conversation remains recorded."
        )
    return row


def offer(speaker, player, owner, game):
    try:
        source = snapshot(speaker, player, owner, game)
        if source is None:
            return None
        row = existing(source, speaker, player)
        return (
            ticket(source, speaker, player, game)
            if row is None or row["stage"] != "finished"
            else None
        )
    except (ValueError, TypeError, KeyError):
        return None


def resolve(speaker, player, owner, game, offered):
    source = snapshot(speaker, player, owner, game)
    if source is None or ticket(source, speaker, player, game) != offered:
        return None
    return source


def account(source, player):
    pupil = source["names"][source["learner"]]
    teacher = source["names"][source["mentor"]]
    text = []
    for row in source["work"]:
        subject = (
            (
                "You and " + teacher
                if player.ID == source["learner"]
                else "You and " + pupil
            )
            if row["observed"]
            else (
                "You tell " + teacher + " that you"
                if player.ID == source["learner"]
                else pupil + " tells you they"
            )
        )
        task = (
            "practised " + row["focus"].lower()
            if row["kind"] == "training"
            else "completed the posted " + row["focus"].lower() + " duty"
        )
        text.append(
            subject
            + " "
            + task
            + " "
            + {
                "dawn": "at dawn",
                "daytime": "during the day",
                "dusk": "at dusk",
                "night": "at night",
            }[row["period"]]
            + "."
        )
        if row["kind"] == "training":
            text.append(
                "The recorded attempt went well."
                if row["outcome"] == "success"
                else "The lesson included another try or a demonstration."
            )
    narrative = "[" + " ".join(text) + "] "
    if player.ID == source["mentor"]:
        narrative += pupil + " listens as you go over the work together. "
        narrative += (
            "You point out the effort that went into practice, including the corrected attempts."
            if any(row["outcome"] == "practice" for row in source["work"])
            else "You recognise the help those duties gave the Clan."
        )
    elif source["mentor_trust"] < 0 and not any(
        row["observed"] for row in source["work"]
    ):
        narrative += (
            "“Thank you for telling me. I’ll keep your account in mind,” "
            + teacher
            + " replies."
        )
    elif source["mentor_trait"] in ("strict", "disciplined", "fierce", "stubborn"):
        narrative += (
            "“Those duties matter. Keep bringing that effort to your work,” "
            + teacher
            + " tells you."
        )
    elif any(row["outcome"] == "practice" for row in source["work"]):
        narrative += (
            "“An exercise doesn’t have to go perfectly for you to learn from it. You kept working at it,” "
            + teacher
            + " tells you."
        )
    else:
        narrative += (
            "“You’ve done useful work for the Clan today. Well done,” "
            + teacher
            + " tells you."
        )
    if source["pending"]:
        narrative += (
            " [There is still posted work to complete or discuss with its issuer: "
            + ", ".join(row["focus"] for row in source["pending"])
            + ".]"
        )
    return narrative


def options(source, row, player):
    learner = player.ID == source["learner"]
    if row is None:
        return {
            "review": talk.choice(
                "Tell your mentor about the finished work."
                if learner
                else "Hear your apprentice’s account.",
                "review",
            )
        }
    if row["stage"] == "heard":
        result = {}
        for period in LATE:
            if not source["rest"][period]:
                result["rest_" + period] = talk.choice(
                    "May I have a quiet " + period + "?"
                    if learner
                    else "Offer your apprentice a quiet " + period + ".",
                    "rest_" + period,
                )
        result["thanks"] = talk.choice(
            "Thank you for going through it." if learner else "Recognise their effort.",
            "thanks",
        )
        return result
    if row["stage"] == "decided":
        if row["accepted"]:
            return {
                "take_rest": talk.choice(
                    "Use " + row["period"] + " to rest."
                    if learner
                    else "Confirm the agreed rest time.",
                    "take_rest",
                ),
                "keep_free": talk.choice(
                    "Leave that time unreserved for now.", "keep_free"
                ),
            }
        return {
            "respect": talk.choice("Accept their answer.", "respect"),
            "press": talk.choice("Disagree with their answer.", "press"),
        }
    return {}


def open_topic(speaker, player, owner, game, offered):
    source = resolve(speaker, player, owner, game, offered)
    if source is None:
        return dict(
            block={
                talk.META: {},
                "intro": [
                    "The duties or the available time have changed. Let’s review them again."
                ],
            },
            actors=[],
        )
    row = existing(source, speaker, player)
    text = (
        row["text"]
        if row is not None
        else (
            "Could we talk about the work I finished?"
            if player.ID == source["learner"]
            else "How did your posted duties go?"
        )
    )
    block = {
        talk.META: dict(
            lesson=deepcopy(offered),
            conference=True,
            work_feedback=True,
            conference_finished=False,
        ),
        "intro": [text],
        "intro_choices": options(source, row, player),
        "later": ["We can leave it there for now."],
    }
    block["intro_choices"]["later"] = talk.choice("Talk another time.", "later")
    if row is None:
        from .mentor_conference import offer as training_offer

        if training_offer(speaker, player, owner, game) is not None:
            block["intro_choices"]["training"] = talk.choice(
                "Discuss training readiness and future practice.", "training"
            )
            block["training"] = ["[Reviewing training.]"]
    for destination in ("review", *("rest_" + period for period in LATE), *REPLIES):
        block[destination] = ["[Continuing the discussion.]"]
    return dict(block=block, actors=[source["mentor"], source["learner"]])


def valid_booking(row):
    meta = row.get("mentor_rest")
    return (
        isinstance(meta, dict)
        and set(meta) == {"mentor", "learner", "feedback", "source"}
        and all(isinstance(value, str) and bool(value) for value in meta.values())
        and len(meta["source"]) == 64
        and meta["mentor"] != meta["learner"]
        and row["id"] == "mentor-rest|" + meta["feedback"] + "|" + row["period"]
        and meta["feedback"]
        == str(row["tick"]) + "|" + meta["mentor"] + "|" + meta["learner"]
        and row["kind"] == "rest"
        and row["status"] == "completed"
        and row["period"] in LATE
        and type(row.get("revision")) is int
        and row["revision"] == 0
        and row.get("mentors") == {}
        and row["leader"] == meta["learner"]
        and row["participants"] == [meta["learner"]]
        and row.get("requests") == {}
        and isinstance(row.get("summary"), str)
        and bool(row["summary"])
    )


def reserve(source, row, owner, game):
    pupil = owner.all_cats[source["learner"]]
    period = row["period"]
    if time_slots.error(pupil, period, game):
        raise ValueError("That rest time is no longer free.")
    text = (
        source["names"][pupil.ID]
        + " uses "
        + period
        + " for quiet rest after the completed duties, with "
        + source["names"][source["mentor"]]
        + "’s agreement."
    )
    booking = dict(
        id="mentor-rest|" + identity(source) + "|" + period,
        tick=source["tick"],
        revision=0,
        group=source["group"],
        decided_by=source["mentor"],
        mentors={},
        names={pupil.ID: source["names"][pupil.ID]},
        leader=pupil.ID,
        participants=[pupil.ID],
        kind="rest",
        focus="Agreed quiet rest",
        period=period,
        status="completed",
        requests={},
        summary=escape(text),
        effects={},
        mentor_rest=dict(
            mentor=source["mentor"],
            learner=pupil.ID,
            feedback=identity(source),
            source=source["uid"],
        ),
    )
    if not valid_booking(booking):
        raise ValueError("The agreed rest record needs review.")
    value = deepcopy(activities.current(game))
    value.setdefault("personal_outings", []).append(booking)
    activities.validate_read(game, value)
    activities._write(game, value)
    return booking["id"], text


def agreement(source, player):
    mentor_view = player.ID == source["mentor"]
    trust = source["learner_trust"] if mentor_view else source["mentor_trust"]
    trait = source["learner_trait"] if mentor_view else source["mentor_trait"]
    chance = 0.8 + (0.1 if trust >= 40 else -0.2 if trust < 0 else 0)
    if trait in ("strict", "disciplined", "stubborn", "ambitious", "adventurous"):
        chance -= 0.15
    if trait in ("kind", "compassionate", "patient", "thoughtful", "calm"):
        chance += 0.1
    return random.random() < max(0.3, min(0.95, chance))


def act(speaker, player, owner, game, destination, block):
    meta = block[talk.META]
    if not meta.get("work_feedback") or meta.get("conference_finished"):
        return
    if destination == "later":
        meta["conference_finished"] = True
        return
    from integration.quarter_moon.acute_boundary import world_lock
    from wilder_worlds_core.leadership_journey import savepoint, change
    from wilder_worlds_core.life_events import brook_record_life
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import Switch, switch_set_value

    if getattr(game, "_ww_weekly_turn_processing", False):
        raise ValueError("Wait for this week to finish.")
    with world_lock(game), savepoint(owner, game, random):
        source = resolve(speaker, player, owner, game, meta["lesson"])
        if source is None:
            raise ValueError(
                "The mentor, duties or free time changed. Review this conversation again."
            )
        prior = existing(source, speaker, player)
        if destination == "training" and prior is None:
            from .mentor_conference import (
                offer as training_offer,
                open_topic as training_topic,
            )

            offered = training_offer(speaker, player, owner, game)
            if offered is None:
                raise ValueError(
                    "The training discussion is no longer available. Review it again."
                )
            topic = training_topic(speaker, player, owner, game, offered)["block"]
            topic["training"] = topic.pop("intro")
            if "intro_choices" in topic:
                topic["training_choices"] = topic.pop("intro_choices")
            block.clear()
            block.update(topic)
            return
        if destination not in options(source, prior, player):
            raise ValueError("Choose one of the current replies.")
        row = (
            deepcopy(prior)
            if prior
            else dict(
                id=identity(source),
                source=deepcopy(source),
                stage="heard",
                period=None,
                accepted=None,
                reply=None,
                text="",
                changes={},
                booking=None,
            )
        )
        names = source["names"]
        learner_view = player.ID == source["learner"]
        if destination == "review":
            row["text"] = account(source, player)
        elif destination.startswith("rest_"):
            row.update(
                stage="decided",
                period=destination.removeprefix("rest_"),
                accepted=agreement(source, player),
            )
            responder = names[source["mentor"] if learner_view else source["learner"]]
            row["text"] = (
                responder
                + " agrees to a quiet "
                + row["period"]
                + ". [Choose whether to use that free time for rest or leave it unreserved.]"
                if row["accepted"]
                else responder
                + " would rather stay available during "
                + row["period"]
                + ". [The answer has not added a duty or reserved that time.]"
                if not learner_view
                else "“I’d rather you stayed available during "
                + row["period"]
                + " for now,” "
                + responder
                + " replies. [The answer has not added a duty or reserved that time.]"
            )
        else:
            row.update(stage="finished", reply=destination)
            if destination == "take_rest":
                row["booking"], row["text"] = reserve(source, row, owner, game)
            elif destination == "keep_free":
                row["text"] = (
                    "You leave the time free. The conversation has not booked another activity."
                )
            elif destination == "press":
                row["text"] = (
                    "You disagree about the answer, and the conversation becomes strained. The time remains unreserved."
                )
            elif destination == "respect":
                row["text"] = (
                    "You accept the answer without turning it into an argument. The time remains unreserved."
                )
            else:
                row["text"] = (
                    "You recognise the work and thank one another for talking it through."
                )
            if destination in ("thanks", "respect", "press", "take_rest"):
                delta = (
                    (("trust", -1),)
                    if destination == "press"
                    else (("trust", 1), ("comfort", 1))
                    if destination == "take_rest"
                    else (("respect", 1),)
                )
                for first, second in ((speaker, player), (player, speaker)):
                    row["changes"][first.ID] = change(first, second, delta, row["text"])
        for cat in (speaker, player):
            value = deepcopy(read(cat))
            value["talks"] = [
                item for item in value["talks"] if item["id"] != row["id"]
            ] + [deepcopy(row)]
            history_beginning(cat)[KEY] = value
        text = (
            names[source["mentor"]]
            + " and "
            + names[source["learner"]]
            + " discuss completed duties. "
            + row["text"]
        )
        brook_record_life(
            [speaker, player],
            game.clan.age,
            str(game.clan.name),
            "Mentor work feedback",
            text,
            dict(
                private=True,
                ww_tick=source["tick"],
                work_source=source["uid"],
                response=destination,
                booking=row["booking"],
                relationship_changes=row["changes"],
            ),
            key="mentor-work-feedback|" + row["id"] + "|" + destination,
            recipients=[speaker.ID, player.ID],
            observers=[speaker.ID, player.ID],
        )
        if row["stage"] == "finished":
            game.cur_events_list.append(
                Single_Event(
                    escape(text), ["misc", "relation"], [speaker.ID, player.ID]
                )
            )
        switch_set_value(Switch.saved_clan, False)
    block[destination] = [row["text"]]
    choices = options(source, row, player)
    if choices:
        choices["later"] = talk.choice("Leave it there for now.", "later")
        block[destination + "_choices"] = choices
    else:
        block.pop(destination + "_choices", None)
        meta["conference_finished"] = True
