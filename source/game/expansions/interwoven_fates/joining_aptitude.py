from math import isfinite


PATHS = {
    "prey": ("HUNTER", "TRACKER", "AMBUSHER"),
    "herbs": ("HEALER",),
    "boundary": ("TRACKER", "SENSE"),
    "patrol": ("CLIMBER", "RUNNER", "TEACHER"),
    "night_watch": ("SENSE", "INSIGHTFUL"),
    "tracking": ("TRACKER", "SENSE"),
    "fox": ("FIGHTER", "BRAWLER", "AMBUSHER"),
    "flood": ("SWIMMER", "CLIMBER"),
    "defense": ("FIGHTER", "BRAWLER"),
}
LABELS = {
    "HUNTER": "hunting",
    "TRACKER": "tracking",
    "AMBUSHER": "ambushing",
    "HEALER": "healing",
    "SENSE": "observation",
    "CLIMBER": "climbing",
    "RUNNER": "running",
    "TEACHER": "teaching",
    "INSIGHTFUL": "insight",
    "FIGHTER": "fighting",
    "BRAWLER": "brawling",
    "SWIMMER": "swimming",
}


def specialty(cat, paths):
    from wilder_worlds_core.lesson_progress import practice_records

    skills = getattr(cat, "skills", None)
    matches = []
    for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None)):
        if skill is None or getattr(skill, "interest_only", False):
            continue
        name = getattr(getattr(skill, "path", None), "name", None)
        tier = getattr(skill, "tier", None)
        if name in paths and type(tier) is int and 1 <= tier <= 3:
            matches.append((tier, name, "trained"))
    for name, row in practice_records(cat).items():
        if name in paths and row["points"] > 0:
            matches.append((3 * row["points"] / row["skill_cap"], name, "practised"))
    return max(matches, default=(0, None, None))


def facet(cat, name):
    personality = getattr(cat, "personality", None)
    value = getattr(personality, name, None)
    limits = getattr(personality, "facet_range", None)
    if (
        type(value) not in (int, float)
        or not isfinite(value)
        or not isinstance(limits, (tuple, list))
        or len(limits) != 2
    ):
        return 0.0
    lo, hi = limits
    if any(type(v) not in (int, float) or not isfinite(v) for v in limits) or hi <= lo:
        return 0.0
    return max(-1.0, min(1.0, 2 * (value - lo) / (hi - lo) - 1))


def prepare(task, applicant, companions, conditions):

    kind = task["id"]
    paths = PATHS[kind]
    helpers = {str(cat.ID): cat for cat in companions if cat is not applicant}
    rows = []

    def add(label, amount, **source):
        amount = round(amount, 6)
        if amount:
            rows.append(dict(label=label, adjustment=amount, **source))

    tier, path, kind_of_skill = specialty(applicant, paths)
    if tier:
        add(
            str(applicant.name) + ": " + kind_of_skill + " " + LABELS[path],
            0.025 * tier,
            cat=str(applicant.ID),
            path=path,
            competence=tier,
            source=kind_of_skill,
        )
    experts = []
    for cat in helpers.values():
        strength, path, kind_of_skill = specialty(cat, paths)
        experts.append((strength, str(cat.ID), cat, path, kind_of_skill))
    if experts:
        best, identifier, cat, path, kind_of_skill = max(
            experts, key=lambda row: (row[0], row[1])
        )
        if best:
            add(
                str(cat.name) + ": " + LABELS[path] + " support",
                0.015 * best,
                cat=identifier,
                path=path,
                competence=best,
                source=kind_of_skill,
            )

    composure = facet(applicant, "stability")
    assertiveness = facet(applicant, "aggression")
    temperament = (
        0.5 * composure - 0.5 * assertiveness
        if kind == "tracking"
        else 0.5 * composure + 0.5 * assertiveness
        if kind == "defense"
        else composure
    )
    add(
        str(applicant.name) + ": temperament for this task",
        0.02 * temperament,
        cat=str(applicant.ID),
        stability=composure,
        aggression=assertiveness if kind in ("tracking", "defense") else None,
        trait=str(getattr(getattr(applicant, "personality", None), "trait", "")),
    )

    trust = []
    for cat in helpers.values():
        for one, other in ((applicant, cat), (cat, applicant)):
            edge = getattr(one, "relationships", {}).get(other.ID)
            value = getattr(edge, "trust", 0)
            trust.append(
                max(-100, min(100, value))
                if type(value) in (int, float) and isfinite(value)
                else 0
            )
    if trust:
        add(
            "Trust within the departing team",
            0.02 * sum(trust) / len(trust) / 100,
            participants=[str(applicant.ID), *sorted(helpers)],
        )
    if kind in ("prey", "boundary", "patrol", "tracking", "fox", "defense"):
        if conditions.get("snow") or conditions.get("frozen"):
            add("Snow or frozen footing", -0.03)
        elif conditions.get("wet"):
            add("Wet footing", -0.015)
    return dict(
        schema=1,
        task=kind,
        applicant=str(applicant.ID),
        participants=[str(applicant.ID), *sorted(helpers)],
        components=rows,
        adjustment=round(sum(row["adjustment"] for row in rows), 6),
    )


def lines(preparation):
    rows = ["Preparation affects this estimate:"]
    for row in preparation["components"]:
        amount = row["adjustment"] * 100
        rows.append(row["label"] + f": {amount:+.1f} percentage points.")
    if not preparation["components"]:
        rows.append(
            "No task-specific bonus or penalty from the current party and conditions."
        )
    return rows + [
        "Relevant trained specialties and completed lesson practice help; an interest alone gives no bonus. Companion support uses the strongest relevant skill, rather than adding a bonus for every extra cat. The final chance remains capped."
    ]
