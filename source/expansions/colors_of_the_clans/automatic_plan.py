from copy import deepcopy
from itertools import product
from . import coat, migration
from .births import KEY, _gene_history
from .genetics import GeneticsError, validate

META = "ww_automatic_genetics"
REASONS = {
    "appearance": "This coat trait is outside the current model; its alleles remain unknown.",
    "family": "The recorded coats and biological parentage have no compatible assignment in this model.",
    "parentage": "This model cannot resolve sex-linked inheritance from the recorded biological parents.",
    "ancestry": "The recorded biological ancestry cannot establish these alleles.",
    "record": "An existing gene record cannot be combined with this model; it has been preserved.",
    "limit": "This family could not be resolved within the bounded inheritance search.",
}


def needs(cat):
    record = _gene_history(cat).get(KEY)
    if record is None:
        return True
    try:
        validate(record)
    except GeneticsError:
        return False
    if record.get("schema") in (2, 3, 4) and record.get("sex") != getattr(
        cat, "gender", None
    ):
        return False
    return record["schema"] < 4


def unsupported(cat, locus):
    if locus == "fur_length":
        return cat.pelt.length not in ("short", "long")
    masked = (
        str(cat.pelt.colour).removesuffix("_MODERN") == "WHITE"
        or getattr(cat.pelt, "white_patches", None) == "FULLWHITE"
    )
    if masked:
        return False
    if locus in ("agouti", "tabby", "ticked"):
        patterns = (
            [cat.pelt.tortie_base, cat.pelt.tortie_pattern]
            if cat.pelt.name in ("Tortie", "Calico")
            else [cat.pelt.name]
        )
        supported = {
            "singlecolour",
            "twocolour",
            "single",
            "tabby",
            "classic",
            "mackerel",
            "ticked",
        }
        return any(
            str(value).lower().removeprefix("colours_") not in supported
            for value in patterns
        )
    colours = [cat.pelt.colour]
    if cat.pelt.name in ("Tortie", "Calico"):
        colours.append(cat.pelt.tortie_colour)
    known = [coat.COLOURS.get(str(value).removesuffix("_MODERN")) for value in colours]
    if locus in ("brown", "dilution", "orange") and any(
        value is None for value in known
    ):
        return True
    if (
        locus == "orange"
        and len(known) == 2
        and {value[0] == "orange" for value in known} != {True, False}
    ):
        return True
    return False


def base(cat, seed, record=None):
    old = _gene_history(cat).get(KEY) or {}
    result = deepcopy(record if record is not None else old)
    sex = getattr(cat, "gender", None)
    result.update(
        schema=4,
        model=coat.PATTERN_MODEL,
        sex=sex if sex in ("female", "male") else None,
        origin=old.get("origin", "automatic-family-initialization"),
        loci=deepcopy(result.get("loci", {})),
    )
    for locus in coat.LOCI:
        pair = result["loci"].get(locus)
        if pair is None:
            result["loci"].pop(locus, None)
        else:
            result["loci"][locus] = list(coat.canonical(pair, locus))
    result["biological_parents"] = [
        str(i) if i is not None else None for i in (cat.parent1, cat.parent2)
    ]
    result[META] = dict(schema=1, seed=seed, reasons={})
    if not old:
        result.pop("migration", None)
    return result


def finish(cat, record):
    old = _gene_history(cat).get(KEY) or {}
    known = old.get("loci", {})
    for locus in coat.LOCI:
        if known.get(locus) is None and unsupported(cat, locus):
            record["loci"].pop(locus, None)
            record[META]["reasons"][locus] = "appearance"
    record["unresolved"] = [locus for locus in coat.LOCI if locus not in record["loci"]]
    record[META]["reasons"] = {
        key: value
        for key, value in record[META]["reasons"].items()
        if key in record["unresolved"]
    }
    coat.validate(record)
    return record


def partial(mapping, group, wanted, seed, max_nodes):
    records = {key: base(mapping[key], seed) for key in wanted}

    def unknown(loci, code):
        for record in records.values():
            for locus in loci:
                if locus not in record["loci"]:
                    record[META]["reasons"][locus] = code

    try:
        links = migration.relationships(mapping, group, allow_unmodeled_sex=True)
    except GeneticsError:
        unknown(coat.LOCI, "ancestry")
        return records
    try:
        for key in group:
            if (old := _gene_history(mapping[key]).get(KEY)) is not None:
                validate(old)
        known_ca = any(
            "ca"
            in (
                _gene_history(mapping[key])
                .get(KEY, {})
                .get("loci", {})
                .get("colorpoint")
                or ()
            )
            for key in group
        )
        domains = {
            key: coat.domains(
                mapping[key], True, allow_albino=known_ca, constrain_artwork=True
            )
            for key in group
        }
    except GeneticsError:
        unknown(coat.LOCI, "record")
        return records
    for locus in coat.LOCI:
        if known_ca and locus in ("white", "colorpoint"):
            continue
        available = {
            key: values[locus] for key, values in domains.items() if values[locus]
        }
        excluded = set()
        for key in group:
            old = _gene_history(mapping[key]).get(KEY) or {}
            if old.get("loci", {}).get(locus) is None and unsupported(
                mapping[key], locus
            ):
                excluded.add(key)
        if locus == "orange":
            for child, p1, p2, mother, father in links:
                if p2 is not None and (mother is None or father is None):
                    excluded.add(child)
                    if child in records:
                        records[child][META]["reasons"][locus] = "parentage"
        for key in excluded:
            available.pop(key, None)
        constraints = []
        for child, p1, p2, mother, father in links:
            if locus == "orange":
                if p2 is not None:
                    if mother is None or father is None:
                        continue
                    variables = (child, mother, father)
                    if not all(key in available for key in variables):
                        continue
                    allowed = [
                        row
                        for row in product(*(available[key] for key in variables))
                        if row[0]
                        in coat.transmissions(
                            row[1], row[2], locus, mapping[child].gender
                        )
                    ]
                else:
                    parent = mother or father
                    if parent is None or father and mapping[child].gender == "male":
                        continue
                    variables = (child, parent)
                    if not all(key in available for key in variables):
                        continue
                    allowed = [
                        row
                        for row in product(*(available[key] for key in variables))
                        if any(a in row[0] for a in row[1] if a != "Y")
                    ]
            else:
                variables = (child, p1, p2) if p2 else (child, p1)
                if not all(key in available for key in variables):
                    continue
                allowed = [
                    row
                    for row in product(*(available[key] for key in variables))
                    if (
                        row[0] in coat.transmissions(row[1], row[2], locus)
                        if p2
                        else bool(set(row[0]) & set(row[1]))
                    )
                ]
            constraints.append((variables, allowed))
        try:
            assignment, _ = migration.solve(
                available, constraints, max_nodes, seed + "|" + locus
            )
        except GeneticsError as error:
            unknown((locus,), "limit" if "limit" in str(error) else "family")
            continue
        for key, record in records.items():
            if key in assignment:
                record["loci"][locus] = list(assignment[key])
            else:
                record[META]["reasons"].setdefault(locus, "appearance")
    if known_ca:
        try:
            assignment, _ = migration.solve_white_causes(
                domains, mapping, group, links, max_nodes, seed
            )
        except GeneticsError:
            unknown(("white", "colorpoint"), "family")
        else:
            for (key, locus), pair in assignment.items():
                if key in records:
                    records[key]["loci"][locus] = list(pair)
    return records


def plan(cats, seed, *, max_nodes=2000):
    cats = list(cats)
    mapping = {str(cat.ID): cat for cat in cats}
    if len(mapping) != len(cats):
        raise GeneticsError("Duplicate cat identities")
    output = {}
    for group in migration.components(mapping):
        wanted = [key for key in group if needs(mapping[key])]
        if not wanted:
            continue
        proposed = migration.plan(
            [mapping[key] for key in group], seed=seed, max_nodes=max_nodes
        )
        if proposed["records"]:
            records = {
                key: base(mapping[key], seed, proposed["records"][key])
                for key in wanted
            }
        else:
            records = partial(mapping, group, wanted, seed, max_nodes)
        output.update(
            {key: finish(mapping[key], record) for key, record in records.items()}
        )
    return output
