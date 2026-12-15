from copy import deepcopy
import random

from wilder_worlds_core.services import history_beginning
from .genetics import (
    MODEL,
    TRAITS,
    founder,
    inherit,
    phenotype,
    validate,
    GeneticsError,
)

KEY = "wilder_worlds_genetics"
PAIRS = {"BLACK": "GREY", "CHOCOLATE": "LILAC", "GINGER": "CREAM", "CINNAMON": "FAWN"}


def _gene_history(cat):

    beginning = cat.history.beginning
    if beginning is None:
        return {}
    if not isinstance(beginning, dict):
        raise GeneticsError("Saved family history needs review before inheritance")
    return beginning


def validate_parents(parent_ids, owner):
    if (
        parent_ids[0] is not None
        and parent_ids[1] is not None
        and str(parent_ids[0]) == str(parent_ids[1])
    ):
        raise ValueError("A kitten needs distinct biological parent identities")
    for identifier in parent_ids:
        parent = owner.fetch_cat(identifier) if identifier is not None else None
        history = _gene_history(parent) if parent is not None else {}
        if parent is not None:
            from .pattern_observation import illustrated

            illustrated(parent)
        if KEY in history:
            validate(history[KEY])
            if history[KEY].get("schema") in (2, 3, 4):
                from .coat import domains

                domains(parent, True, constrain_artwork=True)


def observe(cat):
    colours = [cat.pelt.colour]
    if cat.pelt.name in ("Tortie", "Calico"):
        colours.append(cat.pelt.tortie_colour)
    traits = [
        False if c in PAIRS else True if c in PAIRS.values() else None for c in colours
    ]
    dilute = traits[0] if traits and all(t is traits[0] for t in traits) else None
    length = cat.pelt.length
    return {
        "dilute": dilute,
        "long_hair": True if length == "long" else False if length == "short" else None,
    }


def parent_record(cat):

    if cat is None:
        return {"schema": 1, "model": MODEL, "loci": {}, "origin": "unknown-parent"}
    history = _gene_history(cat)
    if KEY in history:
        validate(history[KEY])
        return deepcopy(history[KEY])
    observed = observe(cat)
    record = founder(
        {key: True if value is True else None for key, value in observed.items()},
        random.Random(0),
    )
    record.update(origin="legacy-observation", observed=observed)
    history_beginning(cat)[KEY] = deepcopy(record)
    return record


def apply_traits(cat, record, rng):
    if record.get("schema") in (2, 3, 4):
        return apply_expanded_traits(cat, record, rng)
    traits = phenotype(record)
    unmapped = []
    if traits["dilute"] is not None:
        mapping = PAIRS if traits["dilute"] else {v: k for k, v in PAIRS.items()}
        supported = set(PAIRS) | set(PAIRS.values())
        keys = (
            ["colour", "tortie_colour"]
            if cat.pelt.name in ("Tortie", "Calico")
            else ["colour"]
        )
        if all(getattr(cat.pelt, key) in supported for key in keys):
            for key in keys:
                value = getattr(cat.pelt, key)
                setattr(cat.pelt, key, mapping.get(value, value))
        else:
            unmapped.append("dilution")
    if traits["long_hair"] is not None:
        length = "long" if traits["long_hair"] else "short"
        if cat.pelt.length != length:
            cat.pelt.length = length

            pelt = cat.pelt
            poses = dict(pelt.cat_sprites)
            poses["adolescent"] = rng.choice(
                pelt.adolescent_long_poses
                if length == "long"
                else pelt.adolescent_short_poses
            )
            adult = rng.choice(
                pelt.adult_long_poses if length == "long" else pelt.adult_short_poses
            )
            for age in ("adult", "young adult", "senior adult"):
                poses[age] = adult
            poses["para_adult"] = (
                "para_adult_long0" if length == "long" else "para_adult_short0"
            )
            pelt.cat_sprites = poses
    record["unmapped_traits"] = unmapped
    cat._sprite = None


def newborn(cat, game, owner):

    if cat.moons > 5 or cat.dead or getattr(cat, "example", False):
        return False
    history = _gene_history(cat)
    if KEY in history:
        validate(history[KEY])
        return False
    rng = random.Random(
        "wilder-worlds-coat-v1|" + str(game.clan.name) + "|" + str(cat.ID)
    )
    ids = [cat.parent1, cat.parent2]
    parents = [
        owner.fetch_cat(identifier) if identifier is not None else None
        for identifier in ids
    ]

    for parent in parents:
        if parent is not None and KEY in _gene_history(parent):
            validate(_gene_history(parent)[KEY])
    history = history_beginning(cat)
    if any(
        parent is not None
        and _gene_history(parent).get(KEY, {}).get("schema") in (2, 3, 4)
        for parent in parents
    ):
        return expanded_newborn(cat, parents, ids, history, rng)
    if any(identifier is not None for identifier in ids):
        records = [parent_record(parent) for parent in parents]
        record = inherit(*records, rng)
        record["biological_parents"] = [
            str(value) if value is not None else None for value in ids
        ]
        apply_traits(cat, record, rng)
    else:
        record = founder(observe(cat), rng)
        record["origin"] = "new-founder"
    history[KEY] = deepcopy(record)
    return True


def apply_expanded_traits(cat, record, rng):

    from . import coat

    values = coat.phenotype(record)
    from .pattern_observation import illustrated

    illustrated(cat)  # Reject unsupported provenance before changing appearance.
    # Reuse the tested fur/pose adapter with a display-only legacy record.
    legacy = {
        "schema": 1,
        "model": MODEL,
        "loci": {
            key: record["loci"][key]
            for key in ("dilution", "fur_length")
            if key in record["loci"]
        },
    }
    apply_traits(cat, legacy, rng)
    unmapped = list(legacy.get("unmapped_traits", []))
    pelt = cat.pelt
    colour = values["colour"]
    supported = {"BLACK", "GREY", "CHOCOLATE", "LILAC", "GINGER", "CREAM", "WHITE"}
    try:
        from scripts.cat.pelts import Pelt
    except ImportError:
        Pelt = None
    supported.update(getattr(Pelt, "_ww_inherited_pigments", ()))
    tortie = values["tortie_colours"]
    pattern = None
    pattern_uncertain = False
    if (
        record["schema"] >= 4
        and values["white"] != "white"
        and values["colorpoint"] != "albino"
    ):
        options = coat.pattern_options(values)
        selected = options[0] if len(options) == 1 else rng.choice(options)
        pattern = {"mackerel": "Mackerel", "blotched": "Classic", "ticked": "Ticked"}[
            selected
        ]
        pattern_uncertain = len(options) > 1
    pigment_mapped = False
    if tortie:
        if all(c in supported for c in tortie):
            pigment_mapped = True
            pelt.name = "Tortie"
            pelt.colour, pelt.tortie_colour = tortie
            pelt.tortie_base = (
                (pattern.lower() if pattern else "tabby")
                if values["agouti"]
                else "single"
            )
            pelt.tortie_pattern = pattern.lower() if pattern else "tabby"
            if not getattr(pelt, "tortie_marking", None):
                if Pelt is not None:
                    pelt.tortie_marking = rng.choice(Pelt.tortie_patches)
                else:
                    unmapped.append("tortie_marking")
        else:
            unmapped.append("brown/orange")
    elif colour in supported:
        pigment_mapped = True
        pelt.colour = colour
        if values["orange"] == "orange" or values["agouti"] is True:
            pelt.name = pattern or "Tabby"
        elif values["agouti"] is False:
            pelt.name = "SingleColour"
        elif pattern and pelt.name not in (
            "SingleColour",
            "TwoColour",
            "Tortie",
            "Calico",
        ):
            pelt.name = pattern

        if values["orange"] in ("orange", "nonorange") and pelt.name in (
            "Tortie",
            "Calico",
        ):
            pelt.name = "SingleColour"
        for field in (
            "tortie_base",
            "tortie_pattern",
            "tortie_colour",
            "tortie_marking",
        ):
            setattr(pelt, field, None)
    elif colour is not None:
        unmapped.append("brown")
    if pigment_mapped and "dilution" in unmapped:
        unmapped.remove("dilution")
    albino = values["colorpoint"] == "albino"
    if values["white"] == "white" or albino:
        pelt.colour, pelt.name = "WHITE", "SingleColour"
        pelt.white_patches = pelt.points = None
        for field in (
            "tortie_base",
            "tortie_pattern",
            "tortie_colour",
            "tortie_marking",
        ):
            setattr(pelt, field, None)
        if albino:
            pelt.eye_colour, pelt.eye_colour2, pelt.skin = "BLUE", None, "PINK"
            pelt.tint = None
    elif values["white"] == "none":
        pelt.white_patches = None
    elif values["white"] == "spotting":
        if not getattr(pelt, "white_patches", None):
            if Pelt is not None:
                pelt.white_patches = rng.choice(
                    Pelt.little_white + Pelt.mid_white + Pelt.high_white
                )
            else:
                unmapped.append("white_spotting")

    if (
        tortie
        and pigment_mapped
        and pelt.name == "Tortie"
        and Pelt is not None
        and pelt.white_patches in Pelt.high_white + Pelt.mostly_white + ["FULLWHITE"]
    ):
        pelt.name = "Calico"
    if values["white"] != "white" and not albino and values["colorpoint"] is not None:
        pelt.points = {
            "full": None,
            "point": "SEALPOINT",
            "sepia": "SEPIAPOINT",
            "mink": "MINKPOINT",
        }[values["colorpoint"]]
    if record["schema"] >= 4:
        from .pattern_observation import set_illustrated

        visible = (
            pelt.colour != "WHITE"
            and getattr(pelt, "white_patches", None) != "FULLWHITE"
            and pelt.name
            in (
                "SingleColour",
                "TwoColour",
                "Classic",
                "Mackerel",
                "Ticked",
                "Tortie",
                "Calico",
            )
        )
        uncertain = visible and (pattern_uncertain or values["agouti"] is None)
        set_illustrated(cat, uncertain)
        if uncertain:
            unmapped.append("tabby_pattern_uncertain")
    record["unmapped_traits"] = sorted(set(unmapped))
    cat._sprite = None


def expanded_newborn(cat, parents, ids, history, rng):
    from . import coat

    records = []
    for parent in parents:
        records.append(
            coat.as_expanded(parent)
            if parent is not None
            else {
                "schema": 2,
                "model": coat.MODEL,
                "sex": None,
                "loci": {},
                "origin": "unknown-parent",
            }
        )
    by_sex = {record["sex"]: record for record in records if record["sex"] is not None}
    if "female" in by_sex and "male" in by_sex:
        mother, father = by_sex["female"], by_sex["male"]
    else:
        mother, father = deepcopy(records[0]), deepcopy(records[1])
        mother["loci"].pop("orange", None)
        father["loci"].pop("orange", None)
    record = coat.inherit(mother, father, getattr(cat, "gender", None), rng)
    record["biological_parents"] = [
        str(value) if value is not None else None for value in ids
    ]
    apply_expanded_traits(cat, record, rng)
    history[KEY] = deepcopy(record)
    return True
