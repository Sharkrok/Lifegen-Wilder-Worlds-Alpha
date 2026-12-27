"""Field notes from this game's condition, remedy and route records."""
from functools import lru_cache
from html import escape

from . import foreign_herb_aid as aid
from .hearing_jurisdiction import current_group
from .herb_acquisition import sources
from .herb_habitats import rarities
from .medicine_recipes import RECIPES
from .services import optional_callback


def index_uses(*catalogues):
    result = {}
    for group, catalogue in catalogues:
        for name, condition in catalogue.items():
            if not isinstance(condition, dict):
                continue
            for herbs in (condition.get("herbs") or {}).values():
                for herb in herbs:
                    result.setdefault(herb, {}).setdefault(group, set()).add(name)
    for name, recipe in RECIPES.items():
        for herb in recipe["ingredients"]:
            result.setdefault(herb, {}).setdefault("Remedies", set()).add(f"{recipe['name']} ({name})")
    return {herb: {key: ", ".join(sorted(values)) for key, values in groups.items()}
            for herb, groups in result.items()}


@lru_cache(maxsize=1)
def uses():
    from scripts.cat.constants import ILLNESSES, INJURIES, PERMANENT

    return index_uses(("Illnesses", ILLNESSES), ("Injuries", INJURIES), ("Ongoing care", PERMANENT))


def best(rates, seasons):
    available = {s: rates[s] for s in seasons if rates.get(s, 0) > 0}
    if not available:
        return "No routine harvest"
    # Rarity is the denominator of the find roll. Zero means absent.
    lowest = min(available.values())
    return ", ".join(s.capitalize() for s, rate in available.items() if rate == lowest)


def stock(game, herb):
    clan = game.clan
    group = current_group(clan.your_cat, clan)
    if group is None:
        return "Away from the den"
    return f"In store    {aid.total(aid.stock(clan.herb_supply, group), herb)}"


def harvest(info, sites, season, biome):
    rates = rarities(info)
    groups = {}
    for site in sites:
        local = rates.get(site["biome"].casefold(), {})
        peak = best(local, site["seasons"])
        now = season.casefold() in site["seasons"] and local.get(season.casefold(), 0) > 0
        groups.setdefault((peak, now), []).append(site["name"])
    lines = []
    for (peak, now), names in sorted(groups.items(), key=lambda item: not item[0][1]):
        lines.append("<b>Best in " + escape(peak) + "</b>" + (" • In season" if now else " • Out of season")
                     + "<br>" + escape(", ".join(sorted(set(names)))))
    if not lines:
        local = rates.get(str(biome).casefold(), {})
        if any(local.values()):
            lines.append("<b>Best in " + escape(best(local, local)) + "</b> in " + escape(str(biome).lower()) + " territory.")
        elif local:
            lines.append("This herb doesn’t grow here on routine patrols.")
            elsewhere = sorted({best(row, row) for row in rates.values() if any(row.values())})
            if elsewhere:
                lines.append("Best elsewhere in " + escape(" or ".join(elsewhere)) + ".")
            return "<br>".join(lines)
        lines.append("No suitable route is ready. You need a known site and a free medicine cat or apprentice.")
    return "<br>".join(lines)


def describe(game, herb, info):
    provider = optional_callback(game, "medicine.herb.routes")
    sites = provider(herb, info) if provider else []
    clan = game.clan
    # A different Clan's territory can have a different growing season.
    biome = clan.biome if current_group(clan.your_cat, clan) == "1" else None
    knowledge = uses().get(herb, {})
    purpose = "<br>".join(f"<b>{key}</b>  {escape(words)}" for key, words in knowledge.items())
    if herb == "yew_berries":
        purpose = "<b>Poisonous.</b> Keep away from patients. No remedy uses these berries."
    encounters = sources()[herb]
    hints = [escape(encounters[0]["instruction"])]
    for row in encounters:
        seasons = ", ".join(row["seasons"]) if len(row["seasons"]) < 4 else "any season"
        hints.append(escape(f"{row['team'].capitalize()} in {row['terrain']} ({seasons})."))
    return "<br><br>".join((
        "<b>Harvest • Known routes</b><br>" + harvest(info, sites, clan.current_season, biome),
        "<b>Uses in the den</b><br>" + purpose,
        "<b>On a herb patrol</b><br>" + "<br>".join(hints),
        "Choose Herb gathering in Patrols. Finds depend on chance. Bringing a herb home teaches the cats who gathered it.",
    ))
