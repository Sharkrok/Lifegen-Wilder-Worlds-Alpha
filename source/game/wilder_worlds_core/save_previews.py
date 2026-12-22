from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re

from integration.quarter_moon.clock import Calendar
from .save_transaction import checked, io_path

SPECIAL_SUFFIXES = {
    "newborn": "kit",
    "kitten": "kit",
    "apprentice": "paw",
    "medicine cat apprentice": "paw",
    "mediator apprentice": "paw",
    "queen's apprentice": "paw",
    "leader": "star",
}
AFTERLIVES = frozenset(("2", "3", "4"))


def require(valid):
    if not valid:
        raise ValueError("Saved Clan information is unavailable.")


def decode(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result)
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Invalid saved number")

    return json.loads(
        raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_constant=invalid
    )


def status(row):
    value = row.get("status")
    require(
        isinstance(value, dict)
        and isinstance(value.get("group_history"), list)
        and bool(value["group_history"])
    )
    history = value["group_history"]
    require(
        all(
            isinstance(entry, dict)
            and (entry.get("group") is None or isinstance(entry["group"], str))
            and isinstance(entry.get("rank"), str)
            for entry in history
        )
    )
    standings = value.get("standing_history", [])
    require(
        isinstance(standings, list)
        and all(
            isinstance(entry, dict)
            and isinstance(entry.get("standing"), list)
            and bool(entry["standing"])
            for entry in standings
        )
    )
    last = history[-1]
    unavailable = any(
        entry.get("group") == last["group"]
        and entry["standing"][-1] in ("lost", "exiled")
        for entry in standings
    )
    return dict(
        rank=last["rank"],
        group=last["group"],
        dead=last["group"] in AFTERLIVES,
        available=not unavailable,
        groups=[entry["group"] for entry in history],
    )


def named(row, history=None):
    state = status(row)
    prefix, suffix = row.get("name_prefix"), row.get("name_suffix")
    require(
        isinstance(prefix, str)
        and bool(prefix)
        and isinstance(suffix, str)
        and type(row.get("specsuffix_hidden", False)) is bool
    )
    name_rank = state["rank"]
    outsiders = {"loner", "rogue", "kittypet"}
    if name_rank in outsiders:
        ranks = dict.fromkeys(entry["rank"] for entry in row["status"]["group_history"])
        name_rank = next((prior for prior in reversed(ranks) if prior not in outsiders), None)
    elif history:
        from .specialist_roles import PUPIL, training_origin

        if name_rank in PUPIL and training_origin(history.get("beginning"), PUPIL[name_rank]):
            name_rank = None
    ending = (
        suffix
        if row.get("specsuffix_hidden", False)
        else SPECIAL_SUFFIXES.get(name_rank, suffix)
    )
    return prefix + ending


def resident(header, player):
    neighbors = header.get("other_clans", [])
    require(isinstance(neighbors, list))
    groups = {"1": header.get("displayname") or header["clanname"]}
    for row in neighbors:
        require(
            isinstance(row, dict)
            and isinstance(row.get("group_ID"), str)
            and row["group_ID"] not in groups
            and isinstance(row.get("name"), str)
            and bool(row["name"])
        )
        groups[row["group_ID"]] = row["name"]
    group = next(
        (group for group in reversed(status(player)["groups"]) if group in groups), "1"
    )
    require(isinstance(groups[group], str) and bool(groups[group]))
    return group, groups[group]


def established_age(header, group):
    clock = Calendar.load(header["clanage"], header.get("ww_quarter_moon_clock"))
    if group == "1":
        offset = header.get("ww_established_moons")
    else:
        offsets = header.get("ww_neighbor_established_moons", {})
        require(isinstance(offsets, dict))
        offset = offsets.get(group)
    if offset is None:
        offset = 0 if group == "1" and header.get("clan_age") == "new" else None
    require(offset is None or type(offset) is int and offset >= 0)
    return dict(moons=None if offset is None else clock.moon + offset, week=clock.week)


def official(header, cats, group, rank):
    if group == "1":
        identifier = header.get(rank)
        if identifier is None:
            return None
        require(isinstance(identifier, str))
        row = cats.get(identifier)
        if row is None:
            return None
        state = status(row)
        return (
            row
            if state["group"] == group
            and state["rank"] == rank
            and state["available"]
            and not state["dead"]
            else None
        )
    found = [
        row
        for row in cats.values()
        if (state := status(row))["group"] == group
        and state["rank"] == rank
        and state["available"]
        and not state["dead"]
    ]
    require(len(found) <= 1)
    return next(iter(found), None)


def read(save_directory, save_id):

    require(
        isinstance(save_id, str) and re.fullmatch(r"[\w -]{1,80}", save_id) is not None
    )
    root = Path(save_directory).absolute()
    require(root.resolve() == root)
    paths = {}

    def file(relative, *, optional=False):
        if relative in paths:
            raw = paths[relative]
            return None if raw is None else decode(raw)
        path = checked(root, relative)
        try:
            raw = io_path(path).read_bytes()
        except FileNotFoundError:
            if not optional:
                raise
            raw = None
        paths[relative] = raw
        return None if raw is None else decode(raw)

    header = file(save_id + "clan.json")
    require(isinstance(header, dict) and header.get("clanname") == save_id)
    rows = file(save_id + "/clan_cats.json")
    require(
        isinstance(rows, list)
        and all(
            isinstance(row, dict)
            and isinstance(row.get("ID"), str)
            and re.fullmatch("[0-9]{1,80}", row["ID"]) is not None
            for row in rows
        )
    )
    cats = {row["ID"]: row for row in rows}
    require(len(cats) == len(rows))
    identifier = header.get("your_cat")
    require(isinstance(identifier, str) and identifier in cats)
    player = cats[identifier]
    group, name = resident(header, player)
    age = established_age(header, group)
    portraits = {}
    for role, row in [
        ("MC", player),
        ("Leader", official(header, cats, group, "leader")),
        ("Deputy", official(header, cats, group, "deputy")),
    ]:
        if row is None:
            portraits[role] = None
            continue

        history = file(
            save_id + "/history/" + row["ID"] + "_history.json", optional=True
        )
        require(history is None or isinstance(history, dict))
        portraits[role] = dict(
            ID=row["ID"],
            name=named(row, history),
            state=status(row),
            body=deepcopy(row),
            history=deepcopy(history or {}),
        )
    for relative, before in paths.items():
        path = checked(root, relative)
        try:
            after = io_path(path).read_bytes()
        except FileNotFoundError:
            after = None
        require(after == before)
    fingerprints = {
        name: None if raw is None else sha256(raw).hexdigest()
        for name, raw in paths.items()
    }
    signature = sha256(json.dumps(fingerprints, sort_keys=True).encode()).hexdigest()
    return dict(
        save_id=save_id,
        world_name=header.get("displayname") or save_id,
        clan_name=name,
        group=group,
        age=age,
        portraits=portraits,
        signature=signature,
        files=fingerprints,
    )


_PREVIEW_CACHE = {}


def load(save_directory, save_id):
    from .resource_reads import file_stamp

    try:
        root = Path(save_directory).absolute()
        require(isinstance(save_id, str) and re.fullmatch(r"[\w -]{1,80}", save_id) is not None)
        require(root.resolve() == root)
        key = (str(root), save_id)

        def stamps(names):
            return {name: file_stamp(checked(root, name)) for name in names}

        previous = _PREVIEW_CACHE.get(key)
        if previous is not None:
            old_stamps, result = previous
            if old_stamps == stamps(old_stamps):
                return deepcopy(result), ""
        result = read(root, save_id)
        if len(_PREVIEW_CACHE) >= 12:
            _PREVIEW_CACHE.pop(next(iter(_PREVIEW_CACHE)))
        _PREVIEW_CACHE[key] = (stamps(result["files"]), deepcopy(result))
        return result, ""
    except (ValueError, TypeError, KeyError, AttributeError, OSError, UnicodeError):
        return None, "Saved Clan information is unavailable."
