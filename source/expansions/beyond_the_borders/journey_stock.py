from copy import deepcopy
from dataclasses import dataclass
from math import isfinite

PREY = tuple("expires_in_" + str(age) for age in range(1, 5))


def amount(value, *, whole=False):
    if (
        type(value) not in ((int,) if whole else (int, float))
        or not isfinite(value)
        or value < 0
    ):
        raise ValueError("Journey stock amount needs review")
    return value


def review(prey, herbs):
    if not isinstance(prey, dict) or set(prey) != set(PREY):
        raise ValueError("Journey prey ages need review")
    for value in prey.values():
        amount(value)
    if (
        not isinstance(herbs, dict)
        or set(herbs) != {"storage", "collected"}
        or any(not isinstance(value, dict) for value in herbs.values())
    ):
        raise ValueError("Journey herb stores need review")
    for name, ages in herbs["storage"].items():
        if not isinstance(name, str) or not name or not isinstance(ages, list):
            raise ValueError("Journey herb ages need review")
        for value in ages:
            amount(value, whole=True)
    for name, value in herbs["collected"].items():
        if not isinstance(name, str) or not name:
            raise ValueError("Journey herb identity needs review")
        amount(value, whole=True)


def empty():
    return {name: 0 for name in PREY}, dict(storage={}, collected={})


@dataclass(frozen=True)
class Transfer:
    source_prey: dict
    source_herbs: dict
    destination_prey: dict
    destination_herbs: dict
    moved_prey: dict
    moved_herbs: dict


def move(
    source_prey, source_herbs, destination_prey, destination_herbs, *, prey, herbs
):

    review(source_prey, source_herbs)
    review(destination_prey, destination_herbs)
    if source_prey is destination_prey or source_herbs is destination_herbs:
        raise ValueError("Journey transfer needs two distinct stores")
    amount(prey)
    if not isinstance(herbs, dict):
        raise ValueError("Journey herb request needs review")
    for name, value in herbs.items():
        if not isinstance(name, str) or not name:
            raise ValueError("Journey herb request identity needs review")
        amount(value, whole=True)
    sp, sh, dp, dh = deepcopy(
        (source_prey, source_herbs, destination_prey, destination_herbs)
    )
    mp, mh = empty()
    remaining = prey
    for age in PREY:
        taken = min(remaining, sp[age])
        sp[age] -= taken
        dp[age] += taken
        mp[age] = taken
        remaining -= taken
    for name, requested in herbs.items():
        ages = sh["storage"].get(name, [])
        target = dh["storage"].setdefault(name, [0] * len(ages))
        if len(target) < len(ages):
            target.extend([0] * (len(ages) - len(target)))
        moved = [0] * len(ages)
        remaining = requested
        for index in reversed(range(len(ages))):
            taken = min(remaining, ages[index])
            ages[index] -= taken
            target[index] += taken
            moved[index] = taken
            remaining -= taken
        taken = min(remaining, sh["collected"].get(name, 0))
        if taken:
            sh["collected"][name] -= taken
            dh["collected"][name] = dh["collected"].get(name, 0) + taken

        if any(moved):
            mh["storage"][name] = moved
        if taken:
            mh["collected"][name] = taken
        if name not in destination_herbs["storage"] and not any(target):
            dh["storage"].pop(name)
    review(sp, sh)
    review(dp, dh)
    review(mp, mh)
    return Transfer(sp, sh, dp, dh, mp, mh)


def return_all(source_prey, source_herbs, home_prey, home_herbs):

    review(source_prey, source_herbs)
    names = source_herbs["storage"].keys() | source_herbs["collected"].keys()
    return move(
        source_prey,
        source_herbs,
        home_prey,
        home_herbs,
        prey=sum(source_prey.values()),
        herbs={
            name: sum(source_herbs["storage"].get(name, []))
            + source_herbs["collected"].get(name, 0)
            for name in names
        },
    )
