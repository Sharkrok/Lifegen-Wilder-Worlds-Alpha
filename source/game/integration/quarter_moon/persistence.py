from copy import deepcopy
from .clock import Calendar, KEY
from . import cooldowns, rewards, narrative

CAT_KEY = "ww_quarter_moon_age"


def restore_clan(clan, data):
    value = data.get(KEY)
    if KEY in data and value is None:
        raise ValueError("The saved weekly Clan clock is empty")
    clan._ww_weekly_clock = (
        Calendar.load(clan.age, value).encode() if value is not None else None
    )
    rewards.restore(clan, data)
    narrative.restore(clan, data)


def save_clan(clan, data):
    value = getattr(clan, "_ww_weekly_clock", None)
    if value is not None:
        data[KEY] = Calendar.load(clan.age, value).encode()
    return narrative.save(clan, rewards.save(clan, data))


def restore_cat(cat, data):
    value = data.get(CAT_KEY)
    if CAT_KEY in data and value is None:
        raise ValueError("The saved weekly cat age is empty")
    cat._ww_weekly_age = (
        Calendar.load(cat.moons, value).encode() if value is not None else None
    )
    cooldowns.restore(cat, data)
    rewards.restore(cat, data)
    narrative.restore(cat, data, cat=True)
    if data.get("ww_battle_faded") is True and cat.dead:
        cat.set_faded()
        cat._ww_battle_faded = True


def save_cat(cat, data):
    if getattr(cat, "_ww_battle_faded", False):
        data["ww_battle_faded"] = True
    value = getattr(cat, "_ww_weekly_age", None)
    if value is not None:
        data[CAT_KEY] = Calendar.load(cat.moons, value).encode()
    return narrative.save(cat, rewards.save(cat, cooldowns.save(cat, data)), cat=True)


def new_roster_cat(cat, clan, game, owner):

    from .native_health import enabled

    if (
        getattr(game, "clan", None) is not clan
        or getattr(game, "_ww_weekly_active_clan_id", None) != id(clan)
        or not enabled(game)
        or cat.dead
        or cat.faded
        or cat.moons < 0
        or getattr(cat, "example", False)
    ):
        return False
    if owner.all_cats.get(cat.ID) is not cat:
        raise ValueError("Weekly roster admission needs the registered cat")
    age = Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None)).encode()
    remaining, cooldown = cooldowns.next_birth(game, cat)
    if remaining != cat.birth_cooldown:
        raise ValueError("New roster cat cooldown disagrees with the weekly clock")

    cat.pronouns
    cat._ww_weekly_age = age
    cat._ww_weekly_birth_cooldown = cooldown
    return True


def advance_clock_for_checks(game, actors):

    if getattr(game, "_ww_quarter_moon_diagnostic", False) is not True:
        raise ValueError(
            "Clock-only advancement is restricted to a private diagnostic build"
        )
    return _advance_clock(game, actors)


def advance_clock(game, actors):

    from .activation import authorized

    if not authorized(game) or getattr(game, "_ww_weekly_active_clan_id", None) != id(
        game.clan
    ):
        raise ValueError("The loaded Clan has not completed weekly activation")
    return _advance_clock(game, actors)


def _advance_clock(game, actors):
    clan = game.clan
    before = getattr(clan, "_ww_weekly_clock", None)
    previous = Calendar.load(clan.age, before)
    following = previous.advance()
    plans = []
    for identifier, cat in actors.items():
        if cat.dead or cat.faded or cat.moons < 0:
            continue
        old = getattr(cat, "_ww_weekly_age", None)
        age = Calendar.load(cat.moons, old).advance()
        plans.append((identifier, cat, cat.moons, deepcopy(old), age))

    old_moon = clan.age
    try:
        clan.age = following.moon
        clan._ww_weekly_clock = following.encode()
        for _, cat, _, _, age in plans:
            cat.moons = age.moon
            cat._ww_weekly_age = age.encode()
    except Exception:
        clan.age = old_moon
        clan._ww_weekly_clock = before
        for _, cat, moons, old, _ in plans:
            cat.moons = moons
            cat._ww_weekly_age = old
        raise
    return following
