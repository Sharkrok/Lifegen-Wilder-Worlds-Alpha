from copy import deepcopy
from .joining_attendance import seal
from .joining_field_story import context

MECHANISMS = {
    "fox": "bad_landing_avoiding_fox",
    "flood": "slip_avoiding_floodwater",
    "defense": "bad_landing_after_rear_guard",
}
CONDITION = "broken bone"


def apply(task, incoming, leader, trial, game):
    if not task.get("injured"):
        return
    context(task, incoming, leader, trial)
    if task["difficulty"] != "hard" or task["id"] not in MECHANISMS:
        raise ValueError("This injury needs its actual dangerous joining task.")
    location = task.get("location")
    if not isinstance(location, dict) or location.get("group") != trial["destination"]:
        raise ValueError("The trial injury lost its actual location.")
    new = CONDITION not in incoming.injuries
    if new:
        incoming.get_injured(
            CONDITION, event_triggered=True, lethal=False, severity="severe"
        )
    clinical = incoming.injuries.get(CONDITION)
    if clinical is None or clinical.get("severity") not in ("minor", "major", "severe"):
        raise ValueError("The trial injury could not be recorded for its patient.")
    departure = task["attendance"]["source"]

    source = dict(
        schema=1,
        world=str(game.clan.name),
        tick=departure["tick"],
        attendance=task["attendance"]["id"],
        applicant=incoming.ID,
        helpers=[
            identifier
            for identifier in departure["participants"]
            if identifier != incoming.ID
        ],
        task=task["id"],
        location=deepcopy(location),
        condition=CONDITION,
        severity=clinical["severity"],
        new_condition=new,
        mechanism=MECHANISMS[task["id"]],
    )
    task["injury_event"] = dict(id="joining-injury|" + seal(source), source=source)


def recorded(task):
    row = task.get("injury_event")
    if row is None:
        return None
    source = row.get("source") if isinstance(row, dict) else None
    departure = task.get("attendance", {}).get("source", {})
    if (
        not isinstance(source, dict)
        or set(source)
        != {
            "schema",
            "world",
            "tick",
            "attendance",
            "applicant",
            "helpers",
            "task",
            "location",
            "condition",
            "severity",
            "new_condition",
            "mechanism",
        }
        or type(source["schema"]) is not int
        or source["schema"] != 1
        or not isinstance(source["world"], str)
        or not source["world"]
        or row.get("id") != "joining-injury|" + seal(source)
        or task.get("injured") is not True
        or source["tick"] != departure.get("tick")
        or source["attendance"] != task.get("attendance", {}).get("id")
        or source["applicant"] != departure.get("applicant")
        or source["helpers"]
        != [i for i in departure.get("participants", ()) if i != source["applicant"]]
        or not source["helpers"]
        or source["task"] != task.get("id")
        or source["mechanism"] != MECHANISMS.get(task.get("id"))
        or source["condition"] != CONDITION
        or source["severity"] not in ("minor", "major", "severe")
        or type(source["new_condition"]) is not bool
        or source["location"] != task.get("location")
    ):
        raise ValueError("The recorded trial injury lost its task or companions.")
    return source


def text(task, incoming, leader, trial):
    source = recorded(task)
    if source is None:
        return " A severe injury leaves them needing treatment after the challenge."
    pupil, crew, _ = context(task, incoming, leader, trial)
    if not source["new_condition"]:
        incident = (
            pupil
            + " feels pain from the bone injury they are already recovering from during the return. This is the existing injury, and its recovery remains in progress."
        )
    else:
        incident = {
            "fox": pupil
            + " lands badly while dodging a lunge from the reported fox. A bone in their foreleg breaks.",
            "flood": "On the return from checking the route, "
            + pupil
            + " slips while moving clear of the rising water. An awkward landing breaks a bone in their foreleg.",
            "defense": "As "
            + pupil
            + " leaves the rear position, a hurried landing goes wrong and a bone in their foreleg breaks.",
        }[source["task"]]
    return (
        " "
        + incident
        + " "
        + crew
        + " "
        + ("helps" if len(source["helpers"]) == 1 else "help")
        + " "
        + pupil
        + " back toward camp, slowing the return so the injured cat does not have to keep pace unaided. The injury needs care; completing the trial does not heal it."
    )
