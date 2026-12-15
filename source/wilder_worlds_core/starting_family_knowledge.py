from copy import deepcopy

from . import social_news as news
from . import starting_families as families


def public_ids(parent1, parent2, beginning):
    row = beginning.get(families.KEY)
    if not families.valid(row) or row["parents"] != [parent1, parent2]:
        return ()
    return tuple(
        identifier for identifier in (parent1, parent2) if identifier in row["public"]
    )


def known_parents(cat, viewer):
    row = families.read(cat)
    if row is None or viewer is None:
        return None
    if viewer.ID in row["knowers"]:
        return tuple(row["parents"])
    if viewer.ID == cat.ID:
        return tuple(row["self_known"])
    knowledge = news.book(viewer)
    known = set()
    if knowledge is None:
        return ()
    for key, entry in knowledge["known"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("sources"), dict):
            continue
        for receipt in entry["sources"].values():
            if (
                not isinstance(receipt, dict)
                or receipt.get("method") != news.METHOD
                or receipt.get("listener") != viewer.ID
            ):
                continue
            fact = receipt.get("fact")
            source = fact.get("origin") if isinstance(fact, dict) else None
            if (
                not isinstance(source, dict)
                or set(source)
                != {"kind", "world", "family", "speaker", "disclosed", "private"}
                or source["kind"] != "starting_family"
                or source["world"] != row["world"]
                or source["family"] != row
                or source["speaker"] != row["subject"]
                or type(source["private"]) is not bool
                or not families.identifiers(source["disclosed"])
                or not source["disclosed"]
                or not set(source["disclosed"])
                <= set(row["parents"] if source["private"] else row["public"])
                or not set(source["disclosed"]) <= set(row["self_known"])
                or fact.get("uid") != news.seal(source)
                or key != "news:" + fact["uid"]
                or fact.get("topic") != "starting_family"
                or fact.get("world") != row["world"]
                or fact.get("private") is not source["private"]
                or fact.get("kind")
                != ("confidence" if source["private"] else "announcement")
            ):
                continue
            known.update(source["disclosed"])
    return tuple(identifier for identifier in row["parents"] if identifier in known)


def facts(speaker, player, owner, game, *, private=False):

    row = families.read(speaker)
    if (
        row is None
        or row["world"] != str(game.clan.name)
        or not row["self_known"]
        or private
        and not news.confides(speaker, player)
        or any(
            identifier not in owner.all_cats or owner.all_cats[identifier].faded
            for identifier in row["names"]
        )
    ):
        return []
    disclosed = [
        identifier
        for identifier in row["parents"]
        if identifier in row["self_known"] and (private or identifier in row["public"])
    ]
    if not disclosed or private and set(row["public"]) == set(row["parents"]):
        return []
    if private and set(disclosed) <= set(row["public"]):
        return []
    from .litter_news import joined_names

    names = joined_names(
        [str(owner.all_cats[identifier].name) for identifier in disclosed]
    )
    dead = [
        identifier for identifier in disclosed if identifier in row["dead_at_start"]
    ]
    qualifier = "birth parents" if speaker.adoptive_parents else "parents"
    statement = (
        "My " + qualifier + " are " + names + "."
        if len(disclosed) == 2
        else names + " is one of my " + qualifier + "."
    )
    if len(dead) == len(disclosed):
        statement += " They died before your life in the Clan began."
    elif dead:
        statement += (
            " "
            + str(owner.all_cats[dead[0]].name)
            + " died before your life in the Clan began."
        )
    if private:
        statement += " I have not made all of this public. Please keep it between us."
    source = dict(
        kind="starting_family",
        world=row["world"],
        family=deepcopy(row),
        speaker=speaker.ID,
        disclosed=disclosed,
        private=private,
    )
    fact = dict(
        schema=1,
        uid=news.seal(source),
        origin=source,
        world=row["world"],
        kind="confidence" if private else "announcement",
        private=private,
        tick=news.tick(game),
        actors=[speaker.ID, *disclosed],
        title=str(speaker.name) + "’s family",
        statement=statement,
        source_text="I am telling you about my own family.",
        chain=[],
        firsthand=True,
        topic="starting_family",
        speaker=speaker.ID,
        subject=speaker.ID,
    )
    return [fact] if news.valid(fact, game, owner) else []
