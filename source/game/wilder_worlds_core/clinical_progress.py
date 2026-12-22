from copy import deepcopy
import random

from . import lesson_progress
from .medicine_knowledge import MedicineError, stamp
from .services import history_beginning, rank

KEY = "ww_clinical_practice"
EXPERIENCE = 12
POINTS = 4
LABELS = frozenset(
    (
        "Patient examination",
        "Bedside demonstration",
        "Clinical review",
        "Remedy study",
        "Remedy instruction",
        "Prepared treatment",
    )
)


def read(cat):
    value = (cat.history.beginning or {}).get(
        KEY, dict(schema=1, budget=dict(tick=-1, experience=0, points=0), receipts={})
    )
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("budget"), dict)
        or not isinstance(value.get("receipts"), dict)
    ):
        raise MedicineError(
            "The clinical-practice record needs review. Its original data was preserved."
        )
    budget = value["budget"]
    if (
        type(budget.get("tick")) is not int
        or budget["tick"] < -1
        or any(
            type(budget.get(key)) is not int or not 0 <= budget[key] <= cap
            for key, cap in (("experience", EXPERIENCE), ("points", POINTS))
        )
    ):
        raise MedicineError(
            "The clinical-practice allowance needs review. Its original data was preserved."
        )
    return deepcopy(value)


def skill(cat):
    from scripts.cat.skills import SkillPath

    return next(
        (
            item
            for item in (cat.skills.primary, cat.skills.secondary)
            if item is not None and item.path == SkillPath.HEALER
        ),
        None,
    )


def supervisor(cat, owner, game):
    if rank(cat) != "medicine cat apprentice":
        return None
    from .medicine_den_work import staff, mentor

    return mentor(cat, staff(owner, game))


def expertise(cat):

    native = skill(cat)
    trained = native.tier if native is not None and not native.interest_only else 0
    try:
        record = lesson_progress.practice_records(cat).get("HEALER")
    except ValueError as error:
        raise MedicineError(str(error)) from error
    points = record["points"] if record is not None else 0
    learned = 3 if points >= 20 else 2 if points >= 10 else 1 if points > 0 else 0
    return max(trained, learned)


def preview(cat, game, label, *, teacher=None, successful=True):
    from scripts.cat.skills import SkillPath

    if label not in LABELS:
        raise MedicineError("Choose a documented clinical exercise.")
    saved = read(cat)
    budget = saved["budget"]
    now = stamp(game).tick
    if budget["tick"] > now:
        raise MedicineError("The clinical-practice date needs review.")
    if budget["tick"] != now:
        budget = dict(tick=now, experience=0, points=0)
    estimate = lesson_progress.lesson_estimate(
        label, cat, teacher, skill(cat), path=SkillPath.HEALER
    )
    result = estimate["outcomes"]["success" if successful else "practice"]
    xp = min(result["amount"], EXPERIENCE - budget["experience"])
    points = min(result["points"], POINTS - budget["points"])
    return dict(
        experience_gain=min(result["experience_gain"], xp),
        gain=min(result["gain"], points),
        practice_experience_gain=min(result["practice_experience_gain"], xp),
        experience_left=EXPERIENCE - budget["experience"],
        points_left=POINTS - budget["points"],
        budget=budget,
        skill_kind="separate"
        if skill(cat) is None
        else "interest"
        if skill(cat).interest_only
        else "trained",
    )


def reward(cat, owner, game, source, label, *, teacher=None, successful=True):
    from scripts.cat.skills import SkillPath

    if (
        owner.all_cats.get(cat.ID) is not cat
        or rank(cat) not in ("medicine cat", "medicine cat apprentice")
        or cat.dead
        or not isinstance(source, str)
        or not source
    ):
        raise MedicineError(
            "This clinical practice needs its actual working healer and source."
        )
    if teacher is not None and (
        owner.all_cats.get(teacher.ID) is not teacher or teacher.dead
    ):
        raise MedicineError("This clinical practice lost its actual teacher.")
    saved = read(cat)
    if source in saved["receipts"]:
        receipt = saved["receipts"][source]
        if (
            not isinstance(receipt, dict)
            or receipt.get("cat") != cat.ID
            or receipt.get("label") != label
        ):
            raise MedicineError("The clinical-practice receipt needs review.")
        return dict(receipt, already_recorded=True)
    shown = preview(cat, game, label, teacher=teacher, successful=successful)
    result = lesson_progress.lesson_reward(
        label,
        cat,
        teacher,
        skill(cat),
        rng=random,
        path=SkillPath.HEALER,
        successful=successful,
        max_experience=shown["experience_left"],
        max_points=shown["points_left"],
    )
    budget = shown["budget"]
    budget["experience"] += max(
        result["experience_gain"], result["practice_experience_gain"]
    )
    budget["points"] += result["gain"]
    receipt = dict(
        cat=cat.ID,
        source=source,
        tick=stamp(game).tick,
        label=label,
        teacher=teacher.ID if teacher else None,
        successful=bool(successful),
        skill_kind=shown["skill_kind"],
        progress=result,
    )
    saved["budget"] = budget
    saved["receipts"][source] = receipt
    history_beginning(cat)[KEY] = saved
    return deepcopy(receipt)


def describe(cat, receipt):
    if receipt.get("already_recorded"):
        return "This clinical practice is already recorded."
    progress = receipt["progress"]
    if not progress["experience_gain"] and not progress["gain"]:
        return str(cat.name) + " has reached the current clinical-practice limits."
    practice = (
        "Healer interest practice"
        if receipt["skill_kind"] == "interest"
        else "Healer practice"
    )
    return f"{cat.name}: +{progress['experience_gain']:g} general experience; +{progress['gain']:g} {practice}."
