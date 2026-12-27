from copy import deepcopy

from . import outing_memories, patrol_conversations, rival_talk
from .services import history_beginning, rank


KEY = "ww_personal_friend_stories"
ACTIONS = {
    **patrol_conversations.ACTIONS,
    **outing_memories.ACTIONS,
    "story_tip": "Try a different approach",
    "story_repeat": "Keep our tradition",
    "story_retire": "Let the tradition end",
    "story_listen": "Listen to them",
    "story_encourage": "Offer encouragement",
    "story_company": "Promise to sit together again",
    "story_joke": "Promise another playful moment",
    "story_checkin": "Promise to check on them",
    "story_mate_repair": "Promise to check in and listen",
    "story_mate_space": "Ask for a little space",
    "story_mate_dismiss": "Tell them they are worrying too much",
    "story_mate_date": "Promise to arrange a date",
    "story_mate_honest": "Talk honestly about your feelings",
    "story_parent_pride": "Share their pride",
    "story_parent_worry": "Talk about your worries together",
    "story_parent_support": "Discuss how to support your kit",
    "story_parent_dismiss": "Brush off their concerns",
    "story_patrol_plan": "Promise another patrol next week",
    "story_patrol_reflect": "Talk about what happened",
    "story_patrol_thanks": "Thank them for being there",
    "story_rival_listen": "Hear them out",
    "story_rival_apology": "Apologize for your part in the disagreement",
    "story_rival_space": "Agree to give each other space",
    "story_rival_pushback": "Stand your ground",
    "story_rival_truce": "Call a patrol truce for three moons",
}
PROMISES = {
    "story_company": "quick_company",
    "story_joke": "quick_joke",
    "story_checkin": "quick_checkin",
    "story_mate_repair": "quick_checkin",
    "story_mate_date": "date",
}
MATE_STORIES = ("mate_rift", "mate_date", "mate_parenthood")
PARENT_CHOICES = ("story_parent_pride", "story_parent_worry", "story_parent_support", "story_parent_dismiss")


STORY_VOICES = {
    "recovery_open": (
        "I can hear everyone coming and going from here. Would you stay a little while and tell me what I’ve missed?",
        "I’m tired of everyone asking about my {condition}. Let’s talk about something else. Got a moment?",
        "I know every twig in this nest by name. Please tell me you’ve got some gossip.",
    ),
    "recovery_wait": (
        "I thought I’d be up by now. It’s easier when you’re here.",
        "My paws itch to get out of this nest. How’s everyone managing without me?",
        "I’ve tried lying on both sides. Any other suggestions?",
    ),
    "recovery_done": (
        "I looked for you as soon as I got up. I wanted to thank you for sitting with me.",
        "I’m back on my paws. You helped me through the worst of it, and I won’t forget that.",
        "I’m on my paws again! Come on, you’ve spent enough time beside my nest.",
    ),
    "training_open": (
        "Do you ever wish you could have a whole lesson over again? I can’t stop thinking about my last one.",
        "I got something wrong in training. Can I show you what I did?",
        "Promise you’ll let me get to the end before you laugh? It’s about my last lesson.",
    ),
    "training_wait": (
        "I haven’t been able to try again yet. I’ve been going over what we talked about.",
        "I haven’t had another chance yet. Will you watch when I try it?",
        "I’ve got it down perfectly in my head. Now I just need a chance to prove it.",
    ),
    "training_failed": (
        "I tried again. I thought I had it this time, too.",
        "I keep making the same mistake. What am I missing?",
        "You know that bit I was worried about? Turns out I was right to worry.",
    ),
    "training_done": (
        "I got it right! You’re the first cat I wanted to tell.",
        "I did it. Come and see if you don’t believe me!",
        "Guess who finally remembered what to do with all four paws at once? I did it!",
    ),
    "friend_open": (
        "I miss sharing prey with you. Could we spend a little time together when you’re free?",
        "I’ve barely seen you lately. When can I have you to myself for a bit?",
        "I know what the back of your head looks like. Any chance I could see the front of it for a while?",
    ),
    "friend_wait": (
        "I kept saving you a spot beside me. Do you still want to get together?",
        "I missed you. Let’s pick a time we can both manage.",
        "If we both sit down right now, do you think anyone will notice we’re free?",
    ),
    "friend_done": (
        "I’d forgotten how easy it is to talk to you. Can we do that again?",
        "I needed that. Next time, come and find me sooner.",
        "My jaw still aches from talking. Your turn to do most of it next time.",
    ),
    "mate_date_open": (
        "Would you walk with me somewhere quiet? I miss having you to myself for a little while.",
        "Come for a walk with me. I miss you, and half the Clan can hear us here.",
        "I’ve thought of somewhere we could go. The best part? There’s only room for two.",
    ),
    "mate_date_wait": (
        "I still want some time alone with you. When do you think we could slip away?",
        "We never got our time alone. I don’t want to wait another moon for it.",
        "Should I start lining up with the dawn patrol just to get a little time with you?",
    ),
    "mate_date_done": (
        "I almost asked you to stay a little longer. I wish I had.",
        "I want more time like that with you. Just us.",
        "Next time you’re taking the long way back with me. We got home far too soon.",
    ),
    "rift_wait": (
        "I keep thinking of things I should’ve said to you. Could we try again?",
        "I’m still angry. I’d rather you heard why from me.",
        "I miss being able to laugh with you without wondering whether we’re both upset.",
    ),
    "rift_done": (
        "I didn’t know if you’d come back. I’m glad you did.",
        "You listened. I’m sorry it took me so long to do the same.",
        "I nearly made a joke just then. It’s been a while since I felt I could.",
    ),
    "patrol_danger": (
        "When I think about that {purpose}, all I can remember is looking around for you. I was so glad to see you.",
        "That {purpose} got dangerous. I’m glad I had a cat I could rely on beside me.",
        "I don’t think I’ll forget that {purpose} in a hurry. I’m just glad we’re both here to talk about it.",
    ),
    "patrol_success": (
        "I enjoyed our {purpose}. It felt good knowing you were there with me.",
        "We made a good team on that {purpose}. I’d work with you again.",
        "That {purpose} went remarkably well, considering we had to put up with each other the whole time.",
    ),
    "patrol_failure": (
        "I’m still thinking about what happened on that {purpose}. Do you have time to talk through it?",
        "That {purpose} didn’t go according to plan. I’d like to talk about what we could do differently.",
        "I’d like to go over that {purpose} before we make exactly the same mistakes next time.",
    ),
}


LATER_VOICES = {
    "recovery_wait": (
        "I’m beginning to wonder how long this will take. Could you keep me company again?",
        "I'm trying to be sensible about resting, but I’m ready to be doing something useful again.",
        "At this rate I'll know every detail of everyone’s patrols before I can go on one myself.",
        "I’m still recovering. I’m grateful you’ve kept coming to see me through all of this.",
    ),
    "training_wait": (
        "I keep hoping my mentor will give me another chance to try. I’ll tell you how it goes when they do.",
        "I’m going to ask for another chance to practise when I can. I’m not letting one lesson beat me.",
        "I’ve got some catching up to do. At least I haven’t forgotten which lesson gave me trouble.",
        "I haven’t retried the lesson yet, but I’ve been thinking about what I might change next time.",
    ),
    "training_failed": (
        "It still hasn’t clicked for me. I’m glad I have someone I can admit that to.",
        "I need more practice, obviously. I’m going to keep trying, even if it takes a while.",
        "Another lesson, another collection of mistakes. At least I’ve got plenty to learn from.",
        "I’m still struggling with the lesson. Talking to you has helped me keep trying.",
    ),
    "friend_wait": (
        "I’d still like to make time for you. We don’t have to plan anything elaborate.",
        "Let’s pick something simple when we finally get the chance. I still want to spend time together.",
        "Perhaps we should start with something that doesn’t require us to be good at planning. Sharing prey, maybe?",
        "I haven’t forgotten our promise. Even a little time together would be nice.",
    ),
    "mate_date_wait": (
        "I don’t need a long outing. I’d just like to be alone with you for a little while.",
        "We could make it a short date if time is the trouble. I still want to go.",
        "I’d settle for the shortest date in Clan history, as long as it was with you.",
        "I still want to go somewhere together, even if it’s only for a brief walk.",
    ),
    "rift_wait": (
        "I know it takes time to feel safe with someone again. I hope we can keep trying.",
        "I don’t want to keep having the same argument. We need to make an effort when we’re together.",
        "I’d rather have an awkward honest talk with you than keep tiptoeing around each other.",
        "I still feel some distance between us. I hope we can work on it together.",
    ),
}


# The longest stories can run for five visits. Give the last two visits
# their own lines even when the original problem still hasn't been resolved.
RETURN_VISITS = {
    "recovery_wait": (
        "Would you tell me about your day first? I’m tired of talking about how I feel.",
        "Everyone keeps asking when I’ll be ready. I wish I knew what to tell them.",
        "If one more cat tells me to get some rest, I might start giving the orders myself.",
        "I miss being part of things. Can you stay and tell me what I’ve missed?",
    ),
    "training_wait": (
        "I’ve been going over it in my head. Can I show you what I mean?",
        "I know what I want to try next. I just need the chance.",
        "I’ve had the perfect lesson in my dreams. Now I need one while I’m awake.",
        "I’m still waiting for another try. Do you have time to go over it with me?",
    ),
    "training_failed": (
        "I thought I had it this time. Will you listen while I work out what went wrong?",
        "I got it wrong again. I’d like another pair of eyes on this.",
        "I can certainly show you how to get it wrong. I’ve had plenty of practice.",
        "It went badly again. How did you get past the things you found difficult?",
    ),
    "friend_wait": (
        "I nearly came to find you earlier. I wasn’t sure whether you still wanted company.",
        "You said we’d make time for each other. When are we doing it?",
        "Should I put us on the patrol list together just to get a word with you?",
        "I still want to spend time together. Do you think we can manage it soon?",
    ),
    "mate_date_wait": (
        "I keep looking for you when the patrols come in. I miss having you to myself.",
        "Let’s pick a time for that date. I don’t want to keep putting it off.",
        "I’m beginning to envy the cats who get to go on patrol with you. How about that date?",
        "I keep thinking about that date we planned. Are you still looking forward to it?",
    ),
    "rift_wait": (
        "I’m trying to find the right words. Will you sit with me while I do?",
        "I need to know whether we both still want to put this right.",
        "I had a whole speech ready. Then I saw you and forgot everything except how much I miss you.",
        "I still feel as though I have to guess what you’re thinking. Can we talk about it?",
    ),
}


LAST_VISIT = {
    "recovery_wait": (
        "Some days I’d rather sleep through it all. Today I’m glad I stayed awake to see you.",
        "I’m going to need a little more time. I’m getting better at saying that.",
        "I think I know your pawsteps better than my own by now. Come on in.",
        "It’s been a long time since I felt like myself. Your visits help.",
    ),
    "training_wait": (
        "When I finally get another try, I’ll remember what we talked about.",
        "I’m asking my mentor for another lesson. I’ve waited long enough.",
        "I could probably recite that lesson in my sleep by now. I’d rather try it for real.",
        "I hope I get another chance soon. Thanks for hearing me out.",
    ),
    "training_failed": (
        "It went wrong again. At least this time I know where to start.",
        "I need to try a different way. Doing the same thing over and over isn’t helping.",
        "Another lesson, another fine mess. I could use a friendly face.",
        "I’m still struggling, but I haven’t given up. I wanted you to know.",
    ),
    "rift_wait": (
        "I wish I could curl up beside you as easily as I used to.",
        "Things still feel wrong between us. Tell me what you want, even if it hurts.",
        "Funny how close we can sit and still feel so far apart, isn’t it?",
        "We’ve talked about this a lot. I still want to find our way back to each other.",
    ),
}


PATROL_RECOLLECTIONS = {
    "patrol_danger": (
        "I keep waking up just before we get home from that {purpose}. Does it ever come back to you?",
        "I was scared on that {purpose}. I want to know what you saw.",
        "I’m fond of you, but I’d be quite happy never to repeat that {purpose}. Are you all right?",
        "I had to look back and make sure you were still with me on that {purpose}. How are you feeling?",
    ),
    "patrol_success": (
        "I liked how little we had to say on that {purpose}. You always seemed to know where I’d be.",
        "That {purpose} went well. What would you do the same way next time?",
        "I could get used to looking as clever as we did on that {purpose}. Care to take some credit?",
        "What was your favourite part of that {purpose}? I’ve been wanting to ask you.",
    ),
    "patrol_failure": (
        "I keep going over that {purpose} in my head. Did I miss something?",
        "Where do you think we went wrong on that {purpose}? I want us to get it right next time.",
        "I’ve thought of six ways to fix that {purpose}, all of them a little late. Want to hear them?",
        "That {purpose} didn’t go according to plan. Could we talk it over before we go out again?",
    ),
}


def spoken(other, situation, fallback, *, stage=0, **details):
    from dialogue.voices import temperament

    style = temperament(other)
    voice = {"quiet": 0, "blunt": 1, "wry": 2}.get(style)
    slot = 3 if voice is None else voice
    if stage > 0 and situation in PATROL_RECOLLECTIONS:
        return f'“{PATROL_RECOLLECTIONS[situation][slot].format(**details)}”'
    if stage >= 3 and situation in RETURN_VISITS:
        # A fifth conversation can be the last chance to check in.
        if stage == 4 and situation in LAST_VISIT:
            return f'“{LAST_VISIT[situation][slot]}”'
        return f'“{RETURN_VISITS[situation][slot]}”'
    if stage == 2 and situation in LATER_VOICES:
        return f'“{LATER_VOICES[situation][slot].format(**details)}”'
    if voice is None:
        return fallback
    return f'“{STORY_VOICES[situation][voice].format(**details)}”'


def shared_child(actor, other, identifier):
    from .affectionate_gifts import public_parents

    child = actor.fetch_cat(identifier)
    if (child is None or child.dead or child.faded or child.status.is_outsider
            or child.status.group_ID != actor.status.group_ID
            or not {actor.ID, other.ID} <= public_parents(child)):
        return None
    return child


def parenthood_topic(child):
    if rank(child) == "kitten" and child.moons >= 5:
        return "nursery"
    if child.status.rank.is_any_apprentice_rank():
        if child.moons <= 7:
            return "first_training"
        if 11 <= child.moons <= 13:
            return "graduation"
    if 12 <= child.moons <= 13 and rank(child) in ("warrior", "medicine cat", "mediator", "queen"):
        return "grown"
    return None


def read(actor, other):
    row = (actor.history.beginning or {}).get(KEY, {}).get(other.ID)
    return (row if isinstance(row, dict) and row.get("actor") == actor.ID
            and row.get("kind") in ("recovery", "training", "friendship", "patrol", "rivalry", *MATE_STORIES)
            and type(row.get("stage")) is int and type(row.get("next_tick")) is int
            and type(row.get("last_tick")) is int else None)


def conditions(cat):
    return {name for entries in (cat.injuries, cat.illnesses)
            for name, data in entries.items()
            if data.get("revealed", True) and name not in ("pregnant", "recovering from birth", "grief stricken")}


def lesson(cat):
    row = (cat.history.beginning or {}).get("training_hollow")
    if (isinstance(row, dict) and type(row.get("week_tick")) is int
            and type(row.get("exercise_success")) is bool):
        return row
    return {}


# Each pair follows the exercise order in the training hollow.
PRACTICE = {
    "Sparring": (
        ("blocking", "I got my paw up before the blow landed", "Watch the shoulder. The paw moves last."),
        ("countering", "I waited for an opening before I struck back", "Wait for the other paw to touch the ground."),
    ),
    "Footwork": (
        ("turning", "I made the turn without crossing my paws", "Walk the turn once before you try it at a run."),
        ("sidestepping", "I stepped sideways and landed ready to spring", "Try a smaller step. See where your weight falls."),
    ),
    "Ambush": (
        ("choosing cover", "I got into cover without stirring a single leaf", "Look for a gap you can slip through without brushing the stems."),
        ("hiding my shadow", "I kept my shadow behind the trunk this time", "Watch the ground in front of you. Is your shadow getting there first?"),
    ),
    "Brawling": (
        ("breaking a hold", "I twisted free before I was pinned", "Try turning towards the gap instead of pulling straight back."),
        ("keeping my footing", "I stayed on my paws through the feint", "Set your hind paws a little wider apart."),
    ),
    "Climbing": (
        ("testing the bark", "I tested the bark before I put my weight on it", "Give the bark a little tug while both hind paws are steady."),
        ("landing", "I picked out a low branch to land on before I jumped", "Choose the landing first. You can always start lower."),
    ),
}


def exercise(record):
    focus, index = record.get("focus"), record.get("exercise")
    if isinstance(focus, str) and focus in PRACTICE and type(index) is int and index in (0, 1):
        return PRACTICE[focus][index]


def practice_report(row, current, other):
    from dialogue.voices import temperament

    task, detail, _ = exercise(row)
    new = (current.get("week_tick", -1) > row["source_tick"] and not current.get("demonstration")
           and exercise(current) == exercise(row))
    row["resolved"] = new and current["exercise_success"]
    if not new:
        return (f"“I keep going over the bit about {task}. Would you go through it with me?”" if row["stage"] % 2
                else f"“Next time we work on {task}, I want to try something different.”")
    row["source_tick"] = current["week_tick"]
    quiet = temperament(other) == "quiet"
    if row["resolved"]:
        if row.get("advice"):
            return f"“Remember what you told me? {detail}. I wanted you to know.”"
        return f"“{detail}. Did I tell you that yet?”" if quiet else f"“Guess what! {detail}!”"
    return (f"“It’s still {task}. Can I show you what keeps going wrong?”" if quiet
            else f"“I could practise {task} all moon and still get it wrong. What am I missing?”")


def shared_patrols(actor, owner, game):
    from . import social_news

    now = social_news.tick(game)
    result = {}
    for fact in social_news.report_facts(actor, owner, game):
        if not fact["firsthand"] or not 0 <= now - fact["tick"] <= 4 or actor.ID not in fact["witnesses"]:
            continue
        uid = fact["origin"]["record"]
        public = game.clan._ww_journal.records[uid]["patrol"]["public_report"]
        if (public["path"] == "decline" or public["success"] is None or public.get("fallen")
                or public["effects"].get("dead_cats") or public["effects"].get("lost_cats")):
            continue
        purpose = next((kind for kind in ("hunting", "border", "training", "med", "herb_gathering")
                        if kind in public["patrol_types"]), "patrol")
        if purpose in ("med", "herb_gathering"):
            purpose = "herb-gathering"
        outcome = "danger" if public.get("returned_injured") or public.get("predator_reports") else "success" if public["success"] else "failure"
        row = dict(id=uid, tick=fact["tick"], purpose=purpose, outcome=outcome)
        if purpose == "hunting":
            row.update(quarry=patrol_conversations.hunting_topic(public), pair=len(public.get("participants", ())) == 2)
        for identifier in fact["witnesses"]:
            if identifier != actor.ID:
                result.setdefault(identifier, []).append(row)
    return result


def patrol_words(row):
    purpose = row["purpose"] + " patrol" if row["purpose"] != "patrol" else "outing"
    if row["outcome"] == "danger":
        return f"“I keep thinking about that {purpose}. I'm glad we managed to come back together.”"
    if row["outcome"] == "success":
        return f"“That {purpose} went rather well, didn't it? I liked having you beside me.”"
    return f"“That {purpose} didn't turn out the way we hoped. I've been thinking about it. Want to talk?”"


def rival(actor, other):
    from .mate_time import mates

    edge = other.relationships.get(actor.ID)
    return (not mates(actor, other) and edge is not None and bool(edge.log)
            and min(edge.like, edge.trust) <= -15)


def appointment(row):
    """Only promises with an agreed meeting date wait for an actual opening."""
    return (row["kind"] == "rivalry" and bool(row.get("truce"))
            or row["kind"] == "friendship" and bool(row.get("tradition")))


def can_repeat(actor, other):
    from .mate_time import mates

    edge = other.relationships.get(actor.ID)
    return edge is not None and min(edge.like, edge.trust) >= 10 and not mates(actor, other)


def tradition_question(other, row, late):
    from dialogue.voices import temperament

    joke = row["tradition"] == "quick_joke"
    if late:
        return ("“It’s been ages since we traded stories. Think you can keep a straight face?”" if joke else
                "“I’ve missed our quiet spells together. Do you have a moment now?”")
    turn = row["stage"] % 4
    if turn == 0:
        return ("“A whole moon to practise my mouse voice. You’re going to laugh.”" if joke else
                "“It’s our day again. Can I have the warm side this time?”")
    if turn == 1:
        return ("“I’ve got a riddle for you. No laughing until I finish.”" if joke else
                "“Let’s see who can hear the faintest sound this time. Close your eyes.”")
    if turn == 3:
        return ("“I bet I can make you laugh without saying a word. Ready?”" if joke else
                "“I’ve been looking forward to this all moon. Come sit by me?”")
    questions = {
        "quiet": ("“Want to try making each other laugh? Just us, though.”",
                  "“I’ve run out of things to say today. Can we sit together anyway?”"),
        "blunt": ("“Your turn. Make me laugh. You’ve had a whole moon to think of something.”",
                  "“I’m done talking for a while. Want to keep me company?”"),
        "wry": ("“One moon to come up with a story. First one to laugh loses. Ready?”",
                "“I’ve saved you a spot. It’s just the size of your tail. We can squeeze.”"),
        "plain": ("“Your turn to make me laugh. I’ve been saving my best story all moon.”",
                  "“It’s been a moon already. Shall we find a quiet spot again?”"),
    }
    return questions[temperament(other)][0 if joke else 1]


def tradition_visit(other, row, *, isolated=False):
    name = other.name
    turn = row["stage"] % 4
    if row["promise"] == "quick_joke":
        if turn == 0:
            moment = f"“Help!” squeaks {name}. “A cat!” You look around. “Where?” The mouse voice dissolves into wheezes."
        elif turn == 1:
            moment = f"“What has four paws and no sense?” asks {name}. You stare pointedly at their paws. “That wasn’t the answer!”"
        elif turn == 3:
            moment = f"{name} flattens both ears and does a perfect impression of a frog swallowing a bee. You last two heartbeats."
        else:
            moment = (f"“So the mouse asks to join the Clan,” you begin. “Oh, good,” {name} interrupts. "
                      "“We need someone to teach us how to hunt.” Neither of you gets any further.")
    elif isolated:
        moment = (
            f"{name} blinks slowly at you through a gap in the brambles. You blink back. Neither of you needs to say a word.",
            f"A beetle climbs the thorn between you. You and {name} watch it get all the way to the tip and turn around.",
            f"You twitch one ear. Across the gap, {name} copies you. It takes three tries to get both ears going together.",
            f"You can just make out the tips of {name}’s ears above the brambles. Every so often one turns your way.",
        )[turn]
    elif turn == 0:
        moment = f"You tuck your tail around {name}’s paws. They fold theirs over yours. Now you both have the warm side."
    elif turn == 1:
        moment = f"You listen for the smallest sound in camp. A beetle’s steps almost win, until {name} whispers, “Your whiskers.”"
    elif turn == 3:
        moment = f"You lean against {name}. A soft purr starts up. After a while you realise it’s yours."
    else:
        moment = (f"{name} nudges a tiny scrap of moss toward you. You bat it back. "
                  "It travels between your paws for a long time without a single word.")
    return f'{moment} “Same time next moon?”'


def unfinished(row, now):
    if not row or row.get("closed"):
        return False
    if appointment(row):
        return row.get("reminder_tick", now) >= now
    return now <= row["next_tick"] + 4


def offered(actor, other, story, now):
    # Count only specific invitations that made it into Requests. Leave the
    # truce's end date alone, even if the conversation happens much later.
    if story["kind"] == "outing":
        outing_memories.read(actor, other)["offered"] = now
        return
    if not appointment(story):
        return
    prior = read(actor, other)
    if not prior or "reminder_tick" in prior:
        return
    if "first_offer_tick" in prior and now < prior["first_offer_tick"] + 4:
        return
    key = "reminder_tick" if "first_offer_tick" in prior else "first_offer_tick"
    store(actor, other, dict(prior, **{key: now}))


def rival_patrol_options(row):
    if (row.get("duty") and not row["resolved"] and not row.get("truce")
            and "story_rival_truce" not in row["choices"]):
        return dict(row, choices=(*row["choices"], "story_rival_truce"))
    return row


def proposal(actor, other, now, rng, *, continuing=False, patrols=()):
    from . import mate_time

    mate = mate_time.mates(actor, other)
    edge = other.relationships.get(actor.ID)
    previous = read(actor, other)
    if previous and previous.get("tradition") and not can_repeat(actor, other):
        previous = None
    if previous and (previous["kind"] in MATE_STORIES and not mate or previous["kind"] == "rivalry" and mate):
        previous = None
    if previous and previous["kind"] == "mate_parenthood" and not shared_child(actor, other, previous.get("child")):
        previous = None
    if unfinished(previous, now):
        if now < previous["next_tick"]:
            return None
        if "first_offer_tick" in previous and now < previous["first_offer_tick"] + 4:
            return None
        row = deepcopy(previous)
        kind = row["kind"]
        if kind == "recovery":
            healed = row["condition"] not in conditions(other)
            row["resolved"] = healed
            wound = row["condition"].replace("-", " ").removeprefix("a ").removeprefix("an ")
            words = ("“I’m feeling better at last. I wanted to thank you for being there for me.”"
                     if healed else
                     "“It's taking longer to recover than I'd hoped. I'm glad I can talk to you about it.”")
            words = spoken(other, "recovery_done" if healed else "recovery_wait", words, stage=row["stage"], condition=wound)
        elif kind == "friendship" and row.get("tradition"):
            row["words"] = tradition_question(other, row, now > row["next_tick"])
            row["choices"] = ("story_repeat", "story_retire")
            return row
        elif kind == "training":
            current = lesson(other)
            if exercise(row):
                row["words"] = practice_report(row, current, other)
                row["choices"] = (("story_listen", "story_encourage") if row["resolved"] else
                                  ("story_listen", "story_tip", "story_encourage"))
                return row
            finished = current.get("week_tick", 0) > row["source_tick"]
            row["resolved"] = finished and current.get("exercise_success") is True
            words = ("“I managed it this time! Remember what we talked about? I couldn't wait to tell you.”"
                     if row["resolved"] else
                     "“I tried again. It didn't go the way I'd hoped, but I'm going to keep at it.”"
                     if finished else "“I haven't had another go at that lesson yet. I keep thinking about what you said.”")
            topic = "training_done" if row["resolved"] else "training_failed" if finished else "training_wait"
            words = spoken(other, topic, words, stage=row["stage"])
        elif kind == "mate_parenthood":
            child = shared_child(actor, other, row["child"])
            if child is None:
                return None
            name = child.name
            row["resolved"] = rank(child) != row["child_rank"]
            if row["resolved"]:
                row["words"] = f"“Look at {name} now! Remember when we talked about how much was going to change? I'm so proud of how far they've come.”"
            elif row["intent"] == "story_parent_dismiss":
                row["words"] = f"“I know we see things differently, but {name} matters to both of us. I'd like us to talk about this properly.”"
            elif row["topic"] in ("nursery", "graduation"):
                row["words"] = f"“I've been thinking about {name} again. We still have a little time before everything changes. I want us to enjoy it.”"
            else:
                row["words"] = f"“I've been thinking about our talk about {name}. It's strange watching them grow up. I'm glad we have each other through all of it.”"
            row["choices"] = PARENT_CHOICES
            return row
        elif kind == "mate_date":
            last = (actor.history.beginning or {}).get(mate_time.MEMORY, {}).get(other.ID, {})
            row["resolved"] = (row.get("promise") == "date" and type(last.get("tick")) is int
                               and row["last_tick"] <= last["tick"] <= now and last.get("dates", 0) > row.get("date_count", 0))
            words = ("“I'm glad we went out together. It felt good having you to myself for a little while.”"
                     if row["resolved"] else "“I've been wondering if we'll still get that time to ourselves. Can we talk about it?”")
            row["words"] = spoken(other, "mate_date_done" if row["resolved"] else "mate_date_wait", words, stage=row["stage"])
            row["choices"] = ("story_listen", "story_mate_honest") if row["resolved"] else ("story_mate_date", "story_mate_honest", "story_mate_space")
            return row
        elif kind == "mate_rift":
            if edge is None:
                return None
            row["resolved"] = (row.get("fulfilled", False) and edge.trust > row["old_trust"]
                               and edge.comfort > row["old_comfort"])
            words = ("“Thank you for coming to find me like you said you would. I really felt heard.”"
                     if row["resolved"] else
                     "“I've been thinking about our talk. I don't want us to keep going around in circles.”")
            row["words"] = spoken(other, "rift_done" if row["resolved"] else "rift_wait", words, stage=row["stage"])
            row["choices"] = ("story_listen", "story_mate_honest") if row["resolved"] else ("story_mate_repair", "story_mate_space", "story_mate_dismiss")
            return row
        elif kind == "patrol":
            if patrol_conversations.follow_up(row, other):
                return row
            latest = max((receipt for receipt in patrols if receipt["tick"] > row["last_tick"]),
                         key=lambda receipt: receipt["tick"], default=None)
            row["resolved"] = row.get("promise") == "patrol" and latest is not None
            if row["resolved"]:
                row["words"] = ("“We got another chance to patrol together. I'm glad we did it, even with the trouble we ran into.”"
                                if latest["outcome"] != "success" else "“We did it! I'm glad you remembered our plan to patrol together again.”")
                row["choices"] = ("story_patrol_thanks", "story_patrol_reflect")
            else:
                row["words"] = ("“I was hoping we'd get another patrol together. Maybe we can still make it happen?”"
                                if row.get("promise") else "“I enjoyed talking the other day. Would you want to patrol together again sometime?”")
                row["choices"] = ("story_patrol_plan", "story_patrol_reflect")
            return row
        elif kind == "rivalry":
            if edge is None or mate:
                return None
            row["resolved"] = (min(edge.trust, edge.like) >= -5
                               and (edge.trust > row["old_trust"] + 4 or edge.like > row["old_like"] + 4))
            if row.get("truce") and now > row["next_tick"]:
                row["late_truce"] = True
                row["words"] = rival_talk.late_truce(other, row)
            else:
                row["words"] = rival_talk.revisit(other, row)
            row["choices"] = (("story_rival_listen", "story_rival_space") if row["resolved"]
                              else ("story_rival_listen", "story_rival_apology", "story_rival_space", "story_rival_pushback"))
            return rival_patrol_options(row)
        else:
            fulfilled = row.get("fulfilled", False)
            row["resolved"] = fulfilled
            words = ("“You made time for me like you said you would. I really appreciated that.”"
                     if fulfilled else
                     "“I know we've both been busy. I was hoping we could still spend that time together.”")
            words = spoken(other, "friend_done" if fulfilled else "friend_wait", words, stage=row["stage"])
        row["words"] = words
        row["choices"] = ("story_listen", "story_encourage")
        if (kind == "friendship" and row["resolved"] and can_repeat(actor, other)
                and row.get("promise") in ("quick_company", "quick_joke")):
            row["choices"] = ("story_repeat", "story_listen")
        return row
    if continuing:
        return outing_memories.proposal(actor, other, now)
    if previous and now - previous.get("last_tick", now) < 8:
        return None
    if edge is None:
        return None
    row = dict(actor=actor.ID, partner=other.ID, stage=0, closed=False,
               resolved=False, next_tick=now, last_tick=now)
    hurt = sorted(conditions(other))
    training = lesson(other)
    if mate and not other.not_working() and min(edge.trust, edge.comfort) < 15:
        from dialogue.voices import temperament

        style = temperament(other)
        words = ("“Something's wrong between us. I'm tired of pretending it isn't. Can we talk about it?”" if style == "blunt" else
                 "“I don't know how to say this. Lately I've been having a hard time feeling close to you.”" if style == "quiet" else
                 "“Can we talk? Lately I feel like something's come between us. I miss feeling at ease with you.”")
        row.update(kind="mate_rift", old_trust=edge.trust, old_comfort=edge.comfort,
                   words=words,
                   choices=("story_mate_repair", "story_mate_space", "story_mate_dismiss"))
        return row
    if mate and edge.comfort >= 20 and edge.romance >= 25 and not other.not_working():
        children = []
        for identifier in actor.get_children():
            if (child := shared_child(actor, other, identifier)) is not None and (topic := parenthood_topic(child)):
                if not previous or (identifier, topic) != (previous.get("child"), previous.get("topic")):
                    children.append((child, topic))
        if children and rng.random() < .65:
            child, topic = rng.choice(children)
            name = child.name
            words = {
                "nursery": f"“{name} is almost old enough to leave the nursery. I keep thinking about how small they used to be. Are you ready for that?”",
                "first_training": f"“Seeing {name} with a mentor makes me so proud. I worry about their first trips out of camp, though. Do you ever feel that way?”",
                "graduation": f"“{name} is getting so much older. I wonder what they'll be like once they finish their training. It seems like only yesterday we were looking after them in the nursery.”",
                "grown": f"“I watched {name} going about their duties today. They're old enough to make their own decisions now. Where did all that time go?”",
            }
            row.update(kind="mate_parenthood", child=child.ID, child_rank=rank(child), topic=topic,
                       words=words[topic], choices=PARENT_CHOICES)
            return row
        last = (actor.history.beginning or {}).get(mate_time.MEMORY, {}).get(other.ID, {})
        if now - last.get("tick", -8) >= 4 and rng.random() < .35:
            row.update(kind="mate_date", date_count=last.get("dates", 0),
                       words=rng.choice(("“I'd love to go somewhere with you, just the two of us. Think we could find time for it?”",
                                         "“I've been wanting to take a little walk together, away from all the noise in camp. Would you like that?”",
                                         "“When was the last time we did something together just because we wanted to? Could we plan a date?”")),
                       choices=("story_mate_date", "story_mate_honest", "story_mate_space"))
            row["words"] = spoken(other, "mate_date_open", row["words"])
            return row
    latest = max((receipt for receipt in patrols if 0 <= now - receipt["tick"] <= 2
                  and (not previous or receipt["id"] != previous.get("source_id"))),
                 key=lambda receipt: receipt["tick"], default=None)
    if latest and min(edge.like, edge.trust) >= -10:
        turn = previous.get("recount") if previous else None
        turn = 1 - turn if type(turn) is int and turn in (0, 1) else latest["tick"] % 2
        row.update(kind="patrol", source_id=latest["id"], source_tick=latest["tick"], recount=turn,
                   words=spoken(other, "patrol_" + latest["outcome"], patrol_words(latest), stage=turn,
                                purpose=latest["purpose"] + " patrol" if latest["purpose"] != "patrol" else "outing"), choices=("story_patrol_thanks", "story_patrol_reflect", "story_patrol_plan"))
        practice = latest["tick"] if latest["purpose"] == "hunting" else turn
        patrol_conversations.offer(row, latest, practice, previous.get("topic") if previous else None)
        return row
    if rival(actor, other) and rng.random() < .55:
        words = rival_talk.opening(other, edge, now)
        row.update(kind="rivalry", old_like=edge.like, old_trust=edge.trust, words=words,
                   choices=("story_rival_listen", "story_rival_apology", "story_rival_space", "story_rival_pushback"))
        return row
    if not mate and max(edge.like, edge.trust) < 30:
        return None
    if hurt and other.not_working():
        wound = hurt[0].replace("-", " ").removeprefix("a ").removeprefix("an ")
        row.update(kind="recovery", condition=hurt[0], words=(
            f"“Ever since I started having trouble with my {wound}, I’ve had to put everything else on hold. Could you stay a moment?”"),
            choices=("story_listen", "story_encourage"))
        row["words"] = spoken(other, "recovery_open", row["words"], condition=wound)
    elif other.mentor and training and not training["exercise_success"] and not training.get("demonstration") and 0 <= now - training["week_tick"] <= 2:
        row.update(kind="training", source_tick=training["week_tick"], words=(
            "“My last training lesson went badly. I can't stop going over what I did wrong. Can I talk to you about it?”"),
            choices=("story_listen", "story_encourage"))
        row["words"] = spoken(other, "training_open", row["words"])
        if exercise(training):
            row.update(focus=training["focus"], exercise=training["exercise"],
                       choices=("story_listen", "story_tip", "story_encourage"))
    elif edge.like >= 35 and edge.trust >= 20 and rng.random() < .40:
        row.update(kind="friendship", words=(
            "“We always seem to be busy. I'd like to make a little time for you. Could we pick something to do next time we're both free?”"),
            choices=("story_company", "story_joke", "story_checkin"))
        row["words"] = spoken(other, "friend_open", row["words"])
    else:
        return None
    return row


def valid(actor, other, row, now):
    if not isinstance(row, dict) or row.get("actor") != actor.ID or row.get("partner") != other.ID:
        return False
    if row.get("kind") == "outing":
        return outing_memories.valid(actor, other, row, now)
    if row.get("kind") == "patrol" and not patrol_conversations.valid(row):
        return False
    if "story_repeat" in row.get("choices", ()):
        if not can_repeat(actor, other) or row.get("promise") not in ("quick_company", "quick_joke"):
            return False
    if row.get("kind") in MATE_STORIES:
        from .mate_time import mates

        if not mates(actor, other):
            return False
        if row["kind"] == "mate_parenthood" and not shared_child(actor, other, row.get("child")):
            return False
    if row.get("kind") == "rivalry":
        from .mate_time import mates

        if mates(actor, other):
            return False
    prior = read(actor, other)
    if prior and prior.get("tradition") and not can_repeat(actor, other):
        prior = None
    if prior and prior["kind"] == "mate_parenthood" and not shared_child(actor, other, prior.get("child")):
        prior = None
    if prior and prior["kind"] in MATE_STORIES and row.get("kind") not in MATE_STORIES:
        from .mate_time import mates

        if not mates(actor, other):
            prior = None
    elif prior and prior["kind"] == "rivalry" and row.get("kind") in MATE_STORIES:
        prior = None
    if row["stage"] == 0:
        return not unfinished(prior, now)
    return (prior is not None and not prior.get("closed") and prior["stage"] == row["stage"]
            and prior["last_tick"] == row["last_tick"])


def outcome(other, row, action):
    name = other.name
    if row["kind"] == "outing":
        return outing_memories.answer(other, row, action)
    if action == "story_tip" and exercise(row):
        tip = exercise(row)[2]
        return {"respect": 2, "comfort": 2}, f'“{tip}” you suggest. {name} tries the movement beside you.'
    if action == "story_repeat":
        return {"comfort": 4, "trust": 2}, tradition_visit(other, row)
    if action == "story_retire":
        return {"respect": 2}, f'“We can still find each other when we feel like it,” {name} says.'
    if row["kind"] == "mate_parenthood":
        child = other.fetch_cat(row["child"]).name
        if action == "story_parent_pride":
            return {"like": 3, "comfort": 4}, f"You tell {name} how proud you are of {child}. Their eyes light up, and the two of you reminisce about when your kit was younger."
        if action == "story_parent_worry":
            return {"trust": 4, "comfort": 3}, f"You admit that watching {child} grow up worries you sometimes too. {name} leans against you, relieved to be able to talk about it."
        if action == "story_parent_support":
            return {"trust": 4, "respect": 3}, f"You and {name} talk about how to be there for {child} as they grow more independent."
        return {"comfort": -3, "trust": -2}, f"You tell {name} they're spending too much time worrying about {child}. They draw away, disappointed."
    if row["kind"] == "rivalry":
        return rival_talk.answer(other, row, action)
    if row["kind"] == "patrol":
        from dialogue.voices import temperament

        if action in patrol_conversations.ACTIONS:
            return patrol_conversations.answer(other, row, action)
        style = temperament(other)
        if action == "story_patrol_plan":
            words = {
                "quiet": "“I’d like that.” {name}’s tail curls towards yours. “Let me know when you’re free.”",
                "blunt": "“Next week, then.” {name} nods to you. “Come find me before the patrols leave.”",
                "wry": "“You want me along again?” {name} looks delighted. “I must be better company than I thought.”",
            }
            return {"trust": 3, "respect": 2}, words.get(style, "You suggest going on patrol together next week. {name} gives an eager nod.").format(name=name)
        if action == "story_patrol_thanks":
            words = {
                "quiet": "You thank {name} for being there. “I was glad you were with me, too,” they say, almost too softly to hear.",
                "blunt": "You tell {name} you were glad of their company. “Good. You can count on me next time, too.”",
                "wry": "“Careful,” {name} tells you when you thank them. “I might get used to all this praise.” Their purr gives them away.",
            }
            return {"trust": 4, "like": 3}, words.get(style, "You thank {name} for coming with you. They bump your shoulder. “Any time.”").format(name=name)
        words = {
            "quiet": "You ask {name} what stood out to them. They remember a detail you missed, and suddenly the rest makes sense.",
            "blunt": "{name} draws the route in the dirt. “Here. What were you thinking at this point?” You add your own paw mark beside theirs.",
            "wry": "You and {name} act out the patrol in miniature, using pebbles for cats. By the end, you’ve both learned something.",
        }
        return {"comfort": 3, "respect": 3}, words.get(style, "You and {name} compare what you noticed on patrol. You come away with a better sense of how they think.").format(name=name)
    if row["kind"] in MATE_STORIES:
        if action == "story_mate_repair":
            return {"trust": 3, "comfort": 2}, f"You promise to find {name} again and really listen to how they've been feeling. They give a small nod. “Please do.”"
        if action == "story_mate_date":
            return {"romance": 2, "trust": 3}, f"You promise {name} a date when you're both free. Their ears perk up. “I'll look forward to it.”"
        if action == "story_mate_space":
            return {"respect": 2}, f"You explain to {name} that you need a little time to yourself. They sigh, then nod. “All right. Let's talk again when we're ready.”"
        if action == "story_mate_dismiss":
            return {"comfort": -4, "trust": -3}, f"You tell {name} they have nothing to worry about. They pull away. “I wish you'd actually listen to me.”"
        if row["resolved"]:
            return {"romance": 3, "comfort": 4, "trust": 2}, f"You tell {name} you're glad you made time for each other. They give your cheek a gentle lick."
        return {"comfort": 2, "trust": 3}, f"You tell {name} honestly how you've been feeling. The two of you talk for a while, and they seem glad to have heard you."
    if action in PROMISES:
        text = {
            "story_company": f"You suggest setting aside an ordinary quiet moment together. {name} smiles. “Let's actually do it this time.”",
            "story_joke": f"You promise to bring another ridiculous story when you next see {name}. They laugh. “I'll hold you to that.”",
            "story_checkin": f"You promise to ask how {name} is doing the next time you're free. “I'd like that,” they say.",
        }[action]
        return {"trust": 3, "comfort": 2}, text
    if row["resolved"]:
        lines = {
            "recovery": f"You share {name}'s relief and are glad to see them feeling better. They thank you for visiting while they recovered.",
            "training": f"You congratulate {name} on their progress. “I'm glad I had you to talk to,” they say proudly.",
            "friendship": f"You tell {name} you enjoyed the time you spent together too. They smile. “Let's keep making time for each other.”",
        }
        return {"like": 4, "trust": 3}, lines[row["kind"]]
    if action == "story_encourage":
        lines = {
            "recovery": f"You remind {name} that taking time to recover is worthwhile. “I know,” they say, settling back. “I needed to hear that.”",
            "training": f"You tell {name} that a difficult lesson doesn't make them a poor apprentice. They straighten up a little. “I'll remember that.”",
            "friendship": f"You reassure {name} that busy weeks do not have to change your friendship. They give a relieved purr.",
        }
        return {"respect": 3, "trust": 3}, lines[row["kind"]]
    lines = {
        "recovery": f"You settle beside {name} and let them talk about the things they've missed while resting.",
        "training": f"You let {name} talk until they've got the disappointment off their chest. “Thank you for listening,” they murmur.",
        "friendship": f"You let {name} tell you how they've felt about missing time together. You listen, and the two of you talk about making room for one another.",
    }
    return {"comfort": 4, "trust": 3}, lines[row["kind"]]


def store(actor, other, row):
    for cat, partner in ((actor, other), (other, actor)):
        history_beginning(cat).setdefault(KEY, {})[partner.ID] = deepcopy(row)


def resolve(actor, other, row, action, now):
    if row["kind"] == "outing":
        outing_memories.read(actor, other)["answer"] = action
        return
    updated = deepcopy(row)
    for key in ("first_offer_tick", "reminder_tick", "late_truce"):
        updated.pop(key, None)
    updated.update(last_tick=now, next_tick=now + 1, stage=row["stage"] + 1)
    if action == "story_tip":
        updated["advice"] = True
    if action == "decline_invitation" and row.get("tradition"):
        updated.update(stage=row["stage"], next_tick=now + 4)
        store(actor, other, updated)
        return
    if action == "story_repeat":
        updated.update(tradition=row["promise"], next_tick=now + 4, resolved=False, closed=False)
        store(actor, other, updated)
        return
    if action == "story_retire":
        updated["closed"] = True
    if action in PROMISES:
        updated.update(promise=PROMISES[action], fulfilled=False, next_tick=now + 2)
    if row["kind"] == "patrol":
        updated["intent"] = action
        if action.startswith(("story_first_", "story_second_")):
            updated["resolved"] = updated["closed"] = True
    if action == "story_patrol_plan":
        updated.update(promise="patrol", fulfilled=False, next_tick=now + 2)
    if row["kind"] == "rivalry":
        if action == "story_rival_truce":
            updated.update(intent=action, next_tick=now + 12, signal=False,
                           truce=dict(patrols=0, worked=0, last=None))
            updated.pop("duty", None)
            store(actor, other, updated)
            return
        updated.pop("truce", None)
        if row.get("duty") and action == "story_rival_listen":
            updated["signal"] = True
        elif action != "story_rival_listen":
            updated.pop("signal", None)
        updated.pop("duty", None)
        updated.update(intent=action, next_tick=now + rival_talk.delay(other, action))
        if action == "story_rival_space" and row.get("intent") == "story_rival_space":
            updated["closed"] = True
    if row["kind"] == "mate_parenthood":
        updated.update(intent=action, next_tick=now + 2)
    if action == "story_mate_date":
        from .mate_time import MEMORY

        last = (actor.history.beginning or {}).get(MEMORY, {}).get(other.ID, {})
        updated["date_count"] = last.get("dates", 0)
    limit = 5 if row["kind"] in ("recovery", "training", "mate_rift", "rivalry") else 4
    if action == "decline_invitation" or row["resolved"] or updated["stage"] >= limit:
        updated["closed"] = True
    store(actor, other, updated)


def fulfilled(actor, other, action, now):
    row = read(actor, other)
    if (row and not row["closed"] and row.get("promise") == action
            and not row.get("fulfilled") and now >= row["last_tick"]):
        updated = deepcopy(row)
        updated.update(fulfilled=True, next_tick=now + 1)
        store(actor, other, updated)
