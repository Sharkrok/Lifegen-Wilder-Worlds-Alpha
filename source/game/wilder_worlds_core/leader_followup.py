from copy import deepcopy
from html import escape
from math import isfinite
import random

from . import clan_focus, leader_counsel_facts as facts, social_news as news
from .hearing_jurisdiction import current_group
from .medicine_den_work import staff
from .medicine_knowledge import transaction
from .recovery_moments import conditions, present
from .services import history_beginning, rank

WINDOW = 4
META = "ww_office_followup"


def valid(row, parent):
    if (
        not isinstance(row, dict)
        or set(row) != {"source", "text", "reply", "reply_text", "changes"}
        or not isinstance(row["text"], str)
        or not row["text"]
        or row["reply"] not in (None, "understood", "concern")
        or not isinstance(row["reply_text"], str)
        or not isinstance(row["changes"], dict)
        or (row["reply"] is None) != (row["reply_text"] == "")
        or not isinstance(row["source"], dict)
    ):
        return False
    source = row["source"]
    prior = parent["source"]
    if (
        set(source)
        != {
            "schema",
            "previous",
            "decision",
            "world",
            "group",
            "tick",
            "actor",
            "kind",
            "issuer",
            "reporter",
            "crew",
            "patients",
            "food",
            "priority",
            "names",
            "uid",
        }
        or type(source["schema"]) is not int
        or source["schema"] != 1
        or parent.get("stage") != "decided"
        or source["previous"] != prior["uid"]
        or source["decision"] != news.seal(parent["decision"])
        or any(
            source[key] != prior[key]
            for key in ("world", "group", "actor", "kind", "issuer", "reporter", "crew")
        )
        or type(source["tick"]) is not int
        or not 1 <= source["tick"] - prior["tick"] <= WINDOW
        or not isinstance(source["patients"], list)
        or not isinstance(source["names"], dict)
        or not isinstance(source["priority"], dict)
        or set(source["priority"]) != {"code", "label"}
        or not isinstance(source["priority"]["code"], str)
        or source["priority"]["code"] not in clan_focus.CODES
        or not isinstance(source["priority"]["label"], str)
        or not source["priority"]["label"]
    ):
        return False
    people = []
    for patient in source["patients"]:
        if (
            not isinstance(patient, dict)
            or set(patient) != {"cat", "available", "conditions"}
            or not isinstance(patient["cat"], str)
            or type(patient["available"]) is not bool
            or not isinstance(patient["conditions"], list)
            or not patient["available"]
            and patient["conditions"]
        ):
            return False
        people.append(patient["cat"])
        for condition in patient["conditions"]:
            if (
                not isinstance(condition, dict)
                or set(condition) != {"kind", "name", "severity", "onset"}
                or condition["kind"] not in ("illness", "injury")
                or any(
                    not isinstance(condition[key], str) or not condition[key]
                    for key in ("name", "severity")
                )
                or condition["onset"] is not None
                and (
                    type(condition["onset"]) is not int
                    or not 0 <= condition["onset"] <= source["tick"]
                )
            ):
                return False
    if (
        len(set(people)) != len(people)
        or set(people) != {p["cat"] for p in prior["patients"]}
        or set(source["names"]) != {*source["crew"], *people}
        or any(
            not isinstance(name, str) or not name for name in source["names"].values()
        )
    ):
        return False
    supply = source["food"]
    if supply is not None:
        if (
            not isinstance(supply, dict)
            or set(supply) != {"stock", "weekly_need", "short"}
            or any(
                type(supply[key]) not in (int, float)
                or not isfinite(supply[key])
                or supply[key] < 0
                for key in ("stock", "weekly_need")
            )
            or type(supply["short"]) is not bool
            or supply["short"] != (supply["stock"] < supply["weekly_need"])
        ):
            return False
    elif source["kind"] == "food":
        return False
    return source["uid"] == news.seal(
        {key: value for key, value in source.items() if key != "uid"}
    )


def company(row, owner, game):

    from .leader_counsel import require

    prior = row["source"]
    actor = game.clan.your_cat
    now = news.tick(game)
    require(
        row["stage"] == "decided" and 1 <= now - prior["tick"] <= WINDOW,
        "Follow up after a week has passed, while this concern is still recent.",
    )
    require(
        all(item["source"]["tick"] <= now for item in row.get("followups", [])),
        "The saved follow-up history is ahead of this week; its original records are preserved.",
    )
    require(
        prior["actor"] == actor.ID
        and prior["world"] == str(game.clan.name)
        and prior["group"] == current_group(actor, game.clan),
        "This concern belongs to another character or Clan.",
    )
    require(
        all(
            present(owner.all_cats.get(i), owner, game)
            and current_group(owner.all_cats[i], game.clan) == prior["group"]
            and not owner.all_cats[i].status.is_shunned(prior["group"])
            for i in prior["crew"]
        ),
        "The cats involved need to be available in camp for a follow-up conversation.",
    )
    issuer = owner.all_cats[prior["issuer"]]
    reporter = owner.all_cats[prior["reporter"]]
    require(
        clan_focus.authority(owner, game, issuer) is not None,
        "The official who made this decision no longer holds this Clan office.",
    )
    if prior["kind"] == "care":
        require(
            reporter in staff(owner, game) and rank(reporter) == "medicine cat",
            "The original healer needs to be available and fit for current casework.",
        )
        require(
            actor is reporter or clan_focus.authority(owner, game) is not None,
            "Current private case reports are for the healer and this Clan’s officers.",
        )
    return actor, issuer, reporter


def proposal(row, owner, game):
    from .leader_counsel import require, priority_label

    actor, issuer, reporter = company(row, owner, game)
    now = news.tick(game)
    require(
        not any(item["source"]["tick"] == now for item in row.get("followups", [])),
        "You have already heard an update on this concern this week.",
    )
    prior = row["source"]
    patients = []
    names = {i: str(owner.all_cats[i].name) for i in prior["crew"]}
    for earlier in prior["patients"]:
        cat = owner.all_cats.get(earlier["cat"])
        available = (
            present(cat, owner, game)
            and current_group(cat, game.clan) == prior["group"]
        )
        patients.append(
            dict(
                cat=earlier["cat"],
                available=available,
                conditions=conditions(cat) if available else [],
            )
        )
        names[earlier["cat"]] = (
            str(cat.name) if available else prior["names"][earlier["cat"]]
        )
    supply = facts.food(owner, game)
    require(
        prior["kind"] != "food" or supply is not None,
        "The food-supply mechanic is unavailable; the earlier report remains remembered.",
    )
    focus = clan_focus.read(game)
    source = dict(
        schema=1,
        previous=prior["uid"],
        decision=news.seal(row["decision"]),
        world=prior["world"],
        group=prior["group"],
        tick=now,
        actor=actor.ID,
        kind=prior["kind"],
        issuer=issuer.ID,
        reporter=reporter.ID,
        crew=list(prior["crew"]),
        patients=patients,
        food=supply,
        priority=dict(code=focus["code"], label=priority_label(focus, game)),
        names=names,
    )
    source["uid"] = news.seal(source)
    return source


def narrative(row, source):
    prior = row["source"]
    names = source["names"]
    issuer = names[source["issuer"]]
    reporter = names[source["reporter"]]
    original = row["decision"]["after_label"]
    text = f"You return to the discussion in which {prior['names'][prior['issuer']]} set or confirmed {original} as the Clan’s priority. "
    if source["kind"] == "care":
        text += (
            "You bring a fresh case report to " + issuer + ". "
            if source["reporter"] == source["actor"]
            else reporter
            + " gives a current report on the patients from your earlier discussion. "
        )
        for patient in source["patients"]:
            name = names[patient["cat"]]
            if not patient["available"]:
                text += (
                    name
                    + " is not here for a bedside check, so the healer cannot give a fresh bedside report about them today. "
                )
                continue
            if not patient["conditions"]:
                text += name + " has no active illness or injury on the current check. "
                continue
            text += (
                name
                + " currently needs care for "
                + ", ".join(
                    c["name"] + " (" + c["severity"] + ")"
                    for c in patient["conditions"]
                )
                + ". "
            )
            old = next(
                p["conditions"] for p in prior["patients"] if p["cat"] == patient["cat"]
            )
            same = [
                c["name"]
                for c in patient["conditions"]
                if type(c["onset"]) is int
                and any(
                    c["kind"] == o["kind"]
                    and c["name"] == o["name"]
                    and c["onset"] == o.get("onset")
                    for o in old
                )
            ]
            if same:
                text += (
                    "The earlier episode of " + ", ".join(same) + " remains active. "
                )
    else:
        before = prior["food"]
        after = source["food"]
        text += f"You review the food pile together. Its food value was {before['stock']:g} at the earlier discussion; it is now {after['stock']:g}. "
        text += f"The current estimated weekly ration is {after['weekly_need']:g}. "
        text += (
            "There is still a shortfall to plan for. "
            if after["short"] and before["short"]
            else "The current pile can cover that estimated ration, although further hunting will still be needed. "
            if not after["short"]
            else "The current pile falls short of that estimated ration. "
        )
    if (
        source["kind"] == "care"
        and source["food"] is not None
        and source["food"]["short"]
    ):
        text += "The food pile also falls short of the next estimated weekly ration, so feeding the Clan still needs attention. "
    text += "The Clan’s current priority is " + source["priority"]["label"] + ". "
    text += "The discussion turns to what the Clan needs now."
    return text


def hear(owner, game, key, shown):
    from integration.quarter_moon.acute_boundary import world_lock
    from .leader_counsel import read, require, KEY
    from .life_events import brook_record_life
    from .personal_knowledge import learn
    from scripts.event_class import Single_Event

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        book = read(actor)
        row = next((r for r in book["cases"] if r["key"] == key), None)
        require(row is not None, "Choose an actual recorded decision to follow up.")
        current = proposal(row, owner, game)
        require(
            current == shown,
            "The company or current needs changed. Review the available update again.",
        )
        text = narrative(row, current)
        update = dict(source=current, text=text, reply=None, reply_text="", changes={})
        require(
            valid(update, row),
            "The follow-up source needs review; the earlier decision is preserved.",
        )
        for identifier in current["crew"]:
            for patient in current["patients"]:
                if not patient["available"] or not patient["conditions"]:
                    continue
                topics = [
                    "care-observation:" + c["kind"] + ":" + c["name"]
                    for c in patient["conditions"]
                ]
                require(
                    learn(
                        owner.all_cats[identifier],
                        topics,
                        game.clan.age,
                        "office-followup:" + current["uid"] + "|" + patient["cat"],
                        dict(
                            method="personally heard a healer’s follow-up report",
                            tick=current["tick"],
                            reporter=current["reporter"],
                            patient=patient["cat"],
                            conditions=deepcopy(patient["conditions"]),
                        ),
                        preserve_history=True,
                    ),
                    "The personally heard follow-up could not be retained.",
                )
        row.setdefault("followups", []).append(update)
        history_beginning(actor)[KEY] = book
        people = [owner.all_cats[i] for i in current["crew"]]
        brook_record_life(
            people,
            game.clan.age,
            "Leader’s den",
            "Clan-priority follow-up",
            text,
            dict(
                private=True, ww_tick=current["tick"], office_followup=deepcopy(current)
            ),
            key="office-followup|" + current["uid"],
            recipients=current["crew"],
            observers=current["crew"],
        )
        event = Single_Event(
            escape(text),
            ["health"] if current["kind"] == "care" else ["misc"],
            list(current["names"]),
        )
        event._ww_event_unknown_fields = {
            META: dict(source=current["uid"], actor=actor.ID)
        }
        game.cur_events_list.append(event)
        return deepcopy(update)


def replies(update):
    source = update["source"]
    concern = (
        any(p["available"] and p["conditions"] for p in source["patients"])
        or source["food"] is not None
        and source["food"]["short"]
    )
    return (
        [("understood", "Acknowledge the update"), ("concern", "Explain your concern")]
        if concern
        else [
            ("understood", "Acknowledge the update"),
            ("concern", "Ask to keep watching the situation"),
        ]
    )


def reply(owner, game, key, uid, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from .leader_counsel import read, require, KEY
    from .leadership_journey import change
    from .life_events import brook_record_life
    from scripts.event_class import Single_Event

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        book = read(actor)
        row = next((r for r in book["cases"] if r["key"] == key), None)
        require(
            row is not None and row.get("followups"),
            "Hear the actual update before answering it.",
        )
        update = row["followups"][-1]
        source = update["source"]
        require(
            source["uid"] == uid
            and source["tick"] == news.tick(game)
            and update["reply"] is None,
            "This update has already been answered, or its conversation is no longer current.",
        )
        company(row, owner, game)
        require(
            choice in {key for key, label in replies(update)},
            "Choose one of the replies shown.",
        )
        concern = replies(update)[1][1] == "Explain your concern"
        text = (
            "You acknowledge the update and what still needs attention."
            if choice == "understood"
            else "You explain why the current care or food needs still worry you."
            if concern
            else "You ask to keep checking the situation and bring back any further information."
        )
        effects = {}
        for identifier in source["crew"]:
            if identifier == actor.ID:
                continue
            other = owner.all_cats[identifier]
            edge = other.relationships.get(actor.ID)
            receptive = getattr(edge, "trust", 0) >= 0 and str(
                other.personality.trait
            ) not in ("cold", "arrogant", "bloodthirsty", "vengeful")
            delta = (
                (("respect", 1),)
                if choice == "understood"
                else (("trust", 1 if receptive else -1),)
            )
            effects[identifier] = dict(
                actor=change(actor, other, (("respect", 1),), text),
                other=change(other, actor, delta, text),
            )
        update.update(reply=choice, reply_text=text, changes=effects)
        history_beginning(actor)[KEY] = book
        people = [owner.all_cats[i] for i in source["crew"]]
        brook_record_life(
            people,
            game.clan.age,
            "Leader’s den",
            "Clan-priority follow-up reply",
            text,
            dict(
                private=True,
                ww_tick=source["tick"],
                office_followup=uid,
                reply=choice,
                relationship_changes=effects,
            ),
            key="office-followup-reply|" + uid,
            recipients=source["crew"],
            observers=source["crew"],
        )
        for index, event in enumerate(game.cur_events_list):
            metadata = getattr(event, "_ww_event_unknown_fields", {}) or {}
            if isinstance(metadata, dict) and metadata.get(META) == dict(
                source=uid, actor=actor.ID
            ):
                replacement = Single_Event(
                    escape(update["text"] + "\n\n" + text),
                    list(dict.fromkeys([*event.types, "relation"])),
                    event.cats_involved,
                )
                replacement._ww_event_unknown_fields = deepcopy(metadata)
                game.cur_events_list[index] = replacement
                break
        else:
            game.cur_events_list.append(
                Single_Event(escape(text), ["relation"], source["crew"])
            )
        return deepcopy(update)
