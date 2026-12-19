from copy import deepcopy
from .death_episodes import EPOCH, saved

MARKER = "rosemary_body_treated"


def treat_home_body(game, deceased, *, saved_flag=None):
    if not deceased.dead or deceased.status.get_last_living_group() != "1":
        return False
    episode = saved(deceased)
    if episode is None:
        return False
    receipt = episode.get(MARKER, 0)
    if type(receipt) is not int or not 0 <= receipt <= episode["serial"]:
        raise ValueError("The saved body-treatment receipt needs review.")
    if not episode["serial"]:
        return False
    if receipt == episode["serial"]:
        return True
    clan = game.clan
    supply = clan.herb_supply
    storage = supply._storage_groups.get(supply.PLAYER_CLAN_KEY)
    collected = supply._collected_groups.get(supply.PLAYER_CLAN_KEY)
    if not isinstance(storage, dict) or not isinstance(collected, dict):
        raise ValueError("Home body-treatment herb store needs review.")
    batches, fresh = storage.get("rosemary", []), collected.get("rosemary", 0)
    if (
        not isinstance(batches, list)
        or any(type(n) is not int or n < 0 for n in batches)
        or type(fresh) is not int
        or fresh < 0
    ):
        raise ValueError("Home body-treatment rosemary needs review.")
    if not sum(batches) + fresh:
        return False
    if saved_flag is None:
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )

        saved_flag = (
            lambda: switch_get_value(Switch.saved_clan),
            lambda value: switch_set_value(Switch.saved_clan, value),
        )
    get_saved, set_saved = saved_flag
    previous_saved = get_saved()
    original = deceased.history.beginning
    proposed = deepcopy(original)
    proposed[EPOCH][MARKER] = episode["serial"]
    batch_copy, had_fresh = list(batches), "rosemary" in collected
    events = game.herb_events_list
    event_copy = list(events)
    try:
        deceased.history.beginning = proposed
        set_saved(False)
        for index in range(len(batches) - 1, -1, -1):
            if batches[index]:
                batches[index] -= 1
                break
        else:
            collected["rosemary"] = fresh - 1
        player = clan.your_cat
        if player is not None and player.status.alive_in_player_clan:
            events.append(f"Rosemary was used for {deceased.name}'s body.")
        if game.clan is not clan:
            raise ValueError("The active world changed during body treatment.")
    except BaseException:
        deceased.history.beginning = original
        batches[:] = batch_copy
        if had_fresh:
            collected["rosemary"] = fresh
        else:
            collected.pop("rosemary", None)
        events[:] = event_copy
        set_saved(previous_saved)
        raise
    return True
