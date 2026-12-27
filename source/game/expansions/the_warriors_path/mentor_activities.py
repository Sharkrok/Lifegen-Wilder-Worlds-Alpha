"""Weekly lessons chosen by the player, including joint outings with another pair."""
from copy import deepcopy

from wilder_worlds_core.hearing_jurisdiction import current_group, member
from wilder_worlds_core.services import rank
from . import activities, activity_weather, time_slots
from .activities import ActivityError
from .training_checks import FOCUS


PERIODS = ("dawn", "daytime", "dusk")


def pupils(owner, game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    return [cat for cat in owner.all_cats.values()
            if str(getattr(cat, "mentor", None)) == actor.ID and member(cat, group)
            and activities.apprentice(cat) and activities._mentor_role(cat, actor)]


def assignment(value, actor):
    return next((r for r in value["plans"] if r["leader"] == actor.ID
                 and r["status"] != "cancelled" and actor.ID in r["mentors"].values()
                 and "mentor_lesson" not in r and not r.get("mentor_cover")
                 and not r.get("planning_job")), None)


def release_automatic(value, game):
    """Free only an untouched default from a save made before manual scheduling."""
    actor = game.clan.your_cat
    row = assignment(value, actor)
    if (not row or row["status"] != "planned" or row["revision"] or row["requests"]
            or row.get("mentor_choice") or row.get("progress_review_order")
            or row.get("assessment_transit") or row["decided_by"] != actor.ID
            or row["id"] != f"weekly_activity|{value['tick']}|{row['group']}|{actor.ID}"
            or set(row["participants"]) != {actor.ID, *row["mentors"]}
            or set(row["mentors"].values()) != {actor.ID}):
        return value, False
    return dict(value, plans=[r for r in value["plans"] if r is not row]), True


def options(owner, game, period):
    from .activity_ui import plan_choices

    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    value = activities.current(game)
    if not value or not group or period not in PERIODS:
        raise ActivityError("Open this week’s schedule and choose dawn, day or dusk.")
    previous = assignment(value, actor)
    if previous and (previous["status"] != "planned" or previous.get("progress_review_order")
                     or previous.get("assessment_transit")
                     or any(i != actor.ID for i in previous["requests"])):
        raise ActivityError("This week’s lesson is already underway, completed or committed to another group.")
    exclude = previous["id"] if previous else None

    def available(cat):
        return (activities.fit(cat, group, game)
                and not time_slots.occupant(cat, period, game, exclude=exclude)
                and not time_slots.field_used(cat, period, game))

    if not available(actor):
        raise ActivityError("You’re busy or recovering. Try another time when you’re free.")
    learners = [cat for cat in pupils(owner, game) if available(cat)]
    if not learners:
        raise ActivityError("No apprentice of yours is free then. Check their duties or try another time.")
    draft = activities._plan(game, group, actor, [actor, *learners], "camp", "supervised Clan duties", period)
    choices = {}
    for label, choice in plan_choices(draft, game, owner=owner).items():
        kind, focus = choice[:2]
        if label.startswith("Dawn training:") or focus == FOCUS and period != "daytime":
            continue
        choices[label] = (kind, focus)

    pairs = {}
    if len(learners) <= 3 and rank(actor) in activities.WARRIORS:
        for cat in owner.all_cats.values():
            if not member(cat, group) or rank(cat) != "apprentice":
                continue
            teacher = owner.all_cats.get(cat.mentor)
            if (teacher is None or teacher is actor or not activities._mentor_role(cat, teacher)
                    or not available(teacher) or not available(cat)):
                continue
            pairs[(teacher.ID, cat.ID)] = (teacher, cat)
    stamp = (value["tick"], actor.ID, exclude, previous["revision"] if previous else None,
             tuple(draft["participants"]), period)
    return stamp, draft, choices, pairs


def joint(choice):
    return choice[0] in ("training", "hunting", "border") and choice[1] != FOCUS


def schedule(owner, game, stamp, label, guests=None):
    """Check the live timetable again and commit the entire party together."""
    actor = game.clan.your_cat
    current, row, choices, pairs = options(owner, game, stamp[-1])
    if stamp != current or label not in choices:
        raise ActivityError("Your plans have changed. Review the group and choose again.")
    kind, focus = choices[label]
    if guests:
        if not joint(choices[label]) or guests not in pairs:
            raise ActivityError("That pair can’t join this activity. Choose another pair or go just with your apprentice.")
        teacher, pupil = pairs[guests]
        people = [owner.all_cats[i] for i in row["participants"]]
        row = activities._plan(game, row["group"], actor, [*people, teacher, pupil], kind, focus, row["period"])
    row.update(kind=kind, focus=focus, mentor_choice=True)
    value = deepcopy(activities.current(game))
    old = assignment(value, actor)
    if old:
        row.update(id=old["id"], revision=old["revision"] + 1)
    else:
        row["id"] = f"mentor_choice|{row['tick']}|{actor.ID}|{len(value['plans'])}"
    from .climbing import problem
    from .activity_native import start_allowed

    if blocked := activity_weather.departure_error(row, game) or problem(row, owner, game):
        raise ActivityError(blocked)
    start_allowed(row, game, owner=owner)
    if guests:
        # The mentor answers for the pair. Reopening the menu can't reroll the answer.
        rng = activities._rng(game, f"joint|{kind}|{row['period']}", [actor, teacher, pupil])
        chance = .8 + activities._score(teacher, actor) / 250
        if rng.random() >= max(.1, min(.98, chance)):
            raise ActivityError(f"“I’d like to work with {pupil.name} on my own today,” {teacher.name} says. Try another pair or go without them.")
        row["reason"] = f"{teacher.name} agrees to bring {pupil.name} along."
    if old:
        value["plans"][value["plans"].index(old)] = row
    else:
        value["plans"].append(row)
    activities.validate_read(game, value)
    activities._write(game, value)
    return row
