from copy import deepcopy
from hashlib import sha256
import json

from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.leadership_journey import available
from wilder_worlds_core.services import history_beginning, rank
from .native import tick

KEY = "ww_joining_trial_attendance"
CREW = {
    "prey": 0,
    "herbs": 0,
    "boundary": 1,
    "patrol": 1,
    "night_watch": 1,
    "tracking": 1,
    "fox": 2,
    "flood": 1,
    "defense": 2,
}


def seal(value):
    return sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ).hexdigest()


def read(cat, game):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, rows=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or type(value.get("schema")) is not int
        or not isinstance(value.get("rows"), list)
    ):
        raise ValueError("The saved joining-trial attendance needs review.")
    validate_rows(value["rows"], cat.ID, tick(game))
    return value


def validate_rows(rows, identifier, through):
    seen = set()
    slots = set()
    for row in rows:
        source = row.get("source") if isinstance(row, dict) else None
        if (
            not isinstance(source, dict)
            or set(source)
            != {
                "pair",
                "applicant",
                "judge",
                "group",
                "task",
                "index",
                "tick",
                "period",
                "participants",
                "names",
            }
            or any(
                not isinstance(source.get(key), str) or not source[key]
                for key in ("pair", "applicant", "judge", "group")
            )
            or source.get("task") not in CREW
            or type(source.get("index")) is not int
            or not 0 <= source["index"] < 3
            or type(source.get("tick")) is not int
            or not 0 <= source["tick"] <= through
            or source.get("period") not in ("dawn", "daytime", "dusk", "night")
            or not isinstance(source.get("participants"), list)
            or not source["participants"]
            or any(
                not isinstance(item, str) or not item for item in source["participants"]
            )
            or len(set(source["participants"])) != len(source["participants"])
            or identifier not in source["participants"]
            or source["applicant"] != source["participants"][0]
            or (source["task"] == "night_watch") != (source["period"] == "night")
            or source["task"] != "herbs"
            and len(source["participants"]) != 1 + CREW[source["task"]]
            or (source["tick"], source["period"]) in slots
            or not isinstance(source.get("names"), dict)
            or set(source["names"]) != set(source["participants"])
            or any(
                not isinstance(name, str) or not name
                for name in source["names"].values()
            )
            or set(row) != {"id", "source"}
            or row["id"] != "joining_trial|" + seal(source)
            or row["id"] in seen
        ):
            raise ValueError("A saved joining-trial participant record needs review.")
        seen.add(row["id"])
        slots.add((source["tick"], source["period"]))


def appointments(cat, game):

    if isinstance(cat, str):
        from scripts.cat.cats import Cat

        cat = Cat.all_cats.get(cat)
        if cat is None:
            return []
    return [
        dict(
            id=row["id"],
            tick=row["source"]["tick"],
            group=row["source"]["group"],
            period=row["source"]["period"],
            participants=list(row["source"]["participants"]),
            kind="joining_trial",
            focus="joining trial: " + row["source"]["task"].replace("_", " "),
            status="completed",
            optional=False,
            requests={},
        )
        for row in read(cat, game)["rows"]
        if row["source"]["tick"] == tick(game)
    ]


def occupied(cat, period, game):
    if any(row["period"] == period for row in appointments(cat, game)):
        return True
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.time-slot-error"
    if capability in getattr(runtime, "capabilities", {}):
        return bool(runtime.get(capability)(cat, period, game))

    if cat.ID in getattr(game, "patrolled", ()):
        return True
    from . import private_visits

    if private_visits.enabled(game):
        value = private_visits.current(game)
        return bool(
            value
            and any(
                row["status"] != "cancelled"
                and row["period"] == period
                and cat.ID in row["participants"]
                for row in value["rows"]
            )
        )
    return False


def free(cat, period, game):
    group = current_group(cat, game.clan)
    return (
        group is not None
        and available(cat, group, game)
        and not occupied(cat, period, game)
    )


def prepare(pair, incoming, partner, leader, owner, game, medics=()):

    trial = pair["trials"]
    task = trial["tasks"][trial["next"]]
    kind = task["id"]
    periods = ("night",) if kind == "night_watch" else ("daytime", "dawn", "dusk")
    for period in periods:
        if not free(incoming, period, game):
            continue
        teachers = (
            [cat for cat in medics if free(cat, period, game)]
            if kind == "herbs"
            else []
        )
        if kind == "herbs" and not any(rank(cat) == "medicine cat" for cat in teachers):
            continue
        candidates = [
            cat
            for cat in owner.all_cats.values()
            if cat is not incoming
            and current_group(cat, game.clan) == trial["destination"]
            and rank(cat) in ("warrior", "deputy", "leader")
            and free(cat, period, game)
        ]
        candidates.sort(
            key=lambda cat: (
                cat is not partner,
                rank(cat) != "warrior",
                cat is leader,
                -cat.experience,
                cat.ID,
            )
        )
        crew = candidates[: CREW[kind]]
        if len(crew) != CREW[kind]:
            continue
        people = [incoming, *crew, *teachers]
        source = dict(
            pair=pair["key"],
            applicant=incoming.ID,
            judge=leader.ID,
            group=trial["destination"],
            task=kind,
            index=trial["next"],
            tick=tick(game),
            period=period,
            participants=[cat.ID for cat in people],
            names={cat.ID: str(cat.name) for cat in people},
        )

        for cat in people:
            read(cat, game)
        return dict(id="joining_trial|" + seal(source), source=source), crew, teachers
    return None


def commit(row, people, game):
    source = row["source"]
    if (
        source["tick"] != tick(game)
        or [cat.ID for cat in people] != source["participants"]
        or row["id"] != "joining_trial|" + seal(source)
    ):
        raise ValueError("The joining-trial team changed before the attempt.")
    for cat in people:
        if not free(cat, source["period"], game):
            raise ValueError(
                "A joining-trial participant is no longer free at that time."
            )
    for cat in people:
        value = deepcopy(read(cat, game))
        value["rows"].append(deepcopy(row))
        history_beginning(cat)[KEY] = value
