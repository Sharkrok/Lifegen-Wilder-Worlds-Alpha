from copy import deepcopy

KEY = "brook_prophecies"
LEDGER = "brook_prophecy_ledger"
KNOWN = frozenset(
    (
        "version",
        "clan",
        "revision",
        "last_given",
        "active",
        "completed",
        "processed_moon",
        "used_prophecies",
        "landmarks",
        "alliances",
        "knowledge_shares",
    )
)
STAGES = frozenset(
    ("calling", "preparing", "outward", "trial", "returning", "watching")
)
OUTCOMES = frozenset(("fulfilled", "unfulfilled", "lost", "withdrawn", "declined"))
ARC_KNOWN = frozenset(
    (
        "id",
        "quest",
        "receiver",
        "started",
        "stage",
        "party",
        "progress",
        "last_action",
        "caution",
        "setbacks",
        "journal",
        "role_choice",
        "gift",
        "threat",
        "contact_blocked",
        "knowledge",
        "receivers",
        "original_receivers",
        "receiver_roles",
        "rescue_target",
        "context",
        "related_events",
        "names",
        "gift_role",
        "chosen",
        "stage_moon",
        "trial_choice",
        "success",
        "success_chance",
        "aborted",
        "participants",
        "concluded",
        "outcome",
        "encounter_rolls",
        "inheritors",
        "interpretations",
        "ww_resources",
        "ww_stage_tick",
        "ww_started_tick",
        "ww_journey_clan",
    )
)
GIFT_KNOWN = frozenset(("kind", "cat", "granted", "used", "ended"))
GIFT_KINDS = frozenset(("life_guard", "dreamwalking", "truthsense"))


class StateError(ValueError):
    pass


def require(condition, field):
    if not condition:
        raise StateError("Prophecy record needs review: " + field)


def ids(values, field):
    require(
        isinstance(values, list)
        and all(isinstance(v, str) and v for v in values)
        and len(values) == len(set(values)),
        field,
    )


def date(value, moon, field, *, optional=False):
    require(
        optional and value is None or type(value) is int and 0 <= value <= moon, field
    )


def gift_record(gift, started, moon, *, concluded=None):

    if gift is None:
        return
    require(
        isinstance(gift, dict)
        and isinstance(gift.get("kind"), str)
        and gift["kind"] in GIFT_KINDS,
        "gift kind",
    )
    require(isinstance(gift.get("cat"), str) and bool(gift["cat"]), "gift bearer")
    date(gift.get("granted"), moon, "gift granted")
    require(gift["granted"] >= started, "gift grant order")
    require("ended" in gift, "gift end receipt")
    date(gift["ended"], moon, "gift ended", optional=True)
    end = gift["ended"]
    require(end is None or end >= gift["granted"], "gift end order")
    if concluded is not None:
        require(end == concluded, "concluded gift end")
    used = gift.get("used")
    require(isinstance(used, dict), "gift usage")
    for key in ("dream", "revival"):
        if key in used:
            date(used[key], moon, "gift usage date")
            require(
                gift["granted"] <= used[key] <= (moon if end is None else end),
                "gift usage order",
            )
            require(
                (key == "dream" and gift["kind"] == "dreamwalking")
                or (key == "revival" and gift["kind"] == "life_guard"),
                "gift usage kind",
            )


def arc(row, moon, *, completed=False, clan=None):
    require(isinstance(row, dict), "arc")
    quest = row.get("quest")
    require(
        isinstance(quest, dict)
        and all(
            isinstance(quest.get(k), str) and quest[k]
            for k in (
                "id",
                "family",
                "title",
                "omen",
                "destination",
                "objective",
                "obstacle",
                "solution",
            )
        )
        and type(quest.get("min_moons")) is int
        and quest["min_moons"] > 0,
        "quest",
    )
    date(row.get("started"), moon, "started")
    require(row.get("id") == str(row["started"]) + "|" + quest["id"], "arc identity")
    require(isinstance(row.get("receiver"), str) and row["receiver"], "receiver")
    if "ww_journey_clan" in row:
        require(
            isinstance(row["ww_journey_clan"], str) and bool(row["ww_journey_clan"]),
            "journey Clan",
        )
    ids(row.get("party"), "party")
    for field in ("receivers", "original_receivers", "chosen", "participants"):
        if field in row:
            ids(row[field], field)
    require(
        isinstance(row.get("journal"), list)
        and all(isinstance(v, dict) for v in row["journal"]),
        "journal",
    )
    if "knowledge" in row:
        require(
            isinstance(row["knowledge"], list)
            and all(isinstance(v, dict) for v in row["knowledge"]),
            "knowledge",
        )
    if completed:
        require(
            row.get("stage") == "concluded"
            and isinstance(row.get("outcome"), str)
            and row["outcome"] in OUTCOMES,
            "conclusion",
        )
        date(row.get("concluded"), moon, "concluded")
        require(row["concluded"] >= row["started"], "conclusion order")
    else:
        require(isinstance(row.get("stage"), str) and row["stage"] in STAGES, "stage")
    for field in ("stage_moon", "last_action"):
        if field in row:
            date(row[field], moon, field, optional=field == "last_action")
            require(
                row[field] is None or row[field] >= row["started"], field + " order"
            )
    for field, lunar in (
        ("ww_stage_tick", "stage_moon"),
        ("ww_started_tick", "started"),
    ):
        if field in row:
            require(
                type(row[field]) is int
                and row[field] >= 0
                and row[field] <= moon * 4 + 3
                and row[field] // 4 == row.get(lunar),
                field,
            )
    for field in ("progress", "caution", "setbacks"):
        if field in row:
            require(type(row[field]) is int and row[field] >= 0, field)
    if "interpretations" in row:
        from .interpretations import review_arc

        review_arc(row, moon)
    if "ww_resources" in row:
        from .resource_receipt import review as review_resources

        review_resources(row["ww_resources"], row, clan, moon)
    gift_record(
        row.get("gift"),
        row["started"],
        moon,
        concluded=row["concluded"] if completed else None,
    )
    return row


def validate(state, clan, moon):
    require(
        isinstance(clan, str) and clan and type(moon) is int and moon >= 0,
        "world/clock",
    )
    require(
        isinstance(state, dict)
        and type(state.get("version")) is int
        and state["version"] == 1
        and state.get("clan") == clan
        and type(state.get("revision")) is int
        and state["revision"] >= 0,
        "version/world/revision",
    )
    for field in ("last_given", "processed_moon"):
        require(field in state, field)
        date(state[field], moon, field, optional=True)
    require("active" in state and isinstance(state.get("completed"), list), "arcs")
    ids(state.get("used_prophecies", []), "used_prophecies")
    completed = state["completed"]
    for row in completed:
        arc(row, moon, completed=True, clan=clan)
    require(
        len({row["id"] for row in completed}) == len(completed), "duplicate archive"
    )
    if state["active"] is not None:
        active = arc(state["active"], moon, clan=clan)
        require(
            active["id"] not in {row["id"] for row in completed},
            "active/archive conflict",
        )
        require(state["last_given"] == active["started"], "last call")
    if "knowledge_shares" in state:
        from .knowledge_sharing import validate as review_shares

        review_shares(state, moon)
    return state


def beginning(cat):
    value = cat.history.beginning
    require(value is None or isinstance(value, dict), "history")
    return value or {}


def empty(clan):
    return dict(
        version=1,
        clan=clan,
        revision=0,
        last_given=None,
        active=None,
        completed=[],
        processed_moon=None,
        used_prophecies=[],
    )


def retain_unknown(current, updated, known):
    for name, value in current.items():
        if name not in known:
            require(
                name not in updated or updated[name] == value, "changed unknown field"
            )
            updated[name] = deepcopy(value)


def preserve_arc(current, updated):

    for field in (
        "id",
        "quest",
        "started",
        "ww_started_tick",
        "context",
        "threat",
        "rescue_target",
        "ww_journey_clan",
    ):
        if field in current:
            require(updated.get(field) == current[field], "changed call context")
    for field in ("journal", "knowledge", "related_events", "original_receivers"):
        if field in current:
            before, after = current[field], updated.get(field)
            require(
                isinstance(after, list) and after[: len(before)] == before,
                "lost arc evidence",
            )
    for field in ("interpretations", "encounter_rolls"):
        if field in current:
            require(
                isinstance(current[field], dict)
                and isinstance(updated.get(field), dict)
                and all(
                    key in updated[field] and updated[field][key] == value
                    for key, value in current[field].items()
                ),
                "lost saved reading or encounter roll",
            )
    if "ww_resources" in current:
        before = current["ww_resources"]
        after = updated.get("ww_resources")
        require(isinstance(after, dict), "lost journey resource receipt")
        for field in (
            "version",
            "key",
            "party",
            "departure_tick",
            "packed_prey",
            "packed_herbs",
        ):
            require(
                after.get(field) == before[field], "changed journey departure receipt"
            )
        if before["disposition"] != "away":
            require(after == before, "reopened journey resource settlement")
    retain_unknown(current, updated, ARC_KNOWN)
    if isinstance(current.get("gift"), dict):
        require(isinstance(updated.get("gift"), dict), "lost gift receipt")
        for field in ("kind", "cat", "granted"):
            require(
                updated["gift"].get(field) == current["gift"].get(field),
                "changed gift identity",
            )
        before, after = current["gift"], updated["gift"]
        if before.get("ended") is not None:
            require(after.get("ended") == before["ended"], "reopened gift")
        for key, value in before.get("used", {}).items():
            require(key in after.get("used", {}), "lost gift usage")
            if key in ("dream", "revival"):
                require(after["used"][key] >= value, "rewound gift usage")
            else:
                require(after["used"][key] == value, "changed unknown gift usage")
        retain_unknown(current["gift"], updated["gift"], GIFT_KNOWN)


def read(cats, clan, moon):

    validate(empty(clan), clan, moon)
    rows, used = [], set()
    for cat in cats:
        history = beginning(cat)
        ledger = history.get(LEDGER, [])
        ids(ledger, "ledger")
        used.update(ledger)
        if KEY not in history:
            continue
        row = history[KEY]
        require(isinstance(row, dict), "state")
        if row.get("clan") != clan:
            continue
        validate(row, clan, moon)
        rows.append(row)
        used.update(row.get("used_prophecies", []))
        used.update(v["quest"]["id"] for v in row["completed"])
        if row["active"]:
            used.add(row["active"]["quest"]["id"])
    if not rows:
        result = empty(clan)
    else:
        revision = max(row["revision"] for row in rows)
        latest = [row for row in rows if row["revision"] == revision]
        require(all(row == latest[0] for row in latest), "conflicting current copies")
        result = deepcopy(latest[0])
        archived = {row["id"]: deepcopy(row) for row in result["completed"]}
        for row in rows:
            shares = row.get("knowledge_shares", [])
            require(
                result.get("knowledge_shares", [])[: len(shares)] == shares,
                "lost shared observation",
            )
            for name, value in row.items():
                if name not in KNOWN:
                    require(
                        name not in result or result[name] == value,
                        "conflicting unknown field",
                    )
                    result[name] = deepcopy(value)
            for old in row["completed"]:
                require(
                    old["id"] not in archived or archived[old["id"]] == old,
                    "conflicting archive",
                )
                archived.setdefault(old["id"], deepcopy(old))
        result["completed"] = sorted(
            archived.values(), key=lambda row: (row["concluded"], row["id"])
        )
    result["used_prophecies"] = sorted(used)
    validate(result, clan, moon)
    return result


def store(cats, holders, proposal, clan, moon, *, expected_revision):

    cats, holders = list(cats), list(holders)
    registry = {str(cat.ID): cat for cat in cats}
    require(len(registry) == len(cats) and bool(holders), "holders")
    require(
        len({str(cat.ID) for cat in holders}) == len(holders)
        and all(registry.get(str(cat.ID)) is cat for cat in holders),
        "holder identity",
    )
    current = read(cats, clan, moon)
    require(
        type(expected_revision) is int and expected_revision == current["revision"],
        "stale revision",
    )
    updated = deepcopy(proposal)
    validate(updated, clan, moon)
    require(updated["revision"] == expected_revision, "proposal revision")
    require(
        set(current["used_prophecies"]) <= set(updated.get("used_prophecies", [])),
        "lost ledger",
    )
    archived = {row["id"]: row for row in updated["completed"]}
    require(
        all(archived.get(row["id"]) == row for row in current["completed"]),
        "lost archive",
    )
    if current["active"]:
        ident = current["active"]["id"]
        require(
            (updated["active"] or {}).get("id") == ident or ident in archived,
            "lost active arc",
        )
        destination = (
            updated["active"]
            if (updated["active"] or {}).get("id") == ident
            else archived[ident]
        )
        preserve_arc(current["active"], destination)
    published = updated["completed"] + (
        [updated["active"]] if updated["active"] else []
    )
    require(
        {row["quest"]["id"] for row in published}
        <= set(updated.get("used_prophecies", [])),
        "missing call receipt",
    )
    retain_unknown(current, updated, KNOWN)
    for field in ("landmarks", "alliances", "knowledge_shares"):
        if field in current:
            require(
                isinstance(current[field], list)
                and isinstance(updated.get(field), list)
                and updated[field][: len(current[field])] == current[field],
                "lost journey reward",
            )
    updated["revision"] += 1
    writes = []
    for cat in holders:
        original = cat.history.beginning
        replacement = deepcopy(beginning(cat))
        replacement[KEY] = deepcopy(updated)
        replacement[LEDGER] = list(updated.get("used_prophecies", []))
        writes.append((cat.history, original, replacement))
    applied = []
    try:
        for history, original, replacement in writes:
            applied.append((history, original))
            history.beginning = replacement
    except BaseException as failure:
        rollback_errors = []
        for history, original in reversed(applied):
            try:
                history.beginning = original
            except BaseException as error:
                rollback_errors.append(error)
        if rollback_errors:
            raise StateError(
                "Prophecy history rollback could not be completed; preserve the current world for review."
            ) from failure
        raise
    from .availability import invalidate_presence

    invalidate_presence()
    return deepcopy(updated)
