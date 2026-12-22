from hashlib import sha256
from html import escape
import json
from wilder_worlds_core import hearings
from wilder_worlds_core.hearing_decisions import review_heard
from wilder_worlds_core.hearing_jurisdiction import case_group, current_group
from . import leadership
from .state import read, NEWS_HEADING, NO_PUBLIC_NEWS


def public_facts(owner, game):

    facts = []
    seen = set()
    groups = [("1", game.clan)] + [
        (str(clan.group_ID), clan) for clan in game.clan.all_other_clans
    ]
    labels = {
        group: str(clan.name)
        if str(clan.name).endswith("Clan")
        else str(clan.name) + "Clan"
        for group, clan in groups
    }
    phrases = {
        "continue_shunning": "will remain shunned, with another review after three moons",
        "exile": "is exiled for murder",
        "probation": "may remain as a supervised warrior on probation, without their former office",
        "restore_leadership": "is restored to leadership after overwhelming council support",
    }
    for cat in owner.all_cats.values():
        beginning = cat.history.beginning or {}
        rows = [beginning.get(hearings.KEY)]
        archive = beginning.get("brook_murder_trial_archive", [])
        if not isinstance(archive, list):
            raise ValueError("The council news archive needs review")
        rows.extend(item.get("case") for item in archive if isinstance(item, dict))
        for row in rows:
            receipt = row.get("automatic_council") if isinstance(row, dict) else None
            if receipt is None:
                continue
            if (
                not isinstance(receipt, dict)
                or receipt.get("schema") != 1
                or receipt.get("group") not in labels
                or receipt["group"] != case_group(row)
                or receipt.get("accused") != str(cat.ID)
                or row.get("accused_id") != str(cat.ID)
                or not isinstance(receipt.get("name"), str)
                or not receipt["name"]
                or type(receipt.get("moon")) is not int
                or not 0 <= receipt["moon"] <= game.clan.age
                or row.get("decision_moon") != receipt["moon"]
                or row.get("decision") != receipt.get("decision")
                or receipt.get("decision") not in phrases
                or row.get("stage") not in ("continued", "resolved")
                or type(row.get("opened_moon")) is not int
                or not 0 <= row["opened_moon"] <= receipt["moon"]
                or not isinstance(row.get("crime_key"), str)
                or not row["crime_key"]
            ):
                raise ValueError("The saved public council receipt needs review")
            review_heard(row)
            key = (
                "council|"
                + sha256(
                    json.dumps(
                        [receipt, row["opened_moon"], row["crime_key"]],
                        sort_keys=True,
                        separators=(",", ":"),
                    ).encode()
                ).hexdigest()
            )
            if key in seen:
                continue
            seen.add(key)
            text = f"{labels[receipt['group']]}'s council has held a formal hearing. {receipt['name']} {phrases[receipt['decision']]}."
            facts.append(
                dict(
                    key=key,
                    group=receipt["group"],
                    text=text,
                    ids=[str(cat.ID)],
                    moon=receipt["moon"],
                )
            )
    return facts


def before_advance(owner, game, report, *, rng, event_factory, decide_background):

    saved = read(game) or {}
    resident = current_group(game.clan.your_cat, game.clan)
    proofs = {}
    for prior in reversed(saved.get("reports", [])):
        for group in prior.get("delegations", {}):
            absence = leadership.report_absence(prior, group)
            if (
                group not in proofs
                and type(absence.get("count")) is int
                and absence["count"] >= 6
            ):
                proofs[group] = (prior, absence)
    candidates = []
    for group, (prior, absence) in proofs.items():
        accused = leadership.urgent(game, owner=owner, group=group)
        row = hearings.read(accused, game.clan.age) if accused is not None else None
        if (
            row is not None
            and absence["leader_id"] == str(accused.ID)
            and any(
                r["id"] == row.get("demanded_at_gathering")
                for r in saved.get("reports", [])
            )
        ):
            candidates.append((group, accused, prior))
    fresh = (
        report is not None
        and report.get("moon") == game.clan.age
        and not report.get("delivered")
    )
    outcome = (
        leadership.verdict_note(owner, game, report)
        if fresh and report.get("phase") == "absent"
        else None
    )
    pending_facts = (
        [
            row
            for row in public_facts(owner, game)
            if row["key"] not in saved.get("announced_facts", [])
        ]
        if fresh
        else []
    )
    if not candidates and not pending_facts and not outcome:
        return None

    with hearings._changing(owner, game, rng=rng):
        required = None
        for group, accused, prior in candidates:
            if group == resident:
                if report is None or report.get("phase") not in (
                    "selection",
                    "invitation",
                    "active",
                    "farewell",
                ):
                    row = leadership.trial_record(
                        accused, game, owner=owner, group=group
                    )
                    if fresh and leadership.report_absence(report, group).get(
                        "leader_id"
                    ) == str(accused.ID):
                        row["demanded_at_gathering"] = report["id"]
                    required = dict(
                        status="hearing_required",
                        accused_id=str(accused.ID),
                        report=report if fresh else prior,
                    )
            else:
                leadership.trial_record(accused, game, owner=owner, group=group)
                decide_background(
                    owner,
                    game,
                    str(accused.ID),
                    group=group,
                    expected_clan=game.clan,
                    expected_tick=hearings._tick(game),
                    event_factory=event_factory,
                    rng=rng,
                )
        if fresh:
            if outcome:
                report["hearing_outcome"] = outcome
            announced = saved.setdefault("announced_facts", [])
            for fact in public_facts(owner, game):
                if fact["key"] in announced:
                    continue
                report["facts"].append(dict(fact, moon=report["moon"]))
                if report["summary"] == NEWS_HEADING + NO_PUBLIC_NEWS:
                    report["summary"] = NEWS_HEADING + escape(fact["text"])
                else:
                    report["summary"] += "<br><br>" + escape(fact["text"])
                announced.append(fact["key"])
        return required
