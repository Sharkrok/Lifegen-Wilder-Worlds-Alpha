from collections.abc import Mapping
from functools import wraps
from .availability import TRAVEL, journey_group, traveling, read_presence
from wilder_worlds_core.hearing_jurisdiction import current_group


def pool(cats, anchor, owner, game):
    cats = list(cats)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    clan = getattr(game, "clan", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected or clan is None:
        return cats
    active = read_presence(owner, game)["active"] or {}
    if active.get("stage") not in TRAVEL and not active.get("contact_blocked"):
        return cats
    anchor_away = traveling(anchor, clan, active)
    blocked = bool(active.get("contact_blocked")) and journey_group(
        clan, active
    ) == current_group(anchor, clan)
    return [
        cat
        for cat in cats
        if traveling(cat, clan, active) == anchor_away
        and not (blocked and cat.dead and str(cat.status.group) == "starclan")
    ]


def native_pool(cats, anchor):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game

    return pool(cats, anchor, Cat, game)


def install_outings(cls):
    if getattr(cls, "_ww_silverpelt_presence", False):
        return
    setup, proceed = cls.setup_patrol, cls.proceed_patrol

    def unavailable(cats):
        from .availability import native_away

        return any(native_away(cat) for cat in cats)

    @wraps(setup)
    def prepare(self, patrol_cats, patrol_type):
        if unavailable(patrol_cats):
            raise RuntimeError("A selected cat is away on a prophecy journey.")
        return setup(self, patrol_cats, patrol_type)

    @wraps(proceed)
    def complete(self, *args, **kwargs):
        supporting = (
            getattr(getattr(self, "patrol_event", None), "chosen_lifegen_cats", None)
            or ()
        )
        if isinstance(supporting, Mapping):
            supporting = supporting.values()
        if unavailable([*self.patrol_cats, *supporting]):
            return (
                "This outing cannot continue while a selected cat is away on a prophecy journey.",
                "",
                [],
                None,
            )
        return proceed(self, *args, **kwargs)

    cls.setup_patrol, cls.proceed_patrol = prepare, complete
    cls._ww_silverpelt_presence = True


def short_context(
    event, anchor, owner, game, *, medics=(), kits=(), check_participants=False
):

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    clan = getattr(game, "clan", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected or clan is None:
        return True
    present = pool(owner.all_cats_list, anchor, owner, game)

    def included(cat):
        return cat is not None and any(cat is value for value in present)

    if not included(anchor):
        return False
    if check_participants:
        for cat in (
            getattr(event, "random_cat", None),
            getattr(event, "victim_cat", None),
        ):
            if cat is not None and not included(cat):
                return False
    from .availability import away

    if away(anchor, owner, game) and (
        getattr(event, "supplies", None)
        or getattr(event, "new_cat_attributes", None)
        or "mass_death" in getattr(event, "sub_type", ())
    ):
        return False
    text = str(getattr(event, "text_template", getattr(event, "text", "")))
    for token, office in (("lead_name", "leader"), ("dep_name", "deputy")):
        if token in text:
            value = getattr(clan, office, None)
            cat = value if hasattr(value, "ID") else owner.fetch_cat(value)
            if not included(cat):
                return False
    if "med_name" in text and not any(included(cat) for cat in medics):
        return False
    if "kit_manipulated" in getattr(event, "tags", ()) and not any(
        included(cat) for cat in kits
    ):
        return False
    return True


def native_short_context(event, anchor, *, check_participants=False):
    from scripts.cat.cats import Cat
    from scripts.game_structure import game
    from scripts.cat.enums import CatRank
    from scripts.clan_package.get_clan_cats import find_alive_cats_with_rank

    text = str(getattr(event, "text_template", getattr(event, "text", "")))
    medics = (
        [
            Cat.fetch_cat(ident)
            for ident in find_alive_cats_with_rank(
                Cat, [CatRank.MEDICINE_CAT], working=True
            )
        ]
        if "med_name" in text
        else ()
    )
    kits = (
        [
            Cat.fetch_cat(ident)
            for ident in find_alive_cats_with_rank(Cat, [CatRank.KITTEN])
        ]
        if "kit_manipulated" in getattr(event, "tags", ())
        else ()
    )
    return short_context(
        event,
        anchor,
        Cat,
        game,
        medics=medics,
        kits=kits,
        check_participants=check_participants,
    )


def native_present_ids(ids, anchor):
    from scripts.cat.cats import Cat

    cats = [Cat.fetch_cat(ident) for ident in ids]
    return [
        cat.ID for cat in native_pool([cat for cat in cats if cat is not None], anchor)
    ]
