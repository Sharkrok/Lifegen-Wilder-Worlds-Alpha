from wilder_worlds_core.services import rank as pp_rank


def pp_receiver_weight(cat):

    rank = pp_rank(cat)
    postpartum = any(
        "birth" in str(condition).lower() and ("recover" in str(condition).lower())
        for condition in cat.injuries
    )
    if rank in ("queen", "warrior"):
        rank = "queen" if postpartum else "warrior"
    if rank in ("queen's apprentice", "mediator apprentice"):
        rank = "apprentice"
    if rank == "mediator":
        rank = "warrior"
    base = {
        "medicine cat": 100,
        "medicine cat apprentice": 100,
        "leader": 55,
        "warrior": 30,
        "apprentice": 16,
        "deputy": 8,
        "elder": 4,
        "queen": 2,
        "kitten": 1,
        "newborn": 1,
    }.get(rank, 30)
    experience = min(1, max(0, float(cat.experience) / 321)) if cat.moons >= 6 else 0
    spiritual = 0
    dark = 0
    skills = getattr(cat, "skills", None)
    for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None)):
        if not skill or getattr(skill, "interest_only", False):
            continue
        name = str(getattr(getattr(skill, "path", None), "name", "")).upper()
        strength = min(1, max(0, float(getattr(skill, "points", 0)) / 29))
        if name in ("STAR", "OMEN", "DREAM", "CLAIRVOYANT", "PROPHET", "GHOST"):
            spiritual = max(spiritual, strength)
        if name == "DARK":
            dark = max(dark, strength)

    return base * (1 + (0.30 * experience + 0.50 * spiritual) * (1 - dark))
