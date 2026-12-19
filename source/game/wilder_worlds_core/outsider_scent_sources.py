from copy import deepcopy
from hashlib import sha256
import json

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group

KEY = "ww_outsider_scent_sources"
EVENT_KEY = "ww_outsider_scent_source"
SOURCES = frozenset(
    (
        "gen_misc_any_hardtofind_kittypet2",
        "gen_misc_any_hardtofind_rogue1",
        "multi_misc_any_hardtofind_rogue2",
        "gen_misc_any_hardtofind_rogue3",
    )
)
FIELDS = frozenset(
    (
        "schema",
        "world",
        "event",
        "tick",
        "group",
        "observer",
        "subject",
        "subject_name",
        "identified",
        "id",
    )
)
OPTIONAL = frozenset(("recognized",))


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def seal(row):
    data = {key: value for key, value in row.items() if key != "id"}
    return (
        "outsider_scent|"
        + sha256(
            json.dumps(
                data, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
        ).hexdigest()
    )


def validate(row):
    if (
        not isinstance(row, dict)
        or not FIELDS <= set(row)
        or set(row) - FIELDS - OPTIONAL
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or not isinstance(row.get("event"), str)
        or row["event"] not in SOURCES
        or type(row.get("tick")) is not int
        or row["tick"] < 0
        or type(row.get("identified")) is not bool
        or "recognized" in row
        and type(row["recognized"]) is not bool
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in ("world", "group", "observer", "subject", "subject_name", "id")
        )
        or row["observer"] == row["subject"]
        or row["id"] != seal(row)
    ):
        raise ValueError("The saved outsider scent source needs review.")
    return row


def capture(event, guest, group, owner, game, *, identified, recognized=None):
    observer = event.main_cat
    if (
        event.event_id not in SOURCES
        or owner.all_cats.get(observer.ID) is not observer
        or owner.all_cats.get(guest.ID) is not guest
        or guest is observer
        or observer.dead
        or guest.dead
        or getattr(guest, "faded", False)
        or not guest.status.is_outsider
        or current_group(observer, game.clan) != group
    ):
        raise ValueError("The scent discovery needs its actual observer and outsider.")
    row = dict(
        schema=1,
        world=str(game.clan.name),
        event=event.event_id,
        tick=tick(game),
        group=group,
        observer=observer.ID,
        subject=guest.ID,
        subject_name=str(guest.name),
        identified=identified,
        recognized=identified if recognized is None else recognized,
    )
    row["id"] = seal(row)
    validate(row)
    indexed = owner.outside_cats.get(guest.ID)
    if indexed is not None and indexed is not guest:
        raise ValueError(
            "The outsider scent source conflicts with the population index."
        )
    owner.outside_cats[guest.ID] = guest
    return row


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, sources={}))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("sources"), dict)
    ):
        raise ValueError("The saved outsider scent history needs review.")
    for identifier, row in value["sources"].items():
        validate(row)
        if identifier != row["id"] or cat.ID not in (row["observer"], row["subject"]):
            raise ValueError("The scent history lost its original participants.")
    return value


def attach(event, published, owner, game):
    """Publish hidden provenance beside this exact executed native event."""
    pending = getattr(event, "_ww_scent_source", None)
    if pending is None:
        return
    row = validate(pending)
    observer, subject = (
        owner.all_cats.get(row[key]) for key in ("observer", "subject")
    )
    if (
        observer is not event.main_cat
        or subject is None
        or event.event_id != row["event"]
        or row["world"] != str(game.clan.name)
        or row["tick"] != tick(game)
        or current_group(observer, game.clan) != row["group"]
    ):
        raise ValueError("The scent source changed before its report was published.")
    people = [observer, subject]
    values = {cat.ID: deepcopy(book(cat)) for cat in people}
    for value in values.values():
        earlier = value["sources"].get(row["id"])
        if earlier is not None and earlier != row:
            raise ValueError("The scent discovery conflicts with its earlier account.")
        value["sources"][row["id"]] = deepcopy(row)
    previous = {cat.ID: deepcopy(cat.history.beginning) for cat in people}
    old_fields = deepcopy(getattr(published, "_ww_event_unknown_fields", {}))
    old_ids = list(published.cats_involved)
    try:
        for cat in people:
            beginning = deepcopy(cat.history.beginning or {})
            beginning[KEY] = values[cat.ID]
            cat.history.beginning = beginning
        published._ww_event_unknown_fields = {**old_fields, EVENT_KEY: deepcopy(row)}
        public = [identifier for identifier in old_ids if identifier != subject.ID]
        public.append(observer.ID)
        if row["identified"]:
            public.append(subject.ID)
        published.cats_involved = list(dict.fromkeys(public))
    except BaseException:
        for cat in people:
            cat.history.beginning = previous[cat.ID]
        published._ww_event_unknown_fields = old_fields
        published.cats_involved = old_ids
        raise
