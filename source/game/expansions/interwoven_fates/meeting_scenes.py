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
    scene(
        "make_plans",
        "{partner} glances toward the trees. “I don't know when I'll get away again. Shall we pick an evening next week?”",
        reply("dusk", "Agree to meet at dusk next week",
              "“Dusk, here again?” {partner} nods. “I'll try to finish my duties early.”", trust=3, comfort=2),
        reply("night", "Agree to meet at night next week",
              "“After the dens settle down, then.” {partner} smiles. “I'll look for you here.”", trust=3, comfort=2),
        reply("uncertain", "Leave the next meeting open",
              "“Let's see how things go.” {partner} nods. “All right. I'll catch you when I can.”", respect=2),
        requires=("comfortable",),
    ),
    scene(
        "patrol_tales",
        "“What’s the strangest thing you’ve ever come across on patrol?” {partner} asks.",
        reply("funny", "Tell them a funny story",
              "You tell {partner} about a startled frog that leapt over your paw. They insist a frog once landed on their mentor’s head.", like=4),
        reply("listen", "Ask about their patrols instead",
              "“What’s it like hunting where you live?” {partner} traces a little trail in the dirt, explaining the places their patrols visit.", trust=3, respect=2),
    ),
    scene(
        "childhood",
        "{partner} watches a leaf tumble past. “Were you always so serious about Clan borders when you were a kit?”",
        reply("share", "Share a memory from your childhood",
              "You find yourself telling a story you haven’t thought about in moons. {partner} listens without interrupting.", trust=4, comfort=2),
        reply("ask", "Ask what they were like as a kit",
              "“Terrible,” {partner} says solemnly. “At least, that’s what the elders keep telling me.” You both laugh.", like=4),
    ),
    scene(
        "parallel_hunt",
        "A tiny rustle interrupts your conversation. {partner} perks up. “How about we see which of us can get closest without making a sound?”",
        reply("join", "Try their challenge",
              "You both creep along your own side of the border until a twig breaks. {partner} looks down at their paw and grins. “You win.”", like=4, respect=2),
        reply("talk", "Ask them to teach you their technique",
              "{partner} shows you how they shift their weight before stepping on leaves. You try it, and they give an approving flick of their tail.", respect=4, trust=2),
        requires=("border",),
    ),
    scene(
        "waiting_for_you",
        "“I kept thinking about seeing you again.” {partner} looks away, then back at you. “I hope that doesn’t sound foolish.”",
        reply("glad", "Tell them you were looking forward to it too",
              "“It doesn’t. I’ve been hoping the week would hurry up.” {partner} relaxes and moves closer.", romance=4, comfort=3),
        reply("slow", "Tell them you're happy to take this slowly",
              "“We’ve got time.” {partner} nods. “I’m glad you’ll still be here while we work it all out.”", respect=3, trust=3),
        requires=("courting", "romance_open"),
    ),
    scene(
        "first_steps",
        "{partner} settles beside you. “Sometimes I wonder how different things would be if we'd grown up in the same Clan.”",
        reply("imagine", "Imagine a life together",
              "“Maybe we’d have hunted together as apprentices.” {partner} purrs. “And I’d have had an excuse to see you every day.”", romance=4, comfort=2),
        reply("present", "Say you are glad you met when you did",
              "“We found one another eventually.” {partner} bends their head toward yours. “I suppose that’s what matters.”", trust=3, romance=3),
        requires=("courting", "romance_open"),
    ),
    scene(
        "separate_nests",
        "“There’s a little space beside me in my nest,” {partner} says. “Some nights I wake up and almost expect you to be there.”",
        reply("reassure", "Tell them you miss them too",
              "You press your shoulder against theirs. {partner} shuts their eyes, leaning into the warmth for a while.", romance=4, comfort=4),
        reply("plan", "Promise to make time for each other again",
              "“Let’s pick another night before we go.” The two of you talk until you’ve both worked out when you might be free.", trust=4, comfort=2),
        requires=("mates",),
    ),
    scene(
        "ordinary_mates",
        "{partner} gives you a tired purr. “Can we forget about borders and patrols for a little while?”",
        reply("groom", "Groom their fur",
              "You smooth the fur along {partner}’s shoulders. Their purring grows louder as the tension eases from their body.", comfort=5, romance=2),
        reply("laugh", "Share something that made you laugh this week",
              "You tell them a ridiculous story from camp. {partner} laughs so suddenly that you both glance toward the trees, then laugh again.", like=4, romance=2),
        requires=("mates",),
    ),
    scene(
        "rain_signal",
        "Rain beads on {partner}’s whiskers. “Last time it poured like this I kept thinking, what if you were waiting and I couldn’t get here?”",
        reply("wait", "Agree on how long to wait",
              "“Until the light changes. After that we both go home.” {partner} touches noses with you. “Even if I’m only a few tail-lengths away?”", trust=4),
        reply("safe", "Tell them to stay safe",
              "“I’d sooner miss you for a week than spend the rest of my life wishing you’d stayed home.” For once, {partner} has nothing to say. They lean into you.", comfort=4),
        requires=("mates", "wet"),
    ),
    scene(
        "small_hours",
        "“I know how you sound when you’re trying to be quiet.” {partner} flicks an ear. “What do you sound like when you first wake up?”",
        reply("grumble", "Give them your sleepiest grumble",
              "{partner} makes an even worse noise. You bury your face in their shoulder to stifle a laugh.", like=3, comfort=2),
        reply("wish", "Admit you wish they could find out",
              "“I’d like just one morning when neither of us has to get up first and sneak away.” {partner} rests their cheek against yours.", romance=3, trust=2),
        requires=("mates", "comfortable"),
    ),
    scene(
        "what_to_call_it",
        "“When I get back, someone always asks where I’ve been.” {partner} studies a paw. “I nearly said I was out with someone I like.”",
        reply("slow", "Ask to take things slowly",
              "“I like you too. I’m still working out what that means.” {partner} relaxes. “Good. I thought I was the only one.”", trust=3),
        reply("glad", "Tell them how that sounds to you",
              "“Someone you like?” You can’t quite keep the delight out of your voice. “Say it again.”", romance=3, like=2),
        requires=("courting", "romance_open"),
    ),
)


def after_waiting(last, context, partner, actor):
    """Only the cat who made the trip can say they waited."""
    from dialogue.voices import disposition, temperament

    if (not isinstance(last, dict) or last.get("waited") != actor.ID or last.get("met") is not False
            or type(last.get("tick")) is not int or not 1 <= context["tick"] - last["tick"] <= 8):
        return None
    style = temperament(partner)
    if strained(context, partner, actor):
        reason = "“I’m here now. I’m not ready to talk about the last time.”"
    elif last.get("on_duty") is True:
        reason = "“I was on duty. I kept looking for someone to take my place. I couldn’t tell them why.”"
    elif disposition(partner, actor) not in ("devoted", "close"):
        reason = "“I couldn’t get away. Can we leave it at that for now?”"
    else:
        reason = {
            "quiet": "“I got as far as the entrance. I thought of all the questions I’d have to answer and I just stood there.”",
            "blunt": "“I lost my nerve. I hate saying it, but you deserve to hear it.”",
            "wry": "“I had a lovely excuse ready. The truth is I was scared. I’m sorry.”",
            "plain": "“I couldn’t bring myself to leave camp. Then I lay awake wondering how long you’d wait.”",
        }[style]
    waited = {
        "quiet": "“I hoped you’d gone home.” {partner} studies your paws. “Were you there long?”",
        "blunt": "“Next time, go home if I’m late. I mean it. I don’t want you caught on my account.”",
        "wry": "“I owe you a whole evening, then.” For once, {partner} isn’t smiling.",
        "plain": "“Every time I thought of you sitting there, I wanted to come looking for you.”",
    }[style]
    return scene("after_waiting", "Last time, every rustle sounded like {partner} coming to meet you. Now that you’re face to face, you hesitate.",
                 reply("ask_absence", "Ask what kept them", "“What happened last time?” you ask. " + reason, respect=2),
                 reply("admit_wait", "Tell them you waited", "“I waited for you.” " + waited, trust=2),
                 reply("let_pass", "Leave it alone tonight", "You let the question go. “Tell me about your day instead.” {partner} settles beside you.", comfort=2))


def passing_voices(last, context, partner, actor):
    from dialogue.voices import temperament

    if not context["mates"] or strained(context, partner, actor):
        return None
    if (isinstance(last, dict) and last.get("speaker") == actor.ID and last.get("met") is True
            and last.get("memory") == "held_back" and type(last.get("tick")) is int
            and 1 <= context["tick"] - last["tick"] <= 8):
        return scene("clear_air", "“About the last time we heard that patrol,” {partner} begins. “Did you think I didn’t want to be seen with you?”",
                     reply("hurt", "Admit that it hurt", "“For a moment I did.” {partner} touches your cheek. “I was afraid they’d follow you home.”", trust=3),
                     reply("understand", "Tell them you understood", "“I heard them too.” You brush shoulders. Neither of you draws away.", comfort=3))
    if not context["border"] or context["public_bond"] or not context["comfortable"]:
        return None
    warning = {
        "quiet": "{partner} pulls away mid-purr. A patrol is passing. One ear stays turned towards you.",
        "blunt": "“Wait.” {partner} draws back. “Patrol. Don’t give them anything to talk about.”",
        "wry": "“I’d rather not have an audience.” {partner} steps away as patrol voices drift closer.",
        "plain": "You lean in to touch noses. At the sound of a passing patrol, {partner} takes a quick step back.",
    }[temperament(partner)]
    return scene("passing_voices", warning,
                 reply("signal", "Wait, then agree on a signal", "Once the voices fade, you agree that a flick of the tail means danger. “That way you’ll know why I’ve moved away.”", trust=3),
                 reply("hold_back", "Give them some distance", "You stay where you are. Even after the last pawsteps fade, the gap between you feels a little too wide.", respect=2),
                 reply("ask_now", "Ask once the patrol passes", "“Are you ashamed of us?” you whisper at last. “No. I’m afraid of losing this.” {partner} rests their chin on your shoulder.", comfort=3))


def planned_reunion(plan, context, partner, actor):
    if not plan or context["tick"] < plan["due"] or context["tick"] - plan["due"] > 8:
        return None
    if context["tick"] == plan["due"]:
        if context["period"] != plan["period"]:
            prompt = ("{partner} perks up. “I thought I'd see you at " + plan["period"] + " if you were free. I'm glad you came.”" if plan.get("invited") else
                      "{partner} perks up. “Didn't we say " + plan["period"] + "? I'm glad we caught each other anyway.”")
            return scene("changed_plan", prompt,
                         reply("explain", "Explain that your duties changed", "“I had to find time when I could.” {partner} nods. “I'm here now, at least.”", trust=2, comfort=2),
                         reply("thank", "Thank them for making time", "You thank them for staying a little longer. {partner} settles beside you.", like=3, comfort=2))
        if not strained(context, partner, actor):
            prompt = ("{partner} is already sitting nearby. “You came! I wasn't sure you'd take me up on my invitation.”" if plan.get("invited") else
                      "{partner} is already sitting nearby. “You remembered! I was hoping we'd get to see each other again.”")
            return scene("planned_reunion", prompt,
                         reply("glad", "Tell them you looked forward to this", "You settle beside {partner}. You both have plenty to catch up on.", like=3, trust=3),
                         reply("again", "Arrange to meet at the same time next week", "“Same time next week?” {partner} purrs. “I'll look for you.”", comfort=3, trust=3))
        return None
    if plan.get("invited"):
        prompt = "“I wasn't sure whether you'd be free,” {partner} says. “I'm glad we found each other eventually.”"
    elif plan.get("attempted"):
        prompt = "“We missed each other last time.” {partner} looks relieved. “I'm glad we finally managed it.”"
    else:
        prompt = "“I wondered when I'd see you again,” {partner} says. “I thought we were going to meet a little sooner.”"
    return scene("missed_plan", prompt,
                 reply("sorry", "Acknowledge that the plan fell through", "“I'm sorry we missed each other. Shall we make the most of tonight?” {partner} makes room for you.", trust=2, comfort=2),
                 reply("space", "Say that regular meetings are difficult", "“I can't always know when I'll be free.” {partner} nods. “I suppose neither of us can.”", respect=3))


WAR_SCENES = ("war_between_us", "war_still_between_us", "peace_between_us")


def war_conversation(last, context, partner, actor):
    from dialogue.voices import temperament

    if "war" not in context:
        return None
    previous = (last or {}).get("war_conversation")
    if not isinstance(previous, dict):
        previous = {}
    phase = previous.get("scene")
    romantic = context["mates"] or context.get("courting")
    tense = strained(context, partner, actor)
    if not context["war"]:
        if phase not in WAR_SCENES[:2]:
            return None
        words = ("“It's over.” {partner} lets out a long breath. “I was afraid we'd lose each other before the fighting stopped.”"
                 if romantic else "“No more fighting between our Clans,” {partner} says. “I hope we'll get to meet without worrying about who's on patrol now.”")
        return scene("peace_between_us", words,
                     reply("relief", "Share your relief that the fighting is over",
                           "The two of you sit quietly for a while. You can talk about tomorrow without worrying about another battle.", comfort=4, trust=3),
                     reply("lasting_hurt", "Talk about how the war affected you",
                           "You explain how difficult the fighting has been. {partner} listens. “I'm glad we can finally talk about it.”", trust=4, respect=2))
    if phase in WAR_SCENES[:2] and previous.get("duration", 0) <= context.get("war_duration", 0):
        if phase == "war_still_between_us" or context["tick"] - previous.get("tick", context["tick"]) < 2:
            return None
        if previous.get("choice") == "duty":
            words = "“I haven't forgotten what you said about putting your Clan first.” {partner} studies you. “I still wanted to see you, even if things are difficult.”"
        elif previous.get("choice") == "space":
            words = "“I thought about giving you more time,” {partner} says. “Then I realized I didn't know when we'd have another chance to talk.”"
        else:
            words = "“I keep wondering how you're doing,” {partner} admits. “All the fighting makes the time between our meetings feel much longer.”"
        return scene("war_still_between_us", words,
                     reply("listen", "Ask how they've been coping",
                           "You let {partner} talk without asking about patrol routes or battle plans. They seem relieved to tell someone how they've been feeling.", trust=4, comfort=3),
                     reply("honest", "Admit that seeing each other is difficult",
                           "You talk honestly about what the war has cost both of you. {partner} nods. “I know. I don't want us to pretend everything's fine.”", trust=3, respect=3))
    if tense or temperament(partner) == "blunt":
        words = "“Our Clans are at war.” {partner} keeps their paws planted. “How are we supposed to carry on meeting with all this going on?”"
    elif romantic:
        words = "{partner} sits close enough for you to hear their breathing. “Every time someone mentions a battle, I start wondering whether you're safe.”"
    else:
        words = "{partner} glances along the border. “We used to meet here just to talk. Now every time I see a patrol from your Clan, I look for you.”"
    return scene("war_between_us", words,
                 reply("care", "Tell them you still care about them",
                       "“I still want to know you're all right.” {partner} lowers their head. “I was hoping you'd say that.”", trust=3, comfort=3),
                 reply("duty", "Explain that you have a duty to your Clan",
                       "You explain the obligations you have to your Clan. {partner} looks away. “I understand. I just wish things were easier.”", respect=3, comfort=-2),
                 reply("space", "Suggest giving each other some time",
                       "You admit that meeting like this has become hard. {partner} nods slowly. “We can talk when we're ready.”", respect=2, like=-1))


def anniversary(pair):
    tradition = pair.get("ww_mate_tradition")
    if tradition == "memory":
        prompt = "“Another year,” {partner} says. “Do you remember our promise to tell each other a memory tonight?”"
    elif tradition == "vows":
        prompt = "{partner} presses close. “It's time for us to say what we promised each other last year, isn't it?”"
    else:
        prompt = "“It's been another year since we decided to be mates.” {partner} smiles softly. “I didn't want the moon to pass without telling you how much that means to me.”"
    return scene("anniversary", prompt,
                 reply("memory", "Trade a favorite memory of your life together",
                       "You take turns telling each other the moments you remember most fondly. Before leaving, you agree to do it again next year.", like=3, romance=5, trust=2),
                 reply("vows", "Renew your promise to each other",
                       "You touch noses and promise to keep choosing each other, whatever the Clans may bring. You agree to return to this promise each year.", romance=5, trust=4),
                 reply("quiet", "Celebrate quietly together",
                       "You settle close and spend what time you have enjoying each other’s company.", comfort=5, romance=3))


def romantic_interest(context, partner, actor, *, remembered=False):
    from .relationship_voice import CRUSH_DECLINED, CRUSH_RECIPROCAL, CRUSH_UNCERTAIN, line

    edge = partner.relationships.get(actor.ID)
    romance = getattr(edge, "romance", 0)
    trust = getattr(edge, "trust", 0)
    like = getattr(edge, "like", 0)
    opening = ("“I've thought about what you told me last time,” {partner} says. "
               if remembered else
               "“I keep wishing I could spend more time with you,” you admit. " if context.get("courting") else
               "“I've started to think of you as more than a friend,” you admit. ")
    if romance >= 15 and trust >= 12:
        prompt = line(CRUSH_RECIPROCAL, partner, actor, context["tick"],
                      "“I think I feel the same way.” {partner} takes a small step toward you.")
        return scene("romance_confession", opening + prompt,
                     reply("reciprocate", "Tell them you want to explore these feelings together",
                           "“I’d like us to see each other like this.” {partner} brushes their cheek against yours. “So would I.”", romance=6, trust=3),
                     reply("wait", "Suggest you take things slowly",
                           "“We don’t need to decide everything tonight.” {partner} nods, looking relieved.", respect=3, trust=2))
    if like >= 25 and trust >= 15:
        prompt = line(CRUSH_UNCERTAIN, partner, actor, context["tick"],
                      "{partner} looks taken aback, then their expression softens. “I hadn't really thought about us that way. Maybe I could.”")
        return scene("romance_curiosity",
                     opening + prompt,
                     reply("explore", "Let them know there is no rush",
                           "“We could see how we feel as we spend more time together.” {partner} hesitates, then purrs. “I’d like that.”", romance=5, trust=2),
                     reply("friends", "Reassure them that you still value their friendship",
                           "“You don’t owe me anything.” {partner} relaxes, and the two of you turn to a new topic.", trust=3, respect=2))
    prompt = line(CRUSH_DECLINED, partner, actor, context["tick"],
                  "{partner} is quiet for a moment. “I like being your friend. I don’t think I feel anything more than that.”")
    return scene("romance_declined", opening + prompt,
                 reply("accept", "Respect their feelings",
                       "“Thank you for being honest with me.” {partner} gives a small nod. “I hope we can still see each other.”", respect=3),
                 reply("space", "Say you need a little space to think",
                       "You explain that you need some time. {partner} lets you walk away without trying to stop you."))


def mate_proposal(context, partner, actor, *, initiated_by):
    from .relationship_voice import ACCEPTANCES, DEFERRALS, PROPOSALS, line

    tick = context["tick"]
    if initiated_by == "player" and not context.get("can_promise"):
        answer = line(DEFERRALS, partner, actor, tick,
                      "{partner} takes a moment before answering. “I care about what we have. I'm not ready to make that promise yet.”")
        return scene("mate_proposal_declined",
                     "“Would you like to be my mate?” you ask. " + answer,
                     reply("wait", "Tell them that you can wait", "“All right. We can keep getting to know each other.” {partner} gives you a relieved purr.", trust=3, respect=2),
                     reply("hurt", "Admit that you're disappointed", "You tell {partner} that you'd hoped for a different answer. They quietly acknowledge how you feel.", respect=1))
    if initiated_by == "partner":
        prompt = line(PROPOSALS, partner, actor, tick,
                      "{partner} gives a nervous purr. “Every time I come here, I find myself wishing I could call you my mate. Would you like that?”")
    else:
        answer = line(ACCEPTANCES, partner, actor, tick,
                      "{partner} looks up, whiskers trembling. “Yes. I've been hoping you'd ask.”")
        prompt = "“Would you like to be my mate?” you ask. " + answer
    return dict(scene("mate_proposal", prompt,
                      reply("become_mates", "Agree to become mates",
                            "You touch noses and settle close together, savoring the moment. Whatever comes next, you're both glad to have found each other.", romance=5, trust=4, comfort=3),
                      reply("wait", "Say you need more time",
                            "You explain that you still need time before making that promise. {partner} nods. “I don't want you to agree before you're ready.”", respect=3, trust=1),
                      reply("not_ready", "Say you prefer things as they are",
                            "You tell {partner} that you're happy to keep seeing each other, but don't want to become mates right now. They look disappointed, then let out a quiet sigh.", comfort=-2)),
                initiated_by=initiated_by)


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
        ("rain_signal", "wait"): "wait_limit",
        ("small_hours", "grumble"): "morning_grumble",
        ("what_to_call_it", "slow"): "slow_courtship",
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
        ("romance_curiosity", "explore"): "romantic_curiosity",
        ("romance_confession", "reciprocate"): "romantic_confession",
        ("waiting_for_you", "glad"): "date_promise",
        ("separate_nests", "plan"): "next_meeting",
        ("parallel_hunt", "join"): "challenge",
        ("childhood", "share"): "childhood_memory",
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
    if not tense and context["mates"] and memory == "wait_limit":
        prompt = ("“I’m here. Plenty of light left.” {partner} gives you a quick, relieved nudge."
                  if tone == "blunt" and not context.get("night") else
                  "“I kept thinking about when we said we’d turn back.” {partner} exhales. “I’m glad we made it.”")
        return scene("in_time", prompt,
                     reply("rest", "Sit close until they catch their breath",
                           "You wait until {partner} settles before asking about their day.", comfort=3),
                     reply("early", "Suggest heading back a little earlier",
                           "“Together for a little while, then straight home.” {partner} nods.", respect=3))
    if not tense and context["mates"] and memory == "morning_grumble":
        return scene("morning_call",
                     "You hear an unmistakable sleepy grumble. {partner} is already grinning." if tone == "wry" else
                     "“I tried doing your waking-up noise again.” {partner} glances away. “It sounds better when you do it.”",
                     reply("echo", "Answer with the same sound",
                           "You trade increasingly dreadful impressions until you’re both breathless.", like=4),
                     reply("nuzzle", "Greet them with a nuzzle instead",
                           "“I’d wake up for that,” {partner} murmurs.", romance=3))
    if (not tense and memory == "slow_courtship" and not context["mates"]
            and context.get("courting") and context.get("romance_open")):
        return scene("own_pace", "“Last time you said you wanted to go slowly. Is this all right?” {partner} sits a whisker away.",
                     reply("yes", "Stay where you are", "“Right here is good.” Your tails brush.", comfort=3),
                     reply("room", "Ask for a little more room", "{partner} shifts over. “How’s that?” You relax.", respect=3))
    if not tense and memory == "became_mates" and context["mates"]:
        return scene("first_mates_visit",
                     "{partner} greets you with a purr. “I still get excited thinking about it. You're my mate now.”",
                     reply("happy", "Tell them how happy you are together",
                           "You settle close to {partner}. “I wish this feeling would never wear off.” They rest their chin against your shoulder.", romance=4, comfort=3),
                     reply("future", "Talk about what being mates will mean",
                           "The two of you talk about the ordinary things you hope to share, even while living in separate Clans.", trust=4, comfort=2))
    if not tense and context.get("romance_open") and not context["mates"]:
        if memory == "romantic_curiosity":
            return romantic_interest(context, partner, actor, remembered=True)
        if memory in ("romantic_confession", "date_promise") and context.get("courting"):
            return scene("new_courtship",
                         "{partner} greets you with an unusually wide smile. “I've been thinking about what we said last time.”",
                         reply("close", "Settle beside them and talk about your new relationship",
                               "“I still feel the same way.” {partner} purrs. “Good. I was hoping you would.”", romance=4, comfort=3),
                         reply("slow", "Let the relationship develop at its own pace",
                               "You agree to keep discovering things about one another, with no pressure to decide your future tonight.", trust=4, respect=2))
    if not tense and memory == "challenge" and context["border"]:
        return scene("rematch_hunt",
                     "{partner} pads up to the scent line without so much as a rustle. “I've been practicing. Ready for our rematch?”",
                     reply("join", "Challenge them again",
                           "The two of you creep along the border. When you finally look up, {partner} has already disappeared behind a bush. They reappear, laughing.", like=4, respect=2),
                     reply("praise", "Compliment their improvement",
                           "“You really have improved.” {partner} beams at the compliment.", like=2, respect=4))
    if not tense and memory == "childhood_memory":
        return scene("remembered_kit",
                     "“I thought about what you told me last time,” {partner} says. “About when you were a kit. I'm glad you trusted me with that.”",
                     reply("thank", "Thank them for remembering",
                           "{partner} gives you a soft purr. “I like hearing about the cat you used to be.”", trust=4, comfort=2),
                     reply("listen", "Invite them to share a memory in return",
                           "You settle back while {partner} tells you something about their own childhood.", like=3, trust=3))
    if not tense and memory == "next_meeting" and context["mates"]:
        return scene("kept_promise",
                     "“You made it.” {partner} comes to sit close. “I knew I'd see you again, but it still feels good.”",
                     reply("reassure", "Tell them you would keep making time for them",
                           "{partner} presses their nose against your cheek. “Then I'll keep making time for you, too.”", romance=4, trust=3),
                     reply("rest", "Enjoy the time you have together tonight",
                           "For a while, neither of you mentions when you'll have to leave.", romance=2, comfort=4))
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


# Let the cats finish the activity they came for before the player changes the subject.
VISIT_MOMENTS = {
    "parallel_hunt": (
        "“There!” you whisper. Two bright eyes stare back at you. The mouse darts away.\n\n“Think it heard us?” {partner} asks.\n“Only when you started purring.”\n“I thought that was you.”",
        "A beetle trundles out from under a leaf. You stare at it.\n\n“All that for a beetle?”\n“Shh,” {partner} whispers. “You’ll hurt its feelings.” Neither of you can keep a straight face.",
        "“Again?” you ask.\n\n{partner} crouches, then sits up with a sheepish look. “I was hoping you’d say that. I’m running out of excuses to keep you here.”",
    ),
    "patrol_tales": (
        "By the time you’ve traded a few more stories, you’ve forgotten to keep your voice down. You both stop to listen.\n\n“Just the wind,” {partner} murmurs. “Go on. What did your patrol do next?”",
        "“I’ll have to remember that one for the elders,” you say.\n\n“And when they ask who told you?”\nYou twitch a whisker. “I’ll have to be the one who did it.”",
    ),
    "childhood": (
        "“I wish I’d known you then,” you say.\n\n“We’d have been in trouble every day.” {partner} looks pleased at the thought. “Imagine us sharing a den.”",
        "“Would we have got along?” you ask.\n\n{partner} gives you a good long look. “I’d have let you play with my favourite moss ball. Once.”",
    ),
    "healer": (
        "“You can shut your eyes if you want,” you offer. “I’ll listen for patrols.”\n\nFor a while you think {partner} really has fallen asleep. Then you hear a soft purr. “I like being here with you.”",
        "You pick a scrap of leaf from your fur. {partner} starts to name it, catches your eye and groans.\n\n“Don’t you dare ask me what it’s good for.”\n“Keeping you talking?”",
    ),
    "quiet_company": (
        "A moth settles on your nose. You hold still until your whiskers start to quiver.\n\n“I was wondering how long you’d last,” {partner} murmurs when you finally sneeze.",
        "“You’re easy to sit with,” you say after a while.\n\n{partner} gives a sleepy blink. “Is that a nice way of saying I’m boring?”\n“It means I don’t have to think of something clever to say.”",
    ),
    "familiar": (
        "“I knew it was you before I saw you,” {partner} tells you.\n\n“My scent?”\n“The way you stop and listen, then take two quick steps. You do it every time.”",
        "You start telling {partner} about your day. Halfway through, they finish your sentence for you.\n\n“Have I told you this already?”\n“No. I just know you.”",
    ),
}


def visit_moment(opening, answer, context, partner, actor):
    options = VISIT_MOMENTS[opening["id"]]
    turn = context["tick"] + sum(map(ord, str(partner.ID)))
    words = answer["text"] + "\n\n" + options[turn % len(options)]
    replies = [reply("stay_friends", "Stay a little longer, then say goodnight",
                     "You let the conversation wander until it’s time to go. Halfway home, you catch yourself smiling.",
                     **answer["effects"])]
    if not strained(context, partner, actor):
        replies.append(opening["personal_question"])
    return scene("a_moment_together", words, *replies)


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
    replies = list(original["replies"])
    if not tense and context.get("mate_proposal_available") and len(replies) < 4:
        replies.append(reply("ask_mates", "Ask if they would like to become mates", ""))
    elif (not tense and context.get("romance_open") and not context["mates"]
            and len(replies) < 4 and not original["id"].startswith("romance_")):
        replies.append(reply("romantic_interest",
                             "Tell them how you feel" if context.get("courting") else "Tell them you might have feelings for them", ""))
    if original["id"] in VISIT_MOMENTS and replies[-1]["id"] in ("romantic_interest", "ask_mates"):
        original = dict(original, personal_question=replies.pop())
    if (len(replies) < 4 and not tense and context.get("comfortable")
            and original["id"] != "make_plans"):
        replies.append(reply("plan_visit", "Arrange another visit", ""))
    if len(replies) < 4:
        replies.append(reply("linger", label, ""))
    return dict(original, replies=tuple(replies))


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
    """A player can pursue a topic or take the short way home."""
    from dialogue.voices import disposition, temperament, upbringing

    bond = disposition(partner, actor)
    quiet = temperament(partner) == "quiet"
    blunt = temperament(partner) == "blunt"
    funny = temperament(partner) == "wry"
    home = upbringing(partner)
    close = bond in ("close", "devoted")
    mates = context["mates"]
    if choice == "plan_visit":
        return next(row for row in SCENES if row["id"] == "make_plans")
    if choice == "ask_mates":
        if strained(context, partner, actor) or not context.get("mate_proposal_available"):
            return pause()
        return mate_proposal(context, partner, actor, initiated_by="player")
    if choice == "romantic_interest":
        if strained(context, partner, actor) or not context.get("romance_open"):
            return pause()
        return romantic_interest(context, partner, actor)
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
