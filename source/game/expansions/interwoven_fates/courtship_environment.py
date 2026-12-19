from wilder_worlds_core import ground_conditions, weekly_weather
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.water_locations import facts as water_facts
from wilder_worlds_core.wildlife_habitats import profile


def capture(game, host):

    group = current_group(host, game.clan)
    territory = groups(game.clan).get(group)
    if territory is None:
        raise ValueError("A cross-Clan meeting needs its host’s current territory.")
    conditions = ground_conditions.snapshot(game, group, host)
    observed = weekly_weather.current(game, group)
    water, flood = water_facts(game, host)
    habitat = profile(conditions["biome"], conditions["camp"])
    season = str(game.clan.current_season).casefold()
    flags = set()
    trees = habitat is not None and habitat["theme"] in ("forest", "farm", "wetland")
    liquid = not conditions["frozen"]
    fresh = (
        bool(water & {"river", "stream", "pond", "lake", "large_pool", "channel"})
        and liquid
    )
    if trees:
        flags.add("trees")
    if (
        liquid
        and habitat is not None
        and habitat["theme"] in ("forest", "wetland", "burrow", "cave")
    ):
        flags.add("moss")
    if fresh:
        flags.update(("freshwater", "reeds"))
    if liquid and water & {"pond", "large_pool"}:
        flags.add("pool")
    if liquid and "stream" in water:
        flags.add("stream")
    if flood:
        flags.add("flood")
    if conditions["wet"] and liquid:
        flags.add("rain")
    if conditions["frozen"]:
        flags.add("frost")
    if "rain" in flags and any(
        row["name"] in ("Horrible Storms", "Severe Thunderstorm", "Hurricane")
        for row in conditions["sources"]
    ):
        flags.add("storm")
    if observed is not None and observed["kind"] == "fair" and not conditions["wet"]:
        flags.add("clear")
    if season in ("newleaf", "greenleaf") and liquid:
        if not conditions["wet"]:
            flags.add("insects")
        if habitat is not None and (habitat["theme"] != "desert" or conditions["wet"]):
            flags.add("flowers")
    if season == "newleaf" and liquid and not conditions["wet"]:
        flags.add("spring")
    if season == "leaf-fall" and trees and fresh:
        flags.add("leaves")
    if habitat is not None and set(habitat["predators"]) & {"fox", "arctic fox"}:
        flags.add("foxes")
    label = (
        str(getattr(territory, "displayname", None) or territory.name).removesuffix(
            "Clan"
        )
        + "Clan"
    )
    return dict(
        schema=1,
        host=str(host.ID),
        group=group,
        territory=label,
        conditions=conditions,
        weather=observed,
        season=season,
        flood=flood,
        flags=sorted(flags),
    )


def locate(text, scene, evidence):

    from .courtship_scenes import REQUIREMENTS

    return (
        text + " in " + evidence["territory"] + " territory"
        if REQUIREMENTS[scene] - {"familiar"}
        else text
    )
