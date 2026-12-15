from collections import Counter
from copy import deepcopy
from itertools import product

MODEL = "wilder-worlds-rare-coats-v1"
LOCI = {
    "MC1R": ("E", "amber", "russet", "copal"),
    "CORIN": ("N", "sunshine", "extreme_sunshine", "copper"),
    "KIT_salmiak": ("N", "salmiak"),
}

ART_TARGETS = {
    "amber": ("kitten", "transition", "mature", "dilute"),
    "russet": ("kitten", "transition", "mature", "dilute"),
    "copal": ("kitten", "transition", "mature", "dilute"),
    "sunshine": ("warm_ground", "reduced_tipping"),
    "extreme_sunshine": ("paler_ground", "further_reduced_tipping"),
    "copper": ("rich_ground", "restricted_dark_tips", "pale_underside"),
    "bimetallic": ("silver_and_sunshine_interaction",),
    "salmiak": ("white_hair_tips", "dark_roots", "ventral_distribution"),
    "karpati": ("reverse_points", "interspersed_white_hairs", "pale_roots"),
}


def validate(record):
    if (
        not isinstance(record, dict)
        or record.get("schema") != 1
        or record.get("model") != MODEL
    ):
        raise ValueError("Unsupported rare-coat record; preserve unchanged")
    loci = record.get("loci")
    if not isinstance(loci, dict):
        raise ValueError("Rare-coat record needs a loci mapping")
    for locus, allowed in LOCI.items():
        pair = loci.get(locus)
        if pair is not None and (
            not isinstance(pair, (list, tuple))
            or len(pair) != 2
            or any(a not in allowed for a in pair)
        ):
            raise ValueError("Invalid rare-coat allele pair: " + locus)

    return record


def expressed(locus, pair):
    if locus not in LOCI:
        raise ValueError("Unknown rare-coat locus")
    if pair is None:
        return None
    validate({"schema": 1, "model": MODEL, "loci": {locus: pair}})
    if locus == "MC1R":
        if "E" in pair:
            return "ordinary_extension"
        return pair[0] if pair[0] == pair[1] else None
    if locus == "CORIN":
        if "N" in pair:
            return "ordinary_corin"
        return pair[0] if pair[0] == pair[1] else None
    if locus == "KIT_salmiak":
        return (
            "salmiak"
            if pair == ["salmiak", "salmiak"] or pair == ("salmiak", "salmiak")
            else "ordinary_salmiak_region"
        )


def forecast(mother, father, locus):

    validate(mother)
    validate(father)
    if locus not in LOCI:
        raise ValueError("Unknown rare-coat locus")
    first, second = mother["loci"].get(locus), father["loci"].get(locus)
    if first is None or second is None:
        return None
    outcomes = Counter(expressed(locus, pair) for pair in product(first, second))
    return {trait: count / 4 for trait, count in outcomes.items()}


def inherit(mother, father, rng):

    validate(mother)
    validate(father)
    child = {
        "schema": 1,
        "model": MODEL,
        "origin": "inherited",
        "loci": {},
        "unresolved": [],
    }
    for locus, order in LOCI.items():
        one, two = mother["loci"].get(locus), father["loci"].get(locus)
        if one is None or two is None:
            child["unresolved"].append(locus)
            continue
        child["loci"][locus] = sorted(
            (rng.choice(one), rng.choice(two)), key=order.index
        )
    return child


def presentation(
    record, *, dilution=None, agouti=None, orange=None, full_white=False, silver=None
):

    validate(record)
    traits = {locus: expressed(locus, record["loci"].get(locus)) for locus in LOCI}
    result = {
        "traits": traits,
        "visible_pigment": None,
        "art_targets": [],
        "unresolved": [],
        "art_ready": False,
    }
    extension = traits["MC1R"]
    if full_white:
        result["visible_pigment"] = "masked_by_full_white"
    elif orange is True:
        result["visible_pigment"] = "orange"
    elif extension in ("amber", "russet", "copal"):
        if orange is None or dilution is None:
            result["unresolved"].append("extension pigment masking/dilution")
        else:
            result["visible_pigment"] = ("light_" if dilution else "") + extension
            result["art_targets"].append(extension)
    corin = traits["CORIN"]
    if corin in ("sunshine", "extreme_sunshine", "copper") and not full_white:
        if agouti is True:
            result["art_targets"].append(corin)
            if silver is True:
                result["unresolved"].append("CORIN/silver interaction")
                if corin in ("sunshine", "extreme_sunshine"):
                    result["art_targets"].append("bimetallic")
        elif agouti is None:
            result["unresolved"].append("CORIN/agouti expression")
    for locus in ("KIT_salmiak",):
        if traits[locus] in ART_TARGETS:
            result["art_targets"].append(traits[locus])
    for locus, trait in traits.items():
        if trait is None:
            result["unresolved"].append(locus)
    return deepcopy(result)
