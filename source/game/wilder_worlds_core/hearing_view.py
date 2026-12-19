from .hearings import KEY, read, public_crimes
from .hearing_evidence import POLICY, evidence
from .hearing_jurisdiction import case_group, current_group, member

LABELS = {
    "continue_shunning": "Continue shunning",
    "exile": "Exile",
    "probation": "Supervised probation",
    "restore_leadership": "Restore leadership",
    "post_exile_kittypet": "Seek a Twoleg home",
    "post_exile_remain": "Remain outside the Clan",
}
CONSEQUENCES = {
    "continue_shunning": "The accused remains shunned. The council will review the case after three moons.",
    "exile": "The Clan sends this cat away. They lose any position they held. The Clan keeps a record of the murder.",
    "probation": "This cat returns to warrior duties under supervision. Only moons spent working with a supervisor count toward finishing probation.",
    "restore_leadership": "The Clan ends the shunning and keeps its leader. The murder stays in the Clan’s records.",
    "post_exile_kittypet": "You leave Clan life to seek shelter with Twolegs.",
    "post_exile_remain": "You remain outside the Clan.",
}


def _testimony_text(records):
    return "".join(
        f"\n\nPublic testimony from moon {item['moon']}\n{item['text']}"
        for item in records
    )


def council_summary(row):
    votes = row.get("votes", [])
    leader = row.get("leader_at_charge")
    labels = {
        "restore": "Restore leadership" if leader else "Return to duty",
        "probation": "Probation",
        "continue_shunning": "Continue shunning",
        "exile": "Exile",
    }
    text = f"Council meeting in moon {row.get('heard_moon')}"
    for key, label in labels.items():
        count = sum(v.get("vote") == key for v in votes)
        if count:
            text += f"\n{label} — {count}"
    if not votes:
        text += "\nNo one voted."
        if row.get("stage") == "heard":
            text += " The council can still choose exile or continue shunning."
    officials = [v for v in votes if v.get("role") in ("deputy", "medicine cat")]
    opinions = {
        "restore": "I’d still follow our leader." if leader else "I’d trust them on duty again.",
        "probation": "Give them a chance, but send someone with them.",
        "continue_shunning": "Keep the shunning in place for now. We can meet again in three moons.",
        "exile": "I want them out of the Clan.",
    }
    together = {
        "restore": "We’d still follow our leader." if leader else "We’d trust them on duty again.",
        "exile": "We want them out of the Clan.",
    }
    for key, opinion in opinions.items():
        speakers = [v for v in officials if v["vote"] == key]
        if speakers:
            if len(speakers) > 1:
                opinion = together.get(key, opinion)
            names = ", ".join(f"{v['name']} ({v['role']})" for v in speakers)
            text += f"\n\n{names} — “{opinion}”"
    if not officials:
        text += "\n\nNo deputy or medicine cat took part."
    if row.get("stage") == "heard" and votes:
        if "probation" in row.get("allowed", []) and row.get("rehabilitation_moons"):
            duration = row["rehabilitation_moons"]
            text += f"\n\nThe council would allow a return to warrior duties with {duration} moons of supervision."
        else:
            text += "\n\nProbation takes at least 65% support for a return to duty."
        if leader and "restore_leadership" not in row.get("allowed", []):
            text += " To keep their position, the leader needs at least 85% of the votes. A deputy or medicine cat must attend, and all those present in either role must agree."
    text += _testimony_text(row.get("evidence", []))
    if any(
        c.get("verification") == "recorded_incident"
        for c in row.get("confession_evidence", [])
    ):
        text += "\n\nThe accused described an earlier incident. That alone doesn’t prove the killing was in self-defence."
    if any(
        c.get("verification") == "unverified_claim"
        for c in row.get("confession_evidence", [])
    ):
        text += "\n\nThe accusation against the victim remains unverified."
    if any(
        c.get("verification") == "disproved" for c in row.get("confession_evidence", [])
    ):
        text += "\n\nThe Clan has proved that a claim about the victim was false."
    for claim in row.get("confession_evidence", []):
        if claim.get("public_text"):
            text += "\n\nWhat the accused said in public\n" + claim["public_text"]
    if row.get("stage") == "heard" and votes:
        text += "\n\nThese are recommendations. The Clan still needs a decision."
    return text


def cases(owner, game):
    return sorted(
        (cat for cat in owner.all_cats.values() if visible(cat, game)),
        key=lambda cat: (str(cat.name), str(cat.ID)),
    )


def own_exile_case(game):
    actor = game.clan.your_cat
    if actor is None or actor.dead or current_group(actor, game.clan) is not None:
        return None
    try:
        row = read(actor, game.clan.age)
    except ValueError:
        return None
    if row and row["stage"] == "resolved" and row.get("decision") == "exile":
        return row
    return None


def has_pending_exile_choice(game):
    row = own_exile_case(game)
    return row is not None and row.get("post_exile_choice") == "pending"


def visible(cat, game):
    actor = game.clan.your_cat
    if cat is None or actor is None or actor.dead:
        return False
    group = current_group(actor, game.clan)
    if cat is not actor and not member(cat, group):
        beginning = cat.history.beginning
        record = beginning.get(KEY) if isinstance(beginning, dict) else None
        return (
            group is not None
            and isinstance(record, dict)
            and case_group(record) == group
            and record.get("stage") == "resolved"
            and read(cat, game.clan.age) is not None
        )
    row = read(cat, game.clan.age)
    return (
        row is not None
        and (cat is actor or case_group(row) == group)
        or group is not None
        and bool(public_crimes(cat, group=group))
    )


def summary(cat, current, *, group=None, fetch_cat=None):
    row = read(cat, current)
    if row is None or (group is not None and case_group(row) != group):
        row = None
        text = "The Clan is awaiting a murder hearing."
    else:
        status = {
            "pending": "Awaiting a hearing",
            "heard": "Awaiting a decision",
            "continued": "Shunning continues",
            "resolved": "Decision made",
        }
        text = f"Opened in moon {row['opened_moon']} — {status[row['stage']]}"
    scope = case_group(row) if row is not None else group
    if row is not None and row.get("evidence_policy") == POLICY:
        identifiers = row.get("victim_ids", [])
    elif scope is not None:
        identifiers = [crime["victim"] for crime in public_crimes(cat, group=scope)]
    else:
        identifiers = []
    if fetch_cat is not None:
        victims = [
            str(victim.name)
            for identifier in dict.fromkeys(identifiers)
            if (victim := fetch_cat(identifier)) is not None
        ]
        if victims:
            deaths = "the death of" if len(victims) == 1 else "the deaths of"
            text += f"\nThe case concerns {deaths} {', '.join(sorted(victims))}."
    if identifiers and (row is None or row["stage"] == "pending"):
        text += _testimony_text(evidence(cat, current, identifiers, group=scope)[-12:])
    if row is None:
        return text
    if row.get("decision") in LABELS:
        text += "\n\nDecision: " + LABELS[row["decision"]] + "."
    if row.get("decision") == "exile":
        future = {
            "pending": "The next step is still undecided.",
            "kittypet": "After exile, they chose to seek shelter with Twolegs.",
            "remain_outside": "After exile, they chose to remain outside the Clan.",
        }
        text += "\n" + future.get(
            row.get("post_exile_choice"), "The saved next step needs review."
        )
    if row.get("decision") == "probation":
        from .probation_review import review

        try:
            review(row, current, allow_legacy=True)
        except ValueError:
            return (
                text
                + "\nThe saved supervision record needs review before progress can be shown."
            )
        text += (
            "\nSupervised moons: "
            + str(row.get("probation_served", 0))
            + " of "
            + str(row.get("rehabilitation_moons", "unreviewed"))
            + "."
        )
        text += (
            " Status: "
            + str(row.get("probation_status", "awaiting progress review"))
            + "."
        )
        if row.get("probation_paused"):
            text += " Supervision is paused."
    if row["stage"] == "continued":
        text += (
            "\nReview due in moon " + str(row.get("review_after", "unreviewed")) + "."
        )
    if row["stage"] != "pending":
        if row.get("evidence_policy") == POLICY:
            text += "\n\n" + council_summary(row)
        elif row["stage"] == "heard":
            text += "\n\nHold a new hearing to review the public evidence in this older case."

    archive = (cat.history.beginning or {}).get("brook_murder_trial_archive", [])
    if isinstance(archive, list):
        count = sum(
            isinstance(item, dict)
            and isinstance(item.get("case"), dict)
            and (group is None or case_group(item["case"]) == group)
            for item in archive
        )
        if count:
            text += "\n\nEarlier case records retained: " + str(count) + "."
    return text


def actions(cat, game):
    row = read(cat, game.clan.age)
    actor = game.clan.your_cat
    if cat.dead:
        return []
    group = current_group(actor, game.clan)
    if (
        actor is cat
        and group is None
        and row
        and row.get("decision") == "exile"
        and row.get("post_exile_choice") == "pending"
    ):
        return ["post_exile_kittypet", "post_exile_remain"]
    if not member(cat, group):
        return []
    if row is None or case_group(row) != group:
        return ["prepare", "testimony"] if public_crimes(cat, group=group) else []
    if row["stage"] in ("pending", "heard"):
        if row["stage"] == "pending" or row.get("evidence_policy") != POLICY:
            return ["prepare", "testimony"]
        return ["testimony", *row.get("allowed", [])]
    return []
