from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .services import history_beginning
from .social_news import seal

KEY = "ww_resolved_recovery"
RECENT_WEEKS = 4


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def read(cat):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    value = (beginning or {}).get(KEY, dict(schema=1, episodes=[], checks=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("episodes"), list)
        or not isinstance(value.get("checks"), list)
    ):
        return None
    request = value.get("review_requested")
    if request is not None and (
        not isinstance(request, dict)
        or type(request.get("tick")) is not int
        or request["tick"] < 0
        or any(
            not isinstance(request.get(key), str) or not request[key]
            for key in ("id", "episode", "source")
        )
    ):
        return None
    return value


def valid_episode(row):
    if not isinstance(row, dict) or not isinstance(row.get("source"), dict):
        return False
    source = row["source"]
    return (
        set(source)
        == {
            "world",
            "group",
            "patient",
            "kind",
            "name",
            "severity",
            "onset",
            "resolved",
            "course",
        }
        and all(
            isinstance(source.get(key), str) and source[key]
            for key in ("world", "group", "patient", "name", "course")
        )
        and source.get("kind") == "injury"
        and source.get("severity") in ("major", "severe")
        and type(source.get("onset")) is int
        and type(source.get("resolved")) is int
        and 0 <= source["onset"] <= source["resolved"]
        and row.get("id") == seal(source)
    )


def record(cat, game, course):

    if (
        course.kind != "injury"
        or course.severity not in ("major", "severe")
        or not course.recovered
        or course.duration(True) is None
        and course.duration(False) is None
        or cat.dead
    ):
        return False
    group = current_group(cat, game.clan)
    value = read(cat)
    if (
        group is None
        or value is None
        or any(not valid_episode(row) for row in value["episodes"])
    ):
        return False
    source = dict(
        world=str(game.clan.name),
        group=group,
        patient=cat.ID,
        kind=course.kind,
        name=course.name,
        severity=course.severity,
        onset=course.onset,
        resolved=tick(game),
        course=seal(course.encode()),
    )
    row = dict(id=seal(source), source=source)
    if not valid_episode(row):
        return False
    if any(old["id"] == row["id"] for old in value["episodes"]):
        return False
    updated = deepcopy(value)
    updated["episodes"].append(row)
    history_beginning(cat)[KEY] = updated
    return True


def recent(cat, game):
    value = read(cat)
    if value is None:
        return None
    now = tick(game)
    rows = [
        row
        for row in value["episodes"]
        if valid_episode(row)
        and row["source"]["world"] == str(game.clan.name)
        and row["source"]["patient"] == cat.ID
        and 0 <= now - row["source"]["resolved"] <= RECENT_WEEKS
        and row["source"]["name"] not in cat.injuries
    ]
    return max(
        rows, key=lambda row: (row["source"]["resolved"], row["id"]), default=None
    )


def valid_check(row):
    if not isinstance(row, dict) or not isinstance(row.get("source"), dict):
        return False
    source = row["source"]
    return (
        set(source)
        in (
            {"world", "patient", "doctor", "episode", "tick", "scope", "approved"},
            {
                "world",
                "patient",
                "doctor",
                "episode",
                "tick",
                "scope",
                "approved",
                "review",
            },
        )
        and all(
            isinstance(source.get(key), str) and source[key]
            for key in ("world", "patient", "doctor", "episode")
        )
        and source["patient"] != source["doctor"]
        and type(source.get("tick")) is int
        and source["tick"] >= 0
        and ("review" not in source or isinstance(source["review"], str))
        and source.get("scope") == "short level-ground practice"
        and type(source.get("approved")) is bool
        and row.get("id") == seal(source)
    )


def clearance(cat, game, episode=None):
    episode = episode or recent(cat, game)
    value = read(cat)
    if episode is None or value is None:
        return None
    now = tick(game)
    request = value.get("review_requested")
    review = request["id"] if request and request["episode"] == episode["id"] else ""
    rows = [
        row
        for row in value["checks"]
        if valid_check(row)
        and row["source"]["world"] == str(game.clan.name)
        and row["source"]["patient"] == cat.ID
        and row["source"]["episode"] == episode["id"]
        and episode["source"]["resolved"] <= row["source"]["tick"] <= now
        and row["source"].get("review", "") == review
    ]
    return max(rows, key=lambda row: (row["source"]["tick"], row["id"]), default=None)


def record_check(cat, doctor, game, episode, approved):

    current = recent(cat, game)
    value = read(cat)
    if (
        current != episode
        or value is None
        or any(not valid_check(row) for row in value["checks"])
    ):
        return False
    request = value.get("review_requested")
    source = dict(
        world=str(game.clan.name),
        patient=cat.ID,
        doctor=doctor.ID,
        episode=episode["id"],
        tick=tick(game),
        scope="short level-ground practice",
        approved=approved,
        review=request["id"] if request and request["episode"] == episode["id"] else "",
    )
    row = dict(id=seal(source), source=source)
    if not valid_check(row) or any(old["id"] == row["id"] for old in value["checks"]):
        return False
    updated = deepcopy(value)
    updated["checks"].append(row)
    history_beginning(cat)[KEY] = updated
    return True


def request_review(cat, game, episode, source):
    value = read(cat)
    if (
        value is None
        or recent(cat, game) != episode
        or not isinstance(source, str)
        or not source
    ):
        return False
    request = dict(episode=episode["id"], source=source, tick=tick(game))
    request["id"] = seal(dict(patient=cat.ID, **request))
    updated = deepcopy(value)
    updated["review_requested"] = request
    history_beginning(cat)[KEY] = updated
    return True


def assessment_reason(cat, game):
    check = clearance(cat, game)
    if (
        check is not None
        and not check["source"]["approved"]
        and check["source"]["tick"] == tick(game)
    ):
        return "You asked for more time after your recovery check. Your final assessment can wait until next week; completed training is kept."
    return ""
