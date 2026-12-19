from hashlib import sha256

from dialogue.voices import voice as traits


REPLIES = {
    "gentle": {
        "pending": (
            "I care about you. Would you like us to be mates?",
            "When something good happens, you’re the first cat I want to tell. Will you be my mate?",
        ),
        "accepted": (
            "I'm so glad you want this too. Come and sit beside me.",
            "Oh, come closer. I want to hear you say that again.",
        ),
        "declined": (
            "It’s all right. I’d rather know. Be gentle with me for a little while?",
            "I understand. I think I’ll sit here a little longer.",
        ),
    },
    "guarded": {
        "pending": (
            "I don’t say this sort of thing lightly. Will you be my mate?",
            "I'd like us to be mates. What do you think?",
        ),
        "accepted": (
            "Good. I was starting to worry you could hear my heart from there.",
            "I’m glad. I didn’t know how much until you said yes.",
        ),
        "declined": (
            "I see. I’d like to be alone for a bit.",
            "All right. I won't ask again. Let me have a moment.",
        ),
    },
    "bold": {
        "pending": (
            "Will you be my mate? I want you beside me.",
            "I’ve been trying to think of a clever way to ask. Forget it. Will you be my mate?",
        ),
        "accepted": (
            "Yes! I knew I’d be glad I asked.",
            "Come here, you. I’ve been trying to keep my tail still this whole time.",
        ),
        "declined": (
            "Ouch. All right. I can take a no.",
            "Well, that went better in my head. I’ll leave you be.",
        ),
    },
    "thoughtful": {
        "pending": (
            "I keep imagining us growing old together. Would you like to be mates?",
            "I know I want to be your mate. Do you want that too?",
        ),
        "accepted": (
            "My mate. I wanted to hear how it sounded out loud.",
            "I wonder how many times we nearly had this talk.",
        ),
        "declined": (
            "I thought I’d be ready to hear that. Give me a little time.",
            "I’m glad I asked, even if I’d hoped for a different answer.",
        ),
    },
    "hesitant": {
        "pending": (
            "I... would you like to be my mate?",
            "Could we be mates? I’ve only managed to ask the moss until now.",
        ),
        "accepted": (
            "You do? Oh, I'm glad. I was so nervous about asking.",
            "I'm happy. I had more to say, but I've forgotten all of it.",
        ),
        "declined": (
            "Oh. Right. I think I’ll go for a walk.",
            "It’s okay. I just need a moment before I can look you in the eye.",
        ),
    },
    "forthright": {
        "pending": (
            "Would you like to be my mate?",
            "I want us to be mates. Do you feel the same?",
        ),
        "accepted": (
            "Good. I’ve wanted to call you my mate for a long time.",
            "Then it’s settled. Come sit by me.",
        ),
        "declined": (
            "All right. I won’t ask again.",
            "That stings. I’ll be all right, though.",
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
