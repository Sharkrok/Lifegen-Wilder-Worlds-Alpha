from contextvars import ContextVar
from copy import deepcopy
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.role_management import ceremony_clan
from . import records
from .availability import journey_group

_restoring = ContextVar("silverpelt_ceremony_restoration", default=None)


def blocked(owner, game, cat=None):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected:
        return False
    clan = getattr(game, "clan", None)
    if clan is None:
        return False
    state = records.read(owner.all_cats_list, str(clan.name), clan.age)
    active = state["active"] or {}
    return bool(active.get("contact_blocked")) and journey_group(
        clan, active
    ) == current_group(clan.your_cat if cat is None else cat, clan)


def defer(cat, owner, game, *, set_saved=None):
    if _restoring.get() == (
        cat,
        game.clan,
        getattr(game, "_wilder_worlds_runtime", None),
    ):
        return False
    if current_group(cat, game.clan) is None or not blocked(owner, game, cat):
        return False
    records.require(
        owner.all_cats.get(cat.ID) is cat, "The waiting leader identity changed"
    )
    beginning = deepcopy(records.beginning(cat))
    beginning["brook_prophecy_pending_lives"] = True
    cat.history.beginning = beginning
    cat.history.lead_ceremony = (
        str(cat.name)
        + " finds the sacred place silent. The ceremony must wait until a true path to StarClan is restored."
    )
    if set_saved is None:
        from scripts.game_structure.game.switches import Switch, switch_set_value

        set_saved = lambda value: switch_set_value(Switch.saved_clan, value)
    set_saved(False)
    return True


def initial_lives(cat, clan, owner, game):
    if (
        current_group(cat, game.clan) is not None
        and clan is ceremony_clan(cat, game.clan)
        and records.beginning(cat).get("brook_prophecy_pending_lives") is True
        and blocked(owner, game, cat)
    ):
        return 1
    return 9


def restore(cat, game, *, owner=None):

    if cat is None or current_group(cat, game.clan) is None:
        return False
    if owner is None:
        from scripts.cat.cats import Cat

        owner = Cat
    if official(owner, game.clan, current_group(cat, game.clan), "leader") is not cat:
        return False
    if records.beginning(cat).get("brook_prophecy_pending_lives") is not True:
        return False
    from wilder_worlds_core.leader_lives import counter

    lives = counter(cat, game)
    records.require(
        lives.authority() in ("home", current_group(cat, game.clan))
        and type(lives.remaining) is int
        and 0 <= lives.remaining <= 9,
        "The waiting leader life authority needs review",
    )
    token = _restoring.set((cat, game.clan, game._wilder_worlds_runtime))
    try:
        cat.generate_lead_ceremony()
    finally:
        _restoring.reset(token)
    lives.remaining = 9
    beginning = deepcopy(records.beginning(cat))
    beginning.pop("brook_prophecy_pending_lives", None)
    cat.history.beginning = beginning
    return True
