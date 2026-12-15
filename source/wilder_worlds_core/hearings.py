from contextlib import contextmanager
from copy import deepcopy
import random
from .object_graph import Graph
from .hearing_jurisdiction import (
    FOUNDING_GROUP,
    case_group,
    council_group,
    disclosure_groups,
    member,
    shunned,
)
from integration.quarter_moon.clock import Calendar

KEY = "brook_murder_trial"


def public_crimes(cat, *, require_shunned=True, group=FOUNDING_GROUP):
    if cat is None or cat.dead:
        return []
    if require_shunned and not shunned(cat, group):
        return []
    value = getattr(cat.history, "murder", None) or {}
    rows = value.get("is_murderer", [])
    if not isinstance(rows, list):
        raise ValueError("The saved public crime record needs review")
    result = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("The saved public crime record needs review")
        reveal = row.get("revealed") or {}
        if not isinstance(reveal, dict):
            raise ValueError("The saved crime disclosure needs review")
        if group in disclosure_groups(reveal):
            result.append(row)
    return result


def _crime_key(cat, current, *, require_shunned=True, group=FOUNDING_GROUP):
    crimes = public_crimes(cat, require_shunned=require_shunned, group=group)
    for row in crimes:
        if (
            not isinstance(row.get("victim"), str)
            or not row["victim"]
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= current
        ):
            raise ValueError("The public crime evidence needs review")
    return "|".join(
        sorted(str(row["victim"]) + ":" + str(row["moon"]) for row in crimes)
    )


def read(cat, current):
    beginning = cat.history.beginning
    if beginning is None:
        return None
    if not isinstance(beginning, dict):
        raise ValueError("The hearing history needs review")
    row = beginning.get(KEY)
    if row is None:
        return None
    if (
        not isinstance(row, dict)
        or any(k in row for k in ("schema", "version"))
        or row.get("stage") not in ("pending", "heard", "continued", "resolved")
        or row.get("accused_id") != str(cat.ID)
        or not isinstance(row.get("crime_key"), str)
        or not isinstance(case_group(row), str)
        or not case_group(row)
        or type(row.get("opened_moon")) is not int
        or not 0 <= row["opened_moon"] <= current
        or type(row.get("leader_at_charge")) is not bool
        or not isinstance(row.get("hearings"), list)
    ):
        raise ValueError("The saved hearing needs review")
    return row


def _case(cat, game):
    return read(cat, game.clan.age)


def _tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


@contextmanager
def _changing(owner, game, *, rng=None):
    graph = Graph()
    clan = game.clan
    player = clan.your_cat
    clock = _tick(game)
    registry = dict(owner.all_cats)
    events = game.cur_events_list
    before = random.getstate()
    graph.object(clan)
    graph.visit(events)
    graph.visit(owner.all_cats)
    attributes = {
        name: getattr(owner, name)
        for name in (
            "all_cats_list",
            "ordered_cat_list",
            "outside_cats",
            "_living_clan_cache",
            "_living_clan_cache_len",
        )
        if hasattr(owner, name)
    }
    for value in attributes.values():
        graph.visit(value)
    for cat in registry.values():
        graph.object(cat)
        for name in ("history", "status", "name", "personality", "pelt", "skills"):
            graph.object(getattr(cat, name, None))
        graph.visit(cat.relationships)
        for relation in cat.relationships.values():
            graph.object(relation)
    rng_before = rng.getstate() if rng is not None else None
    try:
        yield
        if (
            game.clan is not clan
            or clan.your_cat is not player
            or _tick(game) != clock
            or game.cur_events_list is not events
            or owner.all_cats.keys() != registry.keys()
            or any(owner.all_cats[key] is not value for key, value in registry.items())
        ):
            raise ValueError("The hearing world changed before completion")
    except BaseException:
        graph.restore()
        game.clan = clan
        game.cur_events_list = events
        random.setstate(before)
        for name, value in attributes.items():
            setattr(owner, name, value)
        if rng is not None:
            rng.setstate(rng_before)
        raise


def _emit(text, cats, game, event_factory):
    unique = {str(cat.ID): cat for cat in cats if cat is not None}
    game.cur_events_list.append(
        event_factory(
            text,
            ["misc", "relation"],
            [cat.ID for cat in unique.values()],
            {"trial_" + identifier: cat for identifier, cat in unique.items()},
        )
    )


def prepare(owner, game, identifier, *, expected_clan, expected_tick, event_factory):
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or _tick(game) != expected_tick
    ):
        raise ValueError("The hearing world changed")
    cat = owner.all_cats.get(identifier)
    group = council_group(owner, game, cat)
    key = _crime_key(cat, game.clan.age, group=group)
    if not key:
        raise ValueError("A hearing needs revealed public crime evidence")
    row = read(cat, game.clan.age)
    from .hearing_evidence import POLICY

    if row is not None and row.get("evidence_policy") not in (None, POLICY):
        raise ValueError("The saved hearing evidence policy needs review")
    switched = row is not None and case_group(row) != group
    changed = row is not None and row["crime_key"] != key
    legacy = (
        row is not None
        and row["stage"] == "heard"
        and row.get("evidence_policy") is None
    )
    if (
        row is not None
        and not (switched or changed or legacy)
        and row["stage"] == "heard"
    ):
        return row
    if (
        row is not None
        and not (switched or changed or legacy)
        and row["stage"] != "pending"
    ):
        raise ValueError("This hearing is not awaiting council review")
    with _changing(owner, game):
        if row is None or switched or changed or legacy:
            from .hearing_progress import reopen

            reason = (
                "changed_council"
                if switched
                else "changed_public_crimes"
                if changed
                else "public_evidence_review"
            )
            row = reopen(cat, game, reason, key, group=group, owner=owner)
        _prepare_retained(cat, owner, game, event_factory)
    return row


def _prepare_retained(cat, owner, game, event_factory, *, announce=True):
    row = _case(cat, game)
    if not row or row["stage"] == "heard":
        return False
    group = case_group(row)
    crimes = public_crimes(cat, group=group)
    victims = [owner.fetch_cat(c.get("victim")) for c in crimes]
    victims = [c for c in victims if c]
    victimids = {str(c.ID) for c in victims}
    from .hearing_evidence import evidence as public_evidence, POLICY

    evidence = public_evidence(cat, game.clan.age, victimids, group=group)
    votes = []
    for c in owner.all_cats_list:
        if c is cat or c.moons < 12 or not member(c, group):
            continue
        if shunned(c, group):
            continue
        rel = c.relationships.get(cat.ID)
        like = getattr(rel, "like", 0)
        trust = getattr(rel, "trust", 0)
        respect = getattr(rel, "respect", 0)
        trait = str(c.personality.trait).lower()
        harsh = trait in (
            "bloodthirsty",
            "vengeful",
            "cold",
            "strict",
            "ambitious",
            "sneaky",
        )
        loss = max(
            [0]
            + [
                max(
                    getattr(c.relationships.get(v.ID), "like", 0),
                    getattr(c.relationships.get(v.ID), "romance", 0),
                )
                for v in victims
            ]
        )
        score = (
            like * 0.45
            + trust * 0.35
            + respect * 0.2
            + (30 if harsh else -20)
            - max(0, loss) * 0.7
            - 10 * (len(crimes) - 1)
        )
        vote = (
            "restore"
            if score >= 45 and trust >= 35
            else "probation"
            if score >= 5
            else "exile"
            if score < -25
            else "continue_shunning"
        )
        votes.append(
            {
                "id": str(c.ID),
                "name": str(c.name),
                "role": str(getattr(c.status.rank, "value", c.status.rank)),
                "trait": trait,
                "vote": vote,
                "score": score,
                "trust": trust,
            }
        )
    count = max(1, len(votes))
    support = sum((v["vote"] == "restore" for v in votes)) / count
    lenient = sum((v["vote"] in ("restore", "probation") for v in votes)) / count
    officials = [v for v in votes if v["role"] in ("deputy", "medicine cat")]
    restore = (
        support >= 0.85
        and bool(officials)
        and all((v["vote"] == "restore" for v in officials))
    )
    allowed = ["continue_shunning", "exile"]
    if lenient >= 0.65:
        allowed.append("probation")
    if row.get("leader_at_charge") and restore:
        allowed.append("restore_leadership")
    row.update(
        stage="heard",
        heard_moon=int(game.clan.age),
        votes=votes,
        evidence=evidence[-12:],
        evidence_policy=POLICY,
        victim_ids=list(victimids),
        allowed=allowed,
        rehabilitation_moons=12 if len(crimes) == 1 else 24,
    )
    row["hearings"].append(
        {
            "moon": int(game.clan.age),
            "votes": votes,
            "evidence_keys": [e["key"] for e in evidence],
        }
    )
    names = ", ".join((str(v.name) for v in victims)) or "the recorded victim"
    officials_text = (
        "; ".join(
            (
                v["name"]
                + " ("
                + v["role"]
                + ") recommends "
                + v["vote"].replace("_", " ")
                for v in officials
            )
        )
        or "No eligible deputy or medicine cat attends the hearing."
    )
    totals = ", ".join(
        (
            str(sum((v["vote"] == k for v in votes))) + " " + k.replace("_", " ")
            for k in ("restore", "probation", "continue_shunning", "exile")
        )
    )
    reasons = "No verified motive or self-defence evidence has been recorded; the council does not assume that the victim deserved death."
    from .murder_confessions import public_accounts, council_account

    confessions = [
        c
        for c in public_accounts(cat, game.clan.age, group)
        if str(c.get("victim_id")) in victimids
    ]
    if confessions:
        statements = []
        for claim in confessions:
            if claim.get("verification") == "recorded_incident":
                statements.append(
                    "The accused cites an earlier incident. The saved claim alone does not establish what the council knows; only explicitly disclosed testimony is presented. A grievance is not proof of self-defence or justification."
                )
            elif claim.get("verification") == "disproved":
                statements.append(
                    "The accused's account has been disproved. The deception further damages trust."
                )
            elif claim.get("verification") == "unverified_claim":
                statements.append(
                    "The accused has offered an account. This remains unverified and is not accepted as fact."
                )
        if statements:
            reasons = " ".join(statements)
        row["confession_evidence"] = [
            dict(
                victim_id=str(c.get("victim_id")),
                verification=c.get("verification"),
                **council_account(c),
            )
            for c in confessions
        ]
    detail = " ".join((e["text"][:450] for e in evidence[-2:]))
    row["hearing_text"] = (
        f"The Clan holds a murder hearing for {cat.name}, concerning {names}. {reasons} "
        + ("Recorded evidence: " + detail + " " if detail else "")
        + f"They discuss the accused's {cat.personality.trait} temperament, danger to Clanmates and damaged trust. {officials_text} Warrior and official opinions: {totals}. Any return to ordinary duties requires supervised probation; rebuilding trust is expected to take at least {row['rehabilitation_moons']} moons. Leadership restoration requires overwhelming support from the council and every attending official."
    )
    notice = (
        f"The council has heard {cat.name}'s case. "
        "Review the testimony and recommendations under Hearings in the Leader's Den."
    )
    if announce:
        _emit(notice, [cat], game, event_factory)
    return True
