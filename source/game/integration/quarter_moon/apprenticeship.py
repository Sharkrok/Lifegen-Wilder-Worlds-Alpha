from copy import deepcopy
import random
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.services import optional_callback
from .clock import Calendar

KEY = "ww_apprenticeship"
SPECIALISTS = ("medicine", "mediator", "nursery")
PATHS = {
    "medicine": ("HEALER", "STAR", "OMEN", "DREAM", "CLAIRVOYANT", "PROPHET", "GHOST"),
    "mediator": ("MEDIATOR",),
    "nursery": ("KIT",),
}
MENTORS = {
    "warrior": ("warrior", "deputy", "leader"),
    "medicine": ("medicine cat",),
    "mediator": ("mediator",),
    "nursery": ("queen",),
}
RANKS = {
    "warrior": "APPRENTICE",
    "medicine": "MEDICINE_APPRENTICE",
    "mediator": "MEDIATOR_APPRENTICE",
    "nursery": "QUEENS_APPRENTICE",
}
LABELS = {
    "warrior": "Warrior apprentice",
    "medicine": "Medicine cat apprentice",
    "mediator": "Mediator apprentice",
    "nursery": "Queen's apprentice",
}
INTERESTS = {
    "medicine": "healing and the medicine cat path",
    "mediator": "mediation",
    "nursery": "caring for kits",
}


def rank(cat):
    return str(getattr(cat.status.rank, "value", cat.status.rank))


def in_clan(cat):
    return (
        not cat.dead
        and not getattr(cat, "faded", False)
        and getattr(cat.status, "is_clancat", cat.status.alive_in_player_clan)
    )


def player_away(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected:
        return False
    from expansions.beneath_silverpelt.availability import native_away

    return native_away(game.clan.your_cat)


def state(cat):
    value = (cat.history.beginning or {}).get(KEY)
    if value is None:
        return dict(
            schema=1, intent="warrior", mentor=None, discussions={}, appointment=None
        )
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value.get("schema") != 1
        or value.get("intent") not in RANKS
    ):
        raise ValueError("This apprenticeship record needs review before continuing.")
    if not isinstance(value.get("discussions"), dict):
        raise ValueError("Invalid apprenticeship discussions.")
    if value.get("mentor") is not None and not isinstance(value["mentor"], str):
        raise ValueError("Invalid apprenticeship mentor.")
    for role, row in value["discussions"].items():
        if (
            role not in SPECIALISTS
            or not isinstance(row, dict)
            or row.get("decision") not in ("interested", "warrior", "later")
        ):
            raise ValueError("Invalid apprenticeship interest record.")
        if type(row.get("tick")) is not int or row["tick"] < 0:
            raise ValueError("Invalid apprenticeship discussion date.")
    return deepcopy(value)


def write(cat, value):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    if not isinstance(cat.history.beginning, dict):
        raise ValueError("Invalid native beginning history.")

    cat.history.beginning[KEY] = deepcopy(value)


def skill_paths(cat):
    skills = getattr(cat, "skills", None)
    return tuple(
        dict.fromkeys(
            getattr(getattr(s, "path", None), "name", "")
            for s in (
                getattr(skills, "primary", None),
                getattr(skills, "secondary", None),
            )
            if s is not None
        )
    )


def interests(role):
    return PATHS[role] + ("GARDENER",) if role == "medicine" else PATHS[role]


def has_skill(cat, role, tier=0):
    skills = getattr(cat, "skills", None)
    if not skills:
        return False
    if any(skills.meets_skill_requirement(path, tier) for path in PATHS[role]):
        return True
    if role != "medicine" or not skills.meets_skill_requirement("GARDENER", tier):
        return False
    if not tier:
        return True
    from wilder_worlds_core.specialist_roles import studies

    return studies(cat)["courses"].get(role, {}).get("qualified", False)


def aptitude(cat, role):
    return role == "warrior" or has_skill(cat, role)


def available(cat, mentor, role, actors, blocked=(), *, game=None):
    if (
        mentor is cat
        or actors.get(str(mentor.ID)) is not mentor
        or str(mentor.ID) in blocked
        or str(cat.ID) in blocked
        or cat.dead
        or getattr(cat, "outside", False)
        or getattr(cat, "away", False)
        or not in_clan(cat)
        or cat.status.is_shunned()
    ):
        return False
    if (
        getattr(mentor, "dead", False)
        or getattr(mentor, "faded", False)
        or getattr(mentor, "outside", False)
        or getattr(mentor, "away", False)
        or not getattr(mentor, "in_camp", True)
        or not in_clan(mentor)
        or mentor.status.group_ID != cat.status.group_ID
        or mentor.status.is_shunned()
        or rank(mentor) not in MENTORS[role]
        or mentor.moons <= 0
    ):
        return False
    if mentor.not_working():
        return False
    if game is not None:
        absent = optional_callback(game, "weekly.activity.away-at-ceremony") if role == "warrior" else None
        if absent:
            if absent(cat, game) or absent(mentor, game):
                return False
        else:
            away = optional_callback(game, "native.camp.away_on_journey")
            if away and (away(cat) or away(mentor)):
                return False
    if role != "warrior":
        if not has_skill(mentor, role, 1):
            return False

        for pupil in actors.values():
            if (
                pupil is not cat
                and not pupil.dead
                and pupil.status.group_ID == mentor.status.group_ID
                and getattr(pupil, "mentor", None) == mentor.ID
                and pupil.status.rank.is_any_apprentice_rank()
            ):
                return False
    return True


def teachers(cat, role, actors, blocked=(), *, game=None):
    return sorted(
        (
            m
            for m in actors.values()
            if available(cat, m, role, actors, blocked, game=game)
        ),
        key=lambda m: (bool(m.apprentice), str(m.ID)),
    )


def offers(cat, actors, blocked=(), *, game=None):
    from wilder_worlds_core.play_options import queens
    order = [path for path in SPECIALISTS if path != "nursery" or queens()]

    order.sort(
        key=lambda role: next(
            (i for i, p in enumerate(skill_paths(cat)) if p in interests(role)), 99
        )
    )
    result = []
    for role in order:
        if aptitude(cat, role):
            candidates = teachers(cat, role, actors, blocked, game=game)
            if candidates:
                result.append((role, candidates[0]))
    return result


def discussion_due(cat, actors, tick, blocked=(), *, game=None):
    if (
        cat.moons not in (4, 5)
        or cat.dead
        or not in_clan(cat)
        or cat.status.is_shunned()
        or rank(cat) != "kitten"
    ):
        return None
    age = Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None))
    if age.moon not in (4, 5) or age.moon == 5 and age.week == 3:
        return None
    saved = state(cat)
    if (
        saved.get("last_prompt_tick") == tick
        or saved["intent"] != "warrior"
        or saved.get("preference_tick") is not None
        or any(row["tick"] == tick for row in saved["discussions"].values())
    ):
        return None
    for role, mentor in offers(cat, actors, blocked, game=game):
        row = saved["discussions"].get(role)
        if row is None or row["decision"] == "later" and tick - row["tick"] >= 4:
            return role, mentor
    return None


def respond(cat, role, mentor, decision, tick, actors, blocked=(), *, game=None):
    if decision not in ("interested", "warrior", "later"):
        raise ValueError("Choose a conversation response.")
    if (
        role not in SPECIALISTS
        or not aptitude(cat, role)
        or not available(cat, mentor, role, actors, blocked, game=game)
    ):
        raise ValueError(
            "This training offer is no longer available. Your next choice will use the current Clan."
        )
    saved = state(cat)
    saved["discussions"][role] = dict(
        decision=decision,
        mentor=str(mentor.ID),
        tick=tick,
        age=Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None)).encode(),
        skills=list(skill_paths(cat)),
    )
    saved["last_prompt_tick"] = tick
    if decision == "interested":
        saved["intent"] = role
        saved["mentor"] = str(mentor.ID)
    elif decision == "warrior" or saved["intent"] == role:
        saved["intent"] = "warrior"
        saved["mentor"] = None
    if decision == "warrior":
        saved["preference_tick"] = tick
    write(cat, saved)


def plan(cat, actors, blocked=(), *, game=None):
    saved = state(cat)
    role = saved["intent"]
    reason = ""
    if role != "warrior":
        if not aptitude(cat, role):
            role = "warrior"
            reason = "Your specialist interest is recorded, but its skill requirement is not currently met."
        else:
            candidates = teachers(cat, role, actors, blocked, game=game)
            preferred = next(
                (m for m in candidates if str(m.ID) == saved["mentor"]), None
            )
            if preferred:
                return dict(role=role, mentor=preferred, reason="")
            if candidates:
                return dict(
                    role=role,
                    mentor=candidates[0],
                    reason="Your earlier teacher is unavailable. A different mentor can guide you.",
                )
            role = "warrior"
            reason = "No available specialist mentor can take you now. Your interest remains recorded."
    candidates = teachers(cat, "warrior", actors, blocked, game=game)
    return dict(
        role="warrior", mentor=candidates[0] if candidates else None, reason=reason
    )


def identity(plan):
    return plan["role"], str(plan["mentor"].ID) if plan["mentor"] else None


def preview_name(cat):
    from scripts.cat.enums import CatRank

    if cat.name.specsuffix_hidden:
        return str(cat.name)
    return cat.name.prefix + cat.name.names_dict["special_suffixes"][CatRank.APPRENTICE]


def appoint(cat, choice, actors, tick, blocked=(), *, weekly=True, game=None, early=False):
    from scripts.cat.enums import CatRank, CatThought

    age = Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None))
    if early:
        from wilder_worlds_core.early_training import offer
        reviewed = offer(cat, actors, game) if game and weekly and str(cat.ID) not in blocked else None
        if (not reviewed or choice.get("early") != reviewed["early"]
                or identity(choice) != identity(reviewed) or str(reviewed["mentor"].ID) in blocked):
            raise ValueError("The leader or mentor is no longer ready for an early ceremony.")
        choice = reviewed
    elif age.moon < 5 or weekly and age.moon == 5 and age.week != 3:
        raise ValueError("This kit has not reached their apprenticeship advance.")
    if (
        actors.get(str(cat.ID)) is not cat
        or rank(cat) != "kitten"
        or not in_clan(cat)
        or cat.status.is_shunned()
    ):
        raise ValueError("This cat is no longer awaiting an apprenticeship ceremony.")
    if not early and identity(choice) != identity(plan(cat, actors, blocked, game=game)):
        raise ValueError(
            "The available training has changed. Review the updated ceremony before continuing."
        )
    mentor = choice["mentor"]
    role = choice["role"]
    if role != "warrior" and (
        mentor is None
        or not aptitude(cat, role)
        or not available(cat, mentor, role, actors, blocked, game=game)
    ):
        raise ValueError("The specialist apprenticeship is no longer available.")
    if cat.apprentice:
        raise ValueError(
            "A kitten has inconsistent apprentice links; review the save before continuing."
        )

    graph = Graph()
    graph.visit(actors)
    if game is not None:
        graph.object(game.clan)
    for actor in actors.values():
        graph.object(actor)
    for name in ("status", "name", "history", "skills"):
        graph.object(getattr(cat, name, None))
    for skill in (
        getattr(cat.skills, "primary", None),
        getattr(cat.skills, "secondary", None),
    ):
        graph.object(skill)
    for name in ("all_cats_list", "ordered_cat_list"):
        graph.visit(getattr(type(cat), name, None))
    rng = random.getstate()
    old_mentor = cat.mentor
    original_update = cat.update_mentor
    had_override = "update_mentor" in vars(cat)
    override = vars(cat).get("update_mentor")

    cat.update_mentor = lambda *a, **k: None
    try:
        target = getattr(CatRank, RANKS[role])
        cat.rank_change(target, new_thought=False)
        if rank(cat) != str(getattr(target, "value", target)):
            raise ValueError(
                "The apprenticeship could not be started. Review the current training and mentor before continuing."
            )
        if had_override:
            cat.update_mentor = override
        else:
            del cat.update_mentor
        if mentor is not None:
            original_update(mentor.ID)
            if cat.mentor != mentor.ID or cat.ID not in mentor.apprentice:
                raise ValueError("The native mentor assignment did not complete.")
        elif old_mentor:
            cat._Cat__remove_mentor()
        cat.get_new_thought(CatThought.ON_RANK_CHANGE)
        saved = state(cat)
        saved["appointment"] = dict(
            role=role,
            mentor=str(mentor.ID) if mentor else None,
            requested_tick=tick,
            target_age=cat.moons if early else max(6, cat.moons),
            name=str(cat.name),
        )
        if early:
            saved['appointment']['early'] = choice['early']
        write(cat, saved)
    except BaseException:
        graph.restore()
        random.setstate(rng)
        raise
    finally:
        if had_override:
            cat.update_mentor = override
        elif "update_mentor" in vars(cat):
            del cat.update_mentor


def prefer_warrior(cat, tick):
    saved = state(cat)
    saved["intent"] = "warrior"
    saved["mentor"] = None
    saved["preference_tick"] = tick
    write(cat, saved)


def postpone(cat, tick):
    saved = state(cat)
    saved["last_prompt_tick"] = tick
    write(cat, saved)
