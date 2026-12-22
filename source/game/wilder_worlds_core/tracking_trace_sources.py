VARIANTS = (
    (
        "r_c soon realizes that the pawprints smell of c_n. Someone must have wandered through this section of the "
        "border recently, but it's not a threat.",
        ("r_c", False),
    ),
    (
        "It turns out they were r_c's own pawprints... r_c huffs with embarrassment, suddenly grateful "
        "{PRONOUN/r_c/subject}{VERB/r_c/'re/'s} alone.",
        ("r_c", True),
    ),
    (
        "app1 soon realizes that the pawprints smell of c_n. Someone must have wandered through this section of "
        "the border recently, but it's not a threat. In fact... {PRONOUN/app1/subject}{VERB/app1/'re/'s} pretty "
        "sure this is {PRONOUN/app1/poss} mentor's scent. And {PRONOUN/app1/poss} mentor has been hinting "
        "{PRONOUN/app1/subject}'ll have an assessment soon.",
        ("app1", False),
    ),
    (
        "It turns out they were app1's own pawprints... app1 huffs with embarrassment, suddenly grateful "
        "{PRONOUN/app1/subject}{VERB/app1/'re/'s} alone. {PRONOUN/app1/subject/CAP} {VERB/app1/don't/doesn't} want "
        "to look dumb in front of other cats.",
        ("app1", True),
    ),
    (
        "It turns out they were r_c's own pawprints... r_c huffs with embarrassment, suddenly grateful that "
        "{PRONOUN/r_c/poss} patrol is so small. Fewer eyes watching that embarrassing moment.",
        ("r_c", True),
    ),
    (
        "It turns out they were app1's own pawprints... app1 huffs with embarrassment, suddenly grateful that "
        "{PRONOUN/app1/poss} patrol is so small. Fewer eyes watching that embarrassing moment. "
        "{PRONOUN/app1/subject/CAP} {VERB/app1/don't/doesn't} want to look dumb in front of other cats.",
        ("app1", True),
    ),
    (
        "It turns out they were r_c's own pawprints... r_c huffs with embarrassment and can't meet the eyes of the "
        "rest of the patrol.",
        ("r_c", True),
    ),
    (
        "It turns out they were app1's own pawprints... app1 huffs with embarrassment and can't meet the eyes of "
        "the rest of the patrol. {PRONOUN/app1/subject/CAP} {VERB/app1/don't/doesn't} want to look dumb in front "
        "of other cats.",
        ("app1", True),
    ),
    (
        "app1 soon realizes that the pawprints smell of c_n. Someone must have wandered through this section of "
        "the border recently, but it's not a threat. In fact... {PRONOUN/app1/subject}{VERB/app1/'re/'s} pretty "
        "sure this is {PRONOUN/app1/poss} mentor's scent. And {PRONOUN/app1/poss} mentor has been hinting that "
        "{PRONOUN/app1/subject}'ll have an assessment soon.",
        ("app1", False),
    ),
    (
        "It turns out they were r_c's own pawprints... r_c huffs with embarrassment, suddenly grateful that their "
        "patrol is so small. Fewer eyes watching that embarrassing moment.",
        ("r_c", True),
    ),
    (
        "It turns out they were app1's own pawprints... app1 huffs with embarrassment, suddenly grateful that "
        "their patrol is so small. Fewer eyes watching that embarrassing moment. {PRONOUN/app1/subject/CAP} "
        "{VERB/app1/don't/doesn't} want to look dumb in front of other cats.",
        ("app1", True),
    ),
    (
        "app1 soon realizes that underneath the strange scent, there are pawprints that smell of c_n. Someone must "
        "have wandered through this section of the border recently. In fact... "
        "{PRONOUN/app1/subject}{VERB/app1/'re/'s} pretty sure this is {PRONOUN/app1/poss} mentor's scent. And "
        "{PRONOUN/app1/poss} mentor has been hinting {PRONOUN/app1/subject}'ll have an assessment soon.",
        ("app1", False),
    ),
)

EVENT_VARIANTS = {
    "bch_bord_trackrogue1": (0, 1),
    "bch_bord_trackrogue2": (2, 3),
    "bch_bord_trackrogue3": (0, 4),
    "bch_bord_trackrogue4": (2, 5),
    "bch_bord_trackrogue5": (0, 6),
    "bch_bord_trackrogue6": (2, 7),
    "fst_bord_trackrogue1": (0, 1),
    "fst_bord_trackrogue2": (8, 3),
    "fst_bord_trackrogue3": (0, 9),
    "fst_bord_trackrogue4": (8, 5),
    "fst_bord_trackrogue5": (0, 6),
    "fst_bord_trackrogue6": (8, 7),
    "mtn_bord_trackrogue2": (11,),
    "mtn_bord_trackrogue4": (11,),
    "mtn_bord_trackrogue6": (11,),
    "pln_bord_trackrogue1": (0, 1),
    "pln_bord_trackrogue2": (2, 3),
    "pln_bord_trackrogue3": (0, 9, 6),
    "pln_bord_trackrogue4": (2, 10, 7),
    "wtlnd_bord_trackrogue1": (0, 1),
    "wtlnd_bord_trackrogue2": (2, 3),
    "wtlnd_bord_trackrogue3": (0, 9, 6),
    "wtlnd_bord_trackrogue4": (2, 10, 7),
}

SOURCES = {
    event: {VARIANTS[index][0]: VARIANTS[index][1] for index in indices}
    for event, indices in EVENT_VARIANTS.items()
}


def source(patrol, outcome):
    return SOURCES.get(patrol.patrol_event.patrol_id, {}).get(outcome.text)
