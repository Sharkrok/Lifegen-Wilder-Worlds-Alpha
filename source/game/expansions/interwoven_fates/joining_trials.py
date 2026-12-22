from types import MappingProxyType
from math import isfinite

TASKS = MappingProxyType(
    {
        "easy": (
            ("prey", "Bring fresh prey to the receiving Clan"),
            ("herbs", "Gather herbs requested by the medicine den"),
            ("boundary", "Learn and mark the new Clan boundaries"),
        ),
        "medium": (
            ("patrol", "Guide a patrol safely across difficult ground"),
            ("night_watch", "Keep a night watch through a storm"),
            ("tracking", "Track an intruder without provoking a fight"),
        ),
        "hard": (
            ("fox", "Drive a fox away from the Clan borders"),
            ("flood", "Secure an escape route through rising floodwater"),
            ("defense", "Hold a dangerous approach while a patrol retreats"),
        ),
    }
)
OPPORTUNITIES = frozenset(("fox", "flood", "defense", "night_watch", "tracking"))


def _number(value, lower, upper, label):
    if (
        type(value) not in (int, float)
        or not isfinite(value)
        or not lower <= value <= upper
    ):
        raise ValueError("Invalid joining-trial " + label)
    return value


def _draw(rng):
    value = rng.random()
    _number(value, 0, 1, "random draw")
    if value == 1:
        raise ValueError("Joining-trial random draws must be below one")
    return value


def success_chance(difficulty, experience, *, adjustment=0):
    if not isinstance(difficulty, str) or difficulty not in TASKS:
        raise ValueError("Unsupported joining-trial difficulty")
    _number(experience, 0, float("inf"), "experience")
    _number(adjustment, -0.25, 0.25, "preparation adjustment")
    return max(
        0.10,
        min(
            0.97,
            {"easy": 0.90, "medium": 0.72, "hard": 0.55}[difficulty]
            + min(0.12, experience / 2000)
            + adjustment,
        ),
    )


def outcome(difficulty, experience, rng, *, adjustment=0):

    chance = success_chance(difficulty, experience, adjustment=adjustment)
    roll = _draw(rng)
    passed = roll < chance
    injured = difficulty == "hard" and _draw(rng) < (0.08 if passed else 0.20)
    grade = (
        "exceptional"
        if passed and roll / chance <= 0.20
        else "barely"
        if passed and roll / chance >= 0.85
        else "steady"
        if passed
        else "narrow_failure"
        if chance - roll > -0.08
        else "failure"
    )
    return dict(
        passed=passed,
        attempted=True,
        performance_roll=roll,
        success_chance=chance,
        injured=injured,
        performance=grade,
    )


def judgment(passes, like, trust, rng):

    if type(passes) is not int or not 0 <= passes <= 3:
        raise ValueError("Invalid joining-trial success count")
    _number(like, -100, 100, "leader like")
    _number(trust, -100, 100, "leader trust")
    chance = max(0.10, min(0.90, 0.55 + (like + trust) / 400))
    approved = passes == 3 or (passes == 2 and _draw(rng) < chance)
    return dict(
        approved=approved,
        passes=passes,
        judgement_chance=1.0 if passes == 3 else chance if passes == 2 else 0.0,
    )


def plan(destination, incoming_id, leader_id, moon, like, trust, rng):
    if type(moon) is not int or moon < 0:
        raise ValueError("Invalid joining-trial moon")
    if any(
        not isinstance(value, str) or not value
        for value in (destination, incoming_id, leader_id)
    ):
        raise ValueError("Joining trials need actual participant and Clan identities")
    if incoming_id == leader_id:
        raise ValueError("A joining cat cannot assign their own trials")
    if any(
        type(value) not in (int, float) or not -100 <= value <= 100
        for value in (like, trust)
    ):
        raise ValueError("Joining trials need supported directed leader opinions")
    hated, liked = like <= -35 or trust <= -35, like >= 40 and trust >= 25
    difficulties = (
        ["hard"] * 3
        if hated
        else ["easy", "easy", "medium"]
        if liked
        else ["easy", "medium", "hard"]
    )
    if not hated and not liked and rng.random() < 0.15:
        difficulties[rng.randrange(3)] = rng.choice(("easy", "medium", "hard"))
    tasks = []
    for difficulty in difficulties:
        available = [
            task
            for task in TASKS[difficulty]
            if task[0] not in {row["id"] for row in tasks}
        ] or TASKS[difficulty]
        identifier, title = rng.choice(available)
        tasks.append(
            dict(id=identifier, title=title, difficulty=difficulty, passed=False)
        )
    return dict(
        destination=destination,
        incoming_id=incoming_id,
        leader_id=leader_id,
        tasks=tasks,
        next=0,
        started=moon,
        last_attempt=None,
        initial_opinion=dict(like=like, trust=trust),
        complete=False,
    )


def admission(pair, beginning, moon, *, manual, auto_enabled, opportunity_current=None):

    if (
        type(moon) is not int
        or moon < 0
        or type(manual) is not bool
        or type(auto_enabled) is not bool
    ):
        raise ValueError("Invalid joining-trial admission context")
    if (
        not isinstance(pair, dict)
        or beginning is not None
        and not isinstance(beginning, dict)
    ):
        raise ValueError("Saved joining-trial history needs review")
    if pair.get("stage") == "ended":
        return "bond_ended"
    trial = pair.get("trials")
    if trial is None:
        return "no_trial"
    if (
        not isinstance(trial, dict)
        or not isinstance(trial.get("tasks"), list)
        or len(trial["tasks"]) != 3
    ):
        raise ValueError("Unsupported saved joining-trial plan")
    index = trial.get("next")
    if type(index) is not int or not 0 <= index <= 3:
        raise ValueError("Unsupported joining-trial progress")
    if trial.get("complete") or trial.get("approved") or index == 3:
        return "complete"
    task = trial["tasks"][index]
    if (
        not isinstance(task, dict)
        or not isinstance(task.get("difficulty"), str)
        or task["difficulty"] not in TASKS
        or task.get("id") not in {row[0] for row in TASKS[task["difficulty"]]}
    ):
        raise ValueError("Unsupported joining-trial task")
    if opportunity_current is not None and type(opportunity_current) is not bool:
        raise ValueError("Invalid current trial circumstance")
    if task["id"] in OPPORTUNITIES and opportunity_current is False:
        return "waiting_for_opportunity"
    available = task.get("available_moon")
    if available is None and task["id"] not in OPPORTUNITIES:
        available = trial.get("started", moon)
    if available is None:
        return "waiting_for_opportunity"
    if type(available) is not int or available < 0 or available > moon:
        raise ValueError("Joining-trial opportunity date needs review")
    attempts = (
        (beginning or {}).get("brook_trial_attempt_moon"),
        trial.get("last_attempt"),
        pair.get("last_trial_attempt"),
    )
    if any(
        value is not None and (type(value) is not int or not 0 <= value <= moon)
        for value in attempts
    ):
        raise ValueError("Joining-trial attempt dates need review")
    if moon in attempts:
        return "already_attempted_this_moon"
    if not manual and not auto_enabled:
        return "automatic_trials_disabled"
    if not manual and moon <= available:
        return "automatic_trial_waits_until_next_moon"
    return "ready"
