from contextlib import contextmanager
from copy import deepcopy
from html import escape

from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.leadership_journey import available
from wilder_worlds_core.services import history_beginning
from .native import tick

KEY = "ww_joining_arrivals"
PERIODS = ("dawn", "daytime", "dusk", "night")


def appointments(cat, game, *, previous=False):
    if isinstance(cat, str):
        from scripts.cat.cats import Cat

        cat = Cat.all_cats.get(cat)
    if cat is None:
        return []
    rows = (cat.history.beginning or {}).get(KEY, [])
    if not isinstance(rows, list):
        raise ValueError("The saved mate-joining journeys need review.")
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("status") != "completed"
            or row.get("period") not in PERIODS
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= tick(game)
            or cat.ID not in row.get("participants", ())
            or row.get("joining_arrival") is not True
        ):
            raise ValueError("A saved mate-joining journey needs review.")
    return [deepcopy(row) for row in rows if row["tick"] == tick(game) - int(previous)]


def commitments(cat, game):
    from . import joining_attendance, private_visits
    from wilder_worlds_core import allegiance, refuge_tasks, refuge_move, refuge_family

    rows = joining_attendance.appointments(cat, game) + appointments(cat, game)
    rows += (
        allegiance.contact_appointments(cat, game)
        + refuge_tasks.appointments_for(cat, game)
        + refuge_move.appointments(cat, game)
        + refuge_family.appointments(cat, game)
    )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "the-warriors-path.weekly-activities"
    if capability in getattr(runtime, "capabilities", ()):
        value = runtime.get(capability)(game)
        if value:
            rows += [
                row
                for row in value["plans"] + value.get("personal_outings", [])
                if cat.ID in row["participants"]
            ]
    elif private_visits.enabled(game):
        value = private_visits.current(game)
        if value:
            rows += [row for row in value["rows"] if cat.ID in row["participants"]]
    return [
        row
        for row in rows
        if row["status"] != "cancelled"
        and (
            not row.get("optional")
            or any(
                answer.get("status") == "approved"
                for answer in row.get("requests", {}).values()
            )
        )
    ]


def prepare(game, pair, incoming, partner, leader, owner, kits):
    from . import joining_attendance

    people = list(
        {cat.ID: cat for cat in (incoming, leader, *kits) if cat is not None}.values()
    )
    if leader is None or any(
        owner.all_cats.get(cat.ID) is not cat
        or not available(cat, current_group(cat, game.clan), game)
        for cat in people
    ):
        return None
    booked = {cat.ID: commitments(cat, game) for cat in people}
    if any(row["status"] == "active" for rows in booked.values() for row in rows):
        return None

    periods = [
        period
        for period in PERIODS
        if all(
            not any(
                row["period"] == period
                or row["status"] == "completed"
                and PERIODS.index(row["period"]) > PERIODS.index(period)
                for row in booked[cat.ID]
            )
            and not joining_attendance.occupied(cat, period, game)
            for cat in people
        )
    ]
    if not periods:
        return None
    period = periods[0]
    if partner not in people and available(
        partner, current_group(partner, game.clan), game
    ):
        other = commitments(partner, game)
        if not any(
            row["status"] == "active" or row["period"] == period for row in other
        ) and not joining_attendance.occupied(partner, period, game):
            people.append(partner)
    from wilder_worlds_core.clan_relations import groups
    from wilder_worlds_core.ground_conditions import snapshot

    destination = pair["trials"]["destination"]
    runtime = game._wilder_worlds_runtime
    provider = "beyond-the-borders.joining-location"
    location = (
        runtime.get(provider)(leader, {"id": "night_watch"})
        if provider in getattr(runtime, "capabilities", ())
        else dict(
            group=destination,
            name=str(groups(game.clan)[destination].name).removesuffix("Clan")
            + "Clan camp",
            source="native",
            sites=[],
        )
    )
    if not isinstance(location, dict) or location.get("group") != destination:
        return None
    conditions = snapshot(game, destination, leader)
    if any(
        row["name"]
        in ("Hurricane", "Severe Thunderstorm", "Horrible Storms", "Wildfire")
        for row in conditions["sources"]
    ):
        return None
    return dict(
        pair=pair["key"],
        tick=tick(game),
        period=periods[0],
        origin=str(incoming.status.group_ID),
        destination=destination,
        leader=leader.ID,
        travellers=[incoming.ID, *[cat.ID for cat in kits]],
        participants=[cat.ID for cat in people],
        names={cat.ID: str(cat.name) for cat in people},
        location=deepcopy(location),
        conditions=deepcopy(conditions),
    )


def record(game, plan, owner, text, changes):
    entry = dict(
        id="joining-arrival|" + plan["pair"] + "|" + str(plan["tick"]),
        tick=plan["tick"],
        period=plan["period"],
        group=plan["destination"],
        status="completed",
        kind="camp",
        focus="move to mate's Clan",
        leader=plan["travellers"][0],
        decided_by=plan["travellers"][0],
        participants=list(plan["participants"]),
        names=dict(plan["names"]),
        requests={},
        mentors={},
        revision=0,
        private=True,
        joining_arrival=True,
        destination=deepcopy(plan["location"]),
        summary=escape(text),
        effects=deepcopy(changes),
    )
    for identifier in plan["participants"]:
        cat = owner.all_cats[identifier]
        history_beginning(cat).setdefault(KEY, []).append(deepcopy(entry))
        if getattr(game, "_ww_weekly_loop_enabled", False):
            from wilder_worlds_core.recovery_care import record_activity

            record_activity(game, cat, entry)


@contextmanager
def receipt_savepoint(game, people):
    from wilder_worlds_core.object_graph import Graph

    graph = Graph()
    graph.object(game.clan)
    graph.object(getattr(game.clan, "_ww_journal", None))
    for cat in people:
        graph.object(cat.history)
    try:
        yield
    except BaseException:
        graph.restore()
        raise
