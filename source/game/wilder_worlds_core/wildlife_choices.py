from functools import lru_cache

from . import wildlife_habitats as habitats
from . import wildlife_patrols as patrols
from . import wildlife_story_bank as stories


@lru_cache(maxsize=1)
def definitions(contract):

    result = {}
    for theme, pool in habitats.POOLS.items():
        by_id = {}
        for prefix, bank in (
            ("brook_wild_", stories.PREY | stories.AQUATIC),
            ("brook_pred_", stories.PREDATORS),
        ):
            for animal, story in bank.items():
                by_id[prefix + theme + "_" + patrols.identifier(animal)] = story
        for water in (None, "river", "stream", "lake", "pond", "sea", "ocean", "bog"):
            view = dict(pool, theme=theme, biome="any", water=water)
            for season in ("newleaf", "greenleaf", "leaf-fall", "leaf-bare"):
                for row in patrols.rows(view, season):
                    identifier = row["patrol_id"]
                    story = by_id[identifier]
                    predator = identifier.startswith("brook_pred_")
                    definition = dict(
                        contract=contract(row),
                        choices=[
                            dict(
                                key="wildlife_action",
                                approach="avoid" if predator else "task",
                                label=story.proceed,
                                description=story.action,
                                route="proceed",
                                risk_label="Escape" if predator else "Hunt",
                                reviewed=True,
                            ),
                            dict(
                                key="wildlife_withdraw",
                                approach="avoid",
                                label=story.avoid,
                                description=story.decline.replace(
                                    "p_l", "The patrol leader"
                                ),
                                route="not_proceed",
                                risk_label="Withdraw" if predator else "Leave",
                                reviewed=True,
                            ),
                        ],
                    )
                    result[identifier, definition["contract"]] = definition
    return result


def definition_for(event, contract, identifier):
    return definitions(contract).get((identifier, contract(event)))
