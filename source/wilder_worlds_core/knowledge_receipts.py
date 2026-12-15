from copy import deepcopy
from hashlib import sha256
import json


class ReceiptError(ValueError):
    pass


UNOBSERVED_CLEANUP = frozenset(
    {
        "owned_prey_released",
        "bedding_abandoned",
        "mouse_offer_ended",
        "bedding_work_left_unfinished",
        "confidence_closed_unobserved",
        "visit_ended",
        "visit_state_committed",
        "repair_ended",
        "repair_state_committed",
        "sibling_game_ended",
        "sibling_state_committed",
        "parent_lesson_ended",
        "parent_lesson_state",
        "mentor_lesson_ended",
        "mentor_lesson_state",
    }
)


def digest(value):
    return sha256(
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
    ).hexdigest()


def tick(stamp):
    if (
        not isinstance(stamp, list)
        or len(stamp) != 2
        or stamp[0] not in ("week", "moon")
        or type(stamp[1]) is not int
        or stamp[1] < 0
    ):
        raise ReceiptError("Saved scene time needs review.")
    return stamp[1] if stamp[0] == "week" else stamp[1] * 4


def identifier(value):
    return isinstance(value, str) and bool(value) and len(value) <= 160


def fresh(clan):
    return dict(schema=1, clan=str(clan), sequence=0, events={}, facts={})


def read(value, clan):
    if value is None:
        return fresh(clan)
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or value.get("clan") != str(clan)
        or type(value.get("sequence")) is not int
        or value["sequence"] < 0
        or not isinstance(value.get("events"), dict)
        or not isinstance(value.get("facts"), dict)
    ):
        raise ReceiptError(
            "Saved story receipts need review. They have been preserved."
        )
    seen = set()
    for uid, event in value["events"].items():
        if (
            not identifier(uid)
            or not isinstance(event, dict)
            or event.get("uid") != uid
            or not identifier(event.get("kind"))
            or type(event.get("sequence")) is not int
            or not 0 < event["sequence"] <= value["sequence"]
            or event["sequence"] in seen
            or not isinstance(event.get("roles"), dict)
            or not event["roles"]
            or not all(
                identifier(k) and identifier(v) for k, v in event["roles"].items()
            )
            or not isinstance(event.get("observers"), list)
            or not event["observers"]
            and event.get("kind") not in UNOBSERVED_CLEANUP
            or not all(identifier(v) for v in event["observers"])
            or len(set(event["observers"])) != len(event["observers"])
            or not isinstance(event.get("sources"), list)
            or not isinstance(event.get("metadata"), dict)
            or not all(identifier(v) for v in event["sources"])
            or not identifier(event.get("outcome"))
        ):
            raise ReceiptError("A saved scene receipt needs review.")
        tick(event.get("clock"))
        seen.add(event["sequence"])
        if (
            digest([value["clan"], {k: v for k, v in event.items() if k != "uid"}])
            != uid
        ):
            raise ReceiptError("A saved scene receipt no longer matches its contents.")
        for source in event["sources"]:
            earlier = value["events"].get(source)
            if (
                not isinstance(earlier, dict)
                or earlier.get("sequence", value["sequence"]) >= event["sequence"]
                or tick(earlier.get("clock")) > tick(event["clock"])
            ):
                raise ReceiptError("A saved scene has a missing or out-of-order cause.")
    for uid, fact in value["facts"].items():
        if (
            not identifier(uid)
            or not isinstance(fact, dict)
            or fact.get("uid") != uid
            or not identifier(fact.get("owner"))
            or not identifier(fact.get("topic"))
            or not isinstance(fact.get("payload"), dict)
            or not isinstance(fact.get("known"), dict)
            or fact["owner"] not in fact["known"]
            or fact.get("created_by") not in value["events"]
        ):
            raise ReceiptError("A saved private fact needs review.")
        if (
            digest(
                [
                    "private_fact",
                    value["clan"],
                    fact["owner"],
                    fact["topic"],
                    fact["payload"],
                ]
            )
            != uid
        ):
            raise ReceiptError("A saved private fact no longer matches its contents.")
        for cat, knowledge in fact["known"].items():
            if not identifier(cat) or not isinstance(knowledge, dict):
                raise ReceiptError("Saved knowledge needs review.")
            event = value["events"].get(knowledge.get("event"))
            if (
                event is None
                or cat not in event["observers"]
                or event["sequence"] < value["events"][fact["created_by"]]["sequence"]
            ):
                raise ReceiptError("Saved knowledge has no matching observed event.")
            if cat == fact["owner"]:
                if (
                    knowledge.get("source") != "self_authored"
                    or knowledge["event"] != fact["created_by"]
                ):
                    raise ReceiptError("A private fact lost its owner source.")
            elif knowledge.get(
                "source"
            ) != "consenting_disclosure" or not disclosure_proves(event, fact, cat):
                raise ReceiptError(
                    "A private fact has no consenting disclosure receipt."
                )
    return deepcopy(value)


def record(store, kind, roles, stamp, outcome, observers, *, sources=(), metadata=None):
    tick(stamp)
    if (
        not identifier(kind)
        or not identifier(outcome)
        or not isinstance(roles, dict)
        or not roles
        or not all(identifier(k) and identifier(v) for k, v in roles.items())
        or not observers
        and kind not in UNOBSERVED_CLEANUP
        or not all(identifier(v) for v in observers)
    ):
        raise ReceiptError("A scene needs explicit identities, observers and outcome.")
    sequence = store["sequence"] + 1
    if any(tick(e["clock"]) > tick(stamp) for e in store["events"].values()):
        raise ReceiptError("Saved scene time is ahead of the active game.")
    for uid in sources:
        source = store["events"].get(uid)
        if source is None or tick(source["clock"]) > tick(stamp):
            raise ReceiptError("The scene cause is unavailable or in the future.")
    value = dict(
        kind=kind,
        sequence=sequence,
        roles=deepcopy(roles),
        clock=list(stamp),
        outcome=outcome,
        observers=sorted(set(observers)),
        sources=list(sources),
        metadata=deepcopy(metadata or {}),
    )
    uid = digest([store["clan"], value])
    value["uid"] = uid
    store["events"][uid] = value
    store["sequence"] = sequence
    return value


def declare(store, owner, topic, payload, event):
    source = store["events"].get(event)
    if (
        source is None
        or owner not in source["observers"]
        or owner not in source["roles"].values()
        or not identifier(owner)
        or not identifier(topic)
        or not isinstance(payload, dict)
    ):
        raise ReceiptError(
            "A private fact needs its actual author and originating event."
        )
    uid = digest(["private_fact", store["clan"], owner, topic, payload])
    if uid not in store["facts"]:
        store["facts"][uid] = dict(
            uid=uid,
            owner=owner,
            topic=topic,
            payload=deepcopy(payload),
            created_by=event,
            known={owner: dict(source="self_authored", event=event)},
        )
    return store["facts"][uid]


def disclosure_proves(event, fact, listener):
    return (
        event.get("kind") == "private_disclosure"
        and event.get("outcome") == "completed"
        and event.get("roles") == {"actor": fact["owner"], "target": listener}
        and set(event.get("observers", ())) == {fact["owner"], listener}
        and fact["created_by"] in event.get("sources", ())
        and event.get("metadata", {}).get("fact") == fact["uid"]
        and event["metadata"].get("owner_chose_share") is True
        and event["metadata"].get("listener_consented") is True
    )


def disclose(store, fact_uid, listener, event_uid):
    fact = store["facts"].get(fact_uid)
    event = store["events"].get(event_uid)
    if (
        fact is None
        or event is None
        or listener == fact["owner"]
        or not disclosure_proves(event, fact, listener)
    ):
        raise ReceiptError(
            "Private knowledge requires this fact, recipient and completed mutual consent."
        )
    if event["sequence"] <= store["events"][fact["created_by"]]["sequence"]:
        raise ReceiptError("Disclosure cannot precede the private fact.")
    if listener not in fact["known"]:
        fact["known"][listener] = dict(source="consenting_disclosure", event=event_uid)


def knows(store, fact_uid, cat):
    fact = store["facts"].get(fact_uid)
    return isinstance(fact, dict) and str(cat) in fact.get("known", {})
