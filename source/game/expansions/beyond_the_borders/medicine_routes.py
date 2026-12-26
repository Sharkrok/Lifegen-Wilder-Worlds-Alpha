from .herbs import habitat_herbs
from wilder_worlds_core.herb_habitats import rarities
from wilder_worlds_core.services import rank
from wilder_worlds_core.hearing_jurisdiction import member


# Choose the type of ground first. Extra neighbors should not make a
# healer more likely to travel to the edge of the territory.
EXPOSED = frozenset({
    "well", "river_edge", "ww_old_nest", "ww_gullcliffs", "ww_rookery",
    "ww_tideline", "ww_eagle_ledge", "ww_waterfall", "ww_ford",
    "ww_horse_place", "ww_stepping_stones", "city_railway", "city_rooftops",
})


def herb_routes(sites, rng):
    sheltered, exposed, borders = [], [], []
    for site in sites:
        if site.get("category") == "border" or site.get("neighbor"):
            borders.append(site)
        elif site["id"] in EXPOSED or site.get("category") == "cave" or site.get("terrain"):
            exposed.append(site)
        else:
            sheltered.append(site)
    for group in (sheltered, exposed, borders):
        rng.shuffle(group)
    # Keep every fallback available if the preferred route fails its departure checks.
    interior = exposed + sheltered if rng.randrange(8) == 0 else sheltered + exposed
    return borders + interior if rng.randrange(20) == 0 else interior + borders


def gathering_locations(routes, herb, info):
    residence = routes.residence() if routes.residence is not None else None
    if residence is not None and residence["kind"] not in ("home", "foreign"):
        return []
    sites = routes.sites("med")
    state = routes.read()
    collectors = [
        cat
        for cat in routes.host.owner.all_cats.values()
        if rank(cat) in ("medicine cat", "medicine cat apprentice")
        and (residence is None or member(cat, residence["group"]))
        and routes.available(cat)
    ]
    rates = rarities(info)
    result = []
    for site in sites:
        if herb not in habitat_herbs(site, [herb]):
            continue
        seasons = [
            season
            for season, chance in rates.get(site["biome"].casefold(), {}).items()
            if isinstance(chance, (int, float)) and chance > 0
        ]
        if seasons:
            for collector in collectors:
                try:
                    routes.prepare(state, site["id"], [collector], "med")
                except ValueError:
                    continue
                break
            else:
                continue
            result.append(dict(name=site["name"], biome=site["biome"], seasons=seasons))
    return result
