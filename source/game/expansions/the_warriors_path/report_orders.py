from copy import deepcopy

from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.patrol_authority import command
from wilder_worlds_core.services import optional_callback
from . import activities, patrol_planning, time_slots


def existing(game, source):
    value = activities.current(game)
    if value is None:
        return None
    group = current_group(game.clan.your_cat, game.clan)
    return next(
        (
            row
            for row in value["plans"]
            if row["group"] == group
            and row.get("report_order", {}).get("source") == source
            and row["status"] != "cancelled"
        ),
        None,
    )


def arrange(owner, game, source, expected, *, join=False):

    role = command(owner, game)
    if role is None:
        raise activities.ActivityError(
            "Only your current Clan’s leader or deputy can order a follow-up."
        )
    provider = optional_callback(game, "native.leader.report-ticket")
    if provider is None:
        raise activities.ActivityError("This report’s destination is unavailable.")
    ticket = provider(source, expected)
    value = activities.current(game)
    if value is None:
        raise activities.ActivityError(
            "Review This week before arranging the report’s patrol."
        )
    value = deepcopy(value)
    group = current_group(game.clan.your_cat, game.clan)
    if ticket["group"] != group:
        raise activities.ActivityError("This report belongs to another Clan.")
    if existing(game, source) is not None:
        raise activities.ActivityError(
            "A patrol is already assigned to this report. Review it in This week."
        )
    actor = game.clan.your_cat
    deputy = official(owner, game.clan, group, "deputy")
    planner = (
        deputy if deputy is not None and activities.fit(deputy, group, game) else actor
    )
    minimum = ticket["minimum"]
    if type(minimum) is not int or not 2 <= minimum <= 6:
        raise activities.ActivityError("The report’s crew requirement needs review.")
    choice = None
    for period in ("daytime", "dusk", "dawn"):
        pool = patrol_planning.candidates(value, owner, game, period)
        loads = {
            cat.ID: sum(
                cat.ID in row["participants"] and time_slots.reserved(row)
                for row in patrol_planning._rows(value)
            )
            for cat in pool
        }
        pool = [cat for cat in pool if loads[cat.ID] < 2 and (join or cat is not actor)]
        if join and actor not in pool:
            continue
        pool.sort(
            key=lambda cat: (
                loads[cat.ID],
                -patrol_planning._skill(cat, "border"),
                -cat.experience,
                cat.ID,
            )
        )
        if len(pool) < minimum:
            continue
        people = ([actor] if join else []) + [cat for cat in pool if cat is not actor][
            : max(minimum, 3) - int(join)
        ]
        leader = max(
            people,
            key=lambda cat: (
                patrol_planning._skill(cat, "border"),
                cat.experience,
                cat.ID,
            ),
        )

        route = optional_callback(game, "native.leader.report-route")
        if route is None:
            raise activities.ActivityError("This report’s route is unavailable.")
        try:
            route(
                dict(group=group, source=source, site=ticket["site"]),
                people,
                leader.ID,
                period,
            )
        except ValueError:
            continue
        choice = people, leader, period
        break
    if choice is None:
        raise activities.ActivityError(
            "There is no free crew large enough for this report. Keep existing duties, or revise an unstarted patrol first."
        )

    provider(source, expected)
    if activities.current(game) != value or command(owner, game) != role:
        raise activities.ActivityError(
            "The Clan’s duties changed. Review the report again."
        )
    people, leader, period = choice
    updated = deepcopy(value)
    row = activities._plan(
        game, group, leader, people, "border", ticket["objective"], period
    )
    row.update(
        id=f"report_followup|{value['tick']}|{group}|{len(value['plans'])}",
        decided_by=planner.ID,
        planning_order=dict(issuer=actor.ID, role=role),
        report_order=dict(
            source=source,
            site=ticket["site"],
            group=group,
            issuer=actor.ID,
            planner=planner.ID,
        ),
        destination=dict(id=ticket["site"], name=ticket["location"]),
    )
    updated["plans"].append(row)
    updated.pop(patrol_planning.KEY, None)
    activities._check_plan(row, value["tick"])
    time_slots.validate(updated)
    activities._write(game, updated)
    return row


def review(owner, game, source, identifier, revision):
    row = existing(game, source)
    if row is None or (row["id"], row["revision"]) != (identifier, revision):
        raise activities.ActivityError(
            "The assigned follow-up changed. Review its current crew."
        )
    return dict(
        problem=patrol_planning.crew_problem(row, owner, game),
        blocked=patrol_planning.editable(row, owner, game),
    )


def repair(owner, game, source, expected, identifier, revision):

    state = review(owner, game, source, identifier, revision)
    if state["blocked"]:
        raise activities.ActivityError(state["blocked"])
    if not state["problem"]:
        raise activities.ActivityError(
            "This crew is available. Its existing assignment is kept."
        )
    provider = optional_callback(game, "native.leader.report-ticket")
    route = optional_callback(game, "native.leader.report-route")
    if provider is None or route is None:
        raise activities.ActivityError("This report’s route is unavailable.")
    ticket = provider(source, expected)
    previous = existing(game, source)
    if (
        ticket["group"] != previous["group"]
        or ticket["site"] != previous["report_order"]["site"]
    ):
        raise activities.ActivityError(
            "The report’s destination changed. Review it before assigning a new outing."
        )
    minimum = ticket["minimum"]
    if type(minimum) is not int or not 2 <= minimum <= 6:
        raise activities.ActivityError("The report’s crew requirement needs review.")
    value = deepcopy(activities.current(game))
    period = previous["period"]
    actor = game.clan.your_cat
    pool = patrol_planning.candidates(value, owner, game, period, replacing=identifier)
    loads = {
        cat.ID: sum(
            cat.ID in row["participants"]
            and time_slots.reserved(row)
            and row["id"] != identifier
            for row in patrol_planning._rows(value)
        )
        for cat in pool
    }
    pool = [
        cat
        for cat in pool
        if loads[cat.ID] < 2
        and (cat is not actor or cat.ID in previous["participants"])
    ]
    pool.sort(
        key=lambda cat: (
            cat.ID not in previous["participants"],
            loads[cat.ID],
            -patrol_planning._skill(cat, "border"),
            -cat.experience,
            cat.ID,
        )
    )
    if len(pool) < minimum:
        raise activities.ActivityError(
            "No available replacement crew can leave at the ordered time. The original order is kept; revise other duties or withdraw this unstarted order."
        )
    people = pool[: max(minimum, len(previous["participants"]))]
    leader = next((cat for cat in people if cat.ID == previous["leader"]), None)
    leader = leader or max(
        people,
        key=lambda cat: (patrol_planning._skill(cat, "border"), cat.experience, cat.ID),
    )
    route(previous["report_order"], people, leader.ID, period)
    provider(source, expected)
    if activities.current(game) != value or patrol_planning.editable(
        previous, owner, game
    ):
        raise activities.ActivityError(
            "The Clan’s duties or officers changed. Review the report again."
        )
    allowed = {
        cat.ID
        for cat in patrol_planning.candidates(
            value, owner, game, period, replacing=identifier
        )
    }
    if any(cat.ID not in allowed for cat in people):
        raise activities.ActivityError(
            "A replacement cat is no longer available. The original order is kept."
        )
    updated = deepcopy(value)
    old = next(row for row in updated["plans"] if row["id"] == identifier)
    row = activities._plan(
        game, previous["group"], leader, people, "border", previous["focus"], period
    )
    row.update(
        id=f"report_followup|{value['tick']}|{previous['group']}|{len(value['plans'])}",
        decided_by=actor.ID,
        planning_order=dict(issuer=actor.ID, role=command(owner, game)),
        report_order=dict(previous["report_order"], issuer=actor.ID, planner=actor.ID),
        destination=deepcopy(previous["destination"]),
        replaces=identifier,
    )
    old.update(
        status="cancelled",
        reason=str(actor.name)
        + " replaced the unavailable crew without changing the report or destination.",
        superseded_by=row["id"],
    )
    updated["plans"].append(row)
    updated.pop(patrol_planning.KEY, None)
    activities._check_plan(row, value["tick"])
    time_slots.validate(updated)
    activities._write(game, updated)
    return row


def register(game, owner):
    if optional_callback(game, "weekly.report-order.arrange") is not None:
        return
    from wilder_worlds_core.services import register_optional_callbacks

    register_optional_callbacks(
        game,
        {
            "weekly.report-order.find": lambda source: existing(game, source),
            "weekly.report-order.arrange": lambda source, expected, join=False: arrange(
                owner, game, source, expected, join=join
            ),
            "weekly.report-order.cancel": lambda source, identifier, revision: cancel(
                owner, game, source, identifier, revision
            ),
            "weekly.report-order.review": lambda source, identifier, revision: review(
                owner, game, source, identifier, revision
            ),
            "weekly.report-order.repair": lambda source, expected, identifier, revision: (
                repair(owner, game, source, expected, identifier, revision)
            ),
        },
    )


def cancel(owner, game, source, identifier, revision):
    row = existing(game, source)
    if row is None or (row["id"], row["revision"]) != (identifier, revision):
        raise activities.ActivityError(
            "The assigned follow-up changed. Review its current crew."
        )
    reason = patrol_planning.editable(row, owner, game)
    if reason:
        raise activities.ActivityError(reason)
    updated = deepcopy(activities.current(game))
    row = next(row for row in updated["plans"] if row["id"] == identifier)
    row.update(
        status="cancelled",
        reason=str(game.clan.your_cat.name) + " withdrew this unstarted follow-up.",
    )
    updated.pop(patrol_planning.KEY, None)
    activities._write(game, updated)
    return row
