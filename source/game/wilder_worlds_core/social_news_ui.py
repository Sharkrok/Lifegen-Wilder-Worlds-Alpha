from copy import deepcopy
from html import escape
from . import social_news as news
from .services import optional_callback

META = "_ww_social_news"


def choice(text, destination):
    return dict(text=text, next_scene=destination)


def about_parent(fact, player):
    if player is None or not fact or fact.get("topic") not in ("found_parentage", "birth_parentage"):
        return False
    origin = fact.get("origin", {})
    family = origin.get("family") or origin.get("birth", {})
    return player.ID in family.get("members", ())


def menu(options, *, player=None):
    choices = {}
    if "meeting_question" in options:
        choices["meeting_question"] = choice("About that meeting…", "meeting_question")
    if "private_sighting" in options:
        choices["private_sighting"] = choice("Ask about the cats at the border.", "private_sighting")
    if "family_confidence" in options:
        choices["family_confidence"] = choice("About my family…", "family_confidence")
    if "household" in options:
        choices["household"] = choice(options["household"]["label"], "household")
    if "lesson" in options:
        choices["lesson"] = choice(options["lesson"]["label"], "lesson")
    if "practice" in options:
        choices["practice"] = choice(options["practice"]["label"], "practice")
    if "adult_advice" in options:
        choices["adult_advice"] = choice(options["adult_advice"]["label"], "adult_advice")
    if "camp_company" in options:
        choices["camp_company"] = choice("Spend time together.", "camp_company")
    if "war_council" in options:
        choices["war_council"] = choice("Talk about the war.", "war_council")
    if "faith_reflection" in options:
        choices["faith_reflection"] = choice("Talk about the ancestors.", "faith_reflection")
    if "mood" in options:
        choices["mood"] = choice("Check in with them.", "mood")
    for destination in ("news", "training", "family"):
        if destination not in options:
            continue
        fact = options[destination]
        label = "Any news?"
        if player is not None and fact.get("kind") == "ceremony" and fact.get("firsthand"):
            from .ceremony_news import attended

            if attended(player, fact):
                label = "About your ceremony..."
        if fact.get("firsthand"):
            if fact.get("topic") == "starting_family":
                label = "Who’s in your family?"
            elif fact.get("topic") in ("assessment", "assessment_catch"):
                if fact.get("topic") == "assessment_catch":
                    label = "Any hunting stories?"
                elif getattr(player, "moons", 12) < 6:
                    label = "What did you do outside camp?"
                else:
                    label = "How did training go?" if fact.get("training_check") else "How did the assessment go?"
        choices[destination] = choice(label, destination)
    if "whisper" in options:
        choices["whisper"] = choice("Could we talk in private?", "whisper")
    if "personal" in options:
        line = "Who’s my other parent?" if about_parent(options["personal"], player) else "How are you doing?"
        choices["personal"] = choice(line, "personal")
    if "plans" in options:
        choices["plans"] = choice("What are your plans this week?", "plans")
    if "company" in options:
        choices["company"] = choice("About the Gathering...", "company")
    if "arrival" in options:
        choices["arrival"] = choice(options["arrival"]["label"], "arrival")
    ordinary = choice("Talk about something else." if "household" in options else "Talk for a while.", "ordinary")
    result = {META: dict(menu=True)}
    if len(choices) <= 3:
        return dict(
            intro=["[You have a moment to talk.]"],
            intro_choices={**choices, "ordinary": ordinary},
            **result,
        )

    items = list(choices.items())
    pages = [items[index : index + 2] for index in range(0, len(items), 2)]
    for index, page in enumerate(pages):
        scene = "intro" if index == 0 else "topics_" + str(index)
        destination = "topics_" + str(index + 1) if index + 1 < len(pages) else "intro"
        result[scene] = [
            "[You have a moment to talk. Topics "
            + str(index + 1)
            + " of "
            + str(len(pages))
            + ".]"
        ]
        result[scene + "_choices"] = {
            **dict(page),
            "more": choice(
                "More topics" if destination != "intro" else "First topics", destination
            ),
            "ordinary": ordinary,
        }
    return result


def effects(*values, amount=1):
    return {
        "relationships": [
            dict(
                cats_from=["t_c"],
                cats_to=["y_c"],
                values=list(values),
                mutual=True,
                amount=amount,
            )
        ]
    }


def _tone(speaker, player):
    if speaker is None or player is None:
        return "neutral"
    from dialogue.voices import disposition

    stance = disposition(speaker, player)
    if stance in ("hostile", "guarded"):
        return "guarded"
    return "close" if stance in ("close", "devoted") else "neutral"


def ceremony_opening(fact, speaker, player, owner, game):
    from .ceremony_news import attended
    from .ceremony_absences import account

    tone = _tone(speaker, player)
    if player is not None and attended(player, fact):
        return {
            "close": "It meant a lot to have you there.",
            "neutral": "I'm glad you were there for my ceremony.",
            "guarded": "You were at my ceremony, weren't you?",
        }[tone]
    if all(value is not None for value in (speaker, player, owner, game)):
        absence = account(fact, speaker, owner, game)
        if absence and any(row["cat"] == player.ID for row in absence["absentees"]):
            return fact["promotion"] + (
                " I missed you." if tone == "close" else " I heard you had to stay in the medicine den."
            )
    return fact["statement"]


def _nursery_replies(block, fact, speaker, player, tone):
    origin = fact["origin"]
    close = tone == "close"
    direct = fact["firsthand"]
    own = direct and speaker is not None and speaker.ID == origin["mother"]
    child = player is not None and player.ID in origin["members"]
    single = len(origin["members"]) == 1
    if child:
        label = "I wish I could remember that."
        if direct:
            block["source"] = ["The first little squeak you made." if own else "How tiny you were."]
            answer = "You could fit between my paws." if close else "You were only just born."
        else:
            answer = "I only know what I was told."
    elif own:
        label = "I’m glad you told me." if tone == "guarded" else "Congratulations!"
        block["source"] = [
            "I’d rather keep that part to myself." if tone == "guarded"
            else "I kept listening for that first little squeak." if single
            else "I remember counting noses. Then I counted them all over again."
        ]
        answer = "I’ve been looking forward to telling you." if close else "Thank you."
    elif direct:
        label = "That must’ve been quite a day."
        block["source"] = ["That first little squeak." if single else "All those tiny noses. I couldn’t stop counting them."]
        answer = "I don’t think I’ll ever forget it." if close else "It was."
    else:
        label = "Thanks for telling me."
        answer = "I thought you’d want to hear." if close else "Of course."
    if direct and speaker is not None and player is not None:
        from dialogue.voices import temperament, upbringing

        style = temperament(speaker)
        if tone == "guarded" and not child:
            block["source"] = ["I’d rather keep that part to myself."]
        elif close and child:
            block["source"] = [
                "You had one paw hooked round my whiskers. You wouldn’t let go, even in your sleep."
                if style == "wry" else
                "You went quiet as soon as I put my nose against yours. I hardly dared move."
            ]
            answer = "That’s all right. I remember enough for both of us."
        elif close:
            if upbringing(speaker) == "kittypet":
                words = "My housefolk used to tuck a blanket around me. I caught myself trying to do the same thing with moss."
            elif style == "wry":
                words = ("One tiny kit. How can one tiny kit make that much noise?" if single else
                         "I counted ears first. Then I lost track of which ears went together.")
            elif style == "blunt":
                words = "I thought I’d be good at this. Then I saw how small those paws were. I was scared stiff."
            elif style == "quiet":
                words = "I remember the first squeak. I wanted to call everyone over, and I wanted that moment all to myself."
            else:
                words = ("One little paw opened against my nose. I could see every tiny claw." if single else
                         "One of them sneezed. The others all wriggled closer, like they were trying to keep the cold out.")
            block["source"] = [words]
        if getattr(player, "moons", 12) < 6 and not child:
            label = "Was I that small?" if single else "How little were they?"
            answer = "About the length of my paw, see?" if not single else "You were a tiny scrap once, too."
    block["intro_choices"]["thanks"]["text"] = label
    block["thanks"] = [answer]
    block["thanks_scene_effects"] = effects("like", "comfort")


def _gathering_news(block, fact, speaker, owner, tone):
    """Keep the saved announcement intact. Change how this cat tells it."""
    words = fact["announcement"]
    voice = fact.get("announced_by")
    if not voice or not speaker:
        return
    close, guarded = tone == "close", tone == "guarded"
    topic = fact.get("topic")
    chain = fact.get("chain", ())
    direct = fact.get("firsthand") and not chain
    official = speaker.ID == fact.get("announcer")
    origin = fact.get("origin", {})
    key = origin.get("fact", "")
    parts = key.split("|") if isinstance(key, str) else []
    own_role = topic == "role" and len(parts) == 4 and parts[:2] == ["rank", str(speaker.ID)]
    clan = fact.get("announcing_clan")
    choices = block["intro_choices"]

    if direct:
        if official:
            lead = (
                "Come sit with me. I have some sad news." if topic == "death" and close
                else "I'm sorry to have to tell you this." if topic == "death"
                else "I wanted you to hear it from me." if close
                else "You should know this." if guarded
                else "I have some news for you."
            )
            block["intro"] = [f"{lead} {words}"]
        else:
            lead = (
                f"Can we sit down? {voice} had some sad news at the Gathering."
                if topic == "death" and close
                else f"{voice} brought sad news to the Gathering." if topic == "death"
                else f"Wait till you hear what {voice} said at the Gathering!" if close
                else f"I heard it from {voice} at the Gathering." if guarded
                else f"At the Gathering, {voice} said,"
            )
            block["intro"] = [f'{lead} "{words}"']
    elif chain and owner is not None:
        # The last cat passed the news along. The first heard the announcement.
        first = owner.all_cats.get(chain[0])
        last = owner.all_cats.get(chain[-1])
        if first is None or last is None:
            return
        lead = (
            f"I'm sorry. {last.name} brought me some sad news." if topic == "death"
            else f"Have you heard? {last.name} told me." if close
            else f"I'm going by what {last.name} told me." if guarded
            else f"I heard this from {last.name}."
        )
        if topic == "litter":
            who = f"{voice} of {clan}" if clan else voice
            if last.ID == fact.get("announcer"):
                lead = f"{who} told me what happened in the nursery."
            elif close:
                lead = f"Wait till you hear what {last.name} told me! {who} said,"
            else:
                lead = f"{last.name} told me what {who} said at the Gathering."
        elif len(chain) == 1 and first.ID == fact.get("announcer"):
            lead = (
                f"I'm sorry. {voice} told me what happened." if topic == "death"
                else f"{voice} told me after the Gathering."
            )
        block["intro"] = [f'{lead} "{words}"']
        choices["source"] = choice("Who heard it at the Gathering?", "source")
        if first.ID == fact.get("announcer"):
            block["source"] = [f"{first.name} was the one who told the Clans."]
            choices["source"] = choice("Who spoke for the Clan?", "source")
        elif len(chain) == 1:
            block["source"] = [f"{first.name} heard it straight from {voice}."]
        else:
            block["source"] = [f"{first.name} was there when {voice} spoke."]
    else:
        return

    if own_role and direct:
        # Only rephrase a simple promotion. Keep a named mentor or reason.
        role = parts[2]
        article = "an" if role[:1].lower() in "aeiou" else "a"
        if words == f"{speaker.name} is now {article} {role}.":
            block["intro"] = [f"I'm {article} {role} now!"]
            if not official:
                choices["source"] = choice("Did the other Clans hear?", "source")
                block["source"] = [f"Yes! {voice} called my name at the Gathering."]
    if topic == "death":
        if close:
            block["thanks"] = ["As long as you like. We don't have to talk."]
            block["think"] = ["I'll give you some space. Come find me when you're ready."]
        elif guarded:
            block["thanks"] = ["I thought you ought to know."]
            block["think"] = ["I'll leave you be."]
        else:
            block["thanks"] = ["So am I. It's hard to believe."]
    elif topic == "litter":
        members = [ident for ident in fact.get("actors", ()) if ident != fact.get("announcer")]
        if fact.get("litter_size", len(members)) == 1:
            choices["thanks"] = choice("I hope the little one settles in.", "thanks")
            block["thanks"] = [
                "I bet that little nose is in everything already!" if close
                else "Me too." if guarded
                else "I hope so. A warm nest helps." if direct
                else "I wonder which den the little one will sneak into first."
            ]
        elif close and members:
            choices["thanks"] = choice("Imagine trying to keep up with all those kits!", "thanks")
            block["thanks"] = ["I'd be ready for a nap before they were."]
        elif guarded:
            block["thanks"] = ["I hope so, too."]
    elif topic == "role":
        if own_role:
            choices["thanks"] = choice("I'm proud of you!" if close else "Congratulations.", "thanks")
            block["thanks"] = [
                "I was hoping you'd say that." if close
                else "Thanks." if guarded
                else "Thanks! I'm still getting used to it."
            ]
        elif close:
            choices["thanks"] = choice("I'd have cheered loud enough to wake a badger!", "thanks")
            block["thanks"] = ["One of these days you'll have to show me." if direct else "I'd have joined in."]
        elif guarded:
            block["thanks"] = ["Time will tell."]


def _assessment_replies(block, fact, tone):
    own = (
        fact.get("firsthand")
        and fact.get("speaker") in fact.get("actors", ())
        and fact.get("speaker") == fact.get("subject")
    )
    close = tone == "close"
    guarded = tone == "guarded"
    state = fact.get("assessment_result")
    if state not in ("passed", "practice", "withdrawn", "recovery_review", "deferred", "try_again"):
        state = "practice" if fact.get("training_check") else "passed" if fact.get("passed") else "try_again"

    if own:
        if state == "passed":
            reply = "I knew you could do it!" if close else "Congratulations."
            answer = "I’ve been waiting to tell you! I can’t stop purring." if close else "Thanks. It still feels strange saying it."
        elif state == "practice":
            reply = "Were you nervous?" if close else "How did it feel?"
            answer = (
                "A little! I kept thinking about where to put my tail." if close
                else "I’d rather talk to my mentor about it." if guarded
                else "It’s different when you know someone’s watching every pawstep."
            )
        elif state == "recovery_review":
            reply = "I’m glad you stopped. How are you feeling?"
            answer = (
                "Better for saying it out loud. Thanks for asking." if close
                else "I’d rather rest for now." if guarded
                else "Tired. I’ll be glad of my nest tonight."
            )
        elif state == "withdrawn":
            reply = "You can tell me about it if you like." if close else "I hope you get another chance."
            answer = "Maybe later. For now, I’m glad you’re here." if close else "Me too."
        elif state == "deferred":
            reply = "Hard to hunt when everything’s hiding."
            answer = "Even the mice have more sense than to go out in that cold."
        else:
            reply = "One rough day doesn’t change what I think of you." if close else "Good luck next time."
            answer = (
                "I was dreading telling you. I’m glad I did." if close
                else "Thanks." if guarded else "I’ll keep at it."
            )
    else:
        reply, answer = {
            "passed": ("That’s wonderful news!", "I thought you’d be pleased." if close else "I’m happy for them."),
            "practice": ("I hope they had a good hunt.", "It’s good to see them getting out there."),
            "withdrawn": ("I hope everything’s all right.", "So do I."),
            "recovery_review": ("I’m glad there’s time to rest.", "It’s hard to be patient when you’re that close to your warrior name."),
            "deferred": ("There’ll be better days to hunt.", "Let’s hope the prey thinks so, too."),
            "try_again": ("I hope the next one goes well.", "So do I. It’s hard having to wait."),
        }[state]
    if guarded and state == "passed":
        reply, answer = ("Congratulations.", "Thanks.") if own else ("Good to know.", "That’s all I had to say.")
    block["intro_choices"]["thanks"]["text"] = reply
    block["thanks"] = [answer]


def _training_conversation(block, fact, speaker, player, owner, tone):
    from .camp_news import training_story
    from dialogue.voices import disposition, temperament, upbringing

    block["intro"] = [training_story(fact, speaker, player, owner)]
    young = getattr(player, "moons", 12) < 6
    catch = fact["topic"] == "assessment_catch"
    own = fact.get("firsthand") and speaker.ID == (
        fact.get("origin", {}).get("hunter") if catch else fact.get("subject")
    )
    state = "catch" if catch else fact.get("assessment_result")
    close = tone == "close"
    wary = tone == "guarded"
    if young:
        if fact.get("firsthand"):
            prompt, answer = {
                "passed": ("So what happens now?", "The Clan leader gives apprentices their warrior names at a ceremony. That’s when everybody gets to cheer."),
                "practice": ("What’s practice?", "You try something over and over till you can do it. You can start with a ball of moss."),
                "catch": ("Was it hard?", "You have to keep very still. Even the tip of your tail. See if you can do it."),
                "deferred": ("Why wait?", "It’s easier to hunt when the weather’s good. There’s no hurry."),
                "withdrawn": ("Can you just stop?", "Of course. You can always tell the cat you’re with if you need to come home."),
                "recovery_review": ("Do naps help?", "They do. Your body gets a chance to mend while you sleep."),
                "try_again": ("Do you only get one try?", "No, little one. Nobody learns it all at once."),
            }.get(state, ("What’s an apprentice?", "A cat who’s old enough to start learning how to help the Clan."))
            block["intro_choices"]["source"] = choice(prompt, "source")
            block["source"] = [answer]
        elif fact.get("chain"):
            block["intro_choices"]["source"] = choice("Who told you?", "source")
        label, answer = {
            "passed": ("I’ll cheer really loud!", "Save some breath for the other cats!" if close else "I bet you will."),
            "practice": ("I can sneak, too!", "Let’s see those quiet paws, then."),
            "catch": ("I want to catch one!", "Start with a moss ball. They don’t bite."),
            "deferred": ("I’d stay in my nest.", "Good idea. Is there room for me?" if close else "It’s warm in there."),
            "withdrawn": ("I like being home.", "Me too."),
            "recovery_review": ("I can be quiet.", "I’d like that. Thank you." if own else "That’s kind of you."),
            "try_again": ("I had to practice jumping.", "And I bet you got better at it, too."),
        }.get(state, ("Oh!", "Mm."))
        block["intro_choices"]["thanks"] = choice(label, "thanks")
        block["thanks"] = [answer]
        block["intro_choices"]["think"] = choice("I’m going back to my nest.", "think")
        block["think"] = ["Off you go, then."]
    if wary:
        if own and not young:
            block["intro_choices"]["source"] = choice("Want to talk about it?", "source")
            block["source"] = ["With you? No." if disposition(speaker, player) == "hostile" else "Maybe another time."]
            block["thanks"] = ["Mm."]
        elif not young and not own:
            block["thanks"] = ["That’s all I know."]
        if young:
            block["thanks"] = ["Run along now."]
        block.pop("thanks_scene_effects", None)
        return
    if not own or state not in ("passed", "practice", "catch") or len(block["intro_choices"]) >= 4:
        return
    if not (close or young):
        return
    # Teach one small movement here. This isn't a completed training outing.
    home, voice = upbringing(speaker), temperament(speaker)
    if catch and fact["origin"]["prey"] == "fish":
        label = "Show me how you fish."
        answer = "Pretend my tail’s a fish. Wait for it to come close… now! Scoop it toward you."
    elif home == "kittypet":
        label = "How did you learn to stalk?"
        answer = "My housefolk used to drag a bit of string along the floor. Here, pretend my tail’s the string. Wait for it to twitch."
    elif home in ("rogue", "loner"):
        label = "How do you get close?"
        answer = "Feel the wind on your nose? That’s the side to hunt from. A mouse that smells you is a mouse you won’t eat."
    elif voice == "wry":
        label = "Show me how to creep up on you."
        answer = "Right. I’m a very important mouse. You’re doing fine so far, except for that great big tail sticking up behind you."
    elif voice == "blunt":
        label = "How do I walk that quietly?"
        answer = "Slow down. Put your paw where mine was. Good. Now the next one."
    else:
        label = "Can you show me how to stalk?"
        answer = "Come stand beside me. Feel how the moss gives under your paw? Try to lift it so slowly the moss hardly moves."
    block["intro_choices"]["show"] = choice(label, "show")
    block["show"] = [answer]
    block["show_scene_effects"] = effects("comfort", "respect")
    block[META]["replies"].append("show")


def conversation(fact, *, speaker=None, player=None, owner=None, game=None):
    tone = _tone(speaker, player)
    close = tone == "close"
    guarded = tone == "guarded"
    meta = dict(
        fact=deepcopy(fact),
        pledged=False,
        reveal="confidence" if fact["private"] else "intro",
        replies=[],
    )
    block = {META: meta}
    if fact["private"]:
        block.update(
            intro=["Can we slip away for a bit? Just us." if close else "Can we talk where it’s quiet?"],
            intro_choices={
                "promise": choice("I won't tell anyone.", "confidence"),
                "listen": choice("Go on. I’m listening.", "confidence"),
                "decline": choice("Can we talk later?", "leave"),
            },
            confidence=[fact["statement"]],
            confidence_choices={
                "support": choice("I'm glad you told me.", "support"),
                "space": choice("I'll give you a little quiet.", "space"),
            },
            support=["I knew I could tell you." if close else "Thanks for hearing me out."],
            space=["I could use a little quiet."],
            leave=["All right."],
            support_scene_effects=effects("trust", "comfort", amount=2),
        )
        meta["replies"] = ["support", "space"]
        if about_parent(fact, player):
            block["intro"] = ["I can tell you who it is. Are you sure you want to know?"]
            block["intro_choices"]["listen"] = choice("Yes. Who is it?", "confidence")
            block["intro_choices"]["decline"] = choice("I’m not ready to hear it.", "leave")
            block["leave"] = ["All right. You can ask me when you’re ready."]
            block["confidence_choices"]["support"] = choice("Will you sit with me for a bit?", "support")
            block["confidence_choices"]["space"] = choice("I need some time alone.", "space")
            block["support"] = ["Come here. We can stay as long as you like." if close else "Of course. I’ll stay."]
            block["space"] = ["I’ll give you some space. You know where to find me."]
        sentiment = fact.get("sentiment")
        if sentiment == "uneasy":
            block["confidence_choices"]["support"] = choice("Want me to sit with you?", "support")
            block["support"] = ["Please. I can breathe a little easier with you here."]
        elif sentiment == "rely":
            block["confidence_choices"]["support"] = choice("It's good to have someone like that.", "support")
            block["support"] = ["I’ve got you, too." if close else "It is. I ought to tell them."]
        if sentiment in ("uneasy", "rely") and speaker is not None and player is not None:
            from dialogue.voices import disposition, temperament

            voice = temperament(speaker)
            dear = disposition(speaker, player) == "devoted"
            block["intro"] = [{
                "quiet": "Wait. Could you stay a little longer? Just you." if dear else "Can we go somewhere quieter first?",
                "blunt": "Come here. I need you." if dear else "Just us, all right?",
                "wry": "I could use your ears. Both of them." if dear else "There are an awful lot of ears here. Walk with me?",
                "plain": "I’ve been wanting to tell you something." if dear else "Could we talk alone for a bit?",
            }[voice]]
            if disposition(player, speaker) in ("hostile", "guarded"):
                # The player can still choose kindness, but isn't made to offer it.
                block["intro_choices"]["decline"]["text"] = "I don’t want to talk about this."
                block["confidence_choices"]["space"]["text"] = "I’m going to go."
                block["space"] = ["Right. I’ll leave you alone."]
                block["leave"] = ["All right. Forget I asked."]
            if dear:
                block["support"] = [
                    "Please. Close enough that our fur touches." if sentiment == "uneasy"
                    else "I think I’d be lost without the pair of you."
                ]
        if fact.get("topic") == "border_hunt":
            kind = fact.get("hunt_kind")
            if kind in ("bitten", "fatal_attack", "chased"):
                response = "Stay here with me for a bit." if close else "Are you all right?"
                answer = "I'd like that." if close else "I'm still a bit shaken."
            elif kind == "stop":
                response, answer = "I'm glad you waited.", "So am I. That was too close."
            elif fact.get("hunter"):
                response = "I don't want to lose you over a rabbit." if close else "Was it worth the risk?"
                answer = "I know. I'll think twice next time." if close else "No. I should've let it go."
            else:
                response, answer = "That's a lot of trouble over one rabbit.", "Tell me about it."
            block["confidence_choices"]["support"] = choice(response, "support")
            block["support"] = [answer]
            block["source_choices"] = deepcopy(block["confidence_choices"])
            block["confidence_choices"]["source"] = choice("Where were you?", "source")
            block["source"] = [fact["source_text"]]
            meta["questions"] = ["source"]
        if fact.get("topic") == "camp_argument":
            response, answer, question, values = {
                "injured": (
                    "I hate that you got hurt. You were only trying to help." if close else "That must’ve hurt.",
                    "It scared me more than anything. I didn’t see it coming.",
                    "What made you step in?",
                    ("comfort", "trust"),
                ),
                "aggressor": (
                    "I care about you. But you know you owe them an apology." if close else "You owe them an apology.",
                    "I know. I wish I could take it back.",
                    "What happened after you struck them?",
                    ("respect",),
                ),
                "opponent": (
                    "You can tell me if you were scared." if close else "Were you scared too?",
                    "Terrified. One moment we were trading insults, the next someone was hurt.",
                    "What did you do?",
                    ("comfort", "like"),
                ),
            }[fact["role"]]
            block["confidence_choices"]["space"] = choice("I’ll let you catch your breath.", "space")
            block["space"] = ["Thanks. I needed to tell someone."]
            block["confidence_choices"]["support"] = choice(response, "support")
            block["support"] = [answer]
            block["support_scene_effects"] = effects(*values)
            block["source_choices"] = deepcopy(block["confidence_choices"])
            block["confidence_choices"]["source"] = choice(question, "source")
            block["source"] = [fact["source_text"]]
            meta["questions"] = ["source"]
        if fact.get("topic") == "conduct_observation":
            accused = speaker is not None and speaker.ID == fact.get("subject")
            block["confidence_choices"]["source"] = choice(
                "You heard that from them?" if accused else "How much did you see yourself?", "source"
            )
            block["confidence_choices"]["careful"] = choice(
                "I can't tell what you were thinking." if accused else "We don't know why they hesitated.",
                "careful",
            )
            block["source"] = [fact["source_text"]]
            block["careful"] = [
                "Neither can they. At least you’re willing to listen." if accused
                else "You’re right. I’d hate to start a rumor over a guess."
            ]
            block["careful_scene_effects"] = effects("respect", "trust")
            block["source_choices"] = {
                key: deepcopy(value)
                for key, value in block["confidence_choices"].items()
                if value["next_scene"] != "source"
            }
            meta["questions"] = ["source"]
            meta["replies"].append("careful")
    else:
        block.update(
            intro=[fact["statement"]],
            intro_choices={
                "source": choice("How did you hear about it?", "source"),
                "thanks": choice("I'm glad you told me." if close else "Thanks for telling me.", "thanks"),
                "think": choice("I should get going.", "think"),
            },
            source=[fact["source_text"]],
            thanks=["I'd want you to tell me, too." if close else "Mm." if guarded else "Of course."],
            think=["See you later, then." if close else "All right."],
            thanks_scene_effects=effects("like", "trust"),
        )
        meta["questions"] = ["source"]
        meta["replies"] = ["thanks", "think"]
        topic = fact.get("topic")
        if topic == "assessment_catch":
            if fact.get("firsthand"):
                block["intro_choices"]["thanks"]["text"] = "You must be proud of that catch."
                if fact.get("origin", {}).get("prey") == "fish":
                    block["thanks"] = ["I still remember the flash of silver when it turned!" if close else "I am. It took a steady paw."]
                else:
                    block["thanks"] = ["I keep going over that last pounce in my head!" if close else "I am. It took some practice."]
            else:
                block["intro_choices"]["thanks"]["text"] = "That sounds like a good catch."
                block["thanks"] = ["I’d have loved to see it."]
            block["thanks_scene_effects"] = effects("like", "respect")
        if topic in ("nursery_birth", "congratulations"):
            from .camp_news import spoken

            block["intro"] = [spoken(fact, speaker, player, owner, tone=tone)]
        if topic == "congratulations":
            own = fact.get("firsthand") and speaker is not None and speaker.ID == fact["origin"]["subject"]
            if own:
                label = "I’m glad they came to see you."
                answer = "Me too. It felt good to have them both there." if close else "So am I."
            else:
                label, answer = "That was kind of them.", "It’s nice when someone makes a fuss over you."
                if fact.get("firsthand"):
                    label = "I’m glad you two went over."
                    answer = "I wanted to be one of the first to say it!" if close else "I’m glad we did, too."
            block["intro_choices"]["thanks"]["text"] = label
            block["thanks"] = [answer]
            block["thanks_scene_effects"] = effects("like", "comfort")
        if topic == "nursery_birth":
            _nursery_replies(block, fact, speaker, player, tone)
        if topic == "arrival":
            from .arrival_accounts import account_text

            origin = fact["origin"]
            child = player is not None and player.ID in origin["members"]
            direct = fact["firsthand"]
            if player is not None and speaker is not None:
                story = account_text(origin, speaker.ID if direct else None, player.ID)
                if not direct:
                    if story.startswith(("The ", "You ")):
                        story = story[0].lower() + story[1:]
                    story = f"From what I heard, {story}"
                block["intro"] = [story]
            if child:
                label = "I wish I could remember that day."
                if not direct:
                    answer = "That’s all I heard. I’d have liked to see you then."
                elif origin["reception"] == "hostile":
                    answer = "None of that fuss was your fault."
                elif speaker is not None and speaker.ID in origin["carers"]:
                    answer = "I’m so glad you came to us." if close else "You were so small then."
                else:
                    answer = "I remember it like it was yesterday."
            elif direct and speaker is not None and speaker.ID in origin["carers"]:
                label = "I’m glad you were there for them."
                answer = "I’d do it all over again." if close else "I just wanted them warm and safe."
            else:
                label = "I’m glad someone took them in."
                answer = "So am I." if guarded else "Every kit deserves a warm nest."
            block["intro_choices"]["thanks"]["text"] = label
            block["thanks"] = [answer]
            block["thanks_scene_effects"] = effects("like", "comfort")
        if topic == "starting_family":
            block["intro_choices"]["thanks"]["text"] = (
                "Tell me more about them sometime." if close else "I'm glad you told me."
            )
            block["thanks"] = ["I will. There's plenty more." if close else "So am I."]
            block["thanks_scene_effects"] = effects("comfort", "trust")
        if topic == "family_reunion":
            own = fact.get("firsthand") and fact.get("subject") == fact.get("speaker")
            block["intro_choices"]["thanks"]["text"] = (
                ("I'm so glad you're all home." if close else "I'm glad you made it back.")
                if own
                else "I hope the family settles in well."
            )
            block["thanks"] = (
                ["It's good to be back." if not close else "I missed you."] if own else ["A warm nest should help."]
            )
            block["thanks_scene_effects"] = effects("comfort", "trust")
        if topic == "assessment":
            _assessment_replies(block, fact, tone)
        if topic in ("role", "litter", "death"):
            label, answer, values = {
                "role": ("Congratulations.", "Thank you.", ("like", "respect")),
                "litter": (
                    "I hope the kits settle in well.",
                    "It won’t be long before there are little pawprints all over camp.",
                    ("like", "comfort"),
                ),
                "death": (
                    "Will you stay with me a while?" if close else "I'm sorry to hear that.",
                    "Of course. I'm here." if close else "I wish I had better news.",
                    ("comfort",),
                ),
            }[topic]
            if topic == "role" and (
                fact.get("kind") != "ceremony" or not fact.get("firsthand")
            ):
                label, answer = "I wish them well.", "I wonder how they’ll get on."
            elif topic == "role" and close:
                label, answer = "Look at you! I'm so proud of you.", "That means a lot, coming from you."
            elif topic == "death":
                block["intro_choices"]["think"] = choice("I need a little time alone.", "think")
                block["think"] = ["I’ll be nearby if you want me." if close else "Of course. I’ll go."]
            block["intro_choices"]["thanks"]["text"] = label
            block["thanks"] = [answer]
            block["thanks_scene_effects"] = effects(*values)
    if all(value is not None for value in (speaker, player, owner, game)):
        from .milestone_replies import attach

        attach(block, fact, speaker, player, owner, game)
    if not fact["private"]:
        if fact.get("chain"):
            if fact.get("announcement") or "gathering" in fact.get("origin", {}):
                block["intro_choices"]["source"]["text"] = "Who was at the Gathering?"
            elif fact.get("kind") == "patrol":
                block["intro_choices"]["source"]["text"] = "Did you see it yourself?"
            else:
                block["intro_choices"]["source"]["text"] = (
                    "Who told you?" if fact["source_text"].endswith(" told me.")
                    else "How did you find out?"
                )
        if fact.get("firsthand"):
            block["intro_choices"]["source"]["text"] = "What did you see?"
            if fact.get("kind") == "ceremony":
                block["intro_choices"]["source"]["text"] = "How did it feel?"
                block["intro"] = [ceremony_opening(fact, speaker, player, owner, game)]
            elif fact.get("announcement"):
                clan = fact.get("announcing_clan")
                if speaker is not None and speaker.ID == fact["announcer"]:
                    question = "Do the other Clans know?"
                    block["source"] = ["Yes. I told them at the Gathering."]
                elif clan:
                    question = "Which Clan was that?"
                    block["source"] = [f"{fact['announced_by']} was speaking for {clan}."]
                else:
                    question = "You heard that yourself?"
                block["intro_choices"]["source"]["text"] = question
            elif fact.get("kind") == "patrol":
                block["intro_choices"]["source"]["text"] = (
                    "Where were you patrolling?" if fact["source_text"].startswith("I was on that patrol in ")
                    else "Did anyone see what happened?"
                )
            elif topic == "training_acquaintance":
                block["intro_choices"]["source"]["text"] = (
                    "What did you talk about?" if fact.get("visitor_speaking")
                    else "Could you hear what they said?"
                )
            elif topic == "assessment":
                block["intro_choices"]["source"]["text"] = (
                    "How did the hunt go?" if fact.get("training_check") and (fact.get("saw_prey") or fact.get("subject") == fact.get("speaker"))
                    else "Who went with you?" if fact.get("subject") == fact.get("speaker")
                    else "Were you out there too?"
                )
            elif topic == "assessment_catch":
                block["intro_choices"]["source"]["text"] = "Was that before your ceremony?"
            elif topic == "starting_family":
                block["intro_choices"]["source"]["text"] = "What made you tell me?"
                block["source"] = ["I like talking to you about them." if close else "I thought you might want to know."]
            elif topic == "nursery_birth":
                block["intro_choices"]["source"]["text"] = (
                    "What do you remember?" if player is not None and player.ID in fact["origin"]["members"]
                    else "What was it like?" if speaker is not None and speaker.ID == fact["origin"]["mother"]
                    else "What stood out to you?"
                )
            elif topic == "arrival":
                child = player is not None and player.ID in fact["origin"]["members"]
                block["intro_choices"]["source"]["text"] = (
                    "What do you remember most?" if child else "How did you feel about it?"
                )
                block["source"] = [{
                    "welcoming": "All those cats trying to help at once! I couldn’t help purring.",
                    "wary": "I kept wishing they’d let you rest." if child else "I wished they’d hold their questions until morning.",
                    "hostile": "All that fuss over a kit needing a home. It still gets under my pelt."
                    if len(fact["origin"]["members"]) == 1 else "I was angry. Those kits needed a home.",
                    "quiet": "I was glad of the quiet. It gave us a chance to catch our breath.",
                }[fact["origin"]["reception"]]]
            elif topic == "congratulations":
                own = speaker is not None and speaker.ID == fact["origin"]["subject"]
                block["intro_choices"]["source"]["text"] = (
                    "What did you say to them?" if own else "What did they say?"
                )
                block["source"] = [
                    "I thanked them both. I’m glad they came." if own
                    else f"{fact['origin']['name']} thanked us both."
                ]
            elif topic == "border_report":
                block["intro_choices"]["source"]["text"] = "Who told the Clan?"
        if topic in ("assessment", "assessment_catch") and speaker is not None and player is not None:
            _training_conversation(block, fact, speaker, player, owner, tone)
        if fact.get("announcement"):
            from . import death_words

            exchange = death_words.account(fact, speaker, player, owner)
            if exchange:
                death_words.attach(block, exchange)
            else:
                _gathering_news(block, fact, speaker, owner, tone)
        if fact.get("kind") == "patrol" and (fact.get("account") or (
                fact.get("warning") and getattr(player, "moons", 12) < 6)):
            from .patrol_accounts import for_kit, spoken

            young = getattr(player, "moons", 12) < 6
            storyteller = for_kit if young else spoken
            words, prompt, answer = storyteller(fact, speaker, player, owner)
            block["intro"] = [words]
            block["intro_choices"]["source"] = choice(prompt, "source")
            block["source"] = [answer]
            block["intro_choices"]["thanks"]["text"] = "Thanks for telling me."
            block["thanks"] = ["Any time, little one." if young and close else "Of course." if not guarded else "Mm."]
        block["source_choices"] = {
            key: deepcopy(value)
            for key, value in block["intro_choices"].items()
            if value["next_scene"] != "source"
        }
    return block


def selection(dialogue, game):
    from .talk_replies import KEY

    beginning = news.history(dialogue.you)
    return dict(
        talks=list(game.clan.talks),
        book=deepcopy(beginning.get(KEY)) if beginning is not None else None,
        had_book=beginning is not None and KEY in beginning,
        was_none=dialogue.you.history.beginning is None,
    )


def restore_selection(dialogue, game, saved):
    from .talk_replies import KEY

    game.clan.talks[:] = saved["talks"]
    beginning = news.history(dialogue.you)
    if beginning is None:
        return
    if saved["had_book"]:
        if dialogue.you.history.beginning is None:
            dialogue.you.history.beginning = {}
        dialogue.you.history.beginning[KEY] = deepcopy(saved["book"])
    else:
        beginning.pop(KEY, None)
        if saved["was_none"] and not beginning:
            dialogue.you.history.beginning = None


def actors(dialogue, fact, owner):
    result = {"y_c": dialogue.you, "t_c": dialogue.cat}
    for index, ident in enumerate(
        dict.fromkeys([*fact.get("actors", ()), *fact.get("chain", ())])
    ):
        if ident in owner.all_cats:
            result["r_c:" + str(index)] = owner.all_cats[ident]
    return result


def install_dialogue(cls, game, owner):
    if cls.__dict__.get("_ww_social_news_installed", False):
        return
    native_choose, native_effects = cls.choose_dialogue, cls.handle_scene_effects

    def choose(dialogue, possible, flirt=False):
        import i18n
        from scripts.game_structure.game.switches import Switch, switch_get_value

        enabled = (
            not flirt
            and not getattr(dialogue, "debug", False)
            and i18n.config.get("locale") == "en"
            and switch_get_value(Switch.talk_category) == "talk"
        )
        offered = (
            news.options(dialogue.cat, dialogue.you, owner, game) if enabled else {}
        )
        activity = (
            optional_callback(game, "native.social.activity.offer") if enabled else None
        )
        if (
            activity is not None
            and (plan := activity(dialogue.cat, dialogue.you)) is not None
        ):
            offered["plans"] = plan
        company = (
            optional_callback(game, "native.social.company.offer") if enabled else None
        )
        if (
            company is not None
            and (observation := company(dialogue.cat, dialogue.you)) is not None
        ):
            offered["company"] = observation
        lesson = (
            optional_callback(game, "native.social.lesson.offer") if enabled else None
        )
        if (
            lesson is not None
            and (account := lesson(dialogue.cat, dialogue.you)) is not None
        ):
            offered["lesson"] = account
        if enabled:
            from . import adult_learning, camp_company, family_confidences, faith_reflections, household_talk, war_council

            if ticket := family_confidences.offer(dialogue.cat, dialogue.you, owner, game):
                offered["family_confidence"] = ticket
            if ticket := household_talk.offer(dialogue.cat, dialogue.you, owner, game):
                offered["household"] = ticket
            if ticket := adult_learning.offer(dialogue.cat, dialogue.you, owner, game):
                offered["adult_advice"] = ticket
            if ticket := camp_company.offer(dialogue.cat, dialogue.you, owner, game):
                offered["camp_company"] = ticket
            if ticket := war_council.offer(dialogue.cat, dialogue.you, owner, game):
                offered["war_council"] = ticket
            if ticket := faith_reflections.offer(dialogue.cat, dialogue.you, owner, game):
                offered["faith_reflection"] = ticket
            from . import camp_whispers
            if ticket := camp_whispers.offer(dialogue.cat, dialogue.you, owner, game):
                offered["whisper"] = ticket
            runtime = getattr(game, "_wilder_worlds_runtime", None)
            if "interwoven-fates" in getattr(runtime, "selected", ()):
                from expansions.interwoven_fates import meeting_questions, private_sightings

                if ticket := meeting_questions.offer(dialogue.cat, dialogue.you, owner, game):
                    offered["meeting_question"] = ticket
                if ticket := private_sightings.offer(dialogue.cat, dialogue.you, owner, game):
                    offered["private_sighting"] = ticket
            from .arrival_accounts import offer as arrival_offer

            practice = optional_callback(game, "native.social.practice.offer")
            if practice is not None and (request := practice(dialogue.cat, dialogue.you)):
                offered["practice"] = request
            mood = optional_callback(game, "native.social.mood.offer")
            if mood is not None and (ticket := mood(dialogue.cat, dialogue.you)) is not None:
                offered["mood"] = ticket

            if (
                arrival := arrival_offer(dialogue.cat, dialogue.you, owner, game)
            ) is not None:
                offered["arrival"] = arrival
        before = selection(dialogue, game) if offered else None
        key, block = native_choose(dialogue, possible, flirt)
        if not offered:
            return key, block
        from .talk_replies import plain
        from dialogue.talk_responses import PROTECTED_KEYS

        check = dict(block)
        check.pop("_ww_supplemental_response_id", None)
        private_talk = (
            "household" in offered or "meeting_question" in offered or "family_confidence" in offered or "private_sighting" in offered
            or about_parent(offered.get("personal"), dialogue.you)
            or "listen" in offered.get("whisper", {}).get("options", {})
        )
        if not plain(key, check, PROTECTED_KEYS) and not (
            (private_talk or offered.get("lesson", {}).get("shared_lesson"))
            and household_talk.can_offer_alongside(key, check, PROTECTED_KEYS)
        ):
            return key, block
        dialogue._ww_news_offer = dict(
            options=offered,
            key=key,
            block=block,
            actors=dialogue.cat_dict,
            selection=selection(dialogue, game),
            response=getattr(dialogue, "_ww_response_id", None),
        )
        restore_selection(dialogue, game, before)
        key = "ww_social_topics"
        dialogue.cat_dict = {"y_c": dialogue.you, "t_c": dialogue.cat}
        dialogue.dialogue_cat_dict[key] = dialogue.cat_dict
        topics = menu(offered, player=dialogue.you)
        if "household" in offered:
            topics["intro"] = [household_talk.approach(dialogue.cat, offered["household"])]
        return key, topics

    def apply(dialogue, scene, block, cast):
        meta = block.get(META)
        if not isinstance(meta, dict) or meta.get("menu"):
            return native_effects(dialogue, scene, block, cast)
        if "activity" in meta:
            return
        if "household" in meta:
            from .household_talk import answer

            return answer(dialogue, scene, block, cast, native_effects, owner, game)
        if "arrival" in meta:
            from .arrival_accounts import apply as arrival_apply

            return arrival_apply(
                dialogue, scene, block, cast, native_effects, owner, game
            )
        if "lesson" in meta:
            provider = optional_callback(game, "native.social.lesson.apply")
            return (
                provider(dialogue, scene, block, cast, native_effects)
                if provider is not None
                else None
            )
        if "company" in meta:
            provider = optional_callback(game, "native.social.company.apply")
            return (
                provider(dialogue, scene, block, cast, native_effects)
                if provider is not None
                else None
            )
        fact = meta.get("fact")
        if fact is None:
            return
        speaker, player = dialogue.cat, dialogue.you
        ident = news.conversation_id(speaker, player, game, fact)
        receipt = news.memory(player, ident)
        if scene == meta["reveal"]:
            if receipt is not None:
                return
            if news.resolve(speaker, player, owner, game, fact) is None:
                return
        elif scene in meta.get("questions", ()):
            if (
                receipt is None
                or receipt["reply"] is not None
                or scene in receipt.get("questions", ())
            ):
                return
        elif scene in meta["replies"]:
            if receipt is None or receipt["reply"] is not None:
                return
        else:
            return
        from .leadership_journey import savepoint
        import random

        context = meta.get("reply_contexts", {}).get(scene)
        if context is not None:
            from .milestone_replies import valid

            if not valid(context, fact, speaker, player, owner, game):
                return
        with savepoint(owner, game, random):
            native_effects(dialogue, scene, block, cast)
            changed = (
                news.heard(speaker, player, owner, game, fact, pledged=meta["pledged"])
                if scene == meta["reveal"]
                else news.question(speaker, player, game, fact, scene)
                if scene in meta.get("questions", ())
                else news.reply(speaker, player, game, fact, scene, context=context)
            )
            if not changed:
                raise ValueError("The conversation could not be recorded.")
            if scene == "confidence" and fact.get("topic") in ("found_parentage", "birth_parentage"):
                news.remember_words(speaker, player, game, fact, "intro", fact["statement"], owner=owner)
            if not fact["private"] and scene in block:
                # Record only the branch reached. Unasked questions stay private.
                choice_set = "intro_choices"
                if scene in meta["replies"] and receipt and receipt.get("questions"):
                    choice_set = receipt["questions"][-1] + "_choices"
                prompt = next((
                    option["text"] for option in block.get(choice_set, {}).values()
                    if option.get("next_scene") == scene
                ), None)
                if scene == "intro" or prompt:
                    news.remember_words(speaker, player, game, fact, scene, " ".join(block[scene]), prompt, cast=cast)
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)

    cls.choose_dialogue, cls.handle_scene_effects = choose, apply
    cls._ww_social_news_installed = True


def install_talk(cls, game, owner):
    if cls.__dict__.get("_ww_social_topics_installed", False):
        return
    native_event, native_choices, native_adjust, native_refresh = (
        cls.handle_event,
        cls.create_choice_buttons,
        cls.adjust_text,
        cls.refresh_current_scene,
    )

    def bind(screen):
        from .name_cards import set_context

        people = list({cat.ID: cat for cat in screen.cat_dict.values()}.values())
        fact = (screen.chosen_text_value.get(META) or {}).get("fact") or {}
        labels = news.account_labels(fact, people) if "account_names" in fact else None
        if screen.dialogue_box is not None:
            set_context(screen.dialogue_box, people, whole=False, heard=labels)
        for widget in screen.choice_display.values():
            if hasattr(widget, "html_text"):
                set_context(widget, people, whole=False, heard=labels)

    def open_topic(screen, destination):
        dialogue = screen.dialogue_class
        offer = dialogue._ww_news_offer
        aside = None
        if destination == "ordinary" and "household" in offer["options"]:
            from . import household_talk

            ticket = household_talk.offer(dialogue.cat, dialogue.you, owner, game)
            if ticket == offer["options"]["household"]:
                aside = household_talk.change_subject(ticket, news.tick(game))
        if aside:
            key = "ww_social_change_subject"
            block = {META: {}, "intro": [aside]}
            cast = actors(dialogue, {}, owner)
        elif destination == "ordinary":
            restore_selection(dialogue, game, offer["selection"])
            key, block, cast = offer["key"], offer["block"], offer["actors"]
            dialogue._ww_response_id = offer["response"]
        elif destination == "family_confidence":
            from .family_confidences import conversation as family_conversation

            key = "ww_family_confidence"
            ticket = offer["options"][destination]
            block = family_conversation(dialogue.cat, dialogue.you, owner, game, ticket)
            cast = actors(dialogue, {"actors": list(ticket["parents"])}, owner)
        elif destination == "private_sighting":
            from expansions.interwoven_fates import private_sightings

            ticket = offer["options"][destination]
            key = "ww_private_sighting_question"
            if private_sightings.offer(dialogue.cat, dialogue.you, owner, game) == ticket:
                block = private_sightings.conversation(ticket)
            else:
                block = {META: {}, "intro": ["[You decide to wait.]"]}
            cast = actors(dialogue, {}, owner)
        elif destination == "meeting_question":
            from expansions.interwoven_fates import meeting_questions

            ticket = offer["options"][destination]
            key = "ww_meeting_question"
            if meeting_questions.offer(dialogue.cat, dialogue.you, owner, game) == ticket:
                block = meeting_questions.open_question(ticket)
                cast = actors(dialogue, {"actors": [ticket["origin"]["other"]]}, owner)
            else:
                block = {META: {}, "intro": ["[You decide to wait.]"]}
                cast = actors(dialogue, {}, owner)
        elif destination == "whisper":
            from . import camp_whispers
            key = "ww_social_whisper"
            ticket = offer["options"][destination]
            block = camp_whispers.open_topic(dialogue.cat, dialogue.you, owner, game, ticket)
            visible = [uid for action, item in block[META].get("whisper", {}).get("options", {}).items()
                       if action != "listen" for uid in (*item["actors"], *item["chain"])]
            cast = actors(dialogue, dict(actors=visible), owner)
        elif destination == "household":
            from .household_talk import conversation as household_conversation

            ticket = offer["options"][destination]
            key = "ww_social_household"
            block = household_conversation(dialogue.cat, dialogue.you, owner, game, ticket)
            cast = actors(dialogue, dict(actors=[ticket["other"]]), owner)
        elif destination == "adult_advice":
            from .adult_learning import conversation as advice_conversation

            key = "ww_adult_advice"
            block = advice_conversation(dialogue.cat, dialogue.you, owner, game, offer["options"][destination])
            cast = actors(dialogue, {}, owner)
        elif destination == "camp_company":
            from .camp_company import conversation as company_conversation

            key = "ww_camp_company"
            block = company_conversation(dialogue.cat, dialogue.you, owner, game, offer["options"][destination])
            cast = actors(dialogue, {}, owner)
        elif destination == "war_council":
            from .war_council import conversation as war_conversation

            key = "ww_war_council"
            block = war_conversation(dialogue.cat, dialogue.you, owner, game, offer["options"][destination])
            cast = actors(dialogue, {}, owner)
        elif destination == "faith_reflection":
            from .faith_reflections import conversation as reflection_conversation

            key = "ww_faith_reflection"
            ticket = offer["options"][destination]
            block = reflection_conversation(dialogue.cat, dialogue.you, owner, game, ticket)
            cast = actors(dialogue, {"actors": [ticket["source"]["cat"]]} if ticket["source"]["kind"] == "loss" else {}, owner)
        elif destination == "arrival":
            from .arrival_accounts import open_topic as arrival_topic

            value = arrival_topic(
                dialogue.cat, dialogue.you, owner, game, offer["options"][destination]
            )
            key = "ww_social_arrival"
            block = value["block"]
            cast = actors(dialogue, dict(actors=value["actors"]), owner)
        elif destination in ("plans", "company", "lesson", "mood", "practice"):
            topic = "activity" if destination == "plans" else destination
            provider = optional_callback(game, "native.social." + topic + ".open")
            value = (
                provider(dialogue.cat, dialogue.you, offer["options"][destination])
                if provider
                else dict(
                    block={
                        META: {},
                        "intro": ["This conversation is no longer available."],
                    },
                    actors=[],
                )
            )
            key = "ww_social_" + destination
            block = value["block"]
            cast = actors(dialogue, dict(actors=value["actors"]), owner)
        else:
            fact = news.resolve(
                dialogue.cat, dialogue.you, owner, game, offer["options"][destination]
            )
            key = "ww_social_" + destination
            block = (
                conversation(
                    fact,
                    speaker=dialogue.cat,
                    player=dialogue.you,
                    owner=owner,
                    game=game,
                )
                if fact
                else {
                    META: {},
                    "intro": ["I’d rather keep that to myself."],
                }
            )
            cast = actors(dialogue, fact or {}, owner)
            for identifier in block[META].get("reference_actors", ()):
                if identifier in owner.all_cats:
                    index = sum(key.startswith("r_c:") for key in cast)
                    cast["r_c:" + str(index)] = owner.all_cats[identifier]
        dialogue.cat_dict = cast
        dialogue.dialogue_cat_dict[key] = cast
        screen.chosen_text_key = key
        screen.chosen_text_value = block
        screen.chosen_text_object = {key: block}
        screen.cat_dict = cast
        screen.current_scene = "intro"
        screen._last_adjusted = None
        native_refresh(screen)
        bind(screen)

    def event(screen, event):
        import pygame_gui

        meta = screen.chosen_text_value.get(META)
        if isinstance(meta, dict) and event.type == pygame_gui.UI_BUTTON_START_PRESS:
            for key, button in screen.choice_buttons.items():
                if event.ui_element is button:
                    if meta.get("menu"):
                        destination = screen.choice_destinations[key]
                        if (
                            destination == "ordinary"
                            or destination
                            in screen.dialogue_class._ww_news_offer["options"]
                        ):
                            open_topic(screen, destination)
                            return
                        return native_event(screen, event)
                    if "family_confidence" in meta:
                        from .family_confidences import tell

                        dialogue = screen.dialogue_class
                        action = screen.choice_destinations[key]
                        if tell(dialogue.cat, dialogue.you, owner, game, screen.chosen_text_value, action):
                            from scripts.game_structure.game.switches import Switch, switch_set_value

                            cast = actors(dialogue, {"actors": [meta["told"]]}, owner)
                            dialogue.cat_dict = screen.cat_dict = cast
                            dialogue.dialogue_cat_dict[screen.chosen_text_key] = cast
                            switch_set_value(Switch.saved_clan, False)
                    if "meeting_question" in meta:
                        from expansions.interwoven_fates import meeting_questions

                        dialogue = screen.dialogue_class
                        action = screen.choice_destinations[key]
                        if action != "leave" and meeting_questions.respond(
                            dialogue.cat, dialogue.you, owner, game, screen.chosen_text_value, action
                        ):
                            from scripts.game_structure.game.switches import Switch, switch_set_value

                            switch_set_value(Switch.saved_clan, False)
                    if "private_sighting" in meta:
                        from expansions.interwoven_fates import private_sightings
                        from scripts.game_structure.game.switches import Switch, switch_set_value

                        dialogue = screen.dialogue_class
                        destination = screen.choice_destinations[key]
                        if destination != "leave":
                            ticket = meta["private_sighting"]
                            screen.chosen_text_value[destination] = [private_sightings.respond(dialogue.cat, dialogue.you, owner, game, ticket, destination)]
                            switch_set_value(Switch.saved_clan, False)
                    if "whisper" in meta:
                        from . import camp_whispers
                        dialogue = screen.dialogue_class
                        action = screen.choice_destinations[key]
                        if action != "leave":
                            ticket = meta["whisper"]
                            result = camp_whispers.share(dialogue.cat, dialogue.you, owner, game, ticket, action)
                            screen.chosen_text_value[action] = result or ["I’d rather leave it there."]
                            if result:
                                from scripts.game_structure.game.switches import Switch, switch_set_value
                                cast = actors(dialogue, ticket["options"][action], owner)
                                dialogue.cat_dict = screen.cat_dict = cast
                                dialogue.dialogue_cat_dict[screen.chosen_text_key] = cast
                                switch_set_value(Switch.saved_clan, False)
                    if "household" in meta:
                        screen.dialogue_class.handle_scene_effects(
                            screen.choice_destinations[key], screen.chosen_text_value, screen.cat_dict
                        )
                    if "adult_advice" in meta and screen.choice_destinations[key] == "listen":
                        from .adult_learning import teach
                        from scripts.game_structure.game.switches import Switch, switch_set_value

                        dialogue = screen.dialogue_class
                        screen.chosen_text_value["listen"] = [teach(dialogue.cat, dialogue.you, owner, game, meta["adult_advice"])]
                        switch_set_value(Switch.saved_clan, False)
                    if "camp_company" in meta and screen.choice_destinations[key] in (
                            "spend", "agree", "decline", "group_stories", "group_game", "group_bedding"):
                        from .camp_company import discuss, spend, spend_group
                        from scripts.game_structure.game.switches import Switch, switch_set_value

                        dialogue = screen.dialogue_class
                        destination = screen.choice_destinations[key]
                        args = (dialogue.cat, dialogue.you, owner, game, meta["camp_company"])
                        if destination == "spend":
                            line = spend(*args)
                        elif destination in ("agree", "decline"):
                            line = discuss(*args, destination)
                        else:
                            line = spend_group(*args, destination)
                        screen.chosen_text_value[destination] = [line]
                        switch_set_value(Switch.saved_clan, False)
                    if "war_council" in meta and screen.choice_destinations[key] != "leave":
                        from .war_council import discuss
                        from scripts.game_structure.game.switches import Switch, switch_set_value

                        dialogue = screen.dialogue_class
                        destination = screen.choice_destinations[key]
                        screen.chosen_text_value[destination] = [discuss(dialogue.cat, dialogue.you, owner, game, meta["war_council"], destination)]
                        switch_set_value(Switch.saved_clan, False)
                    if "faith_reflection" in meta and screen.choice_destinations[key] != "leave":
                        from .faith_reflections import answer
                        from scripts.game_structure.game.switches import Switch, switch_set_value

                        dialogue = screen.dialogue_class
                        destination = screen.choice_destinations[key]
                        screen.chosen_text_value[destination] = [answer(dialogue.cat, dialogue.you, owner, game, meta["faith_reflection"], destination)]
                        switch_set_value(Switch.saved_clan, False)
                    if "mood" in meta:
                        provider = optional_callback(game, "native.social.mood.act")
                        destination = screen.choice_destinations[key]
                        if provider is not None:
                            line = provider(
                                screen.dialogue_class.cat,
                                screen.dialogue_class.you,
                                meta["mood"],
                                destination,
                            )
                            if line is not None:
                                from scripts.game_structure.game.switches import Switch, switch_set_value

                                screen.chosen_text_value[destination] = [line]
                                switch_set_value(Switch.saved_clan, False)
                    if "activity" in meta:
                        destination = screen.choice_destinations[key]
                        if destination == "weekly":
                            provider = optional_callback(
                                game, "native.social.activity.review"
                            )
                            try:
                                if provider is None:
                                    raise ValueError(
                                        "These plans are no longer available."
                                    )
                                provider(screen, meta["activity"])
                            except ValueError as error:
                                screen.chosen_text_value["weekly"] = [str(error)]
                            else:
                                return
                        provider = optional_callback(game, "native.social.activity.act")
                        if provider is not None:
                            provider(
                                screen.dialogue_class.cat,
                                screen.dialogue_class.you,
                                destination,
                                screen.chosen_text_value,
                            )
                    if meta.get("lesson_action"):
                        provider = optional_callback(
                            game, "native.social.lesson.scene-act"
                        )
                        if provider is not None:
                            destination = screen.choice_destinations[key]
                            try:
                                provider(
                                    screen.dialogue_class,
                                    destination,
                                    screen.chosen_text_value,
                                )
                            except ValueError as error:
                                screen.chosen_text_value[destination] = [str(error)]
                                screen.chosen_text_value.pop(
                                    destination + "_choices", None
                                )
                    if meta.get("conference"):
                        provider = optional_callback(game, "native.social.lesson.act")
                        if provider is not None:
                            destination = screen.choice_destinations[key]
                            try:
                                provider(
                                    screen.dialogue_class.cat,
                                    screen.dialogue_class.you,
                                    destination,
                                    screen.chosen_text_value,
                                )
                            except ValueError as error:
                                screen.chosen_text_value[destination] = [str(error)]
                                screen.chosen_text_value.pop(
                                    destination + "_choices", None
                                )
                                meta["conference_finished"] = True
                    if (meta.get("reveal") == "confidence" and key in ("promise", "listen")
                            and news.resolve(screen.dialogue_class.cat, screen.dialogue_class.you,
                                             owner, game, meta["fact"]) is None):
                        block = screen.chosen_text_value
                        block["confidence"] = ["Actually… I’d rather keep that to myself."]
                        block.pop("confidence_choices", None)
                        meta["reveal"] = None
                    elif key == "promise":
                        meta["pledged"] = True
        return native_event(screen, event)

    def choices(screen):
        meta = screen.chosen_text_value.get(META)
        if (
            isinstance(meta, dict)
            and not meta.get("menu")
            and (
                screen.current_scene == meta.get("reveal")
                or screen.current_scene in meta.get("questions", ())
            )
        ):
            screen.dialogue_class.handle_scene_effects(
                screen.current_scene, screen.chosen_text_value, screen.cat_dict
            )
        result = native_choices(screen)
        if isinstance(meta, dict):
            bind(screen)
        return result

    def adjust(screen, text):
        if META in screen.chosen_text_value:
            return escape(text, quote=False)
        return native_adjust(screen, text)

    def refresh(screen):
        screen._last_adjusted = None
        result = native_refresh(screen)
        if META in screen.chosen_text_value:
            bind(screen)
        return result

    (
        cls.handle_event,
        cls.create_choice_buttons,
        cls.adjust_text,
        cls.refresh_current_scene,
    ) = event, choices, adjust, refresh
    cls._ww_social_topics_installed = True
