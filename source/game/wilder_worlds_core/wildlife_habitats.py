DEFAULTS = {
    "forest": "forest",
    "plains": "prairie",
    "mountainous": "mountain",
    "beach": "coast",
    "desert": "desert",
    "wetlands": "wetland",
}
CAMP_THEMES = {
    ("forest", "camp6"): "burrow",
    ("plains", "camp2"): "burrow",
    ("plains", "camp3"): "wetland",
    ("plains", "camp4"): "forest",
    ("plains", "camp5"): "desert",
    ("plains", "camp6"): "urban",
    ("plains", "camp7"): "farm",
    ("plains", "camp8"): "forest",
    ("plains", "camp9"): "urban",
    ("mountainous", "camp2"): "cave",
    ("mountainous", "camp3"): "alpine",
    ("mountainous", "camp5"): "desert",
    ("mountainous", "camp6"): "cave",
}


CAMP_WATER = {
    ("forest", "camp3"): "stream",
    ("forest", "camp4"): "sea",
    ("forest", "camp5"): "pond",
    ("plains", "camp3"): "bog",
    ("plains", "camp10"): "stream",
    ("mountainous", "camp5"): "stream",
}

POOLS = {
    "prairie": {
        "prey": (
            "prairie dog",
            "field mouse",
            "vole",
            "ground squirrel",
            "cottontail",
            "young jackrabbit",
            "grasshopper",
            "cricket",
            "beetle",
            "locust",
            "small grass snake",
            "quail",
            "meadowlark",
            "lark",
            "gopher",
        ),
        "predators": (
            "coyote",
            "hawk",
            "golden eagle",
            "vulture",
            "badger",
            "fox",
            "rattlesnake",
            "great horned owl",
        ),
    },
    "forest": {
        "prey": (
            "wood mouse",
            "bank vole",
            "shrew",
            "chipmunk",
            "red squirrel",
            "gray squirrel",
            "rabbit",
            "quail",
            "grouse",
            "wood pigeon",
            "thrush",
            "robin",
            "blackbird",
            "wood beetle",
            "small garter snake",
        ),
        "predators": (
            "black bear",
            "wolf",
            "fox",
            "badger",
            "lynx",
            "hawk",
            "goshawk",
            "eagle owl",
            "wild boar",
        ),
    },
    "mountain": {
        "prey": (
            "pika",
            "marmot",
            "rock vole",
            "deer mouse",
            "ground squirrel",
            "snowshoe hare",
            "ptarmigan",
            "grouse",
            "mountain quail",
            "chukar",
            "cricket",
            "small lizard",
            "rock wren",
            "chipmunk",
        ),
        "predators": (
            "mountain lion",
            "wolf",
            "bear",
            "golden eagle",
            "bobcat",
            "fox",
            "rattlesnake",
            "wolverine",
        ),
    },
    "coast": {
        "prey": (
            "sandpiper",
            "plover",
            "small gull",
            "beach mouse",
            "vole",
            "rabbit",
            "shore cricket",
            "sand flea",
            "beetle",
            "small lizard",
            "tern",
            "dunlin",
        ),
        "predators": (
            "sea eagle",
            "gull",
            "fox",
            "coyote",
            "seal",
            "large crab",
            "otter",
            "falcon",
        ),
    },
    "desert": {
        "prey": (
            "kangaroo rat",
            "pocket mouse",
            "ground squirrel",
            "young jackrabbit",
            "cottontail",
            "quail",
            "roadrunner",
            "small lizard",
            "grasshopper",
            "cricket",
            "beetle",
            "small nonvenomous snake",
            "gerbil",
            "sandgrouse",
        ),
        "predators": (
            "coyote",
            "rattlesnake",
            "scorpion",
            "hawk",
            "vulture",
            "bobcat",
            "fox",
            "golden eagle",
        ),
    },
    "urban": {
        "prey": (
            "house mouse",
            "brown rat",
            "young pigeon",
            "sparrow",
            "starling",
            "blackbird",
            "cockroach",
            "cricket",
            "moth",
            "roof rat",
            "dove",
            "beetle",
        ),
        "predators": (
            "dog",
            "fox",
            "raccoon",
            "hawk",
            "owl",
            "large rat",
            "coyote",
            "feral dog",
        ),
    },
    "farm": {
        "prey": (
            "barn mouse",
            "field vole",
            "brown rat",
            "sparrow",
            "young pigeon",
            "quail",
            "rabbit",
            "grasshopper",
            "cricket",
            "beetle",
            "starling",
            "dove",
            "shrew",
        ),
        "predators": (
            "farm dog",
            "fox",
            "barn owl",
            "hawk",
            "badger",
            "raccoon",
            "coyote",
            "large rat",
        ),
    },
    "burrow": {
        "prey": (
            "wood mouse",
            "field mouse",
            "bank vole",
            "shrew",
            "mole",
            "earthworm",
            "beetle",
            "cricket",
            "centipede",
            "young rat",
            "cave moth",
            "small lizard",
        ),
        "predators": ("badger", "fox", "weasel", "large rat", "snake", "stoat"),
    },
    "cave": {
        "prey": (
            "rock mouse",
            "rock vole",
            "shrew",
            "cave cricket",
            "beetle",
            "moth",
            "small lizard",
            "ground squirrel",
            "pika",
            "chipmunk",
            "young rat",
            "centipede",
        ),
        "predators": ("bear", "fox", "weasel", "large rat", "snake", "mountain lion"),
    },
    "alpine": {
        "prey": (
            "pika",
            "snow vole",
            "ptarmigan",
            "snowshoe hare",
            "lemming",
            "marmot",
            "deer mouse",
            "ground squirrel",
            "grouse",
            "snow bunting",
            "beetle",
            "alpine cricket",
        ),
        "predators": (
            "wolf",
            "snow leopard",
            "wolverine",
            "golden eagle",
            "arctic fox",
            "bear",
            "lynx",
        ),
    },
    "wetland": {
        "prey": (
            "water vole",
            "marsh mouse",
            "frog",
            "small water snake",
            "dragonfly",
            "cricket",
            "beetle",
            "snipe",
            "rail",
            "young duck",
            "shrew",
            "moorhen",
        ),
        "predators": (
            "heron",
            "otter",
            "fox",
            "marsh harrier",
            "large snake",
            "alligator",
            "snapping turtle",
            "owl",
        ),
    },
}

FRESHWATER = (
    "trout",
    "perch",
    "minnow",
    "dace",
    "roach",
    "stickleback",
    "freshwater crayfish",
)
SHORE = (
    "shore crab",
    "mussel",
    "clam",
    "cockle",
    "limpet",
    "shrimp",
    "small flounder",
    "herring",
    "sardine",
    "rockpool goby",
)


def profile(biome, camp=""):
    biome, camp = str(biome).casefold(), str(camp).casefold()
    theme = CAMP_THEMES.get((biome, camp), DEFAULTS.get(biome))
    if theme is None:
        return None
    water = CAMP_WATER.get((biome, camp))
    if water is None:
        water = "sea" if biome == "beach" else "bog" if biome == "wetlands" else None
    return dict(
        theme=theme,
        prey=POOLS[theme]["prey"],
        predators=POOLS[theme]["predators"],
        water=water,
    )


def fishing(body, season):
    if body in ("sea", "ocean"):
        return SHORE
    if body == "river":
        return FRESHWATER + (
            ("salmon",) if str(season).casefold() == "leaf-fall" else ()
        )
    if body in ("stream", "lake"):
        return FRESHWATER
    if body == "pond":
        return ("minnow", "roach", "stickleback")
    return ()


def site_water(site, local=None):

    if site.get("significant_water") is True and site.get("water_body") in (
        "river",
        "stream",
        "pond",
        "lake",
        "sea",
        "ocean",
        "channel",
        "bog",
    ):
        return site["water_body"]
    if site.get("id") == "river_edge":
        name = str(site.get("name", "")).casefold()
        return (
            "sea"
            if str(site.get("biome", "")).casefold() == "beach"
            else "river"
            if "river" in name
            else "stream"
            if "stream" in name
            else None
        )
    if site.get("category") == "water" and not any(
        name in str(site.get("name", "")).casefold()
        for name in ("well", "spring", "drinking")
    ):
        return local["water"] if local else None
    return None
