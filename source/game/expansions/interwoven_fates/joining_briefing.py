from copy import deepcopy

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.ground_conditions import snapshot
from wilder_worlds_core.services import rank
from . import joining_attendance as attendance, joining_narrative as narrative
from . import joining_opportunities as opportunities, joining_trials as rules


def native_location(game, leader, task):
    group = str(leader.status.group_ID)
    clan = groups(game.clan)[group]
    label = str(clan.name).removesuffix("Clan") + "Clan"
    place = (
        "camp"
        if task["id"] == "night_watch"
        else "herb-gathering ground"
        if task["id"] == "herbs"
        else "borders"
        if task["id"] in ("boundary", "fox", "tracking", "defense")
        else "territory"
    )
    return dict(
        schema=1,
        source="native",
        group=group,
        revision=None,
        name=label + " " + place,
        sites=[],
    )


def prepare(pair, incoming, partner, leader, owner, game):
    trial = pair["trials"]
    task = deepcopy(trial["tasks"][trial["next"]])
    if task["id"] in rules.OPPORTUNITIES:
        fact = opportunities.current(game, pair)
        if fact is None:
            return dict(status="waiting_for_opportunity")
        task["opportunity"] = fact
    medics = (
        narrative.medicine_team(
            owner.all_cats.values(), trial["destination"], game=game
        )
        if task["id"] == "herbs"
        else []
    )
    if task["id"] == "herbs" and not any(rank(cat) == "medicine cat" for cat in medics):
        return dict(status="medicine_request_unavailable")
    prepared = attendance.prepare(pair, incoming, partner, leader, owner, game, medics)
    if prepared is None:
        return dict(status="trial_team_unavailable")
    receipt, crew, medics = prepared
    if task["id"] == "herbs":
        from scripts.clan_resources.herb.herb_supply import HERBS

        if not narrative.prepare(task, trial, medics, game, HERBS):
            return dict(status="medicine_request_unavailable")
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "beyond-the-borders.joining-location"
    location = (
        runtime.get(capability)(leader, task)
        if capability in getattr(runtime, "capabilities", {})
        else native_location(game, leader, task)
    )
    if location is None:
        return dict(status="trial_location_unavailable")
    from . import joining_aptitude

    conditions = snapshot(game, trial["destination"], leader)
    aptitude = joining_aptitude.prepare(task, incoming, [*crew, *medics], conditions)
    plan = dict(
        schema=1,
        revision=pair["revision"],
        attendance=receipt,
        task=task,
        location=location,
        conditions=conditions,
        preparation=aptitude,
        success_chance=rules.success_chance(
            task["difficulty"], incoming.experience, adjustment=aptitude["adjustment"]
        ),
        experience=incoming.experience,
        judge_name=str(leader.name),
    )
    return dict(status="trial_prepared", plan=plan, crew=crew, medics=medics)


def lines(plan):
    source = plan["attendance"]["source"]
    task = plan["task"]
    people = source["names"]
    helpers = [
        people[identifier]
        for identifier in source["participants"]
        if identifier != source["applicant"]
    ]
    result = [
        task["title"],
        "",
        "Applicant: " + people[source["applicant"]],
        "Supervising leader: " + plan["judge_name"],
        "Time: " + source["period"].title(),
        "Destination: " + plan["location"]["name"],
        ("Accompanying cats: " + ", ".join(helpers))
        if helpers
        else "This is a solo hunt for the receiving Clan.",
        "",
        f"Estimated success: {round(plan['success_chance'] * 100)}%.",
        "The starting estimate uses the task’s difficulty and the applicant’s "
        + str(round(plan["experience"]))
        + " general experience.",
    ]
    if plan.get("preparation"):
        from .joining_aptitude import lines as preparation_lines

        result += ["", *preparation_lines(plan["preparation"])]
    conditions = plan["conditions"]
    weather = []
    if conditions["snow"]:
        weather.append("snow")
    elif conditions["frozen"]:
        weather.append("frozen ground")
    if conditions["wet"]:
        weather.append("wet ground")
    result += [
        "Current conditions: "
        + (", ".join(weather) if weather else "no recorded rain, snow or frozen ground")
        + "."
    ]
    if fact := task.get("opportunity"):
        result += ["", "Why this trial is available:", fact["text"]]
    if task["id"] == "herbs":
        result += [
            "",
            "Requested herbs: "
            + ", ".join(
                str(amount) + " bundles of " + herb.replace("_", " ")
                for herb, amount in task["requested_herbs"].items()
            )
            + ".",
        ]
    if task["difficulty"] == "hard":
        result += ["", "A serious injury is possible even if the trial succeeds."]
    return result + [
        "",
        "Reviewing this plan spends no time. Beginning the trial uses the listed time for the listed cats and counts as this moon’s attempt.",
    ]
