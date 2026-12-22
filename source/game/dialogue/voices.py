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


def private_farewell(actor, partner, outcome, seed, *, period="night", border=False,
                     discussed_border=False, war=False):
    """Close an adult private encounter in a way that respects its actual outcome."""
    from random import Random

    other = str(partner.name)
    time = "evening" if period == "dusk" else "night"
    feelings = {disposition(actor, partner), disposition(partner, actor)}
    close = bool(feelings & {"close", "devoted"}) and not feelings & {"guarded", "hostile"}
    voice = temperament(partner)
    if outcome == "declined":
        options = [
            f"You give {other} a little space. The walk home feels longer than usual.",
            f"You part quietly, the unanswered question still on your mind.",
            f"You thank {other} for being honest and make your way home alone.",
            "The night air cools your cheeks as you head back, thinking over what was said.",
        ]
    elif outcome == "interrupted":
        options = [
            f"You tell {other} that the rest of the conversation can wait, then turn toward camp.",
            "You leave the question unanswered for tonight and make your way home.",
            f"You part with {other} before the conversation is finished, hoping for another chance to talk.",
        ]
    elif outcome == "wait":
        options = [
            f"You spend a little longer beside {other}, content to let the question rest.",
            f"You leave when the {time} is growing late, knowing you can talk again when you are both ready.",
            "For a while you listen to the wind together. Some decisions can wait.",
            f"{other} walks beside you for a stretch before you part ways.",
        ]
    elif war or discussed_border:
        options = [
            "You linger together, talking softly about the future. The border feels harder to cross tonight.",
            f"You spend the rest of the {time} with {other}, sharing both your hopes and your worries.",
            "For a little while you let the uncertain future be tomorrow's trouble. You part with the warmth of the moment still with you.",
            f"You return home thinking of the little life you imagined together, and the choices it might bring.",
        ]
    elif close:
        options = [
            f"You spend the rest of the {time} together and return home with a spring in your step.",
            f"You curl up beside {other} until it is nearly time to leave. The walk home seems to fly by.",
            f"You lose track of the {time} in {other}’s company. By the time you reach your nest, you are still smiling.",
            "You share a few more precious moments together before reluctantly going your separate ways.",
            f"You hold {other} close a little longer, dreaming aloud of all the things you might share someday.",
        ]
        if voice == "wry":
            options.append(f"{other} makes you laugh so hard you nearly forget the time. You carry the smile all the way home.")
        elif voice == "quiet":
            options.append(f"You and {other} settle into a comfortable silence, tails resting together until it is time to go.")
        elif voice == "blunt":
            options.append(f"{other} bumps your shoulder before you part. “Come back soon.” You walk home feeling lighter.")
    else:
        options = [
            f"You linger with {other} for the rest of the {time}, surprised by how easy it feels to be together.",
            f"You leave {other} with a small smile, wondering what this moment might mean for the two of you.",
            "The conversation drifts to quieter things, and when you finally head back, your thoughts are still with your companion.",
            f"You share a few unhurried moments with {other} before heading home.",
            "On the way home, you find yourself replaying the words you shared.",
        ]
    if border and outcome == "agreed" and not war and not discussed_border:
        options.append(f"You spend the last quiet moments of the {time} together before crossing back into your own territory, heart a little lighter.")
    return Random(str(seed)).choice(options)
