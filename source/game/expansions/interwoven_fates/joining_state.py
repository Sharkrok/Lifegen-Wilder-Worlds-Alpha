from copy import deepcopy
from . import joining_trials as rules


def _trial(pair, moon):
    if not isinstance(pair, dict) or type(moon) is not int or moon < 0:
        raise ValueError("Invalid joining-trial context")
    trial = pair.get("trials")
    if not isinstance(trial, dict):
        raise ValueError("No saved joining-trial plan")
    for name in ("destination", "incoming_id", "leader_id"):
        if not isinstance(trial.get(name), str) or not trial[name]:
            raise ValueError("Saved joining-trial identities need review")
    if trial["incoming_id"] == trial["leader_id"]:
        raise ValueError("A joining cat cannot supervise their own trials")
    if type(trial.get("started")) is not int or not 0 <= trial["started"] <= moon:
        raise ValueError("Saved joining-trial start needs review")
    for name in (
        "complete",
        "approved",
        "rejected",
        "skipped_third",
        "three_pass_reward",
    ):
        if name in trial and type(trial[name]) is not bool:
            raise ValueError("Saved joining-trial flags need review")
    index = trial.get("next")
    if type(index) is not int or not 0 <= index <= 3:
        raise ValueError("Saved joining-trial progress needs review")
    tasks = trial.get("tasks")
    if not isinstance(tasks, list) or len(tasks) != 3:
        raise ValueError("Saved joining-trial tasks need review")
    seen = set()
    for position, task in enumerate(tasks):
        if (
            not isinstance(task, dict)
            or not isinstance(task.get("difficulty"), str)
            or task["difficulty"] not in rules.TASKS
            or not isinstance(task.get("id"), str)
            or task["id"] not in {row[0] for row in rules.TASKS[task["difficulty"]]}
            or task["id"] in seen
            or type(task.get("passed")) is not bool
        ):
            raise ValueError("Saved joining-trial task needs review")
        seen.add(task["id"])
        for flag in ("attempted", "skipped"):
            if flag in task and type(task[flag]) is not bool:
                raise ValueError("Saved trial task flags need review")
        attempted, skipped = task.get("attempted", False), task.get("skipped", False)
        if (
            attempted
            and skipped
            or task["passed"]
            and not attempted
            or position < index
            and not (attempted or skipped)
            or position >= index
            and (attempted or skipped or task["passed"])
            or skipped
            and (position != 2 or not trial.get("skipped_third"))
        ):
            raise ValueError("Saved trial task disagrees with progress")
    if trial.get("approved") and (index != 3 or sum(t["passed"] for t in tasks) < 2):
        raise ValueError("Saved trial approval disagrees with progress")
    for value in (trial.get("last_attempt"), pair.get("last_trial_attempt")):
        if value is not None and (type(value) is not int or not 0 <= value <= moon):
            raise ValueError("Saved trial attempt date needs review")
    return trial


def attempt(
    pair, beginning, moon, *, manual, auto_enabled, experience, rng, adjustment=0
):

    trial = _trial(pair, moon)
    reason = rules.admission(
        pair, beginning, moon, manual=manual, auto_enabled=auto_enabled
    )
    if reason != "ready":
        return dict(status=reason)
    result = rules.outcome(
        trial["tasks"][trial["next"]]["difficulty"],
        experience,
        rng,
        adjustment=adjustment,
    )
    updated, history = (
        deepcopy(pair),
        deepcopy(beginning) if beginning is not None else {},
    )
    trial = updated["trials"]
    index = trial["next"]
    if index == 2 and all(task["passed"] for task in trial["tasks"][:2]):
        trial["chose_third_trial"] = True
    trial["tasks"][index].update(result)
    trial["last_attempt"] = updated["last_trial_attempt"] = moon
    history["brook_trial_attempt_moon"] = moon
    trial["next"] += 1

    reward_due = (
        trial["next"] == 3
        and all(task["passed"] for task in trial["tasks"])
        and not trial.get("three_pass_reward")
    )
    return dict(
        status="attempted",
        pair=updated,
        beginning=history,
        outcome=result,
        task_index=index,
        judgment_due=trial["next"] == 3,
        bond_reward_due=reward_due,
    )


def judge(pair, moon, *, like, trust, rng, skip_third=False):

    trial = _trial(pair, moon)
    if pair.get("stage") == "ended":
        return dict(status="bond_ended")
    if type(skip_third) is not bool:
        raise ValueError("Invalid third-trial choice")
    if trial.get("complete") or trial.get("approved"):
        return dict(status="complete")
    if skip_third:
        if trial["next"] != 2 or not all(task["passed"] for task in trial["tasks"][:2]):
            return dict(status="third_trial_cannot_be_skipped")
    elif trial["next"] != 3:
        return dict(status="trials_pending")
    cooldowns = pair.get("transfer_cooldowns", {})
    if not isinstance(cooldowns, dict) or any(
        not isinstance(key, str) or type(value) is not int or value < 0
        for key, value in cooldowns.items()
    ):
        raise ValueError("Saved transfer cooldowns need review")
    verdict = rules.judgment(
        sum(task["passed"] for task in trial["tasks"]), like, trust, rng
    )
    updated = deepcopy(pair)
    trial = updated["trials"]
    if skip_third:
        trial["tasks"][2]["skipped"] = True
        trial["next"] = 3
        trial["skipped_third"] = True
    trial.update(verdict)
    if not verdict["approved"]:
        trial["complete"] = trial["rejected"] = True
        updated.setdefault("transfer_cooldowns", {})[
            trial["incoming_id"] + "|" + trial["destination"]
        ] = moon + 12
    return dict(
        status="judged",
        pair=updated,
        verdict=verdict,
        leader_respect_delta=-3 if skip_third else 0,
        final_consent_required=verdict["approved"],
    )
