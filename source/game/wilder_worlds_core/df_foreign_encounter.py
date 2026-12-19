from html import escape

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life

MARKER = "_ww_df_foreign_victim"


def origin(cat, game):
    if cat is None:
        return None
    if not cat.dead:
        return current_group(cat, game.clan)
    group = cat.status.get_last_living_group()
    return str(group) if group is not None and str(group) in groups(game.clan) else None


def eligible(observer, victim, game):
    home, foreign = origin(observer, game), origin(victim, game)
    return (
        observer is not victim
        and home is not None
        and foreign is not None
        and home != foreign
    )


def identity(observer, victim, attacker, game):
    return "|".join(
        (
            "df-foreign-encounter",
            "df88",
            str(game.clan.age),
            str(observer.ID),
            str(victim.ID),
            str(attacker.ID),
        )
    )


def recorded(observer, victim, attacker, game):
    key = identity(observer, victim, attacker, game)
    for cat in (observer, victim, attacker):
        rows = (cat.history.beginning or {}).get("brook_life_events", ())
        if not isinstance(rows, (list, tuple)) or any(
            not isinstance(row, dict) for row in rows
        ):
            raise ValueError("The recorded Dark Forest encounter history needs review.")
        if any(row.get("key") == key for row in rows):
            return True
    return False


def affiliation(victim, game):
    group = origin(victim, game)
    if group is None:
        raise ValueError("The foreign Dark Forest victim has no recorded Clan origin.")
    label = str(groups(game.clan)[group].name)
    if not label.casefold().endswith("clan"):
        label += "Clan"
    return ("once of " if victim.dead else "of ") + label


def narration(observer, victim, attacker, game):
    target = escape(str(victim.name))
    separator = ", " if victim.dead else " "
    return (
        f"In the Dark Forest, {escape(str(attacker.name))} lashes out at {target}{separator}"
        f"{escape(affiliation(victim, game))}. Their fierce hatred of {target} has spilled "
        "into a vicious attack. Both cats halt at your appearance, watching each other warily."
    )


def remember(observer, victim, attacker, game):
    home, foreign = origin(observer, game), origin(victim, game)
    if not eligible(observer, victim, game):
        raise ValueError("The witnessed Dark Forest encounter changed Clan context.")
    separator = ", " if victim.dead else " "
    text = (
        f"In the Dark Forest, {observer.name} witnesses {attacker.name} attacking "
        f"{victim.name}{separator}{affiliation(victim, game)}. Both combatants stop when {observer.name} arrives."
    )
    now = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    actors = [observer, victim, attacker]
    brook_record_life(
        actors,
        game.clan.age,
        str(groups(game.clan)[home].name),
        "Dark Forest encounter",
        text,
        dict(
            source_event="df88",
            ww_tick=now,
            observer=str(observer.ID),
            victim=str(victim.ID),
            attacker=str(attacker.ID),
            observer_clan=home,
            victim_clan=foreign,
            victim_dead=victim.dead,
            public=False,
            known_ids=[str(cat.ID) for cat in actors],
        ),
        key=identity(observer, victim, attacker, game),
    )
