"""How patrol partners handle a disagreement or a shared hunting signal."""
from itertools import combinations

from expansions.beyond_the_borders.expedition_planning import conflict


def challenge(patrol, chance, updates, details, context):
    cats = getattr(patrol, "patrol_cats", ())
    pair = next(((a, b) for a, b in combinations(cats, 2) if conflict(a, b)), None)
    if pair is not None and chance > 0:
        patrol._ww_disagree = pair
        chance = max(0, chance - 9)
        updates += "\nConflicting patrolmates hesitate over each other’s signals."
    return chance, updates, details, context


def account(patrol, result, change):
    outcome = getattr(patrol, "_ww_team_success", None)
    if outcome is None or not result or not isinstance(result[0], str):
        return result
    pair = getattr(patrol, "_ww_disagree", None)
    cats = patrol.patrol_cats
    if not pair:
        if len(cats) != 2 or not getattr(patrol, "_ww_pair_hunt", False):
            return result
        pair = cats
    a, b = pair
    if a.dead or b.dead or any(getattr(cat, "faded", False) for cat in pair):
        return result
    if getattr(patrol, "_ww_disagree", None):
        if outcome:
            line = (f"{a.name} starts to object, then follows {b.name}’s signal instead. "
                    f"“You saw it before I did,” {a.name} admits on the way back.")
            for first, second in ((a, b), (b, a)):
                change(first, second, (("respect", 2), ("trust", 1)), line)
        else:
            line = (f"{b.name} waits for a signal that never comes. "
                    f"“I thought you were going ahead,” {a.name} snaps. Neither speaks on the way home.")
    elif outcome:
        line = f"{a.name} holds still until a flick of {b.name}’s ear gives the signal to move."
    else:
        line = (f"{a.name} takes a step just as {b.name} signals to wait. There’s a scuffle, then silence. "
                "“Next time, watch my ears.”")
    return (result[0] + " " + line, *result[1:])
