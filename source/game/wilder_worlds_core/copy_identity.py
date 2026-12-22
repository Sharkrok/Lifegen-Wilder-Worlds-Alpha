"""Rebind mutable records only inside an isolated same-game copy."""
from types import SimpleNamespace

from . import event_receipts, starting_families, social_news


def census(header, old, new):
    if starting_families.WORLD not in header:
        return False
    starting_families.restore(SimpleNamespace(name=old), header)
    row = header[starting_families.WORLD]
    if not isinstance(row, dict):
        raise ValueError("Missing starting household census.")
    row["world"] = new
    row["seal"] = social_news.seal({k: v for k, v in row.items() if k != "seal"})
    starting_families.restore(SimpleNamespace(name=new), header)
    return True


def graduation(value, old, new):
    """Keep the receipt graph and its lookup tables in sync after a rename."""
    if (not isinstance(value, dict) or type(value.get("schema")) is not int
            or value["schema"] != 1 or value.get("clan") != old
            or not isinstance(value.get("receipts"), dict)):
        raise ValueError("The graduation record belongs to another save.")
    receipts = event_receipts.read(value["receipts"], old)
    ids = {}
    events = {}
    for event in sorted(receipts["events"].values(), key=lambda row: row["sequence"]):
        uid = event.pop("uid")
        event["sources"] = [ids[source] for source in event["sources"]]
        for field, reference in event["metadata"].items():
            if isinstance(reference, str) and reference in ids:
                event["metadata"][field] = ids[reference]
        replacement = event_receipts.digest([new, event])
        event["uid"] = replacement
        events[replacement] = event
        ids[uid] = replacement
    receipts.update(clan=new, events=events)
    event_receipts.read(receipts, new)
    for table in ("promotions", "ceremonies", "certificates", "departures", "results"):
        updated = {}
        for key, row in value[table].items():
            source = row["source"]
            original = value["receipts"]["events"][source]
            if row != {"source": source, **original["metadata"]}:
                raise ValueError("Graduation details differ from the recorded event.")
            updated[ids.get(key, key)] = dict(events[ids[source]]["metadata"], source=ids[source])
        value[table] = updated
    value.update(clan=new, receipts=receipts)

def sidecars(folder, old, new, decode, write_json):
    """Rebind current state in the isolated copy. Past stories keep their names."""
    import hashlib

    changes = []

    def save(path, before, data, rule):
        write_json(path, data)
        changes.append(dict(file=path.relative_to(folder).as_posix(), rule=rule,
                            source_id=old, destination_id=new,
                            before_sha256=hashlib.sha256(before).hexdigest(),
                            after_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))

    from .event_records import ARCHIVE, MOON_FEED, _valid_feed
    path = folder / ARCHIVE
    if path.is_file():
        raw = path.read_bytes()
        archive = decode(raw)
        if MOON_FEED in archive:
            feed = archive[MOON_FEED]
            if not _valid_feed(feed) or feed["clan"] != old:
                raise ValueError("The combined moon report does not match this save.")
            feed["clan"] = new
            save(path, raw, archive, "core.moon-report-owner")

    for path in sorted((folder / "history").glob("*_history.json")):
        raw = path.read_bytes()
        data = decode(raw)
        beginning = data.get("beginning")
        if not isinstance(beginning, dict) or "brook_dark_war" not in beginning:
            continue
        state = beginning["brook_dark_war"]
        if (not isinstance(state, dict) or state.get("clan") != old
                or type(state.get("revision")) is not int or state["revision"] < 0):
            raise ValueError("Dark Forest command history does not match this save.")
        state["clan"] = new
        save(path, raw, data, "echoes-and-embers.command-owner")
    return changes
