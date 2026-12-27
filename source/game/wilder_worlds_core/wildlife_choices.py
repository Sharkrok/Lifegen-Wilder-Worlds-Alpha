from functools import lru_cache

from . import wildlife_habitats as habitats
from . import wildlife_patrols as patrols
from . import wildlife_story_bank as stories


def watch_definition(row, contract):
    story = stories.BORDER_WATCH[row["patrol_id"].removeprefix("ww_watch_")]
    return dict(contract=contract(row), choices=[
        dict(key="watch_check", approach="investigate", label=story.proceed,
             description=story.action, route="proceed", risk_label="Check"),
        dict(key="watch_leave", approach="avoid", label=story.avoid,
             description=story.decline, route="not_proceed", risk_label="Continue"),
    ])


def _encounters(view, season, by_id):
    # Retain the exact choice contracts for patrols which were already underway.
    for index, row in enumerate(patrols.rows(view, season, seasonal=False)):
        yield index, row, by_id[row["patrol_id"]]
    theme = view["theme"]
    if view["water"] is None:
        variants = {"brook_wild_" + theme + "_" + patrols.identifier(animal): story
                    for (area, when, animal), story in stories.SEASONAL.items()
                    if area == theme and when == season}
    else:
        variants = {"brook_wild_" + theme + "_" + patrols.identifier(animal): story
                    for animal in habitats.fishing(view["water"], season)
                    if (story := stories.FISHING.get((season, animal)))}
    if variants:
        for index, row in enumerate(patrols.rows(view, season)):
            if row["patrol_id"] in variants:
                yield index, row, variants[row["patrol_id"]]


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
        # Rivers and seas cover all fishing stories. Smaller waters use subsets
        # of those same species and text, so their choices are identical.
        for water in (None, "river", "sea"):
            view = dict(pool, theme=theme, biome="any", water=water)
            for season in ("newleaf", "greenleaf", "leaf-fall", "leaf-bare"):
                for index, row, story in _encounters(view, season, by_id):
                    identifier = row["patrol_id"]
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
                    # The first hunt can open with the local season's trail description.
                    if index == 0 and water is None:
                        for biome in habitats.DEFAULTS:
                            intro = patrols.trail_intro(dict(biome=biome), season) + row["intro_text"]
                            key = contract(dict(row, intro_text=intro))
                            result[identifier, key] = dict(definition, contract=key)
    return result


def definition_for(event, contract, identifier):
    definition = definitions(contract).get((identifier, contract(event)))
    note = getattr(event, "_ww_field_notes", None)
    if not note or not definition:
        return definition
    act, withdraw = definition["choices"]
    return dict(definition, choices=[dict(act, description=note + " " + act["description"]), withdraw])
