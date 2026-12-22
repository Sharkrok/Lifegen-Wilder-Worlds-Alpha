from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from math import ceil

from .hearing_jurisdiction import (
    FOUNDING_GROUP,
    current_group,
    member,
    official,
    shunned,
)
from .hearings import public_crimes


@dataclass(frozen=True)
class Objection:
    key: str
    leader: str
    group: str
    severity: int
    summary: str
    source: str
    public: bool
    known_ids: tuple[str, ...]

    def record(self):
        result = asdict(self)
        result["known_ids"] = list(self.known_ids)
        return result


@dataclass(frozen=True)
class Ballot:
    cat: str
    supports: bool
    reason: str


def roster(owner, group):
    return tuple(cat for cat in owner.all_cats.values() if member(cat, group))


def opposes(cat, leader):
    relation = cat.relationships.get(leader.ID)
    return bool(
        relation
        and relation.like <= -40
        and min(relation.trust, relation.respect) <= -20
    )


def enough_opposition(members, leader):
    return sum(opposes(cat, leader) for cat in members) >= max(3, ceil(len(members) / 2))


def qualification(actor, owner, game):
    group = current_group(actor, game.clan)
    if (
        group is None
        or owner.all_cats.get(str(actor.ID)) is not actor
        or actor.moons < 6
        or shunned(actor, group)
    ):
        return (
            "An eligible Clan member aged six moons or older must raise the objections."
        )
    leader = official(owner, game.clan, group, "leader")
    if (
        leader is None
        or owner.all_cats.get(str(leader.ID)) is not leader
        or str(leader.status.rank) != "leader"
    ):
        return "This Clan has no current leader to challenge."
    if actor is leader:
        return "A leader may retire, but cannot bring a challenge against themself."
    if str(actor.status.rank) == "deputy" or actor is official(
        owner, game.clan, group, "deputy"
    ):
        return "The deputy cannot initiate a leadership challenge."
    members = roster(owner, group)
    if not enough_opposition(members, leader):
        return "Opposition has not spread through enough of the Clan to bring a formal motion."
    return ""


def recorded_objections(leader, group, game):

    result = []
    for crime in public_crimes(leader, require_shunned=False, group=group):
        victim, moon = crime.get("victim"), crime.get("moon")
        if (
            not isinstance(victim, str)
            or not victim
            or type(moon) is not int
            or not 0 <= moon <= game.clan.age
        ):
            raise ValueError("The recorded public leadership objection needs review.")
        result.append(
            Objection(
                f"public-killing|{leader.ID}|{victim}|{moon}",
                str(leader.ID),
                group,
                3,
                f"The Clan confirmed that the leader killed a cat in moon {moon}.",
                "public_murder",
                True,
                (),
            )
        )

    for item in (leader.history.beginning or {}).get("brook_code_incidents", ()):
        if (
            not isinstance(item, dict)
            or item.get("confirmed") is not True
            or str(item.get("responsible_id")) != str(leader.ID)
        ):
            continue
        if (
            not isinstance(item.get("key"), str)
            or not item["key"]
            or type(item.get("severity")) is not int
            or item["severity"] == 0
            or type(item.get("moon")) is not int
            or not 0 <= item["moon"] <= game.clan.age
            or not isinstance(item.get("text"), str)
            or not isinstance(item.get("known_ids", []), list)
        ):
            raise ValueError("The recorded leadership incident needs review.")
        if item.get("clan_group", FOUNDING_GROUP) != group:
            continue
        known = tuple(
            dict.fromkeys(str(key) for key in item.get("known_ids", ()) if key)
        )
        result.append(
            Objection(
                "incident|" + item["key"],
                str(leader.ID),
                group,
                item["severity"],
                item["text"],
                "recorded_incident",
                item.get("public") is True,
                known,
            )
        )
    from .clan_customs import breaches, RULES, settled

    for entry in breaches(leader, group, game):
        witness, rule, week = entry["witness"], entry["rule"], entry["week"]
        if settled(entry, game):
            continue
        result.append(Objection(
            f"code|{leader.ID}|{group}|{week}|{rule}|{witness}",
            str(leader.ID), group, 1, RULES[rule][0], "clan_code", False, (witness,),
        ))
    return tuple({row.key: row for row in result}.values())


def personal_objections(cat, leader, group):

    result = []
    for item in (cat.history.beginning or {}).get("ww_leader_injury_reactions", ()):
        if not isinstance(item, dict) or str(item.get("responsible")) != str(leader.ID):
            continue
        if (
            not isinstance(item.get("injuries"), list)
            or not item["injuries"]
            or "source" not in item
        ):
            raise ValueError("The personal leadership injury account needs review.")
        source = json.dumps(item["source"], sort_keys=True, ensure_ascii=True)
        fingerprint = sha256(source.encode()).hexdigest()
        result.append(
            Objection(
                f"injury|{leader.ID}|{cat.ID}|{fingerprint}",
                str(leader.ID),
                group,
                3,
                "An injury in this cat’s own account is attributed to the leader’s orders.",
                "personal_injury",
                False,
                (str(cat.ID),),
            )
        )
    return tuple({row.key: row for row in result}.values())


def personal_protection(cat, leader, group):

    ledger = (cat.history.beginning or {}).get("ww_rescue_rewards", {})
    if not isinstance(ledger, dict):
        raise ValueError(
            "The saved rescue accounts need review before this leadership judgment."
        )
    result = {}
    for receipt, row in ledger.items():
        if (
            not isinstance(receipt, str)
            or not receipt
            or not isinstance(row, dict)
            or type(row.get("version")) is not int
            or row["version"] != 1
            or type(row.get("moon")) is not int
            or row["moon"] < 0
            or not isinstance(row.get("pairs"), list)
            or not isinstance(row.get("outcomes"), list)
        ):
            raise ValueError(
                "The saved rescue account needs review before this leadership judgment."
            )
        for outcome in row["outcomes"]:
            if not isinstance(outcome, dict):
                raise ValueError(
                    "The saved rescue participants need review before this leadership judgment."
                )
            if (outcome.get("rescuer"), outcome.get("rescued")) != (
                str(leader.ID),
                str(cat.ID),
            ):
                continue
            if (
                outcome.get("receipt") != receipt
                or [str(leader.ID), str(cat.ID)] not in row["pairs"]
                or cat is leader
            ):
                raise ValueError(
                    "The saved rescue identity needs review before this leadership judgment."
                )
            key = (
                "rescue|"
                + str(leader.ID)
                + "|"
                + str(cat.ID)
                + "|"
                + sha256(receipt.encode()).hexdigest()
            )
            result[key] = Objection(
                key,
                str(leader.ID),
                group,
                -2,
                "This cat remembers being rescued by the leader.",
                "personal_rescue",
                False,
                (str(cat.ID),),
            )
    return tuple(result.values())


def known_objections(cat, leader, group, objections=()):
    known = {
        row.key: row
        for row in objections
        if isinstance(row, Objection)
        and row.leader == str(leader.ID)
        and row.group == group
        and (row.public or str(cat.ID) in row.known_ids)
    }
    for row in (
        *personal_objections(cat, leader, group),
        *personal_protection(cat, leader, group),
    ):
        known.setdefault(row.key, row)
    return tuple(known.values())


def vote(cat, leader, group, objections=(), *, proposer=None, presented=False, owner=None, game=None):
    if cat is leader:
        return Ballot(str(cat.ID), False, "The challenged leader opposes removal.")
    if cat.moons < 6:
        return Ballot(str(cat.ID), False, "Too young to give an independent judgment.")
    if cat is proposer:
        return Ballot(str(cat.ID), True, "Raises the objections against the leader.")

    known = (
        tuple(
            row
            for row in objections
            if row.public and row.leader == str(leader.ID) and row.group == group
        )
        + personal_protection(cat, leader, group)
        if presented
        else known_objections(cat, leader, group, objections)
    )
    harm = sum(row.severity for row in known if row.severity > 0)
    good = sum(-row.severity for row in known if row.severity < 0)
    relation = cat.relationships.get(leader.ID)
    liking, trust, respect = [
        getattr(relation, field, 0) for field in ("like", "trust", "respect")
    ]
    fairness = max(0, min(16, getattr(cat.personality, "lawfulness", 8))) / 16
    score = (
        harm * (0.8 + fairness) - good * 0.5 - liking / 30 - trust / 35 - respect / 45
    )
    if (not presented and owner is not None and game is not None
            and any(row.source == "public_murder" for row in known)):
        from .case_conversations import influence

        score += influence(cat, leader, group, owner, game, challenge=True)
    if str(cat.personality.trait).lower() in (
        "bloodthirsty",
        "cold",
        "vengeful",
        "dark-minded",
    ):
        score -= 3
    return Ballot(
        str(cat.ID),
        score >= 3,
        "Finds the leadership unacceptable."
        if score >= 3
        else "Remains unconvinced or loyal to the leader.",
    )


def tally(actor, owner, game, *, objections=None):
    error = qualification(actor, owner, game)
    if error:
        raise ValueError(error)
    group = current_group(actor, game.clan)
    leader = official(owner, game.clan, group, "leader")
    members = roster(owner, group)
    evidence = (
        recorded_objections(leader, group, game)
        if objections is None
        else tuple(objections)
    )
    ballots = tuple(
        vote(cat, leader, group, evidence, proposer=actor, owner=owner, game=game) for cat in members
    )
    medics = tuple(cat for cat in members if str(cat.status.rank) == "medicine cat")
    votes = {row.cat: row.supports for row in ballots}
    supporters = sum(row.supports for row in ballots)
    required = ceil(3 * len(members) / 4)
    return dict(
        group=group,
        leader=str(leader.ID),
        proposer=str(actor.ID),
        members=[str(cat.ID) for cat in members],
        medicine_cats=[str(cat.ID) for cat in medics],
        required=required,
        supporters=supporters,
        ballots=[asdict(row) for row in ballots],
        objections=[row.record() for row in evidence if row.public],
        enough_support=supporters >= required,
        medicine_agree=bool(medics) and all(votes[str(cat.ID)] for cat in medics),
    )
