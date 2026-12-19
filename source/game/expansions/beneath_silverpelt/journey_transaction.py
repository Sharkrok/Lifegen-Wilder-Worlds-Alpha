from contextlib import contextmanager
from copy import copy, deepcopy
import random

from .controller import MARKER, require

ABSENT = object()
CAT_FIELDS = (
    "_mentor",
    "former_mentor",
    "apprentice",
    "former_apprentices",
    "patrol_with_mentor",
    "_experience",
    "experience",
    "experience_level",
    "thought",
    "illnesses",
    "clan",
    "injuries",
    "permanent_condition",
    "also_got",
    "inheritance",
    "_ww_silverpelt_guard_serial",
)
CLAN_FIELDS = (
    "leader",
    "deputy",
    "leader_lives",
    "clan_cats",
    "med_cat_list",
    "med_cat_number",
    "medicine_cat",
    "leader_predecessors",
    "deputy_predecessors",
    "_ww_neighbor_relations",
)


def fields(obj, names, memo, *, whole=False):
    raw = vars(obj)
    return (
        obj,
        whole,
        {
            name: (
                raw.get(name, ABSENT),
                deepcopy(raw[name], memo) if name in raw else ABSENT,
            )
            for name in names
        },
    )


def restore(snapshot):
    obj, whole, values = snapshot
    raw = vars(obj)
    if whole:
        for name in set(raw) - set(values):
            del raw[name]
    for name, (original, backup) in values.items():
        if original is ABSENT:
            raw.pop(name, None)
            continue
        if isinstance(original, dict):
            original.clear()
            original.update(backup)
        elif isinstance(original, list):
            original[:] = backup
        elif isinstance(original, set):
            original.clear()
            original.update(backup)
        raw[name] = original


@contextmanager
def atomic(owner, game, rng, *, inheritance, get_saved, set_saved):
    require(not getattr(game, MARKER, False), "A prophecy action is already running")
    clan = game.clan
    cats = list(owner.all_cats_list)
    objects = [game.clan, *cats, *inheritance.all_inheritances.values()]
    for cat in cats:
        objects += [cat.history, cat.status, cat.name, *cat.relationships.values()]
        if getattr(cat, "pelt", None) is not None:
            objects.append(cat.pelt)
    objects += list(getattr(game.clan, "all_other_clans", []))
    memo = {id(value): value for value in objects}
    snapshots = []
    relations = []
    for cat in cats:
        snapshots.append(fields(cat, CAT_FIELDS, memo))
        if getattr(cat, "pelt", None) is not None:
            snapshots.append(fields(cat.pelt, ("rebuild_sprite",), memo))
        for value in (cat.history, cat.status, cat.name):
            if hasattr(value, "__dict__"):
                snapshots.append(fields(value, tuple(vars(value)), memo, whole=True))
        relation_map = cat.relationships
        relations.append((cat, relation_map, dict(relation_map)))
        for value in relation_map.values():
            snapshots.append(fields(value, tuple(vars(value)), memo, whole=True))
    snapshots.append(fields(game.clan, CLAN_FIELDS, memo))
    for other in getattr(game.clan, "all_other_clans", []):
        snapshots.append(fields(other, ("relations",), memo))
    for name, names in (
        ("herb_supply", ("_storage_groups", "_collected_groups", "log")),
        ("freshkill_pile", ("pile", "total_amount", "needed_prey", "living_cats")),
    ):
        value = getattr(game.clan, name, None)
        if value is not None:
            snapshots.append(fields(value, names, memo))
    for value in inheritance.all_inheritances.values():
        snapshots.append(fields(value, tuple(vars(value)), memo, whole=True))
    registries = [
        (getattr(owner, name), dict(getattr(owner, name)))
        for name in ("all_cats", "outside_cats")
        if hasattr(owner, name)
    ]
    registries.append(
        (inheritance.all_inheritances, dict(inheritance.all_inheritances))
    )
    lists = [
        (getattr(owner, name), list(getattr(owner, name)))
        for name in ("all_cats_list", "ordered_cat_list")
        if hasattr(owner, name)
    ]
    caches = [
        (
            name,
            hasattr(owner, name),
            getattr(owner, name, None),
            deepcopy(getattr(owner, name, None), memo),
        )
        for name in ("_living_clan_cache", "_living_clan_cache_len")
    ]
    counter = copy(owner.id_iter) if hasattr(owner, "id_iter") else None
    feeds = [
        (name, getattr(game, name), list(getattr(game, name)))
        for name in ("cur_events_list", "herb_events_list")
        if hasattr(game, name)
    ]
    saved, rng_state, native_state = get_saved(), rng.getstate(), random.getstate()
    marker_existed, marker = hasattr(game, MARKER), getattr(game, MARKER, None)
    setattr(game, MARKER, True)
    try:
        yield
    except BaseException as failure:
        errors = []
        for snapshot in reversed(snapshots):
            try:
                restore(snapshot)
            except BaseException as error:
                errors.append(error)
        for cat, original, members in relations:
            original.clear()
            original.update(members)
            cat.relationships = original
        for target, members in registries:
            target.clear()
            target.update(members)
        for target, members in lists:
            target[:] = members
        for name, existed, original, backup in caches:
            if existed:
                if isinstance(original, list):
                    original[:] = backup
                setattr(owner, name, original)
            elif hasattr(owner, name):
                delattr(owner, name)
        if counter is not None:
            owner.id_iter = counter
        for name, target, members in feeds:
            target[:] = members
            if game.clan is clan:
                setattr(game, name, target)
        rng.setstate(rng_state)
        random.setstate(native_state)
        try:
            if game.clan is clan:
                set_saved(saved)
        except BaseException as error:
            errors.append(error)
        if errors:
            raise RuntimeError(
                "Journey rollback failed; preserve this world for review"
            ) from failure
        raise
    finally:
        if marker_existed:
            setattr(game, MARKER, marker)
        else:
            delattr(game, MARKER)
