from collections import Counter

ALL = "all"
LIVING_DF = "living_dark_forest"


def living(cat):
    """An old Gathering report can outlive one of its delegates."""
    return (cat is not None and not getattr(cat, "dead", False)
            and not getattr(cat, "faded", False) and not getattr(cat, "example", False)
            and getattr(getattr(cat, "status", None), "group", None)
            not in ("starclan", "unknown_residence", "dark_forest"))


def choices(report):
    labels = report["labels"]
    counts = Counter(labels[group] for group in report["attendance"])
    result = {"All attending cats": ALL}
    for group in report["attendance"]:
        label = labels[group]
        if counts[label] > 1 or label in ("All attending cats", "Living Dark Forest"):
            label += " (" + group + ")"
        result[label] = group
    result["Living Dark Forest"] = LIVING_DF
    return result


def attendees(report, owner, selected=ALL):

    if selected not in choices(report).values():
        selected = ALL
    result = {}
    for group, rows in report["attendance"].items():
        if selected not in (ALL, LIVING_DF, group):
            continue
        ids = set(report["delegations"].get(group, ()))
        visible = []
        for row in rows:
            if row["id"] not in ids:
                continue
            cat = owner.fetch_cat(row["id"])
            if not living(cat):
                continue
            if selected == LIVING_DF:
                if (
                    not cat.joined_df
                    or cat.moons < 0
                    or (cat.history.beginning or {}).get("brook_soul_lost")
                ):
                    continue
            visible.append(row)
        result[group] = visible
    return result
