from functools import lru_cache
from math import expm1, log1p
from types import MappingProxyType

AGE_RANGES = MappingProxyType(
    {
        "newborn": (0, 0),
        "kitten": (1, 5),
        "adolescent": (6, 11),
        "young adult": (12, 79),
        "adult": (80, 159),
        "senior adult": (160, 239),
        "senior": (240, 480),
    }
)
SENIOR_START = 240
MAX_MOONS = 40 * 12
MAX_WEEKS = MAX_MOONS * 4
FORCED_RETIREMENT_AFTER = 280
POLICY_VERSION = "forty-years-v2"


TIME_COMPRESSION = 3.6


def _compressed_probability(probability):
    return -expm1(TIME_COMPRESSION * log1p(-probability))


def _age(moons):
    if type(moons) is not int or moons < 0:
        raise ValueError("Extended lifespan decisions need a nonnegative integer age.")
    return moons


def age_band(moons):
    moons = _age(moons)
    for name, (lower, upper) in AGE_RANGES.items():
        if lower <= moons <= upper:
            return name

    return "senior"


def at_cap(moons):
    return _age(moons) >= MAX_MOONS


def monthly_old_age_probability(moons):
    moons = _age(moons)
    if moons <= SENIOR_START:
        return 0.0
    if moons <= 280:
        original = 0.01 * (moons - 240) / 40
    elif moons <= 320:
        original = 0.01 + 0.004 * (moons - 280) / 40
    elif moons <= 400:
        original = 0.014 + 0.006 * (moons - 320) / 80
    else:
        original = 0.02 + 0.01 * min(80, moons - 400) / 80
    return _compressed_probability(original)


@lru_cache(maxsize=1)
def _senior_survival():

    values = [1.0]
    for age in range(SENIOR_START + 1, MAX_MOONS):
        values.append(values[-1] * (1 - monthly_old_age_probability(age)))
    return tuple(values)


def generated_age(band, rng):
    band = str(getattr(band, "value", band))
    if band not in AGE_RANGES:
        raise ValueError("Unknown extended age band.")
    lower, upper = AGE_RANGES[band]
    if band == "senior":
        upper = MAX_MOONS - 1
    while True:
        age = rng.randint(lower, upper)
        if type(age) is not int or not lower <= age <= upper:
            raise ValueError("The age-generation adapter returned an invalid age.")
        if band != "senior":
            return age
        draw = rng.random()
        if type(draw) not in (int, float) or not 0 <= draw <= 1:
            raise ValueError("The age-generation adapter returned an invalid draw.")
        if draw <= _senior_survival()[age - SENIOR_START]:
            return age


def retirement_due(
    moons, rank, rng, *, has_apprentices=False, no_retire=False, dead=False
):
    if dead or no_retire or has_apprentices or str(rank) not in ("warrior", "deputy"):
        return False
    moons = _age(moons)
    if moons < SENIOR_START:
        return False
    if moons > FORCED_RETIREMENT_AFTER:
        return True
    draw = rng.random()
    if type(draw) not in (int, float) or not 0 <= draw <= 1:
        raise ValueError("The retirement adapter returned an invalid draw.")
    original_probability = min(1.0, 1 / (100 - 0.35 * moons))
    return draw < _compressed_probability(original_probability)
