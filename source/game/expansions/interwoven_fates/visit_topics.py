"""Things a visitor may volunteer. These never sample the other Clan's private news."""
from dialogue.voices import confiding, temperament, upbringing
from wilder_worlds_core.talk_replies import TALK_TOPICS


def exchange(topic, saved, cat, player):
    if topic not in TALK_TOPICS or topic in saved.get("topics", ()):
        raise ValueError("Pick a subject you haven’t already covered tonight.")
    c = saved["context"]
    voice = temperament(cat)
    trusts = confiding(cat, player)
    name = str(cat.name)
    turn = c["tick"] + sum(map(ord, str(cat.ID))) + len(saved.get("topics", ()))
    other = turn % 2
    if topic == "general":
        question = ("What were you thinking about just then?", "What would you do with a whole day to yourself?")[other]
        words = {
            "quiet": ("That you don’t keep asking me what’s wrong when I go quiet. I like that.",
                      "Find a patch of sun where no one could find me. Well, almost no one."),
            "wry": ("How long I could balance this leaf on your ear before you noticed. Hold still.",
                    "Sleep till sunhigh. Then spend the rest of the day telling everyone what a hard hunt I’d had."),
            "blunt": ("Your whiskers twitch every time you’re about to ask me something. There. You did it again.",
                      "Follow the river till I found out where all that water goes. Would you come?"),
            "plain": ("How different you sound here. I could pick your voice out of a whole Gathering now.",
                      "I’d follow a trail for the fun of it. I hate turning back just when the scents get interesting."),
        }[voice][other]
        if other and voice == "wry":
            label, answer = "And what did you catch?", f"“A good long nap.” {name}’s whiskers twitch."
        elif other:
            label, answer = "Could I come too?", f"“I was hoping you would.” {name} gives you a pleased little nudge."
        elif voice == "wry":
            label, answer = "Hold perfectly still", "You wait until the leaf is in place, then flick it neatly onto your companion’s nose."
        elif voice == "blunt":
            label, answer = "Try to keep a straight face", f"You hold your whiskers still. {name} snorts. “Now I know you’re up to something.”"
        else:
            label, answer = "Tell them you feel at ease here", f"“I can breathe out here,” you tell {name}. “Me too.” Your companion settles a little closer."
    elif topic == "clan":
        question = "What’s the hardest part of your duties?"
        if c["healer"]:
            words = ("Knowing when to send a visitor away so a sick cat can sleep. Especially when it’s their kit.",
                     "When a patient says they’re fine and I know they’ve been limping all the way to my den.")[other]
        elif c["apprentice"]:
            words = ("That wait after a pounce, before I look up to see my mentor’s face.",
                     "I know every scent on our border until somebody asks me to name them. Then I can’t remember one.")[other]
        elif c["official"]:
            words = ("Deciding who stays behind. I remember how it felt to be the one watching the patrol leave.",
                     "If I hesitate, everyone sees it. Sometimes I’d like a moment to think.")[other]
        elif str(cat.status.rank) == "elder":
            words = "Watching a young cat make the same mistakes I did and waiting to be asked for advice."
        elif voice == "wry":
            words = "Keeping a straight face when someone explains, very slowly, how to catch a mouse I’ve already caught."
        else:
            words = ("Being at the front of a patrol. I keep counting pawsteps behind me." if voice == "quiet"
                     else "Coming back empty-pawed when everyone saw me leave at dawn.")
        label = "What helps?"
        answer = ("“Having someone beside me who’s done it before.”" if c["apprentice"] else
                  "“On a bad day? A cat who’ll sit with me and let me grumble for a bit.”")
    elif topic == "family":
        question = "Who do you go to when something’s bothering you?"
        if not trusts:
            words = "I’d rather keep names out of it. They haven’t chosen to meet anyone across the border."
            if c.get("date"):
                words = "I’d rather keep names out of it. It’s hard enough facing them in camp as it is."
            label, answer = "I understand.", "“Thank you.” You watch the fur along your companion’s spine settle."
        elif c.get("date") and not other:
            words = "You, lately. You always know when I want advice and when I just need to complain."
            label, answer = "Which is it this time?", f"“Neither.” {name} brushes your ear with a whisker. “I wanted to see you.”"
        else:
            words = ("You, lately. It’s easier when I know you won’t be sharing a nest with the cat I’m cross with.",
                     "Sometimes I try to imagine what you’d say. You give very good advice when I’m doing both voices.")[other]
            label, answer = "How would I say it?", f"{name} sits up very straight. “Have you tried eating something first?” You can’t quite deny it."
    elif topic == "faith":
        question = "Do you ever wonder if StarClan can see us here?"
        if c["healer"]:
            words = ("I listen for them so hard some nights that even my own thoughts sound like a message.",
                     "I’d like to know if they’re listening when I’m awake. I always forget half my questions in dreams.")[other]
        elif voice == "blunt":
            words = "If they’ve something to tell me, they can come right out and say it. I’m no good at guessing."
        elif voice == "wry":
            words = "Do you think they take turns? I hope whoever’s watching likes a good bit of gossip."
        else:
            words = ("I wonder if the cats we miss know when we’re thinking of them.",
                     "Sometimes I look up and feel quite certain someone’s looking back. Then a cloud comes over.")[other]
        label, answer = "Look up together", f"You follow {name}’s gaze. For a long while neither of you speaks."
    elif topic == "recent":
        question = "How have things been since I saw you?"
        last = (cat.history.beginning or {}).get("ww_short_night", {})
        if last.get("late") and 0 < c["tick"] - last.get("tick", -100) <= 4:
            words = ("I nearly fell asleep over my prey after that late night. Someone wanted to know where I’d been."
                     if last.get("witness") else "I was out late the other night. I slept so hard afterwards that I woke up with moss in both ears.")
        elif c.get("war"):
            words = ("When I hear a patrol coming back, I count the voices. Then I wonder if you’re doing the same."
                     if trusts else "I’ll tell you how I am. You know I can’t tell you where our patrols have been.")
        elif c.get("cold"):
            words = "I woke up with my whiskers stuck to the moss. I thought someone had hold of me."
        elif c.get("wet"):
            words = "I’ve spent half the day drying out and the other half finding new ways to get soaked."
        else:
            words = ("I saw the first light catch a spiderweb this morning. Every thread had a bead of water on it.",
                     "A thrush has been calling just before dawn. I woke up early today to see if I could spot it.")[other]
        label = "I’m glad you came."
        answer = ("“So am I.” For an instant you feel the lightest touch of a tail against yours." if trusts
                  else "“I wanted a chance to talk where I could hear myself think.”")
    else:
        question = "What do you think it’s like to live beyond the Clans?"
        origin = upbringing(cat)
        words = {
            "kittypet": "My housefolk used to leave a warm place for me by the window. I can still smell the wood when the sun hits it.",
            "rogue": "You learn which sounds mean trouble. Sometimes I still wake up at the scrape of a claw.",
            "loner": "Some mornings I miss setting off without telling anyone which way I meant to go.",
        }.get(origin, ("I wonder how you decide where home is when you could sleep anywhere.",
                       "Imagine following a mouse as far as you like without once checking for a scent mark.")[other])
        label = "Would you choose it?"
        answer = ("“For a day, perhaps. Ask me again when it’s raining.”" if voice == "wry" else
                  "“I’d miss knowing there was a place for me when I got tired.”")

    gesture = {
        "quiet": ("looks down at your paws", "draws a little circle in the dirt", "speaks so softly you lean closer"),
        "blunt": ("meets your gaze", "pricks both ears", "answers at once"),
        "wry": ("tilts their head", "flicks a whisker", "gives the question a moment’s thought"),
        "plain": ("thinks for a moment", "looks over at you", "turns an ear your way"),
    }[voice][turn % 3]
    opening = (f"“{question}” you ask.", f"You glance at {name}. “{question}”", f"“{question}”")[turn % 3]
    return dict(topic=topic, prompt=f"{opening}\n\n{name} {gesture}. “{words}”",
                label=label, answer=answer)
