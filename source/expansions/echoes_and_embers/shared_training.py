from copy import deepcopy
from hashlib import sha256
import json
from integration.quarter_moon.clock import Calendar

KEY = "ww_shared_df_training"


def identity(row):
    fields = [
        row[key]
        for key in ("world", "tick", "trainee", "patrol", "completion", "participants")
    ]
    return sha256(
        json.dumps(fields, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def valid(row):
    if (
        not isinstance(row, dict)
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or row.get("private") is not True
        or any(
            not isinstance(row.get(k), str) or not row[k]
            for k in ("world", "trainee", "patrol", "id")
        )
        or type(row.get("tick")) is not int
        or row["tick"] < 0
        or type(row.get("completion")) is not int
        or row["completion"] < 1
    ):
        return False
    ids = row.get("participants")
    if (
        not isinstance(ids, list)
        or len(ids) < 2
        or any(not isinstance(i, str) or not i for i in ids)
        or ids != sorted(set(ids))
        or row["trainee"] not in ids
    ):
        return False
    return row["id"] == identity(row)


def remember(patrol, receipt, owner, game, completion):

    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    if clock != receipt["context"][4]:
        raise ValueError("The completed training week changed")
    participants = [
        cat
        for cat in patrol.patrol_cats
        if not cat.dead and not cat.faded and cat.joined_df
    ]
    trainee = receipt["cat"]
    if trainee not in participants or len(participants) < 2:
        return False
    if len({cat.ID for cat in participants}) != len(participants) or any(
        owner.all_cats.get(cat.ID) is not cat for cat in participants
    ):
        raise ValueError("The completed training participants changed")
    row = dict(
        schema=1,
        private=True,
        world=str(game.clan.name),
        tick=clock.tick,
        trainee=trainee.ID,
        patrol=str(patrol.patrol_event.patrol_id),
        completion=completion,
        participants=sorted(cat.ID for cat in participants),
    )
    row["id"] = identity(row)
    if not valid(row):
        raise ValueError("The completed training memory needs review")
    writes = []
    for cat in participants:
        history = cat.history.beginning
        if history is not None and not isinstance(history, dict):
            raise ValueError("Training history needs review")
        old = (history or {}).get(KEY, [])
        if not isinstance(old, list):
            raise ValueError("Shared training history needs review")
        matching = [
            previous
            for previous in old
            if isinstance(previous, dict) and previous.get("id") == row["id"]
        ]
        if matching:
            if len(matching) != 1 or matching[0] != row:
                raise ValueError("Shared training memories disagree")
            continue
        writes.append((cat, deepcopy(old) + [deepcopy(row)]))
    for cat, rows in writes:
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = rows
    return bool(writes)


def shared(cat, you, game):

    if any(
        person.dead or person.faded or not person.joined_df for person in (cat, you)
    ):
        return False
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    copies = []
    participants = {cat.ID, you.ID}
    for person in (cat, you):
        history = person.history.beginning
        rows = history.get(KEY, []) if isinstance(history, dict) else []
        if not isinstance(rows, list):
            return False
        copies.append(
            {
                row["id"]: row
                for row in rows
                if valid(row)
                and row["world"] == str(game.clan.name)
                and row["tick"] <= clock.tick
                and participants <= set(row["participants"])
            }
        )
    return any(copies[1].get(uid) == row for uid, row in copies[0].items())
