RIVER_FALL = "multi_injury_multiwaterinthelungs1"
RIVER_RESCUE = "multi_misc_any_adultsavingkitapprentice1"
APPRENTICE_SWIM = "lifegen_app9"


def swimming_site(site):
    sites = {site.get("id"): site}
    return mapped_river(sites) or mapped_stream(sites)


def allowed(event_id, game):
    if event_id not in (RIVER_FALL, RIVER_RESCUE):
        return True
    clan = game.clan
    return (
        announced_flood(clan)
        or native_river(clan)
        or discovered_river(game, biome=getattr(clan, "override_biome", None))
    )


def native_river(clan):
    biome = str(getattr(clan, "biome", "")).casefold()
    active = str(getattr(clan, "override_biome", None) or biome).casefold()
    if active != biome:
        return False
    return any(
        isinstance(body, dict)
        and body.get("significant") is True
        and body.get("kind") == "river"
        for body in getattr(clan, "significant_water", ()) or ()
    )


def mapped_river(sites, *, biome=None):
    for key, site in sites.items():
        if not site.get("discovered") or not site.get("available"):
            continue
        if (
            biome is not None
            and str(site.get("biome", "")).casefold() != str(biome).casefold()
        ):
            continue
        body = site.get("water_body")
        if body == "river" and site.get("significant_water") is True:
            return True
        if (
            body is None
            and key == "river_edge"
            and "river" in site.get("name", "").casefold()
        ):
            return True
    return False


def mapped_stream(sites, *, biome=None):
    for key, site in sites.items():
        if not site.get("discovered") or not site.get("available"):
            continue
        if (
            biome is not None
            and str(site.get("biome", "")).casefold() != str(biome).casefold()
        ):
            continue
        body = site.get("water_body")
        if body == "stream" and site.get("significant_water") is True:
            return True
        if (
            body is None
            and key == "river_edge"
            and "stream" in site.get("name", "").casefold()
        ):
            return True
    return False


def announced_flood(clan):
    for disaster_name, elapsed_name in (
        ("disaster", "disaster_moon"),
        ("second_disaster", "second_disaster_moon"),
    ):
        if (
            getattr(clan, disaster_name, None) == "Floods"
            and type(getattr(clan, elapsed_name, None)) is int
            and 0 < getattr(clan, elapsed_name) <= 3
        ):
            return True
    for name in ("primary_disaster", "secondary_disaster"):
        disaster = getattr(clan, name, None)
        if (
            getattr(disaster, "event", None) == "Floods"
            and type(getattr(disaster, "current_duration", None)) is int
            and type(getattr(disaster, "duration", None)) is int
            and 0 < disaster.current_duration < disaster.duration
        ):
            return True
    return False


def discovered_river(game, *, biome=None):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beyond-the-borders.patrol-read" not in runtime.capabilities:
        return False
    try:
        sites = runtime.get("beyond-the-borders.patrol-read")()["sites"]
    except ValueError:
        return False
    return mapped_river(sites, biome=biome)
