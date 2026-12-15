from copy import copy, deepcopy
from html import escape
import random

from . import social_news as news
from .services import history_beginning, rank


def require(condition, message):
    from .recovery_moments import require as check

    check(condition, message)


def model(fact, speaker, actor, owner, game, *, quiet):

    from .social_news_ui import conversation, META

    block = conversation(fact, speaker=speaker, player=actor, owner=owner, game=game)
    result = []
    for item in block["intro_choices"].values():
        scene = item["next_scene"]
        if scene not in (*block[META]["replies"], *block[META].get("questions", ())):
            continue
        context = block[META].get("reply_contexts", {}).get(scene)
        if context is not None and not quiet:
            continue
        amounts = {}
        for effect in block.get(scene + "_scene_effects", {}).get("relationships", []):
            require(
                effect["cats_from"] == ["t_c"]
                and effect["cats_to"] == ["y_c"]
                and effect.get("mutual") is True,
                "This conversation response needs review before it can be used at your nest.",
            )
            for field in effect["values"]:
                amounts[field] = amounts.get(field, 0) + effect["amount"]
        result.append(
            dict(
                id=scene,
                label="I need to rest now." if scene == "think" else item["text"],
                text="Of course. Rest for now."
                if scene == "think"
                else " ".join(block[scene]),
                effects=amounts,
                context=deepcopy(context),
            )
        )
    require(bool(result), "There is no suitable response available for this account.")
    return result


def begin(proposal, actor, speaker, owner, game):
    fact = proposal["facts"]["news"]
    require(
        not fact["private"],
        "A private confidence needs a private conversation, rather than a camp-news request.",
    )
    replies = model(
        fact,
        speaker,
        actor,
        owner,
        game,
        quiet=proposal["facts"]["visitation"]["access"] == "quiet",
    )
    try:
        heard = news.heard(speaker, actor, owner, game, fact)
    except ValueError as error:
        from .recovery_moments import RecoveryError

        raise RecoveryError(
            "The account could not be recorded. Its original source has been preserved."
        ) from error
    require(
        heard, "That news is no longer available to share. Reopen your recovery time."
    )
    immutable = dict(
        schema=2,
        speaker=speaker.ID,
        listener=actor.ID,
        heard_tick=news.tick(game),
        conversation=news.conversation_id(speaker, actor, game, fact),
        news_uid=fact["uid"],
        source_contract=news.seal(fact),
        replies=replies,
    )
    return dict(
        immutable, contract=news.seal(immutable), state="awaiting_reply", reply=None
    )


def validate(row):
    value = row.get("dialogue")
    if value is None:
        return
    require(
        isinstance(value, dict)
        and set(value)
        == {
            "schema",
            "speaker",
            "listener",
            "heard_tick",
            "conversation",
            "news_uid",
            "source_contract",
            "replies",
            "contract",
            "state",
            "reply",
        },
        "A saved bedside conversation needs review.",
    )
    immutable = {
        key: item
        for key, item in value.items()
        if key not in ("contract", "state", "reply")
    }
    fact = row["facts"].get("news")
    people = row["participants"]
    require(
        type(value["schema"]) is int
        and value["schema"] in (1, 2)
        and row["kind"] in ("visit", "care")
        and len(people) >= 2
        and value["listener"] == people[0]
        and value["speaker"] == people[1]
        and value["listener"] != value["speaker"]
        and value["heard_tick"] == row["tick"]
        and value["conversation"]
        == f"{row['tick']}|{value['speaker']}|{value['listener']}|{value['news_uid']}"
        and isinstance(fact, dict)
        and fact.get("uid") == value["news_uid"]
        and fact.get("private") is False
        and value["source_contract"] == news.seal(fact)
        and value["contract"] == news.seal(immutable)
        and value["state"] in ("awaiting_reply", "answered")
        and isinstance(value["replies"], list)
        and 1 <= len(value["replies"]) <= 4,
        "The source of a saved bedside conversation needs review.",
    )
    seen = set()
    for item in value["replies"]:
        require(
            isinstance(item, dict)
            and set(item) == {"id", "label", "text", "effects", "context"}
            and all(
                isinstance(item.get(key), str) and item[key]
                for key in ("id", "label", "text")
            )
            and item["id"] not in seen
            and isinstance(item["effects"], dict)
            and all(
                field in ("like", "trust", "comfort", "respect")
                and type(amount) is int
                and -3 <= amount <= 3
                for field, amount in item["effects"].items()
            )
            and (item["context"] is None or isinstance(item["context"], dict)),
            "A saved bedside response needs review.",
        )
        seen.add(item["id"])
    require(
        value["reply"] is None
        if value["state"] == "awaiting_reply"
        else value["reply"] in seen,
        "The saved bedside reply does not match its conversation.",
    )


def proof(row, actor, speaker):
    value = row["dialogue"]
    fact = row["facts"]["news"]
    records = [news.memory(cat, value["conversation"]) for cat in (actor, speaker)]
    require(
        all(
            record is not None
            and record.get("speaker") == speaker.ID
            and record.get("listener") == actor.ID
            and record.get("tick") == row["tick"]
            and record.get("fact") == fact
            and record.get("reply") is None
            for record in records
        ),
        "The personally heard account no longer matches this conversation. Its records were preserved.",
    )


def choices(row, owner, game):
    validate(row)
    value = row.get("dialogue")
    if (
        value is None
        or value["state"] != "awaiting_reply"
        or row["tick"] != news.tick(game)
    ):
        return []
    from . import recovery_moments as life
    from .hearing_jurisdiction import current_group

    actor = game.clan.your_cat
    speaker = owner.all_cats.get(value["speaker"])
    if (
        actor.ID != value["listener"]
        or not life.present(actor, owner, game)
        or not life.available(speaker, actor, owner, game)
        or current_group(actor, game.clan) != row["group"]
        or not news.eligible(speaker, actor, owner, game)
    ):
        return []
    proof(row, actor, speaker)
    permission = row["facts"]["visitation"].get("doctor")
    doctor = owner.all_cats.get(permission)
    if (
        doctor is None
        or rank(doctor) != "medicine cat"
        or not life.available(doctor, actor, owner, game)
    ):
        doctor = None
    quiet = (
        life.visitor_access(actor, doctor, life.conditions(actor))["access"] == "quiet"
    )
    result = []
    receipt = news.memory(actor, value["conversation"])
    for item in value["replies"]:
        if (
            value["schema"] >= 2
            and item["id"] == "source"
            and "source" in receipt.get("questions", ())
        ):
            continue
        if item["context"] is not None:
            from .milestone_replies import valid

            if not quiet or not valid(
                item["context"], row["facts"]["news"], speaker, actor, owner, game
            ):
                continue
        result.append(deepcopy(item))
    return result


def continuation(row, owner, game, *, available=None):
    value = row.get("dialogue")
    if value is None:
        return ""
    if value["state"] == "answered":
        return "You have answered this account."
    if row["tick"] != news.tick(game):
        return "The conversation ended without a recorded reply. You still remember what you heard."
    if available is None:
        available = bool(choices(row, owner, game))
    if available and value["schema"] >= 2:
        receipt = news.memory(game.clan.your_cat, value["conversation"])
        if receipt is not None and "source" in receipt.get("questions", ()):
            return "You have asked how they learned the news. You can still answer the account or settle back to rest."
    return (
        "You can answer what you have just heard, ask about its source or settle back to rest."
        if available
        else "The speaker is not available to continue this conversation now. You still remember what you heard."
    )


def publish(game, previous, updated, response):

    from scripts.event_class import Single_Event

    candidates = [
        (index, event)
        for index, event in enumerate(game.cur_events_list)
        if event.text == escape(previous["text"])
        and event.cats_involved == previous["participants"]
    ]
    if len(candidates) == 1:
        index, event = candidates[0]
        replacement = copy(event)
        replacement.text = escape(updated["text"])
        if any(updated["changes"].values()):
            replacement.types = list(dict.fromkeys([*event.types, "relation"]))
        game.cur_events_list[index] = replacement
    else:
        game.cur_events_list.append(
            Single_Event(
                escape(response),
                ["health", "relation"]
                if any(updated["changes"].values())
                else ["health"],
                updated["participants"],
            )
        )


def answer(owner, game, expected, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from .medicine_knowledge import transaction
    from . import recovery_moments as life
    from .leadership_journey import change
    from .life_events import brook_record_life

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        book = life.read(actor)
        current = next(
            (
                row
                for row in book["moments"]
                if row["tick"] == expected["tick"] and row["kind"] == expected["kind"]
            ),
            None,
        )
        require(
            current == expected,
            "This conversation has changed. Reopen your recovery time before replying.",
        )
        selected = next(
            (item for item in choices(current, owner, game) if item["id"] == choice),
            None,
        )
        require(
            selected is not None,
            "That response is no longer available. Reopen your recovery time.",
        )
        value = current["dialogue"]
        speaker = owner.all_cats[value["speaker"]]
        asking = value["schema"] >= 2 and choice == "source"
        recorded = (
            news.question(speaker, actor, game, current["facts"]["news"], choice)
            if asking
            else news.reply(
                speaker,
                actor,
                game,
                current["facts"]["news"],
                choice,
                context=selected["context"],
            )
        )
        require(
            recorded,
            "Your response could not be recorded. The original account was preserved.",
        )
        response = (
            selected["text"]
            if selected["context"] is not None
            else f"You say to {speaker.name}: “{selected['label']}” {speaker.name} replies: “{selected['text']}”"
        )
        previous = deepcopy(current)
        current["text"] += " " + response
        current["choice"] += " → " + selected["label"]
        if selected["effects"]:
            for first, second in ((actor, speaker), (speaker, actor)):
                actual = change(
                    first, second, tuple(selected["effects"].items()), response
                )
                retained = current["changes"].setdefault(first.ID, {})
                for field, amount in actual.items():
                    retained[field] = retained.get(field, 0) + amount
        if not asking:
            value.update(state="answered", reply=choice)
        history_beginning(actor)[life.KEY] = book
        brook_record_life(
            [owner.all_cats[i] for i in current["participants"]],
            game.clan.age,
            "Your resting place",
            "Recovery conversation reply",
            response,
            dict(
                private=True,
                ww_tick=current["tick"],
                conversation=value["conversation"],
                heard_news=value["news_uid"],
                relationship_changes=deepcopy(current["changes"]),
            ),
            key=f"recovery-moment|{actor.ID}|{current['tick']}|{current['kind']}|"
            + ("question_source" if asking else "reply"),
            recipients=[actor.ID],
            observers=[actor.ID],
        )
        publish(game, previous, current, response)
        return deepcopy(current)
