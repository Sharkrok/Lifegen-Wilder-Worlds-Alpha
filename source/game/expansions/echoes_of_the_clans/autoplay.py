from .selection import _guard, commit
from .state import read
from .transaction import changing
from . import visit


def complete(
    owner,
    game,
    identifier,
    *,
    expected_clan,
    expected_tick,
    rng,
    settings,
    duty_active=None,
):
    report = _guard(
        owner, game, identifier, expected_clan, expected_tick, allow_pending=True
    )
    if report.get("phase") in ("completed", "absent"):
        return report
    with changing(owner, game, rng=rng, owned=(settings,)):
        read(game)["auto"] = True
        if report.get("phase") == "selection":
            commit(
                owner,
                game,
                identifier,
                expected_clan=expected_clan,
                expected_tick=expected_tick,
                rng=rng,
                den_choice=settings.get("lead_den_clan_event", {}),
                duty_active=duty_active,
            )
        if report.get("phase") == "invitation":
            visit.enter(
                owner,
                game,
                identifier,
                automatic=True,
                expected_clan=expected_clan,
                expected_tick=expected_tick,
            )
        if report.get("phase") == "active":
            result = visit.end(
                owner,
                game,
                identifier,
                expected_clan=expected_clan,
                expected_tick=expected_tick,
                rng=rng,
                settings=settings,
            )

            if result["status"] == "hearing_required":
                return report
        if report.get("phase") == "farewell":
            visit.finish(
                owner,
                game,
                identifier,
                expected_clan=expected_clan,
                expected_tick=expected_tick,
            )
        if report.get("phase") not in ("completed", "absent") or not report.get(
            "resolved"
        ):
            raise ValueError("The automatic Gathering could not finish its saved visit")
        report["auto_completed"] = True
    return report
