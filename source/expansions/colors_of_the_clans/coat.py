from collections import Counter
from copy import deepcopy
from itertools import combinations_with_replacement, product

MODEL = "wilder-worlds-coat-v2"
ALBINO_MODEL = "wilder-worlds-coat-v3"
PATTERN_MODEL = "wilder-worlds-coat-v4"
MODELS = {2: MODEL, 3: ALBINO_MODEL, 4: PATTERN_MODEL}
LOCI = {
    "dilution": ("D", "d"),
    "fur_length": ("L", "l"),
    "brown": ("B", "b", "bl"),
    "agouti": ("A", "a"),
    "colorpoint": ("C", "cb", "cs", "ca"),
    "white": ("W", "Ws", "w"),
    "orange": ("O", "o", "Y"),
    "tabby": ("TaM", "Tab"),
    "ticked": ("TiA18V", "TiC63Y", "ti"),
}
PATTERN_LOCI = frozenset(("tabby", "ticked"))
LABELS = {
    "dilution": "Dilution",
    "fur_length": "Fur length",
    "brown": "Black/chocolate/cinnamon",
    "agouti": "Agouti",
    "colorpoint": "TYR colour restriction/albinism",
    "white": "KIT white masking/spotting",
    "orange": "Sex-linked orange",
    "tabby": "TAQPEP underlying tabby pattern",
    "ticked": "DKK4 ticked-pattern variants",
}
COLOURS = {
    "BLACK": ("black", False),
    "GREY": ("black", True),
    "CHOCOLATE": ("chocolate", False),
    "LILAC": ("chocolate", True),
    "CINNAMON": ("cinnamon", False),
    "FAWN": ("cinnamon", True),
    "GINGER": ("orange", False),
    "CREAM": ("orange", True),
}
PALETTE = {
    ("black", False): "BLACK",
    ("black", True): "GREY",
    ("chocolate", False): "CHOCOLATE",
    ("chocolate", True): "LILAC",
    ("cinnamon", False): "CINNAMON",
    ("cinnamon", True): "FAWN",
    ("orange", False): "GINGER",
    ("orange", True): "CREAM",
}


def canonical(pair, locus):
    return tuple(sorted(pair, key=LOCI[locus].index))


def loci_for_schema(schema):
    return tuple(key for key in LOCI if schema >= 4 or key not in PATTERN_LOCI)


def pairs(locus, sex=None):
    if locus == "orange":
        if sex == "male":
            return [("O", "Y"), ("o", "Y")]
        if sex == "female":
            return [("O", "O"), ("O", "o"), ("o", "o")]
        return []
    return list(combinations_with_replacement(LOCI[locus], 2))


def validate(record):
    from .genetics import GeneticsError

    if (
        not isinstance(record, dict)
        or type(record.get("schema")) is not int
        or record["schema"] not in MODELS
        or record.get("model") != MODELS[record["schema"]]
    ):
        raise GeneticsError("Unsupported expanded genetics record; preserve unchanged")
    if record.get("sex") not in ("female", "male", None):
        raise GeneticsError("Unsupported biological sex in coat record")
    if not isinstance(record.get("loci"), dict):
        raise GeneticsError("Genetics record needs a loci mapping")
    for locus in LOCI:
        pair = record["loci"].get(locus)
        if record["schema"] < 4 and locus in PATTERN_LOCI and pair is not None:
            raise GeneticsError("Tabby pattern alleles require a version-4 coat record")
        if (
            record["schema"] == 2
            and locus == "colorpoint"
            and isinstance(pair, (list, tuple))
            and "ca" in pair
        ):
            raise GeneticsError("TYR albinism alleles require a version-3 coat record")
        if pair is not None and (
            not isinstance(pair, (list, tuple))
            or len(pair) != 2
            or tuple(pair) not in pairs(locus, record.get("sex"))
        ):
            raise GeneticsError("Invalid expanded allele pair: " + locus)
    return record


def expressed(locus, pair):
    if pair is None:
        return None
    if locus == "dilution":
        return pair == ("d", "d")
    if locus == "fur_length":
        return pair == ("l", "l")
    if locus == "brown":
        return "black" if "B" in pair else "chocolate" if "b" in pair else "cinnamon"
    if locus == "agouti":
        return "A" in pair
    if locus == "colorpoint":
        if "C" in pair:
            return "full"
        if pair == ("ca", "ca"):
            return "albino"
        if "cb" in pair and "cs" in pair:
            return "mink"
        return "sepia" if "cb" in pair else "point"
    if locus == "white":
        return "white" if "W" in pair else "spotting" if "Ws" in pair else "none"
    if locus == "orange":
        return (
            "tortie"
            if "O" in pair and "o" in pair
            else "orange"
            if "O" in pair
            else "nonorange"
        )
    if locus == "tabby":
        return "mackerel" if "TaM" in pair else "blotched"
    if locus == "ticked":
        return pair != ("ti", "ti")
    raise KeyError(locus)


def phenotype(record):
    validate(record)
    result = {
        locus: expressed(
            locus, tuple(record["loci"][locus]) if record["loci"].get(locus) else None
        )
        for locus in LOCI
    }
    masked = result["white"] == "white" or result["colorpoint"] == "albino"
    if masked:
        result["colour"] = "WHITE"
    elif result["orange"] == "orange":
        result["colour"] = PALETTE.get(("orange", result["dilution"]))
    elif result["orange"] == "nonorange":
        result["colour"] = PALETTE.get((result["brown"], result["dilution"]))
    else:
        result["colour"] = None
    result["tortie_colours"] = (
        [
            PALETTE.get((result["brown"], result["dilution"])),
            PALETTE.get(("orange", result["dilution"])),
        ]
        if result["orange"] == "tortie" and not masked
        else None
    )
    result["white_causes"] = [
        name
        for name, present in (
            ("TYR albinism", result["colorpoint"] == "albino"),
            ("KIT dominant white", result["white"] == "white"),
        )
        if present
    ]
    return result


def pattern_options(values):

    if values["ticked"] is True:
        return ("ticked",)
    base = (
        (values["tabby"],) if values["tabby"] is not None else ("mackerel", "blotched")
    )
    return base + (("ticked",) if values["ticked"] is None else ())


def observed(cat, *, constrain_artwork=False):

    pelt = cat.pelt
    colour = str(pelt.colour).removesuffix("_MODERN")
    patch = getattr(pelt, "white_patches", None)
    masked = colour == "WHITE" or patch == "FULLWHITE"
    tortie = pelt.name in ("Tortie", "Calico")
    colours = [COLOURS.get(colour)]
    if tortie:
        colours.append(COLOURS.get(str(pelt.tortie_colour).removesuffix("_MODERN")))
    known = all(value is not None for value in colours)
    dilution = (
        colours[0][1]
        if known and len({c[1] for c in colours}) == 1 and not masked
        else None
    )
    brown = (
        next((c[0] for c in colours if c and c[0] != "orange"), None)
        if not masked
        else None
    )
    orange = (
        ("tortie" if tortie else "orange" if colours[0][0] == "orange" else "nonorange")
        if known and not masked
        else None
    )
    if tortie and (not known or {c[0] == "orange" for c in colours} != {True, False}):
        orange = None
    pattern = getattr(pelt, "tortie_base", None) if tortie else pelt.name
    agouti = (
        False
        if pattern in ("SingleColour", "TwoColour", "single", "singlecolour")
        else True
        if pattern
        in (
            "Tabby",
            "Classic",
            "Mackerel",
            "Ticked",
            "tabby",
            "classic",
            "mackerel",
            "ticked",
        )
        else None
    )
    if masked or orange == "orange":
        agouti = None

    points = getattr(pelt, "points", None)
    colorpoint = (
        {
            None: "full",
            "SEALPOINT": "point",
            "COLOURPOINT": "point",
            "SEPIAPOINT": "sepia",
            "MINKPOINT": "mink",
        }.get(points)
        if not masked
        else None
    )
    white = None if masked else "spotting" if patch else "none"

    patterns = (
        [getattr(pelt, "tortie_base", None), getattr(pelt, "tortie_pattern", None)]
        if tortie
        else [pelt.name]
    )
    patterns = [str(value).lower().removeprefix("colours_") for value in patterns]
    known = [
        value
        for value in patterns
        if value in ("tabby", "mackerel", "classic", "ticked")
    ]
    kinds = {
        "mackerel"
        if value in ("tabby", "mackerel")
        else "blotched"
        if value == "classic"
        else "ticked"
        for value in known
    }
    visible_pattern = next(iter(kinds)) if len(kinds) == 1 and not masked else None
    tabby = visible_pattern if visible_pattern in ("mackerel", "blotched") else None
    ticked = visible_pattern == "ticked" if visible_pattern is not None else None
    from .pattern_observation import illustrated

    if illustrated(cat) and not constrain_artwork:
        agouti = tabby = ticked = None
    return {
        "dilution": dilution,
        "fur_length": True
        if pelt.length == "long"
        else False
        if pelt.length == "short"
        else None,
        "brown": brown,
        "orange": orange,
        "agouti": agouti,
        "colorpoint": colorpoint,
        "white": white,
        "tabby": tabby,
        "ticked": ticked,
    }


def domains(cat, reveal=False, *, allow_albino=False, constrain_artwork=False):

    from .births import KEY
    from .genetics import GeneticsError, validate as validate_any

    sex = getattr(cat, "gender", None)
    evidence = observed(cat, constrain_artwork=constrain_artwork)
    record = (
        (getattr(cat.history, "beginning", None) or {}).get(KEY) if reveal else None
    )
    if record is not None:
        validate_any(record)
    known_albino = bool(
        record
        and record.get("schema") in (3, 4)
        and "ca" in (record["loci"].get("colorpoint") or ())
    )
    allow_albino = allow_albino or known_albino
    result = {
        locus: [
            p
            for p in pairs(locus, sex)
            if (locus != "colorpoint" or allow_albino or "ca" not in p)
            and (evidence[locus] is None or expressed(locus, p) == evidence[locus])
        ]
        for locus in LOCI
    }

    eyes = (
        getattr(cat.pelt, "eye_colour", None),
        getattr(cat.pelt, "eye_colour2", None),
    )
    compatible_eyes = all(
        value is None or value in ("BLUE", "PALEBLUE", "COBALT") for value in eyes
    )
    compatible_skin = getattr(cat.pelt, "skin", None) in (None, "PINK")
    if not compatible_eyes or not compatible_skin:
        result["colorpoint"] = [
            p for p in result["colorpoint"] if expressed("colorpoint", p) != "albino"
        ]
    masked = (
        str(cat.pelt.colour).removesuffix("_MODERN") == "WHITE"
        or getattr(cat.pelt, "white_patches", None) == "FULLWHITE"
    )
    if not masked:
        result["white"] = [p for p in result["white"] if "W" not in p]
    elif not allow_albino:
        result["white"] = [p for p in result["white"] if "W" in p or "Ws" in p]
    if not reveal:
        return result
    if record is None:
        return result
    validate_any(record)
    if record.get("schema") in MODELS and record.get("sex") != sex:
        raise GeneticsError(
            "Saved genetic sex differs from biological sex; migration required"
        )
    for locus in LOCI:
        pair = record["loci"].get(locus)
        if pair is not None:
            pair = canonical(pair, locus)
            result[locus] = [p for p in result[locus] if p == pair]
            if not result[locus]:
                raise GeneticsError("Saved genes contradict visible traits: " + locus)
    return result


def transmissions(one, two, locus, child_sex=None):

    if locus == "orange":
        if child_sex not in ("female", "male") or "Y" in one or two.count("Y") != 1:
            return {}
        paternal = ("Y",) if child_sex == "male" else tuple(a for a in two if a != "Y")
        outcomes = [canonical(p, locus) for p in product(one, paternal)]
    else:
        outcomes = [canonical(p, locus) for p in product(one, two)]
    return {p: count / len(outcomes) for p, count in Counter(outcomes).items()}


def distribution(mother, father, locus, sex=None):
    validate(mother)
    validate(father)
    one, two = mother["loci"].get(locus), father["loci"].get(locus)
    return (
        None
        if one is None or two is None
        else transmissions(tuple(one), tuple(two), locus, sex)
    )


def inherit(mother, father, sex, rng):
    validate(mother)
    validate(father)
    if sex not in ("female", "male"):
        from .genetics import GeneticsError

        raise GeneticsError("Expanded inheritance requires supported biological sex")
    schema = max(mother["schema"], father["schema"])
    result = {
        "schema": schema,
        "model": MODELS[schema],
        "sex": sex,
        "origin": "inherited",
        "loci": {},
        "unresolved": [],
    }
    for locus in loci_for_schema(schema):
        probabilities = distribution(mother, father, locus, sex)
        if not probabilities:
            result["unresolved"].append(locus)
            continue

        draw, cumulative = rng.random(), 0
        for pair, chance in probabilities.items():
            cumulative += chance
            if draw < cumulative:
                result["loci"][locus] = list(pair)
                break
    return result


def forecast(mother, father, reveal=False):

    from .genetics import GeneticsError

    if (
        str(mother.ID) == str(father.ID)
        or getattr(mother, "gender", None) != "female"
        or getattr(father, "gender", None) != "male"
    ):
        raise GeneticsError("Select distinct female and male biological parents")
    dm, df = (
        domains(mother, reveal, allow_albino=not reveal),
        domains(father, reveal, allow_albino=not reveal),
    )
    result = {}
    for locus in LOCI:
        sexes = ("female", "male") if locus == "orange" else (None,)
        for sex in sexes:
            outcomes = []
            for one, two in product(dm[locus], df[locus]):
                values = Counter()
                for pair, chance in transmissions(one, two, locus, sex).items():
                    values[expressed(locus, pair)] += chance
                outcomes.append(values)
            categories = sorted({key for row in outcomes for key in row}, key=str)
            result[locus + (":" + sex if sex else "")] = {
                key: (
                    min(row.get(key, 0) for row in outcomes),
                    max(row.get(key, 0) for row in outcomes),
                )
                for key in categories
            }
    return result


def as_expanded(cat):

    from .births import KEY

    saved = (getattr(cat.history, "beginning", None) or {}).get(KEY)
    if saved and saved.get("schema") in MODELS:
        validate(saved)
        return deepcopy(saved)
    choices = domains(cat, True)
    return {
        "schema": 2,
        "model": MODEL,
        "sex": getattr(cat, "gender", None),
        "origin": "legacy-unresolved",
        "loci": {
            key: list(choices[key][0])
            for key in loci_for_schema(2)
            if len(choices[key]) == 1
        },
        "unresolved": [key for key in loci_for_schema(2) if len(choices[key]) != 1],
    }
