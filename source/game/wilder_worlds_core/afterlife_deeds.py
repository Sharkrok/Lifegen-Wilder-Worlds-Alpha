"""An act can be hidden from the Clan without being hidden from the dead."""

DEED = "ww_deliberate_attack"


COUNT = "ww_deliberate_attacks"


def attack(actor, helper, agreed):
    """Called at commitment, before the attacker can die or a life can be saved."""
    for cat in (actor, helper if agreed else None):
        if cat is None:
            continue
        history = cat.history
        if history.beginning is None:
            history.beginning = {}
        if isinstance(history.beginning, dict):
            history.beginning[DEED] = True
            count = history.beginning.get(COUNT, 0)
            history.beginning[COUNT] = count + 1 if type(count) is int else 1


def condemned(cat):
    history = cat.history
    beginning = history.beginning
    if isinstance(beginning, dict) and beginning.get(DEED) is True:
        return True
    murder = history.murder
    entries = murder.get("is_murderer") if isinstance(murder, dict) else None
    if isinstance(entries, (tuple, list)) and any(
        isinstance(row, dict) and row.get("victim") not in (None, "", cat.ID)
        for row in entries
    ):
        return True
    return (getattr(cat, "starclan_affinity", 0) <= -100
            and getattr(cat, "dark_forest_affinity", 0) >= 100)
