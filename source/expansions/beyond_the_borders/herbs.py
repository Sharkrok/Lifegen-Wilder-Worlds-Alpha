def habitat_herbs(site, base):
    key = site["id"]
    category = site["category"]
    biome = str(site.get("biome", "forest")).lower()
    pools = {
        "camp": ("cobwebs", "moss", "dandelion", "plantain"),
        "training_hollow": ("plantain", "dandelion", "daisy", "burdock"),
        "fourtrees": ("oak_leaves", "wild_garlic", "lungwort", "blackberry", "cobwebs"),
        "hugeboulder": ("thyme", "juniper", "mullein", "cobwebs", "rosemary"),
        "batcaves": ("cobwebs", "moss", "thyme"),
        "well": ("moss", "mallow", "horsetail", "plantain"),
        "river_edge": ("horsetail", "mallow", "marigold", "moss"),
        "spring": ("horsetail", "lungwort", "moss"),
        "secret_hollow": (
            "wild_garlic",
            "lungwort",
            "raspberry",
            "cobwebs",
            "elder_leaves",
            "catmint",
        ),
        "meadow": (
            "daisy",
            "dandelion",
            "tansy",
            "goldenrod",
            "plantain",
            "betony",
            "poppy",
            "ragwort",
            "rosemary",
        ),
        "refuge": (
            "blackberry",
            "burdock",
            "cobwebs",
            "raspberry",
            "elder_leaves",
            "catmint",
        ),
        "sacred": ("moss", "lungwort", "cobwebs"),
        "gathering_island": ("horsetail", "mallow", "oak_leaves", "moss"),
        "border_outer": ("burdock", "mullein", "dandelion", "plantain"),
        "border_inner": (
            "blackberry",
            "raspberry",
            "moss",
            "plantain",
            "elder_leaves",
            "catmint",
        ),
    }
    category_pools = {
        "water": ("horsetail", "mallow", "moss", "marigold"),
        "cave": ("cobwebs", "moss", "thyme"),
        "moonplace": ("moss", "cobwebs", "lungwort"),
        "border": ("burdock", "blackberry", "dandelion", "plantain"),
        "scenic": (
            "daisy",
            "tansy",
            "goldenrod",
            "plantain",
            "betony",
            "poppy",
            "ragwort",
            "rosemary",
        ),
        "landmark": ("juniper", "thyme", "mullein", "cobwebs", "rosemary"),
        "refuge": (
            "blackberry",
            "raspberry",
            "moss",
            "cobwebs",
            "elder_leaves",
            "catmint",
        ),
        "training": ("plantain", "daisy", "dandelion"),
        "camp": ("moss", "cobwebs", "plantain"),
        "gathering": ("oak_leaves", "moss", "blackberry"),
    }
    herbs = pools.get(
        key, category_pools.get(category, ("plantain", "dandelion", "cobwebs"))
    )

    wet = category == "water" or key in (
        "river_edge",
        "spring",
        "well",
        "gathering_island",
    )
    if biome in ("desert", "mountainous", "beach") and not wet:
        herbs = tuple(
            h
            for h in herbs
            if h
            not in (
                "wild_garlic",
                "lungwort",
                "oak_leaves",
                "raspberry",
                "goldenrod",
                "moss",
            )
        )
        if len(herbs) < 2:
            herbs = tuple(dict.fromkeys((*herbs, "thyme", "mullein", "cobwebs")))
    return [h for h in herbs if h in base]
