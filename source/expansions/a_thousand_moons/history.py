from html import escape
import re
from wilder_worlds_core.life_events import routine_gathering
from wilder_worlds_core.name_mentions import bound, recorded_catalog

CATEGORIES = ("major", "minor", "gifts", "all")


def _records(cat):
    beginning = getattr(getattr(cat, "history", None), "beginning", None)
    if not isinstance(beginning, dict):
        return []
    rows = beginning.get("brook_life_events", [])
    if not isinstance(rows, list):
        raise ValueError("Life history needs review")
    return rows


def visible_records(cat, viewer):
    from expansions.interwoven_fates.event_visibility import visible_history
    rows = [row for row in _records(cat) if visible_history(row, viewer)]
    if cat is viewer:
        return rows

    known = _records(viewer)
    ids = {str(cat.ID), str(viewer.ID)}
    return [
        row
        for row in rows
        if isinstance(row, dict)
        and row.get("key")
        and isinstance(row.get("involved"), list)
        and ids <= set(map(str, row["involved"]))
        and row in known
    ]


def brook_life_history_text(cat, category="major", *, owner, viewer=None):
    if category not in CATEGORIES:
        raise ValueError("Unknown life history category")
    rows = visible_records(cat, cat if viewer is None else viewer)
    selected = []
    for row in rows:
        if (
            not isinstance(row, dict)
            or type(row.get("moon")) is not int
            or row["moon"] < 0
        ):
            raise ValueError("Life history date needs review")
        if not isinstance(row.get("text"), str) or not isinstance(
            row.get("details", {}), dict
        ):
            raise ValueError("Life history account needs review")
        kind = str(row.get("kind", ""))
        if "tick" in kind.lower() and "duty" in kind.lower():
            continue
        if routine_gathering(kind, row.get("details", {})):
            continue
        if category != "all" and brook_life_category(row) != category:
            continue
        selected.append(row)

    return "<br><br>".join(
        bound(
            "Moon "
            + str(row["moon"])
            + " - "
            + escape(row["text"].split(" Participants at the time:")[0]),
            recorded_catalog(
                row.get("participants", []),
                getattr(owner, "all_cats", {}),
                involved=row.get("involved", []),
            ),
        )
        for row in sorted(selected, key=lambda row: row["moon"])
    )


def brook_life_category(event):
    kind = str(event.get("kind", "")).lower()
    details = event.get("details", {})
    if re.search(r"gift|accessory|item given|item received", kind):
        return "gifts"
    if details.get("major_life_event") or re.search(
        r"death|birth|murder|mate|breakup|affair|reveal|exil|lost|return|rescue|stolen|recovery|promotion|ceremony|memorial|confession|omen|false.sign|punish|banish",
        kind,
    ):
        return "major"
    return "minor"
