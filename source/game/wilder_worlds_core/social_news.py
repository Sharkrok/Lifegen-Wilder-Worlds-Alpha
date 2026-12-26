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


def heard_source(listener, row):
    speaker = row.get("speaker")
    when = row.get("tick")
    fact = row.get("fact")
    if (not isinstance(speaker, str) or not speaker or row.get("listener") != listener.ID
            or type(when) is not int or not isinstance(fact, dict)
            or not isinstance(fact.get("uid"), str) or type(fact.get("tick")) is not int
            or not 0 <= fact["tick"] <= when):
        return None
    uid = fact["uid"]
    if row.get("id") != f"{when}|{speaker}|{listener.ID}|{uid}":
        return None
    entry = (book(listener) or {}).get("known", {}).get("news:" + uid)
    sources = entry.get("sources") if isinstance(entry, dict) else None
    key = "conversation:" + speaker + ":" + uid
    source = sources.get(key) if isinstance(sources, dict) else None
    chain = row.get("chain")
    if (not isinstance(source, dict) or source.get("method") != METHOD
            or source.get("speaker") != speaker or source.get("listener") != listener.ID
            or source.get("heard_tick") != when or source.get("fact") != fact
            or not isinstance(chain, list) or chain != source.get("chain")
            or not all(isinstance(cat, str) and cat for cat in chain)
            or not chain or chain[-1] != speaker or chain[:-1] != fact.get("chain", [])
            or listener.ID in chain or len(set(chain)) != len(chain)):
        return None
    return source


IN_PERSON = ContextVar("ww_personal_news_encounter", default=None)


@contextmanager
def in_person(speaker, player, game):

    token = IN_PERSON.set((game.clan, tick(game), speaker, player))
    try:
        yield
    finally:
        IN_PERSON.reset(token)


def can_meet(speaker, player, owner, game):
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
    return True


def eligible(speaker, player, owner, game):
    if not can_meet(speaker, player, owner, game):
        return False
    relation = speaker.relationships.get(player.ID)
    return (
        relation is None
        or getattr(relation, "like", 0) >= -10
        and getattr(relation, "trust", 0) >= -20
    )


def confides(speaker, player):
    from dialogue.voices import confiding

    return confiding(speaker, player)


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


def _patrol_warning(speaker, owner, public, source):
    from .wildlife_sightings import ANIMALS, WARNINGS

    notices = public.get("predator_reports")
    saved = (history(speaker) or {}).get(WARNINGS)
    if not isinstance(notices, list) or not isinstance(saved, list):
        return None
    for notice in notices:
        if not isinstance(notice, dict) or notice.get("recipient") != speaker.ID:
            continue
        reporter, animal = notice.get("reporter"), notice.get("animal")
        resolved = notice.get("resolved")
        if (reporter not in public["witnesses"] or reporter == speaker.ID
                or not isinstance(animal, str) or animal not in ANIMALS
                or type(resolved) is not bool):
            continue
        witness = owner.all_cats.get(reporter)
        if witness is None or getattr(witness, "faded", False):
            continue
        if not any(
            isinstance(row, dict) and row.get("schema") == 1
            and row.get("source") == "returned_patrol"
            and row.get("source_id") == source["record"]
            and row.get("group") == source["group"] and row.get("tick") == source["tick"]
            and row.get("reporter") == reporter and row.get("recipient") == speaker.ID
            and row.get("animal") == animal and row.get("resolved") is resolved
            for row in saved
        ):
            continue
        origin = dict(source, warning=animal, reporter=reporter, recipient=speaker.ID)
        creature = ("an " if animal[0] in "aeiou" else "a ") + animal
        message = f"there was {creature} out there"
        if resolved:
            message += ". It’s dead now"
        return dict(
            schema=1, uid=seal(origin), origin=origin, world=source["world"],
            kind="patrol", topic="patrol_warning", private=False, tick=source["tick"],
            actors=[reporter, speaker.ID], title="A warning from the patrol",
            statement=f"{witness.name} told me {message}.",
            source_text=f"No, {witness.name} came to me when the patrol got back.",
            account=f"{witness.name} told {speaker.name} {message}.",
            warning_animal=[animal, "gone" if resolved else "nearby"],
            chain=[], firsthand=False, witnesses=[reporter], outing=[],
        )
    return None


def report_facts(speaker, owner, game):
    from . import hub_reports, patrol_evidence, nursery_patrols
    from .coastal_patrols import body_report
    from .name_mentions import named_in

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
            or speaker is game.clan.your_cat and not hub_reports.participated(row, speaker)
            or nursery_patrols.listener_age(speaker, row) < 6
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
        recorded = row.get("cats")
        if (not isinstance(recorded, (list, tuple)) or not all(isinstance(cat, str) for cat in recorded)
                or not set(party).issubset(recorded)):
            continue
        source = dict(
            kind="patrol",
            record=uid,
            source_contract=public["source_contract"],
            group=public["group"],
            tick=when,
            world=str(game.clan.name),
        )
        body = body_report(public)
        firsthand = speaker.ID in public["witnesses"]
        if body:
            present = row["patrol"].get(hub_reports.VISIBILITY, {}).get("saw_recovery")
            if not isinstance(present, list) or speaker.ID not in present or speaker.ID in party:
                continue
        elif not firsthand:
            if public.get("predator_reports"):
                warning = _patrol_warning(speaker, owner, public, source)
                if warning and valid(warning, game, owner) and not knows(speaker, warning["uid"]):
                    result.append(warning)
                continue
            # Only a named recipient of the public report may retell routine news.
            # Deaths, disappearances and special warnings have their own audiences.
            if (speaker.ID in party or public.get("fallen") or public["effects"].get("dead_cats")
                    or public["effects"].get("lost_cats")):
                continue
        actors = party if body else list(dict.fromkeys([*party, *recorded]))
        from .patrol_accounts import text as report_text

        account = report_text(public)
        labels = {cat["id"]: cat["name"] for cat in public["participants"]}
        snapshots = row.get("actors")
        if isinstance(snapshots, dict):
            for identifier in actors:
                snapshot = snapshots.get(identifier)
                if isinstance(snapshot, dict) and isinstance(snapshot.get("name"), str) and snapshot["name"]:
                    labels.setdefault(identifier, snapshot["name"])
        statement = account if body else "I was on the patrol. " + account
        source_text = ("I was there when they brought the body back. Nobody saw what happened."
                       if body else "I was on that patrol in " + public["territory"] + ".")
        if not firsthand and not body:
            statement = "I heard about it when the patrol got back. " + account
            source_text = "I heard the report in camp. I didn’t see it myself."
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
            witnesses=list(public["witnesses"]),
            outing=list(public.get("patrol_types", ())),
            nursery_topic=nursery_patrols.subject(public),
            warning_animal=nursery_patrols.danger(public),
            account=account,
            account_names=named_in(account, labels),
        )
        if body:
            fact["recovered"] = party[0]
        if not firsthand and knows(speaker, fact["uid"]):
            continue
        if valid(fact, game, owner):
            result.append(fact)
    return result


def _retell_assessment(item, source, speaker, owner, game):
    """Retell the public result, never the assessor's private feedback."""
    from .camp_news import heard_chain

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.conversation-news"
    if runtime is None or key not in runtime.capabilities:
        return None
    chain = item["chain"]
    provider = runtime.get(key)
    first = owner.all_cats[chain[0]]
    origin = next((
        fact for fact in provider(first)
        if fact["uid"] == item["uid"] and fact.get("firsthand") and fact.get("topic") == "assessment"
    ), None)
    if not origin or getattr(first, "faded", False) or not origin.get("relay"):
        return None
    if speaker.ID in origin["actors"] or any(i in origin["actors"] for i in chain[1:]):
        return None

    # A pupil or assessor can also give a formal report to a leader or
    # supervisor. That first exchange has report receipts instead of chat logs.
    reported = False
    if not heard_chain(item, source, speaker, owner):
        if len(chain) < 2:
            return None
        recipient = owner.all_cats[chain[1]]
        reported = any(
            fact["uid"] == item["uid"] and fact.get("chain") == [first.ID]
            and fact.get("report_tick", -1) >= item["tick"]
            and heard_chain(item, source, speaker, owner, report_tick=fact["report_tick"])
            for fact in provider(recipient)
        )
        if not reported:
            return None
    teller = owner.all_cats[chain[-1]].name
    if len(chain) == 1:
        source_text = f"{teller} told me."
    elif reported and len(chain) == 2:
        source_text = f"{teller} heard it from {first.name} and told me."
    else:
        source_text = f"{teller} told me. It came from {first.name}."
    return dict(
        origin, speaker=speaker.ID, firsthand=False, saw_prey=False, chain=list(chain),
        statement=origin["relay"], source_text=source_text,
    )


def quoted_names(original, told, heard, words):
    from .name_mentions import named_in

    labels = dict(original.get("account_names", {}))
    sent, received = told.get("heard_names"), heard.get("heard_names")
    if isinstance(sent, dict) and isinstance(received, dict):
        for identifier in original["actors"]:
            label = sent.get(identifier)
            if isinstance(label, str) and label and label == received.get(identifier):
                labels[identifier] = label
    return named_in(words, labels)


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

            if fact["origin"].get("kind") == "assessment":
                relay = _retell_assessment(item, source, speaker, owner, game)
                if relay is not None:
                    result.append(relay)
                continue
            if fact.get("topic") in camp_news.TOPICS or fact["origin"].get("kind") in camp_news.TOPICS:
                if camp_news.retell(item, source, speaker, owner, game):
                    result.append(item)
                continue
            if fact.get("topic") == "starting_family" or fact["origin"].get("kind") == "starting_family":
                from .starting_family_knowledge import retell

                if retell(item, source, speaker, owner, game):
                    result.append(item)
                continue
            if fact.get("topic") == "arrival" or fact["origin"].get("kind") in ("arrival", "adoption"):
                from .arrival_accounts import retell

                if retell(item, source, speaker, owner, game):
                    result.append(item)
                continue
            if fact["kind"] == "ceremony":
                from .ceremony_news import retell

                if retell(item, source, speaker, owner, game):
                    result.append(item)
                continue
            if fact.get("nursery_story"):
                continue
            teller = str(owner.all_cats[chain[-1]].name)
            if fact.get("topic") == "border_report":
                from .border_reports import public_facts as announcements

                original = next((
                    row for row in announcements(owner.all_cats[chain[0]], owner, game)
                    if row["uid"] == fact["uid"]
                ), None)
                if original is None or not camp_news.heard_chain(item, source, speaker, owner):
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
                if original is None or not camp_news.heard_chain(
                    item, source, speaker, owner, firsthand=original["firsthand"]
                ):
                    continue
                speaker_id = source["speaker"]
                identity = f"{source['heard_tick']}|{speaker_id}|{speaker.ID}|{item['uid']}"
                told = memory(owner.all_cats[speaker_id], identity)
                heard = memory(speaker, identity)
                words = heard.get("heard_words")
                if words != told.get("heard_words") or words is not None and not isinstance(words, str):
                    continue
                account = original["account"]
                quote = fact.get("quoted_report")
                if not quote and words and account not in words:
                    quote = {"speaker": speaker_id, "words": words}
                if quote:
                    if (not isinstance(quote, dict) or quote.get("speaker") not in chain
                            or not isinstance(quote.get("words"), str) or not words
                            or quote["words"] not in words):
                        continue
                    item["quoted_report"] = quote
                    name = owner.all_cats[quote["speaker"]].name
                    account = f'{name} said, ‘{quote["words"]}’'
                    names = quoted_names(original, told, heard, quote["words"])
                    item["account_names"] = names
                    item["actors"] = list(dict.fromkeys([*chain, *names]))
                    item["witnesses"] = []
                    item.pop("warning_animal", None)
                    item.pop("nursery_topic", None)
                else:
                    item["witnesses"] = original["witnesses"]
                    item["account_names"] = original.get("account_names", {})
                item["account"] = account
                item["statement"] = (account if quote and quote["speaker"] == speaker_id
                                     else f"{teller} told me what happened. " + account)
                item["source_text"] = (
                    f"{teller} was on that patrol."
                    if len(chain) == 1 and original["firsthand"]
                    else f"I heard it from {teller}. I wasn't there."
                )
            elif fact["origin"].get("kind") == "announcement" and "gathering" in fact["origin"]:
                if not camp_news.heard_chain(item, source, speaker, owner):
                    continue
                listeners = fact.get("witnesses")
                if listeners is not None and (
                    not isinstance(listeners, list) or chain[0] not in listeners
                ):
                    continue
                if item.get("public_cause"):
                    from .death_words import can_repeat_cause

                    if not can_repeat_cause(item, source, speaker, owner, game):
                        item.pop("public_cause")
                # Older saves keep the speaker's words but no separate announcement.
                words = fact.get("announcement") or fact.get("original_words", fact["statement"])
                if not isinstance(words, str) or not words.strip():
                    continue
                item["original_words"] = words
                first = owner.all_cats[chain[0]].name
                voice = fact.get("announced_by")
                item["statement"] = (
                    f'{teller} told me what {voice} said at the Gathering. "{words}"'
                    if voice and fact.get("announcer") != chain[-1]
                    else f'{teller} told me about the Gathering. "{words}"'
                )
                if len(chain) > 1:
                    item["source_text"] = f"{teller} told me. It was {first} who went to the Gathering."
                elif fact.get("announcer") == chain[0]:
                    item["source_text"] = f"{teller} told me. They spoke for their Clan."
                else:
                    item["source_text"] = f"{teller} told me. They were there."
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


def last_confidence(speaker, listener, game):
    """Remember how this listener handled a disclosure, never someone else's reply."""
    now = tick(game)
    for row in reversed((ledger(speaker) or {}).get("talks", ())):
        fact = row.get("fact")
        when = row.get("tick")
        if (row.get("speaker") != speaker.ID or row.get("listener") != listener.ID
                or type(when) is not int or not 0 <= now - when <= 8
                or not isinstance(fact, dict) or fact.get("sentiment") not in ("uneasy", "rely")
                or fact.get("private") is not True or fact.get("world") != str(game.clan.name)
                or not isinstance(fact.get("uid"), str) or not isinstance(row.get("id"), str)
                or memory(listener, row["id"]) != row):
            continue
        source = heard_source(listener, row)
        if source and source.get("pledged") is row.get("pledged"):
            return row
    return None


def confidence_tone(previous, speaker, now):
    from dialogue.voices import temperament

    if not previous:
        return None
    age = now - previous["tick"]
    if previous.get("reply") == "press":
        # Pushing for names or proof can close the conversation even between friends.
        wait = 3 if temperament(speaker) == "quiet" else 2
        if age < wait:
            return "wait"
        if age <= 6:
            return "cautious"
    if previous.get("reply") == "space" and age == 0:
        return "wait"
    if previous.get("reply") == "support" and previous.get("pledged") and age > 0:
        return "safe"
    return None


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
    if min(speaker.moons, player.moons) < 6:
        return result
    from .border_hunts import confidences as border_confidences

    result.extend(border_confidences(speaker, player, owner, game))
    from .mediator_crush import confidences as mediator_confidences

    result.extend(mediator_confidences(speaker, player, owner, game))
    from .battle_accounts import confidences as battle_confidences

    result.extend(battle_confidences(speaker, player, owner, game))
    from .camp_conflicts import confidences as camp_confidences

    result.extend(camp_confidences(speaker, player, owner, game))
    now = tick(game)
    tone = confidence_tone(last_confidence(speaker, player, game), speaker, now)
    from .private_questions import guarded

    if tone == "wait" or guarded(player, speaker, game):
        return result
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
        # Admitting fear of a Clanmate is a bigger risk than praising them.
        listener = speaker.relationships[player.ID]
        if negative and (listener.trust < 50 or listener.comfort < 20):
            continue
        sentiment = "rely" if positive else "uneasy"
        source = dict(
            kind="confidence",
            world=str(game.clan.name),
            speaker=speaker.ID,
            subject=cat.ID,
            sentiment=sentiment,
        )
        if negative and tone == "cautious" and listener.trust < 65:
            continue
        statement = personal_words(speaker, player, cat, positive)
        if tone == "cautious":
            statement = "Let me finish this time. " + statement
        elif tone == "safe" and negative:
            statement += " You let me say it in my own time before. That helped."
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
            and not (item.get("quoted_report") and player.moons < 6)
            and player.ID not in item.get("chain", ())
            and not already_present(item, player, owner, game)
        ]
        if kind == "news":
            # A cat’s family is always dated today. Keep it from displacing
            # something that actually happened this week.
            for label, topics in (
                ("family", ("starting_family",)),
                ("training", ("assessment", "assessment_catch")),
            ):
                subjects = [item for item in available if item.get("firsthand")
                            and item.get("topic") in topics]
                if subjects and len(subjects) < len(available):
                    choices[label] = deepcopy(min(subjects, key=lambda item: (-item["tick"], item["uid"])))
                    available = [item for item in available if item not in subjects]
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


def already_present(item, player, owner, game):
    origin = item["origin"]
    if item["kind"] == "ceremony":
        from .ceremony_news import attended

        # Leave a chance to congratulate the cat in person, even if you
        # saw the ceremony. Only suppress other cats breaking the news.
        return player.ID == origin.get("subject") or (
            not item.get("firsthand") and attended(player, item)
        )
    if item.get("topic") == "starting_family":
        from .starting_family_knowledge import known_parents

        child = owner.all_cats.get(origin.get("speaker"))
        if child is None or child is player:
            return True
        return set(origin["disclosed"]) <= set(known_parents(child, player) or ())
    if item.get("topic") == "arrival":
        from .arrival_accounts import shared_account

        return player.ID in item.get("witnesses", ()) or shared_account(
            player, dict(id=item["uid"], source=origin), owner, tick(game)
        )
    if origin.get("kind") == "patrol":
        from .hub_reports import participated

        journal = getattr(game.clan, "_ww_journal", None)
        row = getattr(journal, "records", {}).get(origin.get("record"))
        return bool(row and participated(row, player)) or knows(player, item["uid"])
    if origin.get("kind") == "announcement" and "gathering" in origin:
        if item.get("topic") == "role" and origin.get("fact", "").startswith(
            f"rank|{player.ID}|"
        ):
            return True
        if item.get("topic") == "death":
            from .conversation_deaths import subject
            from .death_knowledge import known_episode

            death = subject(item)
            if death:
                from .death_episodes import token

                lost = owner.all_cats.get(death["subject"])
                if (lost is None or not lost.dead or token(lost) != death["episode"]
                        or known_episode(player, lost, death["episode"], game)):
                    return True
        return player.ID in item.get("witnesses", ())
    return (
        item["kind"] in ("assessment", "patrol")
        or item.get("topic") in ("nursery_birth", "congratulations", "assessment_catch")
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
            and not (item.get("quoted_report") and player.moons < 6)
            and player.ID not in item.get("chain", ())
            and not already_present(item, player, owner, game)
            and item["statement"] == fact["statement"]
            and item["source_text"] == fact["source_text"]
            and item.get("chain") == fact.get("chain")
            and (item["kind"] != "ceremony" or item.get("witnesses") == fact.get("witnesses"))
            and item.get("death") == fact.get("death")
            and item.get("public_cause") == fact.get("public_cause")
            and item.get("announcement") == fact.get("announcement")
            and item.get("announcer") == fact.get("announcer")
            and item.get("announced_by") == fact.get("announced_by")
            and item.get("announcing_clan") == fact.get("announcing_clan")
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


def record_heard(speaker, player, owner, game, current, *, pledged=False, nursery_dialogue=None):
    identity = conversation_id(speaker, player, game, current)
    if memory(player, identity) is not None or knows(player, current["uid"]):
        return False
    if current.get("kind") == "patrol" and (current.get("account") or current.get("warning")) and getattr(player, "moons", 12) < 6:
        from .patrol_accounts import for_kit

        words, prompt, answer = nursery_dialogue or for_kit(current, speaker, player, owner)
        current = dict(current, statement=words, account=words, nursery_story=True,
                       title="A story in the nursery", source_text=f"“{prompt}” “{answer}”")
    from .death_words import account

    if current.get("nursery_story"):
        current.pop("warning", None)
    exchange = account(current, speaker, player, owner)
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
    if exchange:
        row["spoken"] = exchange["intro"]
        row["spoken_source"] = list(exchange["source"])
        if exchange["loss"]:
            row["spoken_loss"] = list(exchange["loss"])
        if exchange["sit"]:
            row["spoken_sit"] = list(exchange["sit"])
        row["young_listener"] = getattr(player, "moons", 12) < 6
    for cat in (speaker, player):
        value = deepcopy(ledger(cat))
        value["talks"].append(deepcopy(row))
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = value
    from .conversation_deaths import record as heard_death

    heard_death(speaker, player, owner, game, current)
    return True


def can_ask_source(fact):
    return not fact.get("private") or fact.get("topic") in (
        "conduct_observation", "camp_argument", "border_hunt"
    )


def question(speaker, player, game, fact, scene):
    if scene not in ("source", "loss") or not can_ask_source(fact):
        return False
    identity = conversation_id(speaker, player, game, fact)
    rows = [memory(cat, identity) for cat in (speaker, player)]
    if any(row is None or row["reply"] is not None for row in rows):
        return False
    if any(
        not isinstance(row.get("questions", []), list)
        or scene in row.get("questions", [])
        or "loss" in row.get("questions", [])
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
    if rows[0].get("spoken") and (
        source.get("fact") != fact or any(row.get("fact") != fact for row in rows)
    ):
        return False
    if scene == "loss" and not all(row.get("spoken_sit") and row.get("spoken_loss") for row in rows):
        return False
    for row in rows:
        row.setdefault("questions", []).append(scene)
        if scene == "source":
            row["source_explained"] = True
    if scene == "source":
        source["source_explained"] = True
    return True


def reply(speaker, player, game, fact, scene, *, context=None):
    identity = conversation_id(speaker, player, game, fact)
    rows = [memory(cat, identity) for cat in (speaker, player)]
    if any(row is None for row in rows) or any(
        row["reply"] is not None for row in rows
    ):
        return False
    if rows[0].get("spoken_sit") and any(
        ("loss" in row["questions"]) != (scene in ("sit", "space")) for row in rows
    ):
        return False
    for row in rows:
        row["reply"] = scene
        if context is not None:
            row["reply_context"] = deepcopy(context)
    return True


def account_labels(fact, people):
    labels = {cat.ID: str(cat.name) for cat in people
              if getattr(cat, "ID", None) and getattr(cat, "name", None)}
    saved = fact.get("account_names")
    if isinstance(saved, dict):
        recorded = {i: label for i, label in saved.items()
                    if i in fact.get("actors", ()) and isinstance(label, str) and label}
        labels = {i: recorded.get(i, name) for i, name in labels.items()
                  if i in recorded or name not in recorded.values()}
    return labels


def remember_words(speaker, listener, game, fact, scene, words, prompt=None, *, cast=None, owner=None):
    """Keep the words heard separately from the evidence used for retellings."""
    if not isinstance(words, str) or not words or not isinstance(scene, str):
        return
    if prompt is not None and not isinstance(prompt, str):
        return
    identity = conversation_id(speaker, listener, game, fact)
    rows = [memory(cat, identity) for cat in (speaker, listener)]
    if any(row is None for row in rows):
        return
    if owner is not None:
        cast = {key: owner.all_cats[key] for key in (*fact["actors"], *fact.get("chain", ()))
                if key in owner.all_cats} | (cast or {})
    from .name_mentions import named_in

    labels = account_labels(fact, (cast or {}).values())
    mentioned = named_in(words + "\n" + (prompt or ""), labels)
    for row in rows:
        if scene == "intro":
            row.setdefault("heard_words", words)
        elif row.get("heard_words") and prompt and (
            scene in row.get("questions", ()) or row.get("reply") == scene
        ):
            row.setdefault("heard_replies", {}).setdefault(scene, [prompt, words])
        for key, label in mentioned.items():
            row.setdefault("heard_names", {}).setdefault(key, label)


def heard_cast(row, cats):
    """Keep the names used at the time, even after a ceremony or a rename."""
    from .name_mentions import named_in

    fact = row["fact"]
    saved = row.get("heard_names")
    if not isinstance(saved, dict):
        saved = {}
    names = {}
    for key in (*fact.get("actors", ()), *row.get("chain", ())):
        if not isinstance(key, str):
            continue
        name = saved.get(key, str(getattr(cats.get(key), "name", "")))
        if isinstance(name, str) and name:
            names[key] = name
    words = row.get("heard_words") or row.get("spoken")
    return named_in(words, names) | {
        row["speaker"]: row["speaker_name"]
    }


def _recalled_replies(row):
    replies = row.get("heard_replies")
    if not isinstance(replies, dict):
        return
    for scene in [*row.get("questions", ()), row.get("reply")]:
        pair = replies.get(scene) if isinstance(scene, str) else None
        if isinstance(pair, list) and len(pair) == 2 and all(isinstance(s, str) for s in pair):
            yield f"“{pair[0]}” “{pair[1]}”"


def journal_conversations(rows, game):
    """Group the actual dialogue scenes without altering saved effect records."""
    player = game.clan.your_cat
    talks = None
    shown = set()
    for row in rows:
        details = row.get("interaction")
        if isinstance(details, dict) and details.get("news_menu"):
            continue
        if not isinstance(details, dict) or "news_conversation" not in details:
            yield row
            continue
        identity = details["news_conversation"]
        if not isinstance(identity, str) or player is None or identity in shown:
            continue
        if talks is None:
            talks = {
                entry["id"]: entry
                for entry in (ledger(player) or {}).get("talks", ())
                if isinstance(entry.get("id"), str) and entry.get("listener") == player.ID
            }
        entry = talks.get(identity)
        if not entry or not isinstance(entry.get("heard_words"), str):
            continue
        speaker = entry["speaker"]
        if speaker not in row["cats"] or player.ID not in row["cats"]:
            continue
        shown.add(identity)
        name = entry["speaker_name"]
        lines = [f'{name} told you, “{entry["heard_words"]}”', *_recalled_replies(entry)]
        actors = dict(row.get("actors", {}))
        actors[speaker] = {"name": name}
        for uid, label in entry.get("heard_names", {}).items():
            actors.setdefault(uid, {"name": label})
        yield dict(row, category="Conversation", text="\n".join(lines),
                   actors=actors, cats=list(dict.fromkeys([*row["cats"], *actors])))


def _recalled_words(row, speaker_text, names):
    from html import escape
    from .name_mentions import decorate

    opening = row.get("heard_words")
    if not isinstance(opening, str) or not opening:
        return None
    lines = [speaker_text + " told you, “" + decorate(escape(opening), names)[0] + "”"]
    lines.extend(decorate(escape(line), names)[0] for line in _recalled_replies(row))
    return "<br>".join(lines)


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
        if (row.get("spoken") or row.get("heard_words")) and row.get("source_explained"):
            involved = [*involved, *row.get("chain", ())]
        people = {
            identifier: cats[identifier]
            for identifier in involved
            if identifier in cats
        }
        names = catalog(people)
        if isinstance(row.get("heard_names"), dict):
            from .name_mentions import recorded_catalog

            labels = row["heard_names"]
            known = set(people) | {key for key in row.get("chain", ()) if isinstance(key, str)}
            recorded = [{"id": key, "name": label} for key, label in labels.items()
                        if key in known and isinstance(label, str) and label]
            names.update(recorded_catalog(recorded, cats, involved=list(known)))
        source = cats.get(row.get("speaker"))
        source_names = {str(speaker): (source.ID,)} if available(source) else {}
        speaker_text, _ = decorate(escape(str(speaker)), source_names)
        recalled = _recalled_words(row, speaker_text, names)
        if recalled:
            lines.append(
                "<b>" + escape(fact.get("title", "Conversation")) + "</b> · Heard in week "
                + str(row["tick"] + 1) + "<br>" + recalled
                + ("<br>Shared in confidence." if fact.get("private") else "")
            )
            continue
        statement, _ = decorate(escape(fact["statement"]), names)
        source_text, _ = decorate(escape(fact.get("source_text", "")), names)
        account = speaker_text + " told you: " + statement
        if row.get("spoken") and isinstance(row["spoken"], str):
            words, _ = decorate(escape(row["spoken"]), names)
            account = speaker_text + " told you, “" + words + "”"
            source_text = ""
            asked = row.get("spoken_source")
            if isinstance(asked, list) and len(asked) == 2 and all(isinstance(s, str) for s in asked):
                source_text = decorate(escape(f"“{asked[0]}” “{asked[1]}”"), names)[0]
        if fact.get("nursery_story"):
            account = speaker_text + " told you, “" + statement + "”"
        if fact.get("kind") == "ceremony" and fact.get("firsthand"):
            from .ceremony_news import attended

            if attended(cat, fact):
                account = "You spoke with " + speaker_text + " about the ceremony you attended."
        response_text = (
            decorate(escape(response["text"]), names)[0]
            if isinstance(response, dict)
            and response.get("kind") == "family_milestone"
            and isinstance(response.get("text"), str)
            else ""
        )
        if row.get("spoken"):
            for key in ("loss", "sit"):
                if key in row.get("questions", ()) or row.get("reply") == key:
                    pair = row.get("spoken_" + key)
                    if isinstance(pair, list) and len(pair) == 2 and all(isinstance(s, str) for s in pair):
                        line = decorate(escape(f"“{pair[0]}” “{pair[1]}”"), names)[0]
                        response_text = response_text + "<br>" + line if response_text else line
        lines.append(
            "<b>"
            + escape(fact.get("title", "Conversation"))
            + "</b> · Heard in week "
            + str(row["tick"] + 1)
            + "<br>"
            + account
            + ("<br>Shared in confidence." if fact.get("private") else "")
            + ("<br>" + source_text if row.get("source_explained", True) else "")
            + ("<br>" + response_text if response_text else "")
        )
    return bound("<br><br>".join(lines), {})


def personal_words(speaker, listener, subject, positive):
    from dialogue.voices import disposition, temperament, upbringing

    name = subject.name
    home = upbringing(speaker)
    voice = temperament(speaker)
    safe = disposition(speaker, listener) == "devoted"
    if positive:
        if safe and home == "kittypet":
            return f"I’d let {name} mind the door while I slept. You know how I am about a door left open."
        if safe and home in ("loner", "rogue"):
            return f"I’d show {name} where I sleep. You know how few cats I’d tell that."
        if safe:
            return f"If I couldn’t get home, I’d want you and {name} looking for me."
        if voice == "quiet":
            return f"It’s easy to sit with {name}. I don’t have to think about every word first."
        if voice == "wry":
            return f"I’d trust {name} with my last mouse. I might count the whiskers when I got it back."
        if voice == "blunt":
            return f"{name} could tell me it was moonhigh at sunup and I’d look up to check."
        return f"I know I can count on {name}. I should probably tell them that."
    if safe:
        if home == "kittypet":
            return f"When {name} comes near, I get that feeling you get when the carrier comes out. I want to hide."
        if home in ("loner", "rogue"):
            return f"When {name} comes over I start looking for a way out. I thought I’d left that habit behind."
        if voice == "blunt":
            return f"I hate admitting this, even to you. I can’t turn my back on {name}."
        return f"When {name} sits down beside me, I wish it was you instead. I can’t seem to relax around them."
    if voice == "quiet":
        return f"Could you sit between me and {name} next time? I’m easier with you there."
    if voice == "blunt":
        return f"I don’t trust {name}. Keep that between us."
    if voice == "wry":
        return f"Funny how I always find something else to do when {name} comes over. Don’t tell them I said that."
    return f"I get jumpy around {name}. Can we keep that between us?"
