import logging
from . import cross_clan_records as records
from wilder_worlds_core.relationship_knowledge import (
    confided_mates,
    confided_relationship,
)


def willing(speaker, player):
    relation = speaker.relationships.get(player.ID)
    careful = str(speaker.personality.trait).lower() in (
        "careful",
        "sneaky",
        "cold",
        "strict",
        "reserved",
        "methodical",
    )
    return (
        relation is not None
        and min(speaker.moons, player.moons) >= 6
        and relation.trust >= (75 if careful else 55)
        and relation.like >= 40
        and relation.comfort >= 20
    )


def account(speaker, other, player):
    try:
        pair = records.find(speaker, other)
    except records.PairError as error:
        logging.getLogger(__name__).warning(
            "Private company account retained for review: %s", error
        )
        return dict(boundary=True)
    native = other.ID in speaker.mate and speaker.ID in other.mate
    stage = (pair or {}).get("stage")
    hidden = (
        (
            pair is not None
            and not pair["revealed"]
            and stage in ("secret_meetings", "secret_mates")
        )
        or pair is None
        and native
    )
    if not hidden:
        if native and pair is not None and pair["revealed"]:
            return dict(
                claim="public_mates",
                statement=str(other.name) + " and I are mates.",
                revision=pair.get("revision", 0),
            )
        return None
    if not willing(speaker, player):
        return dict(boundary=True)
    if stage == "secret_mates" and native or pair is None and native:
        claim = "cross_clan_mates"
        text = (
            f"{other.name} and I are mates. The Clans don’t know."
        )
    elif stage == "secret_meetings":
        claim = "cross_clan_courtship"
        text = (
            f"I’ve been meeting {other.name} in secret. We’re more than friends."
        )
    else:
        return dict(boundary=True)
    return dict(
        claim=claim,
        statement=text + " Can you keep that between us?",
        revision=(pair or {}).get("revision", 0),
    )


def confirmed_partners(cat, owner):
    try:
        entries = records.mapping(cat)
    except records.PairError:
        return []
    partners = []
    for key, row in entries.items():
        if not isinstance(row, dict) or row.get("stage") != "secret_mates":
            continue
        ids = row.get("cats")
        if not isinstance(ids, list) or len(ids) != 2 or cat.ID not in ids:
            continue
        identifier = ids[1] if ids[0] == cat.ID else ids[0]
        if not isinstance(identifier, str) or identifier in cat.mate:
            continue
        other = owner.all_cats.get(identifier)
        if other is None or other.faded or other.dead:
            continue
        try:
            if key != records.pair_key(cat, other):
                continue
            pair = records.find(cat, other)
        except records.PairError:
            continue
        if pair and pair["stage"] == "secret_mates":
            partners.append(identifier)
    return partners


def confronted(pair, first, second, viewer, game):
    if viewer is None or not (
        pair["stage"] == "secret_mates"
        or pair["stage"] == "ended" and "mates_since" in pair
    ):
        return False
    reactions = pair.get("mate_reactions", {})
    if not any(f"{cat.ID}|{viewer.ID}" in reactions for cat in (first, second)):
        return False
    return witnessed_meeting(pair, first, second, viewer, game)


def living_group(cat):
    if not getattr(cat, "dead", False):
        return cat.status.group_ID
    last = getattr(cat.status, "get_last_living_group", None)
    return last() if last else None


def saw_reunion(viewer, first, second):
    from wilder_worlds_core.personal_history import witnesses

    if not viewer or not (first.dead and second.dead):
        return False
    rows = (viewer.history.beginning or {}).get("brook_life_events", ())
    for row in reversed(rows if isinstance(rows, list) else []):
        if not isinstance(row, dict) or row.get("kind") != "afterlife_mates_reunited":
            continue
        if viewer.ID in witnesses(row) and set(row["involved"][:2]) == {first.ID, second.ID}:
            return True
    return False


def mate_known(first, second, viewer, owner, game):
    if viewer in (first, second):
        return True
    try:
        pair = records.find(first, second)
    except records.PairError:
        return False
    if saw_reunion(viewer, first, second):
        return True
    if pair is not None:
        if pair["revealed"] or confronted(pair, first, second, viewer, game):
            return True
        from .meeting_questions import admission

        if admission(pair, viewer, owner, game):
            return True
        if pair["stage"] in ("secret_meetings", "secret_mates", "ended"):
            return confided_mates(viewer, first, second, owner, game)
    if pair is None and shared_outsider_home(first, second, game):
        return True
    home, away = living_group(first), living_group(second)
    if home is None or away is None or str(home) != str(away):
        return confided_mates(viewer, first, second, owner, game)
    return True


def witnessed_meeting(pair, first, second, viewer, game):

    from . import cross_clan_witnesses as rules
    from wilder_worlds_core.personal_history import witnesses

    key = pair["key"]
    try:
        known = rules.mapping(viewer).get(key)
        rules.validate(known, key, viewer.ID, game.clan.age)
    except ValueError:
        return False
    if pair.get("witnesses", {}).get(viewer.ID) != known:
        return False
    rows = (viewer.history.beginning or {}).get("brook_life_events", ())
    if not isinstance(rows, (tuple, list)):
        return False
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("kind") != "cross_clan_secret_meeting_discovered"
            or row.get("moon") != known["moon"]
            or viewer.ID not in witnesses(row)
            or set(row.get("involved", ())) != {first.ID, second.ID, viewer.ID}
        ):
            continue
        source = row.get("details")
        try:
            rules.validate(source, key, viewer.ID, game.clan.age)
        except ValueError:
            continue

        fields = set(known) - {"resolution", "decision_moon"}
        if fields == set(source) - {"resolution", "decision_moon"} and all(
            known[field] == source[field] for field in fields
        ):
            return True
    return False


def known_connections(cat, viewer, owner, game):
    if viewer is cat:
        return []
    try:
        entries = records.mapping(cat)
    except records.PairError:
        return []
    candidates = set()
    for row in entries.values():
        if isinstance(row, dict) and isinstance(row.get("cats"), list):
            candidates.update(
                i for i in row["cats"] if isinstance(i, str) and i != cat.ID
            )

    from wilder_worlds_core import social_news

    ledger = social_news.ledger(viewer)
    for row in ledger["talks"] if ledger is not None else ():
        fact = row.get("fact", {})
        if (
            isinstance(fact, dict)
            and fact.get("claim") in ("cross_clan_mates", "cross_clan_courtship")
            and row.get("listener") == viewer.ID
            and isinstance(fact.get("actors"), list)
            and cat.ID in fact["actors"]
        ):
            candidates.update(
                i for i in fact["actors"] if isinstance(i, str) and i != cat.ID
            )
    result = []
    for identifier in sorted(candidates):
        other = owner.all_cats.get(identifier)
        if other is None and callable(getattr(owner, "fetch_cat", None)):
            other = owner.fetch_cat(identifier)
        if other is None or other is viewer:
            continue
        confidence = confided_relationship(viewer, cat, other, owner, game)
        if confidence is not None:
            result.append(
                dict(
                    cat=identifier,
                    kind=(
                        "mates_confidence"
                        if confidence["claim"] == "cross_clan_mates"
                        else "courtship_confidence"
                    ),
                )
            )
            continue
        if other.faded:
            continue
        try:
            pair = records.find(cat, other)
        except records.PairError:
            continue
        if pair is not None and witnessed_meeting(pair, cat, other, viewer, game):
            result.append(dict(cat=identifier, kind="meeting_witness"))
    return result


def shared_outsider_home(first, second, game):
    """A public partnership can survive a change of residence."""
    groups = getattr(game, 'used_group_IDs', None) or getattr(game.clan, 'used_group_IDs', {}) or {}
    if not isinstance(groups, dict):
        groups = {}
    outsider_groups = {'5', '6', '7'} | {
        str(key) for key, kind in groups.items()
        if str(kind) in ('rogue_group', 'loner_group', 'household')
    }

    def homes(cat):
        history = getattr(cat.status, 'group_history', ()) or ()
        return {str(row.get('group')) for row in history if isinstance(row, dict)} | {str(living_group(cat))}

    current = second.ID in getattr(first, 'mate', ()) and first.ID in getattr(second, 'mate', ())
    former = (second.ID in getattr(first, 'previous_mates', ())
              and first.ID in getattr(second, 'previous_mates', ()))
    return (current or former) and bool(homes(first) & homes(second) & outsider_groups)
