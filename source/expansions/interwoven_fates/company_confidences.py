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
            str(other.name) + " and I are mates. We have kept our bond from the Clans."
        )
    elif stage == "secret_meetings":
        claim = "cross_clan_courtship"
        text = (
            "There is more than friendship between "
            + str(other.name)
            + " and me. We have been meeting privately."
        )
    else:
        return dict(boundary=True)
    return dict(
        claim=claim,
        statement=text + " Please keep this between us.",
        revision=(pair or {}).get("revision", 0),
    )


def mate_known(first, second, viewer, owner, game):
    if viewer in (first, second):
        return True
    try:
        pair = records.find(first, second)
    except records.PairError:
        return False
    if pair is not None:
        if pair["revealed"]:
            return True
        if pair["stage"] in ("secret_meetings", "secret_mates"):
            return confided_mates(viewer, first, second, owner, game)
    if str(first.status.group_ID) != str(second.status.group_ID):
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
