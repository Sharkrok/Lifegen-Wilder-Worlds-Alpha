from copy import deepcopy
from hashlib import sha256
from . import qpr

COOLDOWN = 32
MAX_PAIRS = 128


def pair(a, b):
    return ":".join(sorted((str(a.ID), str(b.ID))))


def number(*parts):
    return int.from_bytes(
        sha256("|".join(map(str, parts)).encode()).digest()[:8], "big"
    )


def decode(value, save_id, tick):
    if value is None:
        return dict(schema=1, save_id=save_id, last_tick=tick, due={}, strained={})
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "save_id", "last_tick", "due", "strained"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["save_id"] != save_id
        or type(value["last_tick"]) is not int
        or not 0 <= value["last_tick"] <= tick
    ):
        raise qpr.QPRError(
            "Unsupported or future QPR world history; existing data was kept."
        )
    for field in ("due", "strained"):
        if not isinstance(value[field], dict) or any(
            not isinstance(k, str) or type(v) is not int or v < 0
            for k, v in value[field].items()
        ):
            raise qpr.QPRError("Invalid QPR cooldown history; existing data was kept.")
    return deepcopy(value)


def strained(one, two):
    for a, b in ((one, two), (two, one)):
        rel = getattr(a, "relationships", {}).get(str(b.ID))
        if rel is not None and (
            getattr(rel, "like", 0) < -10 or getattr(rel, "trust", 0) < -20
        ):
            return True
    return False


def advance(
    value, save_id, tick, cats, player_id, *, enabled, related=None, roll=number
):
    if type(tick) is not int or tick < 0:
        raise qpr.QPRError("Invalid QPR week")
    data = decode(value, save_id, tick)
    if value is None or tick == data["last_tick"]:
        return data, []
    if not enabled:
        data["last_tick"] = tick
        return data, []
    cats = {str(c.ID): c for c in cats}
    pairs = {}
    for ident, cat in cats.items():
        for peer in set(getattr(cat, "relationships", {})) | set(
            qpr.read(cat)["partners"]
        ):
            if peer in cats and peer != ident:
                pairs.setdefault(pair(cat, cats[peer]), (cat, cats[peer]))
    ordered = sorted(pairs, key=lambda key: roll(save_id, tick, key, "order"))[
        :MAX_PAIRS
    ]
    before = {ident: deepcopy(cat.history.beginning) for ident, cat in cats.items()}
    events = []
    changed = set()
    moon = tick // 4
    try:
        for key in ordered:
            a, b = pairs[key]
            if (
                a.dead
                or b.dead
                or getattr(a, "faded", False)
                or getattr(b, "faded", False)
                or a.moons < 12
                or b.moons < 12
            ):
                continue
            if related and related(a, b):
                continue
            status = qpr.state(a, b)
            if status in ("bereaved", "unavailable", "suspended"):
                continue
            if status == "pending":
                link = qpr.read(a)["partners"][str(b.ID)]
                proposer = a if link["proposer"] == str(a.ID) else b
                recipient = b if proposer is a else a
                if str(recipient.ID) == str(player_id):
                    continue
                accepted = qpr.npc_accepts(recipient, proposer)
                qpr.respond(
                    recipient,
                    proposer,
                    accepted,
                    moon,
                    enabled=True,
                    clan=save_id,
                    related=related,
                )
                data["due"][key] = tick + COOLDOWN
                events.append(
                    dict(
                        kind="qpr_accepted" if accepted else "qpr_declined",
                        one=str(proposer.ID),
                        two=str(recipient.ID),
                    )
                )
                continue
            if status == "active":
                if not strained(a, b):
                    data["strained"].pop(key, None)
                    continue
                since = data["strained"].setdefault(key, tick)
                if tick - since < 4:
                    continue

                candidates = [
                    actor
                    for actor, peer in ((a, b), (b, a))
                    if str(actor.ID) != str(player_id)
                    and strained(actor, peer)
                    and (
                        getattr(
                            getattr(actor, "relationships", {}).get(str(peer.ID)),
                            "like",
                            0,
                        )
                        < -10
                        or getattr(
                            getattr(actor, "relationships", {}).get(str(peer.ID)),
                            "trust",
                            0,
                        )
                        < -20
                    )
                ]
                if not candidates:
                    continue
                actor = candidates[0]
                partner = a if actor is b else b
                qpr.end(actor, partner, moon, enabled=True, clan=save_id)
                data["due"][key] = tick + COOLDOWN
                data["strained"].pop(key, None)
                events.append(
                    dict(kind="qpr_ended", one=str(actor.ID), two=str(partner.ID))
                )
                continue
            if (
                tick < data["due"].get(key, 0)
                or str(a.ID) in changed
                or str(b.ID) in changed
            ):
                continue
            if status in ("declined", "ended"):
                link = qpr.read(a)["partners"][str(b.ID)]
                if tick - link["moon"] * 4 < COOLDOWN:
                    continue
            if not qpr.npc_accepts(a, b):
                continue
            if roll(save_id, key, tick, "offer") % 1000 >= 80:
                continue

            proposer = b if str(a.ID) == str(player_id) else a
            recipient = a if proposer is b else b
            qpr.offer(
                proposer, recipient, moon, enabled=True, clan=save_id, related=related
            )
            events.append(
                dict(kind="qpr_proposed", one=str(proposer.ID), two=str(recipient.ID))
            )
            if str(recipient.ID) != str(player_id):
                qpr.respond(
                    recipient,
                    proposer,
                    True,
                    moon,
                    enabled=True,
                    clan=save_id,
                    related=related,
                )
                events.append(
                    dict(
                        kind="qpr_accepted", one=str(proposer.ID), two=str(recipient.ID)
                    )
                )
            changed.update((str(a.ID), str(b.ID)))
            data["due"][key] = tick + COOLDOWN
        data["last_tick"] = tick
        return data, events
    except Exception:
        for ident, cat in cats.items():
            cat.history.beginning = before[ident]
        raise
