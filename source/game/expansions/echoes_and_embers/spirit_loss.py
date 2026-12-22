from copy import copy, deepcopy
from dataclasses import dataclass
import random
from integration.quarter_moon.clock import Calendar
from . import mentorship
from . import spirit_loss_rules as rules

MARKER = "_ww_embers_spirit_loss"


def lost(cat):
    return (cat.history.beginning or {}).get("brook_soul_lost")


def frame(game):
    return (
        id(game.clan),
        id(game.clan.your_cat),
        id(game._wilder_worlds_runtime),
        frozenset(game._wilder_worlds_runtime.selected),
        Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)),
    )


@dataclass(frozen=True)
class Request:
    context: tuple
    cats: tuple
    links: tuple
    spirit: object
    killer: object
    group: object
    guides: tuple
    roster: tuple


def capture(spirit, killer, owner, game):
    from scripts.cat.enums import CatGroup

    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        not getattr(game, MARKER, False), "Spirit loss is already resolving"
    )
    cats = mentorship.population(owner)
    mentorship.require(
        owner.all_cats.get(getattr(spirit, "ID", None)) is spirit
        and owner.all_cats.get(getattr(killer, "ID", None)) is killer
        and spirit is not killer,
        "The spirit battle identities changed",
    )
    mentorship.require(
        spirit.dead
        and spirit.status.group in (CatGroup.DARK_FOREST, CatGroup.STARCLAN)
        and not spirit.faded
        and not lost(spirit),
        "This spirit is no longer available",
    )
    mentorship.require(
        not killer.faded and not lost(killer), "The spirit battle victor is unavailable"
    )
    return Request(
        frame(game),
        cats,
        mentorship.links(cats),
        spirit,
        killer,
        spirit.status.group_ID,
        (game.clan.demon, game.clan.instructor),
        tuple(
            (
                cat.status.group_ID,
                cat.dead,
                cat.faded,
                cat.experience,
                bool(lost(cat)),
                cat.joined_df,
                cat.graduated_df,
            )
            for cat in cats
        ),
    )


def object_state(value, memo):
    return [
        (name, original, deepcopy(original, memo))
        for name, original in vars(value).items()
    ]


def restore_object(value, state):
    vars(value).clear()
    for name, original, backup in state:
        if isinstance(original, dict):
            original.clear()
            original.update(backup)
        elif isinstance(original, list):
            original[:] = backup
        elif isinstance(original, set):
            original.clear()
            original.update(backup)
        setattr(
            value, name, original if isinstance(original, (dict, list, set)) else backup
        )


def commit(request, owner, game, *, record=None):
    from scripts.cat.enums import CatGroup
    from scripts.cat_relations.inheritance import Inheritance
    from scripts.cat.names import names
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from wilder_worlds_core.life_events import brook_record_life

    mentorship.require(
        isinstance(request, Request), "Choose the spirit battle outcome again"
    )
    mentorship.require(
        not getattr(game, MARKER, False)
        and not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the active game action to finish",
    )
    mentorship.require(
        frame(game) == request.context and mentorship.OWNER in request.context[3],
        "The spirit battle context changed",
    )
    spirit, killer = request.spirit, request.killer
    mentorship.require(
        owner.all_cats.get(spirit.ID) is spirit
        and owner.all_cats.get(killer.ID) is killer,
        "The spirit battle identities changed",
    )
    if lost(spirit):
        return False
    current = capture(spirit, killer, owner, game)
    mentorship.require(
        len(current.cats) == len(request.cats)
        and all(a is b for a, b in zip(current.cats, request.cats))
        and current.links == request.links
        and current.group == request.group
        and current.roster == request.roster
        and all(a is b for a, b in zip(current.guides, request.guides)),
        "The spirit battle participants changed",
    )
    record = record or brook_record_life
    clan = game.clan
    cats = request.cats
    histories = [cat.history for cat in cats]
    statuses = [cat.status for cat in cats]
    inheritances = list(Inheritance.all_inheritances.values())
    memo = {
        id(value): value
        for value in [clan, *cats, *histories, *statuses, *inheritances]
    }
    objects = [
        (value, object_state(value, memo))
        for value in [
            *histories,
            *statuses,
            *inheritances,
            game.starclan,
            game.dark_forest,
        ]
    ]
    flags = [
        (
            cat,
            cat.joined_df,
            cat.graduated_df,
            cat.prevent_fading,
            cat.df_mentor,
            cat.df_apprentices,
            list(cat.df_apprentices),
        )
        for cat in cats
    ]
    registries = [
        (getattr(owner, name), dict(getattr(owner, name)))
        for name in ("all_cats", "outside_cats")
    ]
    lists = [
        (getattr(owner, name), list(getattr(owner, name)))
        for name in ("all_cats_list", "ordered_cat_list")
    ]
    counter = copy(owner.id_iter)
    inheritance = dict(Inheritance.all_inheritances)
    cache = {
        name: (
            getattr(owner, name),
            list(getattr(owner, name))
            if isinstance(getattr(owner, name), list)
            else None,
        )
        for name in ("_living_clan_cache", "_living_clan_cache_len")
    }
    members = clan.clan_cats
    membership = list(members)
    guides = (clan.demon, clan.instructor)
    events = game.cur_events_list
    feed = list(events)
    prefixes = names.prefix_history
    prefix_values = list(prefixes)
    rng = random.getstate()
    saved = switch_get_value(Switch.saved_clan)
    setattr(game, MARKER, True)
    try:
        text = rules.brook_dw_soul_loss(
            spirit, killer, owner, game, CatGroup.UNKNOWN_RESIDENCE_ID, record
        )
        replace_guides(owner, game, record)
        mentorship.require(
            frame(game) == request.context, "The spirit battle context changed"
        )
        switch_set_value(Switch.saved_clan, False)
        mentorship.require(
            frame(game) == request.context, "The spirit battle context changed"
        )
        return text
    except BaseException:
        for value, state in objects:
            restore_object(value, state)
        for cat, joined, graduated, prevent, mentor, original, values in flags:
            cat.joined_df = joined
            cat.graduated_df = graduated
            cat.prevent_fading = prevent
            cat.df_mentor = mentor
            original[:] = values
            cat.df_apprentices = original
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
        Inheritance.all_inheritances.clear()
        Inheritance.all_inheritances.update(inheritance)
        prefixes[:] = prefix_values
        names.prefix_history = prefixes
        members[:] = membership
        clan.clan_cats = members
        clan.demon, clan.instructor = guides
        events[:] = feed
        if game.clan is clan:
            game.cur_events_list = events
            switch_set_value(Switch.saved_clan, saved)
        random.setstate(rng)
        raise
    finally:
        delattr(game, MARKER)


def replace_guides(owner, game, record):

    from scripts.cat.enums import CatGroup

    clan = game.clan
    guides = (clan.demon, clan.instructor)

    class GuideOwner:
        @property
        def all_cats_list(self):
            return owner.all_cats_list

        def __call__(self, **kwargs):
            from integration.quarter_moon.cooldowns import set_birth

            cat = owner(**kwargs)
            set_birth(game, cat, 0)
            cat._ww_weekly_age = Calendar(cat.moons, 0).encode()
            return cat

    rules.brook_dw_guides(
        GuideOwner(), game, CatGroup.DARK_FOREST, CatGroup.STARCLAN, record
    )
    for guide, previous, group in zip(
        (clan.demon, clan.instructor), guides, (CatGroup.DARK_FOREST, CatGroup.STARCLAN)
    ):
        if guide is not previous:
            mentorship.require(
                owner.all_cats.get(guide.ID) is guide
                and guide.dead
                and not guide.faded
                and not lost(guide)
                and guide.status.group == group,
                "The replacement guide is unavailable",
            )
            clan.add_cat(guide)
