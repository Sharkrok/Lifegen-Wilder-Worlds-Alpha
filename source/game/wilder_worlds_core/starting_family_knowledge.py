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


def family_words(child, row, disclosed, owner, *, retold=False):
    from .litter_news import joined_names

    names = joined_names([str(owner.all_cats[cat].name) for cat in disclosed])
    family = "birth parents" if child.adoptive_parents else "parents"
    whose = f"{child.name}'s" if retold else "my"
    if len(disclosed) == 2:
        text = f"{names} are {whose} {family}."
    else:
        text = f"{names} is one of {whose} {family}."
    lost = [cat for cat in disclosed if cat in row["dead_at_start"]]
    if len(lost) == len(disclosed):
        text += " They've both passed on." if len(lost) == 2 else " They've passed on."
    elif lost:
        text += f" {owner.all_cats[lost[0]].name} has passed on."
    return text


def retell(item, receipt, speaker, owner, game):
    from .camp_news import heard_chain

    chain = item["chain"]
    child = owner.all_cats[chain[0]]
    # Only the public version can travel beyond the original listener.
    public = facts(child, speaker, owner, game)
    if (
        not public or public[0]["origin"] != item["origin"]
        or public[0]["actors"] != item["actors"] or item["kind"] != "announcement"
        or item.get("topic") != "starting_family"
        or not heard_chain(item, receipt, speaker, owner)
    ):
        return False
    origin = item["origin"]
    item["statement"] = family_words(child, origin["family"], origin["disclosed"], owner, retold=True)
    item["source_text"] = (
        f"{child.name} told me." if len(chain) == 1
        else f"I heard it from {owner.all_cats[chain[-1]].name}. It came from {child.name}."
    )
    return True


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
    statement = family_words(speaker, row, disclosed, owner)
    if private:
        statement += " I haven't told many cats. Can we keep this between us?"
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
        source_text="They’re my family. I wanted you to know.",
        chain=[],
        firsthand=True,
        topic="starting_family",
        speaker=speaker.ID,
        subject=speaker.ID,
    )
    return [fact] if news.valid(fact, game, owner) else []
