from dataclasses import dataclass
import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group


BINDING = "_ww_personal_patrol_actors"
RECEIPT = "_ww_personal_patrol_result"


def require(value, message):
    if not value:
        raise ValueError(message)


def category():
    from scripts.game_structure.game.switches import Switch, switch_get_value

    return switch_get_value(Switch.patrol_category)


def clock(world):
    return Calendar.load(world.age, getattr(world, "_ww_weekly_clock", None))


@dataclass(frozen=True)
class Binding:
    world: object
    player: object
    owner: object
    runtime: object
    selected: frozenset
    clock: object
    category: str
    group: str
    cats: tuple
    trainees: tuple


def _available(cat, binding):
    return (
        not cat.dead
        and not getattr(cat, "faded", False)
        and bool(cat.in_camp)
        and not cat.not_working()
        and current_group(cat, binding.world) == binding.group
    )


def _eligible(binding):
    cats = binding.cats
    require(
        current_group(binding.player, binding.world) == binding.group,
        "The player’s current Clan changed before this patrol.",
    )
    require(
        all(_available(cat, binding) for cat in cats),
        "A selected patrol cat is no longer available in this Clan.",
    )
    if binding.category == "date":
        require(
            all(cat.moons >= 14 for cat in cats)
            and cats[0].is_dateable(cats[1])
            and cats[1].is_dateable(cats[0]),
            "These cats are no longer eligible for a date together.",
        )
    else:
        require(
            all(cat.moons >= 6 for cat in cats) and cats[0].joined_df,
            "Choose an available Dark Forest member to lead this patrol.",
        )
        require(
            tuple(cat for cat in cats if cat.joined_df) == binding.trainees,
            "The selected Dark Forest membership changed.",
        )
        require(
            all(
                not (cat.history.beginning or {}).get("brook_soul_lost") for cat in cats
            ),
            "A selected cat can no longer visit the Dark Forest.",
        )


def activity_spent(cat, game, kind):
    if kind == "date":
        return cat.ID in game.dated_cats
    from .patrol_authority import provider

    night_error = provider(game, "time-slot-error")
    player = cat is game.clan.your_cat
    if night_error is not None:
        # The player has a separate native Dark Forest receipt. NPC legacy
        # records without a time still need the conservative field check.
        return bool(night_error(cat, "night", game, include_field=not player))
    return not player and cat.ID in game.patrolled


def preview(game, owner, cats, patrol_category, *, check_activity=True):

    require(patrol_category in ("date", "df"), "Choose a date or Dark Forest outing.")
    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn before choosing a patrol.",
    )
    world = game.clan
    player = world.your_cat
    cats = tuple(cats)
    group = current_group(player, world)
    require(
        group is not None and player is not None,
        "Choose cats from the player’s current Clan.",
    )
    require(
        (len(cats) == 2 if patrol_category == "date" else 1 <= len(cats) <= 2)
        and all(
            isinstance(getattr(cat, "ID", None), str)
            and owner.all_cats.get(cat.ID) is cat
            for cat in cats
        )
        and len({cat.ID for cat in cats}) == len(cats)
        and all(cat is not player for cat in cats),
        "Choose distinct registered Clan cats for an NPC patrol.",
    )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    binding = Binding(
        world,
        player,
        owner,
        runtime,
        frozenset(runtime.selected) if runtime is not None else frozenset(),
        clock(world),
        patrol_category,
        group,
        cats,
        tuple(cat for cat in cats if cat.joined_df) if patrol_category == "df" else (),
    )
    _eligible(binding)
    require(
        not check_activity or not any(activity_spent(cat, game, patrol_category) for cat in cats),
        "A selected cat has already used this patrol opportunity this week.",
    )
    return binding


def bind(patrol, game, owner, cats, patrol_category):

    require(
        getattr(patrol, BINDING, None) is None,
        "Choose a new patrol instead of replacing its selected cats.",
    )
    require(
        category() == patrol_category,
        "Choose the date or Dark Forest patrol category first.",
    )
    binding = preview(game, owner, cats, patrol_category)
    setattr(patrol, BINDING, binding)
    return binding


def checked(patrol, game, cats=None):
    binding = getattr(patrol, BINDING, None)
    if binding is None:
        return None
    require(isinstance(binding, Binding), "The selected patrol actors need review.")
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    require(
        game.clan is binding.world
        and game.clan.your_cat is binding.player
        and runtime is binding.runtime
        and (frozenset(runtime.selected) if runtime is not None else frozenset())
        == binding.selected
        and clock(game.clan) == binding.clock
        and category() == binding.category
        and not getattr(game, "_ww_weekly_turn_processing", False),
        "The patrol context changed; choose the cats again or reload the last save.",
    )
    team = tuple(patrol.patrol_cats if cats is None else cats)
    require(
        len(team) == len(binding.cats)
        and {id(cat) for cat in team} == {id(cat) for cat in binding.cats}
        and all(binding.owner.all_cats.get(cat.ID) is cat for cat in binding.cats),
        "The selected patrol participants changed.",
    )
    return binding


def prepare(patrol, game, cats):
    binding = checked(patrol, game, cats)
    if binding is not None:
        require(
            getattr(patrol, RECEIPT, None) is None,
            "Choose a new patrol after its outcome.",
        )
        _eligible(binding)
        require(
            not any(activity_spent(cat, game, binding.category) for cat in binding.cats),
            "A selected cat has already used this patrol opportunity this week.",
        )


def actor(patrol, game, cats=None):
    binding = checked(patrol, game, cats)
    return binding.cats[0] if binding is not None else game.clan.your_cat


def text_clan(patrol, game, native):

    if category() != "date":
        return native
    focal = actor(patrol, game)
    if not any(cat is focal for cat in getattr(patrol, "patrol_cats", ())):
        return native
    group = current_group(focal, game.clan)
    if group is None or group == "1":
        return native
    from types import SimpleNamespace
    from .clan_relations import groups

    origin = groups(game.clan)[group]
    name = getattr(origin, "displayname", None) or origin.name
    return SimpleNamespace(displayname=str(name).removesuffix("Clan"))


def text_context(patrol, game, context):

    if category() != "date" or "clan" not in context:
        return context
    return dict(context, clan=text_clan(patrol, game, context["clan"]))


def selector_actor(event, game):

    binding = checked(event, game)
    candidate = (
        binding.cats[0] if binding is not None else getattr(game.clan, "your_cat", None)
    )
    return (
        candidate
        if any(cat is candidate for cat in getattr(event, "patrol_cats", ()) or ())
        else None
    )


def training_cats(patrol, game):
    binding = checked(patrol, game)
    return binding.trainees if binding is not None else (game.clan.your_cat,)


def record_df_success(patrol, game):
    cats = training_cats(patrol, game)
    require(
        all(type(cat.df_patrols) is int and cat.df_patrols >= 0 for cat in cats),
        "Dark Forest training counts need review.",
    )
    for cat in cats:
        cat.df_patrols += 1
    binding = checked(patrol, game)
    if binding is not None and "echoes-and-embers" not in binding.selected:
        for cat in cats:
            if cat.df_patrols >= 5:
                cat.graduated_df = True


def player_route(patrol, game):
    return checked(patrol, game) is None


def _switch_state():
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    return (
        switch_get_value(Switch.patrolled),
        switch_get_value(Switch.saved_clan),
        lambda value: switch_set_value(Switch.saved_clan, value),
    )


def _patrol_week(game):
    from integration.quarter_moon.clock import Calendar

    clan = getattr(game, "clan", None)
    if type(getattr(clan, "age", None)) is int:
        return Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)).tick


def _remember_patrol(game, patrol):
    identifier = getattr(getattr(patrol, "patrol_event", None), "patrol_id", None)
    if not identifier:
        return
    week = _patrol_week(game)
    if week is None:
        return
    history = getattr(game.clan, "_ww_recent_patrols", {})
    recent = {key: tick for key, tick in history.items() if 0 <= week - tick < 4}
    recent[identifier] = week
    game.clan._ww_recent_patrols = recent


def varied_patrols(game, patrol, pools):
    """Keep the original odds within each pool of equally recent patrols."""
    recent = getattr(getattr(game, "clan", None), "_ww_recent_patrols", None)
    if not recent or getattr(patrol, "debug_patrol", False):
        return pools
    week = _patrol_week(game)
    if week is None:
        return pools

    def age(event):
        elapsed = week - recent.get(getattr(event, "patrol_id", None), week - 4)
        return elapsed if 0 <= elapsed < 4 else 4

    def prefer(pool):
        # When every route is familiar, the oldest one is still playable.
        oldest = max(map(age, pool), default=0)
        return [event for event in pool if age(event) == oldest]

    return tuple(prefer(pool) for pool in pools)


def setup(patrol, game, native, cats, kind):

    binding = checked(patrol, game, cats)
    if binding is None:
        result = native(cats, kind)
        _remember_patrol(game, patrol)
        return result
    prepare(patrol, game, cats)
    attributes = dict(vars(patrol))
    containers = [
        (value, value.copy())
        for value in attributes.values()
        if isinstance(value, (list, dict, set))
    ]
    slots, saved, set_saved = _switch_state()
    external = (game.patrolled, game.dated_cats, type(patrol).used_patrols, slots)
    external_snapshots = [(value, list(value)) for value in external]
    rng = random.getstate()
    try:
        result = native(cats, kind)
        checked(patrol, game)
        if binding.category == "df":
            game.patrolled.extend(
                cat.ID for cat in binding.cats if cat.ID not in game.patrolled
            )
        require(
            all(
                cat.ID
                in (game.dated_cats if binding.category == "date" else game.patrolled)
                for cat in binding.cats
            ),
            "The selected cats did not receive their weekly patrol record.",
        )
        require(
            slots == external_snapshots[-1][1],
            "NPC dispatch changed the player’s patrol opportunities.",
        )
        set_saved(False)
        _remember_patrol(game, patrol)
        return result
    except BaseException:
        for value, original in (*containers, *external_snapshots):
            if isinstance(value, list):
                value[:] = original
            else:
                value.clear()
                value.update(original)
        vars(patrol).clear()
        vars(patrol).update(attributes)
        game.patrolled, game.dated_cats = external[:2]
        random.setstate(rng)
        set_saved(saved)
        raise


def execute(patrol, game, native, antagonize=False, chosen_lifegen_cats=()):

    binding = checked(patrol, game)
    if binding is None:
        result = native(antagonize, chosen_lifegen_cats)
        if getattr(getattr(patrol, "patrol_event", None), "_ww_twoleg_search_cat", None):
            from .kittypet_search import encountered

            encountered(patrol, game)
        return result
    stamp = (
        id(patrol.patrol_event),
        antagonize,
        tuple(id(cat) for cat in chosen_lifegen_cats),
    )
    receipt = getattr(patrol, RECEIPT, None)
    if receipt is not None:
        require(
            receipt["stamp"] == stamp,
            "The patrol outcome belongs to a different choice.",
        )
        require(
            receipt["state"] in ("pending", "done"),
            "The native patrol was interrupted; reload the last save before continuing.",
        )
        if receipt["state"] == "done":
            return receipt["result"]
    else:
        _eligible(binding)
        receipt = dict(stamp=stamp, state="executing")
        setattr(patrol, RECEIPT, receipt)
    try:
        result = native(antagonize, chosen_lifegen_cats)
        checked(patrol, game)
        receipt.update(state="done", result=result)
        return result
    except BaseException:
        training = getattr(patrol, "_ww_embers_training_result", None)
        receipt["state"] = (
            "pending"
            if binding.category == "df"
            and isinstance(training, dict)
            and training.get("state") == "pending"
            else "failed"
        )
        raise
