"""Ordinary conversations around an expected litter, after native casting."""

from .talk_replies import exchange
from dialogue.voices import confiding, disposition, temperament, upbringing


# Each entry keeps the original scene's speakers, roles and eligibility rules.
LINES = {
    "you_pregnant1": "I keep trying to picture a whole row of kits with your ears. Think they’ll twitch in their sleep too?",
    "you_pregnant2": "I was trying to keep a straight face while you told me. Did you see my tail going?",
    "you_pregnant3": "That patch of sun’s yours if you want it. I was only keeping it warm.",
    "you_pregnant4": "Did anyone ask how you’re feeling before they started guessing names?",
    "you_pregnant5": "If one more cat pats your belly without asking, bite them. I’ll swear it was a wasp.",
    "you_pregnant6": "First lesson for those kits of yours. If a bigger cat takes your mouse, you take it right back.",
    "you_pregnant7": "Think you’ll let me teach them to stalk? I can be a very convincing pigeon.",
    "you_pregnant8": "Funny. I can’t remember a thing about my first day in the nursery. You’d think I’d remember being that small.",
    "you_pregnant9": "I hope you like dawn. You’ll be seeing an awful lot of it.",
    "you_pregnant10": "That gap under the brambles… I could get a paw through there. I’ll plug it before anyone small tries to squeeze out.",
    "you_pregnant11": "I hope your kits learn to listen better than you do.",
    "you_pregnant12": "The first time one of them asks why we follow the code, what will you say?",
    "you_pregnant13": "I’ve been trying to remember who taught me my first hunting crouch. I think it was a kit barely bigger than I was.",
    "you_pregnant14": "Is that enough moss? I can get more. Or take some away. I’ve rather buried you in it, haven’t I?",
    "you_pregnant15": "You know that thorn sticking out by the nursery? I keep thinking of little noses. I’m going to deal with it.",
    "you_pregnant16": "I had something lovely to say to you. Now I’m here I can’t remember a word of it. I’m glad, y_c. I really am.",
    "you_pregnant17": "What if two kits want the same name? Oh. Right. They won’t be talking yet.",
    "you_pregnant18": "My kit, having kits. Give me a moment. I still half expect you to come tumbling over my paws.",
    "you_pregnant19": "Did I just see a kick? Tell that one to save some strength for the apprentice den.",
    "you_pregnant21": "I’m volunteering to teach them how to pounce. Someone else can teach them when to stop.",
    "you_pregnant22": "Is there anything you’d walk the length of the territory to eat right now?",
    "you_pregnant23": "Moss-ball or feathers? I’ve got a reputation as a favorite visitor to build.",
    "you_pregnant24": "Who says kits have to be named after something pretty? There’s a lot to be said for Beetlekit.",
    "you_pregnant25": "You can tell them the nursery roof’s off limits. Just don’t tell them how I got up there.",
    "they_pregnant2": "Everyone’s got a guess. Two, four, six… I’d like an afternoon when nobody counts my kits.",
    "they_pregnant3": "If a kit asks which one of us is in charge, I’m pointing at you.",
    "they_pregnant3_1": "You should see the looks I get when I say I haven’t picked a single name yet.",
    "they_pregnant4": "Three cats showed me how to make a nest. Three completely different nests. Come and tell me which one you’d sleep in.",
    "they_pregnant5": "Leave the prey there. I’m hungry enough to take it, even from you.",
    "they_pregnant6": "I wonder what they’ll remember about me when they’re grown.",
    "they_pregnant7": "I’ve pulled this nest apart three times. There’s still a lump in it somewhere.",
    "they_pregnant7_1": "I keep waking up before dawn. Once I’m up, that’s it. No more sleep.",
    "they_pregnant8": "I tried to sneak up on a leaf. My belly got there first.",
    "they_pregnant9": "What do you suppose we’ll do for a bit of peace once the kits are here?",
    "they_pregnant10": "I keep finding things to show them. There was a snail on a leaf this morning, tiny as a claw tip.",
    "they_pregnant11": "Wait till the kits hear my bird calls. Go on, pick a bird.",
    "they_pregnant12": "First thing I’m teaching my kits is how to say no. I expect I’ll regret it by sundown.",
    "sweet_expecting_1": "I’m trying to remember a song. I’ve got the tune, but every time I open my mouth all that comes out is a purr.",
    "sweet_expecting_2": "Give me something to do while I sit here? Even picking burrs out of your tail would be a treat.",
    "sweet_expecting_3": "Is that for me? Come on, there’s enough for two.",
    "sweet_expecting_4": "Come here. Rest your paw just there. Wait for it…",
    "sweet_expecting_5": "You caught me. I’ve been telling the kits how we met. I left out the embarrassing bits.",
    "sweet_expecting_6": "Say something, y_c. I’d like the kits to get used to your voice.",
    "sweet_expecting_7": "There you are! I saved a space for you. It was bigger this morning.",
    "sweet_expecting_8": "Come sit with me. I can still make room for my first visitor.",
    "sweet_expecting_9": "Even when there’s a whole nestful of little paws in here, you can always come and lean on me.",
    "sweet_expecting_10": "Help me think of names for your new siblings? And no, I can’t name them all after you.",
    "sweet_expecting_11": "You’re going to be a grandparent. Does that sound as strange to you as it does to me?",
    "sweet_you_expecting_1": "Do you want the soft bits of moss or the springy ones? I kept them separate.",
    "sweet_you_expecting_2": "Can I do anything for you? Chasing away cats who keep asking counts.",
    "sweet_you_expecting_3": "Every time I pass a flower I think, that would make a lovely kit name. I’m running out of flowers.",
    "sweet_you_expecting_4": "I’m trying to purr loud enough for the kits to hear. Think it’s working?",
    "sweet_you_expecting_5": "I tucked the edges in the way you like. Try it before I go fetching more.",
    "sweet_you_expecting_6": "I’ve got a story for the kits. It starts with a mouse who wants to be Clan leader.",
    "sweet_you_expecting_7": "Try calling the name across camp. If you still like it after the tenth time, keep it.",
    "sweet_you_expecting_8": "I remember when you fit under my chin. Now look at you.",
    "sweet_you_expecting_9": "I’ve come to see you, y_c. We can talk about something other than kits if you like.",
    "sweet_you_expecting_10": "Can I stay a little longer? I want to remember this bit, while it’s still just us.",
    "sweet_you_expecting_11": "I’m still cross with you. That doesn’t mean I want you sleeping on thorns. Here’s some clean moss.",
    "upstanding_you_expecting": "I’ve been sorting out patrols since dawn. You’d think I could decide which of these two mice you’d like better.",
    "upstanding_you_expecting_2": "I told them the Clan could spare me for the time it takes to share a mouse. May I?",
    "upstanding_you_expecting_3": "I brought you the plumper mouse. If you want the other one, you’ll have to catch me first.",
    "upstanding_you_expecting1": "When the kits come, let me be the one to show them around camp. I know every place a little one can get stuck.",
    "upstanding_you_expecting2": "Still awake? I’d know that little sigh anywhere.",
    "upstanding_they_expecting": "[t_c presses one paw into the new nest. The whole side springs loose.]",
    "upstanding_they_expecting1": "You made it. Come and tell me what’s been going on outside. I’m beginning to know every twig in here by name.",
    "upstanding_they_expecting2": "Do you think they’ll be proud to call this place home?",
    "stable_mate_1": "I had a whole speech ready for the kits. Want to hear the part where I forget what comes next?",
    "stable_mate_2": "You’ve got that look you get when you haven’t slept. Want me to keep the next visitor out?",
    "stable_mate_3": "How do you get that bit of fur to lie flat? I can barely reach mine anymore.",
    "stable_mate_4": "I miss our walks. My paws ache before I’ve even crossed the clearing.",
    "stable_mate_11": "I’d tell you how lovely you look, but I think you’d rather have my share of breakfast.",
    "stable_mate_12": "I miss the dawn patrol. I never thought I’d miss cats complaining about getting up early.",
    "stable_mate_12_2": "If I have to listen to one more hunting story, I’ll go out and catch a mouse myself.",
    "stable_mate_16": "You’ve checked on everyone else in the medicine den. When’s the last time you sat down?",
    "stable_mate_17": "Could you stop looking at me like a patient for a moment? I want to talk to my mate.",
    "unlawful_youpregGuy1": "[t_c lifts a chin in a startlingly good imitation of r_c:0.]",
    "unlawful_youpregGuy2": "What’s wrong with Badkit? You’d save yourself half the trouble of telling them off.",
    "unlawful_theypregGuy1": "Oof. One of them’s testing out a battle move.",
    "unlawful_theypregGuy2": "Do you think they’ll be as good at getting into trouble as you are?",
    "neurotic_youpregnant_SQ1": "If r_c:0 gets under your paws, send the little scrap my way. I’ve got a game we can play outside.",
    "neurotic_youpregnant_SQ2": "I’ll be close by when the kits come. Unless you’d rather have some quiet? I can do quiet.",
    "neurotic_youpregnant_SQ3": "Sorry. I didn’t mean to stare. I thought I saw something move.",
    "neurotic_theypregnant_SQ1": "I keep finding little drafts in the nursery. Leaf-bare’s a poor time to find out how many holes there are in a wall.",
    "neurotic_theypregnant_SQ2": "I was just getting comfortable. Could you pull that bit of moss over the gap?",
    "neurotic_theypregnant_SQ3": "There’ll be new kits in here soon. Would you show them where the best moss is?",
    "neurotic_theypregnant_SQ4": "If one of your little siblings comes running to you with a question, will you listen? Even if it’s the tenth one that morning?",
    "neurotic_theypregnant_SQ5": "You know you’re still my kit too, don’t you? Even when the new ones come.",
    "neurotic_theygrieving_SQ10": "I keep thinking of r_c:0. I don’t feel much like talking today.",
    "TinyTeddy_stable_theyparent_theyany_youqueen_03": "I’m glad you’ll be nearby when your little siblings come. You’ll have to remind me where everything goes.",
    "theypreg_sign_rad1": "[t_c tries to sign ‘moss-ball’, hesitates and starts again.]",
    "you_preg_upstanding_kit_rad1": "Did the kit just kick you? From inside? Does it tickle?",
    "stable_warriortoKITTEN_16": "When the new kits are big enough, will you show them how you play moss-ball?",
    "TinyTeddy_stable_theymedicine_youadult_03": "Sit with me for a moment. How are you sleeping? Are you managing to eat?",
}

FOREST = {
    "sweet_dfcat_PS6": "You’re carrying kits and they’ve still got you training here? Stay close. There’s a way around the clearing.",
    "sweet_trainee_PS12": "I fell asleep in the nursery. I thought just once I’d get to stay there.",
    "neurotic_dfmentor_SQ3": "Keep your belly clear of those thorns. We’ll work on footwork tonight.",
    "neurotic_dftoliving_SQ3": "That’s twice now I’ve caught someone watching you from the trees. Let’s keep moving.",
}

def guessing(block, mood):
    """Keep the original three guesses, follow-up choices and cast."""
    result = dict(block)
    result.update(
        intro=["Three. I’m betting my share of the next rabbit on it.",
               "r_c:0 says five. What’s your guess?"],
        agree_tc=["Three it is. If I win, I’ll split the rabbit with you."],
        agree_rc=["Five? You and r_c:0 have been talking. I can tell."],
        disagree=["All right, then. How many?"],
        small=["One little kit with all of us to spoil them. Lucky scrap."],
        mid=["Four! One for each paw. That’s how I’d keep count."],
        big=["Ten?!", "[t_c opens and shuts {PRONOUN/t_c/poss} mouth.]",
             "I’m going to need a bigger rabbit. And r_c:1 will need a bigger nursery."],
    )
    if mood in ("guarded", "hostile"):
        result.update(
            intro=["r_c:0 says five kits. I said three.", "Why? What did you hear?"],
            agree_tc=["For once we agree. Don’t look so pleased about it."],
            agree_rc=["Of course you’d take that side."],
            small=["One? Then we’re both wrong."],
            mid=["Four. Right between us. How convenient."],
            big=["Ten. Very funny, y_c.", "I’ll let you break that news to r_c:1."],
        )
    return result


def guarded(key, expecting, hostile, manner, home):
    # An expecting parent can decline to discuss the litter, including with a mate.
    if expecting:
        if hostile:
            if key == "they_pregnant5":
                return dict(intro=[LINES[key]])
            start = {
                "quiet": "I came here to get away from you.",
                "blunt": "One step closer to my nest and you’ll be picking moss out of your teeth.",
                "wry": "Just what I needed. Another cat to tell me how to sleep.",
                "plain": "I don’t want you here, y_c.",
            }[manner]
            if home == "kittypet":
                start = "I miss having a door. I’d shut it in your face."
            elif home in ("rogue", "loner"):
                start = "I used to move dens when a cat like you found mine."
            return exchange([start],
                            ("Give them room", "[You back away. t_c waits until you’ve gone before lying down.]", "", 0),
                            ("I only came to help.", "Then help me get a little peace.", "comfort", -1))
        line = ("No more questions about the kits. I mean it." if manner == "blunt"
                else "Every time someone asks me a question, the answer gets all the way across camp.")
        if key.startswith(("stable_mate", "sweet_expecting_")):
            line = "Could we leave the kits out of it for once? I’m tired of being asked how I feel."
        return exchange([line],
                        ("We can talk about you.", "I’d like that. I miss hearing my own name.", "comfort", 1),
                        ("I’ll let you rest.", "Thank you. Pull the brambles back over the gap on your way out?", "trust", 1),
                        ("What are you hiding?", "That’s just what I mean. Go away.", "trust", -2))
    if hostile:
        if key in ("you_pregnant11", "sweet_you_expecting_11"):
            return dict(intro=[LINES[key]])
        line = ("We can dislike each other without dragging the kits into it." if manner == "plain"
                else "You’ll get your share of the fresh-kill. Don’t ask me to bring it to you." if manner == "blunt"
                else "I’ll keep my distance. I’d like you to do the same." if manner == "quiet"
                else "A whole litter. With any luck they’ll take after someone else.")
        return exchange([line],
                        ("Leave the kits out of it.", "Fine. We’re done here.", "", 0),
                        ("What’s your problem?", "You. I thought I’d made that clear.", "like", -1))
    return exchange(["I heard. I won’t ask about the other parent."],
                    ("Thanks for that.", "I know what it’s like when everyone wants a piece of your business.", "trust", 1),
                    ("Who’s been asking?", "I’m not giving you names to go chasing after.", "", 0))


def little_paws(key, speaker_is_kit, cold, warm):
    if speaker_is_kit:
        if cold:
            return dict(intro=["I only came to see if the kits were here. I can go."])
        return exchange(["Did the kit just kick you? From inside?", "Does it tickle?"],
                        ("A little. Come closer.", ("[t_c leans in.]", "I’ll stay very still. Tell me when it happens again."),
                         "comfort", 1),
                        ("Sometimes it hurts.", "Oh! I’ll tell them to be gentle. Can they hear me?", "trust", 1),
                        ("Let’s let them sleep.", "[t_c backs away on exaggerated tiptoe.]", "", 0))
    if cold:
        return dict(intro=["Careful, little paws. Give me some room."])
    if key not in ("unlawful_theypregGuy2", "neurotic_theypregnant_SQ3", "stable_warriortoKITTEN_16"):
        return dict(intro=["The kits are still growing. When they get here, you can come and say hello."])
    if key == "unlawful_theypregGuy2":
        return exchange(["Do you think the new kits will get into as much trouble as you?",
                         "Maybe I should ask r_c:0."],
                        ("I’ll teach them!", "That’s what I was afraid of.", "like", 1),
                        ("I’m good!", "Oh, of course. That moss flew across the den all by itself.", "", 0))
    return exchange([LINES[key], "You’ll be one of the big kits then." if warm else "Only if you want to."],
                    ("Can they play now?", "Not yet. First they have to get here. Then they have to open their eyes.", "", 0),
                    ("I’ll show them!", "I thought you might. We’ll need a good teacher.", "like", 1),
                    ("Will I have to share?", "You can keep your favorite things. We’ll find some more moss.", "comfort", 1))


def confidence(key, manner, home):
    if key == "neurotic_theygrieving_SQ10":
        return exchange(["I thought of a name this morning. I was halfway out of the den to tell r_c:0 before I remembered.",
                         "[t_c bends over a paw and licks the same spot over and over.]"],
                        ("Tell me the name.", "Let me sit with it a little longer. I want to say it without crying.", "comfort", 1),
                        ("Sit with them", "[After a while, t_c rests a chin on your shoulder.]", "trust", 2))
    if key == "neurotic_theypregnant_SQ2":
        return exchange(["I tried to ask you yesterday. I got as far as your nest and turned around.",
                         "If I don’t make it through the kitting, would you tell them about me?"],
                        ("I’d tell them everything.", "Even the time I got stuck up a tree? Good. I want them to laugh.", "trust", 2),
                        ("What should I tell them?", "That I wanted them. That I loved them before I knew their names.", "comfort", 2),
                        ("I’m scared too.", "Then stay a bit. We can be frightened together.", "trust", 1))
    if home == "kittypet":
        fear = "Housefolk sometimes carry kits off in little boxes. I know they can’t get in here. I still dream about those boxes."
    elif home in ("rogue", "loner"):
        fear = "I keep looking for a second way out of the nursery. What if I need to carry them all out on my own?"
    elif manner == "blunt":
        fear = "I’m scared. There. I said it. If you so much as twitch a whisker, I’ll deny it."
    elif manner == "wry":
        fear = "I’ve got a joke for every cat who comes through here. Trouble is, they all go home and I’m still scared."
    elif manner == "quiet":
        fear = "Stay close. I don’t want the others to hear. I keep dreaming I wake up and the nest is empty."
    else:
        fear = "I can’t sleep. Every time it goes quiet I start wondering if the kits are all right."
    return exchange([fear],
                    ("I can stay a while.", "Would you? You don’t have to say anything. Just stay where I can feel you.", "comfort", 2),
                    ("Want to talk about it?", "I do. Just give me a moment to get the words out.", "trust", 2),
                    ("You worry too much.", "I know. I wish knowing made it stop.", "trust", -2))


def company(manner, home, close):
    if not close:
        return ("I’ve got a bit of time. What needs doing?" if manner == "blunt"
                else "Would a little company help?")
    if home == "kittypet":
        return "My housefolk used to leave a blanket by the warm pipes. I wish I could bring it here for you."
    if home in ("loner", "rogue"):
        return "I know what it’s like to sleep with one ear open. Shut your eyes. I’ll keep watch."
    return {"blunt": "Tell me who’s been keeping you awake. I’ll have a word.",
            "quiet": "Right here, where you can lean on me. I was hoping to get you to myself for a bit.",
            "wry": "If you’re sick of visitors I can growl at the next one. I’ve been practicing.",
            "plain": "Everyone’s asking about the kits. I came to see how you are."}[manner]


def tentative(key, expecting, manner, mood):
    """Even mates can be finding their feet with each other."""
    if expecting:
        if key in ("stable_mate_12", "stable_mate_12_2", "upstanding_they_expecting1"):
            return exchange(["How did the patrol go? I miss hearing all the arguments on the way home."],
                            ("You miss the arguing?", "You know, I think I do. It’s so quiet in here.", "like", 1),
                            ("You miss being out there.", "Sometimes I walk as far as the entrance and just stand there.", "comfort", 1))
        if key in ("sweet_expecting_4", "stable_mate_3", "stable_mate_17"):
            return exchange(["Could you ask before you do that? Everyone wants to feel them move."],
                            ("Sorry. Can I stay?", "Yes. Sit up here by my head, will you?", "trust", 1),
                            ("I’ll give you some room.", "Thanks. I could use a stretch.", "", 0))
        if mood == "respectful":
            return dict(intro=["You’re good at getting the others to listen. Could you ask them to let me sleep?"])
        line = {"blunt": "I’m tired of talking about the kits. What did you do today?",
                "quiet": "I’m glad you came. I don’t think I’m ready for questions yet.",
                "wry": "Quick, say something. Anything that doesn’t start with ‘how many’.",
                "plain": "Do you mind if we have a little time together without talking about the kits?"}[manner]
        return dict(intro=[line])
    if key in ("upstanding_you_expecting", "upstanding_you_expecting_2", "upstanding_you_expecting_3", "stable_mate_11"):
        return exchange(["I brought you a mouse. I can leave it here if you’re busy."],
                        ("Split it with me?", "I was hoping you’d ask. You can have the first bite.", "like", 1),
                        ("Thanks. Maybe later.", "I’ll put it out of the sun.", "", 0))
    if key in ("sweet_you_expecting_6", "sweet_you_expecting_7", "stable_mate_1"):
        return exchange(["Would it be all right if I helped think of names?"],
                        ("What did you have in mind?", "Pinekit, maybe? It’s the first thing I smell coming home.", "trust", 1),
                        ("I haven’t decided yet.", "There’s time. Let me know.", "", 0))
    line = {"blunt": "Point me at a job. I can’t stand around watching you work.",
            "quiet": "I could stay by the entrance, if that would help.",
            "wry": "I’ve got two paws free and a tail for sweeping. Where do you want me?",
            "plain": "Would you like some help with the nest, or have you got it the way you like it?"}[manner]
    return dict(intro=[line])


def partner(key, expecting, manner, home, devoted, parent):
    line = LINES[key]
    if not parent:
        # A mate is not necessarily the other parent. Do not disclose a rival or invent a confession.
        if expecting:
            return exchange(["Can we talk about the kits without trying to work out what the whole Clan thinks?"],
                            ("I’m listening.", "I’d like to know what you want. Just you.", "trust", 2),
                            ("Can we sit together?", "Come on, then. I’ve been saving your spot.", "comfort", 1))
        return exchange(["I don’t know where I fit in all this yet. Can we work it out together?"],
                        ("I want you beside me.", "I was hoping you’d say that.", "comfort", 2),
                        ("Give me a little time.", "All right. I can wait.", "trust", 1))
    if expecting:
        if key == "they_pregnant11":
            return exchange([line],
                            ("A thrush.", "[A tumble of notes spills out. A thrush answers from outside.]", "like", 1),
                            ("An owl!", "In here? You want the whole den diving for cover?", "comfort", 1))
        if key == "sweet_expecting_4":
            return exchange([line],
                            ("I felt it!", "You did! I thought it might be too faint. Wait, there’s another one!", "comfort", 2),
                            ("Nothing yet.", "Give it a moment. They go quiet the instant I try to show anyone.", "trust", 1))
        if key == "sweet_expecting_5":
            return exchange([line],
                            ("Whose embarrassing bits?", "Yours, obviously. I came out of it looking magnificent.", "like", 1),
                            ("Tell them all of it.", "All of it? You’re sure? Well, little ones, your other parent insists…", "comfort", 2))
        if key == "stable_mate_17":
            return exchange([line],
                            ("I’m here. Just us.", "Good. Come closer. I missed you.", "comfort", 2),
                            ("I worry about you.", "I know. I worry about you too. When did you last sleep?", "trust", 1))
        if home == "kittypet" and key in ("stable_mate_4", "they_pregnant9"):
            line = "Did I ever tell you about the windowsill I grew up on? I wish our kits could sit there with us just once."
        return exchange([line],
                        ("Curl up beside them", "There. That’s better." if not devoted else "I’d know that purr anywhere. I hope they will too.", "comfort", 2),
                        ("What are you thinking?", "I wonder which of us they’ll run to when they’re in trouble.", "trust", 1))
    if key == "stable_mate_1":
        return exchange([line],
                        ("Let’s hear it.", "Little ones, I… See? Right there. Gone.", "like", 1),
                        ("They’ll love it anyway.", "They’ll have to. You’re the only one who knows how it ends.", "comfort", 1))
    if key == "sweet_you_expecting_6":
        return exchange([line],
                        ("What’s the mouse’s name?", "Mousestar. I didn’t say I’d thought it all through.", "like", 2),
                        ("Tell me the rest.", "Well, the very first thing Mousestar does is ban hunting.", "comfort", 1))
    if key in ("stable_mate_2", "upstanding_you_expecting2", "stable_mate_16"):
        return exchange([line],
                        ("I could use some sleep.", "I’ll keep watch. If anyone asks, you’re fast asleep already.", "comfort", 1),
                        ("Stay with me?", "You don’t have to ask twice.", "trust", 2))
    if key == "sweet_you_expecting_4":
        return exchange([line],
                        ("A little louder.", "[The purr grows until you can feel it through the moss.]", "comfort", 2),
                        ("I think they like it.", "Then I’ll keep going. Tell me when you’ve had enough.", "like", 1))
    return dict(intro=[line, company(manner, home, devoted)])

def scene(key, block, speaker, player, game):
    """Apply only to the reviewed English pregnancy scenes, without changing cast checks."""
    if key not in LINES and key not in FOREST and key != "you_pregnant20":
        return None
    cast = block.get("cats", {})
    expecting = "pregnant" in cast.get("t_c", {}).get("condition", ())
    if not expecting and "pregnant" not in cast.get("y_c", {}).get("condition", ()):
        return None
    if any(k.endswith("_scene_effects") for k in block):
        return None
    mood = disposition(speaker, player)
    cold = mood in ("hostile", "guarded")
    warm = mood in ("close", "devoted")
    manner, home = temperament(speaker), upbringing(speaker)
    subject, other = (speaker, player) if expecting else (player, speaker)
    row = getattr(game.clan, "pregnancy_data", {}).get(subject.ID, {})
    story = row.get("ww_private_visit_family", {})
    if (story and not story.get("shared")
            and {story.get("actor"), story.get("partner")} == {speaker.ID, player.ID}):
        # Even if the relationship is public the partners may not have spoken yet.
        # Keep casting data, but don't offer an old scene's litter guesses.
        if cold:
            line = "I came here for a little peace. Can we leave it at that?"
        elif warm:
            line = ("I’ve been waiting to see you. I wanted to talk. Now I don’t know where to start."
                    if expecting else "You’ve gone quiet on me. Want to walk a little way together?")
        else:
            line = "Sorry, I lost track of what you were saying. Can we talk later?"
        hidden = dict(block, intro=[line])
        hidden.pop("intro_choices", None)
        return hidden
    if key == "you_pregnant20":
        return guessing(block, mood)
    if key in FOREST:
        if cold:
            line = ("Get away from me. I don’t want you near the kits, even in a dream." if expecting
                    else "If you’re tired, wake up. I won’t slow down for you.")
        else:
            line = FOREST[key]
        return dict(block, intro=[line])
    if speaker.moons < 6 or player.moons < 6:
        return dict(block, **little_paws(key, speaker.moons < 6, cold, warm))

    if key == "theypreg_sign_rad1":
        reply = ("[At the sight of you, t_c stops and turns away.]" if cold else
                 "[You show the sign slowly. This time t_c gets the movement just right.]")
        return dict(block, intro=[LINES[key], reply])
    if cold:
        return dict(block, **guarded(key, expecting, mood == "hostile", manner, home))
    mate = any("mates" in rule.get("relationship", ()) and rule.get("cats_from") == ["t_c"]
               and rule.get("cats_to") == ["y_c"] for rule in block.get("relationships", ()))
    if mate:
        if not warm:
            return dict(block, **tentative(key, expecting, manner, mood))
        parent = row.get("second_parent") == other.ID
        if parent and key == "sweet_expecting_4" and not row.get("moons"):
            return dict(block, **exchange(["It’s too soon to feel them move. I keep trying anyway."],
                        ("Can I try too?", "Here. Put your paw next to mine.", "comfort", 1),
                        ("What do you feel?", "Mostly my own heart going like a rabbit’s.", "trust", 1)))
        return dict(block, **partner(key, expecting, manner, home, mood == "devoted", parent))

    if (key in ("neurotic_theypregnant_SQ2", "neurotic_theygrieving_SQ10", "they_pregnant7_1",
                "they_pregnant6", "neurotic_theypregnant_SQ1")
            and player.moons >= 12 and confiding(speaker, player)):
        return dict(block, **confidence(key, manner, home))
    line = LINES[key]
    if key == "you_pregnant12":
        return dict(block, **exchange([line],
                    ("So we look after each other.", "I like that. I’d start with the bit about feeding the elders.", "like", 1),
                    ("I’ll ask what they think.", "You’ll get six answers before you’ve finished the question.", "comfort", 1),
                    ("We don’t always follow it.", "No. I suppose they ought to hear that from us first." if warm
                     else "I’d be careful who you say that to.", "", 0)))
    if key == "you_pregnant22":
        return dict(block, **exchange([line],
                    ("A fat vole.", "I’ll keep an eye out when I’m next at the pile.", "like", 1),
                    ("I can’t stand the smell.", "Oh! Let me get this out of here, then.", "comfort", 1),
                    ("What did you have in mind?", "Something I didn’t have to walk the length of the territory for.", "", 0)))
    if key == "you_pregnant23":
        return dict(block, **exchange([line],
                    ("Moss-ball.", "I’d better make two. One always ends up under a nest.", "like", 1),
                    ("Feathers.", "I know just the ones. They flutter all the way down.", "comfort", 1)))
    if key == "you_pregnant8" and home != "clan":
        line = ("The first bed I remember was a laundry basket. I still think all kits should have one."
                if home == "kittypet" else "I’d have liked a den like this when I was little.")
    if key == "you_pregnant19" and not row.get("moons"):
        line = "How long before you can feel them move? I’d be holding my breath all day."
    if key == "sweet_you_expecting_1":
        return dict(block, **exchange([line],
                    ("Soft, please.", "[t_c tucks the softest tuft under your chin.]", "comfort", 1),
                    ("The springy ones.", "Good. Those were the hardest to pull up.", "like", 1),
                    ("Keep some for yourself.", "Would you mind? My nest’s getting a bit thin.", "trust", 1)))
    if key in ("sweet_you_expecting_2", "you_pregnant3",
               "you_pregnant4", "you_pregnant14", "sweet_you_expecting_9"):
        return dict(block, **exchange([line],
                    ("Sit with me?", company(manner, home, warm) if warm else "Of course. Let me get comfortable.", "comfort", 1),
                    ("I could use a little quiet.", "I’ll keep the others out." if manner == "blunt" else "Of course. I’ll slip out quietly.", "", 0),
                    ("I’m scared.", "I’m here. Tell me the worst bit first." if warm else "Would you like me to fetch someone?", "trust", 1)))
    if key in ("sweet_expecting_10", "sweet_you_expecting_3"):
        return dict(block, **exchange([line],
                    ("A flower name?", "Cloverkit. Say it out loud. It feels soft, doesn’t it?", "like", 1),
                    ("Something fierce.", "Thornkit. Imagine calling that across the clearing.", "like", 1),
                    ("Let’s wait and see.", "Some names do fit better once there’s a little face to go with them.", "", 0)))
    if key == "unlawful_youpregGuy1":
        return dict(block, intro=[line, "More warriors for my patrols! What do you mean, they have to learn to walk first?"])
    if key == "upstanding_they_expecting":
        return dict(block, intro=[line, "I was hoping you hadn’t seen that. Could you hold this end?"])
    if key == "they_pregnant7":
        return dict(block, **exchange([line],
                    ("Help look for the lump", "[You dig through the moss. A little round pebble rolls out.]", "comfort", 2),
                    ("Try lying the other way.", "I have. The lump followed me.", "", 0)))
    if key in ("they_pregnant2", "they_pregnant3_1", "they_pregnant4", "they_pregnant10"):
        if home == "kittypet":
            line = ("My housefolk used to put down towels for the kits. I thought they were the softest things in the world."
                    if warm else "Do Clan kits really sleep on moss from the very first night?")
        elif home in ("loner", "rogue"):
            line = ("I’d have had to find a dry hole and hunt for myself. I still can’t quite believe you’re all here."
                    if warm else "A roof, a dry nest and a guard at the entrance. I’ve done worse.")
    if key in ("you_pregnant1", "you_pregnant2", "you_pregnant13", "you_pregnant16") and not warm:
        line = {"quiet": "I heard about the kits. I just wanted to say… well, congratulations.",
                "blunt": "Kits, eh? You’ll have your paws full.",
                "wry": "How many names has everyone offered you so far?",
                "plain": "I hear the nursery’s going to be busy again."}[manner]
    return dict(block, intro=[line])
