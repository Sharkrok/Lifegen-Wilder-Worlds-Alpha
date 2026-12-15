REVISION = "reviewed-2026-10-29"

CANDIDATES = {
    "WW_B003_QPR_01": {
        "text": '"I like knowing you\'ll be there," {actor} says. "Even when I '
        "haven't got much to say.\"",
        "route": "qpr_accepted",
        "speaker": "actor",
        "styles": ("clipped", "guarded", "hesitant"),
    },
    "WW_B003_QPR_03": {
        "text": '"You matter to me," {actor} says. "I don\'t need to call you my mate '
        'for that to mean something."',
        "route": "qpr_accepted",
        "speaker": "actor",
        "styles": ("ceremonial", "blunt_affectionate"),
    },
    "WW_B003_QPR_06": {
        "text": '"We can make our own promises," {target} says. "They don\'t have to '
        "sound like anyone else's.\"",
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("rambling", "storyteller"),
    },
    "WW_B003_QPR_10": {
        "text": '"If this stops being what you want, tell me," {target} says. "I\'d '
        'rather hear it from you."',
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("scholarly", "ceremonial"),
    },
    "WW_B007_QPR_CONSENT_RESPONSES_03": {
        "text": '"I wouldn\'t say yes just to spare your feelings," '
        '{target} says. "I mean it. Yes."',
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("guarded",),
    },
    "WW_B008_QPR_NONROMANTIC_ACCEPTANCE_01": {
        "text": '"Yes," {target} says. "And I want to hear what '
        "you're hoping for. Not just guess.\" {actor} "
        "nods.",
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("scholarly", "restless"),
    },
    "WW_B014_NONROMANTIC_PARTNERSHIP_10": {
        "text": "{target} says yes in a whisper. There is no "
        "cheering, only the quiet sound of {actor}'s purr.",
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("hesitant", "gentle"),
    },
    "WW_B017_QPR_CONSENT_AS_SEPARATE_BOND_02": {
        "text": '{target} gives an astonished laugh. "I '
        'thought I was the only one who wanted this."',
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("boisterous", "wry"),
    },
    "WW_B009_AUTONOMOUS_STORIES_01": {
        "text": '"We don\'t have to call it anything else," {actor} '
        'tells {target}. "I know what you mean to me."',
        "route": "qpr_accepted",
        "speaker": "actor",
        "styles": ("clipped", "gentle", "guarded"),
    },
    "WW_B018_AUTONOMOUS_QUEERPLATONIC_STORIES_10": {
        "text": "{actor} waits through a long silence. "
        "{target} finally nods. \"Yes. I'd like "
        'to try."',
        "route": "qpr_accepted",
        "speaker": "target",
        "styles": ("hesitant",),
    },
    "WW_B003_QPR_04": {
        "text": '"I don\'t want that kind of promise," {target} says. "But I\'d still '
        'like you beside me."',
        "route": "qpr_declined",
        "speaker": "target",
        "styles": ("gentle", "hesitant"),
    },
    "WW_B007_QPR_CONSENT_RESPONSES_04": {
        "text": '"I care about you," {target} tells {actor}. "But I '
        "don't want to make that promise. I'm sorry.\"",
        "route": "qpr_declined",
        "speaker": "target",
        "styles": ("gentle", "rambling"),
    },
    "WW_B009_AUTONOMOUS_STORIES_03": {
        "text": '"Not like that," {target} says. "I care about you. I '
        "just don't want that.\" {actor} gives them room.",
        "route": "qpr_declined",
        "speaker": "target",
        "styles": ("blunt_affectionate", "wry"),
    },
    "WW_B014_NONROMANTIC_PARTNERSHIP_03": {
        "text": '"You\'re dear to me," {target} tells {actor}. '
        '"But I don\'t want to make that promise."',
        "route": "qpr_declined",
        "speaker": "target",
        "styles": ("ceremonial", "guarded"),
    },
    "WW_B017_QPR_CONSENT_AS_SEPARATE_BOND_04": {
        "text": '"I want to stay your friend," {target} says. '
        '"That must be enough for me."',
        "route": "qpr_declined",
        "speaker": "target",
        "styles": ("clipped", "blunt_affectionate"),
    },
    "WW_B018_AUTONOMOUS_QUEERPLATONIC_STORIES_02": {
        "text": '"You matter to me," {target} says. "But '
        "I can't promise that kind of "
        'closeness." {actor} nods, though it '
        "takes effort.",
        "route": "qpr_declined",
        "speaker": "target",
        "styles": ("guarded", "scholarly"),
    },
    "WW_B007_QPR_CONSENT_RESPONSES_09": {
        "text": '"I don\'t want this bond anymore," {target} says. '
        '"I wish I had a kinder way to tell you. I don\'t."',
        "route": "qpr_ended",
        "speaker": "target",
        "styles": (
            "clipped",
            "rambling",
            "wry",
            "ceremonial",
            "gentle",
            "guarded",
            "boisterous",
            "scholarly",
            "hesitant",
            "blunt_affectionate",
            "storyteller",
            "restless",
        ),
    },
}

HISTORICAL_TEXTS = {
    "WW_B003_QPR_01": {
        "text": '"I like knowing you will be there," {actor} says.',
        "spoken": False,
    },
    "WW_B003_QPR_03": {
        "text": '"You matter to me," {actor} says. "That is enough."',
        "spoken": False,
    },
    "WW_B003_QPR_06": {
        "text": '"We can make our own promises," {target} says.',
        "spoken": False,
    },
    "WW_B003_QPR_10": {
        "text": '"We must be honest about this bond," {target} says.',
        "spoken": False,
    },
    "WW_B007_QPR_CONSENT_RESPONSES_03": {
        "text": '"I don\'t make promises lightly," {target} says. '
        '"That\'s why my answer is yes."',
        "spoken": False,
    },
    "WW_B007_QPR_CONSENT_RESPONSES_09": {
        "text": '"I can\'t keep making this promise," {target} says. '
        '"I didn\'t want you to hear it from anyone else."',
        "spoken": False,
    },
    "WW_B008_QPR_NONROMANTIC_ACCEPTANCE_01": {
        "text": '"Yes," {target} says. "But let’s decide what '
        'this means for us." {actor} nods.',
        "spoken": False,
    },
}
