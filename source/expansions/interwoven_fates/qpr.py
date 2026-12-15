from copy import deepcopy

SETTING = "enable_qpr_relationships"
KEY = "wilder_worlds_qpr"
STATES = {"pending", "active", "declined", "ended"}


class QPRError(ValueError):
    pass


def read(cat):
    beginning = getattr(cat.history, "beginning", None)
    if beginning is not None and not isinstance(beginning, dict):
        raise QPRError("Unsupported partnership history; its data has been preserved.")
    if beginning is None or KEY not in beginning:
        return {"schema": 1, "partners": {}, "events": []}
    value = beginning[KEY]
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("partners"), dict)
        or not isinstance(value.get("events"), list)
    ):
        raise QPRError("Unsupported QPR record; its data has been preserved.")
    owner = str(cat.ID)
    for partner, link in value["partners"].items():
        if (
            not isinstance(partner, str)
            or not partner
            or partner == owner
            or not isinstance(link, dict)
            or not isinstance(link.get("status"), str)
            or link["status"] not in STATES
            or link.get("proposer") not in (owner, partner)
            or type(link.get("moon")) is not int
            or link["moon"] < 0
        ):
            raise QPRError(
                "Invalid QPR partnership record; its data has been preserved."
            )
    for event in value["events"]:
        if (
            not isinstance(event, dict)
            or event.get("kind")
            not in ("qpr_proposed", "qpr_accepted", "qpr_declined", "qpr_ended")
            or type(event.get("moon")) is not int
            or event["moon"] < 0
            or not isinstance(event.get("participants"), list)
            or len(event["participants"]) != 2
            or any(
                not isinstance(actor, str) or not actor
                for actor in event["participants"]
            )
            or len(set(event["participants"])) != 2
            or owner not in event["participants"]
            or not isinstance(event.get("text"), str)
            or not event["text"]
        ):
            raise QPRError("Invalid QPR event history; its data has been preserved.")
    return deepcopy(value)


def state(one, two, *, enabled=True):
    first, second = (
        read(one)["partners"].get(str(two.ID)),
        read(two)["partners"].get(str(one.ID)),
    )
    if first != second:
        raise QPRError(
            "QPR records disagree. No automatic repair or new partnership was applied."
        )
    if first is None:
        return "none"
    if not enabled and first["status"] in ("active", "pending"):
        return "suspended"
    if (
        getattr(one, "dead", False)
        or getattr(two, "dead", False)
        or getattr(one, "faded", False)
        or getattr(two, "faded", False)
    ) and first["status"] in ("active", "pending"):
        return "bereaved" if first["status"] == "active" else "unavailable"
    return first["status"]


def eligible(one, two, *, enabled, related=None):
    if not enabled:
        raise QPRError(
            "Enable QPR relationships in Relation Settings under Clan Settings first."
        )
    if str(one.ID) == str(two.ID):
        raise QPRError("Select another cat.")
    for cat in (one, two):
        if (
            getattr(cat, "moons", 0) < 12
            or getattr(cat, "dead", False)
            or getattr(cat, "faded", False)
            or getattr(cat, "example", False)
        ):
            raise QPRError("QPR partnerships require two living adult cats.")
    if related and related(one, two):
        raise QPRError("This partnership option excludes close relatives.")

    return state(one, two)


def commit(one, two, link, kind, moon, clan):
    if type(moon) is not int or moon < 0:
        raise QPRError("Invalid partnership moon.")
    snapshots = [deepcopy(cat.history.beginning) for cat in (one, two)]
    records = [read(cat) for cat in (one, two)]
    if any(
        moon < saved["moon"]
        for record in records
        for saved in (*record["partners"].values(), *record["events"])
    ):
        raise QPRError("A partnership choice cannot precede its recorded history.")
    event = {
        "kind": kind,
        "moon": moon,
        "participants": [str(one.ID), str(two.ID)],
        "text": {
            "qpr_proposed": f"{one.name} asked {two.name} to form a queerplatonic partnership.",
            "qpr_accepted": f"{one.name} and {two.name} agreed to a queerplatonic partnership.",
            "qpr_declined": f"{one.name} declined a queerplatonic partnership with {two.name}.",
            "qpr_ended": f"{one.name} ended their queerplatonic partnership with {two.name}.",
        }[kind],
    }
    try:
        for index, (cat, other) in enumerate(((one, two), (two, one))):
            records[index]["partners"][str(other.ID)] = deepcopy(link)
            records[index]["events"].append(deepcopy(event))
            beginning = deepcopy(cat.history.beginning) or {}
            beginning[KEY] = records[index]
            cat.history.beginning = beginning
        from wilder_worlds_core.life_events import brook_record_life

        brook_record_life(
            [one, two],
            moon,
            clan,
            kind,
            event["text"],
            {
                "major_life_event": kind in ("qpr_accepted", "qpr_ended"),
                "relationship_type": "queerplatonic",
                "proposer": link["proposer"],
            },
        )
    except Exception:
        for cat, previous in zip((one, two), snapshots):
            cat.history.beginning = previous
        raise
    return link["status"]


def offer(proposer, recipient, moon, *, enabled=False, clan="", related=None):
    current = eligible(proposer, recipient, enabled=enabled, related=related)
    if current in ("pending", "active"):
        raise QPRError("A QPR or pending proposal already exists between these cats.")
    return commit(
        proposer,
        recipient,
        {"status": "pending", "proposer": str(proposer.ID), "moon": moon},
        "qpr_proposed",
        moon,
        clan,
    )


def respond(recipient, proposer, accept, moon, *, enabled=False, clan="", related=None):
    current = eligible(recipient, proposer, enabled=enabled, related=related)
    link = read(recipient)["partners"].get(str(proposer.ID))
    if current != "pending" or link["proposer"] != str(proposer.ID):
        raise QPRError("Only the recipient can answer this pending proposal.")
    if type(accept) is not bool:
        raise QPRError("Choose Accept or Decline.")
    if type(moon) is not int or moon < link["moon"]:
        raise QPRError("The response cannot precede its proposal.")
    updated = dict(link, status="active" if accept else "declined", moon=moon)
    return commit(
        recipient,
        proposer,
        updated,
        "qpr_accepted" if accept else "qpr_declined",
        moon,
        clan,
    )


def end(actor, partner, moon, *, enabled=False, clan=""):
    current = eligible(actor, partner, enabled=enabled)
    if current != "active":
        raise QPRError("There is no active QPR to end.")
    link = read(actor)["partners"][str(partner.ID)]
    if type(moon) is not int or moon < link["moon"]:
        raise QPRError("The ending cannot precede the partnership.")
    return commit(
        actor, partner, dict(link, status="ended", moon=moon), "qpr_ended", moon, clan
    )


def npc_accepts(recipient, proposer):

    for one, two in ((recipient, proposer), (proposer, recipient)):
        relationship = getattr(one, "relationships", {}).get(str(two.ID))
        if relationship is None or any(
            getattr(relationship, key, 0) < minimum
            for key, minimum in (("like", 50), ("trust", 30), ("comfort", 30))
        ):
            return False
    return True
