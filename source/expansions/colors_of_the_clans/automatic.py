from copy import deepcopy
from functools import wraps
from hashlib import sha256
import json, random
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.services import history_beginning
from . import automatic_plan as model, coat, migration
from .births import KEY, _gene_history, expanded_newborn, validate_parents
from .genetics import GeneticsError, validate

FIELD = "ww_automatic_genetics_world"
BUILD = "_ww_genetics_building_world"


def cats(owner):
    return [
        cat
        for cat in owner.all_cats.values()
        if not getattr(cat, "faded", False) and not getattr(cat, "example", False)
    ]


def marker(clan, values):
    saved = getattr(clan, FIELD, None)
    if saved is not None:
        if (
            not isinstance(saved, dict)
            or type(saved.get("schema")) is not int
            or saved["schema"] != 1
            or saved.get("model") != coat.PATTERN_MODEL
            or not isinstance(saved.get("seed"), str)
        ):
            raise GeneticsError(
                "Unsupported automatic-genetics state; the saved data has been preserved."
            )
        return deepcopy(saved)
    rows = sorted(
        (
            str(cat.ID),
            getattr(cat, "gender", None),
            cat.parent1,
            cat.parent2,
            *(
                getattr(cat.pelt, key, None)
                for key in (
                    "name",
                    "colour",
                    "length",
                    "white_patches",
                    "points",
                    "tortie_colour",
                    "tortie_base",
                    "tortie_pattern",
                )
            ),
        )
        for cat in values
    )
    digest = sha256(
        json.dumps(
            [str(clan.name), rows], ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()
    return dict(schema=1, model=coat.PATTERN_MODEL, seed="world-genes-v1|" + digest)


def initialize(clan, owner, *, scope=None, exclude=()):
    values = [cat for cat in cats(owner) if cat.ID not in exclude]
    state = marker(clan, values)
    if scope is not None:
        mapping = {str(cat.ID): cat for cat in values}
        selected = set(map(str, scope))
        keys = {
            key
            for group in migration.components(mapping)
            if selected.intersection(group)
            for key in group
        }
        values = [cat for cat in values if str(cat.ID) in keys]
    records = model.plan(values, state["seed"])
    graph = Graph()
    graph.object(clan)
    mapping = {str(cat.ID): cat for cat in values}
    for key, record in records.items():
        validate(record)
        graph.object(mapping[key].history)
    try:
        for key, record in records.items():
            history_beginning(mapping[key])[KEY] = deepcopy(record)
        setattr(clan, FIELD, state)
    except BaseException:
        graph.restore()
        raise
    return len(records)


def new_cat(cat, game, owner, *, pelt_provided=False):
    world = getattr(game, "clan", None)
    if (
        world is None
        or getattr(game, BUILD, None) is not None
        or getattr(world, FIELD, None) is None
        or getattr(cat, "faded", False)
        or getattr(cat, "example", False)
    ):
        return False
    if KEY in _gene_history(cat):
        validate(_gene_history(cat)[KEY])
        return False
    if owner.all_cats.get(str(cat.ID)) is not cat:
        raise GeneticsError("New-cat genes need the registered native cat.")
    state = marker(world, cats(owner))
    ids = [cat.parent1, cat.parent2]
    parents = [owner.fetch_cat(i) if i is not None else None for i in ids]

    validate_parents(ids, owner)
    graph = Graph()
    graph.object(cat)
    graph.object(cat.pelt)
    graph.object(cat.history)
    graph.object(world)
    missing = [
        parent.ID for parent in parents if parent is not None and model.needs(parent)
    ]
    if missing:
        for relative in cats(owner):
            graph.object(relative.history)
    try:
        if missing:
            initialize(world, owner, scope=missing, exclude=(cat.ID,))
        if (
            any(i is not None for i in ids)
            and not pelt_provided
            and getattr(cat, "gender", None) in ("female", "male")
        ):
            rng = random.Random(state["seed"] + "|new-cat|" + str(cat.ID))
            return expanded_newborn(cat, parents, ids, history_beginning(cat), rng)
        records = (
            model.plan([cat], state["seed"] + "|new-cat|" + str(cat.ID))
            if not any(i is not None for i in ids)
            else None
        )
        if records is None:
            initialize(world, owner, scope=(cat.ID,))
        else:
            for key, record in records.items():
                history_beginning(cat)[KEY] = deepcopy(record)
        return KEY in _gene_history(cat)
    except BaseException:
        graph.restore()
        raise


def save_state(clan, data):
    if getattr(clan, FIELD, None) is not None:
        data[FIELD] = deepcopy(getattr(clan, FIELD))


def restore_state(clan, data):
    if FIELD in data:
        setattr(clan, FIELD, deepcopy(data[FIELD]))


def prepare_initial_family(cat):

    from wilder_worlds_core.initial_parentage import read

    row = read(cat)
    if row is None or row["state"] != "prepared" or cat.moons not in (-1, 0):
        raise GeneticsError(
            "Only a newly selected starting family may replace a provisional gene seed."
        )
    prepare_family_seed(
        cat, "ww_initial_genetics_seed", "automatic_preview_before_starting_family"
    )


def prepare_roster_family(cat):
    from wilder_worlds_core.starting_families import read, ACTIVE

    row = read(cat)
    if row is None or ACTIVE.get() is None:
        raise GeneticsError(
            "Only native initial household generation may replace a provisional roster gene seed."
        )
    prepare_family_seed(
        cat, "ww_starting_genetics_seed", "automatic_preview_before_starting_household"
    )


def prepare_family_seed(cat, archive, reason):

    beginning = _gene_history(cat)
    record = beginning.get(KEY)
    if record is None:
        return
    validate(record)
    if record.get("biological_parents") == [cat.parent1, cat.parent2]:
        return
    marker = record.get(model.META)
    if (
        record.get("biological_parents") != [None, None]
        or not isinstance(marker, dict)
        or marker.get("schema") != 1
    ):
        raise GeneticsError(
            "The existing gene record has a different family source; it has been preserved."
        )
    archived = dict(schema=1, reason=reason, record=deepcopy(record))
    if archive in beginning and beginning[archive] != archived:
        raise GeneticsError(
            "An earlier provisional gene record has been preserved for review."
        )
    history_beginning(cat)[archive] = archived
    beginning.pop(KEY)


def install_clan(cls, game, owner):
    if getattr(cls, "_ww_automatic_genes", False):
        return
    native_create, native_load = cls.create_clan, cls.load_clan_json

    @wraps(native_create)
    def create(clan, *args, **kwargs):
        had = hasattr(game, BUILD)
        previous = getattr(game, BUILD, None)
        setattr(game, BUILD, id(clan))
        try:
            from wilder_worlds_core.services import register_optional_callbacks

            register_optional_callbacks(
                game,
                {
                    "native.initial_family.genes-selected": prepare_initial_family,
                    "native.starting_family.genes-selected": prepare_roster_family,
                },
            )
            return native_create(clan, *args, **kwargs)
        finally:
            if had:
                setattr(game, BUILD, previous)
            else:
                delattr(game, BUILD)

    @wraps(native_load)
    def load(clan, *args, **kwargs):
        result = native_load(clan, *args, **kwargs)
        if getattr(game, "clan", None) is not None:
            changed = initialize(game.clan, owner)
            if changed:
                from scripts.game_structure.game.switches import (
                    Switch,
                    switch_set_value,
                )

                switch_set_value(Switch.saved_clan, False)
        return result

    cls.create_clan, cls.load_clan_json = create, load
    cls._ww_automatic_genes = True
