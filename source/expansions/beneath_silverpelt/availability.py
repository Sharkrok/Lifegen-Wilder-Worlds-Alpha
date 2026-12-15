from contextvars import ContextVar
from contextlib import contextmanager
from functools import wraps
from wilder_worlds_core.clan_relations import FOUNDING_GROUP
from wilder_worlds_core.hearing_jurisdiction import current_group, member, registered
from . import records

_rendering = ContextVar("silverpelt_sprite_cat", default=None)
_care = ContextVar("silverpelt_care_population", default=())
_food_presence = ContextVar("silverpelt_food_presence", default=None)
_presence_revision = ContextVar("silverpelt_presence_revision", default=0)

JOURNEY_CLAN = "ww_journey_clan"
TRAVEL = frozenset(("outward", "trial", "returning"))


def population(owner):
    return (
        id(owner.all_cats),
        len(owner.all_cats),
        id(owner.all_cats_list),
        len(owner.all_cats_list),
    )


def journey_group(world, arc):
    if JOURNEY_CLAN not in arc and arc.get("stage") == "calling":
        if (arc.get("quest") or {}).get("family") != "diplomacy":
            return current_group(world.your_cat, world)

    group = arc.get(JOURNEY_CLAN, FOUNDING_GROUP)
    records.require(registered(world, group), "Journey Clan is no longer registered")
    return group


def remains_with_party(cat, world, arc):
    return member(cat, journey_group(world, arc))


def traveling(cat, world, arc):
    return (
        cat is not None
        and arc.get("stage") in TRAVEL
        and str(cat.ID) in arc["party"]
        and remains_with_party(cat, world, arc)
    )


@contextmanager
def food_presence(owner, game):

    clan = game.clan
    current = records.read(owner.all_cats_list, str(clan.name), clan.age)
    token = _food_presence.set(
        (owner, clan, clan.age, current, _presence_revision.get(), population(owner))
    )
    try:
        yield current
    finally:
        _food_presence.reset(token)


def read_presence(owner, game):

    clan = game.clan
    snapshot = _food_presence.get()
    if snapshot is not None and snapshot[0] is owner and snapshot[1] is clan:
        roster = population(owner)
        if (
            snapshot[2] == clan.age
            and snapshot[4] == _presence_revision.get()
            and snapshot[5] == roster
        ):
            return snapshot[3]
        current = records.read(owner.all_cats_list, str(clan.name), clan.age)
        _food_presence.set(
            (owner, clan, clan.age, current, _presence_revision.get(), roster)
        )
        return current
    return records.read(owner.all_cats_list, str(clan.name), clan.age)


def invalidate_presence():

    _presence_revision.set(_presence_revision.get() + 1)


def batch_reads(original):

    @wraps(original)
    def choose(*args, **kwargs):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game

        clan = getattr(game, "clan", None)
        runtime = getattr(game, "_wilder_worlds_runtime", None)
        if (
            clan is None
            or runtime is None
            or "beneath-silverpelt" not in runtime.selected
        ):
            return original(*args, **kwargs)
        snapshot = _food_presence.get()
        if (
            snapshot is not None
            and snapshot[0] is Cat
            and snapshot[1] is clan
            and snapshot[2] == clan.age
        ):
            read_presence(Cat, game)
            return original(*args, **kwargs)
        with food_presence(Cat, game):
            return original(*args, **kwargs)

    return choose


def install_patrol_reads(cls):

    if cls.__dict__.get("_ww_silverpelt_departure_reads", False):
        return
    cls.get_possible_patrols = batch_reads(cls.get_possible_patrols)
    cls._ww_silverpelt_departure_reads = True


def install_roster_reads(cls):

    if cls.__dict__.get("_ww_silverpelt_roster_reads", False):
        return
    for name in (
        "open_choose_cats_screen",
        "update_cat_images_buttons",
        "update_selected_cat",
        "update_button",
    ):
        native = getattr(cls, name, None)
        if not callable(native):
            raise ValueError("Native patrol roster boundary changed: " + name)
        setattr(cls, name, batch_reads(native))
    cls._ww_silverpelt_roster_reads = True


def install_planning_reads(cls):

    if cls.__dict__.get("_ww_silverpelt_planning_reads", False):
        return
    cls.draw = batch_reads(cls.draw)
    cls._ww_silverpelt_planning_reads = True


def away(cat, owner, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    clan = getattr(game, "clan", None)
    if (
        runtime is None
        or "beneath-silverpelt" not in runtime.selected
        or clan is None
        or cat is None
        or _rendering.get() is cat
        or any(value is cat for value in _care.get())
    ):
        return False

    if owner.all_cats.get(cat.ID) is not cat:
        return False
    state = read_presence(owner, game)
    active = state["active"] or {}
    return traveling(cat, clan, active)


def native_away(cat):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return away(cat, Cat, game)


def sprite(original):

    @wraps(original)
    def render(cat, *args, **kwargs):
        token = _rendering.set(cat)
        try:
            return original(cat, *args, **kwargs)
        finally:
            _rendering.reset(token)

    return render


def physical_away(cat, owner, game):

    render_token = _rendering.set(None)
    care_token = _care.set(())
    try:
        return away(cat, owner, game)
    finally:
        _care.reset(care_token)
        _rendering.reset(render_token)
