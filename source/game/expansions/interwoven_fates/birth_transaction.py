from contextlib import contextmanager
from copy import copy
import random


from wilder_worlds_core.object_graph import Graph


@contextmanager
def birth(owner, game, pregnancy, rng):
    from scripts.cat_relations.inheritance import Inheritance

    if getattr(game, "_ww_birth_transaction", False):
        raise ValueError("A native birth is already active")
    graph = Graph()
    clan = game.clan
    cats = list(owner.all_cats.values())
    roots = [clan, getattr(game, "starclan", None), getattr(game, "dark_forest", None)]
    roots += list(getattr(clan, "all_other_clans", []))
    for cat in cats:
        roots += [
            cat,
            cat.history,
            cat.status,
            cat.name,
            cat.pelt,
            cat.personality,
            cat.skills,
            getattr(cat.skills, "primary", None),
            getattr(cat.skills, "secondary", None),
            cat.inheritance,
            *cat.relationships.values(),
        ]
    roots += list(Inheritance.all_inheritances.values())
    roots += [
        getattr(value, "cat", None) for value in Inheritance.all_inheritances.values()
    ]
    roots += [getattr(clan, "herb_supply", None), getattr(clan, "freshkill_pile", None)]
    for root in roots:
        graph.object(root)
    class_names = (
        "all_cats",
        "outside_cats",
        "all_cats_list",
        "ordered_cat_list",
        "_living_clan_cache",
        "_living_clan_cache_len",
    )
    class_fields = {name: getattr(owner, name) for name in class_names}
    for value in class_fields.values():
        graph.visit(value)
    inheritance_registry = Inheritance.all_inheritances
    graph.visit(inheritance_registry)
    game_names = (
        "cur_events_list",
        "herb_events_list",
        "just_died",
        "dead_cats_to_grieve",
        "updated_afterlife_cats",
    )
    game_fields = {
        name: getattr(game, name) for name in game_names if hasattr(game, name)
    }
    for name, value in vars(game).items():
        if name.startswith("_ww_"):
            game_fields[name] = value
    for value in game_fields.values():
        graph.visit(value)
    preg_names = (
        "biggest_family",
        "PREGNANT_STRINGS",
        "NEWBORN_REL_REACTIONS",
        "currently_loaded_lang",
    )
    preg_fields = {
        name: getattr(pregnancy, name)
        for name in preg_names
        if hasattr(pregnancy, name)
    }
    for value in preg_fields.values():
        graph.visit(value)
    counter = copy(owner.id_iter)
    rng_before = rng.getstate()
    native_before = random.getstate()
    moment = (clan.age, dict(getattr(clan, "_ww_weekly_clock", {})))
    had_marker = hasattr(game, "_ww_birth_transaction")
    old_marker = getattr(game, "_ww_birth_transaction", None)
    game._ww_birth_transaction = True
    try:
        yield
        if (
            game.clan is not clan
            or (clan.age, getattr(clan, "_ww_weekly_clock", {})) != moment
        ):
            raise ValueError("The active game changed during childbirth")
    except BaseException:
        graph.restore()
        game.clan = clan
        for name, value in class_fields.items():
            setattr(owner, name, value)
        owner.id_iter = counter
        Inheritance.all_inheritances = inheritance_registry
        for name in list(vars(game)):
            if (
                name.startswith("_ww_")
                and name not in game_fields
                and name != "_ww_birth_transaction"
            ):
                delattr(game, name)
        for name, value in game_fields.items():
            setattr(game, name, value)
        for name in preg_names:
            if name in preg_fields:
                setattr(pregnancy, name, preg_fields[name])
            elif hasattr(pregnancy, name):
                delattr(pregnancy, name)
        rng.setstate(rng_before)
        random.setstate(native_before)
        raise
    finally:
        if had_marker:
            game._ww_birth_transaction = old_marker
        else:
            delattr(game, "_ww_birth_transaction")
