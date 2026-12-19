"""Core hearing review plus Echoes-owned Gathering demand provenance."""

from wilder_worlds_core.hearing_record_review import review as review_core, FIELDS
from wilder_worlds_core.hearing_jurisdiction import case_group
from .leadership import report_absence


def review(cat, current_moon, reports, known):
    beginning = cat.history.beginning or {}
    if not any(key in beginning for key in FIELDS):
        return
    review_core(cat, current_moon, known)
    snapshots = []
    if "brook_murder_trial" in beginning:
        snapshots.append((beginning["brook_murder_trial"], current_moon))
    snapshots.extend(
        (item["case"], item["archived_moon"])
        for item in beginning.get("brook_murder_trial_archive", [])
    )
    for row, latest in snapshots:
        if "demanded_at_gathering" not in row:
            continue
        matches = []
        for report in reports:
            if (
                report.get("id") != row["demanded_at_gathering"]
                or type(report.get("moon")) is not int
            ):
                continue
            absence = report_absence(report, case_group(row))
            if (
                absence.get("leader_id") == str(cat.ID)
                and type(absence.get("count")) is int
                and absence["count"] >= 6
                and 0 <= report["moon"] <= latest
            ):
                matches.append(report)
        if len(matches) != 1:
            raise ValueError("brook_murder_trial.gathering_evidence")
