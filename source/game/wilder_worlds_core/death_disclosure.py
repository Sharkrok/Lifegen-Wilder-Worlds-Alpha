"""Keep each revelation attached to one encounter, even after a revival."""


def entries(history, role, field, target):
    rows = (history.murder or {}).get(role, ())
    return [row for row in rows if isinstance(row, dict)
            and str(row.get(field)) == str(target)
            and type(row.get("moon")) is int and row["moon"] >= 0]


def matching(history, victim, killer_id, moon=None, occurrence=None):
    """Use the latest incident for native calls made just after a death."""
    left = entries(history, "is_murderer", "victim", victim.ID)
    right = entries(victim.history, "is_victim", "murderer", killer_id)
    if moon is None:
        moon = max((row["moon"] for row in left + right), default=None)
    if type(moon) is not int:
        return ()
    sides = [[row for row in rows if row["moon"] == moon] for rows in (left, right)]
    if occurrence is None:
        occurrence = max(map(len, sides))
    if type(occurrence) is not int or occurrence < 1:
        return ()
    if any(len(rows) < occurrence for rows in sides if rows):
        return ()
    return tuple(rows[occurrence - 1] for rows in sides if rows)


def disclose(history, victim, killer_id, world, public=False, witnesses=None, shunned=None,
             *, moon=None, occurrence=None):
    from .hearing_jurisdiction import record_disclosure

    rows = matching(history, victim, killer_id, moon, occurrence)
    if not rows:
        return False
    changes = []
    for row in rows:
        saved = row.get("revealed", False)
        if isinstance(saved, bool):
            saved = dict(to_clan=saved)
        if not isinstance(saved, dict) or not isinstance(saved.get("aware_individuals", []), list):
            return False
        updated = dict(saved)
        if public:
            record_disclosure(history.cat, world, updated)
        people = list(saved.get("aware_individuals", ()))
        for cat in witnesses or ():
            identifier = getattr(cat, "ID", cat)
            if type(identifier) in (str, int) and str(identifier) and str(identifier) not in map(str, people):
                people.append(str(identifier))
        updated["aware_individuals"] = people
        changes.append((row, updated))
    for row, updated in changes:
        if isinstance(row.get("revealed"), dict):
            row["revealed"].update(updated)
        else:
            row["revealed"] = updated
    if public and shunned is not None:
        shunned.status.shun_from_group()
    return True
