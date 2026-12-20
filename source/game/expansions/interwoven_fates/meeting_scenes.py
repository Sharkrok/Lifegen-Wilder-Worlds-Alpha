def reply(key, label, text, **effects):
    return dict(id=key, label=label, text=text, effects=effects)


def scene(key, prompt, *replies, requires=()):
    return dict(id=key, prompt=prompt, replies=replies, requires=requires)


SCENES = (
    scene(
        "quiet_company",
        "{partner} tucks their paws under them. “Mind if we just sit for a bit?”",
        reply(
            "stay",
            "Stay and enjoy the quiet",
            "You settle in. After a while, you realize your tails are twitching in time.",
            comfort=4,
            trust=2,
        ),
        reply(
            "ask",
            "Ask what they would like to talk about",
            "“Anything you like,” you say. {partner} considers this. “All right. Have you ever actually seen a squirrel fall out of a tree?”",
            like=3,
            respect=2,
        ),
    ),
    scene(
        "future",
        "“Say you had a whole day to yourself next season,” {partner} says. “What would you do with it?”",
        reply(
            "share",
            "Share one of your hopes",
            "“I’d follow my nose until I found somewhere I’d never been.” {partner} tips their head. “Which way would you go first?”",
            trust=3,
            comfort=2,
        ),
        reply(
            "return",
            "Ask about their hopes first",
            "“Me?” {partner} stretches out a paw. “Sleep until sunhigh. Then I’d turn over and sleep a little longer.”",
            like=3,
            respect=2,
        ),
    ),
    scene(
        "boundary",
        "{partner} stops just short of the scent line. “Stay on your side, will you? I’d like to finish one conversation without looking over my shoulder.”",
        reply(
            "respect",
            "Keep the boundary between you",
            "You settle a whisker’s length back from the scent line. {partner} sits opposite you. “Now, where were we?”",
            respect=4,
            trust=2,
        ),
        reply(
            "tease",
            "Lightly tease them, then stay on your side",
            "“Is my tail allowed over?” you ask, curling it around your paws. “Only if it comes alone,” {partner} says.",
            like=3,
            comfort=1,
        ),
        requires=("border",),
    ),
    scene(
        "rain",
        "The ground is wet. {partner} picks a firmer place to sit. “Careful there—the mud is deeper than it looks.”",
        reply(
            "near",
            "Find a dry place together",
            "You pick the driest patch you can find. A wet squelch gives you away. {partner} tries very hard to keep a straight face.",
            comfort=3,
            like=3,
        ),
        reply(
            "short",
            "Keep the visit short and arrange a better time",
            "“When the mud dries?” you suggest. {partner} pulls a paw free with a pop. “The sooner the better.”",
            respect=3,
            trust=2,
        ),
        requires=("wet",),
    ),
    scene(
        "cold",
        "{partner} lifts one paw, then another. “I’m glad you came. I just wish I could still feel my toes.”",
        reply(
            "brief",
            "Make the short visit count",
            "You trade the best bits of your day. By the time you part, you’re both standing on three paws.",
            comfort=3,
            respect=3,
        ),
        reply(
            "walk",
            "Walk together on opposite sides of the border",
            "“Race you to that bend.” You set off along the scent line. {partner} keeps pace on the other side, laughing when you break into a trot.",
            like=3,
            trust=2,
        ),
        requires=("cold", "border"),
    ),
    scene(
        "night",
        "“Psst. Over here.” You nearly jump out of your pelt. “Sorry,” {partner} whispers. “I didn’t want to wake half the forest.”",
        reply(
            "thank",
            "Thank them for being careful",
            "“Good thinking,” you whisper back. “My heart might start beating again in a moment.” {partner} stifles a laugh.",
            trust=4,
            respect=2,
        ),
        reply(
            "ordinary",
            "Ask about their day",
            "“How was your day?” {partner} lets out a long breath. “How much time have you got?”",
            comfort=4,
            like=2,
        ),
        requires=("night",),
    ),
    scene(
        "healer",
        "“Before you ask,” {partner} says, “I haven’t brought a single herb with me. Please tell me nothing hurts.”",
        reply(
            "company",
            "Give them a break from healing",
            "“Only my pride. I tripped over my own paws on the way here.” {partner} purrs. “Good. I’m fresh out of cures for that.”",
            comfort=4,
            trust=3,
        ),
        reply(
            "listen",
            "Ask how they’re holding up",
            "“I was going to ask how you’re feeling.” {partner} blinks. “Me? Tired, mostly. It’s nice of you to ask.”",
            respect=4,
            trust=2,
        ),
        requires=("healer",),
    ),
    scene(
        "official",
        "{partner} sighs. “Do you know how many cats have asked me what to do today?”",
        reply(
            "equal",
            "Tease them about giving orders",
            "“Should I guess, or is that an order?” {partner} snorts. “Oh, hush. I’m trying to forget.”",
            comfort=4,
            trust=2,
        ),
        reply(
            "space",
            "Let them pick the subject",
            "“What do you want to talk about?” For a moment {partner} looks stumped. “Anything but patrols.”",
            respect=3,
            comfort=3,
        ),
        requires=("official",),
    ),
    scene(
        "apprentice",
        "“If one more cat asks how my training’s going, I’ll scream,” {partner} mutters.",
        reply(
            "friend",
            "Change the subject",
            "“Fine. What’s the worst thing you’ve ever eaten?” {partner} answers so fast you wonder how long they’ve been waiting for someone to ask.",
            comfort=4,
            like=3,
        ),
        reply(
            "encourage",
            "Remind them how far they’ve come",
            "“Bet you’d surprise the kit you used to be.” {partner} looks down at their paws. “I suppose I would.”",
            trust=3,
            respect=2,
        ),
        requires=("apprentice",),
    ),
    scene(
        "awkward",
        "“I nearly turned back,” {partner} admits. “I didn’t want another fight.”",
        reply(
            "hear",
            "Give them time to speak first",
            "You wait. {partner} picks at a bit of dirt, then starts again. “There’s one thing I want you to hear.” This time you let them finish.",
            trust=3,
            comfort=2,
        ),
        reply(
            "honest",
            "Say you would rather begin carefully",
            "“Let’s start small. Just a few words, and if we get angry, we stop.” {partner} nods. “I can do that.”",
            respect=3,
            trust=2,
        ),
        requires=("strained",),
    ),
    scene(
        "familiar",
        "{partner} shifts to make room. “I was hoping you’d come.”",
        reply(
            "settle",
            "Settle into the offered space",
            "You settle into the spot beside {partner}. “You saved me the warm bit.” “Don’t get used to it.”",
            comfort=4,
            like=2,
        ),
        reply(
            "ask",
            "Ask what made them want company",
            "“What did you want to do?” you ask. “This,” {partner} says, tucking their paws in. “Just this.”",
            trust=3,
            comfort=3,
        ),
        requires=("comfortable",),
    ),
    scene(
        "different_clans",
        "“If we met on patrol tomorrow, would you say hello?” {partner} asks. “Or would we walk straight past each other?”",
        reply(
            "explain",
            "I’d find a way to say hello.",
            "“I’d give you a nod, at least.” {partner} dips their head so solemnly you almost laugh. “Like that?”",
            respect=4,
            trust=2,
        ),
        reply(
            "question",
            "Ask how they see it before answering",
            "“What would you do?” {partner} tries to look straight past you. One ear turns your way. “I’m afraid that would give me away.”",
            trust=3,
            respect=3,
        ),
    ),
    scene(
        "mates",
        "{partner} takes a step toward you. “I missed you.”",
        reply(
            "affection",
            "Stay here together as mates",
            "You touch noses. {partner} leans into you, purring so hard you can feel it in your ribs. You spend the rest of your time alone together.",
            like=3,
            comfort=4,
            romance=3,
        ),
        reply(
            "talk",
            "Ask to just sit and talk",
            "“Could we just talk for a bit?” you ask. “Of course.” {partner} settles a little way off. “Tell me about your day.”",
            comfort=4,
            trust=3,
        ),
        requires=("mates",),
    ),
    scene(
        "privacy",
        "{partner} drops their voice. “Can we keep this between us? I’d like one thing that doesn’t get passed from nest to nest.”",
        reply(
            "promise",
            "Agree to keep this conversation private",
            "“It stays here,” you promise. {partner} lets out a breath. “Good. Now I can actually enjoy seeing you.”",
            trust=4,
            comfort=2,
        ),
        reply(
            "boundaries",
            "Ask what you can share",
            "“What if someone asks about us?” you say. “Come find me first,” {partner} answers. “I’ll do the same for you.”",
            respect=3,
            trust=3,
        ),
    ),
)


def eligible(context, previous=None):
    choices = [row for row in SCENES if all(context.get(key) for key in row["requires"])]
    recent = (previous or {}).get("recent_topics")
    if not isinstance(recent, list):
        return choices
    fresh = [row for row in choices if row["id"] not in recent[-3:]]
    return fresh or choices


def strained(context, partner, actor):
    from dialogue.voices import disposition

    return (context["strained"] or disposition(partner, actor) in ("guarded", "hostile")
            or disposition(actor, partner) in ("guarded", "hostile"))


def recollection(scene_id, choice):
    return {
        ("risk", "private"): "secret",
        ("privacy", "promise"): "secret",
        ("risk", "together"): "together",
        ("risk", "uncertain"): "unsure",
        ("repair", "sorry"): "apology",
        ("repair", "go"): "space",
        ("together", "watch"): "bird",
        ("together", "nearby"): "company",
        ("boundary", "tease"): "tail",
        ("boundary", "respect"): "line",
        ("home", "miss"): "goodnight",
    }.get((scene_id, choice))


def broken_confidence(pair, context, partner, actor):
    from dialogue.voices import temperament

    last = pair.get("ww_weekly_meeting") or {}
    if not pair.get("revealed") or last.get("broken_by") != actor.ID:
        return None
    prompt = ("“You gave me your word.” {partner} blocks your path. “Did you think I wouldn’t hear?”"
              if temperament(partner) == "blunt" else
              "{partner} sits out of reach. “I thought I’d get to tell them in my own time. You promised.”")
    return scene("broken_confidence", prompt,
                 reply("own_it", "I should have asked you first.",
                       "“I should have asked you first. I’m sorry.”\n“I needed you to ask before you told them. Give me a little time.”", trust=1),
                 reply("defend", "I couldn’t keep lying.",
                       "“I couldn’t keep lying.”\n“Then you could have told me that.” {partner} turns away.", trust=-3),
                 reply("space", "Give them space.",
                       "You step aside. {partner} walks past, then pauses. “I’ll come find you when I’m ready.”", respect=1))


def recall(last, context, partner, actor):
    from dialogue.voices import disposition, temperament, upbringing

    if not last or not last.get("met") or last.get("speaker") != actor.ID:
        return None
    if last.get("mates") != context["mates"] or not 0 < context["tick"] - last["tick"] <= 8:
        return None
    memory = last.get("memory")
    tone = temperament(partner)
    close = disposition(partner, actor) in ("devoted", "close")
    tense = strained(context, partner, actor)
    if memory in ("space", "apology"):
        if memory == "apology":
            line = ("“I heard you say you were sorry. I’m still sore about it.”" if tense else
                    "“You let me finish last time.” {partner} looks up. “I kept thinking about that on the way home.”")
        else:
            line = ("“You said we could try another day. I can manage a little while.”" if tense else
                    "“I’m glad you didn’t press me to stay.” {partner} sits down. “I’ve got more time tonight.”")
        return scene("after_space", line,
                     reply("listen", "What do you need from me?",
                           "“What do you need from me?”\n“Don’t tell me how I feel. Ask me. Like you just did.”", trust=3),
                     reply("pace", "We can take it slowly.",
                           "“We can take it slowly.” You wait for {partner} to choose where to sit.", respect=2))
    if context.get("public_bond") and memory in ("secret", "unsure", "together"):
        return None
    if memory == "secret":
        question = ("“You gave me your word. Did you keep it?”" if tense or tone == "blunt" else
                    "“Do you remember what you promised me?” {partner} glances over your shoulder. “About keeping this between us?”")
        secret = ("“I remember.”\n“Good.” {partner} keeps one ear turned toward the trees." if tense else
                  "“I remember.” {partner} lets out a long breath. “I wanted one place where I could just be with you.”")
        release = ()
        if not tense and close and not context.get("public_bond"):
            release = (reply("agree", "Could we tell them together?",
                             "“Could we tell them together?”\n{partner} is quiet for a long time. “Yes. But I want to be beside you when we do.”", trust=2),)
        return scene("our_secret", question,
                     reply("remember", "I remember.", secret, trust=2),
                     *release,
                     reply("worried", "Are you afraid someone saw us?",
                           "“Are you afraid someone saw us?”\n“Every time a patrol comes back I think I’m about to hear your name.”",
                           comfort=1))
    if tense:
        return None
    if memory in ("unsure", "together"):
        if memory == "unsure":
            line = "“You said you didn’t know what you’d do if they found out.” {partner} hesitates. “Do you know now?”"
        elif close:
            line = "“I tried saying it to my reflection. Your name, and how much you mean to me. It sounded so easy when we said we’d do it together.”"
        else:
            line = "“When you said you’d stand by me, did you mean in front of your leader too?”"
        return scene("standing_by_you", line,
                     reply("stand", "I’d be right beside you.",
                           "“I’d be right beside you.”\n“Even if my voice shakes?”\n“Especially then.”", trust=3),
                     reply("scared", "I’m still afraid.",
                           "“I’m still afraid.” {partner} shuffles closer. “So am I. We can be afraid together.”", comfort=2))
    if memory == "tail":
        if tone == "blunt":
            prompt = "“Same rule as last time.” {partner} points at your tail. “That bit can cross. The rest of you stays there.”"
        else:
            prompt = "{partner} cranes their neck to look behind you. “Is your tail coming to visit again?”"
        return scene("tail_visit", prompt,
                     reply("wave", "Let your tail do the talking.",
                           "You wave the tip of your tail. {partner} dips their head gravely. “A pleasure to see you again.”", like=3),
                     reply("serious", "I was nervous last time.",
                           "“I made that joke because I was nervous.” {partner} sits down. “I know. I was glad one of us could think of something to say.”",
                           trust=2, comfort=2))
    if memory == "line":
        return scene("side_by_side",
                     "{partner} walks a few steps along the scent line. “You stayed on your side last time. Think we could walk a little way like this?”",
                     reply("walk", "Walk beside them.",
                           "You match your stride to theirs. Two trails of pawprints run side by side, with the scent marks between them.", trust=3),
                     reply("stay", "I’d rather stay here.",
                           "“Here’s far enough for me.” {partner} turns back. “Good. I was hoping you’d say that.”", respect=2))
    if memory == "goodnight":
        if not context["mates"]:
            return scene("our_place",
                         "“You called it our place.” {partner} looks around. “I liked that.”",
                         reply("agree", "It is, isn’t it?",
                               "“It is, isn’t it?” For a while you sit together, watching the grass bend in the wind.", comfort=3),
                         reply("name", "Then it needs a name.",
                               "“How about Two Noses?” {partner} snorts. “I’m never letting you name anything again.”", like=2))
        prompt = ("“I tried it,” {partner} murmurs. “Saying goodnight instead of goodbye. I still missed you.”"
                  if close else "“I thought saying goodnight would make it easier to leave.” {partner} sighs. “It didn’t.”")
        return scene("parting", prompt,
                     reply("return", "I missed you too.",
                           "“I missed you too.” You feel {partner} relax against your shoulder.", comfort=3),
                     reply("listen", "Which part is hardest?",
                           "“Which part is hardest?”\n“The walk home. By the time I get there, I have to look as if I’ve been hunting.”", trust=3))
    if memory == "bird":
        line = ("“Don’t look up.” {partner} is fighting a grin. “Remember the rules? First one to spot a bird wins.”"
                if tone == "wry" else "“Another game?” {partner} is already looking up into the branches.")
        return scene("rematch", line,
                     reply("start", "Only if we start at the same time!",
                           "“You’ve had a head start!” A sleepy chirrup comes from right above you. This time you both point.", like=3),
                     reply("truce", "Call it a draw?",
                           "“A draw?” {partner} considers it. “Only if I get to count the one from last time.”", comfort=2))
    if memory == "company" and close:
        if upbringing(partner) == "kittypet":
            line = "“My housefolk used to sit with me like we did last time. One of them would be turning the leaves of a book. I’d wait for the rustle.”"
        elif tone == "quiet":
            line = "“I liked it last time. I didn’t have to think of anything to say.”"
        else:
            line = "“I left you the same spot.” {partner} pats the ground. “Unless you’d like mine this time?”"
        return scene("same_spot", line,
                     reply("close", "Settle down together",
                           "You tuck your paws under you. A moment later you feel the soft weight of {partner}’s chin on your shoulder.", comfort=3),
                     reply("talk", "I could use a listening ear tonight.",
                           "“Last time I wanted quiet. Tonight…”\n“I’ve got two good ears,” {partner} says. “Go on.”", trust=2))
    return None


def boundary_prompt(partner, actor, mates):
    from dialogue.voices import disposition, temperament, upbringing

    close = disposition(partner, actor) in ("close", "devoted")
    tone = temperament(partner)
    rank = str(getattr(getattr(partner, "status", None), "rank", ""))
    if close and mates:
        if upbringing(partner) == "kittypet":
            return "“I used to think the fence round my garden was high.” {partner} sighs. “I could hop over it to see you, though. Better stay there.”"
        if tone == "wry":
            return "“One more step and I’m rubbing cheeks with you.” {partner} purrs. “And how would you explain my scent to your Clan?”"
        return "{partner} leans towards you, then draws back. “Stay there. If I get your scent on me, I’ll have to wash it off. I hate that part.”"
    if rank in ("leader", "deputy"):
        return "“Stay on your side, please.” {partner} glances down the scent line. “What am I supposed to tell my patrol if they see me letting you cross?”"
    if "apprentice" in rank:
        if close:
            return "“Don’t come any closer.” {partner} lowers their voice. “My mentor can tell which way a mouse went yesterday. Imagine what your pawprints would tell them.”"
        return "{partner} points at the scent mark with their nose. “Can we talk from here? I’m meant to chase you off if you cross.”"
    if tone == "quiet":
        return "{partner} stops at the scent line. “There’s fine. I can hear you.”"
    if tone == "blunt":
        return "“Paws on your side.” {partner} taps the scent mark. “We can talk across it.”"
    if tone == "wry":
        return "“Mind your paws,” {partner} says, whiskers twitching. “I’d hate to have to chase you all the way back over that root.”"
    return None


def opening(original, context, partner, actor):
    from dialogue.voices import disposition

    if original["id"] in ("border_friend", "border_apology"):
        return original
    tense = strained(context, partner, actor)
    if original["id"] == "boundary" and not tense:
        prompt = boundary_prompt(partner, actor, context["mates"])
        if prompt:
            original = dict(original, prompt=prompt)
    if tense and original["id"] not in ("after_space", "our_secret"):
        stance = disposition(partner, actor)
        if stance == "hostile":
            prompt = "“Make it quick.” {partner} doesn’t sit down. “What did you want?”"
        elif stance == "guarded":
            prompt = "“I almost didn’t come.” {partner} watches you. “Can we talk without snapping at each other?”"
        else:
            prompt = "You hesitate. {partner} stops a few paces away. “Is this close enough?”"
        original = scene("awkward", prompt,
                         reply("hear", "Let them speak first",
                               "“Go on. I’m listening.”\n“Then let me finish before you say anything.”", trust=2),
                         reply("honest", "I don’t want to argue.",
                               "“I don’t want to argue.” {partner} flicks an ear. “Then let’s take turns.”", respect=2))
    label = ("Can we start over?" if tense else "Do you ever wish I could come home with you?"
             if context["mates"] else "What’s it like when you go home?")
    return dict(original, replies=(*original["replies"], reply("linger", label, "")))


def pause():
    return scene("pause", "{partner} steps back. “Can we leave that for another night?”",
                 reply("space", "Of course. I won’t press you.", "“Of course.” You give {partner} room to pass.", respect=2),
                 reply("go", "Say goodnight", "You dip your head and turn for home."))


def after_disclosure(actor, partner, pair, owner, game):
    from dialogue.voices import disposition, temperament, upbringing
    from wilder_worlds_core.hearing_jurisdiction import current_group

    if not pair.get("revealed") or not pair.get("mate_reactions") or pair.get("stage") != "secret_mates":
        return None
    history = (partner.history.beginning or {}).get("brook_life_events") or ()
    told = set()
    for row in reversed(history):
        if not isinstance(row, dict) or not isinstance(row.get("details"), dict):
            continue
        details = row["details"]
        if row.get("kind") == "weekly_private_meeting":
            if row.get("involved") == [actor.ID, partner.ID] and isinstance(details.get("home_news"), str):
                told.add(details["home_news"])
            continue
        if row.get("kind") != "cross_clan_mate_reaction" or details.get("pair_key") != pair["key"]:
            continue
        ids = row.get("involved")
        if not isinstance(ids, list) or len(ids) != 3 or ids[1:] != [partner.ID, actor.ID]:
            continue
        if row.get("knowledge_witnesses") != dict(schema=1, ids=ids[:2]):
            continue
        mate = owner.all_cats.get(ids[0])
        if mate is None or current_group(mate, game.clan) != current_group(partner, game.clan):
            continue
        key = partner.ID + "|" + mate.ID
        kind = details.get("reaction")
        moon = row.get("moon")
        if type(moon) is not int or not 0 <= game.clan.age - moon <= 3:
            continue
        if pair["mate_reactions"].get(key) != dict(moon=moon, reaction=kind):
            continue
        if kind not in ("argument", "breakup", "welcome"):
            continue
        together = kind != "breakup"
        if (mate.ID in partner.mate) != together or (partner.ID in mate.mate) != together:
            continue
        receipt = f"{key}|{moon}|{kind}"
        if receipt in told:
            continue
        name = str(mate.name).replace("{", "{{").replace("}", "}}")
        stance = disposition(partner, actor)
        if stance in ("hostile", "guarded"):
            line = ("“Don’t ask.” {partner} steps out of reach. “What happened between me and "
                    + name + " is our business.”")
            options = (
                reply("respect_space", "“All right. I won’t ask.”",
                      "“All right. I won’t ask.” After a while, {partner} sits down beside you.", respect=2),
                reply("press", "“It involves me, too.”",
                      "“It involves me, too.”\n“Does that mean I have to tell you every word?”", trust=-2),
            )
        else:
            opening = {
                "breakup": f"“{name} left me. I keep waking up to tell them some silly thing I dreamt. Then I remember.” {{partner}} looks away. “I hate that bit.”",
                "argument": f"“{name} still wants to be my mate. I tried to curl up beside them. They took their moss and went to sleep somewhere else.”",
                "welcome": f"“{name} made room for me in the nest. All I could think was how long I’d waited to tell the truth.”",
            }[kind]
            if temperament(partner) == "blunt":
                opening = {
                    "breakup": f"“{name} ended it. Said we were through. There. Now you know.”",
                    "argument": f"“{name} and I had a row about you. We’re still mates. We’re sleeping apart.”",
                    "welcome": f"“{name} can live with me loving you. It’s the lying that hurt.”",
                }[kind]
            elif upbringing(partner) == "kittypet" and kind == "breakup":
                opening = f"“{name} left me. I haven’t felt this lost since the first night I slept away from my housefolk.”"
            close = stance in ("close", "devoted")
            line = "{partner} picks at a thorn between two claws. " + opening
            options = (
                reply("share_blame", "“I should’ve spoken up sooner.”",
                      "“I should’ve spoken up sooner.”\n“Both of us should have.” {partner} finally looks up.", trust=2),
                reply("listen_home", "“Do you want to talk about it?”",
                      "“Do you want to talk about it?” " + (
                          "{partner} leans against you. “I kept thinking, if I could just get here, you’d understand.”"
                          if close else "“I think that’s all I can manage for now.” You let the silence settle."
                      ), comfort=3 if close else 1),
                reply("dismiss_home", "“It’s over now, isn’t it?”",
                      "“It’s over now, isn’t it?” {partner} looks back across the border. “I still have to go home.”", trust=-3),
            )
        page = scene("news_from_home", line, *options)
        page.update(home_news=receipt, replies=list(options), requires=[])
        return page
    return None


def continue_talk(choice, context, partner, actor):

    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(partner, actor)
    quiet = temperament(partner) == "quiet"
    blunt = temperament(partner) == "blunt"
    funny = temperament(partner) == "wry"
    home = upbringing(partner)
    close = bond in ("close", "devoted")
    mates = context["mates"]
    if choice == "linger":
        if strained(context, partner, actor):
            return scene(
                "repair",
                "“Can we start over?” you ask.\n\n{partner} stares at the ground. "
                + ("“I came, didn’t I? Don't push it.”" if blunt else "“I don’t know. I’m still trying to work out why I came.”"),
                reply("wait", "“Take your time. I’ll wait.”",
                      "“Take your time,” you say. You lie down a tail-length away. Eventually {partner} sits down too.", comfort=2),
                reply("sorry", "“I wish I’d listened.”",
                      "“I wish I’d listened.”\n\n“Then listen now. I’m still hurt.” You let {partner} finish.", trust=3),
                reply("go", "“We can try another day.”",
                      "“Another day?” you offer. {partner} gives a small nod and turns for home.", respect=2))
        question = "Do you ever wish I could come home with you?" if mates else "What’s it like when you go home?"
        if not close:
            words = ("“You’re nosy. What’s it like in your den?”" if blunt or funny
                     else "“It’s loud. Sometimes I walk the long way back just to hear myself think.”")
        elif home == "kittypet":
            words = ("“My housefolk used to leave a cushion by the window. Big enough for two.” "
                     "{partner} looks down. “I wish I could show you.”")
        elif home in ("loner", "rogue"):
            words = ("“I used to sleep wherever I liked. Funny how much I miss that when I have to say goodbye to you.”"
                     if mates else "“I used to wake at every sound. Now if I can’t hear somebody snoring, I’m wide awake.”")
        elif mates:
            words = ("“Every night. Want me to sneak you in disguised as a very large mouse?”" if funny else
                     "“Yes. I’m sick of pretending I like sleeping alone.”" if blunt else
                     "“I leave a little room beside me.” {partner} traces a curve in the dirt. “About this much.”")
        else:
            words = ("“I like the bit before anyone else wakes up. You’d like it too.”" if quiet else
                     "“Someone always wants to know where I’ve been. I’m running out of ways to lose a squirrel.”")
        return scene(
            "home",
            "“" + question + "” you ask.\n\n" + words,
            reply("miss", "“I hate saying goodbye too.”" if mates else "“I’m glad we have this place.”",
                  ("“I hate saying goodbye too.” {partner} touches their nose to your ear. “Then let’s say goodnight instead.”"
                   if mates else "“I’m glad we have this place.” A purr answers you."), comfort=3, like=2),
            reply("tomorrow", "“What did your Clan say?”" if context.get("public_bond")
                  else "“What if someone finds out?”", ""),
            reply("stay_longer", "“Can I stay with you a little longer?”", ""))
    if choice in ("tomorrow", "stay_longer") and strained(context, partner, actor):
        return pause()
    if choice == "tomorrow":
        if context.get("public_bond"):
            return scene("after_word",
                         "“What did your Clan say?” you ask.\n“I’m tired of talking about what they think. What do you think?”",
                         reply("listen", "I’d rather hear how you feel.",
                               "“I’d rather hear how you feel.” {partner} leans closer. “Relieved. And still a little scared.”", comfort=2),
                         reply("rest", "We can leave it for tonight.",
                               "“We can leave it for tonight.” {partner} breathes out. “Thank you.”", respect=2))
        reception = context.get("reception")
        clan = context.get("neighbor_name")
        if close and clan and reception in ("hostile", "sympathetic"):
            if reception == "hostile":
                answer = ("“Let them ask whose side I’m on. I know what I’d say. Do you?”" if blunt else
                          f"“If our patrols ever met in a fight, {clan} would expect me to put my claws in you.” {{partner}} looks down. “I couldn’t.”")
            else:
                answer = (f"“I think {clan} might listen. If you stayed beside me, I could get the words out.”" if quiet else
                          f"“I could tell {clan}. I think they’d hear me out. What about yours?”")
        else:
            answer = ("“Then let them ask me. I won’t have you face them alone.”" if close and blunt else
                      "“Sometimes I think it’d be a relief.” {partner} swallows. “Do you think they’d make us choose?”"
                      if mates and close else "“I’d like to tell them myself. When I’m ready.”")
        return scene("risk",
            "“What if someone finds out?”\n\n" +
            answer,
            reply("together", "“We’ll face them together.”",
                  "“We’ll face them together.” {partner} lets out a long breath. “I was hoping you’d say that.”", trust=4),
            reply("private", "“I won’t give them your name.”",
                  "“I won’t give them your name.” {partner} studies your face. “I’ll keep yours safe too.”", trust=3, respect=1),
            reply("uncertain", "“I don’t know what I’d do.”",
                  "“I don’t know what I’d do.” {partner} flicks an ear. “At least you’re honest.”", respect=2))
    if choice == "stay_longer":
        options = [
            reply("watch", "“Let’s see who spots the first bird.”",
                  "“First one to spot a bird wins.” You’re still scanning the branches when {partner} points straight up. “You lose.”", like=3),
            reply("nearby", "“Just sit with me.”",
                  "“Just sit with me.” For a little while the only sound is the breeze stirring the leaves.", comfort=3),
        ]
        if mates and close:
            options.append(reply("tender", "Spend some time alone as mates",
                "“Come closer,” you murmur. {partner} presses their cheek to yours. For once, neither of you hurries home.",
                comfort=3, romance=4))
        else:
            options.append(reply("story", "“Tell me something funny.”",
                "“Tell me something funny.” By the time {partner} finishes the story about the frog in the elders’ den, your sides ache.", like=3))
        return scene("together",
            "“Can I stay with you a little longer?”\n\n" +
            ("{partner} winds their tail around yours. “I thought you’d never ask.”" if mates and close
             else "“A little longer.” {partner} makes room for you."), *options)
