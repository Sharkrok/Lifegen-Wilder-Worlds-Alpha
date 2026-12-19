from .death_episodes import GRIEF, saved, token
from .services import optional_callback

GRIEF_HISTORY = "ww_dialogue_grief"
RETURNS = "ww_dialogue_revivals"


def integer(value):
    return type(value) is int and value >= 0


def tick(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def available(cat, owner):
    beginning = cat.history.beginning
    return (
        owner.all_cats.get(str(cat.ID)) is cat
        and not cat.faded
        and (beginning is None or isinstance(beginning, dict))
        and not (beginning or {}).get("brook_soul_lost")
    )


def episode(cat, game):
    row = saved(cat)
    if (
        row is None
        or row["serial"] < 1
        or not integer(row.get("tick"))
        or row["tick"] > tick(game)
    ):
        return None
    return token(cat), row["tick"]


def active_grief(mourner, game):
    row = mourner.illnesses.get("grief stricken")
    if (
        not isinstance(row, dict)
        or not integer(row.get("moon_start"))
        or row["moon_start"] > game.clan.age
    ):
        return None
    return row


def condition(mourner, cause, death, game):
    row = active_grief(mourner, game)
    return (
        row
        if row is not None
        and row.get("grief_cat") == str(cause.ID)
        and row.get(GRIEF) == death[0]
        else None
    )


def append(cat, key, row):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return
    rows = (beginning or {}).get(key, [])
    if not isinstance(rows, list):
        return
    if beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[key] = [*rows, row]


def record_grief(mourner, cause, owner, game):

    try:
        if (
            game.clan is None
            or cause is mourner
            or cause is None
            or not available(cause, owner)
            or not available(mourner, owner)
            or not cause.dead
            or mourner.dead
        ):
            return
        death = episode(cause, game)
        row = condition(mourner, cause, death, game) if death else None
        if row is None:
            return
        knows = optional_callback(game, "native.death.known_episode")

        if knows is not None and not knows(mourner, cause, death[0]):
            return
        now = tick(game)
        if not death[1] <= now or now // 4 != row["moon_start"]:
            return
        append(
            mourner,
            GRIEF_HISTORY,
            dict(
                schema=1,
                cause=str(cause.ID),
                episode=death[0],
                death_tick=death[1],
                acquired_tick=now,
                moon_start=row["moon_start"],
                knowledge_checked=True,
            ),
        )
    except (AttributeError, KeyError, TypeError, ValueError, OSError):
        return


def prepare_return(cat, owner, game):
    try:
        if (
            game.clan is None
            or not available(cat, owner)
            or not cat.dead
            or not integer(cat.revives)
        ):
            return None
        death = episode(cat, game)
        return (game.clan, death, cat.revives, tick(game)) if death else None
    except (AttributeError, KeyError, TypeError, ValueError, OSError):
        return None


def record_return(cat, context, owner, game):

    if context is None:
        return
    try:
        clan, death, previous, start = context
        if (
            game.clan is not clan
            or not available(cat, owner)
            or cat.dead
            or type(cat.revives) is not int
            or cat.revives != previous + 1
            or episode(cat, game) != death
            or tick(game) < start
        ):
            return
        append(
            cat,
            RETURNS,
            dict(
                schema=1,
                cause=str(cat.ID),
                episode=death[0],
                death_tick=death[1],
                revived_tick=tick(game),
                revives=cat.revives,
            ),
        )
    except (AttributeError, KeyError, TypeError, ValueError, OSError):
        return


def acquisitions(mourner, cause, death, illness, game):
    now = tick(game)
    rows = (mourner.history.beginning or {}).get(GRIEF_HISTORY, [])
    if not isinstance(rows, list):
        return []
    primary = condition(mourner, cause, death, game) is not None
    result = [
        row["acquired_tick"]
        for row in rows
        if primary
        and isinstance(row, dict)
        and type(row.get("schema")) is int
        and row["schema"] == 1
        and row.get("cause") == str(cause.ID)
        and row.get("episode") == death[0]
        and type(row.get("death_tick")) is int
        and row["death_tick"] == death[1]
        and row.get("knowledge_checked") is True
        and type(row.get("moon_start")) is int
        and row["moon_start"] == illness["moon_start"]
        and integer(row.get("acquired_tick"))
        and death[1] <= row["acquired_tick"] <= now
        and row["acquired_tick"] // 4 == illness["moon_start"]
    ]

    modern = (mourner.history.beginning or {}).get("ww_grief_episodes", [])
    if isinstance(modern, list):
        result.extend(
            row["tick"]
            for row in modern
            if isinstance(row, dict)
            and type(row.get("schema")) is int
            and row["schema"] == 1
            and row.get("cause") == str(cause.ID)
            and row.get("episode") == death[0]
            and type(row.get("occurrence")) is int
            and row["occurrence"] >= 1
            and type(row.get("moon_start")) is int
            and integer(row.get("tick"))
            and death[1] <= row["tick"] <= now
            and row["tick"] // 4 == row["moon_start"]
            and (
                primary
                and row["moon_start"] == illness["moon_start"]
                or row.get("kind") == "additional_loss"
                and row["moon_start"] >= illness["moon_start"]
            )
            and isinstance(row.get("known_by"), list)
            and str(mourner.ID) in row["known_by"]
        )
    return result


def matches(cause, mourner, owner, game):

    try:
        if (
            game.clan is None
            or cause is mourner
            or cause.dead
            or mourner.dead
            or not available(cause, owner)
            or not available(mourner, owner)
            or not integer(cause.revives)
            or cause.revives < 1
        ):
            return False
        death = episode(cause, game)
        illness = active_grief(mourner, game) if death else None
        if illness is None:
            return False
        acquired = acquisitions(mourner, cause, death, illness, game)
        rows = (cause.history.beginning or {}).get(RETURNS, [])
        if not acquired or not isinstance(rows, list):
            return False
        now = tick(game)
        return any(
            isinstance(row, dict)
            and type(row.get("schema")) is int
            and row["schema"] == 1
            and row.get("cause") == str(cause.ID)
            and row.get("episode") == death[0]
            and type(row.get("death_tick")) is int
            and row["death_tick"] == death[1]
            and type(row.get("revives")) is int
            and row["revives"] == cause.revives
            and integer(row.get("revived_tick"))
            and death[1] <= row["revived_tick"] <= now
            and any(when <= row["revived_tick"] for when in acquired)
            for row in rows
        )
    except (AttributeError, KeyError, TypeError, ValueError, OSError):
        return False
