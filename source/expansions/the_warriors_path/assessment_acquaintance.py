from copy import deepcopy
from math import isfinite

from wilder_worlds_core import social_news as news
from wilder_worlds_core.cat_recognition import knows_name
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.leadership_journey import change
from wilder_worlds_core.services import history_beginning, optional_callback
from . import activities, time_slots
from .assessment_acquaintance_scenes import CASE

PLAN = "acquaintance_source"
STATE = "acquaintance_encounter"
BOOK = "ww_training_acquaintances"
CONTACT_STEPS = frozenset(
    ("acquaintance", "conversation", "training_reply", "confidence", "news_reply")
)
SOURCE_FIELDS = frozenset(
    (
        "schema",
        "world",
        "group",
        "tick",
        "period",
        "site",
        "learner",
        "assessor",
        "visitor",
        "visitor_name",
        "known_to_assessor",
        "id",
    )
)


def valid_source(value):
    return (
        isinstance(value, dict)
        and set(value) == SOURCE_FIELDS
        and type(value["schema"]) is int
        and value["schema"] == 1
        and all(
            isinstance(value[key], str) and value[key]
            for key in (
                "world",
                "group",
                "learner",
                "assessor",
                "visitor",
                "visitor_name",
                "id",
            )
        )
        and len({value["learner"], value["assessor"], value["visitor"]}) == 3
        and type(value["tick"]) is int
        and value["tick"] >= 0
        and value["period"] in time_slots.PERIODS
        and isinstance(value["site"], dict)
        and isinstance(value["site"].get("id"), str)
        and bool(value["site"]["id"])
        and type(value["known_to_assessor"]) is bool
        and value["id"]
        == news.seal({key: item for key, item in value.items() if key != "id"})
    )


def fitting(visitor, learner, owner, game, group, period, *, exclude=None):
    if (
        visitor is None
        or owner.all_cats.get(visitor.ID) is not visitor
        or visitor is learner
        or visitor.dead
        or visitor.faded
        or visitor.moons < 6
        or visitor.not_working()
        or not visitor.status.is_outsider
        or not visitor.status.is_near(group)
    ):
        return False
    relation = learner.relationships.get(visitor.ID)
    feelings = visitor.relationships.get(learner.ID)
    if (
        relation is None
        or relation.like < 30
        or relation.trust < 0
        or feelings is not None
        and (feelings.like < 0 or feelings.trust < -10)
        or not knows_name(learner, visitor, group, game)
        or time_slots.occupant(visitor, period, game, exclude=exclude) is not None
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    if exclude is not None:
        callbacks = getattr(game, "_ww_optional_callbacks", {})
        checks = [
            callback
            for name, callback in callbacks.items()
            if name != activities.OWN_ABSENCE
            and (
                name == "native.camp.away_on_journey"
                or name.startswith("native.camp.absence.")
            )
        ]
        away = lambda cat: any(check(cat) for check in checks)
    if away is not None and away(visitor):
        return False
    return True


def find(learner, assessor, owner, game, group, period, site):
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if fitting(cat, learner, owner, game, group, period)
    ]
    if not candidates:
        return None

    candidates.sort(
        key=lambda cat: news.seal(
            (str(game.clan.name), activities.tick(game), learner.ID, site["id"], cat.ID)
        )
    )
    visitor = candidates[0]
    source = dict(
        schema=1,
        world=str(game.clan.name),
        group=group,
        tick=activities.tick(game),
        period=period,
        site=deepcopy(site),
        learner=learner.ID,
        assessor=assessor.ID,
        visitor=visitor.ID,
        visitor_name=str(visitor.name),
        known_to_assessor=knows_name(assessor, visitor, group, game),
    )
    source["id"] = news.seal(source)
    return source


def source(row):
    value = row.get("plan", {}).get(PLAN)
    if row.get("case") != CASE:
        return None
    if (
        not valid_source(value)
        or value["learner"] != row["plan"]["actor"]
        or value["assessor"] != row["plan"]["assessor"]
        or value["group"] != row["plan"]["group"]
        or value["tick"] != row["plan"]["tick"]
        or value["period"] != row["plan"]["period"]
        or value["site"] != row["plan"]["location"]
    ):
        raise ValueError(
            "The training encounter lost its original acquaintance and route."
        )
    return value


def visitor_booking(parent):
    return parent + "|acquaintance"


def reserve(plan, parent, current, owner, game):
    if plan["case"] != CASE:
        return
    value = source(dict(case=CASE, plan=plan))
    learner, visitor = (
        owner.all_cats.get(value[key]) for key in ("learner", "visitor")
    )
    if (
        value["world"] != str(game.clan.name)
        or learner is not game.clan.your_cat
        or not fitting(visitor, learner, owner, game, value["group"], value["period"])
        or str(visitor.name) != value["visitor_name"]
    ):
        raise ValueError(
            "Circumstances along the training route changed. Review the briefing again."
        )
    current.setdefault("personal_outings", []).append(
        dict(
            id=visitor_booking(parent),
            tick=value["tick"],
            revision=0,
            group=value["group"],
            leader=visitor.ID,
            decided_by=visitor.ID,
            participants=[visitor.ID],
            requests={},
            names={visitor.ID: str(visitor.name)},
            period=value["period"],
            kind="brief encounter",
            focus="time near a training route",
            status="active",
            private=True,
            assessment_contact=dict(parent=parent, source=deepcopy(value)),
        )
    )


def valid_booking(row):
    binding = row.get("assessment_contact")
    if not isinstance(binding, dict) or set(binding) != {"parent", "source"}:
        return False
    value = binding["source"]
    return (
        valid_source(value)
        and isinstance(binding["parent"], str)
        and binding["parent"]
        and row["id"] == visitor_booking(binding["parent"])
        and row["tick"] == value["tick"]
        and row["period"] == value["period"]
        and row["group"] == value["group"]
        and row["participants"] == [value["visitor"]]
        and row["leader"] == value["visitor"]
        and row["kind"] == "brief encounter"
        and row.get("private") is True
    )


def transaction_people(plan, people, owner):
    if plan.get("case") != CASE:
        return people
    value = source(dict(case=CASE, plan=plan))
    visitor = owner.all_cats.get(value["visitor"])
    return (
        [*people, visitor] if visitor is not None and visitor not in people else people
    )


def available(row, owner, game):
    value = source(row)
    if (
        value is None
        or value["world"] != str(game.clan.name)
        or value["tick"] != activities.tick(game)
    ):
        return False
    visitor, learner = (
        owner.all_cats.get(value[key]) for key in ("visitor", "learner")
    )
    booking = visitor_booking(row["booking"])
    appointment = next(
        (item for item in time_slots.personal(game) if item["id"] == booking), None
    )
    return (
        appointment is not None
        and appointment["status"] == "active"
        and valid_booking(appointment)
        and fitting(
            visitor,
            learner,
            owner,
            game,
            value["group"],
            value["period"],
            exclude=booking,
        )
        and str(visitor.name) == value["visitor_name"]
    )


def read_state(row):
    value = source(row)
    if value is None:
        return None
    state = row.get(STATE)
    if state is None:
        return None
    if (
        not isinstance(state, dict)
        or state.get("source") != value
        or any(
            type(state.get(key)) is not bool
            for key in ("seen", "greeted", "assessor_saw")
        )
        or state.get("report") not in (None, "name", "private", "deny")
        or not isinstance(state.get("changes"), dict)
        or state.get("news") is not None
        and not isinstance(state["news"], dict)
        or state.get("offer") is not None
        and not isinstance(state["offer"], dict)
    ):
        raise ValueError(
            "The saved training conversation needs review. Its original record was preserved."
        )
    observation = state.get("observation")
    if state["greeted"]:
        if (
            not state["seen"]
            or not isinstance(observation, dict)
            or set(observation) != {"chance", "roll"}
            or any(
                type(number) not in (int, float)
                or not isfinite(number)
                or not 0 <= number <= 1
                for number in observation.values()
            )
            or state["assessor_saw"] != (observation["roll"] < observation["chance"])
        ):
            raise ValueError("The assessor’s sighting lost its actual observation.")
    elif (
        state["assessor_saw"] or observation is not None or state["report"] is not None
    ):
        raise ValueError("The saved account refers to a greeting that did not happen.")
    return state


def state_for(row):
    state = read_state(row)
    if state is None:
        state = dict(
            source=deepcopy(source(row)),
            seen=False,
            greeted=False,
            assessor_saw=False,
            report=None,
            changes={},
            news=None,
            offer=None,
        )
        row[STATE] = state
    return state


def visible_choices(step, row, owner, game):
    if (
        row.get("case") != CASE
        or step["id"] not in CONTACT_STEPS
        or available(row, owner, game)
    ):
        return step["choices"]
    safe = dict(
        acquaintance="continue",
        conversation="leave",
        training_reply="private",
        confidence="decline",
        news_reply="space",
    )[step["id"]]
    return [
        dict(option, label="Continue your training route")
        for option in step["choices"]
        if option["id"] == safe
    ]


def step_text(step, row, owner, game):
    if (
        row.get("case") == CASE
        and step["id"] in CONTACT_STEPS
        and not available(row, owner, game)
    ):
        return "There is no opportunity to talk here now. Continue along your assigned route."
    return step["text"]


def act(row, step, selected, game, owner, rng):
    if row.get("case") != CASE:
        return
    value = source(row)
    key, answer = step["id"], selected["id"]
    if key not in CONTACT_STEPS and key != "contact_report":
        return
    state = state_for(row)
    learner, visitor, assessor = (
        owner.all_cats.get(value[field]) for field in ("learner", "visitor", "assessor")
    )
    entry = row["log"][-1]
    entry["private_contact"] = True

    def effects(first, second, amounts, text):
        delta = change(first, second, amounts, text)
        pair = first.ID + "|" + second.ID
        saved = state["changes"].setdefault(pair, {})
        for field, amount in delta.items():
            saved[field] = saved.get(field, 0) + amount

    if key == "contact_report":
        state["report"] = answer
        if answer == "deny" and state["assessor_saw"]:
            row["evidence"]["false_report"] = 1
        entry["account"] = assessor_account(state, owner)
        return
    choices = visible_choices(step, row, owner, game)
    if answer not in {option["id"] for option in choices}:
        raise ValueError(
            "Your acquaintance can no longer talk here. Continue your training route."
        )
    if not available(row, owner, game):
        entry["account"] = (
            "You continued your training route without a further conversation."
        )
        for evidence in (
            "contact_greeted",
            "contact_share",
            "contact_private_offer",
            "contact_news",
        ):
            row["evidence"][evidence] = 0
        return
    if key == "acquaintance":
        state["seen"] = True
        if answer != "greet":
            return
        state["greeted"] = True
        from .assessment_native import aptitudes

        tier = aptitudes(assessor)["tiers"]["SENSE"]
        chance = min(
            0.9, 0.35 + 0.08 * tier + min(0.2, max(0, assessor.experience) / 1000)
        )
        roll = rng.random()
        state.update(
            assessor_saw=roll < chance, observation=dict(chance=chance, roll=roll)
        )
        text = (
            str(learner.name)
            + " and "
            + str(visitor.name)
            + " exchanged a greeting during the training hunt."
        )
        effects(learner, visitor, (("like", 1), ("comfort", 1)), text)
        effects(visitor, learner, (("like", 1), ("trust", 1)), text)
    elif key == "conversation" and answer == "news":
        with news.in_person(visitor, learner, game):
            offers = news.options(visitor, learner, owner, game)
            fact = offers.get("news")
            if fact is not None and news.heard(visitor, learner, owner, game, fact):
                state["news"] = deepcopy(fact)
                row["evidence"]["contact_news"] = 1
                entry["account"] += (
                    " " + str(visitor.name) + " says: " + fact["statement"]
                )
            elif offers.get("personal") is not None:
                state["offer"] = deepcopy(offers["personal"])
                row["evidence"]["contact_private_offer"] = 1
                entry["account"] += (
                    " They ask whether you are comfortable hearing something personal."
                )
            else:
                entry["account"] += (
                    " They have no new account they want to share with you just now."
                )
    elif key == "confidence" and answer != "decline":
        fact = state["offer"]
        with news.in_person(visitor, learner, game):
            if fact is not None and news.heard(
                visitor, learner, owner, game, fact, pledged=answer == "promise"
            ):
                state["news"] = deepcopy(fact)
                row["evidence"]["contact_news"] = 1
                entry["account"] += (
                    " " + str(visitor.name) + " says: " + fact["statement"]
                )
            else:
                entry["account"] = (
                    "Your acquaintance decides not to discuss that personal matter now."
                )
    elif key == "news_reply" and state["news"] is not None:
        fact = state["news"]
        if news.reply(
            visitor,
            learner,
            game,
            fact,
            "training_" + answer,
            context=dict(assessment=row["booking"], source=value["id"]),
        ):
            if answer == "source":
                entry["account"] += " " + fact["source_text"]
            if answer == "thanks":
                text = (
                    str(learner.name)
                    + " listened to the news "
                    + str(visitor.name)
                    + " chose to share."
                )
                for first, second in ((learner, visitor), (visitor, learner)):
                    effects(first, second, (("trust", 1), ("comfort", 1)), text)
    elif key == "training_reply" and answer in ("settling", "difficult"):
        text = (
            str(learner.name)
            + " chose to share how training felt with "
            + str(visitor.name)
            + "."
        )
        for first, second in ((learner, visitor), (visitor, learner)):
            effects(first, second, (("comfort", 1), ("trust", 1)), text)
    if key == "confidence":
        row["evidence"]["contact_private_offer"] = 0


def assessor_account(state, owner):
    value = state["source"]
    learner, assessor = (
        str(owner.all_cats[value[key]].name) for key in ("learner", "assessor")
    )
    if state["report"] == "name":
        return (
            learner
            + " tells "
            + assessor
            + " that the cat on the route was "
            + value["visitor_name"]
            + ", without repeating personal news."
        )
    if state["report"] == "private":
        return (
            learner
            + " explains the brief stop to "
            + assessor
            + " without naming the acquaintance or repeating their news."
        )
    if state["report"] == "deny":
        if state["assessor_saw"]:
            return (
                assessor
                + " explains that they saw the greeting and asks for an accurate account. They did not hear the private conversation."
            )
        return (
            learner
            + " tells "
            + assessor
            + " that there was no stop to talk along the route."
        )
    if state["assessor_saw"]:
        return (
            assessor + " saw a greeting on the route but did not hear the conversation."
        )
    return ""


def public_result(row, result, person, owner, *, shared=False):
    if row["case"] != CASE or person.ID == row["plan"]["actor"] and not shared:
        return deepcopy(result)
    value = deepcopy(result)
    value["choices"] = [
        entry for entry in value["choices"] if not entry.get("private_contact")
    ]
    learner = str(owner.all_cats[row["plan"]["actor"]].name)

    def observed(text):
        if text.startswith("You "):
            text = learner + text[3:]
        elif text.startswith("Your "):
            text = learner + "’s " + text[5:]
        return text.replace(" your ", " their ")

    for entry in value["choices"]:
        entry["account"] = observed(entry["account"])
        if entry.get("check"):
            entry["check"]["text"] = observed(entry["check"]["text"])
    accounts = [
        entry["account"] + (" " + entry["check"]["text"] if entry.get("check") else "")
        for entry in value["choices"]
    ]
    state = read_state(row)
    if state is not None and (
        state["report"] is not None or state["assessor_saw"] and not shared
    ):
        accounts.append(assessor_account(state, owner))
    value["text"] = (
        learner + " completes the training progress check. " + " ".join(accounts)
    )
    value["text"] += (
        " "
        + value.get("feedback", "")
        + " Experience gained: "
        + str(value["experience_gain"])
        + "."
    )
    value.pop(STATE, None)
    return value


def finish(row, result, owner, game):
    if row["case"] != CASE:
        return
    state = read_state(row)
    current = deepcopy(activities.current(game))
    if current is not None:
        appointment = next(
            (
                item
                for item in current.get("personal_outings", [])
                if item["id"] == visitor_booking(row["booking"])
            ),
            None,
        )
        if appointment is not None:
            appointment["status"] = "completed"
        activities._write(game, current)
    if state is None:
        return
    result[STATE] = deepcopy(state)
    people = [owner.all_cats[state["source"]["learner"]]]
    if state["greeted"]:
        visitor = owner.all_cats.get(state["source"]["visitor"])
        if visitor is not None:
            people.append(visitor)
    if state["assessor_saw"] or state["report"] in ("name", "private"):
        people.append(owner.all_cats[state["source"]["assessor"]])
    for cat in people:
        book = deepcopy(
            (cat.history.beginning or {}).get(BOOK, dict(schema=1, records=[]))
        )
        if (
            not isinstance(book, dict)
            or book.get("schema") != 1
            or not isinstance(book.get("records"), list)
        ):
            raise ValueError("The saved acquaintance encounters need review.")
        own = cat.ID == state["source"]["learner"]
        friend = cat.ID == state["source"]["visitor"]
        account = dict(
            id=state["source"]["id"],
            source=deepcopy(state["source"]),
            saw=state["seen"] if own or friend else state["assessor_saw"],
            spoke=state["greeted"] if own or friend else False,
            identified=own
            or friend
            or state["source"]["known_to_assessor"]
            or state["report"] == "name",
            summary=(
                result["text"]
                if own
                else "You exchanged a greeting with "
                + str(owner.all_cats[state["source"]["learner"]].name)
                + " during their training hunt."
                if friend
                else assessor_account(state, owner)
            ),
            news=deepcopy(state["news"]) if own or friend else None,
        )
        account["seal"] = news.seal(account)
        if not any(old.get("id") == account["id"] for old in book["records"]):
            book["records"].append(account)
        history_beginning(cat)[BOOK] = book
    visitor = owner.all_cats.get(state["source"]["visitor"])
    if state["greeted"] and visitor is not None:
        from wilder_worlds_core.life_events import brook_record_life

        learner = owner.all_cats[state["source"]["learner"]]
        words = " ".join(
            entry["account"] for entry in row["log"] if entry["stage"] in CONTACT_STEPS
        )
        brook_record_life(
            [learner, visitor],
            int(game.clan.age),
            str(game.clan.name),
            "Training-route conversation",
            words,
            dict(
                ww_tick=state["source"]["tick"],
                private=True,
                source=state["source"]["id"],
            ),
            key=visitor_booking(row["booking"]),
            recipients=[learner.ID, visitor.ID],
            observers=[learner.ID, visitor.ID],
        )


def involved(row):
    state = read_state(row)
    return [state["source"]["visitor"]] if state is not None and state["seen"] else []


def facts(speaker, owner, game):

    book = (speaker.history.beginning or {}).get(BOOK, {})
    if not book:
        return []
    if book.get("schema") != 1 or not isinstance(book.get("records"), list):
        raise ValueError("The saved acquaintance encounters need review.")
    result = []
    for row in book["records"]:
        value = row.get("source")
        if (
            not valid_source(value)
            or row.get("id") != value["id"]
            or row.get("seal")
            != news.seal({key: item for key, item in row.items() if key != "seal"})
        ):
            raise ValueError(
                "The recorded acquaintance account no longer matches its source."
            )
        if (
            value["world"] != str(game.clan.name)
            or not 0 <= activities.tick(game) - value["tick"] <= news.MAX_NEWS_AGE
        ):
            continue
        learner = owner.all_cats.get(value["learner"])
        if learner is None or learner.faded:
            continue
        if speaker.ID == value["visitor"] and row["spoke"]:
            statement = (
                str(learner.name)
                + " told me they were on an assigned training hunt when we met."
            )
            evidence = "They explained the assignment during our own conversation."
        elif speaker.ID == value["assessor"]:
            target = (
                value["visitor_name"]
                if row["identified"]
                else "a cat from outside the Clan"
            )
            statement = (
                str(learner.name)
                + " stopped to greet "
                + target
                + " during the progress hunt."
            )
            evidence = (
                "I saw the greeting from the route I was observing. I did not hear their private conversation."
                if row["saw"]
                else "The apprentice told me about the stop during the return report."
            )
        else:
            continue
        actors = [learner.ID, speaker.ID]
        if row["identified"] and value["visitor"] in owner.all_cats:
            actors.append(value["visitor"])
        origin = dict(
            kind="training_acquaintance",
            world=value["world"],
            source=row["id"],
            speaker=speaker.ID,
            statement=news.seal((statement, evidence)),
        )
        fact = dict(
            schema=1,
            uid=news.seal(origin),
            origin=origin,
            world=value["world"],
            kind="assessment",
            private=False,
            tick=value["tick"],
            actors=list(dict.fromkeys(actors)),
            title="An interruption during a progress hunt",
            statement=statement,
            source_text=evidence,
            chain=[],
            firsthand=True,
            topic="training_acquaintance",
            subject=learner.ID,
            witnesses=[learner.ID, speaker.ID],
            speaker=speaker.ID,
        )
        if news.valid(fact, game, owner):
            result.append(fact)
    return result
