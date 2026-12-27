from copy import deepcopy

from wilder_worlds_core.herb_habitats import rarity
from wilder_worlds_core.wildlife_habitats import profile, site_water
from wilder_worlds_core import field_conditions as conditions
from .herbs import habitat_herbs
from .patrol_locations import site_fits


DESCRIPTIONS = {
    "camp": "Familiar paths around the current camp and its shelters.",
    "training": "A place for supervised lessons and practice with an apprentice.",
    "water": "A waterside route. The recorded water source determines whether fishing is possible.",
    "scenic": "Open ground for local outings, observation and suitable hunting.",
    "landmark": "A recognizable landmark used to orient local patrols.",
    "refuge": "Sheltered ground that offers a stopping place on local routes.",
    "cave": "A cave route. Plants grow at the lit entrance, rather than deep underground.",
    "moonplace": "A ceremonial route for medicine cats and leaders visiting the ancestors.",
    "border": "A boundary route used for scent marking and checking neighboring ground.",
    "outside": "Paths around the current residence.",
}
SEASON_NOTES = {
    "newleaf": "New growth returns. Herb gathering still depends on the plants and habitat here.",
    "greenleaf": "Growing-season resources are available where the local habitat supports them.",
    "leaf-fall": "Herb availability changes as plants die back; river salmon are seasonal.",
    "leaf-bare": "Prey can be harder to find. Only herbs supported by the winter gathering rules are listed.",
}
LANDMARKS = {
    "fourtrees": "A familiar landmark where several woodland paths meet.",
    "hugeboulder": "An exposed boulder that gives patrols a recognizable point to navigate by.",
    "batcaves": "A dark cave with a sheltered entrance. Herb collecting stays near the daylight.",
    "well": "A well used as a local water landmark. Its steep edge needs care.",
    "spring": "A local spring and the vegetation around its freshwater seep.",
    "meadow": "Open hunting ground with low vegetation and seasonal herb patches.",
    "secret_hollow": "A secluded hollow away from the busiest camp paths.",
    "ww_deepwood": "A quiet part of the woods where overlapping canopy muffles the sounds of patrols.",
    "ww_old_nest": "Old Twoleg shelter, with broken boards and unfamiliar scents. Cats should keep well clear of unstable walls.",
    "ww_sunning_rocks": "Smooth rocks that hold warmth and offer a quiet resting place.",
    "ww_gullcliffs": "A high coastal lookout. Birds nest along the cliff, and the exposed edge is dangerous.",
    "ww_rookery": "Birds gather here in large numbers. Cats should avoid disturbing their nests.",
    "ww_tideline": "Driftwood and debris collect along the high tide line. Watch the changing water.",
    "ww_eagle_ledge": "A narrow, exposed ledge above the lower trails. Loose stones and birds of prey are hazards.",
    "ww_windswept_tree": "An isolated tree that marks the turn of the trail and offers some shelter.",
    "ww_waterfall": "A lookout above rushing water, with damp and slippery stones.",
    "ww_horse_place": "Tall grass follows an old fence line. Strange large animals may pass nearby.",
    "ww_ford": "An old crossing route. Check the depth and current before approaching.",
    "ww_lake": "A sheltered overlook above the water, suitable for watching wildlife.",
    "ww_stepping_stones": "A series of stones where apprentices can work on balance under supervision.",

}


def hunting_prey(site, local, season):
    if not site_fits(site, "hunting"):
        return []
    field = conditions.wildlife(site, local, season)
    return sorted(set(field["land"] + list(field["fish"])))


def resources(world, state, site, herb_info):
    scope = state.get("residence_scope") or {}
    group = (
        scope.get("group", "1")
        if scope.get("kind", "home") in ("home", "foreign")
        else None
    )
    territory = (
        world
        if group == "1"
        else next((c for c in world.all_other_clans if str(c.group_ID) == group), None)
    )
    if scope.get("kind") == "foreign" and territory is None:
        raise ValueError("The location owner is no longer registered.")
    biome = site["biome"].casefold()
    camp = str(getattr(territory, "camp_bg", "") or "")
    if str(getattr(territory, "biome", "")).casefold() != biome:
        camp = ""
    if scope.get("kind") == "outside":
        camp = site.get("habitat_camp", camp)
    season = str(world.current_season).casefold()
    local = profile(biome, camp)
    field = conditions.wildlife(site, local, season)
    hunt = site_fits(site, "hunting")
    gather = (site["available"] and scope.get("group_type") != "household"
              and (site["category"] == "water" or site_fits(site, "med")
                   and (scope.get("kind") != "outside" or site.get("region") == "Farm")))
    herbs = [
        name
        for name in habitat_herbs(site, herb_info)
        if isinstance(herb_info.get(name), dict)
        and rarity(herb_info[name], biome, season) > 0
    ] if gather else []
    return dict(territory=territory, group=group, biome=biome, camp=camp, season=season,
                water=site_water(site, local), field=field, herbs=herbs,
                prey=sorted(set(field["land"] + list(field["fish"]))) if hunt else [],
                levels=(field["prey_level"] if hunt else None,
                        conditions.herb_level(len(herbs), season) if gather else None,
                        field["risk"] if site["available"] and (hunt or gather or site["category"] in ("training", "border")) else None))


def build(world, state, site, herb_info, *, weather=None, warnings=()):

    if state.get("sites", {}).get(site["id"]) != site or not site.get("discovered"):
        raise ValueError("Choose a known location from the current territory.")
    scope = state.get("residence_scope") or {}
    stock = resources(world, state, site, herb_info)
    group, territory = stock["group"], stock["territory"]
    biome, camp, season = stock["biome"], stock["camp"], stock["season"]
    body, prey, herbs = stock["water"], stock["prey"], stock["herbs"]
    owner = str(
        getattr(territory, "displayname", None)
        or getattr(territory, "name", "")
        or scope.get("group_type", "Current residence").replace("_", " ").title()
    )
    if territory is not None and not owner.endswith("Clan"):
        owner += "Clan"
    terrain = list(site.get("terrain", ()))
    if site["category"] == "cave":
        terrain.append(
            "Dark passages and uneven footing; the entrance is the herb-gathering area."
        )
    if body in ("river", "stream", "sea", "ocean", "channel"):
        terrain.append(
            "Moving water: avoid entering without a suitable route and swimming ability."
        )
    if site["id"] == "well":
        terrain.append("The well edge is a fall hazard; a well is not a fishing river.")
    if site.get("neighbor"):
        neighbor = next(
            (c for c in world.all_other_clans if str(c.group_ID) == site["neighbor"]),
            world if site["neighbor"] == "1" else None,
        )
        if neighbor is None:
            raise ValueError("The neighboring territory is no longer registered.")
        name = str(getattr(neighbor, "displayname", None) or neighbor.name)
        terrain.append(
            "The far side belongs to "
            + name.removesuffix("Clan")
            + "Clan; this route does not grant entry."
        )
    weather_text = "No current weather observation is recorded for this residence."
    if weather is not None:
        from wilder_worlds_core.hub_reports import LABELS

        weather_text = " · ".join(LABELS[weather["kind"]])
        if weather["kind"] == "rain":
            terrain.append("Rain has left exposed ground slippery.")
        elif weather["kind"] in ("snow", "freeze"):
            terrain.append(
                "Frozen ground needs care. Ice is not proof of a safe crossing."
            )
    reports = [dict(animal=row["animal"], tick=row["tick"]) for row in warnings]
    art = None

    from pathlib import Path

    location_art = "resources/images/ww_locations/" + site["id"] + ".png"
    illustrated = {"fourtrees", "batcaves", "hugeboulder", "well", "sacred",
                   "ww_deepwood", "ww_old_nest", "ww_sunning_rocks", "ww_gullcliffs",
                   "ww_rookery", "ww_tideline", "ww_eagle_ledge", "ww_windswept_tree",
                   "ww_waterfall", "ww_horse_place", "ww_ford", "ww_lake",
                   "ww_stepping_stones"}
    if site["id"] in illustrated and Path(location_art).is_file():
        art = location_art
    elif biome in ("forest", "plains", "mountainous", "beach"):
        from .territory_overview import scenery

        art = scenery(dict(biome=biome, camp=camp or "camp1"), season)
    return dict(
        owner=owner,
        group=group,
        biome=biome,
        season=season,
        water=body,
        description=site.get("description") or LANDMARKS.get(
            site["id"],
            DESCRIPTIONS.get(
                site["category"], "A recorded route in the current residence."
            ),
        ),
        access="Open for suitable activities."
        if site["available"]
        else "Currently closed to activities.",
        seasonal_note=SEASON_NOTES.get(season, ""),
        weather=weather_text,
        prey=sorted(set(prey)),
        herbs=herbs,
        field=stock['field'],
        levels=stock['levels'],
        terrain=terrain,
        reports=reports,
        art=art,
        notes=deepcopy(site["visits"]),
    )


def read(owner, game, state, site):
    from scripts.clan_resources.herb.herb import HERBS
    from wilder_worlds_core.hearing_jurisdiction import current_group
    from wilder_worlds_core.weekly_weather import current
    from wilder_worlds_core.wildlife_sightings import ANIMALS, warning

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    reports = []
    if group is not None:
        for animal in ANIMALS:
            found = warning(animal, actor, owner, game, border=site.get("neighbor"))
            if found:
                reports.append(dict(animal=animal, tick=found["tick"]))
    result = build(
        game.clan,
        state,
        site,
        HERBS,
        weather=current(game, group) if group is not None else None,
        warnings=reports,
    )
    from wilder_worlds_core.kittypet_search import warning as twoleg_warning

    if notice := twoleg_warning(actor, owner, game, site):
        result["terrain"].append(notice)
    if site.get("contact_clan"):
        from wilder_worlds_core.outsider_reputation import label, trust_label

        result["description"] += f" Your reputation is {label(actor).lower()}. This Clan regards you as {trust_label(actor, site['contact_clan']).lower()}."
    if site.get("region") == "City":
        from wilder_worlds_core.outsider_factions import claim, faction_for, grievance, groups, pressure, rivalry
        from wilder_worlds_core.outsider_reputation import trust_label

        faction = claim(game.clan, site["id"])
        if faction:
            leader = owner.all_cats.get(faction["leader"])
            result["access"] = f"Claimed by {faction['name']}."
            result["description"] += f" {faction['name']} is a {faction['temperament']} group of City cats."
            if leader is not None and not leader.dead:
                result["description"] += f" Their leader is {leader.name}."
            if faction_for(game.clan, actor) is faction:
                result["description"] += " You belong to this group."
            else:
                result["description"] += f" They regard you as {trust_label(actor, 'faction:' + faction['id']).lower()}."
            enemies = [row for row in groups(game.clan).values()
                       if row is not faction and rivalry(faction, row)["war"]]
            if enemies:
                result["terrain"].append("At war with " + ", ".join(row["name"] for row in enemies) + ".")
                for rival in enemies:
                    progress = pressure(rival, faction, site["id"])
                    if progress:
                        result["terrain"].append(f"{rival['name']} has made {progress}% progress toward claiming this district.")
            if record := grievance(actor, faction):
                rival = owner.all_cats.get(record["target"])
                if rival is not None and not rival.dead:
                    result["terrain"].append(f"You still remember what {rival.name} did to {record['victim_name']}.")
    return result


def resource_text(details):
    names = lambda rows: (
        ", ".join(name.replace("_", " ") for name in rows) or "None listed."
    )
    field = details["field"]
    prey, herbs, risk = details["levels"]
    overview, notes = [], []
    if prey is not None:
        line = "Prey • " + conditions.LEVELS[prey]
        if details["prey"]:
            sizes = sorted(conditions.SIZES.index(conditions.size(animal, field)) for animal in details["prey"])
            typical = conditions.SIZES[sizes[len(sizes) // 2]].replace("_", " ")
            line += f"\nExpect mostly {typical}, {field['condition']} catches."
            notes.append("Hunting\n" + conditions.behaviour(field, False) + "\n" + names(details["prey"]))
        overview.append(line)
    if herbs is not None:
        overview.append("Herbs • " + conditions.LEVELS[herbs])
        notes.append("Gathering\n" + (names(details["herbs"]) if herbs else "No harvest this season."))
    if risk is not None:
        overview.append("Predators • " + conditions.LEVELS[risk] + " (wildlife only)")
        if field["hazards"]:
            notes.append("Other animal hazards\n" + names(field["hazards"]))
        if field["predators"]:
            notes.append("Predator signs\n" + conditions.behaviour(field, True) + "\n" + names(field["predators"]))
    if not overview:
        return "No hunting or gathering here."
    notes.append("These are seasonal signs. Catches and sightings are not guaranteed.")
    return "\n".join(overview) + "\n\n" + "\n\n".join(notes)


def survey_text(details):
    risks = (
        "\n".join(details["terrain"]) or "No additional terrain warning is recorded."
    )
    reports = ", ".join(row["animal"] for row in details["reports"])
    return (
        details["weather"]
        + "\n\nTerrain\n"
        + risks
        + "\n\nRecent territory reports\n"
        + (
            reports
            + ". These reports concern the territory, not a confirmed animal at this exact site."
            if reports
            else "No recent unresolved predator report. This does not guarantee safety."
        )
    )
