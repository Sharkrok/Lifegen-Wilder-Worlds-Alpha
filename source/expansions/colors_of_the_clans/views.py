from itertools import product
from .genetics import LOCI, TRAITS, GeneticsError, validate
from .births import KEY, observe, PAIRS

SETTING = "show_hidden_genes"
LABELS = {
    "dilution": ("Dilution", "dilute coat"),
    "fur_length": ("Fur length", "long fur"),
}


def name_lines(name, width, measure, max_lines=2):

    remaining = str(name)
    lines = []
    while remaining and len(lines) < max_lines:
        if measure(remaining) <= width:
            lines.append(remaining)
            remaining = ""
            break
        end = len(remaining)
        while end > 1 and measure(remaining[:end]) > width:
            end -= 1
        if len(lines) == max_lines - 1:
            while end > 1 and measure(remaining[:end] + "…") > width:
                end -= 1
            lines.append(remaining[:end].rstrip() + "…")
            break
        split = remaining.rfind(" ", 0, end + 1)
        if split > 0:
            end = split
        lines.append(remaining[:end].strip())
        remaining = remaining[end:].strip()
    return lines or [""]


def matches_filters(
    cat,
    other,
    clan="All Clans",
    age="All adults",
    single=False,
    unrelated=False,
    home=None,
):
    age = age.replace("-", "–")
    if single and getattr(cat, "mate", []):
        return False
    if clan == "Home Clan" and str(cat.status.group_ID) != str(home):
        return False
    if clan == "Other Clans" and str(cat.status.group_ID) == str(home):
        return False
    moons = cat.moons
    if age == "12–47 moons" and not 12 <= moons <= 47:
        return False
    if age == "48–119 moons" and not 48 <= moons <= 119:
        return False
    if age == "120+ moons" and moons < 120:
        return False
    if (
        unrelated
        and other
        and (
            cat.ID == other.ID
            or cat.is_related(other, False)
            or other.is_related(cat, False)
        )
    ):
        return False
    return True


def eligible(cat, sex):
    return (
        getattr(cat, "gender", None) == sex
        and getattr(cat, "moons", 0) >= 12
        and not getattr(cat, "dead", False)
        and not getattr(cat, "faded", False)
        and not getattr(cat, "example", False)
    )


def sort_candidates(cats, order="Name"):
    name = lambda c: (str(c.name).casefold(), str(c.ID))
    ranks = [
        "leader",
        "deputy",
        "medicine cat",
        "medicine cat apprentice",
        "mediator",
        "mediator apprentice",
        "warrior",
        "apprentice",
        "queen",
        "elder",
    ]
    if order == "Age: youngest":
        return sorted(cats, key=lambda c: (c.moons, *name(c)))
    if order == "Age: oldest":
        return sorted(cats, key=lambda c: (-c.moons, *name(c)))
    if order == "Rank":
        return sorted(
            cats,
            key=lambda c: (
                ranks.index(str(c.status.rank))
                if str(c.status.rank) in ranks
                else len(ranks),
                *name(c),
            ),
        )
    return sorted(cats, key=name)


def saved_record(cat):
    beginning = getattr(cat.history, "beginning", None) or {}
    record = beginning.get(KEY)
    if record is not None:
        validate(record)
    return record


def visible_traits(cat):
    pelt = cat.pelt
    try:
        from i18n import t
    except ImportError:
        appearance = [f"pelt: {pelt.name.lower()}", f"fur length: {pelt.length}"]
    else:
        appearance = [
            t("screens.profile.pelt_label", pelt=t(f"cat.pelts.{pelt.name}").lower()),
            t("screens.profile.fur_label", length=t(f"cat.pelts.fur_{pelt.length}")),
        ]
    if getattr(pelt, "white_patches", None) != "FULLWHITE":
        colour = str(pelt.colour).lower().replace("_", " ")
        appearance.insert(1, f"Base colour: {colour}")
    return [str(cat.name), "", "Visible traits", *appearance]


def profile_text(cat, reveal=False):
    lines = visible_traits(cat)
    if not reveal:
        return "\n".join(
            lines
            + [
                "",
                "Hidden genes are off. Enable Show hidden genes to see saved alleles and carrier traits.",
            ]
        )
    try:
        record = saved_record(cat)
    except GeneticsError:
        return "\n".join(
            lines
            + [
                "",
                "This saved genetics model is not supported by this version. Its data has been preserved.",
            ]
        )
    lines += ["", "Saved genes"]
    for locus, (label, trait) in LABELS.items():
        pair = record["loci"].get(locus) if record else None
        if not pair:
            lines.append(label + ": unresolved")
            continue
        order = LOCI[locus]
        alleles = "/".join(sorted(pair, key=order.index))
        status = (
            "expresses " + trait
            if all(a == order[1] for a in pair)
            else "carries " + trait
            if order[1] in pair
            else "does not carry " + trait
        )
        lines.append(label + ": " + alleles + " — " + status)
    lines += [
        "",
        "This view shows dilution and fur length. Other coat genes have not been recorded for this cat.",
    ]
    if record and record.get("unmapped_traits"):
        lines += [
            "Some inherited traits do not yet have a supported appearance mapping."
        ]
    return "\n".join(lines)


def possible_pairs(cat, locus, reveal):
    if reveal:
        record = saved_record(cat)
        if record and record["loci"].get(locus):
            return [tuple(record["loci"][locus])]
    dominant, recessive = LOCI[locus]
    visible = observe(cat)[TRAITS[locus]]
    if visible is True:
        return [(recessive, recessive)]
    if visible is False:
        return [(dominant, dominant), (dominant, recessive)]
    return [(dominant, dominant), (dominant, recessive), (recessive, recessive)]


def forecast(female, male, reveal=False):
    if (
        female.ID == male.ID
        or not eligible(female, "female")
        or not eligible(male, "male")
    ):
        raise ValueError(
            "Select two distinct living adult cats: one female and one male."
        )
    result = {}
    for locus in LOCI:
        values = []
        for one, two in product(
            possible_pairs(female, locus, reveal), possible_pairs(male, locus, reveal)
        ):
            recessive = LOCI[locus][1]
            values.append(sum(a == b == recessive for a, b in product(one, two)) / 4)
        result[locus] = (min(values), max(values))
    return result


def percentage(bounds):
    low, high = bounds

    def label(value):
        return f"{value * 100:.2f}".rstrip("0").rstrip(".") + "%"

    return label(low) if low == high else label(low) + "–" + label(high)


def offspring_options(female, male, reveal=False):

    if female is None or male is None:
        return []
    bounds = forecast(female, male, reveal)
    family = next(
        (
            (base, dilute)
            for base, dilute in PAIRS.items()
            if all(
                c.pelt.name not in ("Tortie", "Calico")
                and c.pelt.colour in (base, dilute)
                for c in (female, male)
            )
        ),
        None,
    )
    options = []
    for dilute, long in product((False, True), repeat=2):
        ranges, genes, genotypes = [], [], {}
        for locus, recessive in [("dilution", dilute), ("fur_length", long)]:
            low, high = bounds[locus]
            ranges.append((low, high) if recessive else (1 - high, 1 - low))
            if reveal:
                pairs = set()
                for one, two in product(
                    possible_pairs(female, locus, True),
                    possible_pairs(male, locus, True),
                ):
                    for a, b in product(one, two):
                        if (a == b == LOCI[locus][1]) == recessive:
                            pairs.add("/".join(sorted((a, b), key=LOCI[locus].index)))
                genes.append(" or ".join(sorted(pairs)))
                genotypes[locus] = sorted(pairs)
        probability = (ranges[0][0] * ranges[1][0], ranges[0][1] * ranges[1][1])
        if probability[1] == 0:
            continue
        options.append(
            {
                "colour": family[int(dilute)] if family else None,
                "dilute": dilute,
                "length": "long" if long else "short",
                "probability": probability,
                "genes": "; ".join(genes) if reveal else None,
                "genotypes": genotypes if reveal else None,
            }
        )
    return options


def matching_offspring(female, male, option, cats, show_dead=False, reveal=False):

    if female is None or male is None or str(female.ID) == str(male.ID):
        return []
    parents = {str(female.ID), str(male.ID)}
    matches, seen = [], set()
    for cat in cats:
        if str(cat.ID) in seen or getattr(cat, "example", False):
            continue
        if {
            str(getattr(cat, "parent1", None)),
            str(getattr(cat, "parent2", None)),
        } != parents:
            continue
        if (
            getattr(cat, "dead", False) or getattr(cat, "faded", False)
        ) and not show_dead:
            continue
        pelt = getattr(cat, "pelt", None)
        if pelt is None or pelt.length != option["length"]:
            continue
        if option["colour"] is not None:
            if str(pelt.colour).removesuffix("_MODERN") != option["colour"]:
                continue
        elif observe(cat)["dilute"] is not option["dilute"]:
            continue
        label, genes = "Visible traits only", None
        if reveal:
            try:
                record = saved_record(cat)
            except GeneticsError:
                record = None
            confirmed, parts, incompatible = True, [], False
            for locus in LOCI:
                pair = record["loci"].get(locus) if record else None
                if not pair:
                    confirmed = False
                    continue
                key = "/".join(sorted(pair, key=LOCI[locus].index))
                if key not in (option.get("genotypes") or {}).get(locus, []):
                    incompatible = True
                    break
                parts.append(key)
            if incompatible:
                continue
            label = "Genes confirmed" if confirmed else "Colour match; genes unresolved"
            genes = "; ".join(parts) if confirmed else None
        matches.append({"cat": cat, "match": label, "genes": genes})
        seen.add(str(cat.ID))
    return sorted(
        matches,
        key=lambda row: (
            -row["cat"].moons,
            str(row["cat"].name).casefold(),
            str(row["cat"].ID),
        ),
    )


def forecast_text(female, male, reveal=False):
    if not female or not male:
        return "Select a female and a male to preview their possible offspring."
    try:
        results = forecast(female, male, reveal)
    except GeneticsError:
        return "A selected cat has an unsupported saved genetics model. Predictions are unavailable; its records have not been changed."
    except ValueError as error:
        return str(error)
    lines = [str(female.name) + " × " + str(male.name), "Chance for each kit:", ""]
    for locus, (_, trait) in LABELS.items():
        lines.append(trait.capitalize() + ": " + percentage(results[locus]))
    family = next(
        (
            (base, dilute)
            for base, dilute in PAIRS.items()
            if female.pelt.name not in ("Tortie", "Calico")
            and male.pelt.name not in ("Tortie", "Calico")
            and female.pelt.colour in (base, dilute)
            and male.pelt.colour in (base, dilute)
        ),
        None,
    )
    if family:
        lines += [
            "",
            "Within the "
            + family[0].lower()
            + "/"
            + family[1].lower()
            + " colour family:",
            family[1].capitalize() + ": " + percentage(results["dilution"]),
            "Base-colour inheritance is not modeled; this is a conditional colour preview.",
        ]
    else:
        lines += [
            "",
            "Full coat-colour predictions are not available in this model yet.",
        ]
    if not reveal:
        lines += [
            "",
            "Hidden genes are off. Ranges use visible traits only and do not reveal saved carriers.",
        ]
    elif any(low != high for low, high in results.values()):
        lines += [
            "",
            "Unresolved genes produce ranges; no carrier frequencies are assumed.",
        ]
    lines += [
        "",
        "Probabilities apply to each kit, not guaranteed litter totals. This preview does not create kits, pair mates or check fertility.",
    ]
    return "\n".join(lines)
