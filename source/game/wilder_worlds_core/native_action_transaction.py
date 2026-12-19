from contextlib import contextmanager
from copy import deepcopy
from .object_graph import Graph
import random as native_random
import sys


@contextmanager
def atomic(game, cats, *, rng, graph=None):

    if getattr(game, "_ww_joining_transaction", False):
        raise ValueError("A joining-trial transaction is already active")
    clan = game.clan
    cats = list(cats)
    unique = {}
    for cat in cats:
        if cat is None or not isinstance(cat.ID, str) or not cat.ID:
            raise ValueError(
                "Joining-trial rollback needs registered participant identities"
            )
        if cat.ID in unique and unique[cat.ID] is not cat:
            raise ValueError("Conflicting joining-trial participant objects")
        unique[cat.ID] = cat

    switches = sys.modules.get("scripts.game_structure.game.switches")
    saved_switch = None
    if (
        switches is not None
        and hasattr(switches, "Switch")
        and hasattr(switches.Switch, "saved_clan")
        and hasattr(switches, "switch_get_value")
        and hasattr(switches, "switch_set_value")
    ):
        saved_switch = (switches, switches.switch_get_value(switches.Switch.saved_clan))
    random_state = rng.getstate()

    native_random_state = native_random.getstate()
    moment = (clan.age, deepcopy(getattr(clan, "_ww_weekly_clock", None)))
    snapshots = []
    relation_graph = Graph() if graph is None else graph
    for cat in unique.values():
        history = cat.history
        relation_graph.object(history)
        relations = dict(cat.relationships)
        for relation in relations.values():
            relation_graph.object(relation)
        snapshots.append(
            (
                cat,
                history,
                history.beginning,
                relations,
                {
                    name: (hasattr(cat, name), deepcopy(getattr(cat, name, None)))
                    for name in ("injuries", "illnesses", "also_got")
                },
            )
        )
    resources = []
    for name, fields in (
        ("herb_supply", ("_storage_groups", "_collected_groups", "log")),
        ("freshkill_pile", ("pile", "total_amount", "needed_prey")),
    ):
        resource = getattr(clan, name, None)
        if resource is not None:
            values = {
                field: deepcopy(getattr(resource, field))
                for field in fields
                if hasattr(resource, field)
            }
            if name == "freshkill_pile" and hasattr(resource, "living_cats"):
                values["living_cats"] = resource.living_cats
            resources.append((resource, values))
    events = [
        (getattr(game, name), list(getattr(game, name)))
        for name in ("cur_events_list", "herb_events_list")
    ]
    had_marker = hasattr(game, "_ww_joining_transaction")
    old_marker = getattr(game, "_ww_joining_transaction", None)
    game._ww_joining_transaction = True
    try:
        yield
        if (
            game.clan is not clan
            or (clan.age, getattr(clan, "_ww_weekly_clock", None)) != moment
        ):
            raise ValueError("The active game changed during a joining-trial action")
    except BaseException:
        relation_graph.restore()
        for cat, history, beginning, relations, fields in reversed(snapshots):
            history.beginning = beginning
            cat.relationships.clear()
            cat.relationships.update(relations)
            for name, (existed, value) in fields.items():
                if existed:
                    setattr(cat, name, value)
                elif hasattr(cat, name):
                    delattr(cat, name)
        for resource, values in resources:
            for name, value in values.items():
                setattr(resource, name, value)
        for target, values in events:
            target[:] = values
        rng.setstate(random_state)
        native_random.setstate(native_random_state)
        if saved_switch is not None and game.clan is clan:
            module, value = saved_switch
            module.switch_set_value(module.Switch.saved_clan, value)
        raise
    finally:
        if had_marker:
            game._ww_joining_transaction = old_marker
        else:
            delattr(game, "_ww_joining_transaction")
