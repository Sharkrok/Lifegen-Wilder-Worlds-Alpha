from copy import deepcopy

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.fire_context import episode as fire_episode


OUTDOORS = frozenset(("training", "hunting", "border", "med", "meeting"))


WEATHER = {
    "Horrible Storms": (2, "violent wind, lightning and falling branches"),
    "Severe Thunderstorm": (
        2,
        "the thunderstorm warning",
        "dangerous lightning and heavy rain",
    ),
    "Hurricane": (2, "the hurricane warning", "high winds and rising coastal water"),
    "Terrible Cold": (2, "the extreme cold"),
    "Great Blizzard": (3, "the blizzard and deep snow"),
    "Floods": (3, "the flood warning", "the flooded paths and swollen waterways"),
    "Heatwave": (2, "the heatwave"),
}


def announced(game, group):

    territory = groups(game.clan).get(group)
    if territory is None:
        return []
    result = []
    fire = fire_episode(game, group)
    if fire is not None:
        result.append(
            dict(
                model=fire["model"],
                slot=fire["slot"],
                name="Wildfire",
                phase=1 if fire["model"] == "legacy" else 0,
                duration=1,
            )
        )
    for slot, elapsed in (
        ("disaster", "disaster_moon"),
        ("second_disaster", "second_disaster_moon"),
    ):
        name, phase = getattr(territory, slot, None), getattr(territory, elapsed, None)
        rule = WEATHER.get(name)
        if rule is not None and type(phase) is int and 0 < phase <= rule[0]:
            result.append(
                dict(
                    model="legacy", slot=slot, name=name, phase=phase, duration=rule[0]
                )
            )
    for slot in ("primary_disaster", "secondary_disaster"):
        event = getattr(territory, slot, None)
        name, phase = (
            getattr(event, "event", None),
            getattr(event, "current_duration", None),
        )
        duration = getattr(event, "duration", None)
        if (
            name in WEATHER
            and type(phase) is int
            and type(duration) is int
            and 0 < phase < duration
        ):
            result.append(
                dict(
                    model="ongoing",
                    slot=slot,
                    name=name,
                    phase=phase,
                    duration=duration,
                )
            )
    return result


def restriction(row, game):

    if row["status"] != "planned" or row["kind"] not in OUTDOORS:
        return None
    sources = announced(game, row["group"])
    dangerous = [source for source in sources if source["name"] != "Heatwave"]
    if dangerous:
        reasons = []
        for source in dangerous:
            rule = (
                (1, "the wildfire")
                if source["name"] == "Wildfire"
                else WEATHER[source["name"]]
            )
            arrived = source["model"] == "ongoing" or source["phase"] > 1
            reason = rule[2] if arrived and len(rule) > 2 else rule[1]
            if reason not in reasons:
                reasons.append(reason)
        return dict(
            action="cancel",
            sources=sources,
            reason="This routine outing is called off because of "
            + " and ".join(reasons)
            + ".",
        )
    if sources and row["period"] == "daytime":
        return dict(
            action="dawn",
            sources=sources,
            reason="This outing is moved to dawn to avoid the hottest part of the heatwave.",
        )
    return None


def departure_error(row, game):
    change = restriction(row, game)
    return (
        change["reason"] + " Review This week for the updated plans." if change else ""
    )


def adjust(row, game):

    change = restriction(row, game)
    if change is None:
        return None
    updated = deepcopy(row)
    updated.setdefault("weather_changes", []).append(
        dict(
            tick=row["tick"],
            revision=row["revision"],
            period=row["period"],
            requests=deepcopy(row["requests"]),
            **deepcopy(change),
        )
    )
    updated.update(revision=row["revision"] + 1, reason=change["reason"])
    if change["action"] == "cancel":
        updated.update(status="cancelled", requests={})
    else:
        updated["period"] = "dawn"

        for answer in updated["requests"].values():
            answer["revision"] = updated["revision"]
    return updated
