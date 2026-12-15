from collections import defaultdict
from itertools import product

from . import coat, views
from .genetics import GeneticsError
from .pattern_observation import illustrated


def profile_text(cat, reveal=False):
    if not reveal:
        text = views.profile_text(cat, False)
        try:
            if illustrated(cat):
                text += "\nMarkings were illustrated from compatible possibilities; they do not identify pattern alleles."
        except GeneticsError:
            text += (
                "\nSaved marking provenance needs review. Its data has been preserved."
            )
        return text
    try:
        record = views.saved_record(cat)
        if not record or record.get("schema") not in (2, 3, 4):
            return views.profile_text(cat, True)
        lines = views.visible_traits(cat) + ["", "Saved genes"]
        for locus in coat.LOCI:
            pair = record["loci"].get(locus)
            if pair:
                trait = coat.expressed(locus, tuple(pair))
                if locus == "ticked":
                    trait = (
                        "ticked-pattern variant"
                        if trait
                        else "no modeled ticked variant"
                    )
                if locus in ("dilution", "fur_length", "agouti"):
                    trait = (
                        {
                            "dilution": "dilute coat",
                            "fur_length": "long fur",
                            "agouti": "agouti",
                        }[locus]
                        if trait
                        else {
                            "dilution": "non-dilute coat",
                            "fur_length": "short fur",
                            "agouti": "non-agouti",
                        }[locus]
                    )
                value = "/".join(pair) + " - " + str(trait)
            else:
                value = "unresolved"
            lines.append(coat.LABELS[locus] + ": " + value)
        if record.get("migration"):
            lines += [
                "",
                "Legacy carrier alleles were initialized consistently with the recorded family. They are fictional assignments, not recovered genetic facts.",
            ]
        from .automatic_plan import META, REASONS

        unresolved = record.get(META, {}).get("reasons", {})
        if unresolved:
            lines += ["", "Unresolved information"]
            for locus, reason in unresolved.items():
                lines.append(coat.LABELS[locus] + ": " + REASONS[reason])
        lines += [
            "",
            "Pattern genes describe inherited potential; ticked, agouti and white masking affect what is visible. Exact patches, spotting amount and eyes are not predicted. Fur length uses a simplified locus.",
        ]
        unmapped = record.get("unmapped_traits", [])
        if illustrated(cat):
            lines += [
                "Markings were illustrated from compatible possibilities; they are not recovered genetic facts. Unresolved alleles remain unknown."
            ]
        unavailable = [
            value for value in unmapped if value != "tabby_pattern_uncertain"
        ]
        if unavailable:
            lines += ["Art mapping unavailable: " + ", ".join(unavailable)]
        return "\n".join(lines)
    except GeneticsError as error:
        return (
            "Saved genetics could not be used: "
            + str(error)
            + ". Its data has been preserved."
        )


def forecast_text(female, male, reveal=False):
    if female is None or male is None:
        return "Select a female and a male to preview their possible offspring."
    if not views.eligible(female, "female") or not views.eligible(male, "male"):
        return "Select two distinct living adult cats: one female and one male."
    try:
        result = coat.forecast(female, male, reveal)
    except GeneticsError as error:
        return (
            "Predictions unavailable: "
            + str(error)
            + ". Saved records were not changed."
        )
    lines = [str(female.name) + " × " + str(male.name), "Per-kit trait chances:", ""]
    for locus, categories in result.items():
        base, _, sex = locus.partition(":")
        label = coat.LABELS[base] + (
            " — daughters" if sex == "female" else " — sons" if sex else ""
        )
        lines.append(label)
        for trait, bounds in categories.items():
            if base == "ticked":
                trait = (
                    "ticked-pattern variant" if trait else "no modeled ticked variant"
                )
            if base in ("dilution", "fur_length", "agouti"):
                trait = (
                    {
                        "dilution": "dilute coat",
                        "fur_length": "long fur",
                        "agouti": "agouti",
                    }[base]
                    if trait
                    else {
                        "dilution": "non-dilute coat",
                        "fur_length": "short fur",
                        "agouti": "non-agouti",
                    }[base]
                )
            lines.append(
                "  " + str(trait).capitalize() + ": " + views.percentage(bounds)
            )
    lines += [
        "",
        "Orange inheritance is conditional on daughter/son; no litter sex ratio is assumed.",
        "Orange masks agouti; KIT dominant white and TYR albinism mask pigment. White coats alone do not identify their cause.",
        "Pattern-locus chances describe inherited potential. Ticked effects can obscure the underlying mackerel/blotched pattern; exact geometry is not predicted.",
        "Ranges cover uncertain carrier states, without assuming carrier frequencies.",
        "Cards illustrate base colour and fur only. Eyes, exact markings, and spotting amount are not predicted.",
        "The loci are assorted independently in this game approximation. These are per-kit chances, not guaranteed litter totals.",
    ]
    if not reveal:
        lines += ["Hidden genes are off. Only visible traits were read."]
    if illustrated(female) or illustrated(male):
        lines += [
            "Illustrated parental markings do not narrow unknown pattern or agouti alleles."
        ]
    return "\n".join(lines)


def offspring_options(female, male, reveal=False):
    if female is None or male is None:
        return []
    if not views.eligible(female, "female") or not views.eligible(male, "male"):
        raise GeneticsError("Select living adult female and male cats")
    forecast = coat.forecast(female, male, reveal)
    options = []
    for sex in ("female", "male"):
        grouped = defaultdict(lambda: [0.0, 0.0])
        sources = [
            forecast["orange:" + sex],
            forecast["brown"],
            forecast["dilution"],
            forecast["fur_length"],
        ]
        kit = forecast["white"].get("white", (0, 0))
        albino = forecast["colorpoint"].get("albino", (0, 0))
        white_bounds = (
            1 - (1 - kit[0]) * (1 - albino[0]),
            1 - (1 - kit[1]) * (1 - albino[1]),
        )
        nonwhite_bounds = (1 - white_bounds[1], 1 - white_bounds[0])

        if white_bounds[1] > 0:
            for long, fur_bounds in forecast["fur_length"].items():
                grouped[("WHITE", None, None, "long" if long else "short")] = [
                    white_bounds[0] * fur_bounds[0],
                    white_bounds[1] * fur_bounds[1],
                ]
        for orange, brown, dilute, long in product(*(row.keys() for row in sources)):
            if orange == "orange" and brown != next(iter(forecast["brown"])):
                continue
            values = (orange, brown, dilute, long)
            low, high = nonwhite_bounds
            for index, (value, distribution) in enumerate(zip(values, sources)):
                if index == 1 and orange == "orange":
                    continue
                bounds = distribution[value]
                low *= bounds[0]
                high *= bounds[1]
            if high == 0:
                continue
            colour, second = None, None
            if orange == "orange":
                colour = coat.PALETTE[("orange", dilute)]
            else:
                colour = coat.PALETTE[(brown, dilute)]
                if orange == "tortie":
                    second = coat.PALETTE[("orange", dilute)]
            key = (colour, second, dilute, "long" if long else "short")
            grouped[key][0] += low
            grouped[key][1] += high
        for (colour, second, dilute, length), bounds in sorted(
            grouped.items(), key=lambda row: str(row[0])
        ):
            colour_name = colour.lower() + ("/" + second.lower() if second else "")
            options.append(
                {
                    "colour": colour,
                    "tortie_colour": second,
                    "dilute": dilute,
                    "length": length,
                    "sex": sex,
                    "probability": (min(1, bounds[0]), min(1, bounds[1])),
                    "label": ("Daughter: " if sex == "female" else "Son: ")
                    + colour_name
                    + ", "
                    + length,
                    "genes": "Expanded locus probabilities are in the forecast summary."
                    if reveal
                    else None,
                    "genotypes": None,
                }
            )
    return options


def matching_offspring(female, male, option, cats, show_dead=False, reveal=False):

    cats = list(cats)
    matches = views.matching_offspring(female, male, option, cats, show_dead, False)
    if option.get("tortie_colour"):
        swapped = dict(option, colour=option["tortie_colour"])
        matches += views.matching_offspring(
            female, male, swapped, cats, show_dead, False
        )
    result, seen = [], set()
    for row in matches:
        cat = row["cat"]
        if str(cat.ID) in seen:
            continue
        if cat.gender != option["sex"]:
            continue
        tortie = cat.pelt.name in ("Tortie", "Calico")
        if bool(option.get("tortie_colour")) != tortie:
            continue
        if tortie and {
            str(cat.pelt.colour).removesuffix("_MODERN"),
            str(cat.pelt.tortie_colour).removesuffix("_MODERN"),
        } != {option["colour"], option["tortie_colour"]}:
            continue
        row["match"] = "Visible base coat and fur match; other traits may differ"
        result.append(row)
        seen.add(str(cat.ID))
    return result
