from functools import wraps
from .hearing_jurisdiction import current_group


def ready(cat, fixed_age, minimum_age):
    if not cat.status.rank.is_any_apprentice_rank():
        return False
    if fixed_age:
        return cat.moons >= 12
    return cat.moons >= minimum_age and cat.experience_level not in (
        "untrained",
        "trainee",
    )


def registered(cat, game):
    return current_group(cat, game.clan) is not None


def ceremonies(cat, game, native):

    if cat.status.alive_in_your_cat_group:
        return native(cat)
    original = game.cur_events_list
    game.cur_events_list = []
    try:
        return native(cat)
    finally:
        game.cur_events_list = original


def decorate(game):
    def install(native):
        @wraps(native)
        def run(cat):
            return ceremonies(cat, game, native)

        return run

    return install
