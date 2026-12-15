from copy import deepcopy
from html import escape
import random

from . import clan_focus, leader_counsel_facts as facts, social_news as news
from .hearing_jurisdiction import current_group
from .medicine_knowledge import transaction
from .recovery_moments import present
from .services import history_beginning

KEY = "ww_office_consultations"
KINDS = frozenset(("care", "food"))


def require(value, message):
    if not value:
        raise ValueError(message)


def read(actor):
    value = (actor.history.beginning or {}).get(KEY, dict(schema=1, cases=[]))
    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and isinstance(value.get("cases"), list),
        "The office-consultation history needs review; its original data is preserved.",
    )
    seen = set()
    previous = -1
    for row in value["cases"]:
        source = row.get("source") if isinstance(row, dict) else None
        require(
            isinstance(source, dict)
            and valid_source(source)
            and source["actor"] == actor.ID
            and row.get("key") == case_key(source)
            and row["key"] not in seen
            and source["tick"] >= previous
            and row.get("stage") in ("briefed", "decided")
            and isinstance(row.get("text"), str)
            and isinstance(row.get("updates", []), list)
            and (row["stage"] == "briefed" or isinstance(row.get("decision"), dict))
            and row.get("reply") in (None, "thanks", "understood", "concern"),
            "A saved consultation needs review; its original record is preserved.",
        )
        seen.add(row["key"])
        previous = source["tick"]
        from .leader_followup import valid as valid_followup

        updates = row.get("followups", [])
        require(
            isinstance(updates, list),
            "The consultation follow-ups need review; their original records are preserved.",
        )
        last = source["tick"]
        for update in updates:
            require(
                valid_followup(update, row) and update["source"]["tick"] > last,
                "A saved follow-up needs review; the original decision and reports are preserved.",
            )
            last = update["source"]["tick"]
    return deepcopy(value)


def valid_source(source):
    if (
        not isinstance(source, dict)
        or source.get("schema") != 1
        or type(source.get("schema")) is not int
        or source.get("kind") not in KINDS
        or source.get("target") not in ("hunting", "rest_and_recover")
        or type(source.get("tick")) is not int
        or source["tick"] < 0
        or any(
            not isinstance(source.get(key), str) or not source[key]
            for key in (
                "actor",
                "world",
                "group",
                "issuer",
                "reporter",
                "title",
                "focus_stamp",
                "priority_label",
            )
        )
        or not isinstance(source.get("crew"), list)
        or len(set(source["crew"])) != len(source["crew"])
        or any(not isinstance(i, str) or not i for i in source["crew"])
        or not {source["actor"], source["issuer"], source["reporter"]}
        <= set(source["crew"])
        or not isinstance(source.get("patients"), list)
        or not isinstance(source.get("focus"), dict)
        or not isinstance(source.get("names"), dict)
    ):
        return False
    for row in source["patients"]:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("cat"), str)
            or not isinstance(row.get("name"), str)
            or not isinstance(row.get("conditions"), list)
            or not row["conditions"]
        ):
            return False
        for condition in row["conditions"]:
            if (
                not isinstance(condition, dict)
                or condition.get("kind") not in ("illness", "injury")
                or any(
                    not isinstance(condition.get(key), str)
                    for key in ("name", "severity")
                )
            ):
                return False
    if set(source["names"]) != {
        *source["crew"],
        *(row["cat"] for row in source["patients"]),
    }:
        return False
    if any(
        not isinstance(value, str) or not value for value in source["names"].values()
    ):
        return False
    return source.get("uid") == news.seal(
        {key: value for key, value in source.items() if key != "uid"}
    )


def case_key(source):
    return f"{source['tick']}|{source['group']}|{source['actor']}|{source['kind']}"


def priority_label(row, game):
    from .clan_relations import groups

    label = row["code"].replace("_", " ")
    if row["targets"]:
        clans = groups(game.clan)
        require(
            all(i in clans for i in row["targets"]),
            "The recorded priority names a Clan that is no longer available. Review Clan focus.",
        )
        label += " involving " + ", ".join(
            str(clans[i].name) + "Clan" for i in row["targets"]
        )
    return label


def proposals(owner, game):
    actor = game.clan.your_cat
    result = []
    for row in facts.sources(owner, game):
        source = dict(
            schema=1,
            world=str(game.clan.name),
            group=current_group(actor, game.clan),
            tick=news.tick(game),
            actor=actor.ID,
            focus=clan_focus.read(game),
            focus_stamp=clan_focus.fingerprint(game),
            **row,
        )
        source["priority_label"] = priority_label(source["focus"], game)
        ids = [*source["crew"], *(p["cat"] for p in source["patients"])]
        source["names"] = {i: str(owner.all_cats[i].name) for i in dict.fromkeys(ids)}
        source["uid"] = news.seal(source)
        result.append(source)
    return result


def entries(owner, game):
    actor = game.clan.your_cat
    past = read(actor)["cases"]
    now = news.tick(game)
    require(
        all(
            row["source"]["tick"] <= now
            and all(
                update["source"]["tick"] <= now for update in row.get("followups", [])
            )
            for row in past
        ),
        "The consultation history is ahead of the current week.",
    )
    current = {row["key"]: row for row in past if row["source"]["tick"] == now}
    result = []
    for source in proposals(owner, game):
        row = current.pop(case_key(source), None)
        result.append(
            dict(
                key=case_key(source), title=source["title"], proposal=source, memory=row
            )
        )
    result.extend(
        dict(key=row["key"], title=row["source"]["title"], proposal=None, memory=row)
        for row in current.values()
    )
    result.extend(
        dict(key=row["key"], title=row["source"]["title"], proposal=None, memory=row)
        for row in reversed(past)
        if 0 < now - row["source"]["tick"] <= 4
    )
    return result


def briefing(source):
    names = source["names"]
    reporter = names[source["reporter"]]
    if source["kind"] == "care":
        cases = "; ".join(
            row["name"] + " — " + ", ".join(c["name"] for c in row["conditions"])
            for row in source["patients"]
        )
        text = (
            f"You explain the medicine den’s current patients: {cases}. "
            if source["reporter"] == source["actor"]
            else f"{reporter} tells you about the medicine den’s current patients: {cases}. "
        )
        text += "The report concerns illnesses or injuries that need more than ordinary minor care. A recovery priority would support their rest and healing; it would not guarantee recovery."
    else:
        text = (
            "You point out that the food pile does not currently hold enough prey for the Clan’s next weekly ration. "
            if source["reporter"] == source["actor"]
            else f"{reporter} points out that the food pile does not currently hold enough prey for the Clan’s next weekly ration. "
        )
        text += "You discuss whether hunting should take priority."
    return text


def begin(owner, game, shown):
    from integration.quarter_moon.acute_boundary import world_lock
    from .personal_knowledge import learn

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        source = next(
            (row for row in proposals(owner, game) if row["kind"] == shown["kind"]),
            None,
        )
        require(
            source == shown,
            "The report, available cats or current priority changed. Reopen the consultation.",
        )
        actor = game.clan.your_cat
        book = read(actor)
        key = case_key(source)
        require(
            not book["cases"] or book["cases"][-1]["source"]["tick"] <= source["tick"],
            "The consultation history is ahead of the current week.",
        )
        row = next((row for row in book["cases"] if row["key"] == key), None)
        if row is not None:
            require(
                row["stage"] == "briefed", "This week’s decision is already recorded."
            )
            if row["source"] == source:
                return row
            row.setdefault("updates", []).append(
                dict(source=row["source"], text=row["text"])
            )
            row.update(source=deepcopy(source), text=briefing(source))
        else:
            row = dict(
                key=key,
                source=deepcopy(source),
                stage="briefed",
                text=briefing(source),
                updates=[],
                reply=None,
            )
            book["cases"].append(row)
        for identifier in source["crew"]:
            for patient in source["patients"]:
                topics = [
                    "care-observation:" + c["kind"] + ":" + c["name"]
                    for c in patient["conditions"]
                ]
                require(
                    learn(
                        owner.all_cats[identifier],
                        topics,
                        game.clan.age,
                        "office-briefing:" + source["uid"] + "|" + patient["cat"],
                        dict(
                            method="personally heard a healer’s current case report",
                            tick=source["tick"],
                            reporter=source["reporter"],
                            patient=patient["cat"],
                            conditions=deepcopy(patient["conditions"]),
                        ),
                        preserve_history=True,
                    ),
                    "The personally heard care report could not be saved.",
                )
        history_beginning(actor)[KEY] = book
        return deepcopy(row)


def current_parties(row, owner, game, *, only_issuer=False):
    source = row["source"]
    actor = game.clan.your_cat
    require(
        owner.all_cats.get(actor.ID) is actor
        and source["actor"] == actor.ID
        and source["world"] == str(game.clan.name)
        and source["group"] == current_group(actor, game.clan),
        "This consultation belongs to another character or Clan.",
    )
    crew = [source["actor"], source["issuer"]] if only_issuer else source["crew"]
    require(
        all(
            present(owner.all_cats.get(i), owner, game)
            and current_group(owner.all_cats[i], game.clan) == source["group"]
            for i in crew
        ),
        "An involved cat is no longer available in camp. Speak when they are present.",
    )
    return source, actor, owner.all_cats[source["issuer"]]


def choices(row, owner, game):
    if row["stage"] == "decided":
        return []
    source = row["source"]
    direct = source["issuer"] == game.clan.your_cat.ID
    return (
        [
            (
                "support",
                "Make recovery the priority"
                if source["kind"] == "care"
                else "Make hunting the priority",
            ),
            ("keep", "Keep the current priority"),
        ]
        if direct
        else [
            (
                "request",
                "Ask for a recovery priority"
                if source["kind"] == "care"
                else "Ask for a hunting priority",
            )
        ]
    )


def chance(source, actor, issuer):
    value = 80 if source["kind"] == "care" else 85
    trait = str(issuer.personality.trait)
    if trait in ("compassionate", "loving", "patient", "thoughtful", "benevolent"):
        value += 10
    if trait in ("cold", "bloodthirsty", "arrogant", "vengeful"):
        value -= 15
    relation = issuer.relationships.get(actor.ID)
    trust = getattr(relation, "trust", 0)
    value += 10 if trust >= 40 else -20 if trust <= -20 else 0
    if (
        source["kind"] == "care"
        and source["food"] is not None
        and source["food"]["short"]
    ):
        value -= 25
    return max(10, min(95, value))


def decide(owner, game, key, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from .leadership_journey import change
    from .life_events import brook_record_life
    from .object_graph import Graph
    from scripts.event_class import Single_Event

    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        book = read(actor)
        row = next((r for r in book["cases"] if r["key"] == key), None)
        require(
            row is not None and row["stage"] == "briefed",
            "Hear the current report before making a decision.",
        )
        source, actor, issuer = current_parties(row, owner, game)
        latest = next(
            (item for item in proposals(owner, game) if item["kind"] == source["kind"]),
            None,
        )
        require(
            latest == source,
            "The situation changed after the briefing. Hear the updated report before deciding.",
        )
        require(
            choice in {item[0] for item in choices(row, owner, game)},
            "Choose one of the responses shown.",
        )
        require(
            clan_focus.authority(owner, game, issuer) is not None,
            "The cat responsible for this priority no longer holds that office.",
        )
        direct = issuer is actor
        old = clan_focus.read(game)
        error = clan_focus.reason(
            owner, game, code=source["target"], targets=[], issuer=issuer
        )
        roll = None
        accepted = choice == "support"
        probability = None
        if choice == "request" and old["code"] == source["target"]:
            accepted = True
        elif choice == "request" and not error:
            probability = chance(source, actor, issuer)
            roll = random.random() * 100
            accepted = roll < probability
        elif choice == "request":
            accepted = old["code"] == source["target"]
        target = source["target"] if accepted else old["code"]
        graph = Graph()
        settings = clan_focus.native_settings() if source["group"] == "1" else None
        if settings is not None:
            graph.visit(settings)
        try:
            changed = False
            if not error:
                changed = clan_focus.commit(
                    owner,
                    game,
                    target,
                    old["targets"] if target == old["code"] else [],
                    source["focus_stamp"],
                    issuer=issuer,
                    reaffirm=True,
                )
            elif direct and target != old["code"]:
                raise ValueError(error)
            order = clan_focus.read(game)
            supported = order["code"] == source["target"]
            if direct:
                answer = (
                    "You confirm that "
                    + ("rest and recovery" if source["kind"] == "care" else "hunting")
                    + " remains the Clan’s priority."
                    if supported and old["code"] == target
                    else "You make "
                    + ("rest and recovery" if source["kind"] == "care" else "hunting")
                    + " the Clan’s priority."
                    if supported
                    else "You decide to keep "
                    + source["priority_label"]
                    + " as the Clan’s priority."
                )
            else:
                answer = (
                    f"{issuer.name} confirms that "
                    + (
                        "rest and recovery is"
                        if source["kind"] == "care"
                        else "hunting is"
                    )
                    + " already the Clan’s priority."
                    if supported and old["code"] == target
                    else f"{issuer.name} agrees to prioritise "
                    + ("rest and recovery." if source["kind"] == "care" else "hunting.")
                    if supported
                    else f"{issuer.name} asks you to keep "
                    + source["priority_label"]
                    + " as the Clan’s priority."
                )
            if not supported:
                explanation = (
                    "The Clan is keeping the priority already set for this week."
                    if error
                    else "The food pile also needs attention; the healer is asked to continue treating the patients."
                    if source["kind"] == "care"
                    and source["food"] is not None
                    and source["food"]["short"]
                    else "The existing work plan remains in place for now."
                )
                answer += " " + explanation
            text = row["text"] + "\n\n" + answer
            effects = {}
            for identifier in source["crew"]:
                other = owner.all_cats[identifier]
                if other is actor:
                    continue
                delta = (
                    (("trust", 2), ("respect", 1)) if supported else (("respect", 1),)
                )
                response = (
                    (("trust", 1), ("respect", 1)) if supported else (("respect", 1),)
                )
                competing_food = source["food"] is not None and source["food"]["short"]
                if not supported and source["kind"] == "care" and not competing_food:
                    if other.ID == source["reporter"]:
                        response = (("trust", -2), ("respect", -1))
                    if actor.ID == source["reporter"] and other is issuer:
                        delta = (("trust", -1),)
                effects[identifier] = dict(
                    actor=change(actor, other, delta, text),
                    other=change(other, actor, response, text),
                )
            row.update(
                stage="decided",
                text=text,
                decision=dict(
                    accepted=supported,
                    choice=choice,
                    issuer=issuer.ID,
                    before=old,
                    after=order,
                    after_label=priority_label(order, game),
                    changed=changed,
                    chance=probability,
                    roll=roll,
                ),
                changes=effects,
            )
            history_beginning(actor)[KEY] = book
            participants = [owner.all_cats[i] for i in source["crew"]]
            brook_record_life(
                participants,
                game.clan.age,
                "Leader’s den",
                "Clan-priority consultation",
                text,
                dict(
                    private=True,
                    ww_tick=source["tick"],
                    office_consultation=deepcopy(source),
                    decision=deepcopy(row["decision"]),
                    relationship_changes=effects,
                ),
                key="office-consultation|" + key,
                recipients=source["crew"],
                observers=source["crew"],
            )
            game.cur_events_list.append(
                Single_Event(
                    escape(text),
                    ["health"] if source["kind"] == "care" else ["misc"],
                    source["crew"],
                )
            )
            return deepcopy(row)
        except BaseException:
            graph.restore()
            raise


def reply(owner, game, key, choice):
    from integration.quarter_moon.acute_boundary import world_lock
    from .leadership_journey import change
    from .life_events import brook_record_life

    require(choice in ("thanks", "understood", "concern"), "Choose an available reply.")
    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        book = read(actor)
        row = next((r for r in book["cases"] if r["key"] == key), None)
        require(
            row is not None and row["stage"] == "decided" and row["reply"] is None,
            "That conversation has already been answered.",
        )
        source, actor, issuer = current_parties(row, owner, game, only_issuer=True)
        require(
            source["issuer"] != actor.ID,
            "Your decision is already part of this discussion.",
        )
        words = {
            "thanks": f"You thank {issuer.name} for listening.",
            "understood": f"You acknowledge {issuer.name}’s decision.",
            "concern": "You explain why the situation still worries you.",
        }[choice]
        edge = issuer.relationships.get(actor.ID)
        receptive = getattr(edge, "trust", 0) >= 0 and str(
            issuer.personality.trait
        ) not in ("cold", "bloodthirsty", "arrogant", "vengeful")
        delta = (
            (("trust", 1),)
            if choice == "thanks"
            else (("respect", 1),)
            if choice == "understood"
            else (("respect", 1), ("trust", 1 if receptive else -1))
        )
        row.update(
            reply=choice,
            reply_text=words,
            reply_changes=change(issuer, actor, delta, words),
        )
        history_beginning(actor)[KEY] = book
        brook_record_life(
            [actor, issuer],
            game.clan.age,
            "Leader’s den",
            "Consultation reply",
            words,
            dict(
                private=True,
                ww_tick=news.tick(game),
                office_consultation=source["uid"],
                reply=choice,
            ),
            key="office-consultation-reply|" + key,
            recipients=[actor.ID, issuer.ID],
            observers=[actor.ID, issuer.ID],
        )
        return deepcopy(row)
