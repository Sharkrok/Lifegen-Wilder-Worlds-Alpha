"""High water belongs to one Clan. Never change a site's permanent access."""
from wilder_worlds_core import weekly_weather
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.river_events import announced_flood, swimming_site

KEY = "ww_river_watch"
HIGH = "High water"
CHECK = "Check the bank"


def _previous(book, now):
    saved = book.extra.get(KEY)
    if saved is None:
        return {}
    if (
        not isinstance(saved, dict)
        or saved.get("schema") != 1
        or type(saved["schema"]) is not int
        or type(saved.get("tick")) is not int
        or not 0 <= saved["tick"] <= now
        or not isinstance(saved.get("groups"), dict)
    ):
        raise ValueError("The saved river reports need review.")
    for key, row in saved["groups"].items():
        if (
            not isinstance(key, str)
            or not isinstance(row, dict)
            or row.get("phase") not in ("rain", "high", "check", "clear")
            or type(row.get("start")) is not int
            or not 0 <= row["start"] <= saved["tick"]
            or not isinstance(row.get("biome"), str)
            or not isinstance(row.get("camp"), str)
        ):
            raise ValueError("The saved river reports need review.")
    return saved


def _next(territory, weather, last, enabled):
    rain = weather["kind"] == "rain"
    active = announced_flood(territory)
    if not enabled and not active:
        return None
    if last and (last["biome"], last["camp"]) != (weather["biome"], weather["camp"]):
        last = None
    phase = last["phase"] if last else None
    started = weather["tick"]
    if phase in ("high", "check"):
        started = last["start"]
        status = "high" if active or rain else "check" if phase == "high" else "clear"
    elif active or (rain and phase == "rain" and weather.get("wind") == "gusts"):
        status = "high"
    elif rain:
        status = "rain"
    else:
        return None
    return dict(start=started, phase=status, biome=weather["biome"], camp=weather["camp"])


def report(game, value, group, read_map, *, enabled):
    book = game.clan._ww_journal
    now = value["tick"]
    saved = _previous(book, now)
    if saved.get("tick") != now:
        old = saved["groups"] if saved.get("tick") == now - 1 else {}
        rows = {}
        for key, territory in groups(game.clan).items():
            if key in value["groups"]:
                entry = _next(territory, value["groups"][key], old.get(key), enabled)
                if entry:
                    rows[key] = entry
        if rows or saved.get("groups"):
            saved = dict(schema=1, tick=now, groups=rows)
            book.extra[KEY] = saved
            book.dirty = True
        else:
            return ""
    row = saved["groups"].get(group)
    if not row or row["phase"] == "rain":
        return ""
    try:
        state = read_map()
    except ValueError:
        return ""
    if group != _group(state):
        return ""
    site = next((s for s in state["sites"].values() if _matches(s, row)), None)
    if site is None:
        return ""
    name = site["name"]
    if row["phase"] == "high":
        if now == row["start"]:
            return f"Water spills over the path at {name}. Patrols will have to go around."
        return f"The path at {name} is still underwater. Try hunting on higher ground."
    if row["phase"] == "check":
        return f"The water has fallen at {name}. A warrior can check the bank in Territory or wait a week for firmer ground."
    return f"The bank at {name} has held. Patrols can use the path again."


def _group(state):
    scope = state.get("residence_scope")
    if scope is None:
        return "1"
    if scope.get("kind") == "foreign":
        return scope.get("group")
    return None


def _matches(site, row):
    return (
        str(site.get("biome") or "").casefold() == row["biome"]
        and swimming_site(site)
    )


def restriction(game, state, site):
    book = getattr(game.clan, "_ww_journal", None)
    if not book or not isinstance(book.extra, dict) or KEY not in book.extra:
        return None
    if not swimming_site(site):
        return None
    now = weekly_weather.tick(game)
    saved = _previous(book, now)
    row = saved["groups"].get(_group(state))
    if not row or saved["tick"] != now or not _matches(site, row):
        return None
    if row["phase"] == "high":
        return HIGH
    if row["phase"] == "check":
        for visit in reversed(site["visits"]):
            if (visit["moon"], visit.get("week")) != divmod(now, 4):
                break
            if visit.get("bank_check") is True:
                return None
        return CHECK
    return None
