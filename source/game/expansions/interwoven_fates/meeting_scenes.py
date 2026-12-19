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
        "“I know what your Clan would say,” {partner} ventures. “What do you think?”",
        reply(
            "explain",
            "Speak for yourself",
            "“Just between us? I don’t agree with every decision we make.” {partner} gives a small, rueful purr. “Neither do I.”",
            respect=4,
            trust=2,
        ),
        reply(
            "question",
            "Ask how they see it before answering",
            "“You first.” {partner} scuffs the ground. “I wish the cats who draw the borders had to walk them together once in a while.”",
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


def eligible(context):
    return [row for row in SCENES if all(context.get(key) for key in row["requires"])]


def opening(original, context, partner, actor):
    from dialogue.voices import disposition

    if original["id"] in ("border_friend", "border_apology"):
        return original
    tense = disposition(partner, actor) in ("guarded", "hostile") or context["strained"]
    if tense and context["mates"]:
        original = next(row for row in SCENES if row["id"] == "awkward")
    label = ("Can we start over?" if tense else "Do you ever wish I could come home with you?"
             if context["mates"] else "What’s it like when you go home?")
    return dict(original, replies=(*original["replies"], reply("linger", label, "")))


def continue_talk(choice, context, partner, actor):
    """A player can pursue a topic or take the short way home."""
    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(partner, actor)
    quiet = temperament(partner) == "quiet"
    blunt = temperament(partner) == "blunt"
    funny = temperament(partner) == "wry"
    home = upbringing(partner)
    close = bond in ("close", "devoted")
    mates = context["mates"]
    if choice == "linger":
        if bond in ("guarded", "hostile") or context["strained"]:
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
            reply("tomorrow", "“What if someone finds out?”", ""),
            reply("stay_longer", "“Can I stay with you a little longer?”", ""))
    if choice == "tomorrow":
        return scene("risk",
            "“What if someone finds out?”\n\n" +
            ("“Then let them ask me. I won’t have you face them alone.”" if close and blunt else
             "“Sometimes I think it’d be a relief.” {partner} swallows. “Do you think they’d make us choose?”"
             if mates and close else "“I’d like to tell them myself. When I’m ready.”"),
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
