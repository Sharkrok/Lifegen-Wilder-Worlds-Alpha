from contextlib import contextmanager
import random
from copy import deepcopy
from wilder_worlds_core.object_graph import Graph


@contextmanager
def changing(owner, game, *, rng=None, owned=(), check_world=None):
    # News and delegate selection are part of the same Gathering. Let a
    # failure reach its caller so the whole meeting rolls back together.
    if check_world is not None:
        check_world()
        yield check_world
        check_world()
        return
    graph = Graph()
    clan = game.clan
    moon = clan.age
    player = clan.your_cat
    clock = deepcopy(getattr(clan, "_ww_weekly_clock", None))
    registry = dict(owner.all_cats)
    events = game.cur_events_list
    graph.object(clan)
    graph.visit(events)
    for event in events:
        graph.object(event)
    for value in owned:
        graph.visit(value)
    random_state = rng.getstate() if rng is not None else None
    native_random_state = random.getstate()
    for key in ("all_cats", "all_cats_list", "outside_cats"):
        graph.visit(getattr(owner, key, None))
    for other in getattr(clan, "all_other_clans", []):
        graph.object(other)
    for cat in registry.values():
        graph.object(cat.history)
        graph.object(cat)
        graph.visit(cat.relationships)
        for relation in cat.relationships.values():
            graph.object(relation)
    graph.visit(getattr(game, "herb_events_list", None))
    graph.object(getattr(clan, "herb_supply", None))

    def verify():
        if (
            game.clan is not clan
            or clan.age != moon
            or clan.your_cat is not player
            or getattr(clan, "_ww_weekly_clock", None) != clock
            or game.cur_events_list is not events
            or owner.all_cats.keys() != registry.keys()
            or any(owner.all_cats[key] is not value for key, value in registry.items())
        ):
            raise ValueError("The active Gathering world changed")

    try:
        yield verify
        verify()
    except BaseException:
        graph.restore()
        game.clan = clan
        game.cur_events_list = events
        if rng is not None:
            rng.setstate(random_state)
        random.setstate(native_random_state)
        owner.all_cats.clear()
        owner.all_cats.update(registry)
        raise
