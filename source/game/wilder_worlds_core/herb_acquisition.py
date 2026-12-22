from functools import lru_cache
import json


SOURCES = {
    "honey": ("honey", "Check fallen branches for abandoned honeycomb."),
    "yew_berries": ("yew_berries", "Collect only marked teaching specimens; these are poisonous and have no remedy use in the game."),
    "elder_leaves": ("elder", "Search streamside elder trees for leaves."),
    "cobwebs": ("cobwebs", "Search for fresh cobwebs."),
    "daisy": ("daisy", "Search for daisies and harvest their leaves."),
    "horsetail": ("horsetail", "Search for evergreen horsetail."),
    "juniper": ("juniper", "Look for juniper trees and gather their needles."),
    "lungwort": ("lungwort", "Search for fresh lungwort."),
    "mallow": ("mallow", "Search for fresh mallow."),
    "marigold": ("marigold", "Search for marigold flowers."),
    "moss": ("moss", "Gather fresh moss to replace old den bedding."),
    "oak_leaves": ("oakleaves", "Search for oak leaves."),
    "ragwort": ("ragwort", "Search for ragwort."),
    "raspberry": ("berries", "Harvest leaves from berry brambles."),
    "tansy": ("tansy", "Search for tansy."),
    "thyme": ("thyme", "Search for thyme."),
    "wild_garlic": ("wildgarlic", "Search for wild garlic."),
    "dandelion": ("dandelion", "Search for dandelions."),
    "mullein": ("mullein", "Look for tall mullein plants."),
    "rosemary": (
        "rosemary",
        "Collect rosemary while tending the Clan’s mourning grounds.",
    ),
    "burdock": ("burdock", "Search for burdock."),
    "blackberry": ("berries", "Harvest leaves from berry brambles."),
    "betony": ("betony", "Look for betony’s purple flowers."),
    "goldenrod": ("goldenrod", "Search for goldenrod."),
    "poppy": ("poppy", "Collect poppy seeds."),
    "plantain": ("plantain", "Search for plantain leaves."),
    "catmint": ("catmint", "Search for catmint."),
}

BASE_FIELDS = frozenset(
    (
        "patrol_id",
        "biome",
        "camp",
        "season",
        "types",
        "tags",
        "frequency",
        "patrol_art",
        "patrol_art_clean",
        "intro_text",
        "decline_text",
        "chance_of_success",
        "success_outcomes",
        "fail_outcomes",
        "antag_success_outcomes",
        "antag_fail_outcomes",
        "min_cats",
        "max_cats",
        "min_max_status",
    )
)
SEASONS = ("newleaf", "greenleaf", "leaf-fall", "leaf-bare")


def conditions(row):

    if (
        set(row) - BASE_FIELDS
        or row.get("tags")
        or row.get("types") != ["herb_gathering"]
        or row.get("camp", ["any"]) != ["any"]
    ):
        return None
    ranks = row.get("min_max_status")
    size = row.get("min_cats"), row.get("max_cats")
    if size == (1, 1) and ranks in ({"healer cats": [1, 1]}, {"healer cats": [1, 6]}):
        team = "one medicine cat or medicine-cat apprentice, travelling alone"
    elif size == (2, 2) and ranks == {
        "medicine cat": [1, 1],
        "medicine cat apprentice": [1, 1],
    }:
        team = "one medicine cat and one medicine-cat apprentice together"
    else:
        return None
    biomes = row.get("biome", ["any"])
    if biomes == ["any"]:
        terrain = "any biome"
    elif biomes == ["-desert"]:
        terrain = "a non-desert biome"
    elif biomes == ["forest", "mountainous"]:
        terrain = "forest or mountainous territory"
    else:
        return None
    seasons = row.get("season", ["any"])
    if seasons == ["any"]:
        seasons = SEASONS
    if not seasons or any(season not in SEASONS for season in seasons):
        return None
    return terrain, team, tuple(seasons)


@lru_cache(maxsize=1)
def sources():
    with open(
        "resources/lang/en/patrols/general/medcat.json", encoding="utf-8"
    ) as stream:
        rows = json.load(stream)
    result = {}
    for herb, (family, instruction) in SOURCES.items():
        groups = {}
        for row in rows:
            prefix = "gen_med_gathering" + family
            identifier = row.get("patrol_id", "")
            if not (identifier.startswith(prefix + "_") or identifier == prefix + "1"):
                continue
            context = conditions(row)
            if context is None or not any(
                herb in out.get("herbs", []) for out in row.get("success_outcomes", [])
            ):
                continue
            terrain, team, seasons = context
            group = groups.setdefault((terrain, team), dict(seasons=set(), patrols=[]))
            group["seasons"].update(seasons)
            group["patrols"].append(identifier)
        if not groups:
            raise ValueError(
                "The named gathering source for " + herb + " needs review."
            )
        result[herb] = tuple(
            dict(
                instruction=instruction,
                terrain=terrain,
                team=team,
                seasons=tuple(
                    season for season in SEASONS if season in group["seasons"]
                ),
                patrols=tuple(group["patrols"]),
            )
            for (terrain, team), group in groups.items()
        )
    return result


def instructions(herb):
    lines = []
    for row in sources()[herb]:
        lines.append(
            row["instruction"]
            + " Season: "
            + ", ".join(row["seasons"])
            + ". Territory: "
            + row["terrain"]
            + ". Team: "
            + row["team"]
            + "."
        )
    return (
        " ".join(lines) + " Choose Herb gathering at a compatible destination. "
        "These encounters appear by chance; a successful outcome can return the herb. "
        "They do not guarantee a find on every trip."
    )
