"""Places the dreamer can recognize and the cats they actually saw there."""
from random import Random

from dialogue.voices import disposition, temperament
from . import profile_roles
from .mentorship_rules import turned_away


# The first five openings correspond to these places, in order.
PLACES = {
    "pool": "A trickle of black water feeds a pool among the rushes. You lean over it. The surface wrinkles like the skin on old prey, and a bubble bursts under your nose. Rotten eggs. You jerk back, spitting. Something out in the middle is still making ripples.",
    "thorns": "Thorn stems knit together overhead, so tight even the mist has to creep along the ground. Tufts of fur hang from the hooks. You catch the warm, milky scent of the nursery on one of them. How did that get here?",
    "marsh": "You lift a paw. A long string of mud stretches after it, then breaks with a soft pop. The air tastes of sour reeds. All across the marsh the dead stalks are bending, one after another, along a trail that leads straight to you.",
    "birches": "White trunks crowd the bank. Strips of bark hang loose like the skin of a snake. They scrape together whenever you move. Under the smell of fox, you pick out the sharp scent of sap. Someone’s been clawing a way down.",
    "clearing": "Beyond the fallen oak lies a ring of earth beaten hard and smooth. Two long furrows end in a spray of grit. You know those marks. Someone was dragged off their paws here. The whole clearing reeks of sweat and old blood.",
}

# Each path has a decision before an outcome. Some lead into existing solo patrols.
PATHS = {
    "pool": ("life_df_og6", "rushes"),
    "thorns": ("life_df_J2", "snag", "gap"),
    "marsh": ("life_df_og11", "reeds"),
    "birches": ("life_df_J1", "bark"),
    "clearing": ("life_df_og4", "life_df_TBS2", "print"),
}

# The full patrol's drowning and injury rolls assume a committed patrol party.
# In a first dream the cat can still wake. Use the route's odds, with solo endings.
SOLO = {
    "life_df_og6": (
        "The bank crumbles. Inky water swallows your forelegs, tugging you toward a channel under the roots. A branch bobs just out of reach. Can you push off far enough to catch it?",
        "You claw your way back up the bank. The branch slips under without a sound.",
        "Your claws catch. You drag yourself along the branch until your belly scrapes gravel. For a long time, all you can do is cough.",
        "Your paws close on water. You wake with your mouth full of wet moss."),
    "rushes": (
        "Two ears poke out of the sludge. A whisker twitches. If you stretch across the rushes, you might reach the scruff.",
        "You call from the bank. The ears flatten and sink.",
        "You haul up a clump of sodden moss. A frog kicks free and lands on your nose. You nearly purr with relief.",
        "Teeth snap where your paw was a heartbeat ago. You stumble back. From the shallows comes a muffled purr."),
    "life_df_og11": (
        "Something watches you wade through the mud. You whirl. Nothing. There it is again, just at the edge of your sight. What if you pretend you haven’t noticed?",
        "You scramble onto firmer ground, afraid to look back.",
        "You wait. A paw sinks beside yours. When you turn, you’re just in time to see a narrow face vanish into the mist.",
        "You can stand it for three heartbeats. On the fourth you bolt, flinging mud in every direction."),
    "reeds": (
        "The trail stops at a nest woven from reeds. It’s just your size. A little warmth still clings to the hollow. You could curl up here.",
        "You skirt the nest. Something turns over in it behind you.",
        "As you settle, the sharp ends soften into moss. A familiar flank rises and falls against yours. You’re home.",
        "The reeds tighten round your paws. You tear free and wake with your claws tangled in your bedding."),
    "snag": (
        "A thorn has caught the tip of your tail. As you tug, a second one hooks your ear. If you edge forward you might squeeze through.",
        "You back out a whisker at a time, leaving a mouthful of fur behind.",
        "You flatten your ears and slide through. Behind you the thorns spring shut, trapping the mist on the other side.",
        "Another hook catches your whiskers. You wake with a yelp and a nestmate’s paw over your nose."),
    "gap": (
        "There’s a gap at the bottom of the hedge. From the far side, a voice whispers the name you had as a kit. You’d have to crawl.",
        "You keep very still until the voice starts calling for someone else.",
        "On the other side you find a tiny pawprint. Yours fits over it with room to spare.",
        "You poke your nose through. A voice in your own ear whispers, ‘Found you.’"),
    "bark": (
        "Fresh scores spiral up a leaning birch. From that high up you might see a way out. The bark peels under your claws.",
        "You put all four paws back on the ground. The tree goes on creaking.",
        "Above the mist you glimpse a ribbon of daylight. You leap for it and tumble out of your nest.",
        "The bark comes away in one long sheet. You hit the ground hard enough to wake yourself."),
    "print": (
        "A single pawprint dents the hard earth at the edge of the ring. You set your foot beside it. A second print appears behind you. Try the first step of a feint?",
        "You slip out of the ring. The prints stop at the edge.",
        "You twist sideways. Dust flies where your paws should have been. Whatever’s following you fell for it.",
        "You’re on your back before you finish the turn. Dust settles on your nose. You sneeze yourself awake."),
    "life_df_TBS2": (
        "A twig crackles at the edge of the training ground. An orange light flickers under a bush. Is that smoke you can smell?",
        "You give the thicket a wide berth. You’ve heard what fire can do.",
        "You scrape away a layer of leaves. Beetles scatter, their backs glowing like embers.",
        "Flames leap through the branches. You race for the trees, the crackling loud in your ears."),
}


def solo(key, chance=55, reward=5):
    intro, retreat, win, lose = SOLO[key]
    return dict(page="explore", route=key, text=intro, decline=retreat, chance=chance,
                outcomes=[dict(text=win, exp=reward), dict(text=lose, exp=0)])


def location(cat, state, arrivals):
    if state.get("area") in PLACES:
        return state["area"]
    text = state["text"]
    if text in arrivals:
        area = tuple(PLACES)[arrivals.index(text)]
    elif "black pool" in text:
        area = "pool"
    else:
        area = Random(f"{cat.ID}/{state['tick']}/place").choice(tuple(PLACES))
    state["area"] = area
    return area


def lesson(cat, owner, dark, pupil):
    if (pupil is None or pupil is cat or pupil.dead or not pupil.joined_df
            or pupil.moons < 6 or getattr(pupil, "faded", False)):
        return None
    mentor = profile_roles.teacher(pupil, owner.all_cats, dark)
    if (mentor is None or mentor is pupil or mentor is cat or mentor.moons < 6
            or turned_away(pupil, mentor.ID)):
        return None
    return mentor, pupil


def clearing(cat, state, owner, dark, rng):
    if "lesson" not in state:
        pairs = [pair for pupil in owner.all_cats.values()
                 if (pair := lesson(cat, owner, dark, pupil))]
        state["lesson"] = [c.ID for c in rng.choice(pairs)] if pairs else []
    ids = state["lesson"]
    if not ids:
        return None
    pair = lesson(cat, owner, dark, owner.all_cats.get(ids[1]))
    if pair and pair[0].ID == ids[0]:
        return pair
    return None


def examine(cat, state, owner, dark, rng):
    area = state["area"]
    text = PLACES[area]
    if area == "clearing":
        pair = clearing(cat, state, owner, dark, rng)
        if pair:
            mentor, pupil = pair
            memory = (cat.history.beginning or {}).get(profile_roles.SEEN, {}).get(pupil.ID)
            familiar = (isinstance(memory, dict) and memory.get("mentor") == mentor.ID
                        and type(memory.get("tick")) is int and memory["tick"] < state["tick"]
                        and bool(memory.get("overheard")))
            if familiar:
                exchange = (f"“Drop your shoulder.” You know that voice. It’s {mentor.name}. "
                            f"Then you hear {pupil.name} gasp, “I did. You moved!”")
                bond = disposition(cat, pupil)
                if bond in ("close", "devoted"):
                    exchange += " For a heartbeat you almost call out. You’d hoped they wouldn’t come back."
                elif bond in ("guarded", "hostile"):
                    exchange += " You ease back a step. You know better than to let that cat catch your scent."
            else:
                exchange = ("Thump! “Again. I can still hear you coming.”\n"
                            "“Then close your ears,” a second cat pants. Paws scuff the dirt behind the oak.")
            state.update(page="lesson", text=text + "\n\n" + exchange)
            return
        text += " Even the dust has settled. You have the place to yourself."
    state.update(page="look", text=text)


def noise(cat):
    trait = str(cat.personality.trait).lower()
    if trait in {"clumsy", "loud", "noisy", "boisterous", "rowdy", "careless", "reckless", "bouncy", "impulsive", "oblivious", "energetic"}:
        return 35
    if trait in {"quiet", "sneaky", "careful", "stealthy", "cautious"}:
        return 3
    return 8


def watch(cat, state, owner, dark, rng, join, game=None):
    pair = clearing(cat, state, owner, dark, rng)
    if not pair:
        state.update(page="outcome", text="You ease round the oak. Two sets of tracks lead away into the mist. You’re too late.")
        return
    mentor, pupil = pair
    seen = cat.history.beginning.setdefault(profile_roles.SEEN, {})
    last = seen.get(pupil.ID, {})
    previous = last.get("overheard") if last.get("mentor") == mentor.ID else None
    seen[pupil.ID] = dict(mentor=mentor.ID, tick=state["tick"], joined=join)
    if previous:
        seen[pupil.ID]["overheard"] = previous
    state.update(teacher=mentor.ID, pupil=pupil.ID)
    mood = disposition(pupil, cat)
    if join:
        reaction = {
            "hostile": "“Oh, good. I’ve wanted a go at you for moons.”",
            "guarded": "“What are you doing here? Who else knows?”",
            "friendly": "“You too? I thought I was the only one.”",
            "close": "“Please don’t look at me like that. Let me explain.”",
            "devoted": "“You found me.” For a moment you’re nose to nose. “I meant to tell you. I swear.”",
        }.get(mood, "“I’ve never seen you here before.”")
        instruction = ("“Less chatter. Try to put my apprentice on the ground.”"
                       if temperament(mentor) == "blunt" else "“Go on, then. See if you can get past my apprentice.”")
        state.update(page="spar", text=f"“Let me try.” You step into the ring. {pupil.name} freezes. {reaction}\n\n{mentor.name} flicks a tail between you. {instruction}")
        return
    voices = (
        f"“You said we’d keep our claws in,” {pupil.name} pants.\n“Here, yes,” {mentor.name} says. “Tomorrow you’ll try it on the dawn patrol.”",
        f"“What if they ask about the scratches?” {pupil.name} whispers.\n{mentor.name} laughs. “You fell in a bramble patch. Just like last time.”",
        f"“I did what you asked,” {pupil.name} mutters. “I counted the guards.”\n“Good.” {mentor.name} leans closer. “Now tell me when they change.”",
    )
    secret = rng.choice([line for line in voices if line != previous])
    if game is not None:
        from . import forest_news
        story = forest_news.conversation(game, owner, pair)
        if story:
            secret = forest_news.share(game, story, pair)
    cat.history.beginning[profile_roles.SEEN][pupil.ID]["overheard"] = secret
    state.update(page="outcome", text="You peer through a split in the oak.\n\n" + secret)
    if rng.randrange(100) < noise(cat):
        state.update(page="caught", text=state["text"] + f"\n\nBark snaps under your paw. {mentor.name} whips round. “Spying on us?”")
    else:
        state["text"] += "\n\nYou slip away while their backs are turned."


def finish(cat, state, owner, dark, index):
    pupil = owner.all_cats.get(state["pupil"])
    pair = lesson(cat, owner, dark, pupil)
    if not pair or pair[0].ID != state["teacher"]:
        state.update(page="outcome", text="Mist rolls across the ring. When it lifts, the tracks stop at your paws.")
        return
    mentor, pupil = pair
    if state["page"] == "caught":
        if index == 0:
            text = f"You bolt. {mentor.name} is so close you feel hot breath against your tail. You dive through a gap in the roots and land in your nest, still running."
        elif index == 1:
            if disposition(pupil, cat) in ("friendly", "close", "devoted"):
                text = f"“I got lost.”\n“I asked for company,” {pupil.name} blurts out. “Blame me.”\n\nYou catch the desperate flick of a tail and slip away before {mentor.name} can ask another question."
            else:
                text = f"“I got lost.”\n“Then get lost somewhere else.” {mentor.name} cuffs you so hard your ears ring. You wake with a paw pressed to your cheek."
        else:
            text = f"“What are you teaching them?”\n“This.” {mentor.name} knocks your paws from under you. Claws rake your shoulder. You jolt awake, searching your fur for blood."
    elif index == 2:
        text = f"“Forget it. I’m going home.” You duck under the oak. Behind you, {mentor.name} calls for the lesson to start again."
    elif index == 0:
        cat.experience += 5
        text = f"You glance left and spring right. {pupil.name} swipes at empty air.\n\n“Did you see that?” {mentor.name} asks. “You watched the eyes. Next time, watch the shoulders.” You tuck that away for daylight."
    else:
        cat.experience += 2
        text = f"You plant your paws and wait. {pupil.name} ducks low and hooks your ankle. The breath leaves you in a rush.\n\n“Now you know why we practice falling,” {mentor.name} murmurs."
    state.update(page="outcome", text=text)
