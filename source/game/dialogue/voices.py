VOICES = {
    "shy": {"shy", "meek", "cowardly", "skittish"},
    "playful": {
        "playful",
        "childish",
        "bouncy",
        "energetic",
        "noisy",
        "spontaneous",
        "impulsive",
    },
    "proud": {
        "arrogant",
        "confident",
        "ambitious",
        "competitive",
        "smug",
        "bossy",
        "leader-like",
    },
    "compassionate": {"compassionate", "loving", "sweet", "passionate", "emotional"},
    "abrasive": {
        "grumpy",
        "fierce",
        "strict",
        "bullying",
        "troublesome",
        "unruly",
        "rebellious",
    },
    "reserved": {
        "reserved",
        "stoic",
        "aloof",
        "cold",
        "quiet",
        "secretive",
        "lonesome",
    },
    "insecure": {"insecure", "nervous", "self-conscious"},
    "wise": {
        "wise",
        "thoughtful",
        "careful",
        "methodical",
        "calm",
        "mellow",
        "patient",
    },
    "bloodthirsty": {"bloodthirsty"},
    "dark_minded": {"vengeful", "sneaky", "manipulative"},
    "loyal": {"loyal", "faithful", "responsible", "righteous", "justified"},
    "bold": {"bold", "daring", "fearless", "adventurous", "shameless"},
    "clever": {"cunning", "witty", "know-it-all"},
    "gentle": {"humble", "polite", "trusting", "flexible"},
    "honest": {"honest", "sincere"},
    "disciplined": {"disciplined", "obsessive"},
    "eccentric": {"strange", "oblivious", "daydreamer"},
    "sociable": {"charismatic", "flamboyant", "charming", "attention-seeker"},
    "gloomy": {"gloomy"},
}


def voice(trait):
    trait = str(trait).lower()
    return frozenset(key for key, traits in VOICES.items() if trait in traits)


def disposition(speaker, listener):
    """Read only what the speaker feels. A mate or relative can still be an enemy."""
    bond = (getattr(speaker, "relationships", None) or {}).get(getattr(listener, "ID", None))
    if bond is None:
        return "neutral"
    like = getattr(bond, "like", 0)
    trust = getattr(bond, "trust", 0)
    ease = getattr(bond, "comfort", 0)
    if like <= -30:
        return "hostile"
    if min(like, trust, ease) < 0:
        return "guarded"
    if trust >= 50 and ease >= 30 and (like >= 50 or (
        like >= 25 and getattr(bond, "romance", 0) >= 50
    )):
        return "devoted"
    if like >= 25 and trust >= 35:
        return "close"
    if like >= 20:
        return "friendly"
    if getattr(bond, "respect", 0) >= 40:
        return "respectful"
    return "neutral"


def temperament(cat):
    traits = voice(getattr(getattr(cat, "personality", None), "trait", ""))
    if traits & {"shy", "insecure", "reserved", "gloomy"}:
        return "quiet"
    if traits & {"proud", "bold", "abrasive", "disciplined", "bloodthirsty", "dark_minded"}:
        return "blunt"
    if traits & {"playful", "clever", "sociable", "eccentric"}:
        return "wry"
    return "plain"


def upbringing(cat):
    """Use lived experience. A kit with outsider parents can grow up in camp."""
    import sys

    status = getattr(cat, "status", None)
    rank = str(getattr(status, "rank", ""))
    backstory = str(getattr(cat, "backstory", ""))
    categories = getattr(sys.modules.get("scripts.cat.cats"), "BACKSTORIES", {}).get(
        "backstory_categories", {}
    )
    for kind in ("kittypet", "loner", "rogue"):
        if (rank == kind or backstory.startswith((kind, "current_" + kind))
                or backstory in categories.get(kind + "_backstories", ())):
            return kind
    return "clan"


def confiding(speaker, listener):
    """Some cats need longer to open up, especially about another cat."""
    bond = speaker.relationships.get(listener.ID)
    if not bond or min(speaker.moons, listener.moons) < 6:
        return False
    private = temperament(speaker) == "quiet"
    return (
        bond.like >= 20
        and bond.trust >= (55 if private else 40)
        and bond.comfort >= (20 if private else 10)
    )


def prefer_bond(options, stance):
    """Choose within the current situation, before checking recent lines."""
    if stance == "hostile":
        wanted = {"hostile"}
    elif stance == "guarded":
        wanted = {"trust_low"}
    elif stance in ("close", "devoted"):
        wanted = {"close", "trust_high"}
    else:
        return options
    return [row for row in options if wanted.intersection(row[0]["all"])] or options
