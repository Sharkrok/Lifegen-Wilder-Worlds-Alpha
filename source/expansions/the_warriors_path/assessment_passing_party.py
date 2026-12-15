from copy import deepcopy

from wilder_worlds_core import social_news as news
from wilder_worlds_core.services import history_beginning
from . import assessment_route_traffic as traffic

CASE = "passing_party_hunt"
STATE = "passing_party"
TRANSIT = "assessment_transit"
BOOK = "ww_assessment_route_crossings"


def valid_crossing(value):
    return (
        isinstance(value, dict)
        and set(value)
        == {"schema", "source", "parent", "learner", "assessor", "names", "id"}
        and type(value["schema"]) is int
        and value["schema"] == 1
        and traffic.valid(value["source"])
        and all(
            isinstance(value[key], str) and value[key]
            for key in ("parent", "learner", "assessor", "id")
        )
        and value["learner"] != value["assessor"]
        and not {value["learner"], value["assessor"]}
        & set(value["source"]["participants"])
        and isinstance(value["names"], dict)
        and set(value["names"])
        == {value["learner"], value["assessor"], *value["source"]["participants"]}
        and all(isinstance(name, str) and name for name in value["names"].values())
        and value["id"]
        == news.seal({key: item for key, item in value.items() if key != "id"})
    )


def validate_transit(row):
    marker = row.get(TRANSIT)
    if marker is None:
        return
    if not valid_crossing(marker):
        raise ValueError("The herb outing lost its recorded route crossing.")
    source = marker["source"]
    if (
        row["kind"] != "med"
        or row["id"] != source["activity"]
        or any(
            row[key] != source[key]
            for key in (
                "tick",
                "group",
                "period",
                "revision",
                "leader",
                "participants",
                "focus",
            )
        )
        or (row.get("destination") or {}).get("id") != source["site"]
    ):
        raise ValueError(
            "These cats have already departed along their recorded herb route. Their group, time and destination cannot be reassigned."
        )


def check_transition(previous, updated):
    plans = {row["id"]: row for row in updated.get("plans", [])}
    for row in plans.values():
        validate_transit(row)
    for old in (previous or {}).get("plans", []):
        if TRANSIT not in old or old["status"] not in ("planned", "active"):
            continue
        replacement = plans.get(old["id"])
        if replacement is None or replacement.get(TRANSIT) != old[TRANSIT]:
            raise ValueError(
                "Finish the departed herb outing before replacing its route or weekly reservation."
            )


def underway(row):
    return TRANSIT in row and row["status"] in ("planned", "active")


def read_book(cat):
    value = (cat.history.beginning or {}).get(BOOK, dict(schema=1, crossings=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("crossings"), list)
        or any(
            not valid_crossing(row) or cat.ID not in row["names"]
            for row in value["crossings"]
        )
    ):
        raise ValueError("The saved route-crossing memories need review.")
    return value


def read_state(row):
    if row["case"] != CASE:
        return None
    source = traffic.source(row)
    state = row.get(STATE)
    if state is None:
        if row["log"]:
            raise ValueError(
                "The hunt lost the outcome of its passing-party opportunity."
            )
        return None
    if (
        not isinstance(state, dict)
        or set(state) != {"crossing", "unavailable", "changes"}
        or not isinstance(state["unavailable"], str)
        or not isinstance(state["changes"], dict)
        or state["crossing"] is not None
        and (
            not valid_crossing(state["crossing"])
            or state["crossing"]["source"] != source
            or state["crossing"]["parent"] != row["booking"]
            or state["crossing"]["learner"] != row["plan"]["actor"]
            or state["crossing"]["assessor"] != row["plan"]["assessor"]
        )
        or bool(state["unavailable"]) == (state["crossing"] is not None)
    ):
        raise ValueError("The saved passing-party encounter needs review.")
    return state


def matching(row, owner, game):
    from . import activities

    source = traffic.source(row)
    current = activities.current(game)
    if current is None:
        return None
    plan = next(
        (item for item in current["plans"] if item["id"] == source["activity"]), None
    )
    if (
        plan is None
        or plan["status"] != "planned"
        or plan["kind"] != "med"
        or plan.get("private")
        or TRANSIT in plan
        or any(
            plan[key] != source[key]
            for key in (
                "tick",
                "group",
                "period",
                "revision",
                "leader",
                "participants",
                "focus",
            )
        )
        or (plan.get("destination") or {}).get("id") != source["site"]
        or not activities.live(plan, owner, game)
        or not traffic.usable(plan, owner, game)
    ):
        return None
    return plan


def people(plan, current, owner):
    if plan.get("case") != CASE:
        return current
    return list(
        {
            cat.ID: cat
            for cat in [
                *current,
                *(
                    owner.all_cats[identifier]
                    for identifier in plan[traffic.KEY]["participants"]
                    if identifier in owner.all_cats
                ),
            ]
        }.values()
    )


def act(row, step, selected, game, owner):
    if row["case"] != CASE:
        return
    from . import activities

    source = traffic.source(row)
    if step["id"] == "stalk":
        if row.get(STATE) is not None:
            raise ValueError(
                "This passing-party opportunity has already been resolved."
            )
        party = matching(row, owner, game)
        if party is None:
            row[STATE] = dict(
                crossing=None,
                unavailable="The posted group is no longer using this route at this time.",
                changes={},
            )
            row["evidence"]["traffic_absent"] = 1
            row["log"][-1]["account"] += (
                " No herb group passed your stalk; you continued with the hunting opportunities in front of you."
            )
            return
        marker = dict(
            schema=1,
            source=deepcopy(source),
            parent=row["booking"],
            learner=row["plan"]["actor"],
            assessor=row["plan"]["assessor"],
            names={
                identifier: str(owner.all_cats[identifier].name)
                for identifier in [
                    row["plan"]["actor"],
                    row["plan"]["assessor"],
                    *source["participants"],
                ]
            },
        )
        marker["id"] = news.seal(marker)
        if not valid_crossing(marker):
            raise ValueError("The passing group lost its actual route or witnesses.")

        updated = deepcopy(activities.current(game))
        next(item for item in updated["plans"] if item["id"] == party["id"])[
            TRANSIT
        ] = deepcopy(marker)
        activities._write(game, updated)
        for identifier in marker["names"]:
            cat = owner.all_cats[identifier]
            value = deepcopy(read_book(cat))
            if any(old["id"] == marker["id"] for old in value["crossings"]):
                raise ValueError("This route crossing has already been recorded.")
            value["crossings"].append(deepcopy(marker))
            history_beginning(cat)[BOOK] = value
        row[STATE] = dict(crossing=marker, unavailable="", changes={})
        row["evidence"]["traffic_crossed"] = 1
        names = row["plan"]["traffic_party"]
        row["log"][-1]["account"] += (
            " "
            + names
            + " passed along the shared path on their herb outing. Their footsteps startled the bird before your pounce."
        )
    elif step["id"] == "disturbed" and selected["id"] == "blame":
        from wilder_worlds_core.leadership_journey import change

        state = read_state(row)
        if state is None or state["crossing"] is None:
            raise ValueError("No passing herb group witnessed that accusation.")
        learner, leader = (
            owner.all_cats[row["plan"]["actor"]],
            owner.all_cats[source["leader"]],
        )
        text = (
            str(learner.name)
            + " called after "
            + str(leader.name)
            + ", blaming the herb group for the disturbed bird."
        )
        state["changes"][leader.ID] = change(
            leader, learner, (("trust", -1), ("comfort", -1)), text
        )
        state["changes"][learner.ID] = change(learner, leader, (("like", -1),), text)
    elif step["id"] == "debrief" and selected["id"] == "excuse":
        if read_state(row)["crossing"] is None:
            row["evidence"]["false_report"] = 1


def finish(row, result):
    if row["case"] == CASE:
        state = read_state(row)
        if state is not None:
            result[STATE] = deepcopy(state)


def scenes(option, stage, catch):
    return {
        CASE: dict(
            title="Recover when another group passes",
            kind="final",
            requires=("bird", "vole", "scheduled_traffic"),
            minimum_checks=1,
            minimum_judgment=1,
            actions=True,
            briefing="{assessor} assigns your hunt at {site}. The herb outing for {traffic_party} is posted for the same path and time. Watch the approach, recover if prey is disturbed, and keep working through the agreed hunt.",
            goal="Make your own hunting attempts, respond to any witnessed interruption and give an accurate account.",
            verdict="Your attempts and account demonstrate useful hunting while allowing for other Clan work.",
            practice_advice="Practise settling after a lost opportunity and moving to fresh cover before trying again.",
            stages=[
                stage(
                    "stalk",
                    "A bird beside the shared path",
                    "A bird feeds beside the path. The posted herb group may use this way; you have not yet seen them pass.",
                    option(
                        "quiet",
                        "Begin a quiet approach while watching the path",
                        "You began a quiet approach while keeping the shared path in view.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "fixate",
                        "Focus on the bird and ignore the path",
                        "You focused on the bird without watching the shared path.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "bird",
                    "No passing group",
                    "No herb group passes your stalk. The bird remains within reach of a controlled attempt.",
                    option(
                        "steady",
                        "Settle your paws and time a pounce",
                        "You made a controlled bird attempt.",
                        check=catch("traffic_bird", "bird", "HUNTER", 0.53, "approach"),
                    ),
                    option(
                        "rush",
                        "Rush across the remaining gap",
                        "You hurried the bird attempt.",
                        check=catch("traffic_bird", "bird", "HUNTER", 0.32, "approach"),
                    ),
                    when={"evidence": "traffic_absent"},
                ),
                stage(
                    "disturbed",
                    "The herb group passes",
                    "The herb group, {traffic_party}, passes along the path and the bird flies beyond reach. The herb cats continue their outing as {assessor} asks how you will recover.",
                    option(
                        "reset",
                        "Settle yourself and search fresh cover",
                        "You settled after the passing group disturbed the bird and chose a fresh search.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "blame",
                        "Call after the herb patrol’s leader and blame the group",
                        "You called after {traffic_leader} and blamed the herb group for the lost bird.",
                        changes={"judgment": -1},
                    ),
                    when={"evidence": "traffic_crossed"},
                ),
                stage(
                    "vole",
                    "A fresh hunting opportunity",
                    "A vole moves through low cover away from the shared path. It offers a new attempt, separate from the first bird.",
                    option(
                        "steady",
                        "Approach quietly and make a balanced pounce",
                        "You made a balanced attempt at the vole.",
                        check=catch(
                            "traffic_vole_one", "vole", "HUNTER", 0.56, "approach"
                        ),
                    ),
                    option(
                        "rush",
                        "Hurry to make up for the earlier attempt",
                        "You hurried the new vole attempt.",
                        check=catch(
                            "traffic_vole_one", "vole", "HUNTER", 0.34, "approach"
                        ),
                    ),
                ),
                stage(
                    "last_search",
                    "Use the remaining time",
                    "There is still time to check another patch before returning to your assessor.",
                    option(
                        "continue",
                        "Search another quiet patch",
                        "You searched another patch and attempted a second vole catch.",
                        check=catch(
                            "traffic_vole_two", "vole", "HUNTER", 0.51, "approach"
                        ),
                    ),
                    option(
                        "return",
                        "Return with the attempts already made",
                        "You returned to discuss the actual attempts.",
                    ),
                ),
                stage(
                    "debrief",
                    "Separate the setback from your response",
                    "{assessor} asks what happened on the path and how you handled the rest of the hunt.",
                    option(
                        "honest",
                        "Describe only what happened and review your later decisions",
                        "You described the actual route encounter and took responsibility for your later attempts.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "excuse",
                        "Blame the posted herb group for the whole result",
                        "You blamed the posted herb outing for the whole result instead of reviewing your own choices.",
                        changes={"judgment": -2},
                    ),
                ),
            ],
        )
    }
