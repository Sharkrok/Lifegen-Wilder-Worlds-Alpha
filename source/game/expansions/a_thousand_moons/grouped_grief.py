from copy import deepcopy
from hashlib import sha256
from html import escape
from random import Random
import re

from .death_vigils import clock, present
from .grouped_grief_text import REACTIONS
from wilder_worlds_core.grief_reactions import wording
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.death_episodes import token
from wilder_worlds_core.death_record_review import token_subject
from wilder_worlds_core.object_graph import Graph

KEY = "ww_grouped_grief"


class ReactionText(str):
    pass


def render(template, cause, recipient, body, kind, owner, adjust):

    digest = sha256(template.encode("utf-8")).hexdigest()
    text = adjust(owner, wording(template, digest), main_cat=cause, random_cat=recipient)
    if digest not in REACTIONS:
        return text
    tagged = ReactionText(text)
    tagged.reaction = dict(
        template=digest,
        cause=str(cause.ID),
        recipient=str(recipient.ID),
        episode=token(cause),
        group=str(recipient.status.group_ID),
        body=body,
        kind=kind,
        delivery="local",
    )
    return tagged


def delivery(original, text, source):
    if source not in ("private_message", "Gathering") or not isinstance(original, ReactionText):
        return text
    tagged = ReactionText(text)
    tagged.reaction = {**original.reaction, "delivery": source}
    return tagged


def require(valid):
    if not valid:
        raise ValueError("Saved shared grief needs review")


def review(value, cause, now=None):
    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and isinstance(value.get("scenes"), list)
    )
    seen = set()
    for row in value["scenes"]:
        require(
            isinstance(row, dict)
            and isinstance(row.get("id"), str)
            and row["id"] not in seen
            and isinstance(row.get("episode"), str)
            and token_subject(row["episode"]) == cause
            and isinstance(row.get("template"), str)
            and re.fullmatch("[0-9a-f]{64}", row["template"])
            and isinstance(row.get("group"), str)
            and bool(row["group"])
            and row.get("kind") in ("major", "negative")
            and row.get("body") in ("body", "no_body")
            and row.get("delivery") in ("local", "Gathering", "private_message")
            and type(row.get("tick")) is int
            and row["tick"] >= 0
            and (now is None or row["tick"] <= now)
            and isinstance(row.get("members"), list)
            and len(row["members"]) >= 2
            and all(
                isinstance(i, str) and bool(i) and i != cause for i in row["members"]
            )
            and len(set(row["members"])) == len(row["members"])
            and isinstance(row.get("comfort"), list)
        )
        seen.add(row["id"])
        for pair in row["comfort"]:
            require(
                isinstance(pair, dict)
                and isinstance(pair.get("cats"), list)
                and len(pair["cats"]) == 2
                and len(set(pair["cats"])) == 2
                and set(pair["cats"]) <= set(row["members"])
                and isinstance(pair.get("changes"), list)
                and len(pair["changes"]) == 2
                and all(
                    isinstance(changes, dict)
                    and set(changes) == {"like", "trust", "comfort"}
                    and all(
                        type(delta) is int and 0 <= delta <= 200
                        for delta in changes.values()
                    )
                    for changes in pair["changes"]
                )
            )
    return value


def read(cause, now):
    root = cause.history.beginning
    require(root is None or isinstance(root, dict))
    return deepcopy(
        review((root or {}).get(KEY, dict(schema=1, scenes=[])), str(cause.ID), now)
    )


def list_names(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def group_text(template, cause, members, clan, source):

    from scripts.events_module.text_adjust import process_text, _replace_clan_name
    import i18n

    labels = [escape(str(cat.name)) for cat in members[:5]]
    if len(members) > 5:
        labels.append("other Clanmates")
    names = list_names(labels)
    possessive = names + ("'" if len(members) > 5 else "'s")
    text = template.replace("g_c's", "g_c_poss")
    text = process_text(
        text,
        {
            "g_c_poss": (possessive, None),
            "g_c": (names, None),
            "m_c": (escape(str(cause.name)), cause.pronouns[0]),
        },
        raise_exception=True,
    )
    clan_name = str(getattr(clan, "displayname", clan.name)).removesuffix("Clan")
    text = _replace_clan_name(
        text, "c_n", escape(i18n.t("general.clan", name=clan_name))
    )
    if source == "Gathering":
        text = "Word comes back from the Gathering. " + text
    elif source == "private_message":
        text = f"The news of {escape(str(cause.name))}’s death comes in private. " + text
    return text


def shared_comfort(members, cause, rng, graph):
    available = list(members)
    rng.shuffle(available)
    receipts = []
    for first, second in zip(available[::2], available[1::2]):
        directed = [
            first.relationships.get(second.ID),
            second.relationships.get(first.ID),
        ]
        if (
            any(rel is None or rel.like < -20 or rel.trust < 0 for rel in directed)
            or rng.random() >= 1 / 3
        ):
            continue
        deltas = []
        log = (
            list_names([str(first.name), str(second.name)])
            + " comforted one another after losing "
            + str(cause.name)
            + "."
        )
        for rel in directed:
            graph.object(rel)
            changes = {}
            for field in ("like", "trust", "comfort"):
                before = getattr(rel, field)
                setattr(rel, field, before + 1)
                changes[field] = getattr(rel, field) - before
            rel.log.append(log)
            deltas.append(changes)
        receipts.append(dict(cats=[str(first.ID), str(second.ID)], changes=deltas))
    return receipts


def publish(owner, game, candidates, *, renderer=None, rng_factory=Random):

    renderer = renderer or group_text
    rosters = groups(game.clan)
    buckets = {}
    events = game.cur_events_list
    existing = {id(event) for event in events}
    for event in candidates:
        text = getattr(event, "text", None)
        if (
            id(event) not in existing
            or not isinstance(text, ReactionText)
            or event.cat_dict
            or not {"birth_death", "relation"} <= set(event.types)
        ):
            continue
        row = text.reaction
        if (
            row["template"] not in REACTIONS
            or row["kind"] not in ("major", "negative")
            or row["group"] not in rosters
            or row["delivery"] not in ("local", "Gathering", "private_message")
        ):
            continue
        cause = owner.all_cats.get(row["cause"])
        recipient = owner.all_cats.get(row["recipient"])
        if (
            cause is None
            or not cause.dead
            or recipient is None
            or not present(recipient, row["group"])
            or cause is recipient
            or token(cause) != row["episode"]
            or not {cause.ID, recipient.ID} <= set(event.cats_involved)
        ):
            continue
        key = tuple(
            row[field]
            for field in (
                "cause",
                "episode",
                "template",
                "group",
                "body",
                "kind",
                "delivery",
            )
        )
        buckets.setdefault(key, []).append((event, recipient))
    now = clock(game)
    plans = []
    for key, entries in buckets.items():
        if (
            len({str(cat.ID) for event, cat in entries}) != len(entries)
            or len(entries) < 2
        ):
            continue
        cause = owner.all_cats[key[0]]
        book = read(cause, now)
        members = [cat for event, cat in entries]
        identity = (
            "|".join(key) + "|" + "|".join(sorted(str(cat.ID) for cat in members))
        )
        identifier = sha256(identity.encode()).hexdigest()
        if any(row["id"] == identifier for row in book["scenes"]):
            continue
        template, can_support = REACTIONS[key[2]]
        try:
            text = renderer(template, cause, members, rosters[key[3]], key[6])
        except (ValueError, KeyError, TypeError, IndexError):
            continue
        plans.append((key, entries, cause, identifier, text, can_support))
    if not plans:
        return list(candidates)
    graph = Graph()
    graph.visit(events)
    removed = set()
    try:
        for key, entries, cause, identifier, text, can_support in plans:
            graph.object(cause.history)
            book = read(cause, now)
            first = entries[0][0]
            graph.object(first)
            members = [cat for event, cat in entries]

            rng = rng_factory(int(identifier, 16))
            comfort = (
                shared_comfort(members, cause, rng, graph)
                if can_support and key[5] == "major" and key[6] != "private_message"
                else []
            )
            if comfort:
                pair = comfort[0]["cats"]
                labels = {str(cat.ID): escape(str(cat.name)) for cat in members}
                text += f" {labels[pair[0]]} leans against {labels[pair[1]]} for a while."
            first.text = text
            first.cats_involved = list(
                dict.fromkeys(i for event, cat in entries for i in event.cats_involved)
            )
            removed.update(id(event) for event, cat in entries[1:])
            book["scenes"].append(
                dict(
                    id=identifier,
                    episode=key[1],
                    template=key[2],
                    group=key[3],
                    body=key[4],
                    kind=key[5],
                    delivery=key[6],
                    tick=now,
                    members=[str(cat.ID) for cat in members],
                    comfort=comfort,
                )
            )
            review(book, str(cause.ID), now)
            if cause.history.beginning is None:
                cause.history.beginning = {}
            cause.history.beginning[KEY] = book
        events[:] = [event for event in events if id(event) not in removed]
        return [event for event in candidates if id(event) not in removed]
    except BaseException:
        graph.restore()
        raise
