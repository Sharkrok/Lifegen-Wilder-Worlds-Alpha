from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from functools import wraps

from .residence_hunting import foreign_groups
from .residence_provisioning import outside_groups
from wilder_worlds_core.residence_resources import feeding_roster, key, patrol_scope, refresh_food

_AUTONOMOUS = ContextVar("ww_background_feeding", default=False)
_BACKGROUND_SETTINGS = dict(
    auto_feed=True,
    ration_prey=False,
    sick_injured_first=False,
    hunter_first=False,
    youngest_first=False,
    oldest_first=False,
    hungriest_first=True,
    experience_first=False,
    high_rank=False,
)


@contextmanager
def policy(background):
    token = _AUTONOMOUS.set(background)
    try:
        yield
    finally:
        _AUTONOMOUS.reset(token)


def settings_reader(native):

    @wraps(native)
    def read(name, *args, **kwargs):
        if _AUTONOMOUS.get() and name in _BACKGROUND_SETTINGS:
            return _BACKGROUND_SETTINGS[name]
        return native(name, *args, **kwargs)

    return read


def groups(owner, game):
    living = {
        identifier: cat
        for identifier, cat in owner.all_cats.items()
        if not cat.dead and not getattr(cat, "faded", False)
    }
    if any(identifier != cat.ID for identifier, cat in living.items()):
        raise ValueError("Feeding requires registered resident identities.")
    home = [cat for cat in living.values() if cat.status.group == "player_clan"]
    if any(cat.status.group_ID != "1" for cat in home):
        raise ValueError("Home feeding residence needs review.")
    rows = [(dict(category="clangen"), home)] if home else []
    for identifier, residents in foreign_groups(owner, game):
        rows.append(
            (
                dict(
                    category="lifegen",
                    residence=dict(
                        kind="foreign", group=identifier, group_type="other_clan"
                    ),
                ),
                residents,
            )
        )
    rows.extend(outside_groups(owner, game))
    partition = getattr(game, "_ww_journey_feeding_rows", None)
    if partition is not None:
        rows = partition(rows)
    assigned = [cat.ID for context, residents in rows for cat in residents]
    if len(assigned) != len(set(assigned)) or set(assigned) != set(living):
        raise ValueError("Each living cat needs exactly one feeding residence.")
    return rows


@contextmanager
def presentation(game, visible):

    if visible:
        yield
        return
    saved = {
        name: getattr(game, name)
        for name in ("freshkill_event_list", "cur_events_list")
    }
    try:
        for name in saved:
            setattr(game, name, [])
        yield
    finally:
        for name, events in saved.items():
            setattr(game, name, events)


def _each_residence(game, rows, visit):
    # The rows already account for every living cat. Use each group's own
    # roster, then put the player's food display back once the round is over.
    current = key(game)
    try:
        for context, residents in rows:
            with patrol_scope(context):
                with feeding_roster(residents):
                    refresh_food(game)
                visible = key(game) == current
                with presentation(game, visible):
                    visit(residents, visible)
    finally:
        refresh_food(game)


def first_share(pile, residents, game):
    """Serve Clan dependents once, leaving manual meals and outsider groups alone."""
    from wilder_worlds_core.warrior_code import keeps

    from .food_customs import competing_shares, dependent, relies_on_others

    if pile.is_manual_feeding:
        return
    nursing = {kit.ID for kit in pile.fed_kits}
    carers = {cat.ID for cat in pile.queens}
    if not keeps(game.clan, "feed"):
        competing_shares(pile, residents, game, nursing, carers)
        return
    priority = [cat for cat in residents
                if not cat.status.is_outsider and cat.ID not in nursing and dependent(cat, carers)]
    if priority:
        # The ordinary feeder records each recipient in already_fed. Its later
        # tactics still decide how the remainder of this pile is shared.
        # When hunger itself makes every hunter ill, the nursery and elders
        # still need a head start. A critically ill adult can catch up.
        priority.sort(key=lambda cat: pile.nutrition_info[cat.ID].percentage
                      - (32 if relies_on_others(cat, carers) else 0))
        pile._feed_group(priority)


def feed(native, game, rows):
    from .food_customs import before_meal, after_meal

    def serve(residents, visible):
        with policy(not visible), feeding_roster(residents):
            before = before_meal(game, residents, visible)
            native(game, {cat.ID: cat for cat in residents}, age_prey=False)
            after_meal(game, residents, before, visible)

    membership = getattr(game, "_ww_journey_membership_scope", nullcontext)
    from wilder_worlds_core.read_queries import scope

    # Each residence checks the same schedule for carers who are away.
    with membership(), scope(game):
        _each_residence(game, rows, serve)


def nutrients(game, owner, handler):
    if not getattr(game, "_ww_weekly_turn_processing", False) or not getattr(
        game, "_ww_weekly_nutrition_processing", False
    ):
        raise ValueError("Nutrition conditions require the weekly nutrition phase.")
    pile = game.clan.freshkill_pile
    if pile is None or game.clan.game_mode not in ("expanded", "cruel season"):
        return

    def check_health(residents, visible):
        for cat in residents:
            if not cat.dead and not getattr(cat, "faded", False):
                handler(cat, pile.nutrition_info)

    _each_residence(game, groups(owner, game), check_health)
