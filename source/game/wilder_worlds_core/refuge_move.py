from contextlib import contextmanager
from copy import deepcopy
from html import escape

from .services import history_beginning
from .hearing_jurisdiction import current_group, official

KEY = "ww_refuge_move_times"


def outside_together(first, second):
    def departure(cat):
        if (cat.dead or cat.faded or not cat.in_camp or not cat.status.is_outsider
                or cat.status.group_ID is not None):
            return None
        history = getattr(getattr(cat, "history", None), "beginning", None) or {}
        rows = history.get(KEY)
        if not isinstance(rows, list) or not rows:
            return None
        row = rows[-1]
        if (not isinstance(row, dict) or row.get("refuge_move") is not True
                or row.get("status") != "completed" or row.get("period") != "night"
                or not isinstance(row.get("destination"), dict)
                or row["destination"].get("group", "") is not None
                or not isinstance(row.get("participants"), list)
                or first.ID not in row["participants"] or second.ID not in row["participants"]
                or not isinstance(row.get("id"), str) or not row["id"]
                or type(row.get("tick")) is not int or row["tick"] < 0):
            return None
        return row["id"], row["tick"], row["participants"]

    trip = departure(first)
    return trip is not None and trip == departure(second)


def waiting_message(row, reason):
    if row.get("task") == "shelter":
        return reason + " Your family can try again later."
    return reason + " Your completed task has been kept."


def receiving_camp(row, leader, game):
    from . import allegiance

    provider = allegiance.feature(game, "beyond-the-borders.joining-location")
    location = (
        provider(leader, {"id": "night_watch"})
        if provider is not None
        else dict(
            schema=1,
            source="native",
            group=row["destination"],
            revision=None,
            name=allegiance.clan_label(game.clan, row["destination"]) + " camp",
            sites=[],
        )
    )
    if (
        not isinstance(location, dict)
        or location.get("group") != row["destination"]
        or not location.get("name")
    ):
        raise ValueError(
            waiting_message(row, "The receiving camp is unavailable.")
        )
    from .ground_conditions import snapshot

    conditions = snapshot(game, row["destination"], leader)
    if any(
        source["name"]
        in ("Hurricane", "Severe Thunderstorm", "Horrible Storms", "Wildfire")
        for source in conditions["sources"]
    ):
        raise ValueError(
            waiting_message(row, "Wait for the reported danger to pass before travelling.")
        )
    return deepcopy(location), deepcopy(conditions)


def prepare(actor, row, owner, game):
    from . import allegiance

    if reason := allegiance.join_error(actor, row, owner, game):
        raise ValueError(reason)
    last = row["attempts"][-1] if row["attempts"] else None
    departure = last.get("departure") if last else None
    if row["task"] != "shelter" and (
        not isinstance(departure, dict)
        or departure.get("application") != row["id"]
        or departure.get("tick") != last.get("tick")
        or not isinstance(departure.get("participants"), list)
        or not departure["participants"]
        or departure["participants"][0] != actor.ID
    ):
        raise ValueError(
            "This earlier request has no recorded task journey. Withdraw it before making a new refuge request."
        )
    leader = official(owner, game.clan, row["destination"], "leader")
    if leader.ID != row["leader"]:
        raise ValueError(
            "The receiving leader changed. Ask their successor to review your refuge request."
        )
    if leader.not_working():
        raise ValueError(
            waiting_message(row, "Wait until the receiving leader is available.")
        )
    from .refuge_family import admitted_party

    party = admitted_party(actor, row, owner, game)
    for cat in party:
        if (
            not allegiance._present(cat, row["origin"], owner, game)
            or cat.not_working()
        ):
            raise ValueError(
                str(cat.name) + " must be present and well enough for the journey."
            )
    people = [*party, leader]
    if reason := night_error(owner, game, people):
        raise ValueError(reason)
    location, conditions = receiving_camp(row, leader, game)
    return dict(
        schema=1,
        application=row["id"],
        revision=allegiance.read(actor)["revision"],
        tick=allegiance.tick(game),
        origin=row["origin"],
        destination=row["destination"],
        period="night",
        participants=[cat.ID for cat in people],
        travellers=[cat.ID for cat in party],
        names={cat.ID: str(cat.name) for cat in people},
        location=deepcopy(location),
        conditions=deepcopy(conditions),
        rank=allegiance.rank(actor),
    )


def night_error(owner, game, people, *, purpose="move"):
    from . import allegiance, refuge_tasks
    from .refuge_family import appointments as family_times

    check = allegiance.feature(game, "the-warriors-path.refuge-task-time")
    if check is not None:
        return check(owner, game, people, "night", purpose=purpose)
    trials = allegiance.feature(game, "interwoven-fates.trial-appointments")
    for cat in people:
        if cat.ID in getattr(game, "patrolled", ()):
            return f"{cat.name} has already used their unrecorded patrol time. Wait until next week."
        rows = (
            allegiance.contact_appointments(cat, game)
            + refuge_tasks.appointments_for(cat, game)
            + appointments(cat, game)
            + family_times(cat, game)
        )
        if trials is not None:
            rows += trials(cat, game)
        if any(item["period"] == "night" for item in rows):
            return f"{cat.name} already has a Night commitment."
    return ""


def appointments(cat, game, *, previous=False):
    from .allegiance import tick

    if isinstance(cat, str):
        owner = getattr(game, "cat_class", None)
        cat = (
            owner.all_cats.get(cat)
            if owner is not None
            else game.clan.your_cat
            if game.clan.your_cat.ID == cat
            else None
        )
    if cat is None:
        return []
    rows = (getattr(getattr(cat, "history", None), "beginning", None) or {}).get(
        KEY, []
    )
    if not isinstance(rows, list):
        raise ValueError("The saved refuge journey times need review.")
    now = tick(game)
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("status") != "completed"
            or row.get("period") != "night"
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= now
            or not isinstance(row.get("participants"), list)
            or cat.ID not in row["participants"]
            or not isinstance(row.get("id"), str)
            or not row["id"]
            or row.get("refuge_move") is not True
        ):
            raise ValueError("A saved refuge journey time needs review.")
    return [deepcopy(row) for row in rows if row["tick"] == now - int(previous)]


def record(actor, people, row, plan, text, changes, game):
    entry = dict(
        id="refuge-move|" + row["id"],
        tick=plan["tick"],
        period="night",
        status="completed",
        kind="camp",
        focus="secret refuge journey",
        leader=actor.ID,
        decided_by=actor.ID,
        revision=0,
        requests={},
        mentors={},
        private=True,
        refuge_move=True,
        participants=list(plan["participants"]),
        names=dict(plan["names"]),
        destination=deepcopy(plan["location"]),
        origin=plan["origin"],
        summary=escape(text),
        effects=deepcopy(changes),
    )
    for cat in people:
        owned = dict(entry, group=current_group(cat, game.clan))
        history_beginning(cat).setdefault(KEY, []).append(deepcopy(owned))
        if getattr(game, "_ww_weekly_loop_enabled", False):
            from .recovery_care import record_activity

            record_activity(game, cat, owned)


@contextmanager
def transaction(game, owner, people, *, rng):
    from .object_graph import Graph
    from .transfer_transaction import moving

    graph = Graph()
    graph.object(game.clan)
    graph.object(getattr(game.clan, "_ww_journal", None))
    for cat in people:
        graph.object(cat.history)
    try:
        with moving(game, owner, rng=rng):
            yield
    except BaseException:
        graph.restore()
        raise


@contextmanager
def defer_mentors(people):
    saved = []
    missing = object()
    try:
        for cat in people:
            method = getattr(cat, "update_mentor", None)
            if not callable(method):
                continue
            saved.append((cat, vars(cat).get("update_mentor", missing), method))
            cat.update_mentor = lambda *args, **kwargs: None
        yield
    finally:
        for cat, own, method in saved:
            if own is missing:
                vars(cat).pop("update_mentor", None)
            else:
                cat.update_mentor = own
    for cat, own, method in saved:
        method()
