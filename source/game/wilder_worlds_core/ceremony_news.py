from copy import deepcopy
import re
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

    # The event also names cats being remembered and family in the medicine den.
    # Capture who was there now. Later on they may have moved or recovered.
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
    if viewer is not None and viewer.ID not in attendees and available(viewer, subject, owner, game):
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
    # A new mentor sees a separate scene. The current mentor field can change
    # before these cats talk, so use the participants saved with that scene.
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


def ceremony_detail(cat, role, people, owner, game, original=""):
    """Only name cats who actually heard the ceremony."""
    from html import escape

    name = escape(str(cat.name))
    skills = getattr(cat, "skills", None)
    trained = {getattr(getattr(skill, "path", None), "name", None)
               for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None))
               if skill and not getattr(skill, "interest_only", False)}
    if role == "warrior":
        for path, phrase in (
            ("STEALTH", "quiet paws get a louder welcome than anyone expected"),
            ("HUNTER", "hunting companions raise their voices first"),
            ("FIGHTER", "sparring partners drum their paws against the earth"),
            ("AMBUSHER", "denmates joke that this is the first time they have heard their friend coming"),
            ("TRACKER", "patrolmates remember how many times their friend found the safest trail home"),
            ("NAVIGATOR", "patrolmates call out with particular pride after so many journeys together"),
            ("GUARDIAN", "denmates thank their friend for all the nights spent watching over camp"),
            ("CLIMBER", "training companions remind each other how far their friend has come since the first shaky climb"),
            ("RUNNER", "fellow apprentices cheer as loudly as they once called during races through the clearing"),
            ("CAMP", "denmates remember every rainy night their friend helped keep the bedding dry"),
            ("TEACHER", "younger cats cheer, remembering the patience shown to them"),
        ):
            if path in trained:
                return f"{name}’s {phrase}."
    if "apprentice" in role:
        from .litter_apprentices import named_parents
        parents = [owner.all_cats.get(identifier) for identifier in named_parents(cat)
                   if identifier in people] if hasattr(cat, "adoptive_parents") else []
        close_parent = next((parent for parent in parents if parent is not None
                             and not parent.dead and getattr(getattr(cat, "relationships", {}).get(parent.ID), "trust", 0) >= 25), None)
        if close_parent is not None:
            from dialogue.voices import temperament
            parent_name = escape(str(close_parent.name))
            return {
                "quiet": f"{parent_name} waits until the cheering fades, then touches noses with {name}.",
                "blunt": f"“That's my kit!” {parent_name} calls, before catching themselves and calling {name}’s apprentice name instead.",
                "wry": f"{parent_name} laughs as {name} tries to look dignified. “Just don't forget to get some sleep before training!”",
            }.get(temperament(close_parent), f"{parent_name} calls {name}’s new name until their voice grows hoarse.")
    mentor_id = getattr(cat, "mentor", None)
    if "apprentice" in role and mentor_id in people:
        mentor = owner.all_cats.get(mentor_id)
        if mentor is not None and not getattr(mentor, "dead", False):
            teacher = escape(str(mentor.name))
            bond = getattr(cat, "relationships", {}).get(mentor_id)
            if getattr(bond, "trust", 0) >= 25:
                return f"{name} barely waits for the cheering to stop. “Can we start now?” {teacher} answers with a purr."
            if getattr(bond, "trust", 0) < -10:
                return f"{name} takes a small step back when {teacher} starts to speak."
            if role == "medicine cat apprentice":
                return f"{teacher} promises to show {name} where each bundle in the herb store belongs after the ceremony."
            if role == "mediator apprentice":
                return f"{teacher} reminds {name} that learning when to listen can matter as much as learning what to say."
            # Some ceremony stories already include the greeting and the first lesson.
            if re.search(r"\bnoses?\b", original, re.I):
                return None
            from dialogue.voices import temperament

            return {
                "quiet": f"{teacher} bends close to touch noses with {name}. Only the new apprentice hears the first few words of advice.",
                "blunt": f"{name} steps forward to touch noses with {teacher}. “How early can we start?”",
                "wry": f"{name} stretches up to touch noses with {teacher} and nearly topples over.",
            }.get(temperament(cat), f"{teacher} dips their head and {name} stretches up until their noses touch.")
    if "apprentice" in role and not mentor_id:
        return f"{name} searches the clearing for the cat who will teach them. The first training session will have to wait until a mentor is found."
    if role == "warrior" and getattr(cat, "experience", 100) < 20:
        return f"{name} joins the warriors despite still having much to practise. Their former denmates offer to help with the first duties."
    if role == "medicine cat":
        return f"{name} invites the Clan to come to the den when they need help. For the first time, the responsibility is theirs to share."
    if role == "mediator":
        return f"{name} promises to make space for cats to speak before making judgments. Several Clanmates look thoughtfully at one another."
    place = str(getattr(game.clan, "biome", "")).lower()
    if role == "elder":
        if getattr(cat, "moons", 0) < 100:
            return f"{name} looks around at the cats still sharing their former duties. The change will take some getting used to."
        return f"Halfway to the elders’ den, {name} stops to hear the Clan call that familiar name one more time."
    if role in ("warrior", "medicine cat", "mediator"):
        return {
            "beach": f"For a moment the cries of “{name}!” drown out the surf.",
            "mountainous": f"The cliffs give the Clan one last echo of {name}’s new name.",
            "forest": f"A startled flock bursts from the canopy as the Clan calls for {name}.",
            "plains": f"The wind carries {name}’s new name out over the grass.",
            "wetlands": f"The frogs fall silent at the first shout of “{name}!”",
            "desert": f"Dust rises around {name} as the Clan crowds close to offer congratulations.",
        }.get(place)


def ceremony_bonds(cat, role, people, owner, game):
    from integration.quarter_moon.rewards import apply
    from .litter_apprentices import named_parents

    candidates = set()
    if hasattr(cat, "adoptive_parents"):
        candidates.update(named_parents(cat))
    mentor = getattr(cat, "mentor", None)
    if mentor:
        candidates.add(mentor)
    if role in ("warrior", "medicine cat", "mediator"):
        candidates.update(getattr(cat, "former_mentor", ()) or ())
    peers = getattr(cat, "relationships", {})
    for identifier in sorted(set(people).intersection(candidates)):
        other = owner.all_cats.get(identifier)
        first = peers.get(identifier)
        second = getattr(other, "relationships", {}).get(cat.ID)
        if (other is None or first is None or second is None
                or min(getattr(first, "trust", 0), getattr(second, "trust", 0)) < 10):
            continue
        apply(game, first, "comfort", 2)
        apply(game, second, "respect", 2)


def apprentice_announcement(event, cat, old_name, generic, owner, game):
    """The Clan hears the appointment even if the teacher misses the meeting."""
    from html import escape

    name = escape(str(cat.name))
    if generic and event.text == generic.replace("m_c", str(cat.name)):
        event.text = (f"{escape(str(old_name))} is given the apprentice name {name}."
                      if old_name and str(old_name) != str(cat.name)
                      else f"{name} becomes a warrior apprentice.")
    teacher = owner.all_cats.get(getattr(cat, "mentor", None))
    if (teacher is None or teacher is cat or teacher.dead
            or current_group(teacher, game.clan) != current_group(cat, game.clan)
            or rank(teacher) not in ("warrior", "deputy", "leader")):
        return
    label = escape(str(teacher.name))
    if not re.search(rf"(?<!\w){re.escape(label)}(?!\w)", event.text):
        event.text += f" {label} will be {name}’s mentor."
    if isinstance(getattr(event, "cats_involved", None), list) and teacher.ID not in event.cats_involved:
        event.cats_involved.append(teacher.ID)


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
    observers=(),  # Older ceremony hooks pass mentor candidates here. Only the published names count.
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

    if (role == "apprentice" and previous == "kitten"
            and origin["ceremony"] != "early_apprentice" and isinstance(getattr(event, "text", None), str)):
        generic = templates["app_0"][1] if origin["ceremony"] == "app_0" else None
        apprentice_announcement(event, cat, old_name, generic, owner, game)
    absence = ceremony_absences.snapshot(cat, owner, game, event)
    row = dict(id=identifier, origin=origin, name=str(cat.name), old_name=old_name)
    if absence is not None:
        row["announced_absences"] = absence
    people = audience(cat, event, owner, game, absence)
    if event is not None:
        from .personal_feed import ATTENDANCE
        from .event_records import stamp

        if (origin["ceremony"] != "early_apprentice" and isinstance(getattr(event, "text", None), str)
                and group == current_group(game.clan.your_cat, game.clan)):
            detail = ceremony_detail(cat, role, people or (), owner, game, event.text)
            if detail:
                event.text += " " + detail
        thoughts = {
            "apprentice": "Wonders how early to wake up for the first training session",
            "warrior": "Is trying to stay awake for the vigil",
            "elder": "Is looking forward to sleeping through the dawn patrol",
            "medicine cat apprentice": "Is wondering how long it will take to learn the herb store",
            "mediator apprentice": "Is trying to remember the advice about letting each cat finish speaking",
            "medicine cat": "Is thinking about the cats who will come to the den for help",
            "mediator": "Is wondering which of the Clan’s disputes to address first",
            "deputy": "Is already thinking about who should lead the dawn patrol",
        }
        if role in thoughts and hasattr(cat, "thought"):
            cat.thought = thoughts[role]
        fields = dict(getattr(event, "_ww_event_unknown_fields", {}) or {})
        fields[ATTENDANCE] = list(people)
        event._ww_event_unknown_fields = fields
        stamp(event, game, [group])
    if people and "apprentice" in role:
        from .family_time import notice

        notice(cat, people, owner, game)
    if people:
        ceremony_bonds(cat, role, people, owner, game)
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
    # Share the promotion. The family's reply and the cat's feelings belong
    # to the conversation, even if the listener goes on to tell a friend.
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
