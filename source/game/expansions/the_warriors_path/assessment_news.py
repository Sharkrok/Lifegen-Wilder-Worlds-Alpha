from copy import deepcopy

from wilder_worlds_core import social_news as news
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import history_beginning

KEY = "ww_assessment_accounts"


def exercise_attempts(row):

    plan = row["plan"]
    return [
        dict(
            id=key,
            prey=value["prey"],
            success=value["success"],
            food=value.get("food", True),
            witnesses=list(
                dict.fromkeys(value.get("witnesses", [plan["actor"], plan["assessor"]]))
            ),
        )
        for key, value in row["checks"].items()
        if value.get("prey") is not None
    ]


def valid_attempts(attempts, people, learner):
    if not isinstance(attempts, list):
        return False
    identifiers = []
    for attempt in attempts:
        if not isinstance(attempt, dict) or set(attempt) != {
            "id",
            "prey",
            "success",
            "food",
            "witnesses",
        }:
            return False
        witnesses = attempt["witnesses"]
        if (
            not isinstance(attempt["id"], str)
            or not attempt["id"]
            or not isinstance(attempt["prey"], str)
            or not attempt["prey"]
            or type(attempt["success"]) is not bool
            or type(attempt["food"]) is not bool
            or not isinstance(witnesses, list)
            or not witnesses
            or any(not isinstance(i, str) or not i for i in witnesses)
            or len(witnesses) != len(set(witnesses))
            or learner not in witnesses
            or not set(witnesses) <= set(people)
        ):
            return False
        identifiers.append(attempt["id"])
    return len(identifiers) == len(set(identifiers))


def exercise_account(account, speaker):
    """Only describe the part of the exercise this cat actually saw."""
    from itertools import groupby

    learner = "I" if speaker == account["learner"] else account["names"][account["learner"]]
    words = []
    for prey, attempts in groupby(account.get("exercise_attempts", ()), key=lambda a: a["prey"]):
        group = list(attempts)
        seen = [a for a in group if speaker in a["witnesses"]]
        if not seen:
            continue
        article = "an" if prey[0].lower() in "aeiou" else "a"
        if len(seen) == len(group) == 2 and all(a["food"] for a in seen) and not any(
            a.get("id") == "last_mice" for a in seen
        ):
            results = tuple(a["success"] for a in seen)
            words.append({
                (True, True): f"{learner} caught {article} {prey} both times.",
                (False, True): f"The first {prey} got away, but {learner} caught the next one.",
                (True, False): f"{learner} caught the first {prey}, but the next one got away.",
                (False, False): f"The {prey} got away both times.",
            }[results])
            continue
        for attempt in seen:
            if not attempt["food"]:
                words.append(
                    f"{learner} caught the bird and let it go after the demonstration."
                    if attempt["success"] and attempt.get("id") == "bird" and prey == "bird"
                    else f"{learner} caught {article} {prey} for a demonstration."
                    if attempt["success"] else f"The {prey} got away during practice."
                )
            elif attempt.get("id") == "last_mice" and prey == "mouse":
                words.append(
                    f"{learner} caught two mice in one go!" if attempt["success"]
                    else "Both mice slipped away."
                )
            elif attempt.get("id") == "shared_rabbit" and attempt["success"]:
                words.append(f"{learner} had help catching the rabbit.")
            else:
                words.append(
                    f"{learner} caught the {prey}." if attempt["success"]
                    else f"The {prey} got away."
                )
    return " " + " ".join(words) if words else ""


def public_result(account):
    """Keep the lesson and the reason for a setback out of camp gossip."""
    outcome = account["outcome"]
    if outcome in ("withdrawn", "recovery_review", "deferred"):
        return outcome
    if account["training_check"]:
        return "practice"
    return "passed" if account["passed"] else "try_again"


def public_account(account, speaker=None):
    learner = account["names"][account["learner"]]
    assessor = account["names"][account["assessor"]]
    own = speaker == account["learner"]
    subject = "I" if own else learner
    judging = speaker == account["assessor"]
    kind = public_result(account)
    if kind == "withdrawn":
        activity = "practice" if account["training_check"] else "the final assessment"
        return f"{subject} stopped {activity} early."
    if kind == "recovery_review":
        if own:
            return "I asked to stop. I thought I was well enough for my assessment, but I need more time."
        return f"{learner} had to put off the final assessment to recover."
    if kind == "practice":
        if judging:
            return f"I took {learner} out for hunting practice."
        return f"{subject} went hunting with {assessor} for practice."
    if kind == "passed":
        if own:
            return "I did it! I passed my final assessment!"
        if judging:
            return f"{learner} passed the final assessment! I’ve put their name forward."
        return f"{learner} passed the final assessment!"
    if kind == "deferred":
        return f"{subject} will have another chance to hunt when the weather improves."
    if own:
        return "I didn’t pass. I’ll have to try again."
    return f"{learner} needs a little more practice before the next assessment."


def source_account(account, speaker):
    own = speaker == account["learner"]
    assessor = account["names"][account["assessor"]]
    observations = account.get("observation_sources", {})
    detail = exercise_account(account, speaker)
    if own:
        words = f"{assessor} came out with me."
        if account["training_check"]:
            return detail.strip() or "I’ll tell you more once I’ve had a rest."
    elif speaker == account["assessor"]:
        words = "I was checking on the hunt." if account["training_check"] else "I gave the assessment."
        others = dict.fromkeys(
            identifier for witnesses in observations.values() if speaker not in witnesses
            for identifier in witnesses if identifier != account["learner"]
        )
        if others:
            from wilder_worlds_core.litter_news import joined_names

            names = joined_names([account["names"][i] for i in others])
            words += f" {names} filled me in on the part I missed."
    elif detail or any(speaker in ids for ids in observations.values()):
        words = f"I watched that part and told {assessor} how it went."
    else:
        words = "I was out with them, but I only heard how it went."
    return words + detail


def read(cat):
    beginning = news.history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
    ):
        return None
    return value


def valid(row):
    if (
        not isinstance(row, dict)
        or not isinstance(row.get("origin"), dict)
        or not isinstance(row.get("account"), dict)
    ):
        return False
    origin, account = row["origin"], row["account"]
    if (
        set(origin) != {"kind", "world", "group", "tick", "record", "source_contract"}
        or origin.get("kind") != "assessment"
        or any(
            not isinstance(origin.get(key), str) or not origin[key]
            for key in ("world", "group", "record", "source_contract")
        )
        or type(origin.get("tick")) is not int
        or origin["tick"] < 0
        or row.get("id") != news.seal(origin)
        or origin["source_contract"] != news.seal(account)
    ):
        return False
    people = account.get("participants")
    if not isinstance(people, list) or any(
        not isinstance(i, str) or not i for i in people
    ):
        return False
    if "exercise_attempts" in account and not valid_attempts(
        account["exercise_attempts"], people, account.get("learner")
    ):
        return False
    observations = account.get("observation_sources", {})
    if not isinstance(observations, dict) or any(
        not isinstance(key, str)
        or not key
        or not isinstance(value, list)
        or not value
        or any(not isinstance(i, str) for i in value)
        or len(value) != len(set(value))
        or not set(value) <= set(people or ())
        for key, value in observations.items()
    ):
        return False
    if any(
        attempt["witnesses"]
        != list(
            dict.fromkeys(
                observations.get(
                    attempt["id"], [account.get("learner"), account.get("assessor")]
                )
            )
        )
        for attempt in account.get("exercise_attempts", [])
    ):
        return False
    return (
        account.get("world") == origin["world"]
        and account.get("group") == origin["group"]
        and account.get("tick") == origin["tick"]
        and type(account.get("tick")) is int
        and isinstance(people, list)
        and all(isinstance(i, str) and i for i in people)
        and len(people) == len(set(people))
        and account.get("learner") in people
        and account.get("assessor") in people
        and account["learner"] != account["assessor"]
        and isinstance(account.get("names"), dict)
        and set(account["names"]) == set(people)
        and all(isinstance(name, str) and name for name in account["names"].values())
        and type(account.get("passed")) is bool
        and type(account.get("training_check")) is bool
        and all(
            isinstance(account.get(key), str) and account[key]
            for key in ("task", "outcome", "feedback")
        )
        and type(account.get("retry_tick")) is int
        and account["retry_tick"] >= account["tick"]
        and isinstance(account.get("goal"), str)
        and (
            "mentor" not in account
            or isinstance(account["mentor"], str)
            and bool(account["mentor"])
        )
        and (
            "goal_code" not in account
            or account["goal_code"]
            in (
                "quiet_stalk",
                "independent_hunt",
                "route_instructions",
                "repeat_consistently",
            )
        )
    )


def record(
    learner, assessor, participants, result, identifier, owner, game, *, feedback
):

    if not isinstance(getattr(owner, "all_cats", None), dict) or not hasattr(
        game.clan, "name"
    ):
        return False
    group = current_group(learner, game.clan)
    people = list({cat.ID: cat for cat in participants}.values())
    if (
        group is None
        or not isinstance(identifier, str)
        or not identifier
        or learner is assessor
        or learner not in people
        or assessor not in people
        or any(
            owner.all_cats.get(cat.ID) is not cat
            or cat.dead
            or current_group(cat, game.clan) != group
            for cat in people
        )
    ):
        return False
    books = [read(cat) for cat in people]
    if any(
        value is None or any(not valid(row) for row in value["records"])
        for value in books
    ):
        return False
    now = news.tick(game)
    goal = result.get("progress_goal", {})
    account = dict(
        world=str(game.clan.name),
        group=group,
        tick=now,
        learner=learner.ID,
        assessor=assessor.ID,
        participants=[cat.ID for cat in people],
        names={cat.ID: str(cat.name) for cat in people},
        task=result["task"],
        training_check=bool(result.get("training_check", False)),
        passed=result["passed"],
        outcome=result["outcome"],
        feedback=feedback,
        retry_tick=result.get("retry_week_tick", now + 4),
        goal=goal.get("description", "") if isinstance(goal, dict) else "",
    )
    if isinstance(result.get("mentor"), str) and result["mentor"]:
        account["mentor"] = result["mentor"]
    if isinstance(goal, dict) and goal.get("goal") in (
        "quiet_stalk",
        "independent_hunt",
        "route_instructions",
        "repeat_consistently",
    ):
        account["goal_code"] = goal["goal"]
    if isinstance(result.get("observation_sources"), dict):
        account["observation_sources"] = deepcopy(result["observation_sources"])
    if "exercise_attempts" in result:
        account["exercise_attempts"] = deepcopy(result["exercise_attempts"])
    origin = dict(
        kind="assessment",
        world=account["world"],
        group=group,
        tick=now,
        record=identifier,
        source_contract=news.seal(account),
    )
    row = dict(id=news.seal(origin), origin=origin, account=account)
    if not valid(row):
        return False
    for cat, value in zip(people, books):
        if any(old["id"] == row["id"] for old in value["records"]):
            continue
        updated = deepcopy(value)
        updated["records"].append(deepcopy(row))
        history_beginning(cat)[KEY] = updated
    return True


def recent(speaker, owner, game):
    value = read(speaker)
    if value is None or owner.all_cats.get(speaker.ID) is not speaker:
        return []
    now = news.tick(game)
    return [
        row
        for row in value["records"]
        if valid(row)
        and row["origin"]["world"] == str(game.clan.name)
        and 0 <= now - row["origin"]["tick"] <= news.MAX_NEWS_AGE
        and speaker.ID in row["account"]["participants"]
        and all(
            identifier in owner.all_cats
            and not getattr(owner.all_cats[identifier], "faded", False)
            for identifier in row["account"]["participants"]
        )
    ]


def witness_facts(speaker, owner, game):
    result = []
    for row in recent(speaker, owner, game):
        account = row["account"]
        learner = account["names"][account["learner"]]
        fact = dict(
            schema=1,
            uid=row["id"],
            origin=deepcopy(row["origin"]),
            world=account["world"],
            kind="assessment",
            private=False,
            tick=account["tick"],
            actors=list(account["participants"]),
            title=learner
            + "’s "
            + ("progress check" if account["training_check"] else "assessment"),
            statement=public_account(account, speaker.ID),
            source_text=source_account(account, speaker.ID),
            assessment_result=public_result(account),
            saw_prey=any(speaker.ID in a["witnesses"] for a in account.get("exercise_attempts", ())),
            relay=public_account(account),
            chain=[],
            firsthand=True,
            topic="assessment",
            subject=account["learner"],
            passed=account["passed"],
            training_check=account["training_check"],
            witnesses=list(account["participants"]),
            speaker=speaker.ID,
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result


def catch_story(hunter, owner, game, *, retold=False):
    from wilder_worlds_core import ceremony_news
    from wilder_worlds_core.services import rank

    if hunter is None or owner.all_cats.get(hunter.ID) is not hunter:
        return None
    if not retold and (hunter.dead or rank(hunter) != "warrior"):
        return None
    ceremonies = ceremony_news.read(hunter)
    if not ceremonies:
        return None
    now = news.tick(game)
    naming = next((
        row for row in reversed(ceremonies["records"])
        if ceremony_news.valid(row)
        and row["origin"]["role"] == "warrior"
        and row["origin"]["previous"] == "apprentice"
        and row["origin"]["subject"] == hunter.ID
        and row["origin"]["world"] == str(game.clan.name)
        and 0 <= now - row["origin"]["tick"] <= (news.MAX_NEWS_AGE if retold else 4)
    ), None)
    if naming is None:
        return None
    # A ceremony proves the cat earned a name. Only the final hunt can
    # tell us what they caught, or whether they caught anything at all.
    review = next((
        row for row in reversed(recent(hunter, owner, game))
        if row["account"]["learner"] == hunter.ID
        and not row["account"]["training_check"]
        and row["origin"]["group"] == naming["origin"]["group"]
        and row["origin"]["tick"] <= naming["origin"]["tick"]
    ), None)
    if review is None:
        return None
    account = review["account"]
    assessor = read(owner.all_cats[account["assessor"]])
    if (
        not account["passed"] or account["outcome"] != "passed"
        or not assessor or review not in assessor["records"]
    ):
        return None
    catch = next((
        attempt for attempt in account.get("exercise_attempts", ())
        if attempt["success"] and attempt["food"]
    ), None)
    if catch is None:
        return None
    origin = dict(
        kind="assessment_catch", world=account["world"], hunter=hunter.ID,
        name=naming["name"], naming=naming["id"], assessment=review["id"],
        tick=naming["origin"]["tick"], attempt=catch["id"], prey=catch["prey"],
    )
    prey = catch["prey"]
    article = "an" if prey[0].lower() in "aeiou" else "a"
    return dict(
        schema=1, uid=news.seal(origin), origin=origin, world=account["world"],
        kind="announcement", private=False, tick=origin["tick"], actors=[hunter.ID],
        title=naming["name"] + "’s assessment catch",
        statement=f"I caught {article} {prey} on my final assessment!",
        source_text="Yes, that was before I got my warrior name.",
        chain=[], firsthand=True, topic="assessment_catch", witnesses=[hunter.ID],
        speaker=hunter.ID,
    )


def facts(speaker, owner, game):
    from .assessment_reports import facts as reported_facts
    from .assessment_acquaintance import facts as acquaintance_facts

    story = catch_story(speaker, owner, game)
    return [
        *([story] if story else []),
        *witness_facts(speaker, owner, game),
        *reported_facts(speaker, owner, game),
        *acquaintance_facts(speaker, owner, game),
    ]
