"""Personally heard news and voluntary confidences, with retained provenance."""

from copy import deepcopy
from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import json

from integration.quarter_moon.clock import Calendar
from .personal_knowledge import KEY as KNOWLEDGE, learn
from .hearing_jurisdiction import current_group

KEY = "ww_social_conversations"
METHOD = "personally heard conversation"
MAX_NEWS_AGE = 12


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def history(cat):
    saved = getattr(cat, "_history", None)
    if saved is None:
        saved = getattr(cat, "history", None)
    value = getattr(saved, "beginning", None)
    return value if isinstance(value, dict) else {} if value is None else None


def ledger(cat):
    beginning = history(cat)
    if beginning is None:
        return None
    value = beginning.get(KEY, dict(schema=1, talks=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("talks"), list)
        or any(not isinstance(row, dict) for row in value["talks"])
    ):
        return None
    return value


def book(cat):
    beginning = history(cat)
    if beginning is None:
        return None
    value = beginning.get(KNOWLEDGE, dict(version=1, known={}))
    if (
        not isinstance(value, dict)
        or type(value.get("version", 1)) is not int
        or value.get("version", 1) != 1
        or not isinstance(value.get("known"), dict)
    ):
        return None
    return value


def knows(cat, uid):
    value = book(cat)
    return value is not None and "news:" + uid in value["known"]


IN_PERSON = ContextVar("ww_personal_news_encounter", default=None)


@contextmanager
def in_person(speaker, player, game):

    token = IN_PERSON.set((game.clan, tick(game), speaker, player))
    try:
        yield
    finally:
        IN_PERSON.reset(token)


def eligible(speaker, player, owner, game):
    if (
        speaker is player
        or player is not game.clan.your_cat
        or min(speaker.moons, player.moons) < 2
    ):
        return False
    if ledger(speaker) is None or ledger(player) is None or book(player) is None:
        return False
    for cat in (speaker, player):
        group = current_group(cat, game.clan)
        present_outsider = (
            cat is speaker
            and cat.status.is_outsider
            and IN_PERSON.get() == (game.clan, tick(game), speaker, player)
            and cat.status.is_near(current_group(player, game.clan))
        )
        if (
            owner.all_cats.get(cat.ID) is not cat
            or cat.dead
            or getattr(cat, "faded", False)
            or group is None
            and not present_outsider
            or group is not None
            and cat.status.is_lost(group)
        ):
            return False
    relation = speaker.relationships.get(player.ID)
    return (
        relation is None
        or getattr(relation, "like", 0) >= -10
        and getattr(relation, "trust", 0) >= -20
    )


def confides(speaker, player):
    relation = speaker.relationships.get(player.ID)
    return (
        min(speaker.moons, player.moons) >= 6
        and relation is not None
        and relation.trust >= 40
        and relation.like >= 20
        and relation.comfort >= 10
    )


def seal(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def valid(fact, game, owner, *, historical=False):

    if (
        not isinstance(fact, dict)
        or type(fact.get("schema")) is not int
        or fact["schema"] != 1
        or fact.get("world") != str(game.clan.name)
        or fact.get("kind")
        not in ("patrol", "confidence", "ceremony", "announcement", "assessment")
        or not isinstance(fact.get("uid"), str)
        or not isinstance(fact.get("origin"), dict)
        or fact["uid"] != seal(fact["origin"])
        or type(fact.get("tick")) is not int
        or not 0 <= fact["tick"] <= tick(game)
        or type(fact.get("private")) is not bool
        or not isinstance(fact.get("actors"), list)
        or any(not isinstance(i, str) for i in fact["actors"])
        or len(set(fact["actors"])) != len(fact["actors"])
        or any(
            not isinstance(i, str)
            or not i
            or not historical
            and (
                owner.all_cats.get(i) is None
                or getattr(owner.all_cats[i], "faded", False)
            )
            for i in fact["actors"]
        )
        or any(
            not isinstance(fact.get(key), str) or not fact[key]
            for key in ("statement", "source_text", "title")
        )
    ):
        return False
    return fact["private"] == (fact["kind"] == "confidence")


def report_facts(speaker, owner, game):
    from . import hub_reports, patrol_evidence
    from .coastal_patrols import body_report

    state = getattr(game.clan, "_ww_journal", None)
    if (
        state is None
        or getattr(state, "error", False)
        or getattr(state, "save_error", False)
    ):
        return []
    result = []
    now = tick(game)
    for uid, row in state.records.items():
        if (
            not isinstance(row, dict)
            or row.get("uid") != uid
            or not hub_reports.known(row, speaker)
        ):
            continue
        public = row.get("patrol", {}).get("public_report")
        try:
            patrol_evidence.review(public)
        except ValueError:
            continue
        if not patrol_evidence.can_share(public):
            continue
        when = public["moon"] * 4 + public["week"]
        if not 0 <= now - when <= MAX_NEWS_AGE:
            continue
        party = [cat["id"] for cat in public["participants"]]
        source = dict(
            kind="patrol",
            record=uid,
            source_contract=public["source_contract"],
            group=public["group"],
            tick=when,
            world=str(game.clan.name),
        )
        body = body_report(public)
        actors = party if body else list(dict.fromkeys([*party, *row.get("cats", ())]))
        from .patrol_accounts import text as report_text

        account = report_text(public)
        firsthand = speaker.ID in public["witnesses"]
        statement = (
            "I was on the patrol. " if firsthand else "I heard about it when the patrol got back. "
        ) + account
        source_text = (
            "I was on that patrol in " + public["territory"] + "."
            if firsthand
            else "The patrol told us when they got back. I didn't see it myself."
        )
        if body:
            source_text = "The death was reported when the body was recovered. No witness identified the killers."
        fact = dict(
            schema=1,
            uid=seal(source),
            origin=source,
            world=str(game.clan.name),
            kind="patrol",
            private=False,
            tick=when,
            actors=actors,
            title="Patrol report",
            statement=statement,
            source_text=source_text,
            chain=[],
            firsthand=firsthand,
            witnesses=party,
            account=account,
        )
        if valid(fact, game, owner):
            result.append(fact)
    return result


def received(speaker, owner, game, *, only_topics=None):
    value = book(speaker)
    if value is None:
        return []
    result = []
    now = tick(game)
    for topic, entry in value["known"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("sources"), dict):
            continue
        for key, source in entry["sources"].items():
            if (
                not isinstance(source, dict)
                or source.get("method") != METHOD
                or source.get("listener") != speaker.ID
                or not isinstance(source.get("speaker"), str)
                or type(source.get("heard_tick")) is not int
                or not 0 <= source["heard_tick"] <= now
            ):
                continue
            fact = source.get("fact")
            if only_topics is not None and (
                not isinstance(fact, dict) or fact.get("topic") not in only_topics
            ):
                continue
            if (
                not valid(fact, game, owner)
                or fact["private"]
                or source.get("pledged")
                or source["heard_tick"] < fact["tick"]
                or topic != "news:" + fact["uid"]
                or not 0 <= now - fact["tick"] <= MAX_NEWS_AGE
                or key
                != "conversation:" + source.get("speaker", "") + ":" + fact["uid"]
            ):
                continue
            chain = source.get("chain")
            if (
                not isinstance(chain, list)
                or not chain
                or chain[-1] != source["speaker"]
                or speaker.ID in chain
                or any(not isinstance(i, str) or i not in owner.all_cats for i in chain)
                or len(set(chain)) != len(chain)
                or fact.get("chain", []) != chain[:-1]
            ):
                continue
            item = deepcopy(fact)
            item["chain"] = list(chain)
            item["firsthand"] = False
            from . import camp_news

            if fact.get("topic") in camp_news.TOPICS or fact["origin"].get("kind") in camp_news.TOPICS:
                if camp_news.retell(item, source, speaker, owner, game):
                    result.append(item)
                continue
            teller = str(owner.all_cats[chain[-1]].name)
            if fact.get("topic") == "border_report":
                from .border_reports import public_facts as announcements

                original = next((
                    row for row in announcements(owner.all_cats[chain[0]], owner, game)
                    if row["uid"] == fact["uid"]
                ), None)
                if original is None:
                    continue
                item["statement"] = f"{teller} told me about the warning in camp. " + original["warning"]
                item["source_text"] = f"I heard it from {teller}. I missed the announcement."
                item["witnesses"] = original["witnesses"]
            elif fact["kind"] == "patrol":
                # A second cat can pass on a report but can't inherit the
                # witness's point of view or pass on a private visit.
                original = next((
                    row for row in report_facts(owner.all_cats[chain[0]], owner, game)
                    if row["uid"] == fact["uid"]
                ), None)
                if original is None:
                    continue
                item["account"] = original["account"]
                item["witnesses"] = original["witnesses"]
                item["statement"] = f"{teller} told me what happened. " + original["account"]
                item["source_text"] = (
                    f"{teller} was on that patrol."
                    if len(chain) == 1 and original["firsthand"]
                    else f"I heard it from {teller}. I wasn't there."
                )
            else:
                words = fact.get("original_words", fact["statement"])
                if not isinstance(words, str) or not words.strip():
                    continue
                item["original_words"] = words
                first = owner.all_cats[chain[0]].name
                item["statement"] = (
                    f'{teller} told me, "{words}"'
                    if len(chain) == 1 else f'{teller} passed on what {first} said. "{words}"'
                )
                item["source_text"] = f"{teller} told me."
                if len(chain) == 1 and source.get("source_explained"):
                    item["source_text"] += ' They said, "' + fact["source_text"] + '"'
            result.append(item)
    return result


def confidences(speaker, player, owner, game):
    if not confides(speaker, player):
        return []
    from .conception_sources import confidences as parentage_confidences

    result = parentage_confidences(speaker, player, owner, game)
    group = current_group(speaker, game.clan)
    from .found_parentage import confidences as found_parentage_confidences

    result.extend(found_parentage_confidences(speaker, player, owner, game))
    from .starting_family_knowledge import facts as starting_family_facts

    result.extend(starting_family_facts(speaker, player, owner, game, private=True))
    from .border_hunts import confidences as border_confidences

    result.extend(border_confidences(speaker, player, owner, game))
    from .mediator_crush import confidences as mediator_confidences

    result.extend(mediator_confidences(speaker, player, owner, game))
    from .battle_accounts import confidences as battle_confidences

    result.extend(battle_confidences(speaker, player, owner, game))
    from .camp_conflicts import confidences as camp_confidences

    result.extend(camp_confidences(speaker, player, owner, game))
    for ident, relation in speaker.relationships.items():
        cat = owner.all_cats.get(ident)
        if (
            cat is None
            or cat is speaker
            or cat is player
            or cat.dead
            or getattr(cat, "faded", False)
            or current_group(cat, game.clan) != group
        ):
            continue
        positive = relation.trust >= 45 and relation.like >= 20
        negative = relation.trust <= -25 and relation.comfort <= -20
        if not positive and not negative:
            continue
        sentiment = "rely" if positive else "uneasy"
        source = dict(
            kind="confidence",
            world=str(game.clan.name),
            speaker=speaker.ID,
            subject=cat.ID,
            sentiment=sentiment,
        )
        statement = (
            "I know I can count on " + str(cat.name) + "."
            if positive
            else "I find it hard to relax around "
            + str(cat.name)
            + ". I don’t want this going around camp."
        )
        result.append(
            dict(
                schema=1,
                uid=seal(source),
                origin=source,
                world=str(game.clan.name),
                kind="confidence",
                private=True,
                tick=tick(game),
                actors=[speaker.ID, cat.ID],
                title="A personal confidence",
                statement=statement,
                source_text="These are my own feelings.",
                chain=[],
                firsthand=True,
                sentiment=sentiment,
            )
        )
    return result


def options(speaker, player, owner, game):
    if not eligible(speaker, player, owner, game):
        return {}
    public = {
        fact["uid"]: fact
        for fact in [
            *received(speaker, owner, game),
            *public_facts(speaker, owner, game),
        ]
    }
    choices = {}
    for kind, items in (
        ("news", public.values()),
        ("personal", confidences(speaker, player, owner, game)),
    ):
        available = [
            item
            for item in items
            if not knows(player, item["uid"])
            and player.ID not in item.get("chain", ())
            and not already_present(item, player)
        ]
        if available:
            choices[kind] = deepcopy(
                sorted(
                    available,
                    key=lambda item: (
                        kind == "personal"
                        and item.get("topic")
                        not in (
                            "birth_parentage",
                            "found_parentage",
                            "starting_family",
                            "conduct_observation",
                            "camp_argument",
                        ),
                        -item["tick"],
                        item["uid"],
                    ),
                )[0]
            )
    return choices


def already_present(item, player):
    return (
        item["kind"] in ("assessment", "patrol") or item.get("topic") in ("arrival", "nursery_birth", "congratulations", "assessment_catch")
    ) and player.ID in item.get("witnesses", ())


def resolve(speaker, player, owner, game, fact):

    if not eligible(speaker, player, owner, game) or not valid(fact, game, owner):
        return None
    if fact["origin"].get("kind") == "gathering_company":
        from .services import optional_callback

        provider = optional_callback(game, "native.social.company.resolve")
        return provider(speaker, player, fact) if provider is not None else None
    pool = (
        confidences(speaker, player, owner, game)
        if fact["private"]
        else [*received(speaker, owner, game), *public_facts(speaker, owner, game)]
    )
    return next(
        (
            item
            for item in pool
            if item["uid"] == fact["uid"]
            and not already_present(item, player)
            and item["statement"] == fact["statement"]
            and item["source_text"] == fact["source_text"]
        ),
        None,
    )


def public_facts(speaker, owner, game):
    from .ceremony_news import facts as ceremonies
    from .birth_accounts import facts as births
    from .relationship_occasions import facts as congratulations
    from .arrival_accounts import facts as arrivals
    from .family_reunions import facts as reunions

    result = [
        *report_facts(speaker, owner, game),
        *ceremonies(speaker, owner, game),
        *births(speaker, owner, game),
        *congratulations(speaker, owner, game),
        *arrivals(speaker, owner, game),
        *reunions(speaker, owner, game),
    ]
    from .border_reports import public_facts as border_announcements

    result.extend(border_announcements(speaker, owner, game))
    from .starting_family_knowledge import facts as starting_family_facts

    result.extend(starting_family_facts(speaker, game.clan.your_cat, owner, game))
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    for capability in (
        "echoes-of-the-clans.conversation-news",
        "the-warriors-path.conversation-news",
    ):
        if runtime is not None and capability in runtime.capabilities:
            result.extend(runtime.get(capability)(speaker))
    return result


def conversation_id(speaker, player, game, fact):
    return f"{tick(game)}|{speaker.ID}|{player.ID}|{fact['uid']}"


def memory(cat, identifier):
    value = ledger(cat)
    return (
        next((row for row in value["talks"] if row.get("id") == identifier), None)
        if value
        else None
    )


def heard(speaker, player, owner, game, fact, *, pledged=False):
    current = resolve(speaker, player, owner, game, fact)
    if current is None:
        return False
    return record_heard(speaker, player, owner, game, current, pledged=pledged)


def record_heard(speaker, player, owner, game, current, *, pledged=False):
    identity = conversation_id(speaker, player, game, current)
    if memory(player, identity) is not None or knows(player, current["uid"]):
        return False
    chain = [*current.get("chain", ()), speaker.ID]
    if player.ID in chain or len(chain) != len(set(chain)):
        return False
    if not learn(
        player,
        ["news:" + current["uid"]],
        game.clan.age,
        "conversation:" + speaker.ID + ":" + current["uid"],
        dict(
            method=METHOD,
            speaker=speaker.ID,
            listener=player.ID,
            heard_tick=tick(game),
            chain=chain,
            fact=deepcopy(current),
            pledged=bool(pledged),
            source_explained=bool(current["private"]),
        ),
        preserve_history=True,
    ):
        raise ValueError(
            "The personal news record could not be saved. Its original data has been preserved."
        )
    row = dict(
        id=identity,
        speaker=speaker.ID,
        speaker_name=str(speaker.name),
        listener=player.ID,
        tick=tick(game),
        fact=deepcopy(current),
        chain=chain,
        pledged=bool(pledged),
        source_explained=bool(current["private"]),
        questions=[],
        reply=None,
    )
    for cat in (speaker, player):
        value = deepcopy(ledger(cat))
        value["talks"].append(deepcopy(row))
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = value
    from .conversation_deaths import record as heard_death

    heard_death(speaker, player, owner, game, current)
    return True


def question(speaker, player, game, fact, scene):

    if (
        scene != "source"
        or fact.get("private")
        and fact.get("topic") not in ("conduct_observation", "camp_argument", "border_hunt")
    ):
        return False
    identity = conversation_id(speaker, player, game, fact)
    rows = [memory(cat, identity) for cat in (speaker, player)]
    if any(row is None or row["reply"] is not None for row in rows):
        return False
    if any(
        not isinstance(row.get("questions", []), list)
        or scene in row.get("questions", [])
        for row in rows
    ):
        return False
    knowledge = book(player)
    entry = (
        knowledge["known"].get("news:" + fact["uid"]) if knowledge is not None else None
    )
    source = (
        entry.get("sources", {}).get("conversation:" + speaker.ID + ":" + fact["uid"])
        if isinstance(entry, dict)
        else None
    )
    if (
        not isinstance(source, dict)
        or source.get("speaker") != speaker.ID
        or source.get("listener") != player.ID
        or source.get("method") != METHOD
    ):
        return False
    for row in rows:
        row.setdefault("questions", []).append(scene)
        row["source_explained"] = True
    source["source_explained"] = True
    return True


def reply(speaker, player, game, fact, scene, *, context=None):
    identity = conversation_id(speaker, player, game, fact)
    rows = [memory(cat, identity) for cat in (speaker, player)]
    if any(row is None for row in rows) or any(
        row["reply"] is not None for row in rows
    ):
        return False
    for row in rows:
        row["reply"] = scene
        if context is not None:
            row["reply_context"] = deepcopy(context)
    return True


def render(cat, moon, *, important_only=False):
    from html import escape
    from .name_cards import environment
    from .name_mentions import available, bound, catalog, decorate

    value = ledger(cat)
    if value is None:
        return ""
    rows = [
        row
        for row in value["talks"]
        if row.get("listener") == cat.ID
        and type(row.get("tick")) is int
        and 0 <= row["tick"] // 4 <= moon
        and isinstance(row.get("fact"), dict)
        and isinstance(row["fact"].get("statement"), str)
    ]
    if important_only:
        from .personal_knowledge import noteworthy

        rows = [
            row
            for row in rows
            if row["fact"].get("kind") == "confidence"
            and row["fact"].get("private") is True
            or noteworthy(row["fact"].get("kind"), row["fact"])
        ]
    if not rows:
        return ""
    lines = [
        "<b>Private confidences</b>"
        if important_only
        else "<b>News and confidences</b>"
    ]
    _, cats = environment()
    for row in sorted(rows, key=lambda item: -item["tick"]):
        fact = row["fact"]
        speaker = row.get("speaker_name", row["speaker"])
        involved = fact.get("actors", [])
        involved = (
            involved
            if isinstance(involved, list) and all(isinstance(i, str) for i in involved)
            else []
        )
        response = row.get("reply_context")
        if (
            isinstance(response, dict)
            and response.get("kind") == "family_milestone"
            and isinstance(response.get("reference"), str)
        ):
            involved = [*involved, response["reference"]]
        people = {
            identifier: cats[identifier]
            for identifier in involved
            if identifier in cats
        }
        names = catalog(people)
        source = cats.get(row.get("speaker"))
        source_names = {str(speaker): (source.ID,)} if available(source) else {}
        speaker_text, _ = decorate(escape(str(speaker)), source_names)
        statement, _ = decorate(escape(fact["statement"]), names)
        source_text, _ = decorate(escape(fact.get("source_text", "")), names)
        response_text = (
            decorate(escape(response["text"]), names)[0]
            if isinstance(response, dict)
            and response.get("kind") == "family_milestone"
            and isinstance(response.get("text"), str)
            else ""
        )
        lines.append(
            "<b>"
            + escape(fact.get("title", "Conversation"))
            + "</b> · Heard in week "
            + str(row["tick"] + 1)
            + "<br>"
            + speaker_text
            + " told you: "
            + statement
            + ("<br>Shared in confidence." if fact.get("private") else "")
            + ("<br>" + source_text if row.get("source_explained", True) else "")
            + ("<br>" + response_text if response_text else "")
        )
    return bound("<br><br>".join(lines), {})
