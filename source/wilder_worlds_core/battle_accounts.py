from copy import deepcopy

from . import social_news as news
from .personal_history import WITNESSES

ROLES = ("actor", "victim", "enemy", "witness")
FIELDS = {"schema", "world", "group", "opponent", "tick", *ROLES, "names", "uid"}
CONFRONTATION = "Battle hesitation and confrontation"
OBSERVATION = "Witnessed battle hesitation"


def history_kind(value):
    return OBSERVATION if value.get("confronted") is False else CONFRONTATION


def publish(context, owner, game):
    value = dict(context)
    value.update(
        schema=3 if "confronted" in context else 2,
        world=str(game.clan.name),
        tick=news.tick(game),
        names={
            context[role]: str(owner.all_cats[context[role]].name) for role in ROLES
        },
    )
    value["uid"] = news.seal(value)
    if not valid(value):
        raise ValueError("The battle account needs its four actual participants.")
    return value


def valid(value):
    if not isinstance(value, dict):
        return False
    fields = FIELDS | {"confronted"} if value.get("schema") == 3 else FIELDS
    if set(value) != fields:
        return False
    if (
        type(value["schema"]) is not int
        or value["schema"] not in (2, 3)
        or value["schema"] == 3
        and type(value["confronted"]) is not bool
        or type(value["tick"]) is not int
        or value["tick"] < 0
        or any(
            not isinstance(value[key], str) or not value[key]
            for key in ("world", "group", "opponent", *ROLES)
        )
        or value["group"] == value["opponent"]
    ):
        return False
    people = [value[role] for role in ROLES]
    return (
        len(set(people)) == 4
        and isinstance(value["names"], dict)
        and set(value["names"]) == set(people)
        and all(isinstance(name, str) and name for name in value["names"].values())
        and value["uid"]
        == news.seal({key: item for key, item in value.items() if key != "uid"})
    )


def recipients(value):
    return (
        [value["witness"]]
        if value.get("confronted") is False
        else [value[key] for key in ("actor", "victim", "witness")]
    )


def matching_row(row, value):
    local = recipients(value)

    kinds = (
        (history_kind(value), CONFRONTATION)
        if value.get("confronted") is False
        else (CONFRONTATION,)
    )
    return (
        isinstance(row, dict)
        and row.get("kind") in kinds
        and row.get("key") == "battle-conduct|" + value["uid"]
        and isinstance(row.get("details"), dict)
        and row["details"].get("ww_tick") == value["tick"]
        and row["details"].get("battle_hesitation") == value
        and row.get(WITNESSES) == dict(schema=1, ids=local)
        and isinstance(row.get("involved"), list)
        and set(row["involved"]) == {value[role] for role in ROLES}
    )


def rows(cat):
    value = (cat.history.beginning or {}).get("brook_life_events", [])
    return value if isinstance(value, list) else []


def shared(value, owner, game):
    if not valid(value) or value["world"] != str(game.clan.name):
        return False
    if not 0 <= news.tick(game) - value["tick"] <= news.MAX_NEWS_AGE:
        return False
    people = [owner.all_cats.get(value[role]) for role in ROLES]
    if any(cat is None or getattr(cat, "faded", False) for cat in people):
        return False

    return all(
        any(matching_row(row, value) for row in rows(owner.all_cats[identifier]))
        for identifier in recipients(value)
    )


def confidences(speaker, player, owner, game):
    if not news.confides(speaker, player):
        return []
    result = []
    seen = set()
    for row in reversed(rows(speaker)):
        details = row.get("details", {}) if isinstance(row, dict) else {}
        value = details.get("battle_hesitation") if isinstance(details, dict) else None
        if not valid(value) or value["uid"] in seen or not matching_row(row, value):
            continue
        seen.add(value["uid"])
        if not shared(value, owner, game):
            continue
        local = recipients(value)
        if speaker.ID not in local or player.ID in local:
            continue
        names = {role: str(owner.all_cats[value[role]].name) for role in ROLES}
        if speaker.ID == value["witness"]:
            statement = (
                "I saw "
                + names["actor"]
                + " hesitate while "
                + names["victim"]
                + " fought "
                + names["enemy"]
                + (
                    ". I kept what I saw to myself at the time."
                    if value.get("confronted") is False
                    else ". Once the fighting eased, I confronted "
                    + names["actor"]
                    + " about leaving "
                    + names["victim"]
                    + " without help."
                )
            )
            explanation = "I witnessed that moment in the battle myself. I do not know why they hesitated."
            firsthand = True
            chain = []
        elif speaker.ID == value["victim"]:
            statement = (
                "I was fighting "
                + names["enemy"]
                + ". Afterward, "
                + names["witness"]
                + " told me that "
                + names["actor"]
                + " had hesitated to help."
            )
            explanation = (
                "I heard "
                + names["witness"]
                + " confront "
                + names["actor"]
                + ". I was busy fighting, so I cannot claim to have seen everything they saw."
            )
            firsthand = False
            chain = [value["witness"]]
        else:
            statement = (
                names["witness"]
                + " confronted me after the fighting, saying I hesitated while "
                + names["victim"]
                + " fought "
                + names["enemy"]
                + "."
            )
            explanation = (
                "I heard the concern from "
                + names["witness"]
                + " directly. Their observation alone does not establish what I intended."
            )
            firsthand = False
            chain = [value["witness"]]
        statement += " I would rather discuss this quietly. Hesitation alone does not prove an intention to hurt someone."
        origin = dict(
            kind="battle_conduct",
            world=value["world"],
            incident=value["uid"],
            speaker=speaker.ID,
        )
        fact = dict(
            schema=1,
            uid=news.seal(origin),
            origin=origin,
            world=value["world"],
            kind="confidence",
            private=True,
            tick=value["tick"],
            actors=[value[role] for role in ROLES],
            title="A private account of the battle",
            statement=statement,
            source_text=explanation,
            chain=chain,
            firsthand=firsthand,
            topic="conduct_observation",
            subject=value["actor"],
            action_witnesses=[value["witness"]],
            account_hearers=[]
            if value.get("confronted") is False
            else [value["actor"], value["victim"]],
            incident=deepcopy(value),
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result
