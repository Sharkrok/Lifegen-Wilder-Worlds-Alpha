import re
from . import dialogue, qpr
from .dialogue_bank import CANDIDATES, HISTORICAL_TEXTS, REVISION

KINDS = frozenset(("qpr_accepted", "qpr_declined", "qpr_ended"))


def require(condition):
    if not condition:
        raise ValueError(
            "Saved partnership dialogue needs review; its data was preserved."
        )


def validate(store, cats, tick, *, resolve=None):
    cats = dict(cats)
    require(type(tick) is int and tick >= 0)
    require(
        isinstance(store, dict)
        and type(store.get("schema")) is int
        and store["schema"] == 1
        and isinstance(store.get("voices"), dict)
        and isinstance(store.get("episodes"), dict)
    )
    voices = store["voices"]
    require(
        all(
            isinstance(key, str)
            and key
            and isinstance(value, str)
            and value in dialogue.PROFILES
            for key, value in voices.items()
        )
    )
    checked = 0
    receipts = set()
    for uid, row in store["episodes"].items():
        if not isinstance(row, dict):
            continue
        receipt = row.get("receipt")
        candidate_id = row.get("candidate")
        known = isinstance(candidate_id, str) and candidate_id in CANDIDATES
        kind = receipt.get("kind") if isinstance(receipt, dict) else None
        if not known and not (isinstance(kind, str) and kind.startswith("qpr_")):
            continue
        require(isinstance(uid, str) and re.fullmatch("[0-9a-f]{64}", uid) is not None)
        require(
            isinstance(receipt, dict)
            and isinstance(receipt.get("kind"), str)
            and receipt["kind"] in KINDS
            and known
        )
        actor, target = row.get("actor"), row.get("target")
        require(isinstance(actor, str) and isinstance(target, str) and actor != target)
        for identifier in (actor, target):
            if identifier not in cats and resolve is not None:
                archived = resolve(identifier)
                if archived is not None:
                    cats[identifier] = archived
        require(actor in cats and target in cats)
        identity = dialogue.digest([actor, target, receipt])
        require(identity not in receipts)
        receipts.add(identity)
        source, indices = receipt.get("source"), receipt.get("indices")
        require(
            isinstance(source, dict)
            and source.get("kind") == receipt["kind"]
            and type(source.get("moon")) is int
            and source["moon"] >= 0
            and source.get("participants") == [target, actor]
            and isinstance(source.get("text"), str)
            and bool(source["text"])
            and isinstance(indices, dict)
            and set(indices) == {actor, target}
        )
        for identifier in (actor, target):
            events = qpr.read(cats[identifier])["events"]
            index = indices[identifier]
            require(
                type(index) is int
                and 0 <= index < len(events)
                and events[index] == source
            )
        candidate = CANDIDATES[candidate_id]
        require(candidate["route"] == receipt["kind"])
        names = row.get("names")
        require(
            isinstance(names, dict)
            and set(names) == {"actor", "target"}
            and all(isinstance(value, str) for value in names.values())
        )
        if row.get("revision") is None:
            historical = HISTORICAL_TEXTS.get(candidate_id)
            require(historical is not None)
            expected = historical["text"].format(**names)
            if historical["spoken"]:
                expected = names["actor"] + ": " + expected
        else:
            require(row["revision"] == REVISION)
            speaker = actor if candidate["speaker"] == "actor" else target
            profiles = {"actor": voices.get(actor), "target": voices.get(target)}
            require(
                row.get("speaker") == speaker
                and row.get("voice") == voices.get(speaker)
                and dialogue.compatible(candidate, profiles)
            )
            expected = dialogue.rendered(candidate, names)
        require(row.get("text") == expected)
        knowledge = row.get("knowledge")
        require(isinstance(knowledge, dict) and set(knowledge) == {actor, target})
        for value in knowledge.values():
            require(
                isinstance(value, dict)
                and value.get("source") == "direct_participation"
            )
            stamp = value.get("learned_at")
            require(
                isinstance(stamp, list)
                and len(stamp) == 2
                and stamp[0] in ("week", "moon")
                and type(stamp[1]) is int
                and stamp[1] >= 0
            )
            learned = stamp[1] if stamp[0] == "week" else stamp[1] * 4
            require(source["moon"] * 4 <= learned <= tick)
        checked += 1
    return checked
