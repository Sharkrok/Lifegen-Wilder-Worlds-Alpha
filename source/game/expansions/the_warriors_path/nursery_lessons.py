from copy import deepcopy

from wilder_worlds_core import kit_care
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.recovery_moments import present
from wilder_worlds_core.services import rank
from . import activities, activity_weather


def offers(game):
    from .activity_native import environment
    from .mentor_outings import DRILLS
    from .training_cohort import supervised
    from .training_checks import FOCUS

    owner, actual = environment()
    actor = game.clan.your_cat
    if (
        game is not actual
        or not 12 <= kit_care.age(actor) < 24
        or rank(actor) != "kitten"
        or not present(actor, owner, game)
        or actor.not_working()
    ):
        return []
    value = activities.current(game)
    group = current_group(actor, game.clan)
    if value is None or value["tick"] != activities.tick(game) or group is None:
        return []
    result = []
    for row in value["plans"]:
        if (
            row["group"] != group
            or row["status"] != "planned"
            or row["kind"] not in ("training", "hunting")
            or actor.ID in row["participants"]
            or not activities.live(row, owner, game)
            or activity_weather.restriction(row, game) is not None
        ):
            continue
        teacher = owner.all_cats.get(row["leader"])
        if (
            teacher is None
            or rank(teacher) not in ("warrior", "deputy", "leader")
            or not present(teacher, owner, game)
        ):
            continue
        for identifier, mentor in sorted(row["mentors"].items()):
            pupil = owner.all_cats.get(identifier)
            if (
                mentor != teacher.ID
                or pupil is None
                or rank(pupil) != "apprentice"
                or not present(pupil, owner, game)
                or not supervised(row, pupil, owner, game)
            ):
                continue
            if row["kind"] == "training":
                if row["focus"] not in DRILLS:
                    continue
                technique = DRILLS[row["focus"]][0][0]
                explanation = (
                    f"I'll show {pupil.name} how to {technique}. "
                    "Then we'll see if they can do it while I watch."
                )
            elif row["focus"] == FOCUS:
                explanation = (
                    f"I'm going to watch {pupil.name} hunt. I want to see which bits "
                    "we still need to work on together."
                )
            else:
                explanation = (
                    f"We'll find a fresh trail. Then it's up to {pupil.name} to follow "
                    "it and get close enough to pounce."
                )
            trait = str(pupil.personality.trait)
            voice = (
                "quiet"
                if trait in ("reserved", "insecure", "nervous", "quiet", "shy")
                else "eager"
                if trait in ("playful", "adventurous", "bold", "confident")
                else "matter_of_fact"
            )
            saved = {
                key: deepcopy(row[key])
                for key in (
                    "id",
                    "revision",
                    "tick",
                    "group",
                    "kind",
                    "focus",
                    "period",
                    "leader",
                    "participants",
                    "mentors",
                    "status",
                )
            }
            edge = pupil.relationships.get(actor.ID)
            conversation = dict(
                purpose="progress_check" if row["focus"] == FOCUS else "lesson",
                openness="confiding" if getattr(edge, "trust", 0) >= 35 else "guarded",
            )
            result.append(
                dict(
                    assignment=saved,
                    teacher=teacher.ID,
                    learner=pupil.ID,
                    names={cat.ID: str(cat.name) for cat in (teacher, pupil)},
                    explanation=explanation,
                    voice=voice,
                    conversation=conversation,
                )
            )

    def order(item):
        pupil = owner.all_cats[item["learner"]]
        edge = actor.relationships.get(pupil.ID)
        from wilder_worlds_core.close_gifts import known_family

        return (
            not known_family(actor, pupil),
            -getattr(edge, "like", 0),
            item["assignment"]["period"],
            pupil.ID,
            item["assignment"]["id"],
        )

    return sorted(result, key=order)
