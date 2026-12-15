from copy import deepcopy
import hashlib

RESPONSES = ("apologize", "explain", "boundaries", "step_back")


def new(save_id):
    return dict(
        schema=1,
        save_id=save_id,
        sequence=0,
        flirts={},
        incidents={},
        agreements={},
        responses={},
        boundary_offers={},
        paused=[],
        conversations={},
    )


def validate(state, save_id):
    if (
        not isinstance(state, dict)
        or state.get("schema") != 1
        or state.get("save_id") != save_id
    ):
        raise ValueError("Flirting history belongs to a different save or version")
    if type(state.get("sequence")) is not int or state["sequence"] < 0:
        raise ValueError("Invalid flirting order")
    for field in (
        "flirts",
        "incidents",
        "agreements",
        "responses",
        "boundary_offers",
        "conversations",
    ):
        if not isinstance(state.get(field), dict):
            raise ValueError("Malformed flirting history")
    orders = []
    for key, event in state["flirts"].items():
        if (
            not isinstance(event, dict)
            or event.get("id") != key
            or not all(
                isinstance(event.get(k), str) and event[k]
                for k in ("id", "player", "target")
            )
            or event["player"] == event["target"]
            or type(event.get("week")) is not int
            or event["week"] < 0
            or event.get("source") not in ("manual", "auto")
            or event.get("accepted") not in (True, False, None)
            or not isinstance(event.get("known"), dict)
            or type(event.get("sequence")) is not int
            or not 1 <= event["sequence"] <= state["sequence"]
        ):
            raise ValueError("Malformed executed flirt")
        orders.append(event["sequence"])
        knowledge = event["known"]
        player, target = event["player"], event["target"]
        if knowledge.get(player) != {"kind": "participant"} or knowledge.get(
            target
        ) != {"kind": "recipient"}:
            raise ValueError("Encounter participants lack their own knowledge")
        for viewer, proof in knowledge.items():
            if viewer in (player, target):
                continue
            if (
                not isinstance(viewer, str)
                or not viewer
                or not isinstance(proof, dict)
                or proof.get("kind") not in ("witness", "conversation", "report")
                or type(proof.get("week")) is not int
                or proof["week"] < event["week"]
            ):
                raise ValueError("Invalid discovery proof")
            if proof["kind"] == "witness":
                if proof["week"] != event["week"] or proof.get("source") not in (
                    player,
                    target,
                ):
                    raise ValueError("Witness lacks an actual encounter")
            seen = {viewer}
            source = proof.get("source")
            date = proof["week"]
            while source not in (player, target):
                if source in seen or source not in knowledge:
                    raise ValueError("Report lacks an informed source")
                seen.add(source)
                prior = knowledge[source]
                if type(prior.get("week")) is not int or prior["week"] > date:
                    raise ValueError("Report predates its source knowledge")
                date = prior["week"]
                source = prior.get("source")
    if len(set(orders)) != len(orders) or state["sequence"] != len(orders):
        raise ValueError("Invalid executed-action order")
    for key, incident in state["incidents"].items():
        if (
            not isinstance(incident, dict)
            or incident.get("id") != key
            or not incident.get("events")
            or incident.get("feeling")
            not in ("breach", "hurt", "clarify", "comfortable")
            or incident.get("status") not in ("pending", "responded")
            or type(incident.get("applied")) is not bool
            or type(incident.get("player_known")) is not bool
            or not isinstance(incident.get("deltas"), dict)
            or any(
                k not in ("trust", "comfort", "romance", "like", "respect")
                or type(v) is not int
                for k, v in incident["deltas"].items()
            )
            or any(e not in state["flirts"] for e in incident.get("events", []))
        ):
            raise ValueError("Incident lacks valid actual encounters")
        if any(
            incident["viewer"] not in state["flirts"][e]["known"]
            or incident["player"] != state["flirts"][e]["player"]
            or incident["week"] != state["flirts"][e]["week"]
            for e in incident["events"]
        ):
            raise ValueError("Incident grants knowledge without discovery")
        if "invited_week" in incident:
            invited = incident["invited_week"]
            discovered = max(
                state["flirts"][event]["known"][incident["viewer"]].get(
                    "week", incident["week"]
                )
                for event in incident["events"]
            )
            if type(invited) is not int or invited < discovered:
                raise ValueError(
                    "A private conversation invitation predates the concern"
                )
        if incident["status"] == "responded" and (
            incident.get("response") not in RESPONSES or key not in state["responses"]
        ):
            raise ValueError("Incident lacks its recorded response")
    for key, agreement in state["agreements"].items():
        if (
            agreement.get("kind") not in ("exclusive", "nonexclusive")
            or agreement.get("mutual") is not True
            or type(agreement.get("week")) is not int
            or agreement["week"] < 0
        ):
            raise ValueError("A boundary needs a mutual dated agreement")
    if not isinstance(state.get("paused"), list) or any(
        not isinstance(k, str) for k in state["paused"]
    ):
        raise ValueError("Invalid pause history")
    return deepcopy(state)


def pair(player, viewer):
    return player + ">" + viewer


def record(state, identifier, player, target, week, source, accepted=None):
    if (
        source not in ("manual", "auto")
        or type(week) is not int
        or week < 0
        or player == target
        or not all(isinstance(v, str) and v for v in (identifier, player, target))
        or accepted not in (True, False, None)
    ):
        raise ValueError("Actual actor, recipient, source and week required")
    if identifier in state["flirts"]:
        old = state["flirts"][identifier]
        if (old["player"], old["target"], old["week"], old["source"]) != (
            player,
            target,
            week,
            source,
        ):
            raise ValueError("Executed action identity was reused")
        return deepcopy(state)
    result = deepcopy(state)
    result["sequence"] += 1
    result["flirts"][identifier] = dict(
        id=identifier,
        sequence=result["sequence"],
        player=player,
        target=target,
        week=week,
        source=source,
        accepted=accepted,
        boundaries=deepcopy(state["agreements"]),
        known={player: dict(kind="participant"), target: dict(kind="recipient")},
    )
    return result


def learn(state, event_id, viewer, kind, source, week):
    event = state["flirts"][event_id]
    if (
        kind not in ("witness", "conversation", "report")
        or type(week) is not int
        or week < event["week"]
    ):
        raise ValueError("Actual dated discovery required")
    if kind == "witness" and (
        week != event["week"] or source not in (event["player"], event["target"])
    ):
        raise ValueError("A past encounter cannot be witnessed later")
    if kind != "witness" and source not in event["known"]:
        raise ValueError("The source does not know this encounter")
    if source == viewer:
        raise ValueError("A report needs another informed cat")
    if kind != "witness" and event["known"][source].get("week", event["week"]) > week:
        raise ValueError("Report predates source knowledge")
    result = deepcopy(state)
    result["flirts"][event_id]["known"].setdefault(
        viewer, dict(kind=kind, source=source, week=week)
    )
    return result


def roll(*values):
    return (
        int(hashlib.sha256("|".join(map(str, values)).encode()).hexdigest()[:8], 16)
        % 100
    )


def reaction(snapshot, agreement, accepted):

    trait = snapshot.get("trait", "")
    romance = snapshot.get("romance", 0)
    if agreement == "nonexclusive":
        return "comfortable", {}
    intense = trait in ("fierce", "vengeful", "insecure", "bloodthirsty", "jealous")
    if agreement == "exclusive":
        scale = 2 if intense else 1
        return "breach", dict(
            trust=-8 * scale - min(8, snapshot.get("prior_incidents", 0) * 2),
            comfort=-5 * scale,
            romance=-4,
            like=-2,
        )
    if snapshot.get("committed_elsewhere"):
        return "clarify", {}
    if accepted is False:
        return "clarify", {}
    if romance >= 30:
        return ("hurt", dict(comfort=-3 if intense else -1, romance=-2))
    return "clarify", {}


def discover(state, viewer, player, week, snapshot, native_mate=False):
    known = [
        e
        for e in state["flirts"].values()
        if e["player"] == player and e["week"] == week and viewer in e["known"]
    ]
    if not known:
        return deepcopy(state), None
    outside = sorted(
        (e for e in known if e["target"] != viewer), key=lambda e: e["sequence"]
    )
    boundary = (
        outside[-1].get("boundaries", {}).get(pair(player, viewer), {})
        if outside
        else {}
    )
    agreement = boundary.get("kind")
    historical = bool(boundary)
    if len({e["target"] for e in known}) < 2 and not (
        (native_mate or historical or agreement == "exclusive")
        and any(e["target"] != viewer for e in known)
    ):
        return deepcopy(state), None
    own = [e for e in known if e["target"] == viewer]
    if not own and not native_mate and not historical and agreement != "exclusive":
        return deepcopy(state), None
    key = pair(player, viewer) + ":" + str(week)
    if key in state["incidents"]:
        return deepcopy(state), key
    native_then = native_mate and not (
        outside and outside[-1].get("native_commitments_recorded")
    )
    agreement = agreement or (
        "nonexclusive"
        if native_then and snapshot.get("native_multi")
        else "exclusive"
        if native_then
        else "unspecified"
    )
    accepted = own[-1].get("accepted") if own else None
    feeling, deltas = reaction(snapshot, agreement, accepted)
    result = deepcopy(state)
    result["incidents"][key] = dict(
        id=key,
        viewer=viewer,
        player=player,
        week=week,
        events=[e["id"] for e in known],
        feeling=feeling,
        deltas=deltas,
        snapshot=deepcopy(snapshot),
        agreement=agreement,
        applied=False,
        player_known=False,
        status="pending",
        response=None,
    )
    return result, key


def respond(state, incident_id, response, snapshot, week):
    if response not in RESPONSES:
        raise ValueError("Unknown confrontation response")
    incident = state["incidents"][incident_id]
    if incident["status"] != "pending":
        return deepcopy(state), {}
    if not incident["player_known"]:
        raise ValueError("The MC has not had this confrontation")
    result = deepcopy(state)
    row = result["incidents"][incident_id]
    score = snapshot.get("trust", 0) + snapshot.get("comfort", 0)
    forgiving = snapshot.get("trait") in (
        "compassionate",
        "loving",
        "mellow",
        "patient",
        "flexible",
    )
    reconciled = (
        response == "apologize"
        and score > 100
        and forgiving
        and row["feeling"] != "breach"
        and snapshot.get("prior_incidents", 0) == 0
    )
    row.update(
        status="responded", response=response, response_week=week, reconciled=reconciled
    )
    delta = dict(trust=1, comfort=1) if reconciled else {}
    result["responses"][incident_id] = dict(
        response=response, week=week, reconciled=reconciled
    )
    if response == "step_back":
        key = pair(row["player"], row["viewer"])
        if key not in result["paused"]:
            result["paused"].append(key)
    return result, delta


def propose(state, player, viewer, snapshot, week):
    result = deepcopy(state)
    key = pair(player, viewer)
    kind = (
        "exclusive"
        if snapshot.get("native_mate")
        or snapshot.get("trait") in ("loyal", "faithful", "strict", "insecure")
        else "nonexclusive"
    )
    if snapshot.get("trust", 0) < 15:
        kind = "defer"
    result["boundary_offers"][key] = dict(
        kind=kind, week=week, actor=viewer, player=player
    )
    return result, kind


def agree(state, player, viewer, kind, week):
    key = pair(player, viewer)
    offer = state["boundary_offers"].get(key, {})
    if (
        kind not in ("exclusive", "nonexclusive")
        or offer.get("kind") != kind
        or offer.get("week") != week
    ):
        raise ValueError("Both cats must actually agree to the current proposal")
    result = deepcopy(state)
    result["agreements"][key] = dict(
        kind=kind,
        week=week,
        mutual=True,
        source="boundary_conversation",
        after_sequence=state["sequence"],
    )
    result["boundary_offers"].pop(key, None)
    if key in result["paused"]:
        result["paused"].remove(key)
    return result
