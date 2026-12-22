from . import social_news
from html import escape


def confided_relationship(viewer, first, second, owner, game, *, uid=None):

    ledger = social_news.ledger(viewer)
    if ledger is None:
        return None
    for row in reversed(ledger["talks"]):
        fact = row.get("fact")
        if not isinstance(fact, dict) or not isinstance(fact.get("origin"), dict):
            continue
        if uid is not None and fact.get("uid") != uid:
            continue
        origin = fact["origin"]

        if (
            fact.get("claim") not in ("cross_clan_mates", "cross_clan_courtship")
            or origin.get("kind") != "gathering_company"
            or row.get("listener") != viewer.ID
        ):
            continue
        account = origin.get("account")
        if (
            not social_news.valid(fact, game, owner, historical=True)
            or not isinstance(account, dict)
            or row.get("listener") != viewer.ID
            or fact.get("world") != str(game.clan.name)
            or type(fact.get("tick")) is not int
            or not 0 <= fact["tick"] <= social_news.tick(game)
            or fact.get("uid") != social_news.seal(origin)
            or fact.get("kind") != "confidence"
            or fact.get("claim") not in ("cross_clan_mates", "cross_clan_courtship")
            or fact.get("private") is not True
            or account.get("claim") != fact["claim"]
            or account.get("statement") != fact["statement"]
            or origin.get("tick") != fact["tick"]
            or origin.get("kind") != "gathering_company"
            or origin.get("listener") != viewer.ID
            or origin.get("speaker") != row.get("speaker")
            or not isinstance(fact.get("actors"), list)
            or any(not isinstance(i, str) for i in fact["actors"])
            or set(fact["actors"]) != {first.ID, second.ID}
            or row.get("speaker") not in fact["actors"]
        ):
            continue
        entry = (
            (social_news.book(viewer) or {})
            .get("known", {})
            .get("news:" + fact["uid"], {})
        )
        source = entry.get("sources", {}).get(
            "conversation:" + row["speaker"] + ":" + fact["uid"], {}
        )
        if (
            source.get("method") == social_news.METHOD
            and source.get("listener") == viewer.ID
            and source.get("speaker") == row["speaker"]
            and source.get("fact") == fact
            and type(source.get("heard_tick")) is int
            and fact["tick"] <= source["heard_tick"] <= social_news.tick(game)
            and row.get("tick") == source["heard_tick"]
        ):
            return fact
    return None


def confided_mates(viewer, first, second, owner, game):
    value = confided_relationship(viewer, first, second, owner, game)
    return value is not None and value["claim"] == "cross_clan_mates"


def mate_link(cat):
    from . import name_mentions

    label = escape(str(cat.name))
    if not name_mentions.available(cat):
        return name_mentions.bound(label, {})
    href = name_mentions.target((str(cat.ID),))
    return f'<a href="{href}">{label}</a>'


def visible_mates(cat, game, owner, *, former=False):
    viewer = game.clan.your_cat
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "interwoven-fates.mate-known"
    provider = (
        runtime.get(name) if name in getattr(runtime, "capabilities", {}) else None
    )
    candidates = list(getattr(cat, "previous_mates" if former else "mate", ()))
    if provider is None:
        return candidates
    extra = "interwoven-fates.confirmed-partners"
    if not former and extra in runtime.capabilities:
        candidates.extend(runtime.get(extra)(cat, owner))
    result = []
    for identifier in dict.fromkeys(candidates):
        other = owner.all_cats.get(identifier)
        if other is None and callable(getattr(owner, "fetch_cat", None)):
            other = owner.fetch_cat(identifier)
        if (
            other is None
            or not hasattr(other, "ID")
            or provider(cat, other, viewer, owner, game)
        ):
            result.append(identifier)
    return result


def family_mate_changes(game, owner):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "interwoven-fates.mate-known" not in getattr(runtime, "capabilities", {}):
        return {}
    changes = {}
    for cat in owner.all_cats.values():
        current = visible_mates(cat, game, owner)
        previous = visible_mates(cat, game, owner, former=True)
        if current != list(getattr(cat, "mate", ())) or previous != list(getattr(cat, "previous_mates", ())):
            changes[cat.ID] = current, previous
    return changes


def connection_note(cat, game, owner):

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "interwoven-fates.known-connections"
    provider = (
        runtime.get(name) if name in getattr(runtime, "capabilities", {}) else None
    )
    from .prey_sharing import known_connections

    rows = (
        list(provider(cat, game.clan.your_cat, owner, game))
        if provider is not None
        else []
    )
    rows.extend(known_connections(cat, game.clan.your_cat, owner, game))
    known_mates = set(visible_mates(cat, game, owner))
    lines = []
    labels = dict(
        courtship_confidence="Told you about courtship with ",
        mates_confidence="Told you they were mates with ",
        meeting_witness="You saw a private meeting with ",
        romance_admission="You heard them discuss a romance with ",
        romance_report="You heard a report about a romance with ",
    )
    shown = set()
    for row in rows:
        other = owner.all_cats.get(row["cat"])
        if other is None and callable(getattr(owner, "fetch_cat", None)):
            other = owner.fetch_cat(row["cat"])
        if other is None or other.ID in known_mates or other.ID in shown:
            continue
        shown.add(other.ID)
        lines.append(labels[row["kind"]] + escape(str(other.name)))
        if len(lines) == 2:
            break
    return "".join("\n" + line for line in lines)
