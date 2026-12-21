from copy import deepcopy
from . import social_news as news
from .hearing_jurisdiction import current_group
from .services import rank

KEY = "ww_completed_ceremonies"
ROLES = frozenset(
    (
        "apprentice",
        "medicine cat apprentice",
        "mediator apprentice",
        "queen apprentice",
        "queen's apprentice",
        "warrior",
        "medicine cat",
        "mediator",
        "queen",
        "elder",
    )
)


def read(cat):
    beginning = news.history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        return None
    return value


def valid(row):
    if (
        not isinstance(row, dict)
        or not isinstance(row.get("origin"), dict)
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in ("id", "name", "old_name")
        )
    ):
        return False
    origin = row["origin"]
    return (
        set(origin)
        == {
            "world",
            "group",
            "subject",
            "previous",
            "role",
            "tick",
            "ceremony",
            "source_contract",
        }
        and all(
            isinstance(origin.get(key), str) and origin[key]
            for key in origin
            if key != "tick"
        )
        and origin["role"] in ROLES
        and origin["role"] != origin["previous"]
        and type(origin["tick"]) is int
        and origin["tick"] >= 0
        and row["id"] == news.seal(origin)
    )


def audience(subject, event, owner, game, absence):
    from .player_ceremonies import available
    from .event_records import at_meeting


    listed = getattr(event, "cats_involved", ())
    if (
        not isinstance(listed, (list, tuple))
        or subject.ID not in listed
        or subject.dead
    ):
        return []
    people = dict.fromkeys(i for i in listed if isinstance(i, str) and i)
    if absence:
        people[absence["doctor"]] = None
        for item in absence["absentees"]:
            people.pop(item["cat"], None)
    attendees = [
        identifier for identifier in people
        if identifier == subject.ID or available(owner.all_cats.get(identifier), subject, owner, game)
    ]
    viewer = at_meeting(game, current_group(subject, game.clan))
    if viewer is not None and viewer.ID not in attendees:
        attendees.append(viewer.ID)
    return attendees


def witnesses(row):
    people = row.get("attendees")
    if (
        not isinstance(people, list)
        or any(not isinstance(i, str) or not i for i in people)
        or row["origin"]["subject"] not in people
        or len(set(people)) != len(people)
        or row.get("attendance_id") != news.seal([row["id"], people])
    ):
        return []
    return list(people)


def attended(player, fact):
    if player.ID in (fact.get("witnesses") or ()):
        return True


    from .player_ceremonies import HISTORY

    origin = fact.get("origin")
    if not isinstance(origin, dict) or "apprentice" not in str(origin.get("role", "")):
        return False
    saved = (news.history(player) or {}).get(HISTORY)
    if (
        not isinstance(saved, dict)
        or saved.get("schema") != 1
        or not isinstance(saved.get("records"), list)
    ):
        return False
    for receipt in reversed(saved["records"]):
        scene = receipt.get("origin") if isinstance(receipt, dict) else None
        if (
            isinstance(scene, dict)
            and scene.get("phase") == "mentor_appointment"
            and scene.get("viewer") == player.ID
            and all(k in origin and scene.get(k) == origin[k] for k in ("world", "group", "subject", "tick", "role"))
            and isinstance(scene.get("attendees"), list)
            and player.ID in scene["attendees"]
            and origin["subject"] in scene["attendees"]
            and receipt.get("id") == news.seal(scene)
        ):
            return True
    return False


def record(
    cat,
    previous,
    old_name,
    identifier,
    templates,
    owner,
    game,
    *,
    event=None,
    participants=(),
    observers=(),
):

    group = current_group(cat, game.clan)
    role = rank(cat)
    previous = str(getattr(previous, "value", previous))
    if (
        owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or group is None
        or role not in ROLES
        or previous == role
        or identifier not in templates
    ):
        return False
    value = read(cat)
    if value is None or any(not valid(row) for row in value["records"]):
        return False
    origin = dict(
        world=str(game.clan.name),
        group=group,
        subject=cat.ID,
        previous=previous,
        role=role,
        tick=news.tick(game),
        ceremony=identifier,
        source_contract=news.seal(templates[identifier]),
    )
    identifier = news.seal(origin)
    if any(row["id"] == identifier for row in value["records"]):
        return False
    from . import ceremony_absences

    absence = ceremony_absences.snapshot(cat, owner, game, event)
    row = dict(id=identifier, origin=origin, name=str(cat.name), old_name=old_name)
    if absence is not None:
        row["announced_absences"] = absence
    people = audience(cat, event, owner, game, absence)
    if event is not None:
        from .personal_feed import ATTENDANCE

        fields = dict(getattr(event, "_ww_event_unknown_fields", {}) or {})
        fields[ATTENDANCE] = list(people)
        event._ww_event_unknown_fields = fields
    if people:
        row["attendees"] = people
        row["attendance_id"] = news.seal([identifier, people])
    updated = deepcopy(value)
    updated["records"].append(row)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = updated
    if absence is not None:
        ceremony_absences.annotate(event, absence, cat, game.clan.your_cat)
    from .remembrance import ceremony_moment

    ceremony_moment(cat, row, event, (cat, *participants), owner, game)
    return True


def facts(speaker, owner, game):
    value = read(speaker)
    if value is None:
        return []
    result = []
    for row in value["records"]:
        if not valid(row):
            continue
        origin = row["origin"]
        when = origin["tick"]
        role = origin["role"]
        if (
            origin["world"] != str(game.clan.name)
            or origin["subject"] != speaker.ID
            or not 0 <= news.tick(game) - when <= news.MAX_NEWS_AGE
        ):
            continue
        current = rank(speaker) == role
        title = ("an " if role[0] in "aeiou" else "a ") + role
        if role == "elder":
            words = "I've moved into the elders' den." if current else "That was when I retired."
            feeling = "I think it'll take me a while to get used to the elders' den."
        else:
            words = f"I'm {title} now!" if current else f"That's when I became {title}."
            if role == "warrior":
                feeling = "I kept my head up, but my paws were shaking."
            elif "apprentice" in role:
                feeling = "I was so excited I could hardly keep my paws still."
            else:
                feeling = "It didn't feel real until I heard my name."
        source = dict(kind="ceremony", **origin)
        promotion = words
        actors = [speaker.ID]
        from . import ceremony_absences

        absence = row.get("announced_absences")
        if (
            ceremony_absences.valid(absence, speaker, owner, game)
            and absence["tick"] == when
            and absence["group"] == origin["group"]
        ):
            source["absence_contract"] = absence["contract"]
            words += " " + ceremony_absences.text(absence, first_person=True)
            actors += [
                absence["doctor"],
                *(item["cat"] for item in absence["absentees"]),
            ]
        fact = dict(
            schema=1,
            uid=news.seal(source),
            origin=source,
            world=str(game.clan.name),
            kind="ceremony",
            private=False,
            tick=when,
            actors=list(dict.fromkeys(actors)),
            title=row["name"] + "’s ceremony",
            statement=words,
            source_text=feeling,
            promotion=promotion,
            witnesses=witnesses(row),
            chain=[],
            firsthand=True,
            topic="role",
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def retell(item, source, speaker, owner, game):
    from .camp_news import heard_chain

    chain = item["chain"]
    subject = owner.all_cats[chain[0]]
    if (
        item["origin"].get("subject") != subject.ID
        or not heard_chain(item, source, speaker, owner)
    ):
        return False
    original = next(
        (row for row in facts(subject, owner, game) if row["uid"] == item["uid"]),
        None,
    )
    if original is None:
        return False


    role = original["origin"]["role"]
    teller = owner.all_cats[chain[-1]]
    title = ("an " if role[0] in "aeiou" else "a ") + role
    item["statement"] = (
        f"{subject.name} retired." if role == "elder"
        else f"{subject.name} became {title}."
    )
    if len(chain) == 1:
        item["source_text"] = f"{subject.name} told me."
    elif len(chain) == 2:
        item["source_text"] = f"{teller.name} told me. They heard it from {subject.name}."
    else:
        item["source_text"] = f"I heard it from {teller.name}."
    item.pop("promotion", None)
    item["actors"] = [subject.ID]
    item["witnesses"] = original["witnesses"]
    return True
