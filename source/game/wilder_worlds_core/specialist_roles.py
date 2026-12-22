from functools import wraps
from copy import deepcopy
import random
from integration.quarter_moon.apprenticeship import PATHS, state, has_skill, interests
from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group, member, shunned
from .services import optional_callback, rank
from .object_graph import Graph
from contextlib import contextmanager
from contextvars import ContextVar

ADULT = {"medicine cat": "medicine", "mediator": "mediator", "queen": "nursery"}
PUPIL = {
    "medicine cat apprentice": "medicine",
    "mediator apprentice": "mediator",
    "queen's apprentice": "nursery",
}
TEACHER = {value: key for key, value in ADULT.items()}
APPRENTICE = {value: key for key, value in PUPIL.items()}
LABEL = {"medicine": "medicine cat", "mediator": "mediator", "nursery": "queen"}
MAIN = {"medicine": "HEALER", "mediator": "MEDIATOR", "nursery": "KIT"}
RETRAIN = frozenset(("warrior", "medicine cat", "mediator", "queen", "elder"))
INITIAL = "_ww_initial_medicine_cat"
STUDY = "ww_specialist_training"
START = "ww_specialist_start"
_CREATING = ContextVar("ww_specialist_clan_creation", default=False)


def creating_clan():
    return _CREATING.get()


@contextmanager
def clan_creation():
    token = _CREATING.set(True)
    try:
        yield
    finally:
        _CREATING.reset(token)


def title(value):
    return str(getattr(value, "value", value))


def studies(cat):
    value = (cat.history.beginning or {}).get(STUDY)
    if value is None:
        return dict(schema=1, experience={}, courses={})
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("experience"), dict)
        or not isinstance(value.get("courses"), dict)
        or any(
            not isinstance(key, str) or type(xp) is not int or xp < 0
            for key, xp in value["experience"].items()
        )
        or any(
            role not in TEACHER
            or not isinstance(row, dict)
            or type(row.get("qualified")) is not bool
            or not isinstance(row.get("teachers"), list)
            or any(not isinstance(i, str) for i in row["teachers"])
            or row.get("retraining_from") is not None
            and row["retraining_from"] not in RETRAIN
            for role, row in value["courses"].items()
        )
    ):
        raise ValueError("This specialist training record needs review.")
    return deepcopy(value)


def retraining_from(cat, role=None):

    role = role or PUPIL.get(rank(cat), ADULT.get(rank(cat)))
    if role is None:
        return None
    history = getattr(cat, "history", None)
    return training_origin(getattr(history, "beginning", None), role)


def training_origin(beginning, role):
    progress = (beginning or {}).get(STUDY)
    if not isinstance(progress, dict):
        return None
    course = progress.get("courses", {}).get(role)
    if not isinstance(course, dict):
        return None
    previous = course.get("retraining_from")
    if isinstance(previous, str) and previous in RETRAIN:
        return previous

    experience = progress.get("experience", {})
    return next(
        (
            previous
            for previous in sorted(RETRAIN)
            if previous != TEACHER[role] and type(experience.get(previous)) is int
        ),
        None,
    )


def naming_rank(cat):
    if rank(cat) in PUPIL and retraining_from(cat):
        return None
    if getattr(cat.status, "is_former_clancat", False):
        return cat.status.find_prior_clan_rank()
    return cat.status.rank


def install_names(cls):
    if getattr(cls, "_ww_retraining_names", False):
        return
    native = cls.__repr__

    @wraps(native)
    def display(name):
        cat = getattr(name, "cat", None)
        if cat is not None and rank(cat) in PUPIL and retraining_from(cat):
            return name.prefix + name.suffix
        return native(name)

    cls.__repr__ = display
    cls._ww_retraining_names = True


def prepared(cat):
    threshold = getattr(type(cat), "experience_levels_range", {}).get(
        "prepared", (51,)
    )[0]
    return cat.experience >= threshold and cat.experience_level not in (
        "untrained",
        "trainee",
    )


def capacity(cat, teacher, owner, *, group=None):
    group = str(cat.status.group_ID) if group is None else group
    return not any(
        pupil is not cat
        and member(pupil, group)
        and rank(pupil) in PUPIL
        and getattr(pupil, "mentor", None) == teacher.ID
        for pupil in owner.all_cats.values()
    )


def teachers(cat, role, owner, game, *, group=None):
    group = current_group(cat, game.clan) if group is None else group
    if group is None:
        return []
    away = optional_callback(game, "native.camp.away_on_journey")
    result = []
    for teacher in owner.all_cats.values():
        if (
            teacher is cat
            or not member(teacher, group)
            or rank(teacher) != TEACHER[role]
            or shunned(teacher, group)
            or not teacher.in_camp
            or teacher.not_working()
            or teacher.moons <= 0
            or not has_skill(teacher, role, 1)
            or (away and away(teacher))
        ):
            continue
        if not capacity(cat, teacher, owner, group=group):
            continue
        result.append(teacher)
    preferred = state(cat)["mentor"] if cat is game.clan.your_cat else None
    return sorted(
        result,
        key=lambda teacher: (
            teacher.ID != getattr(cat, "mentor", None),
            teacher.ID != preferred,
            teacher.ID,
        ),
    )


def initialize_pupils(owner, game, *, cats=None):

    from scripts.cat.enums import CatRank

    now = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    pupils = [
        cat
        for cat in (owner.all_cats.values() if cats is None else cats)
        if rank(cat) in PUPIL
        and not getattr(cat, "example", False)
        and current_group(cat, game.clan) is not None
    ]
    for cat in sorted(pupils, key=lambda value: str(value.ID)):
        if START in (cat.history.beginning or {}):
            continue
        role = PUPIL[rank(cat)]
        starting_rank = rank(cat)
        options = teachers(cat, role, owner, game)
        teacher = (
            options[0] if options and has_skill(cat, role) and cat.moons >= 6 else None
        )
        progress = studies(cat)
        course = progress["courses"].setdefault(
            role,
            dict(
                qualified=False,
                teachers=[],
                admitted_tick=now,
                group=str(cat.status.group_ID),
            ),
        )
        if teacher is not None:
            cat.update_mentor(teacher.ID)
            if cat.mentor != teacher.ID or cat.ID not in teacher.apprentice:
                raise ValueError(
                    "The starting specialist teacher assignment did not complete."
                )
            if teacher.ID not in course["teachers"]:
                course["teachers"].append(teacher.ID)
            progress["experience"][starting_rank] = cat.experience
            outcome = "specialist_training"
        else:
            progress["experience"][starting_rank] = 0
            cat.rank_change(CatRank.APPRENTICE, new_thought=False)
            if rank(cat) != "apprentice":
                raise ValueError(
                    "The starting warrior apprenticeship did not complete."
                )
            progress["experience"]["apprentice"] = cat.experience
            outcome = "warrior_training"
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[STUDY] = progress
        cat.history.beginning[START] = dict(
            schema=1,
            path=role,
            initial_rank=starting_rank,
            outcome=outcome,
            teacher=teacher.ID if teacher else None,
            group=str(cat.status.group_ID),
            tick=now,
        )


def taught(cat, role, owner):

    for identifier in (
        getattr(cat, "mentor", None),
        *getattr(cat, "former_mentor", ()),
    ):
        teacher = owner.all_cats.get(identifier)
        if teacher is None:
            continue
        current = (
            identifier == getattr(cat, "mentor", None) and cat.ID in teacher.apprentice
        )
        former = cat.ID in teacher.former_apprentices
        ranks = {
            rank(teacher),
            *(
                str(row.get("rank"))
                for row in getattr(teacher.status, "group_history", ())
                if isinstance(row, dict)
            ),
        }
        course = studies(cat)["courses"].get(role)
        if current and rank(teacher) == TEACHER[role]:
            return True
        if (
            (current or former)
            and course is not None
            and teacher.ID in course["teachers"]
        ):
            return True
        if course is None and former and TEACHER[role] in ranks:
            return True
        appointment = state(cat).get("appointment")
        if (
            (current or former)
            and isinstance(appointment, dict)
            and appointment.get("role") == role
            and appointment.get("mentor") == teacher.ID
        ):
            return True
    return False


def minimum_age():
    from scripts.game_structure import constants

    return constants.CONFIG["graduation"]["min_graduating_age"]


def reason(cat, target, owner, game, *, receiving_group=None):
    target = title(target)
    role = PUPIL.get(target, ADULT.get(target))
    if role is None or rank(cat) == target:
        return ""
    if role == "nursery" and rank(cat) != APPRENTICE[role]:
        from .play_options import queens
        if not queens():
            return "Turn on the Queen role in Settings first."
    if (
        target == "medicine cat"
        and getattr(game, INITIAL, None) is cat
        and has_skill(cat, "medicine", 1)
        and cat.moons >= minimum_age()
        and prepared(cat)
    ):
        return ""
    if getattr(game, "clan", None) is None:
        return "Create the Clan before arranging a new apprenticeship or career."
    from .hearing_jurisdiction import registered

    group = (
        current_group(cat, game.clan) if receiving_group is None else receiving_group
    )
    if (
        group is None
        or not registered(game.clan, group)
        or cat.dead
        or getattr(cat, "faded", False)
        or owner.all_cats.get(str(cat.ID)) is not cat
        or shunned(cat, group)
    ):
        return "This cat must be an available member of a registered Clan."
    if not has_skill(cat, role):
        return f"A relevant {LABEL[role]} interest or skill is required."
    if target in PUPIL:
        if rank(cat) == TEACHER[role]:
            return "This cat already holds the full specialist role."
        birthday = (
            cat is game.clan.your_cat
            and rank(cat) == "kitten"
            and cat.moons == 5
            and Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None)).week == 3
            and state(cat)["intent"] == role
        )
        if cat.moons < 6 and not birthday:
            return "Apprenticeship begins at six moons."
        if not teachers(cat, role, owner, game, group=group):
            return f"An available {LABEL[role]} with room for an apprentice is needed."
        return ""
    if cat.moons < minimum_age():
        return "This cat has not reached the minimum graduation age."
    if not prepared(cat):
        return "Complete basic training before taking a full specialist role."
    progress = studies(cat)
    course = progress["courses"].get(role)
    if course is not None and not course["qualified"]:
        learned = (
            cat.experience
            if rank(cat) == APPRENTICE[role]
            else progress["experience"].get(APPRENTICE[role], 0)
        )
        if (
            learned
            < getattr(type(cat), "experience_levels_range", {}).get("prepared", (51,))[
                0
            ]
        ):
            return (
                "Complete this specialist apprenticeship before taking the full role."
            )
    if has_skill(cat, role, 1):
        return ""
    if rank(cat) != APPRENTICE[role]:
        return "Complete the matching specialist apprenticeship first."
    if not taught(cat, role, owner):
        return "A qualified current or former teacher must have taught this cat."
    return ""


@contextmanager
def recruiting(cat, target, owner, game, group, *, reused=False):

    destination = title(target)
    role = PUPIL.get(destination, ADULT.get(destination))
    if role is None:
        yield
        return
    if not reused:
        yield
        return
    why = reason(cat, target, owner, game, receiving_group=group)
    if why:
        raise ValueError(why)
    from .transfer_transaction import moving

    with moving(game, owner, rng=random):
        yield
        if rank(cat) != destination:
            raise ValueError(
                "The specialist assignment did not complete. The admission has been kept unchanged."
            )
        if destination in PUPIL:
            teacher = owner.all_cats.get(cat.mentor)
            if (
                teacher not in teachers(cat, role, owner, game)
                or cat.ID not in teacher.apprentice
            ):
                raise ValueError(
                    "The specialist teacher assignment did not complete. The admission has been kept unchanged."
                )
            progress = studies(cat)
            course = progress["courses"].setdefault(
                role,
                dict(
                    qualified=False,
                    teachers=[],
                    admitted_tick=Calendar.load(
                        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                    ).tick,
                    group=group,
                ),
            )
            if teacher.ID not in course["teachers"]:
                course["teachers"].append(teacher.ID)
            if cat.history.beginning is None:
                cat.history.beginning = {}
            cat.history.beginning[STUDY] = progress


def permitted(cat, target, game):
    if title(target) not in ADULT and title(target) not in PUPIL:
        return True
    return not reason(cat, target, type(cat), game)


def graduation(cat, owner, game):
    role = PUPIL.get(rank(cat))
    return role is None or not reason(cat, TEACHER[role], owner, game)


def install_cat(cls, game):
    if getattr(cls, "_ww_specialist_training", False):
        return
    native = cls.rank_change
    native_mentor = getattr(cls, "is_valid_mentor", None)
    if native_mentor is not None:

        @wraps(native_mentor)
        def valid_mentor(cat, teacher):
            if not native_mentor(cat, teacher):
                return False
            role = PUPIL.get(rank(cat))
            if role is None:
                return True
            return has_skill(teacher, role, 1) and capacity(cat, teacher, cls)

        cls.is_valid_mentor = valid_mentor

    @wraps(native)
    def change(cat, target, *args, **kwargs):
        destination = title(target)
        role = PUPIL.get(destination, ADULT.get(destination))
        origin = rank(cat)
        if (
            origin == destination
            or role is None
            and STUDY not in (cat.history.beginning or {})
        ):
            return native(cat, target, *args, **kwargs)
        if reason(cat, target, cls, game):
            return False
        if getattr(game, INITIAL, None) is cat:
            return native(cat, target, *args, **kwargs)
        graduating = destination in ADULT and rank(cat) == APPRENTICE[role]
        teacher = teachers(cat, role, cls, game)[0] if destination in PUPIL else None
        graph = Graph()
        graph.object(game.clan)
        for actor in cls.all_cats.values():
            graph.object(actor)
        for name in ("status", "name", "history", "skills"):
            graph.object(getattr(cat, name, None))
        for skill in (cat.skills.primary, cat.skills.secondary):
            graph.object(skill)
        for name in ("all_cats_list", "ordered_cat_list"):
            graph.visit(getattr(cls, name, None))
        rng = random.getstate()

        override = "update_mentor" in vars(cat)
        update = cat.update_mentor
        if teacher is not None and not override:
            cat.update_mentor = lambda *a, **k: update(teacher.ID)
        try:
            progress = studies(cat)
            progress["experience"][origin] = cat.experience
            previous = origin if origin in RETRAIN else retraining_from(cat)
            if destination in PUPIL and previous:
                course = progress["courses"].setdefault(
                    role,
                    dict(
                        qualified=False,
                        teachers=[],
                        admitted_tick=Calendar.load(
                            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                        ).tick,
                        group=str(cat.status.group_ID),
                    ),
                )
                course["retraining_from"] = previous
                if cat.history.beginning is None:
                    cat.history.beginning = {}
                cat.history.beginning[STUDY] = progress
            if destination in PUPIL:
                cat.experience = progress["experience"].get(destination, 0)
            elif destination in progress["experience"]:
                cat.experience = progress["experience"][destination]
            result = native(cat, target, *args, **kwargs)
            if rank(cat) != destination:
                graph.restore()
                random.setstate(rng)
                return result
            if (
                teacher is not None
                and not override
                and (cat.mentor != teacher.ID or cat.ID not in teacher.apprentice)
            ):
                raise ValueError("The specialist teacher assignment did not complete.")
            if graduating:
                for skill in (cat.skills.primary, cat.skills.secondary):
                    if skill is not None and skill.path.name in interests(role):
                        skill.interest_only = False
            if role is not None:
                course = progress["courses"].setdefault(
                    role,
                    dict(
                        qualified=False,
                        teachers=[],
                        admitted_tick=Calendar.load(
                            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                        ).tick,
                        group=str(cat.status.group_ID),
                    ),
                )
                if (
                    teacher is not None
                    and not override
                    and teacher.ID not in course["teachers"]
                ):
                    course["teachers"].append(teacher.ID)
                if destination in ADULT:
                    course["qualified"] = True
            progress["experience"][destination] = cat.experience
            if cat.history.beginning is None:
                cat.history.beginning = {}
            cat.history.beginning[STUDY] = progress
            if graduating and cat is game.clan.your_cat and retraining_from(cat):
                cat.w_done = False
            return result
        except BaseException:
            graph.restore()
            random.setstate(rng)
            raise
        finally:
            if teacher is not None and not override and "update_mentor" in vars(cat):
                del cat.update_mentor

    cls.rank_change = change
    cls._ww_specialist_training = True


def install_skills(cls, skill_type, paths):
    if getattr(cls, "_ww_specialist_generation", False):
        return
    native = cls.generate_new_catskills

    @wraps(native)
    def generate(rank, age, *args, **kwargs):
        value = native(rank, age, *args, **kwargs)
        role = ADULT.get(title(rank), PUPIL.get(title(rank)))
        if role is not None and not any(
            skill is not None and skill.path.name in PATHS[role]
            for skill in (value.primary, value.secondary)
        ):
            template = value.secondary or value.primary
            value.secondary = skill_type(
                getattr(paths, MAIN[role]),
                points=template.points if template else 0,
                interest_only=title(rank) in PUPIL,
            )
        return value

    cls.generate_new_catskills = staticmethod(generate)
    cls._ww_specialist_generation = True


def install_screen(cls, owner, game):
    if getattr(cls, "_ww_specialist_controls", False):
        return
    native = cls.update_disabled_buttons

    @wraps(native)
    def update(screen):
        result = native(screen)
        cat = screen.the_cat
        if cat is None or current_group(cat, game.clan) != current_group(
            game.clan.your_cat, game.clan
        ):
            return result
        prior = studies(cat)["experience"].get("warrior", 0)
        if (
            rank(cat) in PUPIL
            and prior
            >= getattr(type(cat), "experience_levels_range", {}).get("prepared", (51,))[
                0
            ]
        ):
            screen.switch_warrior.enable()
            screen.switch_warrior.set_tooltip(
                "Return to the warrior role and its saved experience."
            )
        else:
            screen.switch_warrior.set_tooltip("")
        for button, target in screen.role_actions.items():
            destination = title(target)
            if destination not in ADULT and destination not in PUPIL:
                continue
            if destination in (APPRENTICE["nursery"], "queen"):
                from .play_options import queens
                if not queens():
                    button.disable()
                    button.hide()
                    continue
            why = reason(cat, target, owner, game)
            retraining = destination in PUPIL and rank(cat) in RETRAIN
            if retraining and not why:
                button.enable()
            elif why:
                button.disable()
            button.set_tooltip(
                why
                or (
                    f"Train with an available {LABEL[PUPIL[destination]]}."
                    if retraining
                    else ""
                )
            )
        return result

    cls.update_disabled_buttons = update
    cls._ww_specialist_controls = True
    native_blurb = getattr(cls, "get_role_blurb", None)
    if native_blurb is not None:

        @wraps(native_blurb)
        def blurb(screen):
            cat = screen.the_cat
            role = PUPIL.get(rank(cat))
            if role is None or not retraining_from(cat):
                return native_blurb(screen)
            teacher = owner.all_cats.get(cat.mentor)
            guide = (
                f" {teacher.name} is their assigned mentor."
                if teacher
                else " The Clan is looking for a teacher to continue their training."
            )
            return f"{cat.name} is retraining as a {LABEL[role]} and keeps their earned name.{guide} They must complete the specialist training before taking the full role."

        cls.get_role_blurb = blurb


def install_clan(cls, game):
    if getattr(cls, "_ww_specialist_foundation", False):
        return
    native_post, native_new, native_create = (
        cls.post_initialization_functions,
        cls.new_medicine_cat,
        cls.create_clan,
    )

    @wraps(native_create)
    def create(clan, *args, **kwargs):
        with clan_creation():
            return native_create(clan, *args, **kwargs)

    @wraps(native_post)
    def post(clan):
        cat = clan.medicine_cat
        if cat is None:
            return native_post(clan)

        if cat.moons < minimum_age() or not prepared(cat):
            raise ValueError(
                "The starting medicine cat needs completed basic training."
            )
        if not has_skill(cat, "medicine", 1):
            from scripts.cat.skills import Skill, SkillPath

            template = cat.skills.secondary or cat.skills.primary
            cat.skills.secondary = Skill(
                SkillPath.HEALER,
                points=max(0, template.points if template else 0),
                interest_only=False,
            )
        previous = getattr(game, INITIAL, None)
        had = hasattr(game, INITIAL)
        setattr(game, INITIAL, cat)
        try:
            return native_post(clan)
        finally:
            if had:
                setattr(game, INITIAL, previous)
            else:
                delattr(game, INITIAL)

    @wraps(native_new)
    def new(clan, cat):
        if cat is not None and not permitted(cat, "medicine cat", game):
            return False
        return native_new(clan, cat)

    cls.post_initialization_functions, cls.new_medicine_cat, cls.create_clan = (
        post,
        new,
        create,
    )
    cls._ww_specialist_foundation = True
