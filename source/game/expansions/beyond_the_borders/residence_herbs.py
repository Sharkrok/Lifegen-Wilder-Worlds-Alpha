from functools import wraps

from wilder_worlds_core.residence_herbs import (
    home_focus,
    presentation,
    process_clinics,
    rollover,
)


def install(owner, *, game, maps, cats):
    if owner.__dict__.get("_ww_residence_harvest", False):
        return
    original = owner._gather_herbs

    @wraps(original)
    def gather(supply, med_cat):
        from .residence_resources import medical_scope
        from .residence_harvest import sites, habitat

        if (
            med_cat.dead
            or getattr(med_cat, "faded", False)
            or not med_cat.in_camp
            or med_cat.not_working()
        ):
            return
        with medical_scope(game, med_cat):
            if str(med_cat.status.group) == "player_clan":
                return original(supply, med_cat)
            candidates = sites(maps, cats, game, med_cat, supply.base_herb_list)
            if not candidates:
                return
            from scripts.game_structure import constants
            import random

            for site, herbs in candidates:
                weights = (
                    constants.CONFIG["clan_resources"]["herbs"]
                    .get(site["biome"].casefold(), {})
                    .get(game.clan.current_season.casefold())
                )
                if (
                    not isinstance(weights, list)
                    or len(weights) != 3
                    or not any(weights)
                ):
                    raise ValueError(
                        "Residence herb habitat has no native seasonal sampling weights."
                    )
            site, herbs = random.choice(candidates)
            with habitat(game, site, herbs):
                return original(supply, med_cat)

    owner._gather_herbs = gather
    owner._ww_residence_harvest = True
    game._ww_review_herb_habitats = maps.ensure_ecology


def monthly(game, owner):
    from .residence_feeding import groups

    process_clinics(game, groups(owner, game))
