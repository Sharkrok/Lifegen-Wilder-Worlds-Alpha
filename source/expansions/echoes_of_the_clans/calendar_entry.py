from .state import read
from .selection import tick

OPEN_PHASES = frozenset(("selection", "invitation", "active", "farewell"))


def _guard(game, expected_clan, expected_tick):
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
    ):
        raise ValueError("The Gathering calendar entry is stale")


def before_advance(
    game,
    *,
    expected_clan,
    expected_tick,
    worker_running,
    begin,
    auto_finish=None,
    deadline=None,
    seasonal=False,
):
    _guard(game, expected_clan, expected_tick)
    if type(worker_running) is not bool:
        raise ValueError("The native event worker state must be explicit")
    if worker_running:
        return dict(status="busy", report=None)
    saved = read(game) or {}
    unfinished = [
        row
        for row in saved.get("reports", [])
        if row.get("flow_version") == 2 and row.get("phase") in OPEN_PHASES
    ]
    if len(unfinished) > 1:
        raise ValueError("Multiple unfinished Gathering visits need review")
    if unfinished and unfinished[0].get("mc_id", str(game.clan.your_cat.ID)) != str(
        game.clan.your_cat.ID
    ):
        raise ValueError("The unfinished Gathering belongs to another player")
    report = (
        unfinished[0] if unfinished else next(reversed(saved.get("reports", [])), None)
    )
    if deadline is not None:
        required = deadline(report)
        if required is not None:
            return required
    if unfinished:
        report = unfinished[0]
        if auto_finish is not None:
            report = auto_finish(report)
        return dict(
            status="advance"
            if report.get("phase") in ("completed", "absent") and report.get("resolved")
            else "visit",
            report=report,
        )

    weekly = getattr(game, "_ww_weekly_loop_enabled", False)
    next_tick = expected_tick + (1 if weekly else 4)
    if not saved.get("pending") and next_tick % (12 if seasonal else 4):
        return dict(status="advance", report=None)
    report = begin(expected_clan=expected_clan, expected_tick=expected_tick)
    if deadline is not None:
        required = deadline(report)
        if required is not None:
            return required
    if auto_finish is not None and report.get("phase") in OPEN_PHASES:
        report = auto_finish(report)
    if report.get("phase") in OPEN_PHASES:
        return dict(status="visit", report=report)
    if report.get("phase") not in ("completed", "absent") or not report.get("resolved"):
        raise ValueError("The Gathering cannot release this calendar turn")
    return dict(status="advance", report=report)


def after_advance(game, *, expected_clan, expected_tick, deliver):
    _guard(game, expected_clan, expected_tick)
    if getattr(game, "_ww_weekly_loop_enabled", False) and expected_tick % 4:
        saved = read(game) or {}
        due = any(
            row.get("retained_visit")
            and row.get("phase") == "completed"
            and row.get("resolved")
            and not row.get("delivered")
            and row.get("delivery_moon", game.clan.age + 1) <= game.clan.age
            for row in saved.get("reports", [])
        )
        if not due:
            return []

    return deliver()
