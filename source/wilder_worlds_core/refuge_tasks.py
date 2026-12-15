from copy import deepcopy
from html import escape

from .services import history_beginning
from .hearing_jurisdiction import current_group

KEY = "ww_refuge_task_times"
PERIODS = ("dawn", "daytime", "dusk")
CHOICES = {
    "prey": (
        (
            "wait",
            "Wait for a clear catch",
            "Wait downwind for prey to move clear of cover.",
            0.06,
        ),
        (
            "cover",
            "Use the cover",
            "Work closer through cover before attempting the catch.",
            0.03,
        ),
        (
            "rush",
            "Try a quick pursuit",
            "Risk a quick pursuit before the prey can hide.",
            -0.10,
        ),
    ),
    "boundary": (
        (
            "markers",
            "Check the scent markers",
            "Stop at the scent markers and check each turn with the guide.",
            0.06,
        ),
        (
            "landmarks",
            "Remember the landmarks",
            "Follow the guide while remembering the landmarks along the boundary.",
            0.03,
        ),
        (
            "demonstrate",
            "Try leading the return",
            "Attempt the return route without asking the guide for directions.",
            -0.06,
        ),
    ),
    "clinic": (
        (
            "count",
            "Count the sound supplies",
            "Separate unusable herbs and count the sound stock carefully.",
            0.06,
        ),
        (
            "compare",
            "Compare supplies and needs",
            "Compare the current stock with the supplies the medicine den needs.",
            0.03,
        ),
        (
            "quick",
            "Make a quick inspection",
            "Try to identify shortages with a quick inspection of the store.",
            -0.10,
        ),
    ),
}


PERFORMED = {
    "wait": "waits downwind for prey to move clear of cover.",
    "cover": "works closer through cover before attempting a catch.",
    "rush": "risks a quick pursuit before the prey can hide.",
    "markers": "stops at the scent markers and checks each turn with the guide.",
    "landmarks": "follows the guide while studying the landmarks along the boundary.",
    "demonstrate": "tries leading the return route without asking for directions.",
    "count": "checks each stored bundle before recording the sound herb stock.",
    "compare": "compares the current herb stock with the medicine den’s needs.",
    "quick": "makes a quick inspection of the herb store for shortages.",
}


def prepare(actor, row, owner, game, *, period, approach):
    from . import allegiance

    if reason := allegiance.attempt_error(actor, row, owner, game):
        raise ValueError(reason)
    if period not in PERIODS:
        raise ValueError("Choose Dawn, Day or Dusk for the receiving Clan task.")
    choice = next((item for item in CHOICES[row["task"]] if item[0] == approach), None)
    if choice is None:
        raise ValueError("Choose how you will approach the task.")
    leader = owner.all_cats[row["leader"]]
    guide = owner.all_cats.get(row["guide"])
    from .refuge_escort import party

    escorts = party(actor, row["destination"], owner, game)
    if escorts and row.get("parent_escort") != escorts[0].ID:
        raise ValueError(
            "The agreed parent escort changed. Withdraw and review the request."
        )
    people = [actor, leader] + ([guide] if guide is not None else []) + escorts
    if any(cat.not_working() for cat in people):
        raise ValueError("Wait until all task participants have recovered.")
    check = allegiance.feature(game, "the-warriors-path.refuge-task-time")
    if check is not None:
        if reason := check(owner, game, people, period):
            raise ValueError(reason)
    else:
        from . import refuge_family

        appointments = allegiance.feature(game, "interwoven-fates.trial-appointments")
        for cat in people:
            if cat.ID in getattr(game, "patrolled", ()):
                raise ValueError(str(cat.name) + " has already used their patrol time.")
            times = (
                allegiance.contact_appointments(cat, game)
                + appointments_for(cat, game)
                + refuge_family.appointments(cat, game)
            )
            if appointments is not None:
                times += appointments(cat, game)
            if any(
                ("dawn", "daytime", "dusk", "night").index(item["period"])
                > PERIODS.index(period)
                for item in times
            ):
                raise ValueError(
                    "That time has already passed for "
                    + str(cat.name)
                    + ". Choose a later time."
                )
            if any(item["period"] == period for item in times):
                raise ValueError(
                    str(cat.name) + " already has a commitment at this time."
                )
    provider = allegiance.feature(game, "beyond-the-borders.joining-location")
    task = {"id": "night_watch" if row["task"] == "clinic" else row["task"]}
    location = (
        provider(leader, task)
        if provider is not None
        else dict(
            schema=1,
            source="native",
            group=row["destination"],
            revision=None,
            name=allegiance.clan_label(game.clan, row["destination"])
            + (
                " medicine den"
                if row["task"] == "clinic"
                else " borders"
                if row["task"] == "boundary"
                else " hunting grounds"
            ),
            sites=[],
        )
    )
    if (
        not isinstance(location, dict)
        or location.get("group") != row["destination"]
        or not isinstance(location.get("name"), str)
        or not location["name"]
    ):
        raise ValueError(
            "The receiving Clan has no suitable known destination for this task."
        )
    from .ground_conditions import snapshot

    conditions = snapshot(game, row["destination"], leader)
    path = {"prey": "HUNTER", "boundary": "TRACKER", "clinic": "HEALER"}[row["task"]]
    chance = min(
        0.96,
        max(
            0.05,
            0.76
            + 0.035 * allegiance._tier(actor, path)
            + min(0.08, actor.experience / 2000)
            + choice[3]
            - (0.025 if row["task"] != "clinic" and conditions.get("wet") else 0),
        ),
    )
    return dict(
        schema=1,
        application=row["id"],
        revision=allegiance.read(actor)["revision"],
        tick=allegiance.tick(game),
        period=period,
        approach=choice[0],
        label=choice[1],
        action=choice[2],
        performed=str(actor.name)
        + " "
        + PERFORMED[choice[0]]
        + (
            " "
            + str(escorts[0].name)
            + " accompanies the apprentice throughout the task."
            if escorts
            else ""
        ),
        chance=chance,
        participants=[cat.ID for cat in people],
        names={cat.ID: str(cat.name) for cat in people},
        location=deepcopy(location),
        conditions=deepcopy(conditions),
        stock=allegiance._stock(game, row["destination"])
        if row["task"] == "clinic"
        else None,
    )


def appointments_for(cat, game, *, previous=False):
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
        raise ValueError("The saved refuge task times need review.")
    now = tick(game)
    for row in rows:
        if (
            not isinstance(row, dict)
            or row.get("status") != "completed"
            or row.get("period") not in PERIODS
            or type(row.get("tick")) is not int
            or not 0 <= row["tick"] <= now
            or not isinstance(row.get("participants"), list)
            or cat.ID not in row["participants"]
            or len(set(row["participants"])) != len(row["participants"])
            or not isinstance(row.get("id"), str)
            or not row["id"]
            or row.get("refuge_task") is not True
        ):
            raise ValueError("A saved refuge task time needs review.")
    return [deepcopy(row) for row in rows if row["tick"] == now - int(previous)]


def record(actor, people, row, plan, text, changes, game):
    entry = dict(
        id="refuge-task|" + row["id"] + "|" + str(len(row["attempts"])),
        tick=plan["tick"],
        period=plan["period"],
        status="completed",
        kind="camp",
        focus="refuge joining task",
        leader=actor.ID,
        decided_by=actor.ID,
        revision=0,
        requests={},
        mentors={},
        private=True,
        refuge_task=True,
        participants=list(plan["participants"]),
        names=dict(plan["names"]),
        destination=deepcopy(plan["location"]),
        summary=escape(text),
        effects=deepcopy(changes),
    )
    for cat in people:
        owned = dict(entry, group=current_group(cat, game.clan))
        history_beginning(cat).setdefault(KEY, []).append(deepcopy(owned))
        if getattr(game, "_ww_weekly_loop_enabled", False):
            from .recovery_care import record_activity

            record_activity(game, cat, owned)
