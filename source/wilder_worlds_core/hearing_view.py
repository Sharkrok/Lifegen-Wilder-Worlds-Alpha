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
    "exile": "The accused leaves the Clan and loses their office. The murder remains in their history.",
    "probation": "The accused returns as a supervised warrior and loses their former office. Only supervised moons count toward rehabilitation.",
    "restore_leadership": "The current leader is unshunned and retains their office. The crime remains recorded.",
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
    names = {
        "restore": LABELS["restore_leadership"],
        **{
            choice: LABELS[choice]
            for choice in ("probation", "continue_shunning", "exile")
        },
    }
    text = (
        "Council review - moon " + str(row.get("heard_moon")) + ".\n\nRecommendations: "
    )
    text += (
        ", ".join(
            label + ": " + str(sum(v.get("vote") == choice for v in votes))
            for choice, label in names.items()
        )
        + "."
    )
    officials = [v for v in votes if v.get("role") in ("deputy", "medicine cat")]
    if officials:
        recommendations = {
            "restore": "restoring leadership",
            "probation": "supervised probation",
            "continue_shunning": "continued shunning",
            "exile": "exile",
        }
        text += "\n\n" + "\n".join(
            f"{vote['name']} ({vote['role']}) recommends {recommendations[vote['vote']]}."
            for vote in officials
        )
    else:
        text += "\n\nNo eligible deputy or medicine cat attended the hearing."
    text += "\n\nThe council considered the accused’s temperament, the danger to Clanmates, and the trust they would need to rebuild."
    if duration := row.get("rehabilitation_moons"):
        text += f" A return to warrior duties requires at least {duration} moons of supervised probation."
    if row.get("leader_at_charge"):
        text += " Restoring leadership requires overwhelming council support and the support of every attending official."
    text += _testimony_text(row.get("evidence", []))
    if any(
        c.get("verification") == "recorded_incident"
        for c in row.get("confession_evidence", [])
    ):
        text += "\n\nThe accused cited an earlier incident. The council considers the testimony shared about it."
    if any(
        c.get("verification") == "unverified_claim"
        for c in row.get("confession_evidence", [])
    ):
        text += "\n\nAn account offered by the accused remains unverified."
    if any(
        c.get("verification") == "disproved" for c in row.get("confession_evidence", [])
    ):
        text += "\n\nAn account offered by the accused has been disproved."
    for claim in row.get("confession_evidence", []):
        if claim.get("public_text"):
            text += "\n\nThe accused’s public account:\n" + claim["public_text"]
    text += "\n\nA grievance alone does not establish self-defence or justify murder."
    text += (
        " The Clan council has recorded its decision."
        if row.get("automatic_council")
        else " Council recommendations do not decide the outcome."
    )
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
        text = "Revealed murder evidence is awaiting a formal council hearing."
    else:
        text = (
            "Case opened in moon "
            + str(row["opened_moon"])
            + ". Status: "
            + row["stage"]
            + "."
        )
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
            text += "\n\nThis earlier council record needs a public evidence review before its evidence can be shown."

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
