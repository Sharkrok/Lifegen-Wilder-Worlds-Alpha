from copy import deepcopy

from .services import history_beginning, rank


KEY = "ww_personal_friend_stories"
ACTIONS = {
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
        "It’s hard watching the rest of camp carry on while I’m stuck here. Could you sit with me?",
        "This {condition} is getting on my nerves. I need someone to talk to. Got a moment?",
        "I've been promoted to full-time nest warmer, apparently. Could you distract me for a bit?",
    ),
    "recovery_wait": (
        "I’m still having trouble getting back on my paws. I’m glad you came to check on me.",
        "I’m still not back to my old self. I wish I could hurry this along.",
        "I'm getting quite good at sitting still. That wasn't exactly what I meant to practise.",
    ),
    "recovery_done": (
        "I didn’t want to forget to thank you. Your company made resting a little easier.",
        "I’m back on my paws. You helped me through the worst of it, and I won’t forget that.",
        "I'm finally free of that {condition}! I owe you a rather large thank-you for putting up with me.",
    ),
    "training_open": (
        "I’m embarrassed about how my last lesson went. Could I tell you what happened?",
        "I messed up my last lesson. I’d like to work out what I did wrong, if you’ll listen.",
        "If my last lesson had been a contest for embarrassing myself, I might actually have won. Got a moment?",
    ),
    "training_wait": (
        "I haven’t been able to try again yet. I’ve been going over what we talked about.",
        "No chance to try that lesson again yet. I haven’t forgotten what you said.",
        "My grand return to training will have to wait. I’m practising patience in the meantime.",
    ),
    "training_failed": (
        "I tried again, but it still didn’t go well. I’m trying not to let it get to me.",
        "Another bad try. I’m not giving up, but I could use some encouragement.",
        "Well, that was another attempt. At least I know what one more mistake feels like.",
    ),
    "training_done": (
        "I got it right this time. I thought you’d like to know, after helping me talk it through.",
        "I finally managed that lesson! Remember when I told you I was struggling?",
        "Guess who finally remembered what to do with all four paws at once? I did it!",
    ),
    "friend_open": (
        "I’d really like to spend more time with you. Could we plan a little something for when we’re both free?",
        "We never seem to make time for each other. Let’s pick something to do together.",
        "We keep saying we’ll catch up, and then nobody has time. Clearly we need an actual plan.",
    ),
    "friend_wait": (
        "I know other things came up. I’d still like to see you when you can.",
        "We never did get together like we said. Can we make another plan?",
        "Our wonderful plan has so far consisted of absolutely no time together. Shall we try again?",
    ),
    "friend_done": (
        "I appreciated you making time for me. It was nice to be remembered.",
        "Thanks for following through on our plan. I’m glad we spent that time together.",
        "Look at us, actually making good on a plan! I had a lovely time.",
    ),
    "mate_date_open": (
        "Would you walk with me somewhere quiet? I miss having you to myself for a little while.",
        "Let's arrange a date. I want some time with you, away from our duties.",
        "What do you say to a walk somewhere pretty, with your favourite cat?",
    ),
    "mate_date_wait": (
        "I’m still looking forward to that time together. Do you think we’ll manage it soon?",
        "We talked about a date, and we never got around to it. I’d still like to.",
        "That romantic little outing of ours appears to have become a very romantic delay.",
    ),
    "mate_date_done": (
        "That time together meant more to me than I managed to say at the time.",
        "I loved our date. Let’s make sure we do that again sometime.",
        "Well, our little escape from camp was a success. I’d happily steal you away again.",
    ),
    "rift_wait": (
        "I’ve been thinking about what we said. I’m still finding this difficult, but I want to try.",
        "We haven’t sorted this out yet. I want to talk honestly instead of pretending it’s fine.",
        "I miss being able to laugh with you without wondering whether we’re both upset.",
    ),
    "rift_done": (
        "Thank you for finding me again. I feel a little closer to you than I did before.",
        "I noticed the effort you’ve made. It’s helped. Thank you for taking me seriously.",
        "We’re finally talking to each other like cats who actually like each other. I’ve missed that.",
    ),
    "patrol_danger": (
        "I've been thinking about that {purpose}. I’m grateful we made it home together.",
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
        "That {purpose} didn’t go to plan. I’d like to talk about what we could do differently.",
        "I’d like to go over that {purpose}, before we make exactly the same mistakes next time.",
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


def spoken(other, situation, fallback, *, stage=0, **details):
    from dialogue.voices import temperament

    style = temperament(other)
    voice = {"quiet": 0, "blunt": 1, "wry": 2}.get(style)
    if stage > 1 and stage % 2 == 0 and situation in LATER_VOICES:
        return f'“{LATER_VOICES[situation][3 if voice is None else voice].format(**details)}”'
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


def proposal(actor, other, now, rng, *, continuing=False, patrols=()):
    from . import mate_time

    mate = mate_time.mates(actor, other)
    edge = other.relationships.get(actor.ID)
    previous = read(actor, other)
    if previous and (previous["kind"] in MATE_STORIES and not mate or previous["kind"] == "rivalry" and mate):
        previous = None
    if previous and previous["kind"] == "mate_parenthood" and not shared_child(actor, other, previous.get("child")):
        previous = None
    if previous and not previous.get("closed") and now <= previous["next_tick"] + 4:
        if now < previous["next_tick"]:
            return None
        row = deepcopy(previous)
        kind = row["kind"]
        if kind == "recovery":
            healed = row["condition"] not in conditions(other)
            row["resolved"] = healed
            wound = row["condition"].replace("-", " ").removeprefix("a ").removeprefix("an ")
            words = (f"“That {wound} is finally gone. I wanted to thank you for being there for me.”"
                     if healed else
                     "“It's taking longer to recover than I'd hoped. I'm glad I can talk to you about it.”")
            words = spoken(other, "recovery_done" if healed else "recovery_wait", words, stage=row["stage"], condition=wound)
        elif kind == "training":
            current = lesson(other)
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
            if row.get("intent") == "story_rival_space":
                row["words"] = "“I've been keeping my distance like we agreed. Do you still want us to leave each other alone?”"
            elif row["resolved"]:
                row["words"] = "“Things have been easier between us since we talked. I think I'm starting to see you differently.”"
            elif row.get("intent") == "story_rival_pushback":
                row["words"] = "“I haven't changed my mind. But I'm getting tired of us snapping at each other every time we speak.”"
            else:
                row["words"] = "“I've thought about what you said. I'd like to get along better, but it's going to take a while.”"
            row["choices"] = (("story_rival_listen", "story_rival_space") if row["resolved"]
                              else ("story_rival_listen", "story_rival_apology", "story_rival_space", "story_rival_pushback"))
            return row
        else:
            fulfilled = row.get("fulfilled", False)
            row["resolved"] = fulfilled
            words = ("“You made time for me like you said you would. I really appreciated that.”"
                     if fulfilled else
                     "“I know we've both been busy. I was hoping we could still spend that time together.”")
            words = spoken(other, "friend_done" if fulfilled else "friend_wait", words, stage=row["stage"])
        row["words"] = words
        row["choices"] = ("story_listen", "story_encourage")
        return row
    if continuing or previous and now - previous.get("last_tick", now) < 8:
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
        row.update(kind="patrol", source_id=latest["id"], source_tick=latest["tick"],
                   words=spoken(other, "patrol_" + latest["outcome"], patrol_words(latest),
                                purpose=latest["purpose"] + " patrol" if latest["purpose"] != "patrol" else "outing"), choices=("story_patrol_thanks", "story_patrol_reflect", "story_patrol_plan"))
        return row
    if rival(actor, other) and rng.random() < .55:
        from dialogue.voices import temperament

        style = temperament(other)
        words = ("“We don't seem to get along. I'd rather tell you to your face than keep grumbling about it.”" if style == "blunt" else
                 "“I know things haven't been easy between us. Could we talk for a little while?”" if style == "quiet" else
                 "“Every time we end up together, one of us gets upset. Can we work out how to stop that?”")
        row.update(kind="rivalry", old_like=edge.like, old_trust=edge.trust, words=words,
                   choices=("story_rival_listen", "story_rival_apology", "story_rival_space", "story_rival_pushback"))
        return row
    if not mate and max(edge.like, edge.trust) < 30:
        return None
    if hurt and other.not_working():
        wound = hurt[0].replace("-", " ").removeprefix("a ").removeprefix("an ")
        row.update(kind="recovery", condition=hurt[0], words=(
            f"“I'm getting tired of this {wound}. Everything I meant to get done this week has had to wait. Could you stay a moment?”"),
            choices=("story_listen", "story_encourage"))
        row["words"] = spoken(other, "recovery_open", row["words"], condition=wound)
    elif other.mentor and training and not training["exercise_success"] and 0 <= now - training["week_tick"] <= 2:
        row.update(kind="training", source_tick=training["week_tick"], words=(
            "“My last training lesson went badly. I can't stop going over what I did wrong. Can I talk to you about it?”"),
            choices=("story_listen", "story_encourage"))
        row["words"] = spoken(other, "training_open", row["words"])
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
    if prior and prior["kind"] == "mate_parenthood" and not shared_child(actor, other, prior.get("child")):
        prior = None
    if prior and prior["kind"] in MATE_STORIES and row.get("kind") not in MATE_STORIES:
        from .mate_time import mates

        if not mates(actor, other):
            prior = None
    elif prior and prior["kind"] == "rivalry" and row.get("kind") in MATE_STORIES:
        prior = None
    if row["stage"] == 0:
        return not prior or prior.get("closed") or prior["next_tick"] + 4 < now
    return (prior is not None and not prior.get("closed") and prior["stage"] == row["stage"]
            and prior["last_tick"] == row["last_tick"])


def outcome(other, row, action):
    name = other.name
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
        if action == "story_rival_apology":
            return {"trust": 5, "like": 2}, f"You acknowledge that you've contributed to the tension between you. {name} lets out a breath. “I needed to hear that.”"
        if action == "story_rival_space":
            return {"respect": 3}, f"You and {name} agree to give each other room, even when you're both in camp."
        if action == "story_rival_pushback":
            return {"like": -3, "trust": -3}, f"You tell {name} that you still think you've been treated unfairly. They flatten their ears, and the conversation ends abruptly."
        if row["resolved"]:
            return {"like": 3, "comfort": 3}, f"You tell {name} you've noticed the difference too. For the first time in a while, the two of you part without tension."
        return {"trust": 4, "comfort": 2}, f"You let {name} finish speaking before explaining how you've felt. They listen, and you part a little less frustrated with one another."
    if row["kind"] == "patrol":
        if action == "story_patrol_plan":
            return {"trust": 3, "respect": 2}, f"You suggest taking another patrol with {name} next week. They give an approving flick of their tail. “Let's see if we can arrange it.”"
        if action == "story_patrol_thanks":
            return {"trust": 4, "like": 3}, f"You tell {name} how much you appreciated their company out there. They bump their shoulder against yours. “Any time.”"
        return {"comfort": 3, "respect": 3}, f"You and {name} talk over the patrol, sharing what each of you noticed. You leave with a better understanding of how the other thinks."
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
    updated = deepcopy(row)
    updated.update(last_tick=now, next_tick=now + 1, stage=row["stage"] + 1)
    if action in PROMISES:
        updated.update(promise=PROMISES[action], fulfilled=False, next_tick=now + 2)
    if action == "story_patrol_plan":
        updated.update(promise="patrol", fulfilled=False, next_tick=now + 2)
    if row["kind"] == "rivalry":
        updated.update(intent=action, next_tick=now + 2 if action == "story_rival_space" else now + 1)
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
