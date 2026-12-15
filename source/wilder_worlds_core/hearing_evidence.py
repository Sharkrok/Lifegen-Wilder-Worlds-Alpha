from copy import deepcopy
from hashlib import sha256
import json
from .hearings import read, public_crimes, _crime_key, _tick, _changing, _emit
from .hearing_jurisdiction import FOUNDING_GROUP, case_group, council_group

KEY = "brook_hearing_testimony"
POLICY = "public-testimony-v1"


def _fingerprint(value):
    return sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()


def _snapshot(event):
    if (
        not isinstance(event, dict)
        or not isinstance(event.get("key"), str)
        or not event["key"]
        or type(event.get("moon")) is not int
        or event["moon"] < 0
        or not isinstance(event.get("text"), str)
        or not event["text"].strip()
        or not isinstance(event.get("involved"), list)
        or not event["involved"]
        or any(not isinstance(i, str) or not i for i in event["involved"])
        or len(set(event["involved"])) != len(event["involved"])
    ):
        raise ValueError("The source account needs review before public disclosure")
    return dict(
        key=event["key"],
        moon=event["moon"],
        text=event["text"],
        involved=list(event["involved"]),
    )


def _entries(cat, current):
    beginning = cat.history.beginning
    if beginning is None:
        return []
    if not isinstance(beginning, dict):
        raise ValueError("The hearing evidence history needs review")
    value = beginning.get(KEY)
    if value is None:
        return []
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("entries"), list)
    ):
        raise ValueError("The public testimony schema needs review")
    seen = set()
    for entry in value["entries"]:
        if not isinstance(entry, dict):
            raise ValueError("The public testimony needs review")
        source = _snapshot(entry.get("source"))
        actor = entry.get("speaker")
        stamp = entry.get("disclosed_moon")
        victims = entry.get("victim_ids")
        if (
            entry.get("accused") != str(cat.ID)
            or not isinstance(actor, str)
            or actor not in source["involved"]
            or str(cat.ID) not in source["involved"]
            or type(stamp) is not int
            or not source["moon"] <= stamp <= current
            or not isinstance(victims, list)
            or not victims
            or any(
                not isinstance(i, str) or i not in source["involved"] for i in victims
            )
            or len(set(victims)) != len(victims)
            or entry.get("source_sha256") != _fingerprint(source)
            or entry.get("consent") != "player_chose_public_council_disclosure"
        ):
            raise ValueError("The public testimony provenance needs review")
        group = case_group(entry)
        if not isinstance(group, str) or not group:
            raise ValueError("The public testimony Clan needs review")
        identity = (group, actor, source["key"])
        if identity in seen:
            raise ValueError("The public testimony is duplicated")
        seen.add(identity)
    return value["entries"]


def sources(actor, cat, current, *, group=FOUNDING_GROUP):

    victims = {c["victim"] for c in public_crimes(cat, group=group)}
    rows = (actor.history.beginning or {}).get("brook_life_events", [])
    if not isinstance(rows, list):
        raise ValueError("The source life-event history needs review")
    result = []
    seen = set()
    for event in rows:
        source = _snapshot(event)
        if source["key"] in seen:
            raise ValueError("The source life-event keys are duplicated")
        seen.add(source["key"])
        involved = set(source["involved"])
        if (
            source["moon"] <= current
            and str(actor.ID) in involved
            and str(cat.ID) in involved
            and victims & involved
        ):
            result.append(source)
    return result


def disclose(
    owner, game, identifier, source_key, *, expected_clan, expected_tick, event_factory
):
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or _tick(game) != expected_tick
    ):
        raise ValueError("The public testimony world changed")
    actor = game.clan.your_cat
    cat = owner.all_cats.get(identifier)
    group = council_group(owner, game, cat)
    key = _crime_key(cat, game.clan.age, group=group)
    if not key:
        raise ValueError("Public testimony needs a revealed murder case")
    row = read(cat, game.clan.age)
    same_case = row is not None and case_group(row) == group
    if same_case and row.get("evidence_policy") not in (None, POLICY):
        raise ValueError("The saved hearing evidence policy needs review")
    if same_case and row["stage"] not in ("pending", "heard"):
        raise ValueError("This case is not accepting council testimony")
    matches = [
        e
        for e in sources(actor, cat, game.clan.age, group=group)
        if e["key"] == source_key
    ]
    if len(matches) != 1:
        raise ValueError("Choose a relevant account from the player's own history")
    source = matches[0]
    entries = _entries(cat, game.clan.age)
    existing = [
        e
        for e in entries
        if case_group(e) == group
        and e["speaker"] == str(actor.ID)
        and e["source"]["key"] == source_key
    ]
    if existing:
        if existing[0]["source"] != source:
            raise ValueError("The previously disclosed source account changed")
        return existing[0]
    victims = sorted(
        {c["victim"] for c in public_crimes(cat, group=group)} & set(source["involved"])
    )
    entry = dict(
        speaker=str(actor.ID),
        accused=str(cat.ID),
        victim_ids=victims,
        source=deepcopy(source),
        source_sha256=_fingerprint(source),
        disclosed_moon=game.clan.age,
        clan_group=group,
        consent="player_chose_public_council_disclosure",
    )
    with _changing(owner, game):
        if cat.history.beginning is None:
            cat.history.beginning = {}
        if row is not None and (
            not same_case or row["stage"] == "heard" or row["crime_key"] != key
        ):
            from .hearing_progress import reopen

            reopen(
                cat,
                game,
                "new_public_testimony" if same_case else "changed_council",
                key,
                group=group,
                owner=owner,
            )
        if KEY not in cat.history.beginning:
            cat.history.beginning[KEY] = dict(schema=1, entries=[])
        cat.history.beginning[KEY]["entries"].append(entry)
        _emit(
            f"{actor.name} shares an account with the council about {cat.name}'s case. "
            "The testimony is available under Hearings in the Leader's Den.",
            [actor, cat],
            game,
            event_factory,
        )
    return entry


def evidence(cat, current, victims, *, group=FOUNDING_GROUP):

    return [
        dict(
            key=e["source"]["key"],
            moon=e["source"]["moon"],
            text=e["source"]["text"],
            speaker=e["speaker"],
            disclosed_moon=e["disclosed_moon"],
            source_sha256=e["source_sha256"],
        )
        for e in _entries(cat, current)
        if case_group(e) == group and set(e["victim_ids"]) & set(victims)
    ]
