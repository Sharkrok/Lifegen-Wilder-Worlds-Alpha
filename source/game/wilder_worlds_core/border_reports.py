from copy import deepcopy
import random

from . import border_report_facts as facts, border_hunts as hunts, social_news as news
from .hearing_jurisdiction import current_group, official
from .medicine_knowledge import transaction
from .recovery_moments import present
from .services import history_beginning, rank


def read(cat):
    beginning = cat.history.beginning
    facts.require(
        beginning is None or isinstance(beginning, dict),
        "This cat’s history needs review. Its original data is preserved.",
    )
    value = (beginning or {}).get(
        facts.KEY, dict(schema=1, reports=[], announcements=[], reactions={})
    )
    facts.require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and isinstance(value.get("reports"), list)
        and isinstance(value.get("announcements"), list)
        and isinstance(value.get("reactions"), dict),
        "The border-report history needs review. Its original data is preserved.",
    )
    seen = set()
    for row in value["reports"]:
        facts.require(
            valid_report(row) and cat.ID in row["parties"] and row["id"] not in seen,
            "A saved office report needs review. Its original account is preserved.",
        )
        seen.add(row["id"])
    seen = set()
    for row in value["announcements"]:
        facts.require(
            valid_announcement(row)
            and cat.ID in row["audience"]
            and row["id"] not in seen,
            "A saved border announcement needs review. Its original account is preserved.",
        )
        seen.add(row["id"])
    return deepcopy(value)


def signature(row):
    return news.seal(
        {
            key: value
            for key, value in row.items()
            if key not in ("signature", "decision")
        }
    )


def valid_report(row):
    if (
        not isinstance(row, dict)
        or not facts.source_valid(row.get("source"))
        or type(row.get("tick")) is not int
        or row["tick"] < row["source"]["incident"]["tick"]
        or row.get("world") != row["source"]["incident"]["world"]
        or row.get("group")
        not in (
            row["source"]["incident"]["group"],
            row["source"]["incident"]["neighbor"],
        )
        or row.get("case") != facts.case(row["source"], row["group"])
        or not isinstance(row.get("reporter"), str)
        or not isinstance(row.get("officer"), str)
        or row.get("role") not in ("leader", "deputy")
        or row.get("parties")
        != list(dict.fromkeys((row.get("actor"), row["reporter"], row["officer"])))
        or row.get("id") != news.seal([row["case"], row["officer"]])
        or row["source"]["mode"] == "witness"
        and row["source"]["witness"] != row["reporter"]
        or row["source"]["mode"] == "office"
        and row["source"]["relays"][-1] != row["reporter"]
        or not isinstance(row.get("text"), str)
        or row.get("signature") != signature(row)
    ):
        return False
    decision = row.get("decision")
    return decision is None or (
        isinstance(decision, dict)
        and decision.get("kind") in ("private", "caution", "announce")
        and decision.get("issuer") == row["officer"]
        and type(decision.get("tick")) is int
        and decision["tick"] >= row["tick"]
        and isinstance(decision.get("text"), str)
        and isinstance(decision.get("audience"), list)
        and row["officer"] in decision["audience"]
        and decision.get("signature")
        == news.seal({k: v for k, v in decision.items() if k != "signature"})
    )


def valid_announcement(row):
    return (
        isinstance(row, dict)
        and facts.source_valid(row.get("source"))
        and type(row.get("tick")) is int
        and row["tick"] >= row["source"]["incident"]["tick"]
        and row.get("group")
        in (row["source"]["incident"]["group"], row["source"]["incident"]["neighbor"])
        and row.get("case") == facts.case(row["source"], row["group"])
        and isinstance(row.get("audience"), list)
        and all(isinstance(i, str) for i in row["audience"])
        and len(set(row["audience"])) == len(row["audience"])
        and row.get("issuer") in row["audience"]
        and row.get("role") in ("leader", "deputy")
        and isinstance(row.get("reporter"), str)
        and isinstance(row.get("text"), str)
        and row.get("id") == news.seal([row["case"], row["issuer"], "announcement"])
        and row.get("signature")
        == news.seal({k: v for k, v in row.items() if k != "signature"})
    )


def save(cat, book):
    history_beginning(cat)[facts.KEY] = deepcopy(book)


def memory(officer, case):
    return next(
        (
            row
            for row in read(officer)["reports"]
            if row["case"] == case and row["officer"] == officer.ID
        ),
        None,
    )


def _reaction(listener, source, group, owner, game, text):

    row = source["incident"]
    book = read(listener)
    key = row["id"]
    if key in book["reactions"]:
        return book["reactions"][key]
    target = None
    amount = 0
    lawful = getattr(listener.personality, "lawfulness", 8)
    if listener.moons >= 2 and listener.ID not in hunts.witnesses(row):
        if row["kind"] in ("fatal_attack", "bitten") and group == row["group"]:
            target = owner.all_cats.get(row["contact"])
            amount = -4 if row["kind"] == "fatal_attack" else -3
        elif row["kind"] == "fatal_attack" and lawful >= 10:
            target = owner.all_cats.get(row["contact"])
            amount = -3
        elif row["kind"] not in ("stop", "miss", "unseen_miss", "fatal_attack"):
            target = owner.all_cats.get(row["hunter"])
            amount = -3 if group == row["neighbor"] else -2 if lawful >= 10 else 0
    if source["mode"] != "witness" and amount:
        amount = -1
    changes = {}
    if target is not None and target is not listener and amount:
        from .leadership_journey import change

        changes = change(listener, target, [("trust", amount)], text)
    saved = dict(
        target=target.ID if target is not None else None,
        changes=changes,
        tick=news.tick(game),
    )
    book["reactions"][key] = saved
    save(listener, book)
    return saved


def _put(row, owner, informed=None):
    for identifier in row["parties"]:
        if informed is not None and identifier not in informed:
            continue
        cat = owner.all_cats[identifier]
        book = read(cat)
        found = next(
            (i for i, item in enumerate(book["reports"]) if item["id"] == row["id"]),
            None,
        )
        if found is None:
            book["reports"].append(deepcopy(row))
        else:
            book["reports"][found] = deepcopy(row)
        save(cat, book)


def proposals(owner, game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if group is None or not facts.can_speak(actor, group, owner, game):
        return []
    officials = facts.officers(group, owner, game)
    result = {}
    command = next((rank(cat) for cat in officials if cat is actor), None)
    heard = {
        (row["case"], receiver.ID)
        for receiver in officials
        for row in read(receiver)["reports"]
        if row["officer"] == receiver.ID
    }
    candidates = [
        (actor, source, receiver)
        for source in facts.sources(actor, owner, game)
        for receiver in officials
    ]
    if command:
        for reporter in owner.all_cats.values():
            if reporter is actor or not facts.can_speak(reporter, group, owner, game):
                continue
            for source in facts.sources(reporter, owner, game):
                if facts.willing(reporter, actor, source):
                    candidates.append((reporter, source, actor))
    for reporter, source, receiver in candidates:
        incident = source["incident"]
        if group not in (incident["group"], incident["neighbor"]):
            continue
        if source["mode"] == "confidence" and receiver.ID == source["witness"]:
            continue
        if command == "leader" and reporter is actor and receiver is not actor:
            continue
        if source["mode"] == "office" and receiver.ID in source["relays"]:
            continue
        if not command and receiver is actor:
            continue
        case = facts.case(source, group)
        identity = news.seal([case, receiver.ID])
        if (case, receiver.ID) in heard:
            continue
        shown = facts.context(actor, reporter, receiver, source, group, owner, game)
        preference = (
            source["mode"] == "witness",
            reporter is actor,
            source["mode"] == "office",
        )
        if identity not in result or preference > result[identity]["preference"]:
            result[identity] = dict(key=identity, shown=shown, preference=preference)
    return sorted(
        result.values(),
        key=lambda item: (
            item["shown"]["source"]["incident"]["kind"] not in facts.URGENT,
            -item["shown"]["source"]["incident"]["tick"],
            item["key"],
        ),
    )


def entries(owner, game):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    current = [
        dict(key=item["key"], shown=item["shown"], memory=None)
        for item in proposals(owner, game)
    ]
    now = news.tick(game)
    retained = [
        row
        for row in read(actor)["reports"]
        if row["world"] == str(game.clan.name)
        and row["group"] == group
        and 0 <= now - row["tick"] <= news.MAX_NEWS_AGE
    ]
    current.extend(
        dict(key=row["id"], shown=None, memory=row)
        for row in sorted(retained, key=lambda row: -row["tick"])
    )
    return current


def _deliver(shown, owner, game):
    reporter = owner.all_cats[shown["reporter"]]
    officer = owner.all_cats[shown["officer"]]
    existing = memory(officer, shown["case"])
    if existing is not None:
        return existing
    row = deepcopy(shown)
    row.pop("seal", None)
    text = facts.opening(row["source"], reporter, owner)
    discussion = {}
    if reporter is not officer:
        from .leadership_journey import change

        discussion[officer.ID] = change(
            officer,
            reporter,
            [("trust", 1)],
            str(officer.name)
            + " listened to a sourced border account from "
            + str(reporter.name)
            + ".",
        )
        discussion[reporter.ID] = change(
            reporter,
            officer,
            [("respect", 1)],
            str(reporter.name)
            + " was heard by "
            + str(officer.name)
            + " about the border incident.",
        )
    row.update(
        id=news.seal([row["case"], officer.ID]),
        text=text,
        decision=None,
        discussion_changes=discussion,
    )
    row["signature"] = signature(row)
    facts.require(
        valid_report(row), "The reported account could not retain its original source."
    )
    _reaction(
        officer,
        row["source"],
        row["group"],
        owner,
        game,
        str(officer.name) + " heard a border account from " + str(reporter.name) + ".",
    )
    _put(row, owner)
    from .life_events import brook_record_life

    people = [owner.all_cats[i] for i in row["parties"]]
    details = dict(
        private=True,
        incident=row["source"]["incident"]["id"],
        source_mode=row["source"]["mode"],
        reporter=reporter.ID,
        officer=officer.ID,
        ww_tick=news.tick(game),
    )
    incident = row["source"]["incident"]
    root = row["source"].get("basis", row["source"])
    if root["mode"] == "confidence" or incident["kind"] in (
        "unseen_catch",
        "leave_trace",
    ):
        details["knowledge_note"] = dict(schema=1, kind="secret")
    elif incident["kind"] in facts.URGENT:
        details["knowledge_note"] = dict(schema=1, kind="significant_witness")
    brook_record_life(
        people,
        game.clan.age,
        row["group"],
        "Private border report",
        text,
        details,
        key="border-office|" + row["id"],
        recipients=row["parties"],
        observers=row["parties"],
    )
    return row


def begin(owner, game, shown):
    from integration.quarter_moon.acute_boundary import world_lock

    facts.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        latest = next(
            (
                item["shown"]
                for item in proposals(owner, game)
                if item["shown"]["case"] == shown["case"]
                and item["shown"]["officer"] == shown["officer"]
            ),
            None,
        )
        facts.require(
            latest == shown,
            "The source, office or available cats changed. Review the account again.",
        )
        row = _deliver(shown, owner, game)
        officer = owner.all_cats[row["officer"]]
        if officer is not game.clan.your_cat:
            root = row["source"].get("basis", row["source"])
            kind = (
                "announce"
                if root["mode"] == "witness"
                and row["source"]["incident"]["kind"] in facts.URGENT
                else "private"
            )
            if kind not in {
                key for key, _ in response_choices(row, owner, game, officer)
            }:
                kind = "private"
            row = _respond(row, kind, owner, game, officer)
        return deepcopy(row)


def followup_snapshot(row, owner, game):
    actor = game.clan.your_cat
    officer = owner.all_cats.get(row["officer"])
    facts.require(
        actor.ID == row["reporter"]
        and row["officer"] != actor.ID
        and row["decision"] is None
        and row["world"] == str(game.clan.name)
        and all(
            facts.can_speak(cat, row["group"], owner, game) for cat in (actor, officer)
        ),
        "Ask the officer about this report when you are both available in camp.",
    )
    return dict(
        report=row["id"],
        signature=row["signature"],
        world=str(game.clan.name),
        tick=news.tick(game),
        reporter=actor.ID,
        officer=officer.ID,
        names=[str(actor.name), str(officer.name)],
    )


def followup(owner, game, key, expected):
    from integration.quarter_moon.acute_boundary import world_lock

    facts.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        book = read(actor)
        row = next((row for row in book["reports"] if row["id"] == key), None)
        facts.require(
            row is not None and followup_snapshot(row, owner, game) == expected,
            "The report or available cats changed. Review the account again.",
        )
        officer = owner.all_cats[row["officer"]]
        original = memory(officer, row["case"])
        facts.require(
            original is not None,
            "The receiving officer’s original report needs review.",
        )
        if original["decision"] is None:
            return str(officer.name) + " says they have not yet decided how to respond."

        row["decision"] = deepcopy(original["decision"])
        row["later_reply"] = dict(
            tick=news.tick(game),
            officer=officer.ID,
            text=str(officer.name)
            + " tells you how they responded.\n\n"
            + original["decision"]["text"],
        )
        row["signature"] = signature(row)
        save(actor, book)
        if row["decision"]["kind"] == "announce":
            notice = next(
                (
                    item
                    for item in read(officer)["announcements"]
                    if item["case"] == row["case"] and item["issuer"] == officer.ID
                ),
                None,
            )
            if notice is not None:
                fact = announcement_fact(notice, officer, owner, game)
                if fact is not None:
                    from .personal_knowledge import learn

                    learned = learn(
                        actor,
                        ["news:" + fact["uid"]],
                        game.clan.age,
                        "border-followup:" + row["id"],
                        dict(
                            method="personally heard the officer describe an earlier response",
                            speaker=officer.ID,
                            listener=actor.ID,
                            tick=news.tick(game),
                            announcement=notice["id"],
                        ),
                        preserve_history=True,
                    )
                    facts.require(
                        learned or news.knows(actor, fact["uid"]),
                        "The personally heard response could not be saved.",
                    )
        from .life_events import brook_record_life

        brook_record_life(
            [actor, officer],
            game.clan.age,
            row["group"],
            "Border report follow-up",
            row["later_reply"]["text"],
            dict(
                private=True,
                report=row["id"],
                reporter=actor.ID,
                officer=officer.ID,
                ww_tick=news.tick(game),
            ),
            key="border-followup|" + row["id"],
            recipients=[actor.ID, officer.ID],
            observers=[actor.ID, officer.ID],
        )
        return row["later_reply"]["text"]


def response_choices(row, owner, game, officer=None):
    officer = officer or game.clan.your_cat
    group = current_group(officer, game.clan)
    if (
        row["world"] != str(game.clan.name)
        or row["tick"] > news.tick(game)
        or row["decision"] is not None
        or row["source"]["witness"] not in hunts.witnesses(row["source"]["incident"])
        or row["officer"] != officer.ID
        or row["group"] != group
        or facts.authority(officer, group, owner, game) is None
    ):
        return []
    result = [("private", "Keep the report private")]
    hunter = owner.all_cats.get(row["source"]["incident"]["hunter"])
    if (
        hunter is not officer
        and facts.can_speak(hunter, group, owner, game)
        and row["source"]["incident"]["kind"]
        not in ("stop", "miss", "unseen_miss", "fatal_attack")
    ):
        result.append(("caution", "Speak to the hunter"))
    leader = official(owner, game.clan, group, "leader")
    if rank(officer) == "leader" or leader is None or not present(leader, owner, game):
        result.append(("announce", "Address cats in camp"))
    return result


def _betrayal(row, audience, owner, game):
    source = row["source"].get("basis", row["source"])
    if source["mode"] != "confidence" or source["witness"] not in audience:
        return None
    speaker = owner.all_cats[source["witness"]]
    reporter = owner.all_cats[row["source"].get("original_reporter", row["reporter"])]
    book = read(speaker)
    key = "confidence|" + row["case"] + "|" + reporter.ID
    if key in book["reactions"]:
        return None
    from .leadership_journey import change

    amount = -6 if source.get("promised") else -3
    delta = change(
        speaker,
        reporter,
        [("trust", amount), ("comfort", -2)],
        str(speaker.name)
        + " heard "
        + str(reporter.name)
        + " disclose their private border account.",
    )
    result = dict(target=reporter.ID, changes=delta, tick=news.tick(game))
    book["reactions"][key] = result
    save(speaker, book)
    return result


def response_audience(row, kind, owner, game):
    group = row["group"]
    if kind == "announce":
        return [
            cat
            for cat in owner.all_cats.values()
            if current_group(cat, game.clan) == group
            and (cat is game.clan.your_cat or cat.moons >= 2 and present(cat, owner, game))
        ]
    people = [
        owner.all_cats[i]
        for i in row["parties"]
        if facts.can_speak(owner.all_cats[i], group, owner, game)
    ]
    if kind == "caution":
        people.append(owner.all_cats[row["source"]["incident"]["hunter"]])
    return list({cat.ID: cat for cat in people}.values())


def response_snapshot(row, kind, owner, game, officer=None):
    officer = officer or game.clan.your_cat
    facts.require(
        kind in {key for key, _ in response_choices(row, owner, game, officer)},
        "Review the available officer responses again.",
    )
    people = response_audience(row, kind, owner, game)
    return dict(
        report=row["id"],
        signature=row["signature"],
        decision=deepcopy(row["decision"]),
        kind=kind,
        world=str(game.clan.name),
        tick=news.tick(game),
        issuer=officer.ID,
        role=rank(officer),
        audience=[cat.ID for cat in people],
        names=[str(cat.name) for cat in people],
    )


def _respond(row, kind, owner, game, officer):
    facts.require(
        kind in {key for key, _ in response_choices(row, owner, game, officer)},
        "This response is no longer available to the receiving officer.",
    )
    group = row["group"]
    audience = response_audience(row, kind, owner, game)
    text = str(officer.name) + " keeps the border account as a private report."
    if kind == "caution":
        hunter = owner.all_cats[row["source"]["incident"]["hunter"]]
        text = (
            str(officer.name)
            + " calls "
            + str(hunter.name)
            + " aside and explains the account given by "
            + str(owner.all_cats[row["reporter"]].name)
            + ". "
            + str(officer.name)
            + " reminds them to respect the boundary and report confrontations promptly."
        )
    elif kind == "announce":
        text = (
            str(officer.name)
            + " addresses the cats currently gathered in camp.\n\n"
            + facts.opening(row["source"], owner.all_cats[row["reporter"]], owner)
            + "\n\n"
            + str(officer.name)
            + " warns them to respect the boundary and report trouble before approaching it."
        )
    audience = list({cat.ID: cat for cat in audience}.values())
    ids = [cat.ID for cat in audience]
    facts.require(
        officer.ID in ids, "The officer is no longer present to give this response."
    )
    changes = {
        cat.ID: _reaction(
            cat,
            row["source"],
            group,
            owner,
            game,
            str(cat.name)
            + " personally heard "
            + str(officer.name)
            + " discuss the border account.",
        )
        for cat in audience
    }
    caution_response = None
    if kind == "caution":
        from .leadership_journey import change

        lawful = getattr(hunter.personality, "lawfulness", 8) >= 10
        amounts = [("trust", 1)] if lawful else [("comfort", -1)]
        answer = str(hunter.name) + (
            " accepts the reminder." if lawful else " shifts uneasily at the warning."
        )
        caution_response = change(hunter, officer, amounts, answer)
        text += " " + answer
    betrayal = _betrayal(row, ids, owner, game) if kind != "private" else None
    if betrayal is not None:
        origin = row["source"].get("basis", row["source"])
        speaker = owner.all_cats[origin["witness"]]
        reporter = owner.all_cats[
            row["source"].get("original_reporter", row["reporter"])
        ]
        text += (
            "\n\n"
            + str(speaker.name)
            + " turns toward "
            + str(reporter.name)
            + ". “I told you that privately.”"
        )
    decision = dict(
        kind=kind,
        issuer=officer.ID,
        role=rank(officer),
        tick=news.tick(game),
        audience=ids,
        text=text,
        reactions=changes,
        confidence_response=betrayal,
        caution_response=caution_response,
    )
    decision["signature"] = news.seal(decision)
    row = deepcopy(row)
    row["decision"] = decision
    if kind == "announce":
        notice = dict(
            id=news.seal([row["case"], officer.ID, "announcement"]),
            case=row["case"],
            source=deepcopy(row["source"]),
            group=group,
            tick=news.tick(game),
            issuer=officer.ID,
            role=rank(officer),
            reporter=row["reporter"],
            audience=ids,
            text=text,
        )
        notice["signature"] = news.seal(notice)
        facts.require(
            valid_announcement(notice),
            "The announcement could not retain its audience and source.",
        )
        for cat in audience:
            book = read(cat)
            if not any(saved["id"] == notice["id"] for saved in book["announcements"]):
                book["announcements"].append(deepcopy(notice))
            save(cat, book)
            from .personal_knowledge import learn

            fact = announcement_fact(notice, cat, owner, game)
            facts.require(
                fact is not None
                and learn(
                    cat,
                    ["news:" + fact["uid"]],
                    game.clan.age,
                    "camp-border-report:" + notice["id"],
                    dict(
                        method="personally heard a camp border warning",
                        issuer=officer.ID,
                        tick=news.tick(game),
                        announcement=notice["id"],
                    ),
                    preserve_history=True,
                ),
                "The personally heard announcement could not be saved.",
            )

    _put(row, owner, informed=ids)
    from .life_events import brook_record_life

    brook_record_life(
        audience,
        game.clan.age,
        group,
        "Border account response",
        text,
        dict(
            private=kind != "announce",
            incident=row["source"]["incident"]["id"],
            reporter=row["reporter"],
            officer=officer.ID,
            response=kind,
            ww_tick=news.tick(game),
        ),
        key="border-response|" + row["id"],
        recipients=ids,
        observers=ids,
    )
    return row


def respond(owner, game, key, kind, expected):
    from integration.quarter_moon.acute_boundary import world_lock

    facts.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the week to finish.",
    )
    with world_lock(game), transaction(owner, game, random):
        actor = game.clan.your_cat
        row = next(
            (
                row
                for row in read(actor)["reports"]
                if row["id"] == key and row["officer"] == actor.ID
            ),
            None,
        )
        facts.require(
            row is not None and facts.can_speak(actor, row["group"], owner, game),
            "Hear this report while holding the appropriate office before answering it.",
        )
        facts.require(
            response_snapshot(row, kind, owner, game) == expected,
            "The office response or cats who would hear it changed. Review the account again.",
        )
        return deepcopy(_respond(row, kind, owner, game, actor))


def _pending_reports(owner, game):

    actor = game.clan.your_cat
    now = news.tick(game)
    pending = {}
    heard_by = {}
    offices = {}
    for reporter in owner.all_cats.values():
        if reporter is actor:
            continue
        group = current_group(reporter, game.clan)
        if group is None or not facts.can_speak(reporter, group, owner, game):
            continue
        if group not in offices:
            offices[group] = facts.officers(group, owner, game)
        officials = offices[group]
        if not officials or officials[0] is actor:
            continue
        officer = officials[0]
        beginning = reporter.history.beginning
        if (
            beginning is None
            or isinstance(beginning, dict)
            and not any(key in beginning for key in (hunts.KEY, facts.KEY))
        ):
            continue
        if officer.ID not in heard_by:
            heard_by[officer.ID] = {
                row["case"]
                for row in read(officer)["reports"]
                if row["officer"] == officer.ID
            }
        heard = heard_by[officer.ID]
        source_pool = [
            facts.source(reporter, incident)
            for incident in hunts.read(reporter)["accounts"]
            if reporter.ID in hunts.witnesses(incident)
        ]
        if (
            rank(reporter) == "deputy"
            and isinstance(beginning, dict)
            and facts.KEY in beginning
        ):
            source_pool += [
                item
                for item in facts.sources(reporter, owner, game)
                if item["mode"] == "office"
            ]
        for source in source_pool:
            incident = source["incident"]
            if not 1 <= now - incident["tick"] <= 2 or incident["world"] != str(
                game.clan.name
            ):
                continue
            if group not in (incident["group"], incident["neighbor"]):
                continue
            case = facts.case(source, group)
            if source["mode"] == "office" and officer.ID in source["relays"]:
                continue
            if case in heard or not facts.willing(reporter, officer, source):
                continue
            shown = facts.context(
                reporter, reporter, officer, source, group, owner, game
            )

            preference = (reporter.ID != incident["hunter"], reporter.ID)
            key = (case, officer.ID)
            if key not in pending or preference > pending[key][0]:
                pending[key] = (preference, shown)
    return pending


def receive_returned(owner, game):
    from .read_queries import scope

    # Delivery can change who knows what. Finish checking the roster first.
    with scope(game):
        pending = _pending_reports(owner, game)
    if not pending:
        return
    with transaction(owner, game, random):
        for _, shown in pending.values():
            row = _deliver(shown, owner, game)
            officer = owner.all_cats[row["officer"]]
            kind = (
                "announce"
                if row["source"]["incident"]["kind"] in facts.URGENT
                else "private"
            )
            if kind not in {
                key for key, _ in response_choices(row, owner, game, officer)
            }:
                kind = "private"
            _respond(row, kind, owner, game, officer)


def announcement_fact(row, speaker, owner, game):
    if (
        row["source"]["incident"]["world"] != str(game.clan.name)
        or not 0 <= news.tick(game) - row["tick"] <= news.MAX_NEWS_AGE
        or speaker.ID not in row["audience"]
        or row["source"]["witness"] not in hunts.witnesses(row["source"]["incident"])
        or row["issuer"] not in owner.all_cats
    ):
        return None
    origin = dict(
        kind="border_announcement",
        announcement=row["id"],
        signature=row["signature"],
        group=row["group"],
        world=str(game.clan.name),
        tick=row["tick"],
    )
    actors = list(
        dict.fromkeys((row["issuer"], row["reporter"], *facts.described(row["source"])))
    )
    issuer = owner.all_cats[row["issuer"]]
    incident = row["source"]["incident"]
    hunter = owner.all_cats.get(incident["hunter"])
    if hunter is None:
        return None
    warning = {
        "unseen_catch": f"{hunter.name} brought back a rabbit from across the border.",
        "miss": f"{hunter.name} went over the border after a rabbit and tripped on a stone.",
        "return_rabbit": f"{hunter.name} caught a rabbit across the border. The patrol had to give it back.",
        "stop": f"{hunter.name} nearly went over the border after a rabbit, but stopped in time.",
        "seen_miss": f"{hunter.name} crossed the border after a rabbit and got sent back empty-pawed.",
        "chased": f"{hunter.name} had to drop a rabbit and run back across the border.",
        "fatal_attack": f"A cat bit {hunter.name} on the throat during a fight over a rabbit at the border.",
        "bitten": f"{hunter.name} got bitten on the leg hunting a rabbit across the border.",
        "unseen_miss": f"{hunter.name} chased a rabbit across the border and came back empty-pawed.",
        "leave_trace": f"{hunter.name} caught a rabbit across the border. The patrol left tracks behind.",
        "mocked": f"A cat across the border saw {hunter.name} miss a rabbit and made fun of them.",
    }[incident["kind"]]
    if row["issuer"] == speaker.ID:
        lead = "I warned the Clan about the border."
        heard = "I gave the warning myself."
    else:
        lead = f"{issuer.name} warned us about the border."
        heard = f"I was in camp when {issuer.name} told us."
    fact = dict(
        schema=1,
        uid=news.seal(origin),
        origin=origin,
        world=str(game.clan.name),
        kind="patrol",
        private=False,
        tick=row["tick"],
        actors=actors,
        title="A warning at the border",
        statement=lead + " " + warning,
        source_text=heard,
        witnesses=list(row["audience"]),
        warning=warning,
        chain=[],
        firsthand=True,
        topic="border_report",
    )
    return fact if news.valid(fact, game, owner) else None


def public_facts(speaker, owner, game):
    return [
        fact
        for row in read(speaker)["announcements"]
        if (fact := announcement_fact(row, speaker, owner, game)) is not None
    ]


def hub_rows(game):

    actor = game.clan.your_cat
    now = news.tick(game)
    result = []
    for row in read(actor)["announcements"]:
        if (
            row["source"]["incident"]["world"] != str(game.clan.name)
            or row["tick"] > now
        ):
            continue
        cats = list(
            dict.fromkeys(
                (row["issuer"], row["reporter"], *facts.described(row["source"]))
            )
        )
        result.append(
            dict(
                uid="border-announcement|" + row["id"],
                tick=row["tick"],
                precision="week",
                title="Camp border report",
                text=row["text"],
                cats=cats,
                native_id=None,
                activity=None,
                destination=None,
                sequence=0,
            )
        )
    return result
