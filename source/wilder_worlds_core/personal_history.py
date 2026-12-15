from copy import deepcopy
from hashlib import sha256
import json

from .personal_knowledge import KEY, learn, noteworthy

WITNESSES = "knowledge_witnesses"
SOURCE_REVIEW = 2


def ids(value):
    return (
        isinstance(value, (list, tuple))
        and all(isinstance(item, str) and item for item in value)
        and len(value) == len(set(value))
    )


def roles(details, names, involved):
    values = [details.get(name) for name in names]
    return all(isinstance(value, str) and value in involved for value in values)


def encounter_witnesses(row):

    involved, details, kind = row["involved"], row.get("details", {}), row.get("kind")
    if kind == "Friendly patrol storytelling":
        listeners = details.get("listener_ids")
        if (
            ids(listeners)
            and roles(details, ("speaker",), involved)
            and details["speaker"] not in listeners
            and set(involved) == {details["speaker"], *listeners}
        ):
            return involved
    if kind == "Dark Forest encounter":
        names = ("observer", "victim", "attacker")
        if (
            details.get("source_event") == "df88"
            and roles(details, names, involved)
            and len({details[name] for name in names}) == 3
            and ids(details.get("known_ids"))
            and set(details["known_ids"])
            == set(involved)
            == {details[name] for name in names}
        ):
            return involved
    if kind == "Cross-Clan encounter" and len(involved) == 2:
        from .foreign_short_cast import SCENES

        if (
            isinstance(details.get("event"), str)
            and details["event"] in SCENES
            and isinstance(details.get("contact_group"), str)
            and details["contact_group"]
        ):
            return involved
    if kind in (
        "Twoleg food encounter",
        "Outsider encounter",
        "Explained outsider greeting",
    ):
        names = ("actor",) if kind == "Twoleg food encounter" else ("actor", "partner")
        if (
            row["key"] == details.get("id")
            and roles(details, names, involved)
            and (
                details.get("witness") is None or roles(details, ("witness",), involved)
            )
        ):
            present = [details[name] for name in names]
            if details.get("witness") is not None:
                present.append(details["witness"])
            if len(set(present)) == len(present) and set(involved) == set(present):
                return present
    if kind == "Monthly accessory gift":
        if (
            len(involved) == 2
            and roles(details, ("giver", "recipient"), involved)
            and details["giver"] != details["recipient"]
        ):
            return involved
    if kind == "Patrol accessory received":
        session = details.get("session")
        if (
            roles(details, ("recipient",), involved)
            and isinstance(session, str)
            and session
            and row["key"].startswith("patrol_accessory|" + session + "|")
            and isinstance(details.get("patrol"), str)
            and details["patrol"]
        ):
            return involved
    if kind == "Accessory received" and roles(details, ("owner",), involved):
        return [details["owner"]]
    if kind == "Sheltered outsider bond":
        visit, bond = details.get("visit"), details.get("bond")
        if (
            isinstance(visit, dict)
            and isinstance(bond, dict)
            and roles(visit, ("guest", "host"), involved)
            and visit["guest"] != visit["host"]
            and ids(bond.get("cats"))
            and set(bond["cats"]) == set(involved) == {visit["guest"], visit["host"]}
            and isinstance(visit.get("id"), str)
            and row["key"] == visit["id"] + "|bond"
        ):
            return involved
    if kind == "Shelter in camp" and len(involved) == 1:
        if (
            details.get("guest") == involved[0]
            and isinstance(details.get("id"), str)
            and row["key"] == details["id"] + "|stay"
        ):
            return involved
    if kind == "local_wildlife_sighting" and len(involved) == 1:
        if (
            isinstance(details.get("animal"), str)
            and details["animal"]
            and type(details.get("predator")) is bool
        ):
            return involved
    return ()


def witnesses(row, duty_requesters=None):
    involved, details = row.get("involved"), row.get("details", {})
    if not ids(involved) or not isinstance(details, dict):
        return ()
    if WITNESSES in row:
        marker = row[WITNESSES]
        if (
            not isinstance(marker, dict)
            or type(marker.get("schema")) is not int
            or marker["schema"] != 1
            or not ids(marker.get("ids"))
            or not set(marker["ids"]) <= set(involved)
        ):
            return ()
        return marker["ids"]

    kind = row.get("kind")
    if (
        kind == "leadership_life_memory"
        and len(involved) == 2
        and details.get("giver_id") in involved
    ):
        return [
            identifier for identifier in involved if identifier != details["giver_id"]
        ]
    if kind == "cruel_leader_disapproval":
        changes = details.get("opinion_changes")
        if involved and isinstance(changes, dict) and set(changes) == set(involved[1:]):
            return involved[:1]
    if kind == "Patrol duty exchange" and roles(
        details, ("approver", "requester", "replacement"), involved
    ):
        return [
            identifier for identifier in involved if identifier != details["requester"]
        ]
    if kind == "Patrol change motive" and details.get("private") is True:
        requester = (
            (duty_requesters or {}).get(row.get("key"))
            if isinstance(row.get("key"), str)
            else None
        )
        return [requester] if requester in involved else ()
    if kind in ("Caught sneaking with a motive", "Caught a cat sneaking out"):
        if roles(details, ("guard", "subject"), involved):
            return [
                details[
                    "subject" if kind == "Caught sneaking with a motive" else "guard"
                ]
            ]
    if kind in ("Leader-parent resentment", "Leader-parent comparisons"):
        prefix = (
            "leader-resentment"
            if kind == "Leader-parent resentment"
            else "leader-comparison"
        )
        parts = str(row.get("key", "")).split("|")
        if (
            len(parts) == 4
            and parts[0] == prefix
            and parts[1] == details.get("parent")
            and parts[2] in involved
            and parts[3] == str(details.get("ww_tick"))
        ):
            if kind == "Leader-parent resentment" and details.get("private") is True:
                return [parts[2]]
            if (
                kind == "Leader-parent comparisons"
                and details.get("speaker") in involved
            ):
                return list(dict.fromkeys((parts[2], details["speaker"])))
    if kind == "Leader-child peer awe" and details.get("peer") in involved:
        return [details["peer"]]
    if kind == "territory" and details.get("event_key") == row.get("key"):
        learners = details.get("learner_ids")
        if (
            ids(learners)
            and set(learners) <= set(involved)
            and isinstance(details.get("knowledge_learned"), list)
        ):
            return learners
    return encounter_witnesses(row)


def remember(cat, row, moon, duty_requesters=None):
    if (
        not isinstance(row, dict)
        or any(key in row for key in ("schema", "version"))
        or not isinstance(row.get("key"), str)
        or not row["key"]
        or not isinstance(row.get("kind"), str)
        or not row["kind"]
        or type(row.get("moon")) is not int
        or not 0 <= row["moon"] <= moon
        or cat.ID not in witnesses(row, duty_requesters)
    ):
        return False
    details = row.get("details", {})
    topics = ["experience:" + row["kind"]]
    learners, learned = details.get("learner_ids"), details.get("knowledge_learned")
    if (
        ids(learners)
        and cat.ID in learners
        and isinstance(learned, list)
        and all(isinstance(topic, str) and topic for topic in learned)
    ):
        topics.extend(learned)
    source = "history:" + sha256((row["kind"] + "\0" + row["key"]).encode()).hexdigest()
    teacher = (
        details.get("giver_id")
        if row["kind"] == "leadership_life_memory"
        else details.get("teacher_id")
    )
    origin = dict(
        method="witnessed personal history",
        kind=row["kind"],
        event_key_hash=source[8:],
        observer_id=cat.ID,
        teacher_id=teacher,
        source_moon=row["moon"],
        involved=list(row["involved"]),
    )
    if isinstance(details.get("knowledge_note"), dict):
        origin["knowledge_note"] = deepcopy(details["knowledge_note"])
    if isinstance(row.get("text"), str) and row["text"]:
        origin["description"] = row["text"]
    if isinstance(row.get("participants"), list):
        origin["participants"] = deepcopy(row["participants"])
    when = details.get("ww_tick")
    if type(when) is int and when // 4 == row["moon"]:
        origin["source_tick"] = when
    return learn(cat, topics, row["moon"], source, origin, preserve_history=True)


def observations(cat, moon, *, with_cast=False, important_only=False):

    beginning = cat.history.beginning or {}
    if not isinstance(beginning, dict):
        return []
    value = beginning.get(KEY, {})
    if (
        not isinstance(value, dict)
        or type(value.get("version", 1)) is not int
        or value.get("version", 1) != 1
        or not isinstance(value.get("known"), dict)
    ):
        return []
    legacy = {}
    for row in (
        beginning.get("brook_life_events", ())
        if isinstance(beginning.get("brook_life_events", []), list)
        else ()
    ):
        if (
            isinstance(row, dict)
            and isinstance(row.get("kind"), str)
            and isinstance(row.get("key"), str)
        ):
            token = (
                "history:"
                + sha256((row["kind"] + "\0" + row["key"]).encode()).hexdigest()
            )
            legacy[token] = row
    found = {}
    for topic in value["known"].values():
        if not isinstance(topic, dict) or not isinstance(topic.get("sources"), dict):
            continue
        for token, source in topic["sources"].items():
            if (
                not isinstance(token, str)
                or not isinstance(source, dict)
                or any(key in source for key in ("schema", "version"))
                or not isinstance(source.get("event_key_hash"), str)
                or token != "history:" + source["event_key_hash"]
                or source.get("method") != "witnessed personal history"
                or source.get("observer_id") != cat.ID
                or type(source.get("source_moon")) is not int
                or not 0 <= source["source_moon"] <= moon
                or not isinstance(source.get("kind"), str)
                or not source["kind"]
            ):
                continue
            description = source.get("description")
            if not description:
                original = legacy.get(token, {})
                description = (
                    original.get("text")
                    if original.get("moon") == source["source_moon"]
                    and original.get("kind") == source["kind"]
                    else None
                )
            if not isinstance(description, str) or not description:
                continue
            when = source.get("source_tick")
            original = legacy.get(token, {})
            if (
                when is None
                and original.get("moon") == source["source_moon"]
                and original.get("kind") == source["kind"]
                and isinstance(original.get("details"), dict)
            ):
                when = original["details"].get("ww_tick")
            when = (
                when
                if type(when) is int and when // 4 == source["source_moon"]
                else None
            )
            if important_only:
                evidence = source
                if (
                    source.get("knowledge_note") is None
                    and original.get("moon") == source["source_moon"]
                    and original.get("kind") == source["kind"]
                    and original.get("text") == description
                ):
                    evidence = original.get("details", {})
                if not noteworthy(source["kind"], evidence):
                    continue
            found[token] = dict(
                kind=source["kind"],
                description=description,
                moon=source["source_moon"],
                tick=when,
            )
            if with_cast:
                involved = source.get("involved")
                if involved is None and (
                    original.get("moon") == source["source_moon"]
                    and original.get("kind") == source["kind"]
                    and original.get("text") == description
                ):
                    involved = original.get("involved")
                found[token]["involved"] = (
                    tuple(involved) if ids(involved) and cat.ID in involved else ()
                )
                participants = source.get("participants")
                if participants is None and (
                    original.get("moon") == source["source_moon"]
                    and original.get("kind") == source["kind"]
                    and original.get("text") == description
                ):
                    participants = original.get("participants")
                found[token]["participants"] = (
                    deepcopy(participants) if isinstance(participants, list) else []
                )
    return sorted(
        found.values(),
        key=lambda row: (row["moon"], row["tick"] or row["moon"] * 4),
        reverse=True,
    )


def milk_instruction(cat, moon):
    beginning = cat.history.beginning or {}
    row = beginning.get("brook_milk_herb_knowledge")
    if (
        not isinstance(row, dict)
        or row.get("learned") is not True
        or any(key in row for key in ("schema", "version"))
    ):
        return False
    learned = row.get("learned_moon")
    if learned is not None and (type(learned) is not int or not 0 <= learned <= moon):
        return False

    return learn(
        cat,
        ["remedy:milk_drying"],
        learned,
        "milk-herb:" + str(learned),
        dict(
            method="recorded instruction",
            teacher_id=row.get("teacher_id"),
            via_id=row.get("via_id"),
        ),
        preserve_history=True,
    )


def reconcile(owner, game):

    from integration.quarter_moon.clock import Calendar
    from .medical_learning import retain_profession

    moon = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).moon
    requesters = {}
    for cat in owner.all_cats.values():
        beginning = cat.history.beginning
        if not isinstance(beginning, dict):
            continue
        rows = beginning.get("brook_life_events", [])
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict) or row.get("kind") != "Patrol duty exchange":
                continue
            identifier = (
                row.get("details", {}).get("requester")
                if isinstance(row.get("details"), dict)
                else None
            )
            key = row.get("key")
            if isinstance(key, str) and isinstance(identifier, str):
                requesters.setdefault(key, set()).add(identifier)
    requesters = {
        key: next(iter(values))
        for key, values in requesters.items()
        if len(values) == 1
    }
    changed = 0
    for cat in owner.all_cats.values():
        changed += bool(retain_profession(cat))
        beginning = cat.history.beginning
        if not isinstance(beginning, dict):
            continue
        value = beginning.get(KEY, {})
        if (
            not isinstance(value, dict)
            or type(value.get("version", 1)) is not int
            or value.get("version", 1) != 1
            or not isinstance(value.get("known", {}), dict)
        ):
            continue
        review = value.get("history_review", {})
        if (
            not isinstance(review, dict)
            or type(review.get("schema", 1)) is not int
            or review.get("schema", 1) != 1
        ):
            continue
        rows = beginning.get("brook_life_events", [])
        if not isinstance(rows, list):
            continue
        try:
            duty_evidence = {
                row["key"]: requesters.get(row["key"])
                for row in rows
                if isinstance(row, dict)
                and row.get("kind") == "Patrol change motive"
                and isinstance(row.get("key"), str)
            }
            signature = sha256(
                json.dumps(
                    [
                        SOURCE_REVIEW,
                        moon,
                        rows,
                        duty_evidence,
                        beginning.get("brook_milk_herb_knowledge"),
                    ],
                    ensure_ascii=False,
                    sort_keys=True,
                    allow_nan=False,
                ).encode()
            ).hexdigest()
        except (TypeError, ValueError):
            continue
        if review.get("signature") == signature:
            continue
        for row in rows:
            changed += bool(remember(cat, row, moon, requesters))
        changed += bool(milk_instruction(cat, moon))
        current = cat.history.beginning.get(KEY)
        if isinstance(current, dict):
            updated = deepcopy(current)
            updated["history_review"] = dict(
                schema=1, signature=signature, rows=len(rows)
            )
            if updated != current:
                cat.history.beginning[KEY] = updated
                changed += 1
    return changed
