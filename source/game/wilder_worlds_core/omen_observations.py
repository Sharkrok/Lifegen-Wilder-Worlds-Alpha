from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .services import history_beginning
from .social_news import seal

KEY = "ww_omen_observations"
FIELDS = {
    "schema",
    "uid",
    "observer",
    "world",
    "group",
    "tick",
    "description",
    "source",
}


def valid(row, observer):
    if not isinstance(row, dict) or set(row) != FIELDS:
        return False
    if (
        type(row["schema"]) is not int
        or row["schema"] != 1
        or row["observer"] != observer
        or type(row["tick"]) is not int
        or row["tick"] < 0
        or any(
            not isinstance(row[key], str) or not row[key]
            for key in ("world", "group", "description")
        )
        or not isinstance(row["source"], dict)
        or set(row["source"]) != {"kind", "event", "world", "group", "tick"}
    ):
        return False
    source = row["source"]
    return (
        source["kind"] == "camp_sign"
        and source["event"] == "rare63"
        and type(source["tick"]) is int
        and all(source[key] == row[key] for key in ("world", "group", "tick"))
        and row["uid"]
        == seal({key: value for key, value in row.items() if key != "uid"})
    )


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError(
            "The observed signs need review. Their original records were preserved."
        )
    seen = set()
    for row in value["records"]:
        if not valid(row, cat.ID) or row["uid"] in seen:
            raise ValueError(
                "A sign observation needs review. Its original record was preserved."
            )
        seen.add(row["uid"])
    return deepcopy(value)


def remember(cat, owner, game, description):

    group = current_group(cat, game.clan)
    if owner.all_cats.get(cat.ID) is not cat or group is None:
        raise ValueError("The observed sign needs an actual resident observer.")
    now = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    source = dict(
        kind="camp_sign",
        event="rare63",
        world=str(game.clan.name),
        group=group,
        tick=now.tick,
    )
    row = dict(
        schema=1,
        observer=cat.ID,
        world=source["world"],
        group=group,
        tick=now.tick,
        description=description,
        source=source,
    )
    row["uid"] = seal(row)
    if not valid(row, cat.ID):
        raise ValueError("The sign observation lost its physical source.")
    value = book(cat)
    if not any(previous["uid"] == row["uid"] for previous in value["records"]):
        value["records"].append(deepcopy(row))
        history_beginning(cat)[KEY] = value
    return row


def recent(cat, owner, game, *, weeks=12):
    if (
        owner.all_cats.get(cat.ID) is not cat
        or cat.dead
        or getattr(cat, "faded", False)
    ):
        return []
    now = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    return [
        row
        for row in book(cat)["records"]
        if row["world"] == str(game.clan.name) and 0 <= now - row["tick"] <= weeks
    ]
