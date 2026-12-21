from copy import deepcopy
import random

from dialogue.voices import disposition, temperament
from wilder_worlds_core import camp_whispers, social_news as news
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.leadership_journey import savepoint
from wilder_worlds_core.social_news_ui import META, choice
from . import cross_clan_records as records, cross_clan_witnesses as witnesses


def _delivery(row, viewer, owner, game, topic):
    fact = row.get("fact")
    if (not isinstance(fact, dict) or fact.get("topic") != topic
            or row.get("listener") != viewer.ID or not row.get("pledged")
            or fact.get("private") is not True or fact.get("firsthand") is not True or fact.get("chain")
            or not news.valid(fact, game, owner, historical=True)):
        return None
    speaker = row.get("speaker")
    if not isinstance(speaker, str) or row.get("chain") != [speaker]:
        return None
    uid = fact["uid"]
    entry = (news.book(viewer) or {}).get("known", {}).get("news:" + uid)
    sources = entry.get("sources") if isinstance(entry, dict) else None
    source = sources.get(f"conversation:{speaker}:{uid}") if isinstance(sources, dict) else None
    when = fact["tick"]
    if (not isinstance(source, dict) or source.get("method") != news.METHOD
            or source.get("listener") != viewer.ID or source.get("speaker") != speaker
            or source.get("chain") != [speaker] or not source.get("pledged")
            or source.get("fact") != fact or source.get("heard_tick") != when
            or row.get("tick") != when or row.get("id") != f"{when}|{speaker}|{viewer.ID}|{uid}"
            or row.get("heard_words") != fact["statement"]):
        return None
    return fact


def admission(pair, viewer, owner, game):
    if (viewer is None or pair.get("stage") not in ("secret_mates", "ended")
            or type(pair.get("since")) is not int or not pair.get("cats")):
        return None
    for row in reversed((news.ledger(viewer) or {}).get("talks", ())):
        fact = _delivery(row, viewer, owner, game, "meeting_answer")
        if not fact or fact.get("claim") != "cross_clan_mates":
            continue
        origin = fact["origin"]
        if (origin.get("kind") == "meeting_answer" and origin.get("listener") == viewer.ID
                and origin.get("world") == fact["world"]
                and origin.get("speaker") == row["speaker"]
                and origin.get("since") == pair["since"]
                and type(pair.get("mates_since", pair["since"])) is int
                and pair.get("mates_since", pair["since"]) <= fact["tick"] // 4
                and fact["actors"] == [row["speaker"], origin.get("other")]
                and set(fact["actors"]) == set(pair["cats"])):
            return row
    return None


def _private_pair(mate, other, game):
    if other is None or other is mate or other.dead or other.faded:
        return None
    groups = {cat.ID: current_group(cat, game.clan) for cat in (mate, other)}
    if None in groups.values() or len(set(groups.values())) != 2:
        return None
    try:
        pair = records.find(mate, other)
        if (pair and not pair["revealed"] and pair["stage"] in ("secret_meetings", "secret_mates")
                and pair["groups"] == [groups[i] for i in pair["cats"]]
                and records.mapping(mate).get(pair["key"]) == records.mapping(other).get(pair["key"])):
            return pair
    except records.PairError:
        pass
    return None


def _deferred(mate, player, owner, game, origin):
    for row in reversed(news.ledger(player)["talks"]):
        if row.get("speaker") != mate.ID or row.get("reply") != "wait":
            continue
        fact = _delivery(row, player, owner, game, "meeting_answer")
        if (fact and fact["origin"] == origin and fact.get("claim") == "declined"
                and row["tick"] < news.tick(game) and news.memory(mate, row["id"]) == row):
            return fact["uid"]
    return None


def offer(mate, player, owner, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if ("interwoven-fates" not in getattr(runtime, "selected", ())
            or mate.ID not in getattr(player, "mate", ()) or player.ID not in getattr(mate, "mate", ())
            or min(mate.moons, player.moons) < 12
            or not camp_whispers.together(mate, player, owner, game)):
        return None
    now = news.tick(game)
    for row in reversed(news.ledger(player)["talks"]):
        warning = _delivery(row, player, owner, game, "quiet_warning")
        if (not warning or not warning.get("partner") or warning.get("involved")
                or now - row["tick"] > news.MAX_NEWS_AGE
                or len(warning["actors"]) != 2 or mate.ID not in warning["actors"]):
            continue
        source = warning["origin"]
        witness = owner.all_cats.get(row["speaker"])
        other = owner.all_cats.get(next(i for i in warning["actors"] if i != mate.ID))
        if (witness is None
                or source.get("kind") != "quiet_warning" or source.get("witness") != witness.ID
                or source.get("world") != str(game.clan.name)
                or news.memory(witness, row["id"]) != row):
            continue
        pair = _private_pair(mate, other, game)
        if not pair or source.get("pair") != pair["key"]:
            continue
        try:
            sight = witnesses.mapping(witness).get(pair["key"])
            witnesses.validate(sight, pair["key"], witness.ID, game.clan.age)
        except ValueError:
            continue
        if (sight["moon"] != source.get("moon") or not pair["since"] <= sight["moon"] <= row["tick"] // 4
                or set(sight["cats"]) != set(warning["actors"])
                or pair.get("witnesses", {}).get(witness.ID) != sight
                or f"{mate.ID}|{player.ID}" in pair.get("mate_reactions", {})
                or admission(pair, player, owner, game)):
            continue
        origin = dict(kind="meeting_answer", speaker=mate.ID, listener=player.ID, other=other.ID,
                      since=pair["since"], moon=sight["moon"], world=str(game.clan.name))
        if news.knows(player, news.seal(origin)):
            previous = _deferred(mate, player, owner, game, origin)
            if not previous:
                continue
            origin["follow_up"] = previous
        if not news.knows(player, news.seal(origin)):
            return dict(origin=origin, name=str(other.name), week=now, revision=pair.get("revision", 0))
    return None


def open_question(ticket):
    name = ticket["name"]
    follow_up = "follow_up" in ticket["origin"]
    return {
        META: {"meeting_question": ticket},
        "intro": [f"[Once you’re alone, you bring up {name} again.]" if follow_up else
                  f"[You wait until you’re alone before you bring up {name}.]"],
        "intro_choices": {
            "gentle": choice("Did you go to see them?", "gentle"),
            "direct": choice("Are the two of you mates?", "direct"),
            "leave": choice("Leave it for now.", "leave"),
        },
        "leave": ["[You let the question go for now.]"],
    }


def _answer(mate, player, other, pair, direct):
    voice = temperament(mate)
    close = disposition(mate, player) in ("close", "devoted")
    trait = str(mate.personality.trait).lower()
    honest = trait in ("honest", "sincere", "righteous", "responsible")
    guarded = disposition(mate, player) in ("guarded", "hostile")
    if not honest and (guarded or not news.confides(mate, player) and (
            voice == "quiet" or trait in ("sneaky", "manipulative") or direct)):
        if guarded:
            return "declined", "Who’s been talking about me? I want to know where you heard that."
        return "declined", "I… can’t talk about this yet. Please give me a little time."
    if pair["stage"] == "secret_meetings":
        if direct:
            return "meeting", f"No. We’re not mates. I did go to see {other.name}, though. I wanted to."
        return "meeting", f"I went to meet {other.name}. I didn’t know how to tell you." if close else (
            f"Yes, I met {other.name}. That’s as much as I’m ready to say.")
    if voice == "quiet":
        return "cross_clan_mates", f"Yes. {other.name} and I are mates. I kept hoping you’d never have to ask me."
    if close:
        return "cross_clan_mates", f"I should’ve told you myself. {other.name} and I are mates. I’m sorry you had to hear it this way."
    return "cross_clan_mates", f"Yes. {other.name} is my mate. I kept it from you."


def ask(mate, player, owner, game, ticket, action):
    if not ticket or action not in ("gentle", "direct") or offer(mate, player, owner, game) != ticket:
        return None
    origin = ticket["origin"]
    other = owner.all_cats[origin["other"]]
    pair = records.find(mate, other)
    claim, words = _answer(mate, player, other, pair, action == "direct")
    fact = dict(
        schema=1, kind="confidence", private=True, topic="meeting_answer", claim=claim,
        revision=ticket["revision"], stage=pair["stage"],
        origin=deepcopy(origin), uid=news.seal(origin), world=origin["world"], tick=ticket["week"],
        actors=[mate.ID, other.ID], title="A quiet word with your mate", chain=[], firsthand=True,
        statement=words, source_text="You asked your mate in private.",
    )
    people = (mate, player)
    with savepoint(owner, game, random, participants=people, history_participants=people):
        if not news.record_heard(mate, player, owner, game, fact, pledged=True):
            return None
        news.remember_words(mate, player, game, fact, "intro", words, owner=owner)
    return fact


def responses(fact):
    if fact["claim"] == "cross_clan_mates":
        return {
            "stay": choice("I want to work this out.", "stay"),
            "space": choice("I need to sleep alone tonight.", "space"),
            "end": choice("I can’t be your mate anymore.", "end"),
        }
    later = fact["claim"] == "declined" and "follow_up" not in fact["origin"]
    return {
        "wait": choice("All right. We can talk later." if later else "I won’t press you.", "wait"),
        "hurt": choice("I wish you’d come to me first.", "hurt"),
    }


def reply(mate, player, owner, game, fact, action):
    from wilder_worlds_core.social_residence import _breakup, _credit_exchange

    if (action not in responses(fact) or not camp_whispers.together(mate, player, owner, game)
            or player.ID not in mate.mate or mate.ID not in player.mate):
        return None
    key = news.conversation_id(mate, player, game, fact)
    row = news.memory(player, key)
    if (not row or row != news.memory(mate, key) or row.get("reply") is not None
            or _delivery(row, player, owner, game, "meeting_answer") != fact):
        return None
    origin = fact["origin"]
    pair = _private_pair(mate, owner.all_cats.get(origin["other"]), game)
    if (not pair or pair["since"] != origin["since"] or pair["stage"] != fact["stage"]
            or pair.get("revision", 0) != fact["revision"]):
        return None
    close = disposition(mate, player) in ("close", "devoted")
    words = {
        "stay": "I’ll tell you whatever you want to know. I don’t want to lose you." if close else "All right. I’ll listen.",
        "space": "I’ll move my moss. You can keep the nest.",
        "end": "I wish I could take it back." if close else "I understand. I’ll move my things.",
        "wait": "Thank you for giving me time." if close and fact["claim"] == "declined" else "All right.",
        "hurt": "I know. I’m sorry." if close else "I didn’t know what to say.",
    }[action]
    people = (mate, player)
    with savepoint(owner, game, random, participants=people, history_participants=people):
        if not news.reply(mate, player, game, fact, action):
            return None
        news.remember_words(mate, player, game, fact, action, words, responses(fact)[action]["text"], owner=owner)
        if action == "end":
            _breakup(player, mate, "We ended our mateship after a private talk.")
        else:
            mine, theirs = {
                "stay": ({"trust": -5}, {"comfort": 2}),
                "space": ({"trust": -12, "comfort": -5}, {"comfort": -3}),
                "wait": ({}, {"comfort": 1}),
                "hurt": ({"trust": -3}, {"comfort": -1}),
            }[action]
            _credit_exchange(player, mate, "We talked in private.", mine, theirs)
    return words


def respond(mate, player, owner, game, block, action):
    meta = block[META]
    if action in ("gentle", "direct"):
        fact = ask(mate, player, owner, game, meta["meeting_question"], action)
        if fact:
            meta["answer"] = fact
            block[action] = [fact["statement"]]
            block[action + "_choices"] = responses(fact)
            return True
    elif "answer" in meta:
        words = reply(mate, player, owner, game, meta["answer"], action)
        if words:
            block[action] = [words]
            return True
    block[action] = ["[The moment passes.]"]
    block.pop(action + "_choices", None)
    return False
