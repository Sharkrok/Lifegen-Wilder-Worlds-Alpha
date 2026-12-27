from .selection import _guard
from .state import read, player_group
from .leadership import report_absence, urgent, trial_record, verdict_note
from .diplomacy import commit as commit_diplomacy
from .response import resolve
from .transaction import changing


def enter(owner, game, identifier, *, expected_clan, expected_tick, automatic=False):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    if report.get("phase") == "active":
        return report
    if (
        report.get("phase") != "invitation"
        or not report.get("attended")
        or not report.get("selection_committed")
    ):
        raise ValueError("This Gathering invitation is not ready")
    with changing(owner, game):
        report["phase"] = "active"
        from .patrol_agendas import prepare as prepare_agendas

        prepare_agendas(owner, game, report, automatic=automatic)
        from .optional_stories import meeting

        meeting(owner, game, report)
    return report


def end(owner, game, identifier, *, expected_clan, expected_tick, rng, settings):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    if report.get("phase") in ("farewell", "completed") and report.get("resolved"):
        return dict(status=report["phase"], report=report)
    if report.get("phase") != "active":
        raise ValueError("This Gathering visit is not ready to end")
    with changing(owner, game, rng=rng, owned=(settings,)):
        group = player_group(report)
        accused = urgent(game, owner=owner, group=group)
        if accused is not None:
            case = trial_record(accused, game, owner=owner, group=group)
            absence = report_absence(report, group)
            if (
                absence.get("leader_id") == str(accused.ID)
                and type(absence.get("count")) is int
                and absence["count"] >= 6
            ):
                case["demanded_at_gathering"] = report["id"]
            return dict(
                status="hearing_required", accused_id=str(accused.ID), report=report
            )
        commit_diplomacy(
            owner,
            game,
            identifier,
            expected_clan=expected_clan,
            expected_tick=expected_tick,
            settings=settings,
        )
        if read(game).get("pending"):
            resolve(
                owner,
                game,
                identifier,
                "auto",
                expected_clan=expected_clan,
                expected_tick=expected_tick,
                rng=rng,
            )
        if not report.get("resolved"):
            raise ValueError("An unresolved Gathering response needs review")
        verdict = verdict_note(owner, game, report)
        if verdict:
            report["hearing_outcome"] = verdict
        report["phase"] = "farewell"
        from .optional_stories import meeting

        meeting(owner, game, report)
    return dict(status="farewell", report=report)


def finish(owner, game, identifier, *, expected_clan, expected_tick):
    report = _guard(owner, game, identifier, expected_clan, expected_tick)
    if report.get("phase") == "completed":
        return report
    if report.get("phase") != "farewell" or not report.get("resolved"):
        raise ValueError("The Gathering farewell is not ready to finish")
    with changing(owner, game):
        report["phase"] = "completed"
        from .optional_stories import meeting

        meeting(owner, game, report)
        from wilder_worlds_core.warrior_code import at_gathering
        at_gathering(owner, game, report)
    return report
