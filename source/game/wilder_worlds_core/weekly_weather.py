from copy import deepcopy
import random

from integration.quarter_moon.clock import Calendar
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .wildlife_habitats import profile

KEY = "ww_weekly_weather"
KINDS = frozenset(("fair", "cloud", "rain", "snow", "freeze"))
WINDS = frozenset(("calm", "breeze", "gusts"))
SEASONS = frozenset(("newleaf", "greenleaf", "leaf-fall", "leaf-bare"))
GROUND = {
    "rain": ("Rainfall", "wet"),
    "snow": ("Snowfall", "snow"),
    "freeze": ("Freezing weather", "frozen"),
}
TEXT = {
    "fair": "Dry weather leaves the paths clear this week.",
    "cloud": "Clouds hang over the territory this week, with little rain.",
    "rain": "Rain soaks the territory this week, leaving the exposed ground wet.",
    "snow": "Snow covers the territory this week, and the ground stays frozen beneath it.",
    "freeze": "Freezing weather persists this week. Exposed puddles stay iced over and the ground is hard underpaw.",
}


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def _book(game):
    book = getattr(game.clan, "_ww_journal", None)
    if book is None or not isinstance(book.extra, dict) or getattr(book, "error", ""):
        raise ValueError(
            "The weekly weather record is unavailable. Reload your last save."
        )
    return book


def read(game):

    book = getattr(game.clan, "_ww_journal", None)
    if book is None:
        return None
    if not isinstance(book.extra, dict) or getattr(book, "error", ""):
        raise ValueError(
            "The weekly weather record is unavailable. Reload your last save."
        )
    value = book.extra.get(KEY)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "tick", "groups"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or type(value["tick"]) is not int
        or not 0 <= value["tick"] <= tick(game)
        or not isinstance(value["groups"], dict)
    ):
        raise ValueError(
            "The saved weekly weather needs review. Its original record has been preserved."
        )
    for group, row in value["groups"].items():
        if (
            not isinstance(group, str)
            or not group
            or not isinstance(row, dict)
            or set(row)
            not in (
                {"group", "tick", "season", "biome", "camp", "kind"},
                {"group", "tick", "season", "biome", "camp", "kind", "wind"},
            )
            or row["group"] != group
            or type(row["tick"]) is not int
            or row["tick"] != value["tick"]
            or not isinstance(row["season"], str)
            or row["season"] not in SEASONS
            or not isinstance(row["kind"], str)
            or row["kind"] not in KINDS
            or not isinstance(row["biome"], str)
            or not isinstance(row["camp"], str)
            or "wind" in row
            and (not isinstance(row["wind"], str) or row["wind"] not in WINDS)
        ):
            raise ValueError(
                "A saved territory weather observation needs review. Its original record has been preserved."
            )
    return deepcopy(value)


def current(game, group):
    value = read(game)
    territory = groups(game.clan).get(group)
    if value is None or value["tick"] != tick(game) or territory is None:
        return None
    row = value["groups"].get(group)
    if row is None or (row["biome"], row["camp"]) != _terrain(territory):
        return None
    return row


def _terrain(territory):
    return (
        str(
            getattr(territory, "override_biome", None)
            or getattr(territory, "biome", "")
        ).casefold(),
        str(getattr(territory, "camp_bg", "") or "").casefold(),
    )


def options(territory, season):

    view = profile(*_terrain(territory))
    if view is None:
        return ("fair", "cloud")
    theme = view["theme"]
    if theme == "desert":
        return (
            ("fair",) * 6
            + ("cloud", "rain")
            + (("freeze",) if season == "leaf-bare" else ())
        )
    if season == "leaf-bare":
        if theme in ("mountain", "alpine"):
            return ("fair", "cloud", "rain", "freeze", "freeze", "snow", "snow", "snow")
        if theme == "coast":
            return ("fair", "cloud", "rain", "rain", "rain", "freeze", "snow")
        return ("fair", "cloud", "rain", "freeze", "freeze", "snow", "snow")
    if season in ("newleaf", "leaf-fall"):
        return ("fair", "fair", "cloud", "rain", "rain") + (
            ("freeze", "snow") if theme in ("mountain", "alpine") else ()
        )
    return ("fair",) * 4 + ("cloud", "rain")


def _disaster(territory):
    from .ground_conditions import WEATHER

    kinds = set()
    heat = False
    for slot, elapsed in (
        ("disaster", "disaster_moon"),
        ("second_disaster", "second_disaster_moon"),
    ):
        name, phase = getattr(territory, slot, None), getattr(territory, elapsed, None)
        rule = WEATHER.get(name)
        if rule and type(phase) is int and rule[1] <= phase <= rule[2]:
            kinds.add(rule[0])
        heat |= name == "Heatwave" and type(phase) is int and 0 < phase <= 2
    for slot in ("primary_disaster", "secondary_disaster"):
        event = getattr(territory, slot, None)
        rule = WEATHER.get(getattr(event, "event", None))
        phase, duration = (
            getattr(event, "current_duration", None),
            getattr(event, "duration", None),
        )
        if (
            rule
            and type(phase) is int
            and type(duration) is int
            and 0 < phase < duration
        ):
            kinds.add(rule[0])
        heat |= (
            getattr(event, "event", None) == "Heatwave"
            and type(phase) is int
            and type(duration) is int
            and 0 < phase < duration
        )
    return (
        "snow"
        if "snow" in kinds
        else "freeze"
        if "frozen" in kinds
        else "rain"
        if "wet" in kinds
        else "fair"
        if heat
        else None
    )


def advance(game, *, rng=random):

    if getattr(game, "_wilder_worlds_runtime", None) is None:
        return None
    book = _book(game)
    old = read(game)
    now = tick(game)
    if old is not None and old["tick"] == now:
        return old
    planned = {}
    season = str(game.clan.current_season).casefold()
    if season not in SEASONS:
        raise ValueError("The current season is unavailable for weekly weather.")
    for group, territory in groups(game.clan).items():
        biome, camp = _terrain(territory)
        planned[group] = dict(
            group=group,
            tick=now,
            season=season,
            biome=biome,
            camp=camp,
            kind=_disaster(territory) or rng.choice(options(territory, season)),
        )

        choices = (
            ("calm", "breeze", "breeze", "gusts", "gusts")
            if season in ("leaf-fall", "leaf-bare")
            else ("calm", "calm", "breeze", "breeze", "gusts")
        )
        planned[group]["wind"] = rng.choice(choices)
    value = dict(schema=1, tick=now, groups=planned)
    book.extra[KEY] = value
    book.dirty = True
    return deepcopy(value)


def publish(game, *, event_factory=None):

    if getattr(game, "_wilder_worlds_runtime", None) is None:
        return None
    value = read(game)
    if value is None or value["tick"] != tick(game):
        return None
    changed = False
    for group, row in value["groups"].items():
        territory = groups(game.clan).get(group)
        actual = _disaster(territory) if territory is not None else None
        if actual is not None and row["kind"] != actual:
            row["kind"] = actual
            changed = True
    if changed:
        book = _book(game)
        book.extra[KEY] = deepcopy(value)
        book.dirty = True
    group = current_group(game.clan.your_cat, game.clan)
    from .services import optional_callback

    river = optional_callback(game, "weather.river_report")
    notice = river(value, group) if river else ""
    row = current(game, group)
    if row is None:
        return None
    if any(
        getattr(e, "_ww_event_unknown_fields", {}).get(KEY) == row
        for e in game.cur_events_list
    ):
        return None
    if event_factory is None:
        from scripts.event_class import Single_Event

        event_factory = Single_Event
    text = TEXT[row["kind"]]
    if notice:
        text = notice if row["kind"] == "fair" else text + " " + notice
    event = event_factory(text, ["misc"], [])
    event._ww_event_unknown_fields = {KEY: deepcopy(row)}
    game.cur_events_list.insert(0, event)
    return event
