from dataclasses import dataclass
from .clock import integer

SOURCES = {
    "respiratory": "https://www.vet.cornell.edu/departments-centers-and-institutes/cornell-feline-health-center/health-information/respiratory-infections",
    "fracture": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11107983/",
    "wound": "https://vcahospitals.com/know-your-pet/wounds-fight-wound-infections-in-cats",
    "muscle": "https://vcahospitals.com/bay-hill-cat/know-your-pet/muscle-tears-in-cats",
    "pregnancy": "https://vcahospitals.com/hanson/know-your-pet/feeding-the-pregnant-cat",
    "emergency": "https://www.merckvetmanual.com/special-pet-topics/emergencies/what-to-do-in-a-dog-or-cat-emergency",
    "fleas": "https://www.vet.cornell.edu/departments-centers-and-institutes/cornell-feline-health-center/health-information/feline-health-topics/fleas",
}
SEVERITIES = ("minor", "major", "severe")


@dataclass(frozen=True)
class Profile:
    cared: tuple
    unsupported: tuple
    basis: str
    mode: str = "recovery"
    urgent: bool = False

    def weeks(self, severity, *, supported):
        if severity not in SEVERITIES or type(supported) is not bool:
            raise ValueError("Unknown severity or care state")
        return (self.cared if supported else self.unsupported)[
            SEVERITIES.index(severity)
        ]


def profile(cared, unsupported, basis="design_estimate", mode="recovery", urgent=False):
    if (
        basis not in {*SOURCES, "design_estimate"}
        or mode not in ("recovery", "resource", "progression", "exposure", "gestation")
        or type(urgent) is not bool
    ):
        raise ValueError("Invalid condition timing basis or mode")
    result = Profile(tuple(cared), tuple(unsupported), basis, mode, urgent)
    for ranges in (result.cared, result.unsupported):
        if len(ranges) != 3:
            raise ValueError("Every condition needs all three severity dispositions")
        previous = (0, 0)
        for bounds in ranges:
            if bounds is None:
                continue
            if not isinstance(bounds, tuple) or len(bounds) != 2:
                raise ValueError("Invalid week bounds")
            low, high = bounds
            integer(low, "minimum recovery", 1)
            integer(high, "maximum recovery", 1)
            if low > high or low < previous[0] or high < previous[1]:
                raise ValueError("Recovery bounds do not follow severity")
            previous = (low, high)
    for cared_range, unsupported_range in zip(result.cared, result.unsupported):
        if (
            cared_range is not None
            and unsupported_range is not None
            and any(a > b for a, b in zip(cared_range, unsupported_range))
        ):
            raise ValueError(
                "Appropriate care cannot prolong the proposed healing range"
            )
    return result


SUPERFICIAL = profile(((1, 1), (1, 2), (2, 3)), ((1, 2), (2, 3), (3, 5)))
SOFT_TISSUE = profile(((1, 2), (2, 4), (4, 6)), ((2, 3), (3, 6), (6, 10)), "muscle")
BITE = profile(((1, 1), (1, 2), (2, 4)), ((1, 2), (2, 4), (4, 8)), "wound")
FRACTURE = profile(((4, 6), (6, 8), (8, 12)), ((6, 8), (8, 12), (12, 20)), "fracture")
RESPIRATORY = profile(
    ((1, 2), (2, 3), (3, 6)), ((2, 3), (3, 5), (5, 10)), "respiratory"
)
MILD_RESPIRATORY = profile(
    ((1, 1), (2, 3), (3, 6)), ((2, 3), (3, 5), (5, 10)), "respiratory"
)
EPISODE = profile(
    ((1, 1), (1, 2), (2, 4)), ((1, 2), (2, 4), (4, 8)), "emergency", urgent=True
)
EMOTIONAL = profile(((1, 2), (2, 6), (6, 12)), ((2, 4), (4, 12), (12, 24)))
NO_TIMED_CURE = profile((None, None, None), (None, None, None), mode="resource")

ILLNESSES = {
    "seizure": EPISODE,
    "breathless fit": EPISODE,
    "diarrhea": profile(((1, 1), (1, 2), (2, 4)), ((1, 2), (2, 3), (3, 6))),
    "fleas": profile(
        ((2, 4), (4, 6), (6, 8)), ((6, 10), (8, 12), (12, 16)), "fleas", mode="exposure"
    ),
    "greencough": RESPIRATORY,
    "kittencough": profile(
        ((1, 2), (2, 4), (3, 6)), ((2, 4), (4, 6), (6, 10)), "respiratory"
    ),
    "an infected wound": BITE,
    "carrionplace disease": profile(
        ((1, 2), (2, 4), (4, 8)), ((2, 4), (4, 8), (8, 12))
    ),
    "redcough": profile((None, None, None), (None, None, None), mode="progression"),
    "running nose": MILD_RESPIRATORY,
    "whitecough": MILD_RESPIRATORY,
    "yellowcough": profile(
        ((1, 2), (2, 4), (4, 6)), ((2, 4), (4, 6), (6, 10)), "respiratory"
    ),
    "a festering wound": profile(
        ((1, 2), (2, 3), (3, 6)), ((2, 4), (4, 6), (6, 10)), "wound"
    ),
    "heat stroke": EPISODE,
    "heat exhaustion": profile(
        ((1, 1), (1, 2), (2, 3)), ((1, 2), (2, 3), (3, 6)), "emergency", urgent=True
    ),
    "stomachache": profile(((1, 1), (1, 2), (2, 3)), ((1, 1), (1, 3), (3, 4))),
    "constant nightmares": EMOTIONAL,
    "grief stricken": profile(((2, 4), (4, 8), (8, 16)), ((4, 8), (8, 16), (16, 32))),
    "malnourished": NO_TIMED_CURE,
    "starving": NO_TIMED_CURE,
    "heartbroken": profile(((2, 4), (4, 12), (8, 20)), ((4, 8), (8, 20), (16, 36))),
    "tick fever": profile(((1, 2), (2, 4), (4, 8)), ((2, 4), (4, 8), (8, 12))),
}
INJURIES = {
    "claw-wound": profile(((1, 2), (2, 3), (3, 6)), ((2, 3), (3, 5), (5, 10)), "wound"),
    "bite-wound": BITE,
    "cat bite": BITE,
    "beak bite": BITE,
    "rat bite": BITE,
    "snake bite": EPISODE,
    "envenomated": profile(((1, 1), (1, 3), (2, 5)), ((1, 2), (2, 5), (4, 9)), urgent=True),
    "concussion": profile(((1, 2), (2, 4), (4, 8)), ((2, 3), (3, 6), (6, 12)), urgent=True),
    "tick bites": SUPERFICIAL,
    "blood loss": profile(
        ((1, 1), (1, 3), (3, 6)), ((1, 2), (2, 4), (4, 8)), "emergency", urgent=True
    ),
    "broken jaw": FRACTURE,
    "broken bone": FRACTURE,
    "mangled leg": profile(
        ((3, 6), (6, 10), (10, 16)), ((6, 10), (10, 16), (16, 24)), "fracture"
    ),
    "dislocated joint": profile(
        ((2, 3), (3, 6), (6, 10)), ((3, 6), (6, 10), (10, 16)), "muscle"
    ),
    "joint pain": SOFT_TISSUE,
    "sprain": SOFT_TISSUE,
    "mangled tail": profile(((2, 4), (4, 6), (6, 10)), ((3, 6), (6, 10), (10, 16))),
    "bruises": SUPERFICIAL,
    "cracked pads": SUPERFICIAL,
    "sore": SUPERFICIAL,
    "amputated leg": profile(((2, 3), (3, 5), (5, 8)), ((3, 5), (5, 8), (8, 12))),
    "amputated tail": profile(((1, 2), (2, 4), (4, 6)), ((2, 3), (3, 6), (6, 9))),
    "phantom pain": profile(((1, 2), (2, 4), (4, 8)), ((2, 4), (4, 8), (8, 16))),
    "scrapes": SUPERFICIAL,
    "small cut": SUPERFICIAL,
    "torn pelt": SOFT_TISSUE,
    "torn ear": SUPERFICIAL,
    "frostbite": profile(((1, 2), (2, 4), (4, 8)), ((2, 3), (3, 6), (6, 12))),
    "recovering from birth": profile(
        ((1, 1), (1, 2), (2, 4)), ((1, 2), (2, 3), (3, 6))
    ),
    "water in their lungs": profile(
        ((1, 1), (1, 3), (3, 6)), ((1, 2), (2, 4), (4, 8)), "emergency", urgent=True
    ),
    "burn": profile(((1, 2), (2, 4), (4, 8)), ((2, 3), (3, 6), (6, 12))),
    "severe burn": profile(((2, 4), (4, 8), (8, 16)), ((4, 6), (6, 12), (12, 24))),
    "shock": EPISODE,
    "lingering shock": EMOTIONAL,
    "shivering": profile(
        ((1, 1), (1, 1), (1, 2)), ((1, 1), (1, 2), (2, 3)), "emergency", urgent=True
    ),
    "dehydrated": EPISODE,
    "head damage": profile(
        ((1, 2), (2, 6), (6, 12)), ((2, 4), (4, 10), (10, 20)), "emergency", urgent=True
    ),
    "damaged eyes": profile(((1, 2), (2, 4), (4, 8)), ((2, 3), (3, 6), (6, 12))),
    "quilled by a porcupine": profile(
        ((1, 1), (1, 2), (2, 4)), ((1, 2), (2, 4), (4, 8)), "wound"
    ),
    "broken back": profile(
        ((6, 8), (8, 12), (12, 24)), ((8, 12), (12, 20), (20, 32)), "fracture"
    ),
    "poisoned": EPISODE,
    "bee sting": EPISODE,
    "headache": profile(((1, 1), (1, 1), (1, 2)), ((1, 1), (1, 2), (2, 3))),
    "severe headache": profile(((1, 1), (1, 2), (2, 3)), ((1, 2), (2, 3), (3, 4))),
    "sore throat": profile(
        ((1, 1), (1, 2), (2, 3)), ((1, 2), (2, 3), (3, 5)), "respiratory"
    ),
    "pregnant": profile(
        ((9, 9), (9, 9), (9, 9)),
        ((9, 9), (9, 9), (9, 9)),
        "pregnancy",
        mode="gestation",
    ),
    "guilt": EMOTIONAL,
}


def validate_catalog(illnesses, injuries, permanent):

    for actual, known, label in (
        (illnesses, ILLNESSES, "illness"),
        (injuries, INJURIES, "injury"),
    ):
        keys = {k for k, v in actual.items() if isinstance(v, dict)}
        if keys != set(known):
            raise ValueError(
                "Unreviewed " + label + " catalog: " + str(sorted(keys ^ set(known)))
            )
        for name in keys:
            if actual[name]["severity"] not in SEVERITIES:
                raise ValueError("Unknown native severity: " + name)

    if any(
        not isinstance(v, dict) or v.get("severity") not in SEVERITIES
        for v in permanent.values()
    ):
        raise ValueError("Permanent condition catalog needs review")
    return dict(
        illnesses=len(ILLNESSES), injuries=len(INJURIES), permanent=len(permanent)
    )
