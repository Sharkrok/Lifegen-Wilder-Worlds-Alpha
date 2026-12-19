from copy import deepcopy
from . import flood_routes

from .residence_ecology import resident_known
from .patrol_locations import site_fits
from wilder_worlds_core.clan_relations import groups


def choose(maps, game, leader, task):
    group = str(leader.status.group_ID)
    state = maps.read(leader)
    scope = state.get("residence_scope")
    if (
        scope is not None
        and scope.get("group") != group
        or scope is None
        and group != "1"
    ):
        raise ValueError("The trial map belongs to another Clan.")
    known = {
        key: site
        for key, site in state["sites"].items()
        if site.get("available") is True
        and not flood_routes.restriction(game, state, site)
        and (site.get("discovered") is True or resident_known(state, site))
    }
    clan = groups(game.clan)[group]
    label = str(clan.name).removesuffix("Clan") + "Clan"
    fact = task.get("opportunity") or {}
    place = fact.get("scope", "native")
    if place.startswith("site:"):
        selected = [known[place[5:]]] if place[5:] in known else []
    elif task["id"] in ("fox", "tracking"):
        return dict(
            schema=1,
            group=group,
            source="reported_native",
            revision=state["revision"],
            name="the reported location in " + label + " territory",
            sites=[],
        )
    elif task["id"] == "herbs":
        selected = []
        for sources in task.get("requested_herb_sources", {}).values():
            site = next(
                (known[row["site"]] for row in sources if row.get("site") in known),
                None,
            )
            if site is None:
                return None
            if site not in selected:
                selected.append(site)
    else:
        categories = (
            {"camp"}
            if task["id"] == "night_watch"
            else {"border"}
            if task["id"] in ("boundary", "defense")
            else {"border", "refuge", "landmark", "scenic"}
            if task["id"] in ("patrol", "flood")
            else None
        )
        choices = (
            [site for site in known.values() if site["category"] in categories]
            if categories
            else [
                site
                for site in known.values()
                if site_fits(dict(site, discovered=True), "hunting")
            ]
        )
        opponent = (
            fact.get("source_id", "").split("|")[1]
            if task["id"] == "defense" and fact.get("source") == "war"
            else None
        )
        choices.sort(
            key=lambda site: (
                bool(opponent) and site.get("neighbor") != opponent,
                site["id"],
            )
        )
        selected = choices[:1]
    if not selected:
        return None
    rows = [
        {key: deepcopy(site[key]) for key in ("id", "name", "category", "biome")}
        for site in selected
    ]
    return dict(
        schema=1,
        group=group,
        source="mapped",
        revision=state["revision"],
        name=", then ".join(site["name"] for site in rows),
        sites=rows,
    )
