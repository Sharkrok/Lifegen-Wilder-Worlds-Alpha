from .herbs import habitat_herbs
from wilder_worlds_core.herb_habitats import rarities
from wilder_worlds_core.services import rank
from wilder_worlds_core.hearing_jurisdiction import member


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
