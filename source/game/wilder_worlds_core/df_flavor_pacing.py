from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import random

from .object_graph import Graph

KEY = "ww_df_flavor_pacing"
LIVING = "events/lifegen_events/moon_events/living/"
DEAD = "events/lifegen_events/moon_events/dark_forest/"
REPEAT_MOONS = 6


def read(player):
    beginning = player.history.beginning or {}
    value = beginning.get(KEY, dict(schema=1, checks={}, recent={}))
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "checks", "recent"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or not isinstance(value["checks"], dict)
        or not isinstance(value["recent"], dict)
    ):
        raise ValueError("Saved Dark Forest flavor pacing needs review")
    for moon, row in value["checks"].items():
        if (
            not isinstance(moon, str)
            or not moon.isdecimal()
            or str(int(moon)) != moon
            or not isinstance(row, dict)
            or set(row) != {"allowed", "published"}
            or type(row["allowed"]) is not bool
            or row["published"] is not None
            and not signature(row["published"])
            or not row["allowed"]
            and row["published"] is not None
        ):
            raise ValueError("Saved Dark Forest flavor opportunity needs review")
    for scene, moon in value["recent"].items():
        if not signature(scene) or type(moon) is not int or moon < 0:
            raise ValueError("Saved Dark Forest flavor history needs review")
    return deepcopy(value)


def signature(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def scene(row, resource_dir, player):

    relevant = (
        not player.dead
        and player.joined_df
        and resource_dir == LIVING
        and "df" in row.get("types", ())
    ) or (
        player.dead
        and str(player.status.group) == "dark_forest"
        and resource_dir == DEAD
    )
    return sha256(row["event"].encode()).hexdigest() if relevant else None


def roles(row, resource_dir, player):

    if not (
        player.dead
        and str(player.status.group) == "dark_forest"
        and resource_dir == DEAD
    ):
        return row
    block = row.get("cats", {}).get("y_c", {})
    if "residence" in block:
        return row
    revised = deepcopy(row)
    revised["cats"]["y_c"] = dict(block, residence=["df"])
    return revised


def available(scene_id, game):
    if scene_id is None:
        return True
    state = read(game.clan.your_cat)
    moon = game.clan.age
    return (
        str(moon) not in state["checks"]
        and moon - state["recent"].get(scene_id, -REPEAT_MOONS) >= REPEAT_MOONS
    )


def _saved(value=None):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if value is None:
        return switch_get_value(Switch.saved_clan)
    switch_set_value(Switch.saved_clan, value)


def write(player, value, moon):
    value["checks"] = {
        key: row for key, row in value["checks"].items() if moon - int(key) <= 24
    }
    value["recent"] = {
        key: when for key, when in value["recent"].items() if moon - when <= 24
    }
    if player.history.beginning is None:
        player.history.beginning = {}
    player.history.beginning[KEY] = value
    _saved(False)


@contextmanager
def publication(scene_id, game, shown, *, rng=random):

    if scene_id is None:
        yield True
        return
    if not available(scene_id, game):
        yield False
        return
    player, moon = game.clan.your_cat, game.clan.age
    graph = Graph()
    graph.object(player.history)
    graph.visit(game.cur_events_list)
    graph.visit(shown)
    stream, saved = rng.getstate(), _saved()
    value = read(player)
    try:
        allowed = rng.random() < (0.80 if player.dead else 0.65)
        value["checks"][str(moon)] = dict(allowed=allowed, published=None)
        write(player, value, moon)
        before = {id(event) for event in game.cur_events_list}
        yield allowed
        if allowed:
            if not any(id(event) not in before for event in game.cur_events_list):
                graph.restore()
                rng.setstate(stream)
                _saved(saved)
                return
            value["checks"][str(moon)]["published"] = scene_id
            value["recent"][scene_id] = moon
            write(player, value, moon)
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        _saved(saved)
        raise
