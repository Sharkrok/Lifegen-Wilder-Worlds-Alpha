from wilder_worlds_core.record_copy import copy_json_record
from wilder_worlds_core.read_queries import patrol_batch
import json
import marshal
import re
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.moonpool import IDENTITY as MOONPOOL_ID, NAME as MOONPOOL_NAME
from .moonplace_guidance import GHOST_SITE
from .realm_outings import (
    BORDER_ORIGINS,
    DARK_FOREST_ELDER_PREFIX,
    WATCH_PREFIXES,
    watch_prefix,
)
from .residence import independent


NAMES = {
    "forest": ("Moonlit spring", "Fern hollow", "Hidden stream"),
    "beach": ("Tide cavern", "Dune shelter", "Freshwater seep"),
    "mountainous": ("Echoing cave", "Pine shelter", "Snowmelt spring"),
    "plains": ("Starlit pool", "Reed shelter", "Reedbed spring"),
    "desert": ("Star hollow", "Shaded overhang", "Hidden oasis"),
    "wetlands": ("Moonlit pool", "Willow refuge", "Clearwater channel"),
}
SCENIC = {
    "forest": ("Secret hollow", "River edge", "Wildflower meadow"),
    "beach": ("Secluded dune hollow", "Quiet shoreline", "Flowering dunes"),
    "plains": ("Secret hollow", "Reed-lined river edge", "Wildflower meadow"),
    "mountainous": ("Sheltered pine hollow", "Mountain stream edge", "Alpine meadow"),
    "desert": ("Shaded hollow", "Oasis edge", "Desert bloom meadow"),
    "wetlands": ("Willow hollow", "Quiet river edge", "Reed meadow"),
}
TWOLEG_BEACH = "twoleg_beach"
TWOLEG_PLAINS = "twoleg_plains"


def integer(value, label):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid territory " + label)


def date(row, current_tick=None, *, moon_key="moon", week_key="week"):
    moon = row.get(moon_key)
    integer(moon, "record date")
    week = row.get(week_key)
    if week_key in row:
        tick = Calendar(moon, week).tick
    else:
        tick = moon * 4
    if current_tick is not None and tick > current_tick:
        raise ValueError("Territory date is ahead of the saved world")
    return tick


def validate(state, *, current_tick=None):
    # The same completed receipts are checked at departure, publication
    # and return. Reuse a successful check only for byte-identical values.
    batch = patrol_batch()
    if batch is None or not isinstance(state, dict):
        return _validate(state, current_tick=current_tick)
    try:
        # Compare values across independently copied ledgers. Later marshal
        # formats also encode which objects happen to share references.
        signature = marshal.dumps(state, 2)
    except (ValueError, TypeError):
        return _validate(state, current_tick=current_tick)
    checked = batch.setdefault("checked_territories", {})
    if signature in checked:
        prior = checked[signature]
        if current_tick is None or (prior is not None and prior <= current_tick):
            return state
    result = _validate(state, current_tick=current_tick)
    if len(checked) >= 8 and signature not in checked:
        del checked[next(iter(checked))]
    checked[signature] = current_tick
    return result


def _validate(state, *, current_tick=None):
    if (
        not isinstance(state, dict)
        or type(state.get("version")) is not int
        or state["version"] != 1
    ):
        raise ValueError("Territory schema needs review")
    if not isinstance(state.get("clan"), str) or not state["clan"]:
        raise ValueError("Territory Clan identity needs review")
    integer(state.get("revision"), "revision")
    sites = state.get("sites")
    if not isinstance(sites, dict) or not sites:
        raise ValueError("Territory sites need review")
    scope = state.get("residence_scope")
    for key, site in sites.items():
        if (
            not isinstance(key, str)
            or not key
            or not isinstance(site, dict)
            or site.get("id") != key
            or any(
                not isinstance(site.get(field), str) or not site[field]
                for field in ("name", "category", "biome")
            )
            or type(site.get("discovered")) is not bool
            or type(site.get("available")) is not bool
            or not isinstance(site.get("visits"), list)
            or any(not isinstance(row, dict) for row in site["visits"])
        ):
            raise ValueError("Territory site needs review: " + str(key))
        if site["category"] == "meeting" or key.startswith("meeting_"):
            group = site.get("meeting_clan")
            if (
                not isinstance(scope, dict)
                or not independent(scope)
                or site["category"] != "meeting"
                or not isinstance(group, str)
                or not group
                or key != "meeting_" + group
                or not site["discovered"]
            ):
                raise ValueError("Independent meeting location needs review: " + key)
        if site["category"] == "clan_contact" or key.startswith("contact_"):
            group = site.get("contact_clan")
            if (not isinstance(scope, dict) or scope.get("kind") != "outside"
                    or site["category"] != "clan_contact" or not isinstance(group, str)
                    or not group or key != "contact_" + group or not site["discovered"]):
                raise ValueError("Outsider Clan contact location needs review: " + key)
        if site["category"] == "realm_border" or key in BORDER_ORIGINS:
            target = site.get("realm_contact")
            if (
                key not in BORDER_ORIGINS
                or site["category"] != "realm_border"
                or not site["discovered"]
                or not isinstance(target, str)
                or not target
                or not isinstance(scope, dict)
                or scope.get("kind") != "realm"
                or scope.get("group_type") != BORDER_ORIGINS[key]
            ):
                raise ValueError("Afterlife border location needs review: " + key)
        if site["category"] == "realm_watch" or key.startswith(
            (*WATCH_PREFIXES.values(), DARK_FOREST_ELDER_PREFIX)
        ):
            target = site.get("realm_contact")
            prefix = (
                watch_prefix(scope.get("group_type"), key)
                if isinstance(scope, dict)
                else None
            )
            if (
                site["category"] != "realm_watch"
                or not site["discovered"]
                or not isinstance(target, str)
                or not target
                or prefix is None
                or key != prefix + target
                or scope.get("kind") != "realm"
            ):
                raise ValueError("Former Clan visit location needs review: " + key)
        if site["category"] == "realm_guidance" or key == GHOST_SITE:
            if (
                key != GHOST_SITE
                or site["category"] != "realm_guidance"
                or not site["discovered"]
                or not isinstance(scope, dict)
                or scope.get("kind") != "realm"
                or scope.get("group_type") != "starclan"
            ):
                raise ValueError("StarClan Moonplace location needs review.")
        if site.get("found_moon") is not None:
            integer(site["found_moon"], "discovery date")
            date(site, current_tick, moon_key="found_moon", week_key="found_week")
        elif "found_week" in site:
            raise ValueError("Territory discovery week needs its moon")
        for visit in site["visits"]:
            date(visit, current_tick)
            if any(
                not isinstance(visit.get(key), str) or not visit[key]
                for key in ("cat", "action")
            ):
                raise ValueError("Territory visit needs an actor and action")
    no_sacred = (
        state.get("primary_sacred") is None
        and isinstance(scope, dict)
        and type(scope.get("version")) is int
        and scope["version"] == 1
        and scope.get("kind") in ("foreign", "outside", "realm")
    )
    if not no_sacred and state.get("primary_sacred") not in sites:
        raise ValueError("Territory sacred route needs review")
    if not isinstance(state.get("used"), dict) or not isinstance(
        state.get("journal"), list
    ):
        raise ValueError("Territory activity records need review")
    for row in state["journal"]:
        if not isinstance(row, dict):
            raise ValueError("Territory journal needs review")
        date(row, current_tick)
    for field in ("last_scout", "processed_moon"):
        if field in state:
            date({"moon": state[field]}, current_tick)
    weekly = state.get("used_weeks", {})
    if not isinstance(weekly, dict):
        raise ValueError("Weekly territory usage needs review")
    for key, row in weekly.items():
        if (
            not isinstance(key, str)
            or re.fullmatch(
                r"(0|[1-9][0-9]*)\|[^|\s]{1,80}(\|(dawn|daytime|dusk|night))?", key
            )
            is None
            or not isinstance(row, dict)
            or "week" not in row
        ):
            raise ValueError("Weekly territory receipt needs review")
        if "period" in row or len(key.split("|")) == 3:
            from .territory_surveys import PERIODS

            if (
                row.get("period") not in PERIODS
                or row.get("actor") != key.split("|")[1]
                or key
                != str(key.split("|")[0]) + "|" + row["actor"] + "|" + row["period"]
            ):
                raise ValueError("Territory time and actor receipt disagree.")
        if date(row, current_tick) != int(key.split("|", 1)[0]):
            raise ValueError("Weekly territory receipt date disagrees with its key")
        if row.get("site") not in sites or row.get("action") not in (
            "scout",
            "observe",
            "forage",
            "commune",
            "hunt",
            "travel",
            "greet_clan",
            "offer_prey",
            "assist_clan",
            "trespass",
            "request_join",
            "meet_faction",
            "join_faction",
            "leave_faction",
            "raid_faction",
            "peace_faction",
            "confront_faction",
            "revenge_faction",
            "forgive_faction",
        ):
            raise ValueError("Weekly territory receipt location/action needs review")
        if row.get("discovered") is not None and row["discovered"] not in sites:
            raise ValueError("Weekly territory discovery reference needs review")
        if "route_clue" in row and (row["action"] != "observe" or not isinstance(row["route_clue"], str)
                                    or row["route_clue"] not in sites or row["route_clue"] == row["site"]):
            raise ValueError("Weekly territory clue reference needs review")
        if "followed_clue" in row and (row["action"] != "scout" or not isinstance(row["followed_clue"], str)
                                       or row["followed_clue"] != row.get("discovered")):
            raise ValueError("Weekly territory followed clue needs review")
        survey = row.get("survey")
        if survey is not None:
            if (
                not isinstance(survey, dict)
                or type(survey.get("schema")) is not int
                or survey["schema"] != 1
                or survey.get("site") != (row.get("discovered") or row["site"])
                or row.get("action") not in ("observe", "scout")
                or any(
                    not isinstance(survey.get(field), str) or not survey[field]
                    for field in ("owner", "biome", "season", "weather")
                )
                or any(
                    not isinstance(survey.get(field), list)
                    or any(not isinstance(item, str) for item in survey[field])
                    for field in ("prey", "herbs", "terrain")
                )
                or not isinstance(survey.get("reports"), list)
                or any(
                    not isinstance(report, dict)
                    or not isinstance(report.get("animal"), str)
                    or type(report.get("tick")) is not int
                    or not 0 <= report["tick"] <= date(row)
                    for report in survey["reports"]
                )
            ):
                raise ValueError("Saved territory survey findings need review.")
        collected = row.get("collected")
        if collected is not None:
            if (
                not isinstance(collected, dict)
                or not isinstance(collected.get("herb"), str)
                or not collected["herb"]
            ):
                raise ValueError("Weekly territory herb receipt needs review")
            integer(collected.get("amount"), "collected herb count")
        if row["action"] == "hunt" or "caught" in row:
            caught = row.get("caught")
            if (row["action"] != "hunt" or not isinstance(scope, dict)
                    or scope.get("kind") != "outside" or not isinstance(caught, dict)
                    or type(caught.get("amount")) is not int or caught["amount"] < 0
                    or (caught["amount"] == 0 and caught.get("prey") is not None)
                    or (caught["amount"] > 0 and (not isinstance(caught.get("prey"), str) or not caught["prey"]))):
                raise ValueError("Weekly outsider hunting receipt needs review")
        if row["action"] == "travel" or "travel" in row:
            from wilder_worlds_core.outsider_regions import REGIONS

            travel = row.get("travel")
            if (row["action"] != "travel" or not isinstance(scope, dict)
                    or scope.get("kind") != "outside" or not isinstance(travel, dict)
                    or travel.get("origin") not in REGIONS.get(scope.get("group_type"), ())
                    or travel.get("destination") != sites[row["site"]].get("region")
                    or travel.get("destination") not in REGIONS.get(scope.get("group_type"), ())
                    or travel["origin"] == travel["destination"]):
                raise ValueError("Weekly outsider travel receipt needs review")
        from wilder_worlds_core.outsider_reputation import ACTIONS
        from wilder_worlds_core.outsider_factions import ACTIONS as FACTION_ACTIONS

        if row["action"] in FACTION_ACTIONS:
            contact = row.get("contact")
            if (sites[row["site"]].get("region") != "City" or not isinstance(contact, dict)
                    or contact.get("action") != row["action"] or not isinstance(contact.get("group"), str)
                    or not contact["group"].startswith("faction:")
                    or not isinstance(contact.get("witness"), str) or contact.get("tick") != date(row)):
                raise ValueError("Weekly City group encounter needs review")
        elif row["action"] in ACTIONS or "contact" in row:
            contact = row.get("contact")
            if (row["action"] not in ACTIONS or sites[row["site"]]["category"] != "clan_contact"
                    or not isinstance(contact, dict) or contact.get("action") != row["action"]
                    or contact.get("group") != sites[row["site"]]["contact_clan"]
                    or not isinstance(contact.get("witness"), str) or contact.get("tick") != date(row)):
                raise ValueError("Weekly outsider Clan encounter needs review")
    for key, row in state["used"].items():
        if (
            not isinstance(key, str)
            or re.fullmatch(r"(0|[1-9][0-9]*)\|[^|\s]{1,80}", key) is None
            or not isinstance(row, dict)
            or row.get("site") not in sites
        ):
            raise ValueError("Historical territory usage needs review")
        date({"moon": int(key.split("|", 1)[0])}, current_tick)
    from .patrol_receipts import validate as validate_patrols

    validate_patrols(state, current_tick)

    json.dumps(state, allow_nan=False)
    return state


def choose(records, clan, *, current_tick=None):
    candidates = []
    checked = set()
    for row in records:
        if isinstance(row, dict) and row.get("clan") == clan:
            # Several cats carry the same map. Compare the full record, since
            # a damaged copy can still have the right revision number.
            # These bytes live only for this comparison. Never write them to a save.
            signature = marshal.dumps(row)
            if signature in checked:
                continue
            candidates.append(validate(row, current_tick=current_tick))
            checked.add(signature)
    if not candidates:
        return None
    revision = max(row["revision"] for row in candidates)
    latest = [row for row in candidates if row["revision"] == revision]
    if len(latest) > 1 and len({json.dumps(row, sort_keys=True, allow_nan=False) for row in latest}) != 1:
        raise ValueError("Conflicting territory replicas need review")
    return copy_json_record(latest[0])


def prepare(clan, biome, moon, records=(), *, week=None):
    if not isinstance(clan, str) or not clan or not isinstance(biome, str) or not biome:
        raise ValueError("Territory needs a Clan and biome")
    integer(moon, "world date")
    current_tick = Calendar(moon, 3 if week is None else week).tick
    biome = biome.lower()
    state = choose(records, clan, current_tick=current_tick)
    if state is None:
        state = dict(
            version=1,
            clan=clan,
            revision=0,
            sites={},
            used={},
            journal=[],
            primary_sacred="sacred",
        )
    if any(
        site.get("found_moon") is not None and site["found_moon"] > moon
        for site in state["sites"].values()
    ):
        raise ValueError("Territory discovery is ahead of the saved world")
    names = NAMES.get(biome, NAMES["forest"])
    scenic = SCENIC.get(biome, SCENIC["forest"])
    defaults = [
        ("fourtrees", "Fourtrees", "landmark", "fourtrees", True),
        ("batcaves", "Bat cave", "cave", "batcaves", True),
        ("hugeboulder", "Huge boulder", "landmark", "hugeboulder", True),
        ("well", "Well", "water", "well", True),
        ("sacred", MOONPOOL_NAME, "moonplace", None, True),
        ("refuge", names[1], "refuge", None, False),
        ("spring", names[2], "water", None, False),
        ("camp", "Camp paths", "camp", None, True),
        ("training_hollow", "Training hollow", "training", None, True),
        ("secret_hollow", scenic[0], "scenic", None, False),
        ("river_edge", scenic[1], "scenic", None, False),
        ("meadow", scenic[2], "scenic", None, False),
    ]
    if biome == "beach":
        defaults.append((TWOLEG_BEACH, "Twoleg beach", "landmark", None, False))
    elif biome == "plains":
        defaults.append(
            (TWOLEG_PLAINS, "Prairie Twoleg grounds", "landmark", None, False)
        )
    # New destinations start as survey discoveries in existing and newly founded Clans.
    extra = {
        "forest": (("ww_deepwood", "Deep forest", "scenic"), ("ww_old_nest", "Abandoned Twoleg nest", "landmark"),
                   ("ww_sunning_rocks", "Sun-warmed rocks", "scenic")),
        "beach": (("ww_gullcliffs", "Gull cliffs", "landmark"), ("ww_rookery", "Seabird rookery", "scenic"),
                  ("ww_tideline", "Driftwood tideline", "scenic")),
        "mountainous": (("ww_eagle_ledge", "High ledge", "landmark"), ("ww_windswept_tree", "Windswept pine", "refuge"),
                        ("ww_waterfall", "Waterfall lookout", "scenic")),
        "plains": (("ww_horse_place", "Fence-line grazing ground", "landmark"), ("ww_ford", "Old ford", "scenic"),
                   ("ww_lake", "Lake overlook", "scenic")),
        "wetlands": (("ww_stepping_stones", "Stepping stones", "training"), ("ww_lake", "Quiet lake overlook", "scenic"),
                     ("ww_old_nest", "Abandoned shelter", "landmark")),
        "desert": (("ww_windswept_tree", "Windswept tree", "refuge"), ("ww_old_nest", "Abandoned shelter", "landmark"),
                   ("ww_sunning_rocks", "Sun-warmed rocks", "scenic")),
    }
    defaults.extend((key, name, category, None, False)
                    for key, name, category in extra.get(biome, ()))
    changed = False
    for key, name, category, art, known in defaults:
        if key not in state["sites"]:
            state["sites"][key] = dict(
                id=key,
                name=name,
                category=category,
                art=art,
                biome=biome,
                discovered=known,
                available=True,
                found_moon=moon if known else None,
                source="familiar territory" if known else None,
                visits=[],
            )
            changed = True

    sacred = state["sites"].get("sacred")
    if (
        state.get("primary_sacred") == "sacred"
        and sacred is not None
        and sacred["category"] == "moonplace"
        and sacred.get("source") == "familiar territory"
        and sacred["name"] in {MOONPOOL_NAME, *(row[0] for row in NAMES.values())}
        and (
            sacred["name"] != MOONPOOL_NAME
            or sacred.get("shared_location") != MOONPOOL_ID
        )
    ):
        sacred.update(name=MOONPOOL_NAME, shared_location=MOONPOOL_ID)
        changed = True
    if changed:
        state["revision"] += 1
    return validate(state, current_tick=current_tick) if changed else state
