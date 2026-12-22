from contextlib import contextmanager
from dataclasses import dataclass
from integration.quarter_moon.clock import Calendar
from .records import require

KEY = "_ww_silverpelt_turn_lease"


@dataclass(frozen=True)
class _Lease:
    clan: object
    player: object
    leader: object
    runtime: object
    clock: object


def allowed(game, token):
    if not getattr(game, "_ww_weekly_turn_processing", False):
        return token is None
    return (
        isinstance(token, _Lease)
        and getattr(game, KEY, None) is token
        and game.clan is token.clan
        and game.clan.your_cat is token.player
        and getattr(game.clan, "leader", None) is token.leader
        and getattr(game, "_wilder_worlds_runtime", None) is token.runtime
        and "beneath-silverpelt" in token.runtime.selected
        and Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
        == token.clock
    )


@contextmanager
def scheduled(game):
    require(
        getattr(game, "_ww_weekly_turn_processing", False)
        and not getattr(game, "_ww_weekly_turn_failed", False)
        and not hasattr(game, KEY),
        "The prophecy turn scheduler is unavailable",
    )
    runtime = game._wilder_worlds_runtime
    require("beneath-silverpelt" in runtime.selected, "Prophecies are not selected")
    clan = game.clan
    token = _Lease(
        clan,
        clan.your_cat,
        getattr(clan, "leader", None),
        runtime,
        Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)),
    )
    setattr(game, KEY, token)
    try:
        yield token
    finally:
        delattr(game, KEY)
