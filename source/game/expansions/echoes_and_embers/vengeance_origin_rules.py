"""Retained one-roll vengeance registration; original provenance retained privately."""

from .vengeance_rules import vengeance_start


def brook_vengeance_registry(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning.setdefault(
        "brook_vengeance", {"checked_trials": [], "campaigns": {}}
    )


def brook_vengeance_register(cat, owner, game, rng):
    from wilder_worlds_core.hearing_jurisdiction import case_group, member

    trial = (cat.history.beginning or {}).get("brook_murder_trial", {})
    group = case_group(trial)
    if (
        trial.get("stage") != "resolved"
        or trial.get("decision") != "exile"
        or member(cat, group)
    ):
        return None
    registry = brook_vengeance_registry(cat)
    key = trial.get("crime_key")
    if not key or key in registry["checked_trials"]:
        return registry["campaigns"].get(key)

    registry["checked_trials"].append(key)
    grudges = {
        str(c.ID): getattr(cat.relationships.get(c.ID), "like", 0)
        for c in owner.all_cats_list
        if member(c, group)
    }
    campaign = vengeance_start(
        {"id": cat.ID, "dead": cat.dead, "trait": str(cat.personality.trait).lower()},
        trial,
        grudges,
        int(game.clan.age),
        rng,
        home_group=group,
    )
    if campaign is not None:
        registry["campaigns"][key] = campaign
    return campaign
