from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json, random, sys

from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.services import history_beginning
from .assessments import ASSESSMENT_HISTORY, readiness_reason
from .assessment_scenes import SCENES, VERSION, eligible, verdict, stage_available

SESSION = "choice_session"


class AssessmentError(ValueError):
    pass


def fingerprint(plan):
    return sha256(
        json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def session(cat):
    value = (cat.history.beginning or {}).get(ASSESSMENT_HISTORY, {})
    if not isinstance(value, dict):
        raise AssessmentError("The saved assessment needs review.")
    row = value.get(SESSION)
    if row is None:
        return None
    if (
        not isinstance(row, dict)
        or type(row.get("version")) is not int
        or row["version"] != VERSION
        or row.get("case") not in SCENES
        or row.get("actor") != cat.ID
        or row.get("status") not in ("active", "completed", "withdrawn")
        or type(row.get("revision")) is not int
        or row["revision"] < 0
        or type(row.get("stage")) is not int
        or not 0 <= row["stage"] <= len(SCENES[row["case"]]["stages"])
        or not isinstance(row.get("plan"), dict)
        or not isinstance(row.get("log"), list)
        or not isinstance(row.get("evidence"), dict)
        or not isinstance(row.get("checks"), dict)
    ):
        raise AssessmentError(
            "The saved assessment choices need review. The original record has been preserved."
        )
    from .assessment_acquaintance import read_state

    read_state(row)
    from .assessment_route_traffic import source as traffic_source

    traffic_source(row)
    from .assessment_passing_party import read_state as passing_state

    passing_state(row)
    return row


@contextmanager
def transaction(owner, game, people, rng):
    graph = Graph()
    graph.object(game)
    graph.object(game.clan)
    for field in ("_ww_journal", "freshkill_pile", "herb_supply"):
        graph.object(getattr(game.clan, field, None))
    for cat in people:
        graph.object(cat)
        graph.object(cat.history)
        graph.object(getattr(cat, "personality", None))
        graph.object(cat.skills)
        for skill in (cat.skills.primary, cat.skills.secondary):
            graph.object(skill)
        for relation in getattr(cat, "relationships", {}).values():
            graph.object(relation)
    state, native = rng.getstate(), random.getstate()
    identity = (
        game.clan,
        game.clan.your_cat,
        game.clan.age,
        deepcopy(getattr(game.clan, "_ww_weekly_clock", None)),
    )
    switches = sys.modules.get("scripts.game_structure.game.switches")
    saved = (
        switches.switch_get_value(switches.Switch.saved_clan)
        if switches is not None
        else None
    )
    try:
        yield
        if identity != (
            game.clan,
            game.clan.your_cat,
            game.clan.age,
            getattr(game.clan, "_ww_weekly_clock", None),
        ):
            raise AssessmentError(
                "The active character or week changed during the assessment."
            )
        if switches is not None:
            switches.switch_set_value(switches.Switch.saved_clan, False)
    except BaseException:
        graph.restore()
        rng.setstate(state)
        random.setstate(native)
        if switches is not None:
            switches.switch_set_value(switches.Switch.saved_clan, saved)
        raise


def check_player(cat, game):
    if game.clan.your_cat is not cat:
        raise AssessmentError(
            "These decisions belong to the apprentice taking the assessment."
        )


def begin(cat, game, owner, plan, expected, *, rng, readiness, reserve, admission=None):
    check_player(cat, game)
    old = session(cat)
    if old is not None and old["status"] == "active":
        return deepcopy(old)
    if (
        old is not None
        and old["plan"].get("cohort_check")
        and not old.get("cohort_finished")
        and (
            plan.get("cohort") != old["plan"].get("cohort")
            or plan.get("cohort_reviews") != old.get("cohort_reviews", [])
        )
    ):
        raise AssessmentError(
            "Finish or end the reserved group check before beginning another assessment."
        )
    reason = (admission or readiness_reason)(cat, game, owner, readiness)
    if reason:
        raise AssessmentError(reason)
    if fingerprint(plan) != expected:
        raise AssessmentError(
            "The assigned party, place or time changed. Review the new briefing before beginning."
        )
    if plan.get("case") not in eligible(plan):
        raise AssessmentError(
            "This task does not fit the available territory or helpers."
        )
    ids = plan.get("participants", [])
    if (
        not isinstance(ids, list)
        or cat.ID not in ids
        or len(ids) != len(set(ids))
        or any(identifier not in owner.all_cats for identifier in ids)
    ):
        raise AssessmentError("The assessment party is no longer available.")
    people = [owner.all_cats[identifier] for identifier in ids]
    from .assessment_acquaintance import transaction_people

    people = transaction_people(plan, people, owner)
    from .assessment_passing_party import people as passing_people

    people = passing_people(plan, people, owner)
    with transaction(owner, game, people, rng):
        booking = reserve(plan)
        row = dict(
            version=VERSION,
            case=plan["case"],
            actor=cat.ID,
            status="active",
            revision=0,
            stage=0,
            plan=deepcopy(plan),
            booking=booking,
            evidence={},
            checks={},
            log=[],
        )
        if plan.get("cohort_check"):
            row["cohort_reviews"] = deepcopy(plan.get("cohort_reviews", []))
        history_beginning(cat).setdefault(
            ASSESSMENT_HISTORY, dict(attempts=[], passed=False)
        )[SESSION] = row
        return deepcopy(row)


def active(cat, game, owner, revision, live):
    check_player(cat, game)
    row = session(cat)
    if row is None or row["status"] != "active":
        raise AssessmentError("This assessment is no longer in progress.")
    if row["revision"] != revision:
        raise AssessmentError(
            "That choice belongs to an earlier stage. Read the current stage."
        )
    reason = live(row)
    if reason:
        raise AssessmentError(reason)
    from .assessment_acquaintance import transaction_people

    people = transaction_people(
        row["plan"],
        [owner.all_cats[identifier] for identifier in row["plan"]["participants"]],
        owner,
    )
    from .assessment_passing_party import people as passing_people

    return row, passing_people(row["plan"], people, owner)


def attempt(row, test, names, rng):

    plan = row["plan"]
    tier = plan.get("tiers", {}).get(test["skill"], 0)
    attribute = "courage" if test["skill"] == "FIGHTER" else "intelligence"
    ability = max(-10, min(10, plan.get("abilities", {}).get(attribute, 0)))
    chance = max(
        0.1,
        min(
            0.95,
            test["base"]
            + 0.055 * tier
            + 0.004 * ability
            + sum(0.045 * row["evidence"].get(key, 0) for key in test["bonuses"])
            - 0.06 * bool(plan.get("cold")),
        ),
    )
    roll = rng.random()
    result = dict(
        success=roll < chance,
        chance=chance,
        roll=roll,
        prey=test["prey"],
        food=test.get("food", True),
        quantity=test.get("quantity", 1),
        text=(test["success_text"] if roll < chance else test["failure_text"]).format(
            **names
        ),
    )
    if "observer" in test:
        observer = (
            plan.get("helper_id") if test["observer"] == "helper" else plan["assessor"]
        )
        if observer not in plan["participants"]:
            raise AssessmentError(
                "The recorded observer is no longer part of this assessment."
            )
        result["witnesses"] = [plan["actor"], observer]
        carrier = row.get("prey_transport", {})
        if test["observer"] == "helper" and (
            carrier.get("status") != "outbound"
            or carrier.get("carrier") != plan["assessor"]
        ):
            result["witnesses"].append(plan["assessor"])
    return result


def choose(cat, game, owner, revision, choice, *, rng, live, complete, act=None):
    row, people = active(cat, game, owner, revision, live)
    scene = SCENES[row["case"]]
    if scene.get("actions") and act is None:
        raise AssessmentError(
            "This assessment’s prey handoff is unavailable. Return to the current briefing."
        )
    if row["stage"] == len(scene["stages"]):
        if choice != "verdict":
            raise AssessmentError(
                "Hear the verdict before leaving the final assessment."
            )
        with transaction(owner, game, people, rng):
            passed, outcome = verdict(scene, row["evidence"], row["checks"])
            result = complete(row, passed, outcome)
            state = history_beginning(cat)[ASSESSMENT_HISTORY]
            if scene["kind"] == "progress":
                state.setdefault("progress_checks", []).append(result)
            else:
                state.setdefault("attempts", []).append(result)
                state["passed"] = passed
                if passed:
                    state["passed_moon"] = int(game.clan.age)
                else:
                    state["retry_week_tick"] = result["retry_week_tick"]
                    state["retry_moon"] = (result["retry_week_tick"] + 3) // 4
            row = state[SESSION]
            row.update(
                status="completed",
                revision=row["revision"] + 1,
                result=deepcopy(result),
            )
            return deepcopy(row)
    step = scene["stages"][row["stage"]]
    selected = next((item for item in step["choices"] if item["id"] == choice), None)
    if selected is None:
        raise AssessmentError("Choose one of the current assessment responses.")
    with transaction(owner, game, people, rng):
        names = {
            key: str(owner.all_cats[identifier].name)
            for key, identifier in (
                ("candidate", row["plan"]["actor"]),
                ("assessor", row["plan"]["assessor"]),
                ("helper", row["plan"].get("helper_id")),
            )
            if identifier in owner.all_cats
        }
        for key, amount in selected["changes"].items():
            row["evidence"][key] = row["evidence"].get(key, 0) + amount
        if row["case"] == "progress_acquaintance":
            from .assessment_acquaintance import source

            names["visitor"] = source(row)["visitor_name"]
        if row["case"] == "passing_party_hunt":
            names["traffic_leader"] = row["plan"]["traffic_leader"]
        test = selected.get("check")
        result = None
        if test:
            result = attempt(row, test, names, rng)
            row["checks"][test["id"]] = result
        row["log"].append(
            dict(
                stage=step["id"],
                choice=choice,
                account=selected["account"].format(**names),
                check=deepcopy(result),
            )
        )
        if act is not None:
            act(row, step, selected)
        row["stage"] = (
            len(scene["stages"]) if selected.get("ends") else row["stage"] + 1
        )
        while row["stage"] < len(scene["stages"]) and not stage_available(
            scene["stages"][row["stage"]], row["checks"], row["evidence"]
        ):
            row["stage"] += 1
        row["revision"] += 1
        return deepcopy(row)


def withdraw(cat, game, owner, revision, *, rng, complete):
    check_player(cat, game)
    row = session(cat)
    if row is None or row["status"] != "active" or row["revision"] != revision:
        raise AssessmentError("This assessment has already changed or ended.")
    people = [
        owner.all_cats[i] for i in row["plan"]["participants"] if i in owner.all_cats
    ]
    from .assessment_acquaintance import transaction_people

    people = transaction_people(row["plan"], people, owner)
    from .assessment_passing_party import people as passing_people

    people = passing_people(row["plan"], people, owner)
    with transaction(owner, game, people, rng):
        scene = SCENES[row["case"]]
        stopped = row["evidence"].get("safety", 0) < scene.get("minimum_safety", -100)
        recovery_review = row["evidence"].get("recovery_review", 0) > 0
        result = complete(
            row,
            False,
            "recovery_review"
            if recovery_review
            else "safety"
            if stopped
            else "withdrawn",
        )
        state = history_beginning(cat)[ASSESSMENT_HISTORY]
        if SCENES[row["case"]]["kind"] == "progress":
            state.setdefault("progress_checks", []).append(result)
        else:
            state.setdefault("attempts", []).append(result)
            state["retry_week_tick"] = result["retry_week_tick"]
            state["retry_moon"] = (result["retry_week_tick"] + 3) // 4
        row = state[SESSION]
        row.update(
            status="completed" if stopped or recovery_review else "withdrawn",
            revision=row["revision"] + 1,
            result=deepcopy(result),
        )
        return deepcopy(row)
