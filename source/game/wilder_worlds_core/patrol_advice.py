"""Patrol suggestions use only skills and roles visible on the cat's profile."""

# A suggestion never grants access to a patrol or changes a roll.
TASKS = {
    "hunting": ("Hunt", {
        "HUNTER": "stalks prey", "TRACKER": "tracks prey", "FISHER": "catches fish",
        "CLIMBER": "climbs trees", "RUNNER": "chases prey", "SENSE": "spots prey",
        "SWIMMER": "swims well", "GRACE": "treads lightly", "AMBUSHER": "lies in wait",
    }),
    "border": ("Border", {
        "GUARDIAN": "stands guard", "MEDIATOR": "eases tension", "FIGHTER": "can defend",
        "SPEAKER": "can negotiate", "EXPLORER": "scouts ahead", "TRACKER": "reads tracks",
        "NAVIGATOR": "finds the way", "SENSE": "spots danger", "RUNNER": "can get help",
    }),
    "med": ("Herbs", {
        "HEALER": "knows herbs", "GARDENER": "tends plants", "SENSE": "spots plants",
        "NAVIGATOR": "finds the way", "EXPLORER": "scouts ahead", "CLIMBER": "can climb",
    }),
    "training": ("Train", {
        "TEACHER": "gives lessons", "SCHOLAR": "eager to learn",
        "COOPERATIVE": "works in pairs", "COMFORTER": "calms nerves",
        "LORE": "knows Clan lore",
    }),
}


def suggestion(cat, kind, team, player):
    from .early_training import training_age
    if cat.dead or not training_age(cat) or (kind != "general" and kind not in TASKS):
        return ""
    rank = str(cat.status.rank)
    if rank == "elder":
        return ""
    medicine = rank in ("medicine cat", "medicine cat apprentice")
    if medicine:
        # Adding a medicine cat changes the whole patrol to herb gathering.
        kind = "med"
    own_lesson = (
        str(player.status.rank) in ("leader", "deputy", "warrior")
        and ((cat is player and bool(player.apprentice))
             or (rank == "apprentice" and cat.mentor == player.ID))
        and all(other is player or (str(other.status.rank) == "apprentice"
                                    and other.mentor == player.ID) for other in team)
    )
    if kind == "training" and not own_lesson:
        return ""
    if kind in ("general", "training", "med"):
        for other in team:
            if other is cat:
                continue
            if cat.mentor == other.ID:
                return "Mentor on this patrol"
            if other.mentor == cat.ID:
                return "Apprentice on this patrol"
    if medicine:
        return "Herbs · learning to heal" if rank.endswith("apprentice") else "Herbs · trained healer"
    if kind in ("general", "training") and rank == "apprentice" and own_lesson:
        return "Train · still learning"

    # Use the strongest relevant skill. An interest isn't an ability yet.
    skills = (cat.skills.primary, cat.skills.secondary)
    duties = ("hunting", "border", "training") if kind == "general" else (kind,)
    best = ""
    tier = 0
    for skill in skills:
        if not skill or skill.interest_only or skill.tier <= tier:
            continue
        for duty in duties:
            if duty == "training" and not own_lesson:
                continue
            label, strengths = TASKS[duty]
            if getattr(skill.path, "name", None) in strengths:
                best = label + " · " + strengths[skill.path.name]
                tier = skill.tier
                break
    if best:
        return best
    if kind == "training" and cat.apprentice:
        return "Train · already a mentor"
    return ""
