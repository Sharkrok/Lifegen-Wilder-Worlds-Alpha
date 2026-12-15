from functools import wraps
from math import ceil

from .residence_resources import resource_scope


def foreign_groups(owner, game):

    neighbors = [str(clan.group_ID) for clan in game.clan.all_other_clans]
    if len(neighbors) != len(set(neighbors)) or "1" in neighbors:
        raise ValueError("Background hunting needs unique neighboring Clans.")
    groups = {}
    for cat in list(owner.all_cats.values()):
        if cat.dead or getattr(cat, "faded", False):
            continue
        if owner.all_cats.get(cat.ID) is not cat:
            raise ValueError("Background hunting needs registered resident identities.")
        if cat.status.group != "other_clan":
            continue
        identifier = cat.status.group_ID
        if (
            identifier not in neighbors
            or game.used_group_IDs.get(identifier) != "other_clan"
        ):
            raise ValueError("Background hunter residence needs review.")
        groups.setdefault(identifier, []).append(cat)
    return [(identifier, groups[identifier]) for identifier in sorted(groups)]


def hunt(game, groups, rank, prey_config, randint, *, extra_only=False):

    pile = game.clan.freshkill_pile
    if pile is None or game.clan.game_mode not in ("expanded", "cruel season"):
        return
    for identifier, residents in groups:
        amount = 0
        hunters = []
        for cat in residents:
            if (
                cat.status.rank
                not in (rank.WARRIOR, rank.APPRENTICE, rank.LEADER, rank.DEPUTY)
                or cat.not_working()
            ):
                continue
            limits = prey_config[
                "auto_apprentice_prey"
                if cat.status.rank == rank.APPRENTICE
                else "auto_warrior_prey"
            ]
            hunters.append((cat, limits))
        context = (
            dict(category="clangen")
            if identifier == "1"
            else dict(
                category="lifegen",
                residence=dict(
                    kind="foreign", group=identifier, group_type="other_clan"
                ),
            )
        )
        rounds = 1
        from wilder_worlds_core.hearing_jurisdiction import current_group

        if (
            current_group(getattr(game.clan, "your_cat", None), game.clan) != identifier
            and hunters
        ):
            with resource_scope(game, context):
                need = getattr(pile, "amount_food_needed", lambda: 0)()
            expected = sum((limits[0] + limits[1]) / 2 for cat, limits in hunters)

            rounds = min(4, max(1, ceil(need * 1.15 / expected))) if expected else 1
        for effort in range(max(0, rounds - int(extra_only))):
            for cat, limits in hunters:
                amount += randint(*limits)
        if amount:
            with resource_scope(game, context):
                pile.add_freshkill(amount, apply_outsider_yield=False)


def monthly_hunting(function, game, owner):
    @wraps(function)
    def advance(*args, **kwargs):
        if getattr(game, "_ww_weekly_turn_processing", False) and not getattr(
            game, "_ww_weekly_auto_hunting", False
        ):
            return
        groups = foreign_groups(owner, game)
        from .residence_provisioning import outside_groups, hunt as outside_hunt

        outsiders = outside_groups(owner, game)
        result = function(*args, **kwargs)
        from scripts.cat.enums import CatRank
        from scripts.game_structure import constants
        import random

        hunt(game, groups, CatRank, constants.PREY_CONFIG, random.randint)
        from wilder_worlds_core.hearing_jurisdiction import current_group

        if current_group(getattr(game.clan, "your_cat", None), game.clan) != "1":
            home = [
                cat
                for cat in owner.all_cats.values()
                if not cat.dead and not cat.faded and str(cat.status.group_ID) == "1"
            ]
            hunt(
                game,
                [("1", home)],
                CatRank,
                constants.PREY_CONFIG,
                random.randint,
                extra_only=True,
            )
        outside_hunt(game, outsiders, constants.PREY_CONFIG, random.randint)
        journey_hunt = getattr(game, "_ww_journey_auto_hunt", None)
        if journey_hunt is not None:
            journey_hunt(constants.PREY_CONFIG, random.randint, CatRank)
        return result

    return advance
