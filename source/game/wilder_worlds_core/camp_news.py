from copy import deepcopy
from html import escape

from . import birth_accounts, relationship_occasions, social_news as news
from .hearing_jurisdiction import current_group

KEY = "ww_camp_news"
TOPICS = ("nursery_birth", "congratulations", "assessment_catch")
CHATS = {
    "comfort_inc_low1": "m_c and r_c chat about Clan news.",
    "like_inc_high2": "m_c is having a wonderful time discussing recent Clan news with r_c.",
}


def assessment_story(hunter, game, *, retold=False):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    key = "the-warriors-path.assessment-catch"
    if key in getattr(runtime, "capabilities", ()):
        return runtime.get(key)(hunter, game, retold=retold)
    return None


def share_catch(hunter, listeners, occasion, event, game):
    if (
        hunter is game.clan.your_cat
        or not relationship_occasions.shared(occasion, type(hunter), game)
        or occasion["tick"] != news.tick(game)
        or occasion["subject"] != hunter.ID
        or [cat.ID for cat in listeners] != [occasion["first"], occasion["second"]]
        or any(type(hunter).all_cats.get(cat.ID) is not cat for cat in listeners)
    ):
        return
    ceremony = occasion["ceremony"]
    story = assessment_story(hunter, game)
    if story is None or story["origin"]["naming"] != ceremony["id"]:
        return
    # Both cats are here for the same congratulations. A listener learns
    # what the warrior said, without becoming a witness to the hunt.
    if any(
        news.book(cat) is None or news.ledger(cat) is None
        or news.knows(cat, story["uid"])
        or news.memory(cat, news.conversation_id(hunter, cat, game, story)) is not None
        for cat in listeners
    ) or news.ledger(hunter) is None:
        return
    for listener in listeners:
        news.record_heard(hunter, listener, type(hunter), game, story)
    event.text += f' “{escape(story["statement"])}” {escape(str(hunter.name))} adds.'


def heard_chain(item, source, listener, owner, *, firsthand=True, report_tick=None):
    # Work back from the last conversation. Each cat had to hear the story
    # before passing it on, even when several chats happened in one week.
    chain = item["chain"]
    when = source["heard_tick"]
    for index in range(len(chain) - 1, -1, -1):
        speaker = owner.all_cats[chain[index]]
        if getattr(speaker, "faded", False):
            return False
        if index == 0 and report_tick is not None:
            return item.get("topic") == "assessment" and item["tick"] <= report_tick <= when
        key = f"conversation:{speaker.ID}:{item['uid']}"
        entry = (news.book(listener) or {}).get("known", {}).get("news:" + item["uid"])
        sources = entry.get("sources") if isinstance(entry, dict) else None
        heard = sources.get(key) if isinstance(sources, dict) else None
        if index == 0 and heard is None and item.get("topic") == "arrival":
            from .arrival_accounts import shared_account

            row = dict(id=item["uid"], source=item["origin"])
            return shared_account(listener, row, owner, when, reporter=speaker)
        if (
            not isinstance(heard, dict) or heard.get("method") != news.METHOD
            or heard.get("pledged")
            or heard.get("speaker") != speaker.ID or heard.get("listener") != listener.ID
            or heard.get("chain") != chain[:index + 1]
            or type(heard.get("heard_tick")) is not int
            or not item["tick"] <= heard["heard_tick"] <= when
        ):
            return False
        when = heard["heard_tick"]
        fact = heard.get("fact")
        if (
            not isinstance(fact, dict) or fact.get("origin") != item["origin"]
            or fact.get("uid") != item["uid"] or fact.get("private") is not False
            or fact.get("chain") != chain[:index]
            or fact.get("firsthand") is not (firsthand and index == 0)
            or fact.get("kind") != item["kind"] or fact.get("topic") != item.get("topic")
            or fact.get("tick") != item["tick"]
        ):
            return False
        identity = f"{when}|{speaker.ID}|{listener.ID}|{item['uid']}"
        for cat in (speaker, listener):
            row = news.memory(cat, identity)
            if (
                row is None or row.get("pledged") or row.get("fact") != fact or row.get("tick") != when
                or row.get("speaker") != speaker.ID or row.get("listener") != listener.ID
                or row.get("chain") != heard["chain"]
            ):
                return False
        listener = speaker
    return True


def retell(item, source, speaker, owner, game):
    origin = item["origin"]
    topic = item.get("topic")
    if topic != origin.get("kind") or item["kind"] != "announcement":
        return False
    if topic == "nursery_birth":
        if not birth_accounts.verified(origin, item["uid"], owner, game):
            return False
        witnesses = origin["witnesses"]
        actors = [origin["mother"], *origin["members"]]
        words = birth_accounts.statement(origin, None)
    elif topic == "congratulations":
        if not relationship_occasions.verified(origin, owner, game):
            return False
        actors = witnesses = [origin["first"], origin["second"], origin["subject"]]
        words = relationship_occasions.statement(origin, None, owner)
    elif topic == "assessment_catch":
        if not isinstance(origin.get("hunter"), str):
            return False
        hunter = owner.all_cats.get(origin["hunter"])
        original = assessment_story(hunter, game, retold=True)
        if not original or original["origin"] != origin:
            return False
        actors = witnesses = [hunter.ID]
        prey = origin["prey"]
        article = "an" if prey[0].lower() in "aeiou" else "a"
        words = f"I heard {origin['name']} caught {article} {prey} on their final assessment."
        item["speaker"] = speaker.ID
    else:
        return False
    chain = item["chain"]
    if (
        chain[0] not in witnesses or speaker.ID in witnesses
        or any(cat in witnesses for cat in chain[1:])
        or item.get("witnesses") != witnesses or item["actors"] != actors
        or item["tick"] != origin["tick"]
        or not heard_chain(item, source, speaker, owner)
    ):
        return False
    item["statement"] = words
    item["source_text"] = f"{owner.all_cats[chain[-1]].name} told me."
    return True


def patrol_story(speaker, listener, owner, game, group):
    from dialogue.voices import disposition
    from . import patrol_accounts

    from . import camp_whispers

    if speaker is listener or speaker is game.clan.your_cat:
        return None
    trusted = min(speaker.moons, listener.moons) >= 6 and camp_whispers.trusted(speaker, listener)
    if listener is not game.clan.your_cat and not trusted:
        return None
    now = news.tick(game)
    options = []
    if trusted and news.ledger(speaker)["talks"]:
        options.extend(
            item for item in camp_whispers.reports(speaker, listener, owner, game)
            if len(item["chain"]) < 3 and 0 <= now - item["tick"] <= 2
        )
    for fact in news.report_facts(speaker, owner, game):
        if (not fact["firsthand"] or fact["origin"]["group"] != group
                or now - fact["tick"] > 1 or speaker.ID not in fact["witnesses"]
                or listener.ID in fact["witnesses"]
                or news.already_present(fact, listener, owner, game)):
            continue
        patrol = game.clan._ww_journal.records[fact["origin"]["record"]]["patrol"]
        report = patrol["public_report"]
        if (report["path"] not in ("proceed", "antag") or patrol.get("path") != report["path"]
                or type(report["success"]) is not bool or patrol.get("success") is not report["success"]):
            continue
        if (disposition(speaker, listener) in ("hostile", "guarded")
                and patrol_accounts.hunting_lesson(fact, speaker, owner, True, True, False)):
            continue
        options.append(fact)
    return max(options, key=lambda item: item["tick"], default=None)


def exchange(first, second, owner, game):
    from .mediator_crush import present as can_meet
    from .services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    group = current_group(first, game.clan)
    if (
        group is None or group != current_group(second, game.clan)
        or min(first.moons, second.moons) < 2
        or not all(
            can_meet(cat, owner, game)
            and not (away and away(cat))
            and not cat.status.is_lost(group)
            and not cat.status.is_exiled(group)
            for cat in (first, second)
        )
        or any(news.ledger(cat) is None or news.book(cat) is None for cat in (first, second))
    ):
        return None
    choices = []
    for speaker, listener in ((first, second), (second, first)):
        relation = speaker.relationships.get(listener.ID)
        if relation is not None and (relation.like < -10 or relation.trust < -20):
            continue
        reports = [
            *birth_accounts.facts(speaker, owner, game),
            *relationship_occasions.facts(speaker, owner, game),
            *news.received(speaker, owner, game, only_topics=TOPICS),
        ]
        story = assessment_story(speaker, game)
        if story:
            reports.append(story)
        patrol = patrol_story(speaker, listener, owner, game, group)
        if patrol:
            reports.append(patrol)
        for fact in reports:
            if (
                listener.ID not in fact["witnesses"]
                and listener.ID not in fact["chain"]
                and not news.knows(listener, fact["uid"])
            ):
                choices.append((speaker, listener, fact))
    return max(choices, key=lambda pair: (pair[2]["tick"], pair[2]["firsthand"]), default=None)


def training_story(fact, speaker, listener, owner):
    """Only the pupil can say how the hunt felt. Listeners get the public result."""
    from dialogue.voices import disposition, temperament, upbringing

    young = getattr(listener, "moons", 12) < 6
    stance = disposition(speaker, listener)
    close = stance in ("close", "devoted")
    wary = stance in ("hostile", "guarded")
    voice = temperament(speaker)
    origin = fact.get("origin", {})
    catch = fact.get("topic") == "assessment_catch"
    pupil = origin.get("hunter") if catch else fact.get("subject")
    own = fact.get("firsthand") and speaker.ID == pupil
    state = "catch" if catch else fact.get("assessment_result")
    if not own:
        # A report may have reached camp through several cats. Don't borrow
        # the pupil's voice or offer a demonstration on their behalf.
        subject = getattr(owner, "all_cats", {}).get(pupil)
        if not young or subject is None:
            return fact["statement"]
        name = origin["name"] if catch else str(subject.name)
        lead = "" if fact.get("firsthand") else "I heard "
        if catch:
            prey = origin["prey"]
            article = "an" if prey[0].lower() in "aeiou" else "a"
            return f"{lead}{name} caught {article} {prey} on the hunt that helped them earn their warrior name!"
        return {
            "passed": f"{lead}{name} showed the Clan they’re ready to be a warrior!",
            "practice": f"{lead}{name} went out to practice hunting. Even apprentices have to learn how to creep up on a mouse.",
            "try_again": f"{lead}{name} gets another try at earning their warrior name. It takes a lot of practice.",
            "deferred": f"{lead}{name} has to wait for better weather to go hunting.",
            "withdrawn": f"{lead}{name} stopped early and came back to camp.",
            "recovery_review": f"{lead}{name} needs a little more rest before they can go out again.",
        }.get(state, fact["statement"])
    if catch:
        prey = origin["prey"]
        article = "an" if prey[0].lower() in "aeiou" else "a"
        if young:
            return f"I caught {article} {prey}! That was when I had to show I could hunt like a warrior."
        if close and voice == "wry":
            return f"Guess what I caught on my assessment. Go on. Give up? {article.capitalize()} {prey}!"
        return fact["statement"]
    if young:
        return {
            "passed": "I did it! I showed them I’m ready to be a warrior!",
            "practice": "I’ve been out practicing my hunting. It’s hard to keep all four paws quiet.",
            "try_again": "No warrior name for me just yet. I get to try again, though.",
            "deferred": "I have to wait for the weather to get better before I can go hunting again.",
            "withdrawn": "I stopped early and came back to camp. I’m done for today.",
            "recovery_review": "I thought I was well enough to go out. Turns out I still need a few more naps.",
        }.get(state, fact["statement"])
    if wary:
        return {
            "passed": "I passed. That’s all.",
            "practice": "I was out practicing. That’s all.",
            "try_again": "I didn’t pass. Go on, have your laugh." if stance == "hostile" else "I’ll have to try again. I’d rather leave it at that.",
            "withdrawn": "I stopped early. The rest is between me and my mentor.",
            "recovery_review": "I need more time to get well. That’s all I’m saying.",
        }.get(state, fact["statement"])
    if close and state == "passed":
        if upbringing(speaker) == "kittypet":
            return "I passed! Can you believe it? I used to sit at the window and wonder what it was like out here."
        return {
            "quiet": "Come closer. I want to say it where it’s quiet. I passed.",
            "wry": "Quick, look at me. Do I look any different? I passed!",
            "blunt": "I passed! I knew I could. Well… I know that now.",
        }.get(voice, "I passed! I’ve been looking all over camp for you.")
    if close and state == "try_again":
        if upbringing(speaker) in ("loner", "rogue"):
            return "It used to be enough to find my own supper. Now there’s a whole Clan waiting to see how I do. I didn’t pass."
        if voice == "blunt":
            return "I didn’t pass. If one more cat tells me there’s always next time, I’ll bite something."
        return "I didn’t pass. Could you stay a bit? I don’t feel like facing the whole den yet."
    if close and state == "withdrawn":
        return "I stopped early. I’ve been trying to work out how to tell you all the way back."
    return fact["statement"]


def spoken(fact, speaker, listener, owner, *, tone="neutral"):
    """Render the verified account for these two cats without changing its record."""
    topic = fact.get("topic")
    if fact.get("kind") == "patrol" and fact.get("account") and listener is not None:
        from . import patrol_accounts

        if listener.moons < 6:
            return patrol_accounts.for_kit(fact, speaker, listener, owner)[0]
        if fact.get("chain"):
            source = fact["chain"][-1]
            if (fact.get("quoted_report") or {}).get("speaker") == source:
                return fact["account"]
            teller = owner.all_cats[source].name
            if tone == "close":
                return f"Come here. {teller} just told me what happened. " + fact["account"]
            return f"I heard this from {teller}. " + fact["account"]
        return patrol_accounts.spoken(fact, speaker, listener, owner)[0]
    if topic == "assessment_catch" and speaker is not None and listener is not None:
        return training_story(fact, speaker, listener, owner)
    if speaker is None or listener is None or topic not in ("nursery_birth", "congratulations"):
        return fact["statement"]
    from .litter_news import joined_names

    origin = fact["origin"]
    direct = fact["firsthand"]
    close = tone == "close"
    if topic == "nursery_birth":
        names = origin["names"]
        mother = names[origin["mother"]]
        own = speaker.ID == origin["mother"] and direct
        siblings = [names[i] for i in origin["members"] if i != listener.ID]
        if listener.ID in origin["members"]:
            young = joined_names(["you", *siblings])
            if own:
                return f"I still remember the day {young} were born."
            if direct:
                return f"I was with {mother} when {young} were born."
            return f"I heard a little about the day {young} were born."
        kits = joined_names(siblings)
        if not direct:
            return f"Did you hear? {mother} had {kits}." if close else f"I heard {mother} had {kits}."
        if own:
            if len(siblings) == 1:
                return f"I had my kit! I wanted you to hear the name from me. {kits}." if close else f"I had one kit, {kits}."
            return f"I had my kits! {kits}. I love saying their names." if close else f"I had my kits. Their names are {kits}."
        return f"I was there when {mother} had {kits}."
    if owner is None:
        return fact["statement"]
    first, second = origin["first"], origin["second"]
    if any(i not in owner.all_cats for i in (first, second)):
        return fact["statement"]
    if direct and speaker.ID in (first, second):
        other = second if first == speaker.ID else first
        pair = f"{owner.all_cats[other].name} and I"
    else:
        pair = f"{owner.all_cats[first].name} and {owner.all_cats[second].name}"
    subject = "me" if direct and speaker.ID == origin["subject"] else origin["name"]
    role = origin["role"]
    if role == "elder":
        occasion = "I retired" if subject == "me" else f"{subject} retired"
    else:
        article = "an" if role[0].lower() in "aeiou" else "a"
        occasion = ("I" if subject == "me" else subject) + f" became {article} {role}"
    if not direct:
        return f"I heard {pair} went over to say congratulations when {occasion}."
    if subject == "me":
        return f"{pair} came over to congratulate me when {occasion}."
    return f"When {occasion}, {pair} went to say congratulations."


def finish(pair, event, relation, log_before, game, chat):
    speaker, listener, fact = pair
    if not chat or chat not in event.text:
        return
    if not news.record_heard(speaker, listener, type(speaker), game, fact):
        return
    if game.clan.your_cat not in (speaker, listener):
        if fact["kind"] == "patrol":
            words = spoken(fact, speaker, listener, type(speaker), tone="close")
            news.remember_words(speaker, listener, game, fact, "intro", words, owner=type(speaker))
        game.cur_events_list.remove(event)
        relation.log[log_before:] = [
            "A conversation affected this relationship." for _ in relation.log[log_before:]
        ]
        return
    from .social_news_ui import _tone

    words = spoken(fact, speaker, listener, type(speaker), tone=_tone(speaker, listener))
    if not fact["firsthand"] and fact["kind"] != "patrol":
        words = words.removeprefix("I heard ")
        words = words[:1].upper() + words[1:] + " " + fact["source_text"]
    news.remember_words(speaker, listener, game, fact, "intro", words, owner=type(speaker))
    if speaker is game.clan.your_cat:
        line = f"You tell {listener.name}, “{words}”"
    else:
        line = f"{speaker.name} tells you, “{words}”"
    event.text = escape(line)
    # The relationship log can be read again after the player changes cats.
    patrol = fact["kind"] == "patrol"
    log_line = (f"{speaker.name} stopped to talk to {listener.name} after patrol." if patrol
                else f'{speaker.name} tells {listener.name}, “{words}”')
    relation.log[log_before:] = [
        text.replace(chat, log_line, 1) for text in relation.log[log_before:]
    ]
    if not patrol:
        event.cats_involved = list(dict.fromkeys([*event.cats_involved, *fact["actors"], *fact["chain"][-1:]]))
    fields = deepcopy(getattr(event, "_ww_event_unknown_fields", {}))
    key = birth_accounts.KEY if fact.get("topic") == "nursery_birth" else KEY
    fields[key] = dict(source=fact["uid"], speaker=speaker.ID, listener=listener.ID,
                       viewpoint=game.clan.your_cat.ID)
    event._ww_event_unknown_fields = fields
