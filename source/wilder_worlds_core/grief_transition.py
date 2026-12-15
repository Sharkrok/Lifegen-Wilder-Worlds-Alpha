from copy import deepcopy
from integration.quarter_moon.clock import Calendar

KEY = "ww_grief_origin"
LINKS = ("grief_cat", "ww_grief_episode")


def capture(cat, condition):
    if condition != "grief stricken":
        return None
    row = cat.illnesses.get(condition)
    if not isinstance(row, dict):
        return None
    return deepcopy(row), cat.permanent_condition.get("lasting grief")


def preserve(cat, name, captured, game):
    if name != "lasting grief" or captured is None:
        return
    original, previous = captured
    current = cat.permanent_condition.get(name)

    if current is None or current is previous:
        return
    if not isinstance(current, dict):
        raise ValueError("Native lasting grief record needs review")
    tick = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    current[KEY] = dict(schema=1, tick=tick, condition=deepcopy(original))
    for field in LINKS:
        if field in original:
            current[field] = deepcopy(original[field])


def review(row, *, current_moon):
    if KEY not in row:
        return
    origin = row[KEY]
    if (
        not isinstance(origin, dict)
        or set(origin) != {"schema", "tick", "condition"}
        or type(origin.get("schema")) is not int
        or origin["schema"] != 1
        or type(origin.get("tick")) is not int
        or origin["tick"] < 0
        or type(current_moon) is not int
        or origin["tick"] // 4 > current_moon
        or not isinstance(origin.get("condition"), dict)
    ):
        raise ValueError("lasting_grief.origin")
    source = origin["condition"]
    for field in LINKS:
        if (
            (field in source) != (field in row)
            or field in source
            and source[field] != row[field]
        ):
            raise ValueError("lasting_grief.origin_link")
    if source.get("severity") not in ("minor", "major", "severe"):
        raise ValueError("lasting_grief.origin_severity")
    if (
        type(source.get("moon_start")) is not int
        or not 0 <= source["moon_start"] <= origin["tick"] // 4
    ):
        raise ValueError("lasting_grief.origin_date")
    if "ww_weekly_recovery" in source:
        from integration.quarter_moon.native_health import metadata
        from integration.quarter_moon.recovery import Recovery

        state = Recovery.load(metadata(source)["recovery"])
        if (
            state.kind != "illness"
            or state.name != "grief stricken"
            or state.severity != source["severity"]
            or state.last_tick > origin["tick"]
        ):
            raise ValueError("lasting_grief.origin_progress")
