"""Neutral immutable event provenance; no feature modules or game imports."""

from copy import deepcopy
from hashlib import sha256
import json


class ReceiptError(ValueError):
    pass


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
        raise ReceiptError("Event time needs a valid native calendar stamp.")
    return stamp[1] if stamp[0] == "week" else stamp[1] * 4


def identifier(value):
    return isinstance(value, str) and 0 < len(value) <= 160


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
        or value.get("facts", {}) != {}
    ):
        raise ReceiptError(
            "Saved event provenance needs review; its original records are preserved."
        )
    seen = set()
    for ident, event in value["events"].items():
        if (
            not isinstance(event, dict)
            or not identifier(ident)
            or ident != event.get("uid")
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
            or not all(identifier(v) for v in event["observers"])
            or len(set(event["observers"])) != len(event["observers"])
            or not isinstance(event.get("sources"), list)
            or not all(identifier(v) for v in event["sources"])
            or not isinstance(event.get("metadata"), dict)
            or not identifier(event.get("outcome"))
        ):
            raise ReceiptError("An event lost its explicit identities or source.")
        tick(event.get("clock"))
        seen.add(event["sequence"])
        if (
            digest([value["clan"], {k: v for k, v in event.items() if k != "uid"}])
            != ident
        ):
            raise ReceiptError("An event differs from its recorded contents.")
        for source in event["sources"]:
            prior = value["events"].get(source)
            if (
                not prior
                or prior.get("sequence", value["sequence"]) >= event["sequence"]
                or tick(prior["clock"]) > tick(event["clock"])
            ):
                raise ReceiptError("An event lost an earlier cause.")
    return deepcopy(value)


def record(store, kind, roles, stamp, outcome, observers, *, sources=(), metadata=None):
    now = tick(stamp)
    if (
        not identifier(kind)
        or not identifier(outcome)
        or not isinstance(roles, dict)
        or not roles
        or not all(identifier(k) and identifier(v) for k, v in roles.items())
        or not all(identifier(v) for v in observers)
        or not isinstance(metadata or {}, dict)
    ):
        raise ReceiptError("An event needs explicit identities, outcome and metadata.")
    if any(tick(e["clock"]) > now for e in store["events"].values()):
        raise ReceiptError("Recorded events are ahead of the native calendar.")
    for source in sources:
        if (
            source not in store["events"]
            or tick(store["events"][source]["clock"]) > now
        ):
            raise ReceiptError("The event cause is missing or in the future.")
    row = dict(
        kind=kind,
        sequence=store["sequence"] + 1,
        roles=deepcopy(roles),
        clock=list(stamp),
        outcome=outcome,
        observers=sorted(set(observers)),
        sources=list(sources),
        metadata=deepcopy(metadata or {}),
    )
    ident = digest([store["clan"], row])
    row["uid"] = ident
    store["events"][ident] = row
    store["sequence"] = row["sequence"]
    return row
