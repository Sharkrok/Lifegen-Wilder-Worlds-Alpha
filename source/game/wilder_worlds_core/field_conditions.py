"""Seasonal conditions shared by known locations and field encounters."""
from .wildlife_habitats import fishing, site_water


LEVELS = ("Barren", "Little", "Moderate", "High", "Abundant")
# Prey, predator activity and cover. A spring and a well are both water
# landmarks, but only one has a sheltered bank.
GROUND = {
    "scenic": (3, 2, "open"),
    "landmark": (2, 2, "edge"),
    "refuge": (3, 1, "cover"),
    "water": (3, 3, "bank"),
    "cave": (1, 2, "rock"),
    "training": (1, 1, "open"),
    "camp": (0, 0, "cover"),
    "fourtrees": (2, 1, "cover"),
    "hugeboulder": (1, 2, "rock"),
    "well": (1, 1, "edge"),
    "spring": (2, 2, "bank"),
    "secret_hollow": (3, 1, "cover"),
    "meadow": (3, 3, "open"),
}
# Shifts in prey, predator activity, and the condition of a typical catch.
SEASONS = {
    "newleaf": (0, 1, "lean"),
    "greenleaf": (1, 0, "well-fed"),
    "leaf-fall": (0, 0, "plump"),
    "leaf-bare": (-1, 1, "thin"),
}
TINY = ("cricket", "beetle", "flea", "moth", "grasshopper", "worm", "minnow",
        "stickleback", "dragonfly", "locust", "centipede", "cockroach")
LARGE = {"salmon", "marmot", "young jackrabbit", "snowshoe hare"}
MEDIUM = {"rabbit", "cottontail", "brown rat", "young pigeon", "grouse", "trout",
          "wood pigeon", "ptarmigan", "prairie dog", "ground squirrel", "young duck"}
FLIERS = ("hawk", "owl", "eagle", "gull", "falcon", "harrier", "vulture")
COLD_SLEEPERS = ("snake", "lizard", "frog", "bear", "marmot", "turtle", "alligator", "scorpion")
SIZES = ("very_small", "small", "medium", "large", "huge")


# Only wildlife from the habitat tables counts. Clan cats, outsiders, patrol
# traffic and disputes never raise this rating. Wild felids are wildlife.
HUNTERS = frozenset({
    "coyote", "hawk", "golden eagle", "badger", "fox", "rattlesnake", "great horned owl",
    "black bear", "wolf", "lynx", "goshawk", "eagle owl", "mountain lion", "bear",
    "bobcat", "wolverine", "sea eagle", "gull", "seal", "otter", "falcon", "scorpion",
    "dog", "raccoon", "owl", "feral dog", "farm dog", "barn owl", "weasel", "snake",
    "stoat", "snow leopard", "arctic fox", "heron", "marsh harrier", "large snake",
    "alligator", "snapping turtle",
})
OTHER_HAZARDS = frozenset({"large rat", "large crab", "wild boar", "vulture"})


def clamp(value):
    return max(0, min(4, value))


def herb_level(count, season):
    if not count:
        return 0
    growth = {"leaf-bare": -1, "greenleaf": 1}.get(season.casefold(), 0)
    return max(1, clamp((count + 1) // 2 + growth))


def wildlife(site, local, season):
    season = season.casefold()
    supply, risk, cover = GROUND.get(site.get("id"), GROUND.get(site.get("category"), (2, 2, "edge")))
    food, danger, condition = SEASONS.get(season, (0, 0, "well-fed"))
    water = site_water(site, local)
    fish = fishing(water, season)
    if fish:
        cover = "bank"
    land, predators, hazards = [], [], []
    cold = season == "leaf-bare"
    for animal in local["prey"] if local else ():
        if cold and any(word in animal for word in TINY + COLD_SLEEPERS):
            continue
        if not water and animal in ("sand flea", "sandpiper", "plover", "shore cricket", "dunlin",
                                   "tern", "small gull", "young duck", "frog", "small water snake"):
            continue
        if cover == "rock" and not any(word in animal for word in (
                "rat", "vole", "mouse", "shrew", "pika", "moth", "beetle", "lizard",
                "chipmunk", "squirrel", "cricket", "wren", "snake", "marmot", "lemming")):
            continue
        land.append(animal)
    for animal in local["predators"] if local else ():
        if cold and any(word in animal for word in COLD_SLEEPERS):
            continue
        if not water and animal in ("otter", "seal", "large crab", "alligator", "snapping turtle", "heron", "sea eagle", "gull"):
            continue
        if cover == "rock" and any(word in animal for word in FLIERS):
            continue
        if animal in HUNTERS:
            predators.append(animal)
        elif animal in OTHER_HAZARDS:
            hazards.append(animal)
    # Newleaf den defence matters in sheltered places, not on every open trail.
    if season == "newleaf" and cover not in ("rock", "cover"):
        danger = 0
    if "salmon" in fish:
        food += 1
        danger += 1
    if cold and cover == "open":
        food -= 1
    if season == "leaf-fall" and cover == "cover":
        food += 1
    return dict(land=land, fish=fish, predators=predators, hazards=hazards, cover=cover, condition=condition,
                prey_level=clamp(supply + food) if land or fish else 0,
                risk=min(len(predators), clamp(risk + danger)) if predators else 0)


def describe_prey(animal, field):
    if any(word in animal for word in TINY):
        return animal
    return field["condition"] + " " + animal


def size(animal, field):
    if any(word in animal for word in TINY):
        return "very_small"
    base = 3 if animal in LARGE else 2 if animal in MEDIUM else 1
    if field["condition"] == "thin" or field["prey_level"] == 0:
        base -= 1
    elif field["condition"] == "plump" and field["prey_level"] >= 3:
        base += 1
    return SIZES[clamp(base)]


def behaviour(field, predator):
    """An observation the player can use before deciding where to go."""
    if predator:
        return {
            "open": "Hunters can see a moving cat from a long way off.",
            "rock": "Check the gaps between the stones for a den before you get close.",
            "bank": "Watch the shallows. Other hunters come here to drink and fish.",
            "cover": "A hunting animal can get close under cover of the undergrowth.",
            "edge": "Hunters often follow the same trails as returning patrols.",
        }[field["cover"]] + " " + {
            "lean": "Adults may defend a den with young.",
            "well-fed": "Young hunters are beginning to range further afield.",
            "plump": "Well-fed adults may guard a kill.",
            "thin": "Hungry adults may follow the scent of fresh-kill back to camp.",
        }[field["condition"]]
    return {
        "open": "Prey bolts for cover at the first sign of movement.",
        "rock": "Listen for a rustle in the cracks between the stones.",
        "bank": "Keep your shadow off the water’s edge.",
        "cover": "Listen for the scrape of paws beneath the leaves.",
        "edge": "Wait where the small trails cross the path.",
    }[field["cover"]] + " " + {
        "lean": "Young prey stays close to shelter.",
        "well-fed": "There’s more movement in the cool of the day.",
        "plump": "Prey lingers to feed before the cold sets in.",
        "thin": "Look for tracks near the last scraps of food.",
    }[field["condition"]]


def encounter_weight(field, animal, predator):
    level = field["risk" if predator else "prey_level"]
    weight = (0.2, 0.6, 1.0, 1.35, 1.8)[level]
    if field["cover"] == "open" and predator and any(word in animal for word in FLIERS):
        weight *= 1.6
    if field["cover"] == "bank" and (animal in field["fish"] or animal in ("otter", "heron", "seal")):
        weight *= 1.6
    return weight


def catch_adjustment(field):
    # A thin catch still counts. Scarcity makes it harder to find one.
    return (-12, -6, 0, 5, 9)[field["prey_level"]]


def predator_traits(field, animal):
    airborne = any(word in animal for word in FLIERS)
    young = field["condition"] == "well-fed" and field["cover"] in ("cover", "bank")
    large = animal in ("bear", "black bear", "wolf", "mountain lion", "wild boar",
                       "snow leopard", "alligator", "golden eagle", "sea eagle")
    build = "young" if young else "large" if large else "full-grown"
    if field["condition"] == "thin":
        build = "lean"
    elif field["condition"] == "plump" and not airborne:
        build = "heavyset"
    if airborne:
        motion = "circling low over the open ground" if field["cover"] == "open" else "watching the trail from above"
    elif field["cover"] == "bank":
        motion = "watching the shallows"
    elif field["cover"] == "rock":
        motion = "sniffing at a gap in the rocks"
    elif field["condition"] == "lean":
        motion = "doubling back along the same stretch of trail"
    elif field["condition"] == "thin":
        motion = "following the scent of prey"
    else:
        motion = "moving quietly along the edge of the trail"
    # Less cover means less time to evade an experienced hunter.
    escape = (4 if young else -3 if large else 0) + (2 - field["risk"]) * 3
    return build, motion, escape
