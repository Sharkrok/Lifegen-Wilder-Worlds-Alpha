from copy import deepcopy

from wilder_worlds_core import social_news as news
from . import activities, time_slots

KEY = "route_traffic_source"
CASE = "scheduled_route_hunt"
CASES = frozenset((CASE, "passing_party_hunt"))


def usable(row, owner, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if "beyond-the-borders.patrol-prepare" not in getattr(runtime, "capabilities", {}):
        return True
    destination = row.get("destination")
    if not isinstance(destination, dict) or not any(
        site["id"] == destination.get("id")
        for site in runtime.get("beyond-the-borders.patrol-sites")("med")
    ):
        return False
    try:
        runtime.get("beyond-the-borders.patrol-prepare")(
            runtime.get("beyond-the-borders.team-read")(),
            destination["id"],
            [owner.all_cats[identifier] for identifier in row["participants"]],
            "med",
            period=row["period"],
        )
    except ValueError:
        return False
    return True


def valid(value):
    return (
        isinstance(value, dict)
        and set(value)
        == {
            "schema",
            "world",
            "tick",
            "group",
            "period",
            "site",
            "activity",
            "revision",
            "leader",
            "participants",
            "names",
            "focus",
            "id",
        }
        and type(value["schema"]) is int
        and value["schema"] == 1
        and type(value["tick"]) is int
        and value["tick"] >= 0
        and type(value["revision"]) is int
        and value["revision"] >= 0
        and all(
            isinstance(value[key], str) and value[key]
            for key in (
                "world",
                "group",
                "period",
                "site",
                "activity",
                "leader",
                "focus",
                "id",
            )
        )
        and value["period"] in time_slots.PERIODS
        and isinstance(value["participants"], list)
        and value["participants"]
        and all(
            isinstance(identifier, str) and identifier
            for identifier in value["participants"]
        )
        and len(value["participants"]) == len(set(value["participants"]))
        and value["leader"] in value["participants"]
        and isinstance(value["names"], dict)
        and set(value["names"]) == set(value["participants"])
        and all(isinstance(name, str) and name for name in value["names"].values())
        and value["id"]
        == news.seal({key: item for key, item in value.items() if key != "id"})
    )


def find(plan, owner, game):
    value = activities.current(game)
    if value is None:
        return None
    for row in sorted(value["plans"], key=lambda item: item["id"]):
        destination = row.get("destination")
        if (
            row["status"] != "planned"
            or row["kind"] != "med"
            or row.get("private")
            or "assessment_transit" in row
            or row["tick"] != plan["tick"]
            or row["group"] != plan["group"]
            or row["period"] != plan["period"]
            or not isinstance(destination, dict)
            or destination.get("id") != plan["location"]["id"]
            or set(row["participants"]) & set(plan["participants"])
            or not activities.live(row, owner, game)
            or not usable(row, owner, game)
        ):
            continue
        source = dict(
            schema=1,
            world=str(game.clan.name),
            tick=row["tick"],
            group=row["group"],
            period=row["period"],
            site=plan["location"]["id"],
            activity=row["id"],
            revision=row["revision"],
            leader=row["leader"],
            participants=list(row["participants"]),
            names={
                identifier: str(owner.all_cats[identifier].name)
                for identifier in row["participants"]
            },
            focus=row["focus"],
        )
        source["id"] = news.seal(source)
        if not valid(source):
            raise ValueError(
                "The posted herb outing lost its actual route or participants."
            )
        return source
    return None


def attach(plan, owner, game):
    value = find(plan, owner, game) if plan["assessment_kind"] == "final" else None
    plan["scheduled_traffic"] = value is not None
    if value is not None:
        plan[KEY] = value
        names = [value["names"][identifier] for identifier in value["participants"]]
        plan["traffic_party"] = (
            names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        )
        plan["traffic_leader"] = value["names"][value["leader"]]


def source(row):
    if row["case"] not in CASES:
        return None
    plan = row["plan"]
    value = plan.get(KEY)
    if (
        not valid(value)
        or any(value[key] != plan[key] for key in ("tick", "group", "period"))
        or value["site"] != plan["location"]["id"]
        or set(value["participants"]) & set(plan["participants"])
    ):
        raise ValueError(
            "The assessment lost the posted route information used in its briefing."
        )
    return value


def finish(row, result):
    value = source(row)
    if value is not None:
        result[KEY] = deepcopy(value)
        result["route_preparation"] = [
            deepcopy(step) for step in row["log"] if step["stage"] == "posted_route"
        ]
        names = [value["names"][identifier] for identifier in value["participants"]]
        party = (
            names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
        )
        return (
            "At departure, "
            + party
            + " had an herb-gathering trip scheduled for the same route."
        )
    return ""


def references(row):
    value = source(row)
    return list(value["participants"]) if value is not None else []


def scenes(option, stage, catch):
    return {
        CASE: dict(
            title="Plan around a shared route",
            kind="final",
            requires=("bird", "vole", "scheduled_traffic"),
            minimum_checks=1,
            minimum_judgment=1,
            briefing="{assessor} sets your hunt at {site}. An herb-gathering outing for {traffic_party} is posted for this location during the same activity period. Allow room for other Clan work while choosing a useful hunting approach.",
            goal="Use the real route plan, choose an approach with room for other Clan work, attempt a catch and explain the evidence.",
            verdict="You planned around other Clan work and demonstrated a useful catch.",
            practice_advice="Practise finding an alternative patch and distinguishing a planned outing from a movement you actually witnessed.",
            stages=[
                stage(
                    "posted_route",
                    "Other work on the same route",
                    "The posted herb outing includes {traffic_party}. You have not yet seen them pass. A feeding bird is near the path, while low cover farther away offers another approach.",
                    option(
                        "room",
                        "Choose cover away from the group’s posted path",
                        "You left room for the posted herb outing and chose another approach.",
                        changes={"approach": 2, "judgment": 1},
                    ),
                    option(
                        "watch",
                        "Keep the path in view while settling behind cover",
                        "You watched the shared path instead of assuming the posted party had already passed.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "ignore",
                        "Ignore the posted route and hurry toward the bird",
                        "You hurried toward the bird without accounting for the posted route.",
                        changes={"approach": -1, "judgment": -1},
                    ),
                ),
                stage(
                    "bird",
                    "Your own approach",
                    "The bird moves between low patches of cover. Watch its escape route and settle into the approach you chose.",
                    option(
                        "settle",
                        "Settle your paws and wait for a clear pounce",
                        "You settled your weight before the bird attempt.",
                        check=catch("route_bird", "bird", "HUNTER", 0.54, "approach"),
                    ),
                    option(
                        "rush",
                        "Try to close the gap before settling",
                        "You hurried the bird attempt.",
                        check=catch("route_bird", "bird", "HUNTER", 0.32, "approach"),
                    ),
                ),
                stage(
                    "reset",
                    "Keep the hunt useful",
                    "Whatever happened on the first attempt, there is time to search a separate patch of low cover. Your earlier result remains recorded.",
                    option(
                        "search",
                        "Search the fresh patch for a vole",
                        "You searched a separate patch and made a controlled vole attempt.",
                        check=catch("route_vole", "vole", "HUNTER", 0.52, "approach"),
                    ),
                    option(
                        "finish",
                        "Return with the attempts already made",
                        "You returned to discuss the attempts already made.",
                    ),
                ),
                stage(
                    "account",
                    "Plans and observations",
                    "{assessor} asks what the posted outing told you, what you actually observed and how you approached the hunt.",
                    option(
                        "accurate",
                        "Distinguish the posted plan from what you actually saw",
                        "You distinguished the posted herb outing from witnessed movement and described your actual attempts.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "invent",
                        "Claim the other group spoiled the hunt without seeing it happen",
                        "You blamed the posted herb group without witnessing them spoil a stalk.",
                        changes={"judgment": -3, "false_report": 1},
                    ),
                ),
            ],
        )
    }
