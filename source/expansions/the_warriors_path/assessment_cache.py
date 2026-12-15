from copy import deepcopy
from wilder_worlds_core.social_news import seal


def finish(row):
    definitions = {
        "cache_cooperation": ("opening_vole", "vole", "store", "collect"),
        "progress_acquaintance": (
            "route_mouse",
            "mouse",
            "store_mouse",
            "collect_mouse",
        ),
    }
    if row["case"] not in definitions:
        return None
    check, prey, store_step, collect_step = definitions[row["case"]]
    first = row["checks"].get(check)
    stored = any(
        entry["stage"] == store_step and entry["choice"] == "cache"
        for entry in row["log"]
    )
    if stored and (
        not first
        or first.get("success") is not True
        or first.get("prey") != prey
        or first.get("food", True) is not True
    ):
        raise ValueError(
            "The stored prey has no matching catch. Its original assessment was preserved."
        )
    collected = any(
        entry["stage"] == collect_step and entry["choice"] == "collect"
        for entry in row["log"]
    )
    if collected and not stored:
        raise ValueError(
            "The prey collection has no actual storage step. Its original assessment was preserved."
        )
    quantity = first.get("quantity", 1) if stored else 0
    if type(quantity) is not int or quantity < 0 or stored and quantity == 0:
        raise ValueError("The stored prey quantity needs review.")
    plan = row["plan"]
    result = dict(
        schema=1,
        case=row["case"],
        learner=plan["actor"],
        group=plan["group"],
        tick=plan["tick"],
        booking=row["booking"],
        site=deepcopy(plan["location"]),
        check=check,
        stored=quantity,
        collected=quantity if collected else 0,
        unreturned=quantity if stored and not collected else 0,
        sources=[
            dict(stage=entry["stage"], choice=entry["choice"])
            for entry in row["log"]
            if entry["stage"]
            in (
                ("opening" if row["case"] == "cache_cooperation" else "catch"),
                store_step,
                collect_step,
            )
        ],
    )
    if row["case"] == "progress_acquaintance":
        result["prey"] = prey
    result["seal"] = seal(result)
    return result
