from functools import wraps
from .clock import Calendar

KEY = "ww_weekly_player_birth"


def care_for_newborn(game):
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from scripts.events_module.consequences import change_relationship_values
    from wilder_worlds_core.birth_rescue import complete

    complete(Cat, game, factory=Single_Event, change=change_relationship_values)


def install(events, game):
    if hasattr(events, "_ww_native_player_birth"):
        return
    original = events.generate_birth_event
    events._ww_native_player_birth = original

    @wraps(original)
    def lunar_birth(*args, **kwargs):

        if getattr(game, "_ww_weekly_turn_processing", False):
            return
        return original(*args, **kwargs)

    events.generate_birth_event = lunar_birth


def begin(game, events):
    cat = game.clan.your_cat
    if cat.dead or cat.faded or cat.moons != -1:
        return []
    from wilder_worlds_core.services import history_beginning

    beginning = history_beginning(cat)
    if KEY in beginning:
        raise ValueError(
            "A born player has an inconsistent unborn age; reload the save for review"
        )
    previous = game.cur_events_list
    game.cur_events_list = []
    try:
        cat.moons = 0
        cat._ww_weekly_age = Calendar(0).encode()
        events._ww_native_player_birth()
        care_for_newborn(game)
        cat.pelt.rebuild_sprite = True
        history_beginning(cat)[KEY] = dict(
            schema=1, tick=Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick
        )
        return list(game.cur_events_list)
    finally:
        game.cur_events_list = previous
