from copy import deepcopy
from html import escape
import random

from wilder_worlds_core import social_news as news, social_news_ui as talk
from wilder_worlds_core.services import history_beginning

KEY = "ww_assessment_checkins"
REPLIES = (
    "grief_share",
    "grief_private",
    "grief_practice",
    "grief_comfort",
    "grief_respect",
    "grief_press",
)


def read(cat):
    beginning = news.history(cat)
    if beginning is None:
        raise ValueError("The saved assessment conversation needs review.")
    value = beginning.get(KEY, dict(schema=1, talks=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("talks"), list)
    ):
        raise ValueError("The saved assessment conversation needs review.")
    seen = set()
    for row in value["talks"]:
        source = row.get("source") if isinstance(row, dict) else None
        if (
            not isinstance(source, dict)
            or source.get("uid")
            != news.seal({k: v for k, v in source.items() if k != "uid"})
            or row.get("id") != source.get("record")
            or row["id"] in seen
            or cat.ID not in (source.get("learner"), source.get("assessor"))
            or row.get("stage") not in ("heard", "answered")
            or type(row.get("disclosed")) is not bool
            or not isinstance(row.get("text"), str)
            or not row["text"]
            or not isinstance(row.get("changes"), dict)
            or row.get("reply") not in (None, *REPLIES)
            or (row["stage"] == "answered") != (row["reply"] is not None)
        ):
            raise ValueError(
                "An assessment check-in needs review. Its original record is preserved."
            )
        seen.add(row["id"])
    return value


def snapshot(row, speaker, player, owner, game):
    from .activity_conversation import available
    from wilder_worlds_core.recovery_moments import contagious
    from wilder_worlds_core import death_episodes, death_knowledge

    account = row["account"]
    if (
        account["passed"]
        or account["outcome"] in ("withdrawn", "deferred", "recovery_review")
        or not available(speaker, player, owner, game)
        or any(contagious(cat) for cat in (speaker, player))
    ):
        return None
    pupil = owner.all_cats.get(account["learner"])
    teacher = owner.all_cats.get(account["assessor"])
    if (
        pupil is None
        or teacher is None
        or {speaker.ID, player.ID} != {pupil.ID, teacher.ID}
    ):
        return None
    loss = None
    for kind, name, pool in (
        ("illness", "grief stricken", pupil.illnesses),
        ("permanent", "lasting grief", pupil.permanent_condition),
    ):
        condition = pool.get(name)
        if (
            not isinstance(condition, dict)
            or condition.get("revealed", True) is not True
        ):
            continue
        cause = owner.all_cats.get(condition.get("grief_cat"))
        if cause is None or not cause.dead or cause.faded:
            continue
        episode = death_episodes.token(cause)
        if condition.get(death_episodes.GRIEF) != episode and not (
            kind == "illness" and death_episodes.matches(pupil, cause)
        ):
            continue
        if not all(
            death_knowledge.known_episode(cat, cause, episode, game)
            for cat in (pupil, teacher)
        ):
            continue
        loss = dict(
            kind=kind,
            condition=name,
            cause=cause.ID,
            name=str(cause.name),
            episode=episode,
        )
        break
    if loss is None:
        return None
    source = dict(
        record=row["id"],
        assessment=news.seal(row),
        world=str(game.clan.name),
        tick=news.tick(game),
        learner=pupil.ID,
        assessor=teacher.ID,
        player=player.ID,
        speaker=speaker.ID,
        names={cat.ID: str(cat.name) for cat in (pupil, teacher)},
        loss=loss,
        learner_trust=getattr(pupil.relationships.get(teacher.ID), "trust", 0),
        learner_confides=news.confides(pupil, teacher),
        mentor_trait=str(teacher.personality.trait),
    )
    source["uid"] = news.seal(source)
    return source


def existing(source, speaker, player):
    rows = [
        next((row for row in read(cat)["talks"] if row["id"] == source["record"]), None)
        for cat in (speaker, player)
    ]
    if rows[0] != rows[1]:
        raise ValueError(
            "The assessment check-in records disagree. Their original data is preserved."
        )
    if rows[0] is not None and rows[0]["source"] != source:
        raise ValueError(
            "The situation changed after the earlier check-in. Its original conversation is preserved."
        )
    return rows[0]


def choices(source, row):
    if row["stage"] == "answered":
        return {}
    if source["player"] == source["learner"]:
        return dict(
            grief_share=talk.choice(
                "Tell them that losing "
                + source["loss"]["name"]
                + " has been on your mind.",
                "grief_share",
            ),
            grief_private=talk.choice(
                "I would rather keep that private.", "grief_private"
            ),
            grief_practice=talk.choice(
                "I would rather work through the practice feedback.", "grief_practice"
            ),
        )
    result = dict(
        grief_respect=talk.choice(
            "Respect their answer and leave room to talk another time.", "grief_respect"
        ),
        grief_practice=talk.choice(
            "Ask which part of the exercise they want help with.", "grief_practice"
        ),
        grief_press=talk.choice(
            "Insist that they explain their feelings.", "grief_press"
        ),
    )
    if row["disclosed"]:
        result = dict(
            grief_comfort=talk.choice(
                "Listen without asking them to stop grieving.", "grief_comfort"
            ),
            grief_practice=result["grief_practice"],
            grief_press=result["grief_press"],
        )
    return result


def attach(block, account_row, speaker, player, owner, game):
    try:
        source = snapshot(account_row, speaker, player, owner, game)
        if source is None:
            return []
        saved = existing(source, speaker, player)
        if saved is not None and saved["stage"] == "answered":
            return []
    except (ValueError, TypeError, KeyError):
        return []
    block[talk.META]["grief_checkin"] = source
    block[talk.META]["lesson_action"] = True
    block["intro_choices"]["grief_checkin"] = talk.choice(
        "There is something else on my mind."
        if player.ID == source["learner"]
        else "Ask whether something else has made practice difficult.",
        "grief_checkin",
    )
    block["grief_checkin"] = ["[Taking a quiet moment.]"]
    for reply in REPLIES:
        block[reply] = ["[Continuing the conversation.]"]

    return [source["loss"]["cause"]] if player.ID == source["learner"] else []


def disclosure(source, teacher, pupil, game):
    from wilder_worlds_core.personal_knowledge import learn

    text = (
        str(pupil.name)
        + " confided that losing "
        + source["loss"]["name"]
        + " has been on their mind during training."
    )
    details = dict(
        text=text,
        ids=[pupil.ID, source["loss"]["cause"]],
        speaker=pupil.ID,
        listener=teacher.ID,
        certainty="personally_confided",
        assessment=source["record"],
        episode=source["loss"]["episode"],
        knowledge_note=dict(schema=1, kind="secret"),
    )
    if not learn(
        teacher,
        [pupil.ID],
        game.clan.age,
        "assessment-checkin|" + source["uid"],
        details,
        preserve_history=True,
    ):
        raise ValueError(
            "The confidence could not be saved. The original history was preserved."
        )


def store(value, speaker, player):
    for cat in (speaker, player):
        book = deepcopy(read(cat))
        book["talks"] = [row for row in book["talks"] if row["id"] != value["id"]] + [
            deepcopy(value)
        ]
        history_beginning(cat)[KEY] = book


def question(source, pupil, teacher, player):
    learner_view = player is pupil
    disclosed = (
        not learner_view
        and source["learner_confides"]
        and (
            source["mentor_trait"] not in ("strict", "fierce", "cold", "vengeful")
            or source["learner_trust"] >= 60
        )
    )
    if learner_view:
        text = (
            "“Do you want to tell me what is on your mind, or would you prefer to keep this about practice?” "
            + str(teacher.name)
            + " asks."
        )
    elif disclosed:
        text = (
            "“I keep thinking about "
            + source["loss"]["name"]
            + ". It has been hard to concentrate,” "
            + str(pupil.name)
            + " tells you."
        )
    else:
        text = (
            "“I would rather keep my feelings private. Could we talk about the exercise?” "
            + str(pupil.name)
            + " replies."
        )
    return dict(
        id=source["record"],
        source=deepcopy(source),
        stage="heard",
        disclosed=bool(disclosed),
        reply=None,
        text=text,
        changes={},
    )


def answer(value, destination, pupil, teacher, player, owner, game):
    from wilder_worlds_core.leadership_journey import change
    from .assessment_conversation import next_step

    source = value["source"]
    learner_view = player is pupil
    if destination == "grief_share":
        value["disclosed"] = True
        disclosure(source, teacher, pupil, game)
        text = (
            "You tell "
            + str(teacher.name)
            + " that losing "
            + source["loss"]["name"]
            + " has been on your mind. "
        )
        text += (
            "“We can take the practice one part at a time. You can ask for help,” "
            + str(teacher.name)
            + " replies."
            if source["mentor_trait"] in ("strict", "disciplined", "fierce", "cold")
            else "“You do not have to explain everything today. I can listen,” "
            + str(teacher.name)
            + " replies."
        )
    elif destination in ("grief_private", "grief_respect"):
        text = (
            "You keep your feelings private, and "
            + str(teacher.name)
            + " accepts your boundary."
            if learner_view
            else "You accept "
            + str(pupil.name)
            + "’s answer and leave the choice to speak again with them."
        )
    elif destination == "grief_comfort":
        text = (
            "You listen to "
            + str(pupil.name)
            + " without asking them to stop grieving or promising that practice will take the loss away."
        )
    elif destination == "grief_press":
        text = (
            "You insist on an explanation. "
            + str(pupil.name)
            + " withdraws from the conversation; they do not reveal anything more."
        )
    else:
        from .assessment_news import recent

        original = next(
            row for row in recent(teacher, owner, game) if row["id"] == source["record"]
        )
        text = (
            "You keep the discussion on the exercise and its next practice step. "
            + next_step(original["account"], pupil, owner, game)
        )
    if destination == "grief_press":
        effects = ((pupil, teacher, (("trust", -2), ("comfort", -1))),)
    elif destination in ("grief_share", "grief_comfort"):
        effects = (
            (pupil, teacher, (("trust", 1), ("comfort", 2))),
            (teacher, pupil, (("trust", 1),)),
        )
    elif destination in ("grief_private", "grief_respect"):
        effects = ((pupil, teacher, (("trust", 1),)),)
    else:
        effects = (
            (pupil, teacher, (("respect", 1),)),
            (teacher, pupil, (("respect", 1),)),
        )
    for first, second, amounts in effects:
        value["changes"][first.ID] = change(first, second, amounts, text)
    value.update(stage="answered", reply=destination, text=text)


def apply(dialogue, scene, block, owner, game):
    meta = block[talk.META]
    if meta.get("lesson_completed") or scene not in ("grief_checkin", *REPLIES):
        return
    speaker, player = dialogue.cat, dialogue.you
    from integration.quarter_moon.acute_boundary import world_lock
    from wilder_worlds_core.leadership_journey import savepoint
    from .assessment_conversation import (
        resolve,
        read as discussions,
        KEY as DISCUSSIONS,
    )

    try:
        if getattr(game, "_ww_weekly_turn_processing", False):
            raise ValueError(
                "Wait for the week to finish before continuing this conversation."
            )
        with world_lock(game), savepoint(owner, game, random):
            account_row = resolve(speaker, player, owner, game, meta["lesson"])
            source = (
                snapshot(account_row, speaker, player, owner, game)
                if account_row is not None
                else None
            )
            if source is None or source != meta["grief_checkin"]:
                raise ValueError(
                    "The people or situation changed. You can review the conversation another time."
                )
            value = existing(source, speaker, player)
            pupil, teacher = (
                owner.all_cats[source[key]] for key in ("learner", "assessor")
            )
            if scene == "grief_checkin":
                if value is None:
                    value = question(source, pupil, teacher, player)
                    if value["disclosed"]:
                        disclosure(source, teacher, pupil, game)
                    store(value, speaker, player)
            else:
                if value is None or scene not in choices(source, value):
                    raise ValueError(
                        "That answer no longer belongs to the current conversation."
                    )
                value = deepcopy(value)
                answer(value, scene, pupil, teacher, player, owner, game)
                store(value, speaker, player)
                for cat in (speaker, player):
                    book = deepcopy(discussions(cat))
                    if book is None:
                        raise ValueError("The completed discussion could not be saved.")
                    book["talks"].append(
                        dict(
                            record=source["record"],
                            tick=news.tick(game),
                            speaker=speaker.ID,
                            listener=player.ID,
                            choice="support",
                        )
                    )
                    history_beginning(cat)[DISCUSSIONS] = book
                from wilder_worlds_core.life_events import brook_record_life
                from scripts.event_class import Single_Event

                text = (
                    str(teacher.name)
                    + " and "
                    + str(pupil.name)
                    + " have a private conversation after their training review. "
                    + value["text"]
                )
                details = dict(
                    private=True,
                    ww_tick=news.tick(game),
                    assessment=source["record"],
                    disclosed=value["disclosed"],
                    reply=scene,
                    changes=value["changes"],
                )
                subjects = [teacher, pupil]
                if value["disclosed"]:
                    details["loss"] = source["loss"]["episode"]
                    subjects.append(owner.all_cats[source["loss"]["cause"]])
                brook_record_life(
                    subjects,
                    game.clan.age,
                    str(game.clan.name),
                    "Assessment check-in",
                    text,
                    details,
                    key="assessment-checkin|" + source["record"],
                    recipients=[teacher.ID, pupil.ID],
                    observers=[teacher.ID, pupil.ID],
                )
                game.cur_events_list.append(
                    Single_Event(
                        escape(text), ["misc", "relation"], [cat.ID for cat in subjects]
                    )
                )
    except (ValueError, TypeError, KeyError) as error:
        block[scene] = [str(error)]
        block.pop(scene + "_choices", None)
        return
    if value["disclosed"]:
        cause = owner.all_cats.get(source["loss"]["cause"])
        cast = dialogue.cat_dict
        if cause is not None and cause not in cast.values():
            index = 0
            while "r_c:" + str(index) in cast:
                index += 1
            cast["r_c:" + str(index)] = cause
    block[scene] = [value["text"]]
    follow = choices(source, value)
    if follow:
        block[scene + "_choices"] = follow
    else:
        block.pop(scene + "_choices", None)
        meta["lesson_completed"] = True
