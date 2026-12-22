from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from html import escape
import random
import logging

from integration.quarter_moon.clock import Calendar
from . import lesson_progress, nursery_activities, social_news
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank

KEY = "ww_nursery_work"
ACTIVITIES = frozenset(
    ("mossball", "playfight", "lecture", "clean", "tell story", "scavenger hunt")
)
COACHING = {
    "mossball": "Let {kit} have a turn before you roll the moss back.",
    "playfight": "Keep the game gentle, and pause if {kit} gets too excited.",
    "lecture": "Give {kit} time to ask a question rather than doing all the talking.",
    "clean": "Let {kit} help with one small part while you keep an eye on the nest.",
    "tell story": "Pause so {kit} can ask questions about the story.",
    "scavenger hunt": "Keep {kit} nearby and make sure the hiding places are safe.",
}
_RUN = ContextVar("ww_nursery_activity", default=None)


def read(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError(
            "The nursery-work record needs review. Its original data was preserved."
        )
    dates = set()
    for row in value["records"]:
        if (
            not isinstance(row, dict)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or row.get("caregiver") != cat.ID
            or row.get("activity") not in ACTIVITIES
            or type(row.get("successful")) is not bool
            or not isinstance(row.get("kit"), str)
            or not isinstance(row.get("world"), str)
            or not isinstance(row.get("group"), str)
            or row.get("teacher") is not None
            and not isinstance(row["teacher"], str)
            or not isinstance(row.get("progress"), dict)
            or not isinstance(row.get("text"), str)
            or row.get("id")
            != social_news.seal(
                {key: value for key, value in row.items() if key != "id"}
            )
            or (row["world"], row["tick"]) in dates
        ):
            raise ValueError(
                "A saved nursery activity needs review. Its original data was preserved."
            )
        dates.add((row["world"], row["tick"]))
    return deepcopy(value)


def skill(cat):
    from scripts.cat.skills import SkillPath

    return next(
        (
            item
            for item in (cat.skills.primary, cat.skills.secondary)
            if item is not None and item.path == SkillPath.KIT
        ),
        None,
    )


def teacher(cat, owner, game):
    if rank(cat) != "queen's apprentice":
        return None
    from .specialist_roles import has_skill
    from .childhood import present
    from .recovery_moments import contagious

    group = current_group(cat, game.clan)
    other = owner.all_cats.get(cat.mentor)
    if (
        other is not None
        and other is not cat
        and current_group(other, game.clan) == group
        and rank(other) == "queen"
        and cat.ID in other.apprentice
        and present(other, owner, game)
        and nursery_activities.caretaker_available(other, group)
        and not contagious(other)
        and has_skill(other, "nursery", 1)
    ):
        return other
    return None


def timetable(game, people, kit, *, source=None, expected=None, summary=None):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.nursery-work-time"
    callback = (
        runtime.get(key)
        if runtime is not None and key in runtime.capabilities
        else None
    )
    if callback is None:
        return dict(period=None, assignment=None), ""
    return callback(
        game, people, kit=kit, identifier=source, expected=expected, summary=summary
    )


def proposal(screen, owner, game):
    from .childhood import present
    from .recovery_moments import contagious

    actor, kit = screen.the_cat, screen.selected_cat
    if actor is None or owner.all_cats.get(actor.ID) is not actor:
        return None, "Choose a current nursery caregiver."
    group = nursery_activities.caretaker_group(actor, game)
    if (
        group is None
        or not present(actor, owner, game)
        or not nursery_activities.caretaker_available(actor, group)
        or contagious(actor)
    ):
        return None, "The caregiver must be present and well enough to care for kits."
    if actor.did_activity:
        return (
            None,
            "This caregiver has already completed a nursery activity this week.",
        )
    if screen.activity not in ACTIVITIES:
        return None, "Choose a nursery activity."
    if (
        kit is None
        or not nursery_activities.activity_kit(kit, group)
        or not present(kit, owner, game)
        or kit.not_working()
        or contagious(kit)
    ):
        return None, "Choose a kit who is present and well enough to join in."
    now = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    book = read(actor)
    if any(
        row["world"] == str(game.clan.name) and row["tick"] >= now
        for row in book["records"]
    ):
        return (
            None,
            "This week’s nursery activity is already recorded, or its date needs review.",
        )
    supervisor = teacher(actor, owner, game)
    if rank(actor) == "queen's apprentice" and supervisor is None:
        return (
            None,
            "The apprentice’s trained nursery mentor must be present to supervise this activity.",
        )
    crew = [actor] + ([supervisor] if supervisor else [])
    timing, reason = timetable(game, crew, kit)
    if reason:
        return None, reason
    return dict(
        actor=actor,
        kit=kit,
        teacher=supervisor,
        crew=crew,
        timing=timing,
        book=book,
        tick=now,
        group=group,
        source="nursery-work|"
        + social_news.seal(
            dict(world=str(game.clan.name), tick=now, actor=actor.ID, group=group)
        ),
    ), ""


def grant(cat, supervisor, successful):
    from scripts.cat.skills import SkillPath

    return lesson_progress.lesson_reward(
        "Nursery activity" if supervisor is not cat else "Nursery instruction",
        cat,
        supervisor if supervisor is not cat else None,
        skill(cat),
        rng=random,
        path=SkillPath.KIT,
        successful=successful,
    )


def description(cat, reward):
    label = (
        "Kit Care interest practice"
        if skill(cat) is not None and skill(cat).interest_only
        else "Kit Care practice"
    )
    return f"{cat.name}: +{reward['experience_gain']:g} experience; +{reward['gain']:g} {label}."


def hint(screen, owner, game):
    value, reason = proposal(screen, owner, game)
    if reason:
        return reason
    from scripts.cat.skills import SkillPath

    estimate = lesson_progress.lesson_estimate(
        "Nursery activity",
        value["actor"],
        value["teacher"],
        skill(value["actor"]),
        path=SkillPath.KIT,
    )
    good, practice = estimate["outcomes"]["success"], estimate["outcomes"]["practice"]
    text = (
        "Caregiver practice: +"
        + str(good["experience_gain"])
        + " experience / +"
        + str(good["gain"])
        + " Kit Care on success; +"
        + str(practice["experience_gain"])
        + " / +"
        + str(practice["gain"])
        + " otherwise. "
        "The kit’s displayed abilities may also change."
    )
    if value["teacher"] is not None:
        text += " Mentor: " + str(value["teacher"].name) + "."
    if value["timing"]["period"] is not None:
        text += " Uses the team’s " + value["timing"]["period"] + " slot."
    return text


def install(cls, owner, game):
    if cls.__dict__.get("_ww_nursery_progress", False):
        return
    can_play, change = cls.can_play, cls.change_cat
    get_success, show, update = (
        cls.get_success,
        cls.show_activity_result,
        cls.update_selected_cat,
    )

    @wraps(can_play)
    def allowed(screen):
        return can_play(screen) and not proposal(screen, owner, game)[1]

    @wraps(get_success)
    def success(screen):
        result = get_success(screen)
        frame = _RUN.get()
        if frame is not None and frame["screen"] is screen:
            frame["successful"] = bool(result)
        return result

    @wraps(show)
    def display(screen, text):
        frame = _RUN.get()
        if frame is not None and frame["screen"] is screen:
            frame["text"] = text
            return
        return show(screen, text)

    @wraps(update)
    def details(screen):
        result = update(screen)
        if getattr(screen, "heading2", None) is not None:
            screen.heading2.set_text(escape(hint(screen, owner, game)))
        return result

    @wraps(change)
    def perform(screen):
        from .leadership_journey import savepoint, change as relationship
        from .life_events import brook_record_life

        value, reason = proposal(screen, owner, game)
        if reason:
            show(screen, escape(reason))
            details(screen)
            return
        frame = dict(screen=screen)
        token = _RUN.set(frame)
        try:
            with savepoint(owner, game, random):
                abilities = {
                    field: getattr(value["kit"], field)
                    for field in ("courage", "compassion", "intelligence", "empathy")
                }
                result = change(screen)
                if (
                    "successful" not in frame
                    or "text" not in frame
                    or not value["actor"].did_activity
                ):
                    raise ValueError(
                        "The nursery activity did not produce a complete result."
                    )
                actor, kit, supervisor = value["actor"], value["kit"], value["teacher"]
                progress = {actor.ID: grant(actor, supervisor, frame["successful"])}
                if supervisor is not None:
                    progress[supervisor.ID] = grant(supervisor, supervisor, True)
                outcome_text = frame["text"]
                if supervisor is not None:
                    guidance = (
                        str(supervisor.name)
                        + " stays to supervise. “"
                        + COACHING[screen.activity].format(kit=kit.name)
                        + "”"
                    )
                    outcome_text = escape(guidance) + "<br><br>" + outcome_text
                text = (
                    outcome_text
                    + "<br><br>"
                    + "<br>".join(
                        escape(description(owner.all_cats[i], reward))
                        for i, reward in progress.items()
                    )
                )
                ability_changes = {
                    field: getattr(kit, field) - amount
                    for field, amount in abilities.items()
                }
                changed = ", ".join(
                    field.capitalize() + f" {amount:+g}"
                    for field, amount in ability_changes.items()
                    if amount
                )
                text += "<br>" + escape(
                    str(kit.name)
                    + ": "
                    + (changed if changed else "abilities unchanged this time")
                    + "."
                )
                plain = (
                    str(actor.name)
                    + " and "
                    + str(kit.name)
                    + " completed the nursery activity: "
                    + screen.activity
                    + "."
                )
                effects = dict(
                    caregiver=relationship(
                        actor, kit, (("like", 2), ("comfort", 2)), plain
                    ),
                    kit=relationship(kit, actor, (("like", 2), ("comfort", 2)), plain),
                )
                timing, error = timetable(
                    game,
                    value["crew"],
                    kit,
                    source=value["source"],
                    expected=value["timing"],
                    summary=escape(plain),
                )
                if error:
                    raise ValueError(error)
                row = dict(
                    world=str(game.clan.name),
                    tick=value["tick"],
                    group=value["group"],
                    caregiver=actor.ID,
                    kit=kit.ID,
                    teacher=supervisor.ID if supervisor else None,
                    activity=screen.activity,
                    successful=frame["successful"],
                    text=plain,
                    outcome_text=outcome_text,
                    progress=progress,
                    timing=timing,
                    changes=effects,
                    kit_ability_changes=ability_changes,
                )
                row["id"] = social_news.seal(row)
                value["book"]["records"].append(row)
                history_beginning(actor)[KEY] = value["book"]
                brook_record_life(
                    [actor, kit] + ([supervisor] if supervisor else []),
                    game.clan.age,
                    "Nursery",
                    "Nursery activity",
                    plain,
                    dict(
                        private=True,
                        ww_tick=value["tick"],
                        nursery_work=value["source"],
                        practice=deepcopy(progress),
                        relationship_changes=effects,
                        kit_ability_changes=ability_changes,
                    ),
                    key=value["source"],
                    recipients=[cat.ID for cat in value["crew"]],
                    observers=[actor.ID, kit.ID]
                    + ([supervisor.ID] if supervisor else []),
                )

                show(screen, text)
                details(screen)
                return result
        except Exception:
            logging.getLogger(__name__).exception(
                "Nursery activity was rolled back before completion"
            )
            show(
                screen,
                "The nursery activity could not finish. Your activity time and progress were kept as they were. Please return and try again.",
            )
            screen.heading2.set_text(
                "Activity not completed. Return and reopen Nursery Activities to try again."
            )
            screen.confirm_mentor.disable()
            return None
        finally:
            _RUN.reset(token)

    cls.can_play, cls.get_success, cls.show_activity_result = allowed, success, display
    cls.update_selected_cat, cls.change_cat = details, perform
    cls._ww_nursery_progress = True
