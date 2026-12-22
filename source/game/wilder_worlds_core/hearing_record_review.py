from types import SimpleNamespace
from .hearings import KEY, read, confirmed_killing
from .hearing_decisions import ACTIONS, review_heard
from .hearing_evidence import KEY as TESTIMONY, POLICY, _entries, evidence
from .hearing_jurisdiction import case_group, disclosure_groups
from .probation_review import review as review_probation

ARCHIVE = "brook_murder_trial_archive"
CONFESSIONS = "brook_murder_confessions"
FIELDS = (KEY, TESTIMONY, ARCHIVE, CONFESSIONS)


def need(value, field):
    if not value:
        raise ValueError("hearing." + field)


def crimes(key, current):
    need(isinstance(key, str) and bool(key), "crime_key")
    result = []
    for part in key.split("|"):
        victim, separator, moon = part.rpartition(":")
        need(
            bool(victim) and bool(separator) and moon.isascii() and moon.isdigit(),
            "crime_key",
        )
        age = int(moon)
        need(str(age) == moon and age <= current, "crime_moon")
        result.append((victim, age))
    need(
        len(set(result)) == len(result)
        and key == "|".join(sorted(v + ":" + str(m) for v, m in result)),
        "crime_order",
    )
    return result


def public_records(cat, current, *, group=None, include_private=False):
    value = getattr(cat.history, "murder", None) or {}
    need(isinstance(value, dict), "murder")
    rows = value.get("is_murderer", [])
    need(isinstance(rows, list), "murder_rows")
    result = []
    for row in rows:
        need(isinstance(row, dict), "murder_row")
        if not confirmed_killing(row):
            continue
        reveal = row.get("revealed") or {}
        need(isinstance(reveal, dict), "disclosure")
        groups = disclosure_groups(reveal)
        if not include_private and (
            not groups if group is None else group not in groups
        ):
            continue
        victim = row.get("victim")
        moon = row.get("moon")
        need(
            isinstance(victim, str)
            and bool(victim)
            and type(moon) is int
            and 0 <= moon <= current,
            "public_crime",
        )
        result.append((victim, moon))
    need(len(set(result)) == len(result), "duplicate_public_crime")
    return set(result)


def private_claims(rows, current, known, public):

    need(isinstance(rows, list), "private_claims")
    for claim in rows:
        need(isinstance(claim, dict), "private_claim")
        need(
            claim.get("victim_id") in known and isinstance(claim.get("text", ""), str),
            "private_claim_identity",
        )
        need(
            claim.get("verification")
            in ("recorded_incident", "disproved", "unverified_claim", "no_grievance"),
            "private_claim_verification",
        )
        if "fabricated" in claim:
            need(type(claim["fabricated"]) is bool, "fabricated_flag")
        if claim.get("fabricated"):
            linked = crimes(claim.get("crime_key"), current)
            need(
                len(linked) == 1
                and linked[0][0] == claim["victim_id"]
                and set(linked) <= public,
                "fabricated_crime_link",
            )
        for field in ("evidence_moon", "disproved_moon", "last_questioned_moon"):
            if field in claim:
                lower = -1 if field == "last_questioned_moon" else 0
                need(
                    type(claim[field]) is int and lower <= claim[field] <= current,
                    "private_claim_date",
                )
        if "disproved_by" in claim:
            need(claim["disproved_by"] in known, "private_claim_witness")
        if claim["verification"] == "disproved":
            need(
                claim.get("disproved_by") in known
                and type(claim.get("disproved_moon")) is int
                and isinstance(claim.get("disproof"), str)
                and bool(claim["disproof"]),
                "private_claim_disproof",
            )


def legacy_evidence(row, heard, current, known, public):

    rows = row.get("evidence")
    need(isinstance(rows, list) and len(rows) <= 12, "legacy_evidence")
    for item in rows:
        need(
            isinstance(item, dict)
            and isinstance(item.get("key"), str)
            and bool(item["key"])
            and isinstance(item.get("text"), str)
            and type(item.get("moon")) is int
            and 0 <= item["moon"] <= heard,
            "legacy_evidence_record",
        )
    keys = row["hearings"][-1]["evidence_keys"]
    need(all(isinstance(k, str) and bool(k) for k in keys), "legacy_evidence_keys")
    need([item["key"] for item in rows] == keys[-12:], "legacy_evidence_receipt")
    need(isinstance(row.get("hearing_text"), str), "legacy_hearing_text")
    private_claims(row.get("confession_evidence", []), current, known, public)


def case_record(
    cat, row, current, known, public, *, historical=False, evidence_current=None
):
    proxy = SimpleNamespace(ID=cat.ID, history=SimpleNamespace(beginning={KEY: row}))
    read(proxy, current)
    listed = crimes(row["crime_key"], current)
    victims = {v for v, m in listed}
    need(set(listed) <= public and victims <= known, "public_evidence_link")
    if not historical:
        need(set(listed) == public, "current_public_evidence")
    if "urgent" in row:
        need(type(row["urgent"]) is bool, "urgent")
    if "demanded_at_gathering" in row:
        need(
            isinstance(row["demanded_at_gathering"], str)
            and bool(row["demanded_at_gathering"]),
            "gathering_link",
        )
    if row["stage"] == "pending":
        need(
            row["hearings"] == []
            and not any(
                k in row for k in ("decision", "votes", "allowed", "probation_status")
            ),
            "pending",
        )
        return
    heard = row.get("heard_moon")
    need(type(heard) is int and row["opened_moon"] <= heard <= current, "heard_moon")
    review_heard(row)
    need(
        all(
            v["id"] in known and bool(v["id"]) and isinstance(v.get("name"), str)
            for v in row["votes"]
        ),
        "voter_identity",
    )
    need(
        isinstance(row.get("victim_ids"), list) and set(row["victim_ids"]) == victims,
        "victim_identity",
    )
    need(
        row["rehabilitation_moons"] == (12 if len(listed) == 1 else 24),
        "rehabilitation_duration",
    )
    need(bool(row["hearings"]), "hearing_receipts")
    previous = row["opened_moon"]
    for receipt in row["hearings"]:
        need(
            isinstance(receipt, dict)
            and type(receipt.get("moon")) is int
            and previous <= receipt["moon"] <= heard,
            "hearing_receipt_date",
        )
        previous = receipt["moon"]
        need(
            isinstance(receipt.get("votes"), list)
            and isinstance(receipt.get("evidence_keys"), list),
            "hearing_receipt",
        )
    need(
        previous == heard and row["hearings"][-1]["votes"] == row["votes"],
        "latest_council_receipt",
    )
    policy = row.get("evidence_policy")
    need(policy in (None, POLICY), "evidence_policy")
    if policy is None:
        legacy_evidence(row, heard, current, known, public)
    if policy == POLICY:
        expected = [
            e
            for e in evidence(
                cat,
                current if evidence_current is None else evidence_current,
                victims,
                group=case_group(row),
            )
            if e["disclosed_moon"] <= heard
        ]

        if historical:
            expected = expected[: len(row["hearings"][-1]["evidence_keys"])]
        need(row.get("evidence") == expected[-12:], "testimony_snapshot")
        need(
            row["hearings"][-1]["evidence_keys"] == [e["key"] for e in expected],
            "testimony_receipt",
        )
        for claim in row.get("confession_evidence", []):
            need(
                isinstance(claim, dict)
                and set(claim) == {"victim_id", "verification"}
                and claim["victim_id"] in victims
                and claim["verification"]
                in ("recorded_incident", "disproved", "unverified_claim"),
                "public_claim_summary",
            )
    if row["stage"] == "heard":
        need("decision" not in row, "undecided")
        return
    decision = row.get("decision")
    moon = row.get("decision_moon")
    need(decision in ACTIONS and decision in row["allowed"], "decision")
    need(type(moon) is int and heard <= moon <= current, "decision_moon")
    if row["stage"] == "continued":
        need(
            decision == "continue_shunning"
            and type(row.get("review_after")) is int
            and row["review_after"] == moon + 3,
            "review_after",
        )
    else:
        need(decision != "continue_shunning", "decision_stage")
        if decision == "probation":
            review_probation(row, current, allow_legacy=historical or policy is None)
        elif decision == "exile":
            future = row.get("post_exile_choice")
            need(future in ("pending", "kittypet", "remain_outside"), "exile_choice")
            if future != "pending":
                stamp = row.get("post_exile_choice_moon")
                need(
                    type(stamp) is int and moon <= stamp <= current, "exile_choice_moon"
                )


def review(cat, current, known):
    beginning = cat.history.beginning
    need(type(current) is int and current >= 0, "current_moon")
    public = public_records(cat, current)
    claims = beginning.get(CONFESSIONS, [])
    linked = public_records(cat, current, include_private=True) if claims else public
    private_claims(claims, current, known, linked)
    entries = _entries(cat, current)
    for entry in entries:
        need(
            entry["speaker"] in known and set(entry["source"]["involved"]) <= known,
            "testimony_participants",
        )
        disclosed = public_records(cat, current, group=case_group(entry))
        need(
            set(entry["victim_ids"]) <= {v for v, m in disclosed},
            "testimony_crime_link",
        )
    archive = beginning.get(ARCHIVE, [])
    need(isinstance(archive, list), "archive")
    previous = 0
    for item in archive:
        need(
            isinstance(item, dict)
            and type(item.get("schema")) is int
            and item["schema"] == 1,
            "archive_schema",
        )
        stamp = item.get("archived_moon")
        need(type(stamp) is int and previous <= stamp <= current, "archive_date")
        previous = stamp
        need(
            item.get("reason")
            in (
                "scheduled_review",
                "changed_public_crimes",
                "disproved_confession",
                "new_public_testimony",
                "public_evidence_review",
                "gathering_public_crimes",
                "changed_council",
            ),
            "archive_reason",
        )
        row = item.get("case")
        need(isinstance(row, dict) and ARCHIVE not in row, "flat_archive")
        disclosed = public_records(cat, current, group=case_group(row))
        case_record(
            cat, row, stamp, known, disclosed, historical=True, evidence_current=current
        )
    if KEY in beginning:
        row = beginning[KEY]
        need(isinstance(row, dict), "case")
        case_record(
            cat,
            row,
            current,
            known,
            public_records(cat, current, group=case_group(row)),
        )
        need(not archive or row["opened_moon"] >= previous, "case_after_archive")
    else:
        need(not archive, "archive_without_current_case")


def issues(cats, *, current_moon):
    cats = tuple(cats)
    known = {str(c.ID) for c in cats}
    found = []
    for cat in cats:
        beginning = getattr(getattr(cat, "history", None), "beginning", None)
        if not isinstance(beginning, dict) or not any(k in beginning for k in FIELDS):
            continue
        try:
            review(cat, current_moon, known)
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            found.append(
                dict(
                    cat=str(cat.ID),
                    field="history.beginning." + KEY,
                    issue=str(error),
                    core_record=True,
                )
            )
    return found
