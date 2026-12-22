from copy import deepcopy

from . import social_news as news
from .services import history_beginning

KEY = "ww_family_reunions"
PARENTS = frozenset(("mother", "father", "parent"))
ROLES = PARENTS | {"sibling", "kit", "young relative"}


def ids(value):
    return (
        isinstance(value, list)
        and all(isinstance(i, str) and i for i in value)
        and len(value) == len(set(value))
    )


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row) != {"id", "source"}
        or not isinstance(row["source"], dict)
    ):
        return False
    source = row["source"]
    if (
        set(source)
        != {
            "schema",
            "kind",
            "world",
            "group",
            "tick",
            "departure",
            "subject",
            "family",
            "edges",
            "witnesses",
            "names",
        }
        or type(source["schema"]) is not int
        or source["schema"] != 1
        or source["kind"] != "origin_homecoming"
        or any(
            not isinstance(source[key], str) or not source[key]
            for key in ("world", "group", "subject")
        )
        or type(source["tick"]) is not int
        or type(source["departure"]) is not int
        or not 0 <= source["departure"] <= source["tick"]
        or not isinstance(source["family"], list)
        or not source["family"]
        or not isinstance(source["edges"], list)
        or not ids(source["witnesses"])
        or source["subject"] not in source["witnesses"]
        or not isinstance(source["names"], dict)
    ):
        return False
    family = {}
    for person in source["family"]:
        if (
            not isinstance(person, dict)
            or set(person) != {"cat", "role"}
            or not isinstance(person["cat"], str)
            or not person["cat"]
            or not isinstance(person["role"], str)
            or person["role"] not in ROLES
            or person["cat"] == source["subject"]
            or person["cat"] in family
        ):
            return False
        family[person["cat"]] = person["role"]
    expected = {source["subject"], *family}
    if (
        set(source["names"]) != expected
        or not set(family) <= set(source["witnesses"])
        or any(
            not isinstance(name, str) or not name for name in source["names"].values()
        )
    ):
        return False
    edges = set()
    for edge in source["edges"]:
        if not ids(edge) or len(edge) != 2 or tuple(edge) in edges:
            return False
        child, parent = edge
        if not (
            child == source["subject"]
            and family.get(parent) in PARENTS
            or parent == source["subject"]
            and family.get(child) == "kit"
        ):
            return False
        edges.add(tuple(edge))
    return row["id"] == news.seal(source)


def book(cat):
    beginning = news.history(cat)
    if beginning is None:
        return None
    rows = beginning.get(KEY, [])
    if not isinstance(rows, list) or any(not valid(row) for row in rows):
        return None
    return rows


def capture(subject, relatives, roles, owner, game):

    if not relatives:
        return None
    from .origin_search import read
    from .hearing_jurisdiction import current_group
    from .recovery_moments import present

    journey = read(subject, game)
    people = [subject, *relatives]
    if (
        journey is None
        or journey["stage"] != "returned"
        or journey["finished"] != news.tick(game)
        or journey["family"] != [cat.ID for cat in relatives]
        or len(relatives) != len(roles)
        or any(role not in ROLES for role in roles)
        or len({cat.ID for cat in people}) != len(people)
        or any(
            owner.all_cats.get(cat.ID) is not cat
            or cat.dead
            or cat.faded
            or current_group(cat, game.clan) != journey["group"]
            for cat in people
        )
    ):
        raise ValueError(
            "The family introduction does not match its actual homecoming."
        )
    edges = []
    for relative, role in zip(relatives, roles):
        if role in PARENTS:
            if relative.ID not in (subject.parent1, subject.parent2):
                raise ValueError(
                    "The introduced parent is not a recorded biological parent."
                )
            edges.append([subject.ID, relative.ID])
        elif role == "kit":
            if subject.ID not in (relative.parent1, relative.parent2):
                raise ValueError(
                    "The introduced kit does not have this recorded parent."
                )
            edges.append([relative.ID, subject.ID])

    witnesses = {cat.ID: cat for cat in people}
    witnesses.update(
        {
            cat.ID: cat
            for cat in owner.all_cats.values()
            if current_group(cat, game.clan) == journey["group"]
            and present(cat, owner, game)
        }
    )
    source = dict(
        schema=1,
        kind="origin_homecoming",
        world=str(game.clan.name),
        group=journey["group"],
        tick=news.tick(game),
        departure=journey["started"],
        subject=subject.ID,
        family=[dict(cat=cat.ID, role=role) for cat, role in zip(relatives, roles)],
        edges=edges,
        witnesses=list(witnesses),
        names={cat.ID: str(cat.name) for cat in people},
    )
    row = dict(id=news.seal(source), source=source)
    if not valid(row):
        raise ValueError("The family introduction cannot be recorded.")
    books = {i: book(cat) for i, cat in witnesses.items()}
    if any(rows is None for rows in books.values()):
        raise ValueError(
            "The saved family introductions need review; their original data has been preserved."
        )
    for identifier, rows in books.items():
        if not any(old["id"] == row["id"] for old in rows):
            history_beginning(witnesses[identifier])[KEY] = [
                *deepcopy(rows),
                deepcopy(row),
            ]
    return row


def facts(speaker, owner, game):
    result = []
    for row in book(speaker) or ():
        source = row["source"]
        if (
            source["world"] != str(game.clan.name)
            or speaker.ID not in source["witnesses"]
            or not 0 <= news.tick(game) - source["tick"] <= news.MAX_NEWS_AGE
            or any(
                i not in owner.all_cats or owner.all_cats[i].faded
                for i in source["names"]
            )
        ):
            continue
        name = lambda identifier: str(owner.all_cats[identifier].name)
        title = name(source["subject"]) + "’s family"
        introduced = "; ".join(
            name(person["cat"])
            + ", their "
            + ("parent" if person["role"] in PARENTS else person["role"])
            for person in source["family"]
        )
        statement = (
            name(source["subject"])
            + " returned to the Clan and introduced "
            + introduced
            + "."
        )
        firsthand = (
            "I made that introduction when I returned to camp."
            if speaker.ID == source["subject"]
            else "I returned with them and was introduced as part of their family."
            if any(person["cat"] == speaker.ID for person in source["family"])
            else "I was there for their homecoming and heard the family introduction."
        )
        origin = dict(
            kind="family_reunion", world=source["world"], reunion=deepcopy(row)
        )
        fact = dict(
            schema=1,
            uid=news.seal(origin),
            origin=origin,
            world=source["world"],
            kind="announcement",
            private=False,
            tick=source["tick"],
            actors=list(dict.fromkeys([*source["names"], speaker.ID])),
            title=title,
            statement=statement,
            source_text=firsthand,
            subject=source["subject"],
            speaker=speaker.ID,
            chain=[],
            firsthand=True,
            topic="family_reunion",
            witnesses=list(source["witnesses"]),
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def heard_rows(viewer):

    knowledge = news.book(viewer)
    if knowledge is None:
        return
    for topic, entry in knowledge["known"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("sources"), dict):
            continue
        for key, receipt in entry["sources"].items():
            if (
                not isinstance(receipt, dict)
                or receipt.get("method") != news.METHOD
                or receipt.get("listener") != viewer.ID
            ):
                continue
            fact = receipt.get("fact")
            if not isinstance(fact, dict) or not isinstance(fact.get("origin"), dict):
                continue
            origin = fact["origin"]
            row = origin.get("reunion")
            if (
                origin.get("kind") != "family_reunion"
                or not valid(row)
                or set(origin) != {"kind", "world", "reunion"}
                or origin["world"] != row["source"]["world"]
                or fact.get("world") != origin["world"]
                or fact.get("tick") != row["source"]["tick"]
                or fact.get("kind") != "announcement"
                or fact.get("private") is not False
                or fact.get("topic") != "family_reunion"
                or fact.get("uid") != news.seal(origin)
                or topic != "news:" + fact["uid"]
                or key
                != "conversation:" + str(receipt.get("speaker")) + ":" + fact["uid"]
            ):
                continue
            chain = receipt.get("chain")
            if (
                not ids(chain)
                or not chain
                or chain[-1] != receipt.get("speaker")
                or chain[0] not in row["source"]["witnesses"]
                or viewer.ID in chain
                or type(receipt.get("heard_tick")) is not int
                or receipt["heard_tick"] < row["source"]["tick"]
            ):
                continue
            yield row


def visible_reunions(cat, viewer):
    if viewer is None:
        return
    anchored = {row["id"]: row for row in book(cat) or ()}
    rows = [
        row for row in book(viewer) or () if viewer.ID in row["source"]["witnesses"]
    ]
    rows.extend(heard_rows(viewer))
    for row in rows:
        if anchored.get(row["id"]) == row:
            yield row["source"]


def known_siblings(cat, viewer):
    # A reunion can reveal a sibling without telling anyone who their parents are.
    siblings = set()
    for source in visible_reunions(cat, viewer):
        subject = source["subject"]
        for relative in source["family"]:
            if relative["role"] != "sibling":
                continue
            if cat.ID == subject:
                siblings.add(relative["cat"])
            elif cat.ID == relative["cat"]:
                siblings.add(subject)
    return siblings


def known_parents(cat, viewer):
    known = set()
    for source in visible_reunions(cat, viewer):
        for child, parent in source["edges"]:
            if child == cat.ID and parent in (cat.parent1, cat.parent2):
                known.add(parent)
    return tuple(i for i in (cat.parent1, cat.parent2) if i in known)
