from hashlib import sha256

from dialogue.voices import voice as traits


REPLIES = {
    "gentle": {
        "pending": (
            "I care about you. Would you like us to be mates?",
            "Would you be my mate? I would be happy with you.",
        ),
        "accepted": (
            "I'm so glad you want this too. Come and sit beside me.",
            "That makes me happy. We can take our time together.",
        ),
        "declined": (
            "Thank you for telling me. I won't ask you to pretend.",
            "I understand. I need a little time, but I heard you.",
        ),
    },
    "guarded": {
        "pending": (
            "I mean this. Would you like to be my mate?",
            "I'd like us to be mates. What do you think?",
        ),
        "accepted": (
            "I'm glad. This matters to me, even if I'm quiet about it.",
            "Then we're agreed. I meant what I said about wanting you.",
        ),
        "declined": (
            "I understand your answer. I'd like some space now.",
            "All right. I won't ask again. Let me have a moment.",
        ),
    },
    "bold": {
        "pending": (
            "Will you be my mate? I want you beside me.",
            "I want to be your mate. Would you like that too?",
        ),
        "accepted": (
            "Yes! I'm glad I asked. I want to be beside you too.",
            "Then come here! I've said my part, and I like your answer.",
        ),
        "declined": (
            "That hurts, but you gave me an answer. I won't argue.",
            "All right. It's your choice. I need a moment with it.",
        ),
    },
    "thoughtful": {
        "pending": (
            "I've thought about this. Would you like to be mates?",
            "I know I want to be your mate. Do you want that too?",
        ),
        "accepted": (
            "I'm glad we want the same thing. We can work out the rest together.",
            "Thank you for telling me. I'm happy to take this step with you.",
        ),
        "declined": (
            "Thank you for being clear. I need time to take that in.",
            "I understand. Wanting this doesn't mean you have to want it too.",
        ),
    },
    "hesitant": {
        "pending": (
            "I... would you like to be my mate?",
            "Could we be mates? You can tell me honestly.",
        ),
        "accepted": (
            "You do? Oh, I'm glad. I was so nervous about asking.",
            "I'm happy. I had more to say, but I've forgotten all of it.",
        ),
        "declined": (
            "All right. I heard you. Could I have a quiet moment?",
            "Thank you for telling me. I won't try to change your answer.",
        ),
    },
    "forthright": {
        "pending": (
            "Would you like to be my mate?",
            "I want us to be mates. Do you feel the same?",
        ),
        "accepted": (
            "Good. I'm glad we both want to be mates.",
            "I'm happy with that. Let's take this step together.",
        ),
        "declined": (
            "I heard you. I won't press you for a different answer.",
            "All right. You were clear with me. I need some time now.",
        ),
    },
}


def style(cat):
    tags = traits(str(cat.personality.trait))
    for name, wanted in (
        ("hesitant", {"shy", "insecure"}),
        ("gentle", {"gentle", "compassionate"}),
        ("guarded", {"reserved", "gloomy", "dark_minded"}),
        ("thoughtful", {"clever", "wise"}),
        ("bold", {"bold", "playful", "sociable"}),
    ):
        if tags & wanted:
            return name
    return "forthright"


def line(proposer, offer, outcome):

    import i18n

    if i18n.config.get("locale") != "en" or outcome not in {
        "pending",
        "accepted",
        "declined",
    }:
        return None
    if (
        not isinstance(offer, dict)
        or offer.get("proposer") != proposer.ID
        or offer.get("status") != outcome
        or type(offer.get("id")) is not int
        or type(offer.get("tick")) is not int
        or not isinstance(offer.get("recipient"), str)
    ):
        return None
    profile = style(proposer)
    options = REPLIES[profile][outcome]
    seed = repr(
        (offer["id"], proposer.ID, offer["recipient"], offer["tick"], profile, outcome)
    )
    index = int.from_bytes(sha256(seed.encode("utf-8")).digest()[:4], "big") % len(
        options
    )
    return options[index]
