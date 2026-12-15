from copy import deepcopy
from itertools import product
import math

MODEL = "wilder-worlds-coat-v1"
LOCI = {"dilution": ("D", "d"), "fur_length": ("L", "l")}
TRAITS = {"dilution": "dilute", "fur_length": "long_hair"}


class GeneticsError(ValueError):
    pass


def validate(record):
    if isinstance(record, dict) and record.get("schema") in (2, 3, 4):
        from .coat import validate as validate_expanded

        return validate_expanded(record)
    if (
        not isinstance(record, dict)
        or type(record.get("schema")) is not int
        or record["schema"] != 1
        or record.get("model") != MODEL
    ):
        raise GeneticsError(
            "Unsupported genetics schema or model; preserve the record unchanged"
        )
    loci = record.get("loci")
    if not isinstance(loci, dict):
        raise GeneticsError("Genetics record needs a loci mapping")
    for name, allowed in LOCI.items():
        pair = loci.get(name)
        if pair is not None and (
            not isinstance(pair, (list, tuple))
            or len(pair) != 2
            or any(allele not in allowed for allele in pair)
        ):
            raise GeneticsError("Invalid allele pair: " + name)
    return record


def founder(observed, rng, *, carrier_probability=0.5):

    if not isinstance(observed, dict) or set(observed) - set(TRAITS.values()):
        raise GeneticsError("Supply only supported observed traits")
    if (
        isinstance(carrier_probability, bool)
        or not isinstance(carrier_probability, (int, float))
        or not math.isfinite(carrier_probability)
        or not 0 <= carrier_probability <= 1
    ):
        raise GeneticsError("Carrier probability must be between zero and one")
    for value in observed.values():
        if value is not None and type(value) is not bool:
            raise GeneticsError("Observed traits must be boolean or unknown")
    loci, unresolved = {}, []
    for name, (dominant, recessive) in LOCI.items():
        visible = observed.get(TRAITS[name])
        if visible is None:
            unresolved.append(name)
        elif visible:
            loci[name] = [recessive, recessive]
        else:
            carrier = carrier_probability == 1 or (
                carrier_probability != 0 and rng.random() < carrier_probability
            )
            loci[name] = [dominant, recessive if carrier else dominant]
    return {
        "schema": 1,
        "model": MODEL,
        "origin": "appearance-compatible-founder",
        "loci": loci,
        "unresolved": unresolved,
        "carrier_probability": carrier_probability,
    }


def phenotype(record):
    validate(record)
    return {
        TRAITS[name]: (
            None
            if record["loci"].get(name) is None
            else all(a == alleles[1] for a in record["loci"][name])
        )
        for name, alleles in LOCI.items()
    }


def inherit(parent1, parent2, rng):

    validate(parent1)
    validate(parent2)
    loci, unresolved = {}, []
    for name in LOCI:
        one, two = parent1["loci"].get(name), parent2["loci"].get(name)
        if one is None or two is None:
            unresolved.append(name)
        else:
            loci[name] = [rng.choice(one), rng.choice(two)]
    return {
        "schema": 1,
        "model": MODEL,
        "origin": "inherited",
        "loci": loci,
        "unresolved": unresolved,
    }


def offspring_distribution(parent1, parent2, locus):

    validate(parent1)
    validate(parent2)
    if locus not in LOCI:
        raise GeneticsError("Unsupported locus")
    one, two = parent1["loci"].get(locus), parent2["loci"].get(locus)
    if one is None or two is None:
        return None
    result = {}
    for pair in product(one, two):
        key = "/".join(sorted(pair, key=LOCI[locus].index))
        result[key] = result.get(key, 0) + 0.25
    return result


def ensure_saved_record(cat, observed, rng, *, carrier_probability=0.5):

    from wilder_worlds_core.services import history_beginning

    history = history_beginning(cat)
    key = "wilder_worlds_genetics"
    if key in history:
        validate(history[key])
        return deepcopy(history[key])
    record = founder(observed, rng, carrier_probability=carrier_probability)
    history[key] = deepcopy(record)
    return deepcopy(record)
