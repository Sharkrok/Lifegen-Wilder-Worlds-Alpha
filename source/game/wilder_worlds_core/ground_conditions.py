from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from . import water_locations


WEATHER = {
    "Floods": ("wet", 1, 3),
    "Horrible Storms": ("wet", 1, 2),
    "Severe Thunderstorm": ("wet", 2, 2),
    "Hurricane": ("wet", 2, 2),
    "Terrible Cold": ("frozen", 1, 2),
    "Great Blizzard": ("snow", 1, 3),
}
SHORES = frozenset(
    ("river", "stream", "pond", "lake", "large_pool", "channel", "sea", "ocean")
)


def snapshot(game, group, subject):
    territory = groups(game.clan).get(group)
    if territory is None or current_group(subject, game.clan) != group:
        raise ValueError("Ground conditions require a registered Clan")
    flags = dict(wet=False, frozen=False, snow=False)
    sources = []
    for slot, phase_name in (
        ("disaster", "disaster_moon"),
        ("second_disaster", "second_disaster_moon"),
    ):
        name, phase = (
            getattr(territory, slot, None),
            getattr(territory, phase_name, None),
        )
        rule = WEATHER.get(name)
        if rule is None or type(phase) is not int or not rule[1] <= phase <= rule[2]:
            continue
        flags[rule[0]] = True
        sources.append(
            dict(model="legacy", slot=slot, name=name, phase=phase, duration=rule[2])
        )
    for slot in ("primary_disaster", "secondary_disaster"):
        event = getattr(territory, slot, None)
        name, phase = (
            getattr(event, "event", None),
            getattr(event, "current_duration", None),
        )
        duration = getattr(event, "duration", None)
        rule = WEATHER.get(name)
        if (
            rule is None
            or type(phase) is not int
            or type(duration) is not int
            or not 0 < phase < duration
        ):
            continue
        flags[rule[0]] = True
        sources.append(
            dict(model="ongoing", slot=slot, name=name, phase=phase, duration=duration)
        )
    from . import weekly_weather

    observed = weekly_weather.current(game, group)
    if observed is not None and observed["kind"] in weekly_weather.GROUND:
        name, kind = weekly_weather.GROUND[observed["kind"]]
        flags[kind] = True
        sources.append(
            dict(model="weekly", slot="weather", name=name, phase=1, duration=1)
        )
    flags["frozen"] |= flags["snow"]
    return dict(
        schema=1,
        world=str(game.clan.name),
        group=group,
        tick=Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick,
        biome=str(
            getattr(territory, "override_biome", None)
            or getattr(territory, "biome", "")
        ).casefold(),
        camp=str(getattr(territory, "camp_bg", "") or ""),
        water=sorted(water_locations.facts(game, subject)[0]),
        **flags,
        sources=sources,
    )


def _valid(value, game, group, tick):
    return valid_snapshot(value, str(game.clan.name), group, tick)


def valid_snapshot(value, world, group, tick):
    if (
        not isinstance(value, dict)
        or set(value)
        != {
            "schema",
            "world",
            "group",
            "tick",
            "biome",
            "camp",
            "water",
            "wet",
            "frozen",
            "snow",
            "sources",
        }
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or value["world"] != world
        or value["group"] != group
        or type(value["tick"]) is not int
        or value["tick"] != tick
        or not isinstance(value["biome"], str)
        or not isinstance(value["camp"], str)
        or not isinstance(value["water"], list)
        or any(
            not isinstance(body, str) or body not in SHORES | {"bog"}
            for body in value["water"]
        )
        or value["water"] != sorted(set(value["water"]))
        or any(type(value[key]) is not bool for key in ("wet", "frozen", "snow"))
        or not isinstance(value["sources"], list)
    ):
        return False
    flags = dict(wet=False, frozen=False, snow=False)
    from .weekly_weather import GROUND

    ordinary = {name: kind for name, kind in GROUND.values()}
    for row in value["sources"]:
        if (
            not isinstance(row, dict)
            or set(row) != {"model", "slot", "name", "phase", "duration"}
            or type(row["phase"]) is not int
            or type(row["duration"]) is not int
        ):
            return False
        if row["model"] == "weekly":
            if (
                row["slot"] != "weather"
                or row["name"] not in ordinary
                or row["phase"] != 1
                or row["duration"] != 1
            ):
                return False
            flags[ordinary[row["name"]]] = True
            continue
        if row["name"] not in WEATHER:
            return False
        kind, start, duration = WEATHER[row["name"]]
        if row["model"] == "legacy":
            if (
                row["slot"] not in ("disaster", "second_disaster")
                or row["duration"] != duration
                or not start <= row["phase"] <= duration
            ):
                return False
        elif row["model"] == "ongoing":
            if (
                row["slot"] not in ("primary_disaster", "secondary_disaster")
                or not 0 < row["phase"] < row["duration"]
            ):
                return False
        else:
            return False
        flags[kind] = True
    flags["frozen"] |= flags["snow"]
    return all(value[key] == state for key, state in flags.items())


def evidence(required, subject, game, outing=None):
    group = current_group(subject, game.clan)
    if group is None:
        return None
    if outing:
        now = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
        when = outing.get("tick")
        if type(when) is not int or not 0 <= now - when <= 1:
            return None
        conditions = outing.get("ground_conditions")
        if not _valid(conditions, game, group, when):
            return None
    else:
        conditions = snapshot(game, group, subject)
    if required == "habitat":
        supported = True
    elif required in ("saltwater", "shore"):
        supported = bool(
            set(conditions["water"])
            & ({"sea", "ocean"} if required == "saltwater" else SHORES)
        )
    elif required == "mud":
        supported = conditions["wet"] and not conditions["frozen"]
    elif required == "snow":
        supported = conditions["snow"]
    elif required == "ice":
        supported = conditions["frozen"]
    elif required == "iced_pond":
        supported = conditions["frozen"] and "pond" in conditions["water"]
    elif required == "rain":
        supported = conditions["wet"]
    elif required == "wetlands":
        supported = conditions["biome"] == "wetlands" and not conditions["frozen"]
    elif required in ("desert", "beach"):
        supported = conditions["biome"] == required
    else:
        return None
    return (
        dict(requirement=required, conditions=deepcopy(conditions))
        if supported
        else None
    )


def group_heat(game, group):

    territory = groups(game.clan).get(group)
    if territory is None:
        return None
    sources = []
    for slot, elapsed in (
        ("disaster", "disaster_moon"),
        ("second_disaster", "second_disaster_moon"),
    ):
        phase = getattr(territory, elapsed, None)
        if (
            getattr(territory, slot, None) == "Heatwave"
            and type(phase) is int
            and 0 < phase <= 2
        ):
            sources.append(dict(model="legacy", slot=slot, phase=phase, duration=2))
    for slot in ("primary_disaster", "secondary_disaster"):
        event = getattr(territory, slot, None)
        phase, duration = (
            getattr(event, "current_duration", None),
            getattr(event, "duration", None),
        )
        if (
            getattr(event, "event", None) == "Heatwave"
            and type(phase) is int
            and type(duration) is int
            and 0 < phase < duration
        ):
            sources.append(
                dict(model="ongoing", slot=slot, phase=phase, duration=duration)
            )
    return (
        dict(
            requirement="heatwave",
            world=str(game.clan.name),
            group=group,
            tick=Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick,
            sources=sources,
        )
        if sources
        else None
    )


def recorded_heat(value, game, group, when):

    if (
        type(when) is not int
        or group not in groups(game.clan)
        or not isinstance(value, dict)
        or set(value) != {"requirement", "world", "group", "tick", "sources"}
        or value["requirement"] != "heatwave"
        or value["world"] != str(game.clan.name)
        or value["group"] != group
        or type(value["tick"]) is not int
        or value["tick"] != when
        or not isinstance(value["sources"], list)
        or not value["sources"]
    ):
        return None
    for row in value["sources"]:
        if (
            not isinstance(row, dict)
            or set(row) != {"model", "slot", "phase", "duration"}
            or type(row["phase"]) is not int
            or type(row["duration"]) is not int
        ):
            return None
        if row["model"] == "legacy":
            if (
                row["slot"] not in ("disaster", "second_disaster")
                or row["duration"] != 2
                or not 0 < row["phase"] <= 2
            ):
                return None
        elif row["model"] == "ongoing":
            if (
                row["slot"] not in ("primary_disaster", "secondary_disaster")
                or not 0 < row["phase"] < row["duration"]
            ):
                return None
        else:
            return None
    return deepcopy(value)


def heat_evidence(subject, game, outing=None):

    group = current_group(subject, game.clan)
    if group not in groups(game.clan):
        return None
    if outing:
        now = Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
        when = outing.get("tick")
        if type(when) is not int or not 0 <= now - when <= 1:
            return None
        return recorded_heat(outing.get("heat_conditions"), game, group, when)
    return group_heat(game, group)
