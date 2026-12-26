"""Small things a Clanmate can bring up again, only with the other cat involved."""
from dialogue.voices import temperament, upbringing
from . import social_news
from .talk_facts import beginning


def after_a_dream(cat, stance, quiet, practiced):
    if stance == "hostile":
        return "I haven’t told anyone. Now leave me be."
    if stance == "guarded":
        return "Nobody else has heard a word from me. I’d rather leave it there."
    if practiced:
        return "Tuck that shoulder in. There, just like we practiced. Does it help when you’re asleep, too?"
    if quiet:
        if stance == "devoted":
            return "See that spot beside me? I’ve been keeping it warm for you. We can be quiet again."
        if temperament(cat) == "blunt":
            return "Move over. I liked sitting with you. Who says we have to talk?"
        return "I liked it when we sat together. Want to do that again?"
    if upbringing(cat) == "kittypet":
        return "My housefolk used to put a ticking thing by my bed. Sounded like a heartbeat. Would it help to sleep near someone?"
    if stance == "devoted":
        return "How’ve you been sleeping? My ears prick up every time I hear you stir."
    if temperament(cat) == "wry":
        return "Any better dreams? I had one about a vole the size of a badger. Woke up hungry."
    return "Did it come back? That dream you told me about."


def after_a_confidence(cat, row, stance):
    if stance == "hostile":
        return "Don’t. I wish I’d kept my mouth shut that day."
    if stance == "guarded":
        return "That thing I told you… it’s still between us, right?"
    if row["reply"] == "press":
        if temperament(cat) == "quiet":
            return "Last time I tried to talk, you kept asking for more. Could we just sit here today?"
        return "If I tell you something again, let me decide where to stop."
    if row["reply"] == "space":
        if stance in ("close", "devoted"):
            return "I wanted to be alone then. I don’t now. Will you stay a bit?"
        return "Thanks for letting me be. I needed a little time."
    if row.get("pledged") and stance in ("close", "devoted"):
        return "When you said you wouldn’t tell, I could finally get the words out. I don’t think I thanked you for that."
    if row["fact"]["sentiment"] == "uneasy":
        if temperament(cat) == "blunt":
            return "I hate admitting when I’m scared. You made it easier."
        if stance == "devoted":
            return "I nearly lost my nerve. Then you offered to sit with me, and I could breathe again."
        return "I’m glad you stayed. I didn’t want to be on my own just then."
    if stance == "devoted":
        return "You know who else I can count on? You. In case I’ve never said it."
    return "I’ve been thinking. It’s odd how much easier it is to tell you I’m fond of someone than to tell them."


def after_camp_moment(memory, stance, cat):
    topic, warm = memory["topic"], memory["warm"]
    if stance in ("hostile", "guarded"):
        return "I know you were there. I’d rather not talk about it just now."
    lines = {
        "company": ("I did enjoy that time sorting the bedding. Funny how a little work goes quicker when you have company.",
                    "I was out of sorts while we were changing the bedding. I’m trying to be a little more patient."),
        "grooming": ("It felt good to sit and groom for a while. I don't always get the chance to slow down.",
                     "Some days I just want a little room to myself. I think you saw one of them."),
        "stories": ("It was nice talking about what camp used to be like. Hard to imagine how much can change in a few moons.",
                    "Camp has changed a lot. I'd rather talk about it when there's a little more time."),
        "rivalry": ("I'm glad we found room to share that spot. It's easier when we can both be comfortable.",
                    "About that argument you saw… I still need a bit of space before I can settle it."),
        "competition": ("A little competition can be fun. I think we've both learned a few things from each other.",
                        "I wish we could get through our duties without comparing ourselves all the time."),
        "mentor": ("You saw us practising in the clearing, didn’t you? A little encouragement makes a difference.",
                   "That practice in the clearing was harder than it looked. I’ve been thinking about how to approach it next time."),
        "herbs": ("You saw us working with the dried leaves? Small differences can be surprisingly important.",
                  "Those dried leaves were giving us some trouble the other day. We'll have another go at it."),
        "peer": ("It felt good to talk through some of the things we've learned. There's always more to discover, even after training ends.",
                 "We weren't quite seeing eye to eye. Sometimes it's hard to explain how you do something without showing it."),
        "family": ("It felt good to have a quiet moment with family. Camp is so busy most of the time.",
                   "I know you saw how things went near the den. Sometimes even family needs a little space."),
        "mates": ("Our nest feels much better now. I hadn’t realised how much bedding we needed.",
                  "I know you saw us fussing over the nest. There’s a little tension at home at the moment."),
        "friendship": ("It's been good finding time for each other. I hope we keep doing it.",
                       "Things have felt a little strained between us lately. I wish we could talk it through."),
        "courtship": ("I enjoyed our time together. I'm glad we got a chance to talk.",
                      "That was a rather awkward conversation. I think we both need a little time."),
        "mate_company": ("I liked finding a quiet moment together before our duties caught up with us.",
                         "It's difficult to find time for each other lately. I hope the next week is easier."),
        "strained_mates": ("I'm glad there was a chance to talk. We're still figuring things out.",
                           "I would rather keep that conversation private for now."),
        "parent_kit": ("Even little things can mean so much to a kit. I'm glad we had that time.",
                       "I think more patience would have done us both some good."),
        "former_mentor": ("It brought back memories of our training. Those early lessons stay with a cat for years.",
                          "It feels strange revisiting old training when so much has changed."),
        "healer_company": ("It was good to have some help in the den. Sometimes we forget to check on each other.",
                           "There is so much to do in the den. We were both exhausted."),
        "nursery": ("That game with the moss ball was such fun. I hope we get to play it again.",
                    "I wish the moss-ball game hadn’t ended in a quarrel."),
        "ambition": ("I've been thinking about that conversation in the clearing. A Clan needs cats who are willing to do the little jobs, too.",
                     "It's hard to know when a cat is ready for more responsibility. Sometimes it takes a while."),
        "care": ("It meant a lot to have some company while there was time to rest.",
                 "I’ve been thinking about that visit. A little quiet can be as useful as a conversation."),
    }
    if topic == "ambition" and cat.ID == memory["actors"][0]:
        return ("I want to show the Clan what I can do. Even the small jobs are a chance to prove myself."
                if warm else "I've been thinking about what was said in the clearing. It's hard to be patient when you want to prove yourself.")
    if topic == "competition" and memory["stage"] == 2 and warm:
        contest = memory.get("competition", {})
        if isinstance(contest, dict) and "scores" in contest:
            if contest.get("winner") is None:
                return "Did you see how close that was? Neither of us was willing to call it a win."
            if contest["winner"] == cat.ID:
                return "I'm rather pleased with how that went. It was more of a challenge than I expected."
            return "I think I know what I'd do differently next time. They certainly gave me something to practise."
    return lines.get(topic, ("I remember that moment.", "I would rather leave that for now."))[0 if warm else 1]


def camp_memories(cat, player, now):
    from .camp_life import KIND, STORIES
    from .personal_history import witnesses

    mine, theirs = beginning(player).get("brook_life_events", []), beginning(cat).get("brook_life_events", [])
    if not isinstance(mine, list) or not isinstance(theirs, list):
        return []
    shared = {row["key"]: row for row in theirs if isinstance(row, dict) and row.get("kind") == KIND and isinstance(row.get("key"), str)}
    result = []
    for row in reversed(mine):
        if not isinstance(row, dict) or row.get("kind") != KIND or not isinstance(row.get("key"), str) or row != shared.get(row["key"]):
            continue
        details = row.get("details", {})
        if not isinstance(details, dict):
            continue
        when, topic = details.get("tick"), details.get("topic")
        actors = details.get("actors")
        if (type(when) is int and 1 <= now - when <= 4 and isinstance(topic, str) and topic in STORIES
                and type(details.get("warm")) is bool and isinstance(details.get("thread"), str)
                and type(details.get("stage")) is int and 0 <= details["stage"] < len(STORIES[topic])
                and isinstance(actors, list) and len(actors) in (2, 3) and cat.ID in actors and len(set(actors)) == len(actors)
                and player.ID in witnesses(row) and cat.ID in witnesses(row)):
            result.append(details)
    return result


def shared_hunts(cat, player, game, now):
    from . import hunting_log

    try:
        rows = hunting_log.read(game.clan, now)["records"]
    except ValueError:
        return []
    return [row for row in reversed(rows) if row["store"] == hunting_log.key(game)
            and 1 <= now - row["tick"] <= 4 and {cat.ID, player.ID} <= set(row["cats"])]


def clinic_memories(cat, player, game, now):
    from .personal_history import witnesses

    mine, theirs = beginning(player).get("brook_life_events", []), beginning(cat).get("brook_life_events", [])
    if not isinstance(mine, list) or not isinstance(theirs, list):
        return []
    shared = {row["key"]: row for row in theirs if isinstance(row, dict) and row.get("kind") == "Patient check-in"
              and isinstance(row.get("key"), str)}
    result = []
    for row in reversed(mine):
        if not isinstance(row, dict) or row.get("kind") != "Patient check-in" or not isinstance(row.get("key"), str) or row != shared.get(row["key"]):
            continue
        details = row.get("details")
        if not isinstance(details, dict) or type(details.get("ww_tick")) is not int or not 1 <= now - details["ww_tick"] <= 4:
            continue
        crew, patient = details.get("crew"), details.get("patient")
        if (not isinstance(crew, list) or not isinstance(patient, str) or not isinstance(details.get("followups"), list)
                or not {cat.ID, player.ID} <= set(witnesses(row))):
            continue
        if (patient == cat.ID and player.ID in crew) or (patient == player.ID and cat.ID in crew):
            result.append(dict(details, key=row["key"]))
    return result


def after_clinic(memory, cat, stance):
    if stance in ("hostile", "guarded"):
        return "I remember the check in the medicine den. I'd rather leave it there for now."
    if memory["patient"] == cat.ID:
        if any(row.get("status") == "resolved" for row in memory["followups"] if isinstance(row, dict)):
            return "Thank you for checking on me even after I was feeling better. It meant a lot."
        return "I remember you coming to check on me. I'm glad you took the time."
    return "How have you been feeling since we checked on you? I've been wondering how you're getting on."


def faith_memory(cat, player, now):
    from .faith_reflections import KEY
    from .personal_history import witnesses

    rows = beginning(player).get(KEY, [])
    if not isinstance(rows, list):
        return None
    mine = beginning(player).get("brook_life_events", [])
    theirs = beginning(cat).get("brook_life_events", [])
    if not isinstance(mine, list) or not isinstance(theirs, list):
        return None
    for row in reversed(rows):
        if (not isinstance(row, dict) or row.get("speaker") != cat.ID or type(row.get("tick")) is not int
                or not 1 <= now - row["tick"] <= 4 or row.get("answer") not in ("stars", "uncertain", "own")):
            continue
        key = f"faith-reflection:{player.ID}:{row['tick']}"
        memory = next((item for item in reversed(mine) if isinstance(item, dict) and item.get("key") == key
                       and item.get("kind") == "Reflection on faith" and {cat.ID, player.ID} <= set(witnesses(item))), None)
        if memory is not None and memory in theirs:
            return row
    return None


def follow_up(cat, player, game, stance, recent, *, include_vigil=False):
    """Pick up one recent thread. A new conversation must wait at least one week."""
    now = social_news.tick(game)
    world = str(game.clan.name)
    mine, theirs = beginning(player), beginning(cat)
    candidates = []

    def add(kind, when, line):
        if type(when) is int and 1 <= now - when <= 4:
            key = f"remember.{kind}.{when}"
            if key not in recent:
                candidates.append((when, key, line))

    enabled = getattr(getattr(game, "_wilder_worlds_runtime", None), "selected", ())
    if "echoes-and-embers" in enabled:
        dream, response = mine.get("ww_waking"), theirs.get("ww_private_practice")
        if (isinstance(dream, dict) and isinstance(response, dict)
                and dream.get("world") == world and dream.get("cat") == player.ID
                and dream.get("listener") == cat.ID and response.get("cat") == player.ID
                and response.get("topic") == "bad dream"
                and dream.get("answer") in ("listen", "practice")
                and type(dream.get("week")) is int and type(response.get("week")) is int
                and dream["week"] <= response["week"] <= dream["week"] + 4
                and response.get("practiced") is (dream["answer"] == "practice")):
            add("dream", response["week"], after_a_dream(
                cat, stance, dream.get("sat_quietly"), response["practiced"]))

    for row in reversed((social_news.ledger(cat) or {}).get("talks", [])):
        fact = row.get("fact")
        if (row.get("speaker") == cat.ID and row.get("listener") == player.ID
                and row.get("reply") in ("support", "space", "press") and row.get("id")
                and isinstance(fact, dict) and fact.get("world") == world
                and fact.get("private") is True and fact.get("kind") == "confidence"
                and fact.get("sentiment") in ("uneasy", "rely")
                and type(row.get("tick")) is int and 1 <= now - row["tick"] <= 4
                and social_news.memory(player, row["id"]) == row):
            add("confidence", row["tick"], after_a_confidence(cat, row, stance))
            break

    if not include_vigil:
        reflection = faith_memory(cat, player, now)
        if reflection and stance not in ("hostile", "guarded"):
            line = {"stars": "When we talked about StarClan, you said you wanted to believe the ancestors were listening. Has that brought you any comfort lately?",
                    "uncertain": "I remember our talk about the ancestors. You were still making up your mind. How have you been feeling about it?",
                    "own": "I've been thinking about our talk about the ancestors. I respect that you want to make your own choices."}[reflection["answer"]]
            add("faith", reflection["tick"], line)
        for memory in clinic_memories(cat, player, game, now):
            add("clinic." + memory["key"], memory["ww_tick"], after_clinic(memory, cat, stance))
        for memory in camp_memories(cat, player, now):
            add("camp." + memory["thread"] + "." + str(memory["stage"]), memory["tick"],
                after_camp_moment(memory, stance, cat))
        if stance in ("friendly", "close", "devoted", "respectful"):
            for receipt in shared_hunts(cat, player, game, now):
                kind = "hunt." + str(receipt["id"])
                key = f"remember.{kind}.{receipt['tick']}"
                if key in recent and now - receipt["tick"] >= 2:
                    add(kind + ".again", receipt["tick"], "I’ve been thinking about our hunt. I’d be glad to go out with you again when we have the chance.")
                else:
                    line = ("I was pleased with what we brought back from that hunt together. The fresh-kill pile looked a little better when we got home."
                            if receipt["success"] else "That hunt didn’t go quite as we planned, but at least we managed to bring something back together.")
                    add(kind, receipt["tick"], line)
                break

    if include_vigil and not candidates and stance in ("close", "devoted") and "ww_warrior_vigil" in mine:
        from .warrior_vigils import read
        from .hearing_jurisdiction import current_group
        from dialogue.voices import confiding

        try:
            vigil = read(player, game)
        except ValueError:
            return None
        if (vigil and not vigil.get("discussed_with") and vigil["state"] == "completed" and vigil.get("ceremony_tick") is not None
                and vigil["ceremony_tick"] <= vigil["completed_tick"]
                and vigil["group"] == current_group(player, game.clan) == current_group(cat, game.clan)
                and str(player.status.rank) == "warrior" and cat.moons >= 12
                and confiding(player, cat)):
            if upbringing(cat) == "kittypet":
                line = "My housefolk tried three names on me before one stuck. Did yours feel like it fit by the end of your vigil?"
            elif temperament(cat) == "wry":
                line = "How long was it before you tried out your new name? Tell me you at least waited till your vigil was over."
            elif temperament(cat) == "blunt":
                line = "Be honest. Did you spend half your vigil saying your new name in your head?"
            elif stance == "devoted":
                line = "y_c. I like saying it. What was it like, sitting out there all night with a brand-new name?"
            else:
                line = "Once the Clan went quiet and you were out there on watch… did you feel like a warrior?"
            add("vigil", vigil["completed_tick"], line)

    if candidates:
        _, key, text = max(candidates)
        return key, text
