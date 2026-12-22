from random import Random

from integration.quarter_moon.clock import Calendar
from .services import history_beginning, optional_callback


KEY = "ww_outsider_region"
REGIONS = {
    "household": ("Twolegplace", "City", "Farm"),
    "loner_group": ("Farm", "Twolegplace", "City", "Carrionplace"),
    "rogue_group": ("City", "Carrionplace"),
    "": ("City", "Farm", "Twolegplace", "Carrionplace"),
}
SHELTERS = {
    "Twolegplace": ("twoleg_backyards", "Twoleg home"),
    "Farm": ("farm_shelter", "Derelict shelter"),
    "City": ("city_alleyway", "Old Quarter alleyways"),
    "Carrionplace": ("carrion_wreckage", "Wreckage"),
}


def read(cat):
    row = (cat.history.beginning or {}).get(KEY)
    if row is None:
        return None
    if (not isinstance(row, dict) or type(row.get("schema")) is not int or row["schema"] != 1
            or not isinstance(row.get("group_type"), str)
            or row.get("region") not in REGIONS.get(row["group_type"], ())
            or not isinstance(row.get("site"), str)
            or not isinstance(row.get("name"), str)
            or "group" not in row or row["group"] is not None and not isinstance(row["group"], str)
            or type(row.get("moon")) is not int or row["moon"] < 0):
        raise ValueError("The saved outsider location needs review.")
    return row


def location(cat):
    if cat is None:
        return None
    kind = str(getattr(cat.status, "group", None))
    if kind not in REGIONS or cat.dead or getattr(cat, "faded", False) or not getattr(cat.status, "is_outsider", False):
        return None
    row = read(cat)
    if row is not None and row["group"] == cat.status.group_ID and row["group_type"] == kind:
        return row["region"], row["name"]
    region = REGIONS[kind][0]
    return region, SHELTERS[region][1]


def same_region(first, second):
    first_place, second_place = location(first), location(second)
    return (first_place is not None and second_place is not None
            and first_place[0] == second_place[0])


def travel_error(cat, moon, destination=None):
    place = location(cat)
    if place is None or cat.moons < 6:
        return "Only grown outsider cats can travel between regions."
    if destination is not None and (
        destination not in REGIONS[str(cat.status.group)] or destination == place[0]
    ):
        return "Choose a different reachable region."
    row = read(cat)
    if row is not None and row["moon"] >= moon:
        return "You have already traveled between regions this moon."
    return ""


def move(cat, moon, site):
    destination = site.get("region")
    if reason := travel_error(cat, moon, destination):
        raise ValueError(reason)
    if destination is None:
        raise ValueError("Choose a location in another region.")
    history_beginning(cat)[KEY] = dict(
        schema=1, group=cat.status.group_ID, group_type=str(cat.status.group),
        region=destination, site=site["id"], name=site["name"], moon=moon,
    )


def advance(owner, game):
    from .outsider_factions import faction_for

    clock = Calendar.load(game.clan.age, game.clan._ww_weekly_clock)
    if clock.week != 0:
        return
    player = game.clan.your_cat
    away = optional_callback(game, "native.camp.away_on_journey")
    living = [cat for cat in owner.all_cats.values()
              if location(cat) is not None and not getattr(cat, "example", False)]
    carers = {identifier for kit in living if kit.moons < 6
              for identifier in (*kit.get_parents(), *getattr(kit, "adoptive_parents", ()))}
    eligible = {cat.ID: cat for cat in living
                if cat is not player and cat.ID not in carers and cat.moons >= 6
                and faction_for(game.clan, cat) is None
                and str(cat.status.group) != "household" and cat.in_camp
                and not cat.not_working() and not (away and away(cat))
                and not travel_error(cat, clock.moon)}
    handled = set()
    changes = []
    for identifier in sorted(eligible):
        if identifier in handled:
            continue
        cat = eligible[identifier]
        family = [cat]
        seen = {identifier}
        for member in family:
            for key in member.mate:
                partner = owner.all_cats.get(key)
                if key not in seen and partner is not None and same_region(cat, partner):
                    seen.add(key)
                    family.append(partner)
        handled.update(member.ID for member in family)
        if any(member.ID not in eligible for member in family):
            continue
        destinations = set(REGIONS[str(cat.status.group)])
        for member in family[1:]:
            destinations.intersection_update(REGIONS[str(member.status.group)])
        destinations.discard(location(cat)[0])
        rng = Random(f"{game.clan.name}|outside-move|{clock.moon}|{sorted(member.ID for member in family)}")
        if not destinations or rng.random() >= .4:
            continue
        region = rng.choice(sorted(destinations))
        site, name = SHELTERS[region]
        changes.append((family, dict(region=region, id=site, name=name)))
    player_place = location(player)
    for family, site in changes:
        origin = location(family[0])[0]
        for cat in family:
            move(cat, clock.moon, site)
        if player_place is None or player_place[0] not in (origin, site["region"]):
            continue
        known = [cat for cat in family if cat.ID in getattr(player, "mate", ())
                 or cat.ID in player.get_parents()
                 or getattr(getattr(player, "relationships", {}).get(cat.ID), "log", ())]
        if not known:
            continue
        from scripts.event_class import Single_Event
        from .litter_news import joined_names

        names = joined_names([str(cat.name) for cat in known])
        if player_place[0] == origin:
            text = f"You say goodbye to {names} before they head toward {site['region']}."
        else:
            text = f"You spot {names} near {site['name']}. They tell you they've come from {origin}."
        game.cur_events_list.append(Single_Event(text, ["misc", "relation"], [player.ID, *(cat.ID for cat in known)]))
