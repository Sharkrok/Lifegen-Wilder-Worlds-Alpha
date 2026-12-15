from copy import deepcopy
from .services import history_beginning


LESSONS = {
    "Sparring": (6, 2),
    "Footwork": (5, 2),
    "Ambush": (7, 2),
    "Brawling": (8, 3),
    "Climbing": (6, 2),
}
LESSONS.update(
    {
        "Patient examination": (6, 2),
        "Bedside demonstration": (3, 1),
        "Clinical review": (3, 1),
        "Remedy study": (6, 2),
        "Remedy instruction": (3, 1),
        "Prepared treatment": (6, 2),
    }
)
LESSONS.update({"Nursery activity": (6, 2), "Nursery instruction": (3, 1)})
PRACTICE = "brook_training_practice"


def practice_records(cat):

    value = (cat.history.beginning or {}).get(PRACTICE)
    if value is None:
        return {}
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("paths"), dict)
    ):
        raise ValueError("The saved training practice needs review.")
    for path, row in value["paths"].items():
        if (
            not isinstance(path, str)
            or not path
            or not isinstance(row, dict)
            or any(
                type(row.get(key)) is not int or row[key] <= 0
                for key in ("skill_cap", "experience_cap")
            )
            or any(
                type(row.get(key)) is not int or not 0 <= row[key] <= row[cap]
                for key, cap in (
                    ("points", "skill_cap"),
                    ("experience", "experience_cap"),
                )
            )
        ):
            raise ValueError("The saved training practice needs review.")
    return deepcopy(value["paths"])


def lesson_estimate(label, learner, mentor, skill, *, path=None):

    experience, points = LESSONS.get(label, (6, 2))
    path = path if path is not None else getattr(skill, "path", None)
    if path is None:
        raise ValueError("A lesson needs its actual skill path.")
    key = str(getattr(path, "name", path))
    records = practice_records(learner)
    cap = getattr(learner, "experience_levels_range", {}).get("master", (0, 321))[1]
    skill_cap = getattr(skill, "point_range", (0, 29))[1] if skill is not None else 29
    previous = records.get(key, {})
    old_points = skill.points if skill is not None else 0
    practiced = max(previous.get("points", 0), min(skill_cap, old_points))
    mentor_skills = (
        [
            item
            for item in (mentor.skills.primary, mentor.skills.secondary)
            if item is not None and item.path == path
        ]
        if mentor is not None
        else []
    )
    mentor_tier = max((getattr(item, "tier", 0) for item in mentor_skills), default=0)
    aptitude = getattr(skill, "tier", 0) if skill is not None else 0
    chance = min(0.95, 0.60 + 0.05 * mentor_tier + 0.025 * aptitude)
    results = {}
    for success in (True, False):
        amount = (
            experience + min(2, mentor_tier) if success else max(2, experience // 2)
        )
        gain = points if success else 1
        results["success" if success else "practice"] = dict(
            experience_gain=max(
                0, min(cap, learner.experience + amount) - learner.experience
            ),
            gain=max(0, min(skill_cap, practiced + gain) - practiced),
            practice_experience_gain=max(
                0,
                min(cap, previous.get("experience", 0) + amount)
                - previous.get("experience", 0),
            ),
            amount=amount,
            points=gain,
        )
    descriptions = getattr(path, "value", ())
    mentor_description = (
        str(descriptions[mentor_tier])
        if mentor_skills
        and isinstance(descriptions, tuple)
        and 0 <= mentor_tier < len(descriptions)
        else None
    )
    return dict(
        outcomes=results,
        aptitude=aptitude,
        mentor_tier=mentor_tier,
        chance=chance,
        mentor_has_specialty=bool(mentor_skills),
        mentor_description=mentor_description,
        practice_path=key,
        points=practiced,
        old_points=old_points,
        practice_experience=previous.get("experience", 0),
        skill_cap=skill_cap,
        experience_cap=cap,
        records=records,
    )


def lesson_reward(
    label,
    learner,
    mentor,
    skill,
    *,
    rng,
    path=None,
    successful=None,
    max_experience=None,
    max_points=None,
):

    estimate = lesson_estimate(label, learner, mentor, skill, path=path)
    success = (
        rng.random() < estimate["chance"] if successful is None else bool(successful)
    )
    reward = estimate["outcomes"]["success" if success else "practice"]
    records, key = estimate["records"], estimate["practice_path"]
    previous = records.get(key, {})
    cap, skill_cap = estimate["experience_cap"], estimate["skill_cap"]
    practiced, old_points = estimate["points"], estimate["old_points"]
    experience, points = reward["amount"], reward["points"]
    if max_experience is not None:
        if type(max_experience) is not int or max_experience < 0:
            raise ValueError(
                "A practice experience budget must be a nonnegative integer."
            )
        experience = min(experience, max_experience)
    if max_points is not None:
        if type(max_points) is not int or max_points < 0:
            raise ValueError("A practice points budget must be a nonnegative integer.")
        points = min(points, max_points)
    old_exp = learner.experience
    learner.experience = max(old_exp, min(cap, old_exp + experience))
    next_points = min(skill_cap, practiced + points)
    practice_experience = min(cap, previous.get("experience", 0) + experience)
    if skill is not None:
        skill.points = max(old_points, next_points)
    records[key] = dict(
        previous,
        points=next_points,
        experience=practice_experience,
        skill_cap=skill_cap,
        experience_cap=cap,
    )
    history_beginning(learner)[PRACTICE] = dict(schema=1, paths=records)
    return dict(
        outcome="success" if success else "practice",
        aptitude=estimate["aptitude"],
        mentor_tier=estimate["mentor_tier"],
        chance=estimate["chance"],
        experience_gain=learner.experience - old_exp,
        gain=next_points - practiced,
        practice_path=key,
        native_gain=skill.points - old_points if skill is not None else 0,
        practice_experience_gain=practice_experience - previous.get("experience", 0),
        experience_cap=cap,
        skill_cap=skill_cap,
    )
