from .hearing_jurisdiction import current_group, member


def caretaker_group(cat, game):
    from scripts.cat.enums import CatRank

    world = game.clan
    group = current_group(world.your_cat, world)
    if member(cat, group) and cat.status.rank in (
        CatRank.QUEEN,
        CatRank.QUEENS_APPRENTICE,
    ):
        return group
    return None


def caretaker_available(cat, group):
    return (
        group is not None and not cat.not_working() and not cat.status.is_shunned(group)
    )


def activity_kit(cat, group):
    from .early_training import training_age
    return member(cat, group) and cat.moons >= 1 and not training_age(cat)
