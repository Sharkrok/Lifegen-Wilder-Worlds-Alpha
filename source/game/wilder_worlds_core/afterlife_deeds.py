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
            # Don't put another cat's identity or a private confession in a public record.
            history.beginning[DEED] = True
            count = history.beginning.get(COUNT, 0)
            history.beginning[COUNT] = count + 1 if type(count) is int else 1
        if callable(getattr(cat, "get_effective_faith", None)):
            from .faith_development import dark_temperament, shift

            shift(cat, -0.65 if dark_temperament(cat) or cat.get_effective_faith() < 0 else -0.25)


def condemned(cat):
    from .hearings import confirmed_killing, unverified

    history = cat.history
    beginning = history.beginning
    if isinstance(beginning, dict) and beginning.get(DEED) is True:
        return True
    murder = history.murder
    entries = murder.get("is_murderer") if isinstance(murder, dict) else None
    if not isinstance(entries, (tuple, list)):
        return False
    for row in entries:
        if not isinstance(row, dict) or unverified(row):
            continue
        victim = row.get("victim")
        if type(victim) not in (str, int) or not str(victim).strip() or str(victim) == str(cat.ID):
            continue
        if confirmed_killing(row) or row.get("kind") == "attempt" or row.get("attempted") is True:
            return True
    return False


def apply_deed_verdict(cat, dark_forest_id):
    if not condemned(cat):
        return False

    status = cat.status
    status.send_to_afterlife(target_ID=dark_forest_id)
    if status.group_ID == dark_forest_id:
        history = cat.history
        history.wrong_placement = False
        history.add_afterlife_acceptance(guide_afterlife=status.group)
    return True
