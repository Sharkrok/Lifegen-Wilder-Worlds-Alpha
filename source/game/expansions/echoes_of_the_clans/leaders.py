from .news import _groups
from .settings import gathering_choice
from .state import player_group


def attending_officials(report, group):
    attendance = report.get("attendance", {})
    if not isinstance(attendance, dict) or not isinstance(
        attendance.get(group, []), list
    ):
        raise ValueError("The saved Gathering officials need review")
    rows = attendance.get(group, [])
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("The saved Gathering official needs review")
    return [
        row for role in ("leader", "deputy") for row in rows if row.get("role") == role
    ]


def prepare_choice(report, game, den_choice=None):
    if player_group(report) != "1" or (choice := gathering_choice(den_choice)) is None:
        return
    group = next(
        (g for g, c in _groups(game) if str(c.name) == str(choice["other_clan"])), None
    )
    if (
        group
        and attending_officials(report, "1")
        and attending_officials(report, group)
    ):
        report.setdefault("diplomacy", {}).setdefault(group, choice["interaction_type"])
