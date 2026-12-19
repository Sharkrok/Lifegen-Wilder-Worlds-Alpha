MEETING_EFFECTS = {
    "swap news beside a rain-swollen stream": (8, 8, 3),
    "share a sheltered patch beneath an old oak": (5, 6, 10),
    "leave matching pawprints beside the border hollow": (6, 5, 4),
    "compare the flowers growing on either side of the boundary": (7, 4, 5),
    "watch moths circle above a quiet pool": (4, 4, 8),
    "recognize each other by familiar pawsteps before either speaks": (6, 7, 7),
    "trade memories while the wind hides their voices": (7, 10, 9),
    "pause beside a fallen tree to share a joke": (11, 4, 6),
    "sit together as the first stars emerge": (5, 5, 9),
    "bring fresh flowers to their shared hiding place": (9, 7, 7),
    "wait beneath tangled roots until a shower passes": (5, 8, 8),
    "walk parallel paths on opposite sides of the boundary": (5, 6, 4),
    "watch drifting leaves settle on the water": (4, 4, 8),
    "find one another beside a frost-covered hollow": (7, 6, 5),
    "exchange a greeting beside the old stepping stones": (4, 4, 3),
    "share a quiet story while distant patrols pass": (7, 9, 9),
    "meet where moonlight reaches a sheltered clearing": (6, 7, 6),
    "leave small tokens beside the same weathered stone": (8, 6, 6),
    "listen together to birds returning at dawn": (5, 5, 8),
    "compare childhood memories beside the reeds": (8, 10, 10),
}

GATHERING_ENCOUNTER = "trade stories beneath the trees after a Gathering"

ENCOUNTER_EFFECTS = {
    GATHERING_ENCOUNTER: (12, 7, 6),
    "pause to talk when their patrols cross at the border": (8, 5, 2),
    "shelter together beneath tangled roots during a sudden storm": (9, 10, 10),
    "help each other escape a flooded stream": (13, 18, 9),
    "discover they have both been leaving flowers at the same quiet border hollow": (
        10,
        6,
        5,
    ),
    "discover matching collections of smooth stones beside a secluded pool": (10, 5, 5),
    "find that each has repaired the same abandoned bird nest after a storm": (
        11,
        9,
        6,
    ),
    "recognize flowers they each planted beside a fallen oak": (10, 6, 5),
    "discover they have both been watching the same family of fox cubs from a safe distance": (
        9,
        7,
        5,
    ),
    "meet while each is leaving soft moss at a quiet resting place": (8, 7, 9),
    "find their small gifts of feathers arranged together beneath an old tree": (
        10,
        6,
        7,
    ),
    "realize they have both returned to hear the same dawn birdsong": (9, 5, 8),
    "discover they each mark the changing seasons with flowers beside an old stone": (
        10,
        6,
        6,
    ),
    "pause at the boundary to exchange news of their Clans": (7, 8, 4),
    "step aside for one another on a narrow path and exchange a few words": (6, 5, 5),
    "discover a shared sense of humor while talking near the boundary": (9, 5, 7),
}

MEETINGS = tuple(MEETING_EFFECTS)
ENCOUNTERS = tuple(ENCOUNTER_EFFECTS)


WORDING = {
    "share a sheltered patch beneath an old oak": "share a sheltered patch beneath a tree",
    "trade memories while the wind hides their voices": "trade memories in low voices",
    "bring fresh flowers to their shared hiding place": "bring fresh flowers to the sheltered place where they meet",
    "exchange a greeting beside the old stepping stones": "exchange a greeting beside the water",
    "share a quiet story while distant patrols pass": "share a quiet story beyond the busier paths",
    "help each other escape a flooded stream": "help each other find firm ground beside the rising floodwater",
    "shelter together beneath tangled roots during a sudden storm": "shelter together beneath tangled roots during the storm",
    "pause to talk when their patrols cross at the border": "pause to talk when their paths cross near the border",
    "discover they have both been leaving flowers at the same quiet border hollow": "meet while each is leaving flowers at the same quiet border hollow",
    "discover matching collections of smooth stones beside a secluded pool": "meet while each is arranging smooth stones beside a secluded pool",
    "find that each has repaired the same abandoned bird nest after a storm": "meet while each examines a nest blown down by the storm",
    "recognize flowers they each planted beside a fallen oak": "meet while each is leaving flowers beside a fallen tree",
    "discover they have both been watching the same family of fox cubs from a safe distance": "notice a fox’s tracks, keep well back and exchange a cautious warning",
    "find their small gifts of feathers arranged together beneath an old tree": "meet while each is arranging feathers beneath a tree",
    "realize they have both returned to hear the same dawn birdsong": "meet while each pauses to listen to the dawn birdsong",
    "discover they each mark the changing seasons with flowers beside an old stone": "meet while each is laying flowers beside an old stone",
}

REQUIREMENTS = {
    "swap news beside a rain-swollen stream": frozenset(("rain", "stream")),
    "share a sheltered patch beneath an old oak": frozenset(("trees",)),
    "leave matching pawprints beside the border hollow": frozenset(),
    "compare the flowers growing on either side of the boundary": frozenset(
        ("flowers",)
    ),
    "watch moths circle above a quiet pool": frozenset(("insects", "pool")),
    "recognize each other by familiar pawsteps before either speaks": frozenset(
        ("familiar",)
    ),
    "trade memories while the wind hides their voices": frozenset(),
    "pause beside a fallen tree to share a joke": frozenset(("trees",)),
    "sit together as the first stars emerge": frozenset(("clear",)),
    "bring fresh flowers to their shared hiding place": frozenset(("flowers",)),
    "wait beneath tangled roots until a shower passes": frozenset(("rain", "trees")),
    "walk parallel paths on opposite sides of the boundary": frozenset(),
    "watch drifting leaves settle on the water": frozenset(("leaves",)),
    "find one another beside a frost-covered hollow": frozenset(("frost",)),
    "exchange a greeting beside the old stepping stones": frozenset(("freshwater",)),
    "share a quiet story while distant patrols pass": frozenset(),
    "meet where moonlight reaches a sheltered clearing": frozenset(("clear",)),
    "leave small tokens beside the same weathered stone": frozenset(),
    "listen together to birds returning at dawn": frozenset(("spring",)),
    "compare childhood memories beside the reeds": frozenset(("reeds",)),
    "trade stories beneath the trees after a Gathering": frozenset(),
    "pause to talk when their patrols cross at the border": frozenset(),
    "shelter together beneath tangled roots during a sudden storm": frozenset(
        ("storm", "trees")
    ),
    "help each other escape a flooded stream": frozenset(("flood",)),
    "discover they have both been leaving flowers at the same quiet border hollow": frozenset(
        ("flowers",)
    ),
    "discover matching collections of smooth stones beside a secluded pool": frozenset(
        ("pool",)
    ),
    "find that each has repaired the same abandoned bird nest after a storm": frozenset(
        ("storm", "trees")
    ),
    "recognize flowers they each planted beside a fallen oak": frozenset(
        ("flowers", "trees")
    ),
    "discover they have both been watching the same family of fox cubs from a safe distance": frozenset(
        ("foxes",)
    ),
    "meet while each is leaving soft moss at a quiet resting place": frozenset(
        ("moss",)
    ),
    "find their small gifts of feathers arranged together beneath an old tree": frozenset(
        ("trees",)
    ),
    "realize they have both returned to hear the same dawn birdsong": frozenset(
        ("spring",)
    ),
    "discover they each mark the changing seasons with flowers beside an old stone": frozenset(
        ("flowers",)
    ),
    "pause at the boundary to exchange news of their Clans": frozenset(),
    "step aside for one another on a narrow path and exchange a few words": frozenset(),
    "discover a shared sense of humor while talking near the boundary": frozenset(),
}
FLAGS = frozenset().union(*REQUIREMENTS.values())


def admitted(contexts, environment=None, *, familiar=False):
    if environment is None:
        environment = ()
    if not isinstance(environment, (tuple, list, set, frozenset)) or any(
        not isinstance(flag, str) or flag not in FLAGS for flag in environment
    ):
        raise ValueError("Unsupported courtship environment.")
    flags = set(environment)
    if familiar:
        flags.add("familiar")
    return tuple(context for context in contexts if REQUIREMENTS[context] <= flags)


def wording(context):
    return WORDING.get(context, context)
