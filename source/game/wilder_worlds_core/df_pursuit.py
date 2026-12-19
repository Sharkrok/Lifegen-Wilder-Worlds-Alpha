from copy import deepcopy
from html import escape

KEY = "ww_df_pursuits"


def read(target):
    beginning = target.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        raise ValueError("Dark Forest pursuit history needs review")
    beginning = beginning or {}
    value = beginning.get(KEY, {"schema": 1, "checks": {}})
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "checks"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or not isinstance(value["checks"], dict)
    ):
        raise ValueError("Saved Dark Forest pursuit checks need review")
    for key, row in value["checks"].items():
        if (
            not isinstance(key, str)
            or not isinstance(row, dict)
            or set(row) != {"moon", "observer", "pursuer"}
            or type(row["moon"]) is not int
            or row["moon"] < 0
            or not isinstance(row["observer"], str)
            or not row["observer"]
            or row["pursuer"] is not None
            and (not isinstance(row["pursuer"], str) or not row["pursuer"])
            or key != str(row["moon"]) + "|" + row["observer"]
        ):
            raise ValueError("Saved Dark Forest pursuit identity needs review")
    return deepcopy(value)


def hostility(one, two):
    relation = one.relationships.get(two.ID)
    return (
        max(0, -min(relation.like, relation.trust, relation.respect))
        if relation is not None
        else 0
    )


def candidates(observer, target, residents):

    ranked = []
    for hunter in residents:
        if hunter is observer or hunter is target or hostility(hunter, target) < 40:
            continue
        murders = getattr(hunter.history, "murder", None) or {}
        entries = murders.get("is_murderer", ()) if isinstance(murders, dict) else ()
        crimes = len(entries) if isinstance(entries, (list, tuple)) else 0
        rival = max(hostility(target, hunter), hostility(hunter, target))
        dislike = sum(
            max(0, -getattr(other.relationships.get(hunter.ID), "like", 0) - 40)
            for other in residents
            if other is not hunter
        )
        if crimes or rival >= 50 or dislike:
            ranked.append(
                (
                    rival >= 50,
                    rival if rival >= 50 else crimes * 75 + dislike,
                    str(hunter.ID),
                    hunter,
                )
            )
    return sorted(ranked, key=lambda row: row[:3], reverse=True)


def choose(observer, target, owner, game, eligible, rng):

    moon = game.clan.age
    if type(moon) is not int or moon < 0:
        raise ValueError("Dark Forest pursuit needs the current Clan moon")
    record = read(target)
    key = str(moon) + "|" + str(observer.ID)
    if key in record["checks"]:
        return False, None
    from .services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    residents = [
        cat
        for cat in owner.all_cats.values()
        if eligible(cat, owner) and not (away is not None and away(cat))
    ]
    ranked = candidates(observer, target, residents)
    hunter = ranked[0][3] if ranked and rng.random() < 0.40 else None
    record["checks"][key] = dict(
        moon=moon,
        observer=str(observer.ID),
        pursuer=str(hunter.ID) if hunter is not None else None,
    )
    if target.history.beginning is None:
        target.history.beginning = {}
    target.history.beginning[KEY] = record
    return True, hunter


def line(hunter, target):

    return f"{escape(str(hunter.name))} darts after {escape(str(target.name))} through the fog, claws out."
