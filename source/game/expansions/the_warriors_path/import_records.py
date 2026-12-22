import math


def issues(cats):
    found = []
    for cat in cats:
        beginning = cat.history.beginning
        if beginning is None:
            continue
        if not isinstance(beginning, dict):
            found.append(dict(cat=str(cat.ID), field="history.beginning"))
            continue

        def bad(path):
            found.append(dict(cat=str(cat.ID), field="history.beginning." + path))

        def fields(
            record, root, *, integers=(), numbers=(), strings=(), booleans=(), ids=()
        ):
            for key in integers:
                if key in record and (type(record[key]) is not int or record[key] < 0):
                    bad(root + "." + key)
            for key in numbers:
                if key in record and (
                    type(record[key]) not in (int, float)
                    or (type(record[key]) is float and not math.isfinite(record[key]))
                    or record[key] < 0
                ):
                    bad(root + "." + key)
            for key in strings:
                if key in record and not isinstance(record[key], str):
                    bad(root + "." + key)
            for key in booleans:
                if key in record and type(record[key]) is not bool:
                    bad(root + "." + key)
            for key in ids:
                if (
                    key in record
                    and record[key] is not None
                    and not isinstance(record[key], str)
                ):
                    bad(root + "." + key)

        for key in ("training_hollow", "brook_tick_duty", "brook_warrior_assessment"):
            if key not in beginning:
                continue
            record = beginning[key]
            if not isinstance(record, dict):
                bad(key)
                continue
            if key == "training_hollow":
                fields(
                    record,
                    key,
                    integers=("moon",),
                    numbers=("gain", "points", "experience_gain"),
                    strings=("focus",),
                    booleans=("solo",),
                    ids=("mentor",),
                )
            elif key == "brook_tick_duty":
                fields(
                    record,
                    key,
                    integers=(
                        "assigned_moon",
                        "months",
                        "completed_moon",
                        "assigned_week_tick",
                        "until_week_tick",
                        "completed_week_tick",
                    ),
                    strings=(
                        "status",
                        "reason",
                        "authority_role",
                        "mood",
                        "source_event_id",
                        "location",
                        "offense_event",
                    ),
                    booleans=("apprentice_at_assignment",),
                    ids=("authority_id",),
                )
                if any(
                    field in record
                    for field in (
                        "assigned_week_tick",
                        "until_week_tick",
                        "completed_week_tick",
                    )
                ):
                    from .duty import weekly_deadline

                    if weekly_deadline(record) is None:
                        bad(key + ".weekly_deadline")
                    elif "completed_week_tick" in record and (
                        type(record["completed_week_tick"]) is not int
                        or record["completed_week_tick"] < record["until_week_tick"]
                    ):
                        bad(key + ".completed_week_tick")
                if "status" in record and record["status"] not in (
                    "active",
                    "completed",
                    "cancelled",
                ):
                    bad(key + ".status")
                if record.get("status") == "active" and "assigned_moon" not in record:
                    bad(key + ".assigned_moon")
            else:
                fields(
                    record,
                    key,
                    integers=("retry_moon", "retry_week_tick", "passed_moon"),
                    booleans=("passed",),
                )
                attempts = record.get("attempts")
                if not isinstance(attempts, list):
                    bad(key + ".attempts")
                    continue
                for index, attempt in enumerate(attempts):
                    path = key + ".attempts." + str(index)
                    if not isinstance(attempt, dict):
                        bad(path)
                        continue
                    if "moon" not in attempt:
                        bad(path + ".moon")
                    fields(
                        attempt,
                        path,
                        integers=("moon", "week_tick"),
                        numbers=("chance",),
                        strings=("task", "text"),
                        booleans=("passed", "manual"),
                        ids=("mentor",),
                    )
                    if (
                        type(attempt.get("chance")) in (int, float)
                        and attempt["chance"] > 1
                    ):
                        bad(path + ".chance")
        key = "brook_warrior_assessment_records"
        if key in beginning:
            records = beginning[key]
            if not isinstance(records, list):
                bad(key)
                continue
            for index, record in enumerate(records):
                path = key + "." + str(index)
                if not isinstance(record, dict):
                    bad(path)
                else:
                    fields(
                        record,
                        path,
                        integers=("moon",),
                        strings=("text",),
                        booleans=("passed",),
                        ids=("apprentice",),
                    )
    return found
