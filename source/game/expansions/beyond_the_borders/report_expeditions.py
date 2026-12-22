from copy import deepcopy
from hashlib import sha256
import json

TYPES = {"investigation", "scouting", "skirmish", "diplomacy"}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _tick(value):
    return type(value) is int and value >= 0


def _digest(value):
    return sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def new_state(save_id, player_clan):
    if not _text(save_id) or not _text(player_clan):
        raise ValueError("Actual save and player Clan IDs required")
    return dict(
        schema=1,
        save_id=save_id,
        player_clan=player_clan,
        tick=0,
        meeting=None,
        leads={},
        receipts={},
        effects={},
    )


def _context(state, tick):
    if (
        type(state.get("schema")) is not int
        or state["schema"] != 1
        or not _tick(tick)
        or tick < state["tick"]
    ):
        raise ValueError("Invalid schema or rewound expedition clock")


def _receipt(state, proof, kind):
    if (
        not isinstance(proof, dict)
        or proof.get("save_id") != state["save_id"]
        or proof.get("kind") != kind
        or not _text(proof.get("id"))
        or not _tick(proof.get("tick"))
    ):
        raise ValueError("Matching host receipt required")
    key = kind + ":" + proof["id"]
    digest = _digest(proof)
    old = state["receipts"].get(key)
    if old:
        if old["digest"] != digest:
            raise ValueError("Receipt ID was reused for different evidence")
        return key, digest, old
    _context(state, proof["tick"])
    return key, digest, None


def _report(row):
    if (
        not isinstance(row, dict)
        or any(
            not _text(row.get(k))
            for k in ("id", "issue", "clan", "title", "location", "objective")
        )
        or row.get("public") is not True
        or row.get("type") not in TYPES
        or not isinstance(row.get("facts"), list)
        or not all(_text(s) for s in row["facts"])
    ):
        raise ValueError(
            "An expedition needs a public actionable report, source, place and objective"
        )
    if "location_name" in row and not _text(row["location_name"]):
        raise ValueError("A public destination name must be nonempty text")
    requirements = row.get("requirements", {})
    if (
        not isinstance(requirements, dict)
        or set(requirements) - {"min_patrol", "permission"}
        or type(requirements.get("min_patrol", 1)) is not int
        or requirements.get("min_patrol", 1) < 1
        or not isinstance(requirements.get("permission", False), bool)
    ):
        raise ValueError("Invalid expedition requirements")
    return deepcopy(row)


def _response(lead, status, clan, label, player, disposition):
    if lead.get("external_resolution"):
        line = (
            "We’ll keep an eye on the area. Let us know when your cats get back."
            if status == "in_progress"
            else "I’m glad someone got there in time. We’ll keep an eye on the area."
        )
    elif status == "in_progress":
        line = "Come and find me when they’re back. I’d like to hear what they saw."
    elif status == "follow_up":
        line = "What will you need when you go back? More paws, or someone who knows the ground?"
    elif status == "completed":
        result = lead["attempts"][-1].get("result") if lead["attempts"] else None
        helped = result and clan in result["benefited_clans"]
        question = {
            "diplomacy": "How did the two sides reach an agreement?",
            "scouting": "Which way would your scouts take next time?",
            "skirmish": "Did all your cats make it back safely?",
            "investigation": "What tipped your patrol off?",
        }[lead["type"]]
        if not helped:
            line = "Is there anything our patrols should still watch out for?"
        elif disposition == "hostile":
            line = f"I’ll give {player} credit for that much. {question}"
        elif disposition == "supportive":
            line = f"Thank you, {player}. I knew we could count on you. {question}"
        else:
            line = f"Thank you, {player}. {question}"
    elif status == "unattempted":
        line = "Has no one been out there yet? Our patrols have been asking me for news."
    elif disposition == "hostile":
        line = "So we’re still in the dark. How long do you expect us to wait?"
    else:
        line = "Where did the trail go cold? Maybe one of ours could pick it up."
        if lead["type"] == "diplomacy":
            line = "Where did the talks break down? We might still find a way to settle this."
    return f'{label} replies, “{line}”'


def gathering(state, proof):

    key, digest, old = _receipt(state, proof, "gathering")
    if old:
        return dict(
            state=deepcopy(state),
            discussion=deepcopy(old["discussion"]),
            effects=[],
            replay=True,
        )
    if (
        not _tick(proof.get("next_tick"))
        or proof["next_tick"] <= proof["tick"]
        or not isinstance(proof.get("received_by"), list)
        or state["player_clan"] not in proof["received_by"]
        or not isinstance(proof.get("clans"), dict)
        or state["player_clan"] not in proof["clans"]
        or not isinstance(proof.get("reports"), list)
    ):
        raise ValueError(
            "Gathering schedule, delegates and actual Clan receipt required"
        )
    if state["meeting"] and proof["tick"] <= state["meeting"]["tick"]:
        raise ValueError("Only one Gathering can start an interval at a given tick")
    clans = proof["clans"]
    if any(
        not isinstance(v, dict)
        or not _text(v.get("name"))
        or v.get("disposition", "neutral") not in ("neutral", "supportive", "hostile")
        for v in clans.values()
    ):
        raise ValueError("Actual attending Clan names and dispositions required")
    reports = [_report(row) for row in proof["reports"]]
    if len({r["id"] for r in reports}) != len(reports):
        raise ValueError("Duplicate source report IDs")
    if any(r["clan"] not in clans for r in reports):
        raise ValueError("Report source is not represented at this Gathering")
    result = deepcopy(state)
    discussion = []
    effects = []
    player = clans[state["player_clan"]]["name"]
    for lead in result["leads"].values():
        unheard = [
            clan
            for clan in lead["reporters"]
            if clan != state["player_clan"]
            and clan in clans
            and lead.get("reviewed_by", {}).get(clan) != lead["version"]
        ]
        if lead.get("reviewed_version") == lead["version"] and not unheard:
            continue
        status = lead["status"]
        if status == "available":
            status = "follow_up" if lead["revision"] else "unattempted"
        if status == "expired":
            status = (
                "follow_up"
                if lead["attempts"]
                and lead["attempts"][-1].get("result", {}).get("status") == "follow_up"
                else "unfinished"
            )
        outcome = (
            lead["attempts"][-1].get("result", {}).get("text")
            if lead["attempts"]
            else None
        )
        account = outcome or (
            "Our patrol hasn’t come home yet."
            if status == "in_progress"
            else "We haven’t sent anyone to look into it yet."
            if status == "unattempted"
            else "We still don’t have an answer."
        )
        external = lead.get("external_resolution")
        if external:
            account = external["text"] + (
                " Our patrol is still out there."
                if status == "in_progress"
                else " Another Clan got there first."
            )
        heading = lead["title"]
        place = lead.get("location_name")
        if place and place != lead["location"] and place not in heading:
            heading += f" ({place})"
        text = f'{heading} — {player} reports, “{account}”'
        row = dict(lead=lead["id"], status=status, text=text, responses=[])
        for clan in unheard:
            row["responses"].append(
                _response(
                    lead,
                    status,
                    clan,
                    clans[clan]["name"],
                    player,
                    clans[clan].get("disposition", "neutral"),
                )
            )
            if (
                not external
                and status == "completed"
                and lead["attempts"]
                and clan in lead["attempts"][-1]["result"]["benefited_clans"]
            ):
                effect_id = lead["id"] + ":thanks:" + clan
                if effect_id not in result["effects"]:
                    effect = dict(
                        id=effect_id,
                        kind="clan_relations",
                        clan=clan,
                        delta=1,
                        lead=lead["id"],
                    )
                    result["effects"][effect_id] = deepcopy(effect)
                    effects.append(effect)
            lead.setdefault("reviewed_by", {})[clan] = lead["version"]
        lead["reviewed_version"] = lead["version"]
        discussion.append(row)
    for lead in result["leads"].values():
        if lead["status"] in ("available", "unfinished"):
            lead["status"] = "expired"
    for source in reports:
        ident = _digest([state["save_id"], source["issue"], source["location"]])[:24]
        lead = result["leads"].get(ident)
        if lead and lead["status"] in (
            "completed",
            "in_progress",
            "resolved_elsewhere",
        ):
            continue
        if lead is None:
            lead = dict(
                id=ident,
                issue=source["issue"],
                location=source["location"],
                reporters=[],
                sources=[],
                revision=0,
                version=0,
                attempts=[],
                reviewed_version=None,
            )
            result["leads"][ident] = lead
        if source["clan"] not in lead["reporters"]:
            lead["reporters"].append(source["clan"])
        lead["sources"].append(
            dict(gathering=proof["id"], report=source["id"], clan=source["clan"])
        )

        facts = list(dict.fromkeys(lead.get("facts", []) + source["facts"]))

        follow_up = lead["revision"] > 0
        merge = lead.get("gathering") == proof["id"]
        old_requirements = lead.get("requirements", {})
        requirements = deepcopy(
            old_requirements if follow_up else source.get("requirements", {})
        )
        if merge:
            requirements["min_patrol"] = max(
                old_requirements.get("min_patrol", 1), requirements.get("min_patrol", 1)
            )
            requirements["permission"] = old_requirements.get(
                "permission", False
            ) or requirements.get("permission", False)
        lead.update(
            title=source["title"],
            location_name=source.get(
                "location_name", lead.get("location_name", source["location"])
            ),
            type=lead["type"] if follow_up else source["type"],
            objective=lead["objective"] if follow_up else source["objective"],
            facts=facts,
            requirements=requirements,
            status="available",
            gathering=proof["id"],
            expires=proof["next_tick"],
            version=lead["version"] + 1,
        )
    result.update(
        tick=proof["tick"],
        meeting=dict(id=proof["id"], tick=proof["tick"], next_tick=proof["next_tick"]),
    )
    result["receipts"][key] = dict(digest=digest, discussion=deepcopy(discussion))
    return dict(state=result, discussion=discussion, effects=effects, replay=False)


def available(state, tick):
    _context(state, tick)
    return [
        deepcopy(lead)
        for lead in state["leads"].values()
        if lead["status"] == "available" and tick < lead["expires"]
    ]


def start(state, proof):
    key, digest, old = _receipt(state, proof, "expedition_start")
    if old:
        return dict(
            state=deepcopy(state), assignment=deepcopy(old["assignment"]), replay=True
        )
    lead = state["leads"].get(proof.get("lead"))
    if (
        not lead
        or lead["status"] != "available"
        or proof["tick"] >= lead["expires"]
        or proof.get("gathering") != lead["gathering"]
        or type(proof.get("revision")) is not int
        or proof["revision"] != lead["revision"]
    ):
        raise ValueError("This report has already been used, updated or expired")
    party = proof.get("party")
    if (
        not isinstance(party, list)
        or not party
        or len(set(party)) != len(party)
        or not all(_text(p) for p in party)
        or proof.get("eligible") is not True
        or proof.get("access") is not True
    ):
        raise ValueError(
            "Native patrol eligibility, location access and actual participants required"
        )
    requirements = lead["requirements"]
    if len(party) < requirements.get("min_patrol", 1) or (
        requirements.get("permission") and proof.get("permission") is not True
    ):
        raise ValueError(
            "This updated report needs a larger patrol or territory permission"
        )
    result = deepcopy(state)
    target = result["leads"][lead["id"]]
    assignment = dict(
        lead=lead["id"],
        revision=lead["revision"],
        gathering=lead["gathering"],
        attempt=proof["id"],
        party=party,
        type=lead["type"],
        location=lead["location"],
        objective=lead["objective"],
        facts=deepcopy(lead["facts"]),
    )
    target["attempts"].append(
        dict(
            id=proof["id"],
            revision=lead["revision"],
            party=party,
            started=proof["tick"],
        )
    )
    target.update(status="in_progress", version=target["version"] + 1)
    result["tick"] = proof["tick"]
    result["receipts"][key] = dict(digest=digest, assignment=deepcopy(assignment))
    return dict(state=result, assignment=assignment, replay=False)


def resolve(state, proof):
    key, digest, old = _receipt(state, proof, "expedition_result")
    if old:
        return dict(state=deepcopy(state), replay=True)
    lead = state["leads"].get(proof.get("lead"))
    if (
        not lead
        or lead["status"] != "in_progress"
        or not lead["attempts"]
        or proof.get("attempt") != lead["attempts"][-1]["id"]
        or type(proof.get("revision")) is not int
        or proof["revision"] != lead["revision"]
        or proof.get("resolved") is not True
        or proof.get("status") not in ("completed", "unfinished", "follow_up")
        or not _text(proof.get("text"))
        or not isinstance(proof.get("facts"), list)
        or not all(_text(s) for s in proof["facts"])
        or not isinstance(proof.get("benefited_clans", []), list)
        or not all(_text(s) for s in proof.get("benefited_clans", []))
    ):
        raise ValueError("A real resolved result for the current patrol is required")
    follow = proof.get("follow_up")
    if proof["status"] == "follow_up":
        if not isinstance(follow, dict) or set(follow) - {
            "type",
            "objective",
            "requirements",
        }:
            raise ValueError(
                "Follow-up work requires new findings and an updated objective"
            )
        _report(
            dict(
                id="follow",
                issue=lead["issue"],
                clan=lead["reporters"][0],
                title=lead["title"],
                location=lead["location"],
                public=True,
                facts=proof["facts"],
                **follow,
            )
        )
        if not proof["facts"] or follow.get("objective") == lead["objective"]:
            raise ValueError("A repeated objective is not a new report")
    elif follow is not None:
        raise ValueError("Only an explicit follow-up result can reopen a report")
    result = deepcopy(state)
    target = result["leads"][lead["id"]]
    target["attempts"][-1]["result"] = dict(
        text=proof["text"],
        facts=deepcopy(proof["facts"]),
        status=proof["status"],
        tick=proof["tick"],
        receipt=proof["id"],
        benefited_clans=deepcopy(proof.get("benefited_clans", [])),
    )
    target["facts"] = list(dict.fromkeys(target["facts"] + proof["facts"]))
    target.update(status=proof["status"], version=target["version"] + 1)
    if follow:
        target.update(
            revision=target["revision"] + 1,
            objective=follow["objective"],
            type=follow["type"],
            requirements=deepcopy(follow.get("requirements", {})),
            status="available" if proof["tick"] < target["expires"] else "expired",
        )
    result["tick"] = proof["tick"]
    result["receipts"][key] = dict(digest=digest)
    return dict(state=result, replay=False)


def api():
    return dict(
        new_state=new_state,
        gathering=gathering,
        available=available,
        start=start,
        resolve=resolve,
    )
