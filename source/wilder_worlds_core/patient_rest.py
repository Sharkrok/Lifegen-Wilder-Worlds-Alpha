def recoverable(actor):
    from integration.quarter_moon.health import ILLNESSES, INJURIES

    return any(
        name != "pregnant"
        and name in catalog
        and any(
            catalog[name].weeks(row["severity"], supported=care) is not None
            for care in (True, False)
        )
        for rows, catalog in ((actor.illnesses, ILLNESSES), (actor.injuries, INJURIES))
        for name, row in rows.items()
    )


def reserve(game, actor, **kwargs):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    name = "the-warriors-path.patient-rest-time"
    if runtime is None or name not in runtime.capabilities:
        return None, ""
    try:
        return runtime.get(name)(game, actor, **kwargs)
    except ValueError as error:
        return None, str(error)


def proposal(owner, game, signature):
    from .recovery_moments import present

    actor = game.clan.your_cat
    if (
        actor.moons < 1
        or not recoverable(actor)
        or not present(actor, owner, game)
        or actor.status.is_shunned(actor.status.group_ID)
    ):
        return None
    timing, error = reserve(game, actor)
    when = (
        " This uses your "
        + dict(dawn="dawn", daytime="daytime", dusk="dusk", night="night")[
            timing["period"]
        ]
        + " activity slot."
        if timing
        else ""
    )
    opening = (
        "Settle in camp for a proper rest without waiting for a visitor. "
        "Rest supports healing at the next weekly health check; it does not remove a condition immediately. "
        "Ordinary minor illnesses can clear after a week of rest. Serious conditions and complications may need longer."
        + when
        + " Other work this week reduces the benefit of resting."
    )
    if error:
        opening += " " + error
    return dict(
        **signature,
        kind="rest",
        completed=False,
        title="Rest and recovery",
        partner=actor.ID,
        opening=opening,
        choices=[] if error else [dict(id="settle", label="Settle down to rest")],
        facts=dict(timing=timing, time_error=error),
    )


def complete(owner, game, current, text):
    from .recovery_moments import require
    from .recovery_care import record_activity

    actor = game.clan.your_cat
    identifier = "patient-rest|" + actor.ID + "|" + str(current["tick"])
    timing, error = reserve(
        game,
        actor,
        identifier=identifier,
        expected=current["facts"]["timing"],
        summary=text,
    )
    require(
        not error and timing == current["facts"]["timing"],
        error or "The rest time changed. Review your recovery time again.",
    )

    plan = dict(
        id=identifier,
        tick=current["tick"],
        status="completed",
        kind="rest",
        participants=[actor.ID],
        group=current["group"],
    )
    if actor.ID in getattr(game, "patrolled", ()):
        record_activity(
            game,
            actor,
            dict(
                plan,
                id="earlier-patrol|" + actor.ID + "|" + str(current["tick"]),
                kind="patrol",
            ),
        )
    record_activity(game, actor, plan)
    return dict(source=identifier, timing=timing)


def valid_memory(row, actor):
    rest = row.get("patient_rest")
    timing = row.get("facts", {}).get("timing")
    if (
        not isinstance(rest, dict)
        or set(rest) != {"source", "timing"}
        or rest["source"] != "patient-rest|" + actor.ID + "|" + str(row["tick"])
        or rest["timing"] != timing
        or row["participants"] != [actor.ID]
        or row["facts"].get("time_error") != ""
        or not row.get("conditions")
    ):
        return False
    return timing is None or (
        isinstance(timing, dict)
        and timing.get("tick") == row["tick"]
        and timing.get("group") == row["group"]
        and timing.get("period") in ("dawn", "daytime", "dusk", "night")
    )
