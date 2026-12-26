from functools import wraps
from .clock import Calendar

KEY = "ww_weekly_player_birth"


def naming_candidates(player, cats):
    from scripts.cat.enums import CatAge

    if player is None or player.dead or not player.status.group.is_any_clan_group():
        return []
    # Births and adoptions can precede the next inheritance refresh.
    return [kit for kit in cats if not kit.dead and not kit.faded
            and kit.age == CatAge.NEWBORN and kit.status.alive_in_your_cat_group
            and player.ID in (kit.parent1, kit.parent2, *kit.adoptive_parents)]


def prompt_for_new_litter(player, cats, previous):
    from scripts.game_structure.game.switches import Switch, switch_append_list_value, switch_get_value

    if any(kit.ID not in previous for kit in naming_candidates(player, cats)):
        if "name kits" not in switch_get_value(Switch.windows_dict):
            switch_append_list_value(Switch.windows_dict, "name kits")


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
