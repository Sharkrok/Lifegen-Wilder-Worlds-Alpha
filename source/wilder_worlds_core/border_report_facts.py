from copy import deepcopy

from . import border_hunts as hunts, social_news as news
from .hearing_jurisdiction import current_group, official
from .recovery_moments import present
from .services import rank

KEY = "ww_border_office_reports"
URGENT = frozenset(("fatal_attack", "bitten", "chased"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def case(source, group):
    return news.seal(
        ["border-report", source["incident"]["world"], source["incident"]["id"], group]
    )


def source_valid(source):
    if (
        not isinstance(source, dict)
        or source.get("mode") not in ("witness", "confidence", "office")
        or not hunts.valid(source.get("incident"))
        or not isinstance(source.get("witness"), str)
        or source["witness"] not in source["incident"]["witnesses"]
    ):
        return False
    if source["mode"] == "witness":
        return source.get("confidence") is None
    if source["mode"] == "office":
        basis = source.get("basis")
        previous = source.get("previous")
        return (
            isinstance(basis, dict)
            and basis.get("mode") in ("witness", "confidence")
            and source_valid(basis)
            and source["incident"] == basis["incident"]
            and source["witness"] == basis["witness"]
            and isinstance(source.get("original_reporter"), str)
            and isinstance(source.get("relays"), list)
            and bool(source["relays"])
            and all(isinstance(i, str) for i in source["relays"])
            and len(set(source["relays"])) == len(source["relays"])
            and isinstance(previous, dict)
            and previous.get("officer") == source["relays"][-1]
            and all(
                isinstance(previous.get(k), str) and previous[k]
                for k in ("id", "signature", "reporter", "officer", "text")
            )
            and type(previous.get("tick")) is int
            and previous["tick"] >= source["incident"]["tick"]
        )
    fact = source.get("confidence")
    return (
        isinstance(fact, dict)
        and fact.get("kind") == "confidence"
        and fact.get("private") is True
        and isinstance(fact.get("origin"), dict)
        and fact["origin"].get("incident") == source["incident"]["id"]
        and fact["origin"].get("speaker") == source["witness"]
        and fact.get("uid") == news.seal(fact["origin"])
        and fact.get("topic") == "border_hunt"
    )


def source(cat, incident):
    return dict(
        mode="witness", witness=cat.ID, incident=deepcopy(incident), confidence=None
    )


def described(source):

    incident = source["incident"]
    ids = [
        source["witness"],
        *incident.get(
            "visible",
            [
                incident["hunter"],
                *([incident["contact"]] if incident["contact"] else []),
            ],
        ),
    ]
    if source["mode"] == "office":
        ids.extend(
            [
                *source["relays"],
                source["original_reporter"],
                source["previous"]["reporter"],
            ]
        )
    return list(dict.fromkeys(ids))


def sources(cat, owner, game):

    result = []
    for incident in hunts.read(cat)["accounts"]:
        if (
            incident["world"] == str(game.clan.name)
            and 0 <= news.tick(game) - incident["tick"] <= news.MAX_NEWS_AGE
        ):
            result.append(source(cat, incident))

    book = news.book(cat)
    for entry in (book or {}).get("known", {}).values():
        if not isinstance(entry, dict) or not isinstance(entry.get("sources"), dict):
            continue
        for saved in entry["sources"].values():
            if (
                not isinstance(saved, dict)
                or saved.get("method") != news.METHOD
                or saved.get("listener") != cat.ID
            ):
                continue
            fact = saved.get("fact")
            if (
                not news.valid(fact, game, owner)
                or fact.get("topic") != "border_hunt"
                or not 0 <= news.tick(game) - fact["tick"] <= news.MAX_NEWS_AGE
            ):
                continue
            witness = owner.all_cats.get(fact["origin"].get("speaker"))
            if witness is None or saved.get("speaker") != witness.ID:
                continue
            incident = next(
                (
                    row
                    for row in hunts.read(witness)["accounts"]
                    if row["id"] == fact["origin"].get("incident")
                ),
                None,
            )
            if incident is not None:
                result.append(
                    dict(
                        mode="confidence",
                        witness=witness.ID,
                        incident=incident,
                        confidence=deepcopy(fact),
                        promised=saved.get("pledged") is True,
                    )
                )
    from .border_reports import read

    for report in read(cat)["reports"]:
        if (
            report["officer"] != cat.ID
            or not 0 <= news.tick(game) - report["tick"] <= news.MAX_NEWS_AGE
        ):
            continue
        earlier = report["source"]
        root = earlier["basis"] if earlier["mode"] == "office" else earlier
        relays = [*earlier.get("relays", []), cat.ID]
        if len(set(relays)) != len(relays):
            continue
        result.append(
            dict(
                mode="office",
                witness=root["witness"],
                incident=deepcopy(root["incident"]),
                basis=deepcopy(root),
                original_reporter=earlier.get("original_reporter", report["reporter"]),
                relays=relays,
                previous={
                    k: deepcopy(report[k])
                    for k in ("id", "signature", "reporter", "officer", "tick", "text")
                },
            )
        )

    distinct = {}
    for item in result:
        identity = item["incident"]["id"]
        order = {"office": 0, "confidence": 1, "witness": 2}
        if (
            identity not in distinct
            or order[item["mode"]] > order[distinct[identity]["mode"]]
        ):
            distinct[identity] = item
    return list(distinct.values())


def can_speak(cat, group, owner, game):
    return (
        present(cat, owner, game)
        and current_group(cat, game.clan) == group
        and not getattr(cat, "example", False)
        and cat.moons >= 6
        and not cat.status.is_shunned(group)
    )


def officers(group, owner, game):
    return [
        cat
        for role in ("leader", "deputy")
        if (cat := official(owner, game.clan, group, role)) is not None
        and can_speak(cat, group, owner, game)
    ]


def willing(speaker, officer, source):

    if source["mode"] == "office":
        return rank(speaker) == "deputy" and rank(officer) == "leader"
    if source["mode"] != "witness":
        return False
    row = source["incident"]
    if row["kind"] in URGENT:
        return True
    if row["kind"] in ("stop", "miss", "unseen_miss"):
        return False
    if speaker.ID == row["contact"] or rank(speaker) in ("leader", "deputy"):
        return True
    lawful = getattr(speaker.personality, "lawfulness", 8)
    if speaker.ID == row["hunter"]:
        return lawful >= 12
    relation = speaker.relationships.get(officer.ID)
    return lawful >= 10 or getattr(relation, "trust", 0) >= 35


def authority(cat, group, owner, game):
    return next(
        (rank(item) for item in officers(group, owner, game) if item is cat), None
    )


def opening(source, reporter, owner):
    incident = source["incident"]
    if source["mode"] == "office":
        return (
            str(reporter.name)
            + " relays an office report previously received from "
            + str(owner.all_cats[source["previous"]["reporter"]].name)
            + ". This is a relayed account, not a new eyewitness statement.\n\n"
            + source["previous"]["text"]
        )
    if source["mode"] == "confidence":
        witness = owner.all_cats[source["witness"]]
        return (
            str(reporter.name)
            + " recounts a private confidence from "
            + str(witness.name)
            + ". This is a secondhand account, not something "
            + str(reporter.name)
            + " witnessed.\n\n"
            + source["confidence"]["statement"]
        )
    return (
        str(reporter.name)
        + " gives a firsthand account of the border hunt.\n\n"
        + incident["account"]
    )


def context(actor, reporter, officer, source, group, owner, game):
    require(
        source_valid(source), "This account no longer has its original witness source."
    )
    incident = source["incident"]
    require(
        group in (incident["group"], incident["neighbor"]),
        "This report concerns a different pair of Clans.",
    )
    require(
        all(can_speak(cat, group, owner, game) for cat in (actor, reporter, officer)),
        "The cats need to be present in the same camp to discuss this report.",
    )
    require(
        authority(officer, group, owner, game) is not None,
        "The receiving cat no longer holds that office.",
    )
    require(
        actor is reporter or actor is officer,
        "You need to take part in this discussion.",
    )
    parties = list(dict.fromkeys((actor.ID, reporter.ID, officer.ID)))
    value = dict(
        schema=1,
        world=str(game.clan.name),
        tick=news.tick(game),
        group=group,
        actor=actor.ID,
        reporter=reporter.ID,
        officer=officer.ID,
        role=rank(officer),
        case=case(source, group),
        source=deepcopy(source),
        parties=parties,
        names={i: str(owner.all_cats[i].name) for i in parties},
        disposition=dict(
            trait=str(officer.personality.trait),
            lawful=getattr(officer.personality, "lawfulness", 8),
            aggression=getattr(officer.personality, "aggression", 8),
        ),
    )
    value["seal"] = news.seal(value)
    return value
