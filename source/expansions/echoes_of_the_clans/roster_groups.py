from collections import Counter

ALL = "all"
LIVING_DF = "living_dark_forest"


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
            if selected == LIVING_DF:
                cat = owner.fetch_cat(row["id"])
                if (
                    cat is None
                    or not cat.joined_df
                    or cat.dead
                    or cat.faded
                    or cat.example
                    or cat.moons < 0
                    or (cat.history.beginning or {}).get("brook_soul_lost")
                ):
                    continue
            visible.append(row)
        result[group] = visible
    return result
