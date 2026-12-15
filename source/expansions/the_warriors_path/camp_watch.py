from copy import deepcopy
from hashlib import sha256
from html import escape
from wilder_worlds_core.hearing_jurisdiction import current_group, official


def ensure(value, owner, game):
    from . import activities, time_slots

    group = current_group(game.clan.your_cat, game.clan)
    existing = [
        row for row in value["plans"] if row.get("camp_watch") and row["group"] == group
    ]
    if existing or group is None or group in value.get("watch_reviewed_groups", []):
        return value, False
    value = deepcopy(value)
    value.setdefault("watch_reviewed_groups", []).append(group)
    guards = [
        cat
        for cat in owner.all_cats.values()
        if cat is not game.clan.your_cat
        and str(cat.status.rank) == "warrior"
        and cat.moons >= 12
        and activities.fit(cat, group, game)
        and not any(
            cat.ID in row["participants"] and time_slots.reserved(row)
            for row in value["plans"] + value.get("personal_outings", [])
        )
    ]

    if len(guards) < 2:
        return value, True
    guards.sort(key=lambda cat: cat.ID)
    index = int.from_bytes(
        sha256((str(value["tick"]) + "|" + group + "|watch").encode()).digest()[:4],
        "big",
    ) % len(guards)
    guard = guards[index]
    authority = (
        official(owner, game.clan, group, "deputy")
        or official(owner, game.clan, group, "leader")
        or guard
    )
    row = activities._plan(
        game, group, guard, [guard], "camp", "night camp watch", "night"
    )
    row.update(
        id="night_watch|" + str(value["tick"]) + "|" + group,
        camp_watch=True,
        decided_by=authority.ID,
    )
    updated = deepcopy(value)
    updated["plans"].append(row)
    time_slots.validate(updated)
    return updated, True


def guard(game, owner, meeting):
    from . import activities

    if meeting["period"] != "night":
        return None
    for row in activities.current(game)["plans"]:
        if (
            row.get("camp_watch")
            and row["group"] == meeting["group"]
            and row["status"] == "planned"
        ):
            cat = owner.all_cats.get(row["leader"])
            if (
                cat is not None
                and cat.ID not in meeting["participants"]
                and activities.fit(cat, row["group"], game)
            ):
                return cat
    return None


def dismiss(game, owner, meeting, actor, cat):
    from . import activities

    if guard(game, owner, meeting) is not cat:
        return False
    role = str(actor.status.rank)
    if (
        role not in ("leader", "deputy")
        or official(owner, game.clan, meeting["group"], role) is not actor
    ):
        return False
    row = next(
        row
        for row in activities.current(game)["plans"]
        if row.get("camp_watch")
        and row["leader"] == cat.ID
        and row["status"] == "planned"
    )
    row.update(
        status="completed",
        kind="rest",
        focus="released from night camp watch",
        summary=escape(
            f"{actor.name} ordered {cat.name} to go to bed early. The night watch was left uncovered."
        ),
        released_by=actor.ID,
        watch_uncovered=True,
    )
    activities.journal(game).dirty = True
    return True


def finish(game, owner, row):
    cat = owner.all_cats[row["leader"]]
    row.update(
        status="completed",
        summary=escape(f"{cat.name} kept the assigned night camp watch."),
    )
    from . import activities

    activities.journal(game).dirty = True
    return True, row["summary"]
