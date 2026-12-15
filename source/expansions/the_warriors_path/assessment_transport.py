from copy import deepcopy
from math import isfinite

from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import rank
from wilder_worlds_core.social_news import seal
from . import activities, assessment_choices as choices

CASE = "duty_focus_hunt"
KEY = "prey_transport"
FIELDS = {
    "case",
    "check",
    "carrier",
    "observer",
    "learner",
    "group",
    "tick",
    "booking",
    "quantity",
    "status",
    "native_gain",
    "seal",
}


def qualified(cat, group, game, owner):
    from .assessments import wt_fit

    return (
        cat is not None
        and owner.all_cats.get(cat.ID) is cat
        and cat.moons >= 12
        and rank(cat) in ("warrior", "deputy", "leader")
        and current_group(cat, game.clan) == group
        and wt_fit(cat, game)
        and cat.experience
        >= getattr(cat, "experience_levels_range", {}).get("prepared", (51, 110))[0]
    )


def valid(row, value):
    plan = row["plan"]
    check = row["checks"].get("first_vole")
    if (
        row["case"] != CASE
        or not isinstance(value, dict)
        or set(value) != FIELDS
        or value["case"] != CASE
        or value["check"] != "first_vole"
        or value["carrier"] != plan["assessor"]
        or value["observer"] != plan.get("helper_id")
        or value["learner"] != plan["actor"]
        or value["group"] != plan["group"]
        or type(value["tick"]) is not int
        or value["tick"] != plan["tick"]
        or value["booking"] != row["booking"]
        or value["quantity"] != 1
        or type(value["quantity"]) is not int
        or value["status"] not in ("outbound", "delivered", "unreturned")
        or type(value["native_gain"]) not in (int, float)
        or not isfinite(value["native_gain"])
        or value["native_gain"] < 0
        or value["status"] != "delivered"
        and value["native_gain"] != 0
        or not check
        or not check.get("success")
        or check.get("prey") != "vole"
        or not check.get("food", True)
        or check.get("quantity", 1) != 1
    ):
        return False
    return value["seal"] == seal(
        {key: item for key, item in value.items() if key != "seal"}
    )


def read(row):
    value = row.get(KEY)
    if value is not None and not valid(row, value):
        raise choices.AssessmentError(
            "The saved prey handoff needs review. Its original record has been preserved."
        )
    return value


def stamp(row, value):
    value["seal"] = seal({key: item for key, item in value.items() if key != "seal"})
    row[KEY] = value


def deliver(row, game, owner):
    value = read(row)
    if value is None or value["status"] != "outbound":
        return deepcopy(value)
    if activities.tick(game) != value["tick"]:
        raise choices.AssessmentError(
            "The week changed before the prey carrier returned."
        )
    carrier = owner.all_cats.get(value["carrier"])
    group = value["group"]
    returned = (
        current_group(game.clan.your_cat, game.clan) == group
        and carrier is not None
        and not carrier.dead
        and not carrier.faded
        and current_group(carrier, game.clan) == group
        and not carrier.status.is_lost(group)
        and not carrier.status.is_exiled(group)
    )
    value = deepcopy(value)
    value["status"] = "delivered" if returned else "unreturned"
    pile = getattr(game.clan, "freshkill_pile", None)
    if returned and pile is not None:
        before = pile.total_amount
        pile.add_freshkill(value["quantity"])
        value["native_gain"] = float(pile.total_amount - before)
        if not isfinite(value["native_gain"]) or value["native_gain"] < 0:
            raise choices.AssessmentError(
                "The delivered prey could not be recorded in the Clan’s food supply."
            )
    stamp(row, value)
    return deepcopy(value)


def act(row, step, selected, game, owner):
    if row["case"] != CASE:
        return
    plan = row["plan"]
    current = read(row)
    if step["id"] == "handoff":
        if current is not None:
            raise choices.AssessmentError("This catch has already been handed over.")
        observer = owner.all_cats.get(plan.get("helper_id"))
        if not qualified(observer, plan["group"], game, owner):
            raise choices.AssessmentError(
                "The assigned relief observer can no longer supervise this part of the check."
            )
        stamp(
            row,
            dict(
                case=CASE,
                check="first_vole",
                carrier=plan["assessor"],
                observer=observer.ID,
                learner=plan["actor"],
                group=plan["group"],
                tick=plan["tick"],
                booking=row["booking"],
                quantity=1,
                status="outbound",
                native_gain=0,
            ),
        )
        if not valid(row, row[KEY]):
            raise choices.AssessmentError(
                "Only the actual vole catch can be handed over."
            )
        row["log"][-1]["handoff"] = deepcopy(row[KEY])
    elif step["id"] == "carrier_return":
        if current is None:
            raise choices.AssessmentError("There is no recorded prey carrier to meet.")
        result = deliver(row, game, owner)
        if result["status"] != "delivered":
            raise choices.AssessmentError(
                "The carrier has not returned. End the interrupted check for review."
            )
        row["log"][-1]["delivery"] = result


def finish(row, game, owner):
    if row["case"] != CASE:
        return None

    return deliver(row, game, owner)
