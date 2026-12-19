from contextlib import contextmanager
from copy import copy, deepcopy
import random

from .object_graph import Graph


class Contacts:
    def __init__(self):
        self.graph = Graph()
        self.seen = set()

    def remember(self, actor, chosen):
        self.graph.object(actor.history)
        for cat in (actor, *chosen):
            if id(cat) not in self.seen:
                self.graph.relationships(cat)
                self.seen.add(id(cat))


@contextmanager
def meeting(game, rng):
    """An established Clan can supply contacts without creating any cats."""
    if getattr(game, "_ww_population_transaction", False):
        raise ValueError("Population creation is already active")
    clan = game.clan
    moment = (clan.age, deepcopy(getattr(clan, "_ww_weekly_clock", None)))
    before, native = rng.getstate(), random.getstate()
    contacts = Contacts()
    game._ww_population_transaction = True
    game._ww_population_lease = contacts
    try:
        yield contacts
        if game.clan is not clan or (
            clan.age, getattr(clan, "_ww_weekly_clock", None)
        ) != moment:
            raise ValueError("The active game changed during a meeting")
    except BaseException:
        contacts.graph.restore()
        rng.setstate(before)
        random.setstate(native)
        raise
    finally:
        del game._ww_population_transaction, game._ww_population_lease


@contextmanager
def creating(owner, game, rng):
    from scripts.cat_relations.inheritance import Inheritance

    if getattr(game, "_ww_population_transaction", False):
        raise ValueError("Population creation is already active")
    clan = game.clan
    cats = list(owner.all_cats.values())
    histories = [cat.history for cat in cats]
    memo = {
        id(value): value
        for value in [clan, *cats, *histories, *Inheritance.all_inheritances.values()]
    }
    for value in Inheritance.all_inheritances.values():
        if getattr(value, "cat", None) is not None:
            memo[id(value.cat)] = value.cat
    histories_before = [(history, deepcopy(history.beginning)) for history in histories]

    links = [
        (
            cat,
            {
                name: (
                    getattr(cat, name),
                    list(getattr(cat, name))
                    if isinstance(getattr(cat, name), list)
                    else None,
                )
                for name in (
                    "mate",
                    "previous_mates",
                    "adoptive_parents",
                    "parent1",
                    "parent2",
                    "inheritance",
                    "thought",
                )
                if hasattr(cat, name)
            },
        )
        for cat in cats
    ]
    relations = Graph()
    for cat in cats:
        relations.relationships(cat)
    registries = [
        (getattr(owner, name), dict(getattr(owner, name)))
        for name in ("all_cats", "outside_cats")
    ]
    lists = [
        (getattr(owner, name), list(getattr(owner, name)))
        for name in ("all_cats_list", "ordered_cat_list")
    ]
    counter = copy(owner.id_iter)
    cache = {
        name: (
            getattr(owner, name),
            list(getattr(owner, name))
            if isinstance(getattr(owner, name), list)
            else None,
        )
        for name in ("_living_clan_cache", "_living_clan_cache_len")
    }
    fields = {
        name: deepcopy(getattr(clan, name), memo)
        for name in (
            "clan_cats",
            "leader",
            "deputy",
            "medicine_cat",
            "med_cat_list",
            "med_cat_number",
            "leader_predecessors",
            "deputy_predecessors",
        )
        if hasattr(clan, name)
    }
    inheritance = dict(Inheritance.all_inheritances)
    inheritance_states = [
        (value, deepcopy(vars(value), memo)) for value in inheritance.values()
    ]
    events = [
        (getattr(game, name), list(getattr(game, name)))
        for name in ("cur_events_list", "herb_events_list")
    ]
    event_states = [
        (event, dict(vars(event)))
        for _, values in events
        for event in values
        if hasattr(event, "__dict__")
    ]
    moment = (clan.age, deepcopy(getattr(clan, "_ww_weekly_clock", None)))
    rng_before = rng.getstate()
    native_before = random.getstate()
    game._ww_population_transaction = True
    lease = object()
    game._ww_population_lease = lease
    try:
        yield lease
        if (
            game.clan is not clan
            or (clan.age, getattr(clan, "_ww_weekly_clock", None)) != moment
        ):
            raise ValueError("The active game changed during population creation")
    except BaseException:
        for history, beginning in histories_before:
            history.beginning = beginning
        for cat, cat_links in links:
            for name, (value, items) in cat_links.items():
                setattr(cat, name, value)
                if items is not None:
                    value[:] = items
        relations.restore()
        for target, values in registries:
            target.clear()
            target.update(values)
        for target, values in lists:
            target[:] = values
        owner.id_iter = counter
        for name, (value, values) in cache.items():
            setattr(owner, name, value)
            if values is not None:
                value[:] = values
        for name, value in fields.items():
            setattr(clan, name, value)
        Inheritance.all_inheritances.clear()
        Inheritance.all_inheritances.update(inheritance)
        for value, state in inheritance_states:
            vars(value).clear()
            vars(value).update(state)
        for target, values in events:
            target[:] = values
        for event, state in event_states:
            vars(event).clear()
            vars(event).update(state)
        rng.setstate(rng_before)
        random.setstate(native_before)
        raise
    finally:
        delattr(game, "_ww_population_transaction")
        delattr(game, "_ww_population_lease")
