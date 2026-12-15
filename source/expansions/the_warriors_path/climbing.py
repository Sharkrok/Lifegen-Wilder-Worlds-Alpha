from wilder_worlds_core.ground_conditions import snapshot
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.recovery_history import recent

FOCUS = "Climbing"


def reason(game, subject, people, *, destination=None):
    group = current_group(subject, game.clan)
    if group is None:
        return "Tree-climbing practice needs a Clan training ground."
    ground = snapshot(game, group, subject)
    biome = (destination or {}).get("biome", ground["biome"])
    if biome != "forest":
        return "This tree-climbing lesson needs a wooded training ground. Choose a ground exercise here."
    if ground["wet"] or ground["frozen"] or ground["snow"]:
        return "The current wet, icy or snowy footing is unsuitable for tree practice. Your mentor can choose a ground exercise."
    for cat in people:
        if cat is None:
            return "The assigned climbing group is no longer available."
        if cat.illnesses or cat.injuries or cat.not_working():
            return (
                str(cat.name)
                + " needs to be fit for climbing. Choose a suitable ground lesson or rest."
            )
        if recent(cat, game) is not None:
            return (
                str(cat.name)
                + " is in a recent return-to-duty period. Keep this practice on level ground for now."
            )
    return None


def problem(row, owner, game):
    if row["kind"] != "training" or row["focus"] != FOCUS:
        return None
    people = [owner.all_cats.get(i) for i in row["participants"]]
    leader = owner.all_cats.get(row["leader"])
    if (
        leader is None
        or current_group(leader, game.clan) != row["group"]
        or any(
            cat is None or current_group(cat, game.clan) != row["group"]
            for cat in people
        )
    ):
        return "The assigned climbing group is no longer available in this Clan."
    return reason(game, leader, people, destination=row.get("destination"))
