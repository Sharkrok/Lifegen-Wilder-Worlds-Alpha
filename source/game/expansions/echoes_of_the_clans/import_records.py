from math import isfinite
from .state import KEY, review, player_group
from .selection import selected


def require(condition, field):
    if not condition:
        raise ValueError(field)


def strings(value):
    return isinstance(value, list) and all(isinstance(i, str) and i for i in value)


def changes(value):
    fields = {"like", "trust", "respect", "comfort", "romance", "dislike", "jealousy"}
    return isinstance(value, list) and all(
        isinstance(row, dict)
        and set(row) <= fields
        and all(
            type(n) in (int, float) and isfinite(n) and -200 <= n <= 200
            for n in row.values()
        )
        for row in value
    )


def fact(row, moon):
    return (
        isinstance(row, dict)
        and all(
            isinstance(row.get(k), str) and row[k] for k in ("group", "key", "text")
        )
        and strings(row.get("ids"))
        and type(row.get("moon")) is int
        and 0 <= row["moon"] <= moon
    )


def report(row, moon, owner_id):
    require(row.get("flow_version") == 2, "reports.pre_flow_review_required")
    require(row.get("mc_id", owner_id) == owner_id, "reports.mc_id")
    if "medical_lessons" in row:
        from .medical_lessons import review as review_medical_lessons

        review_medical_lessons(row, moon)
    delegates = row["delegations"]
    attendance = row.get("attendance")
    require(
        isinstance(attendance, dict) and set(attendance) == set(delegates),
        "reports.attendance",
    )
    for group, rows in attendance.items():
        require(
            isinstance(rows, list)
            and all(
                isinstance(r, dict)
                and all(
                    isinstance(r.get(k), str) and r[k] for k in ("id", "name", "role")
                )
                for r in rows
            ),
            "reports.attendance",
        )
        require(
            [r["id"] for r in rows] == delegates[group], "reports.attendance.identities"
        )
    for name in ("labels", "logos"):
        require(
            isinstance(row.get(name), dict)
            and set(row[name]) == set(delegates)
            and all(
                isinstance(v, str) or name == "logos" and v is None
                for v in row[name].values()
            ),
            "reports." + name,
        )
    if "selection" in row:
        require(
            bool(row["selection"]), "reports.empty_legacy_selection_review_required"
        )
        chosen = selected(row)
        if row.get("selection_committed"):
            require(chosen == delegates, "reports.selection.identities")
    if row.get("visit_version") == 1:
        phase = row.get("phase")
        if phase == "selection":
            require(
                row.get("selection_pending") is True
                and not row.get("selection_committed", False),
                "reports.selection.flags",
            )
        else:
            require(
                row.get("selection_committed") is True
                and row.get("selection_pending") is False,
                "reports.selection.flags",
            )
        if phase in ("farewell", "completed", "absent"):
            require(row["resolved"], "reports.resolved")
        if phase == "absent":
            require(not row["attended"], "reports.attended")
    require(
        isinstance(row.get("facts", []), list)
        and all(fact(r, moon) for r in row.get("facts", [])),
        "reports.facts",
    )
    for name in ("social", "diplomatic_outcomes", "player_interactions"):
        rows = row.get(name, [])
        require(isinstance(rows, list), "reports." + name)
        for event in rows:
            require(
                isinstance(event, dict)
                and isinstance(event.get("text"), str)
                and strings(event.get("ids")),
                "reports." + name,
            )
            if "changes" in event:
                require(changes(event["changes"]), "reports." + name + ".changes")
            if name == "player_interactions":
                require(
                    len(event.get("changes", [])) == 2,
                    "reports.player_interactions.changes",
                )
    if row.get("diplomatic_outcomes"):
        require(row.get("diplomacy_committed") is True, "reports.diplomacy_committed")
    choices = row.get("diplomacy", {})
    require(
        isinstance(choices, dict)
        and all(
            group in delegates
            and group != player_group(row)
            and action in ("befriend", "provoke")
            for group, action in choices.items()
        ),
        "reports.diplomacy",
    )
    if "response_changes" in row:
        require(changes(row["response_changes"]), "reports.response_changes")
    if "response_ids" in row:
        require(
            strings(row["response_ids"])
            and all(
                identifier in {i for ids in delegates.values() for i in ids}
                for identifier in row["response_ids"]
            ),
            "reports.response_ids",
        )
    if "island_layout" in row:
        layout = row["island_layout"]
        require(
            isinstance(layout, dict)
            and type(layout.get("version")) is int
            and layout["version"] == 1,
            "reports.island_layout.version",
        )
        places = layout.get("placements")
        members = {i: group for group, ids in delegates.items() for i in ids}
        require(
            isinstance(places, dict) and set(places) == set(members),
            "reports.island_layout.identities",
        )
        for identifier, pos in places.items():
            require(
                isinstance(pos, dict)
                and pos.get("group") == members[identifier]
                and all(
                    type(pos.get(axis)) in (int, float)
                    and isfinite(pos[axis])
                    and 0 <= pos[axis] <= limit
                    for axis, limit in (("x", 800), ("y", 700))
                ),
                "reports.island_layout.placement",
            )


def namespace(value, moon, owner_id):
    review(value, moon, owner_id)
    for row in value.get("reports", []):
        report(row, moon, owner_id)
    pending = value.get("pending")
    if pending:
        rows = (
            [
                r
                for r in value.get("reports", [])
                if r.get("id") == pending.get("report_id")
            ]
            if "report_id" in pending
            else [
                r for r in value.get("reports", []) if r.get("moon") == pending["moon"]
            ]
        )
        require(len(rows) == 1, "pending.report")
        contact = pending.get("contact_id")
        require(
            contact is None
            or isinstance(contact, str)
            and any(
                contact in ids
                for group, ids in rows[0]["delegations"].items()
                if group != player_group(rows[0])
            ),
            "pending.contact_id",
        )
        if "choices" in pending:
            require(
                strings(pending["choices"])
                and len(set(pending["choices"])) == len(pending["choices"])
                and set(pending["choices"]) <= {"listen", "mediate", "speak", "auto"},
                "pending.choices",
            )
    for key in ("last_optional_attendance",):
        if key in value:
            require(type(value[key]) is int and -10000 <= value[key] <= moon, key)
    if "announced_facts" in value:
        require(strings(value["announced_facts"]), "announced_facts")
    for key in (
        "herb_snapshot",
        "fact_snapshot",
        "public_former_leaders",
        "pending_foreign_deaths",
    ):
        if key in value:
            require(isinstance(value[key], dict), key)
    if "supply_snapshot" in value:
        stores = value["supply_snapshot"]
        require(isinstance(stores, dict), "supply_snapshot")
        for group, stock in stores.items():
            require(
                isinstance(group, str) and group
                and isinstance(stock, dict) and stock
                and set(stock) <= {"herbs", "prey"}
                and ("prey" not in stock or type(stock["prey"]) is bool)
                and ("herbs" not in stock or (
                    strings(stock["herbs"])
                    and len(stock["herbs"]) == len(set(stock["herbs"]))
                )),
                "supply_snapshot.stock",
            )
    for key, n in value.get("herb_snapshot", {}).items():
        require(
            isinstance(key, str) and type(n) in (int, float) and isfinite(n) and n >= 0,
            "herb_snapshot",
        )
    for identifier, row in value.get("fact_snapshot", {}).items():
        require(
            isinstance(identifier, str)
            and isinstance(row, dict)
            and all(isinstance(row.get(k), str) for k in ("name", "role", "group"))
            and type(row.get("dead")) is bool
            and type(row.get("moons")) is int
            and row["moons"] >= -1
            and strings(row.get("illnesses")),
            "fact_snapshot",
        )
    for group, row in value.get("public_former_leaders", {}).items():
        from .news import VACANCY_REASONS

        require(
            isinstance(group, str)
            and isinstance(row, dict)
            and all(isinstance(row.get(k), str) and row[k] for k in ("id", "name"))
            and type(row.get("moon")) is int
            and 0 <= row["moon"] <= moon,
            "public_former_leaders",
        )
        require(
            "reason" not in row
            or isinstance(row["reason"], str)
            and row["reason"] in VACANCY_REASONS,
            "public_former_leaders.reason",
        )
    if "fact_snapshot_moon" in value:
        require(
            type(value["fact_snapshot_moon"]) is int
            and 0 <= value["fact_snapshot_moon"] <= moon,
            "fact_snapshot_moon",
        )
    from .leadership import saved_absences

    saved_absences(value, moon)
    from .territory_records import review as review_territory

    review_territory(value, moon)
    if "pending_foreign_deaths" in value:
        require(
            all(
                fact(row, moon) and row["key"] == key
                for key, row in value["pending_foreign_deaths"].items()
            ),
            "pending_foreign_deaths",
        )


def issues(cats, *, current_moon, current_tick=None, historical_lookup=None):
    require(type(current_moon) is int and current_moon >= 0, "current_moon")
    current_tick = current_moon * 4 if current_tick is None else current_tick
    require(
        type(current_tick) is int and current_tick // 4 == current_moon, "current_tick"
    )
    cats = tuple(cats)
    known = {str(cat.ID) for cat in cats}
    reports = [
        row
        for cat in cats
        if isinstance(cat.history.beginning, dict)
        for value in [cat.history.beginning.get(KEY)]
        if isinstance(value, dict) and isinstance(value.get("reports"), list)
        for row in value["reports"]
        if isinstance(row, dict)
    ]
    found = []
    for cat in cats:
        beginning = cat.history.beginning
        if beginning is None:
            continue
        if not isinstance(beginning, dict):
            found.append(dict(cat=str(cat.ID), field="history.beginning"))
            continue
        from wilder_worlds_core.death_record_review import review as review_deaths
        from .hearing_records import review as review_hearing
        from .private_deaths import review as review_private
        from .private_lives import review as review_lives

        for field, check in (
            (
                "death_records",
                lambda: review_deaths(beginning, str(cat.ID), current_tick, reports),
            ),
            (
                "brook_murder_trial",
                lambda: review_hearing(cat, current_moon, reports, known),
            ),
            (
                "private_death_records",
                lambda: review_private(beginning, str(cat.ID), current_tick),
            ),
            ("private_life_records", lambda: review_lives(cat, current_tick)),
        ):
            try:
                check()
            except (ValueError, TypeError, KeyError, AttributeError) as error:
                found.append(
                    dict(
                        cat=str(cat.ID),
                        field="history.beginning." + field,
                        issue=str(error),
                    )
                )
        if "gathering_last_attended" in beginning:
            age = beginning["gathering_last_attended"]
            if type(age) is not int or not -10000 <= age <= current_moon:
                found.append(
                    dict(
                        cat=str(cat.ID),
                        field="history.beginning.gathering_last_attended",
                    )
                )
        if KEY not in beginning:
            continue
        try:
            namespace(beginning[KEY], current_moon, str(cat.ID))
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            found.append(
                dict(
                    cat=str(cat.ID), field="history.beginning." + KEY, issue=str(error)
                )
            )
    from .private_deaths import review_links, LinkError

    try:
        review_links(cats, current_tick, historical_lookup=historical_lookup)
    except LinkError as error:
        found.append(
            dict(
                cat=error.cat,
                field="history.beginning.private_death_links",
                issue=str(error),
            )
        )
    return found
