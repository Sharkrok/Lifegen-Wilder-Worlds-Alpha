"""The first trail into the Dark Forest. No invitation is a binding choice."""
from random import Random

from . import mentorship, dream_paths, forest_news
from .mentorship_rules import turned_away
from wilder_worlds_core.afterlife_deeds import COUNT, condemned
from dialogue.voices import disposition, temperament, upbringing

KEY = "ww_thorn_dream"
ARRIVALS = (
    "You fall asleep with your chin on your paws. Something cold brushes your nose. When you open your eyes, a black stream is running through your nest. You scramble up. There’s no nest. No camp. Just trees, all leaning the wrong way.",
    "You were half asleep when you heard a cat calling from outside the den. You must have followed. Now the voice is gone and a thorn has caught your ear. Through the bare branches overhead you can’t find a single star.",
    "You tuck your nose under your tail and drift off. A moment later you’re coughing up mud. The ground sucks at your pads. In the trees ahead, two yellow lights blink out together.",
    "The last thing you remember is the warmth of your nest. Now you’re standing in a wood you’ve never seen. You open your mouth to taste the air. Old blood. And under it, the sour stink of a fox. Why can’t you hear anything?",
    "Sleep comes slowly. When it does, you wake beneath a fallen oak. Deep claw marks score the bark above your head. You stretch up to fit a paw inside one. A fresh curl of wood drops onto your nose.",
)
RETURNS = (
    "You’ve barely closed your eyes when the mud comes creeping up between your toes. No. You dug yourself out of this place once already. You can still feel your nest under your belly. Why can’t you wake up?",
    "The same bent trees. The same rotten leaves. You kick a clod of black earth so hard it breaks against a trunk. How many times do you have to leave before this place gets the hint?",
    "You tried sleeping in a different spot tonight. For all the good it did. Beyond the thorns you can see the little patch of flattened leaves where you hid last time. Something else has been lying there too.",
    "You know where the trail ends. You know which way you ran. This time you keep your eyes tight shut. A paw taps your shoulder. Once. Twice. By the third tap you’re on your feet.",
)
HIDE = (
    "You crawl beneath a tangle of roots and breathe into your fur. Slowly, the smell of wet earth gives way to moss. You open one eye. Home.",
    "You lie so still a beetle walks over your paw. When you twitch, it’s a scrap of bedding caught between your claws. Morning light spills into the den.",
    "You bury your nose in your tail and count the breaths of the cat sleeping beside you. It takes a long time to hear them again.",
)


def in_shadow(cat):
    childhood = (cat.history.beginning or {}).get("brook_leader_child")
    return (cat.moons < 12 and isinstance(childhood, dict)
            and childhood.get("dark_hearted") is True)


def dark_thought(cat):
    thought = str(getattr(cat, "thought", "")).casefold()
    return (in_shadow(cat) or str(cat.personality.trait).casefold() in {"bloodthirsty", "vengeful"}
            or ("going to kill " in thought and "take their position" in thought)
            or thought.startswith(("plots to murder ", "dreams of killing ", "imagines killing ",
                                   "is having dark thoughts", "is plotting to kill ")))


def eligible(cat):
    return (not cat.dead and cat.moons >= 6 and not cat.joined_df and not cat.graduated_df
            and not cat.df_mentor and not cat.status.is_outsider
            and not (cat.history.beginning or {}).get("brook_soul_lost"))


def signs(cat):
    data = cat.history.beginning or {}
    attempts = data.get(COUNT, 0)
    record = cat.history.murder or {}
    murders = record.get("is_murderer") if isinstance(record, dict) else None
    return (attempts if type(attempts) is int else 0,
            len(murders) if isinstance(murders, list) else 0,
            data.get("ww_dark_invitation", 0))


def schedule(cat, tick):
    if not eligible(cat):
        return None
    if cat.history.beginning is None:
        cat.history.beginning = {}
    data = cat.history.beginning
    last = data.get(KEY) or {}
    if last.get("page"):
        return last
    evidence = list(signs(cat))
    if last:
        if last["tick"] >= tick or evidence == last["signs"]:
            return None
    elif not (condemned(cat) or dark_thought(cat) or evidence[2]):
        return None
    visits = last.get("visits", 0)
    escapes = last.get("escapes", 0)
    if escapes:
        text = RETURNS[(escapes - 1) % len(RETURNS)]
    elif visits:
        text = "You know that smell. You’re back among the trees, and this time your own pawprints lead you in."
    elif in_shadow(cat):
        text = ("You fall asleep wishing they’d stop comparing you to your parent. In your dream "
                "the Clan is calling your name at last. You hurry toward the voices. Beyond the "
                "brambles there’s no clearing, just a black pool. In the water, a pair of eyes "
                "watch you. You blink. They don’t.")
    else:
        text = Random(f"{cat.ID}/{tick}/{cat.name}").choice(ARRIVALS)
    state = dict(visits=visits+1, escapes=escapes, tick=tick, signs=evidence,
                 page="arrival", text=text)
    dream_paths.location(cat, state, ARRIVALS)
    data[KEY] = state
    return state


def teachers(cat, owner, dark):
    result = []
    for candidate in owner.all_cats.values():
        if (candidate is cat or not candidate.dead or candidate.moons < 12
                or not mentorship.present(candidate, dark)
                or turned_away(cat, candidate.ID)):
            continue
        seen = {cat.ID}
        current = candidate
        while current is not None and current.ID not in seen:
            seen.add(current.ID)
            current = owner.all_cats.get(current.df_mentor)
        if current is None:
            result.append(candidate)
    return result


def question(cat, spirit):
    manner = temperament(spirit)
    if upbringing(spirit) == "kittypet":
        prompt = "My housefolk used to shut me in at night. I learned to lift the latch. What would you do with an open door?"
        replies = ("Slip out quietly", "Hold it for a friend", "Make them chase me")
        best = 0
    elif manner == "blunt":
        prompt = "Show me your claws, {name}. Good. What are you going to do when a bigger cat pins you?"
        replies = ("Fight back", "Wait for a mistake", "Call for help")
        best = 0
    elif manner == "quiet":
        prompt = "Listen. There’s a cat behind us. How long do you think we’ve had company?"
        replies = ("Since I arrived", "Stay still and listen", "Turn and look")
        best = 1
    elif manner == "wry":
        prompt = "I’ve been dead longer than you’ve been breathing, {name}. Think you can make me flinch?"
        replies = ("Bare my teeth", "Say I doubt it", "Look past one ear and gasp")
        best = 2
    else:
        prompt = "You found your way in. Tell me, {name}, what would you give to find your way back?"
        replies = ("Anything", "What are you offering?", "Nothing. I want to wake up.")
        best = 1
    return prompt.format(name=cat.name), replies, best


def invitation(spirit):
    if upbringing(spirit) == "kittypet":
        return "Good. You’ll need to know how to get out of here, too. Be my apprentice and I’ll show you the way."
    return {
        "blunt": "All right. Pin me. If you can keep me down for three breaths, I’ll let you brag about it at your first lesson. Well? Will you be my apprentice?",
        "quiet": "You heard them too, didn’t you? Come back tomorrow night. I could teach you to walk right past them without stirring a leaf. I’ve been looking for an apprentice.",
        "wry": "Oh, very funny. You nearly had me. Come be my apprentice. I want to see you pull that trick on a cat who’s expecting it.",
    }.get(temperament(spirit), "A way home, for one thing. And if you’ll be my apprentice, I’ll teach you how to come back on purpose.")


def options(state):
    if state.get("page") == "whispers":
        return ("Stay and listen", "Walk away")
    if state.get("page") == "heard":
        return ("Slip away",)
    if state.get("page") == "ring":
        return ("Watch from the roots", "Slip away")
    return {
        "arrival": ("Hide and go back to sleep", "Explore", "Find another cat", "Examine your surroundings"),
        "look": ("Hide and go back to sleep", "Explore", "Find another cat"),
        "lesson": ("Hide and go back to sleep", "Sneak closer and listen", "Join the lesson"),
        "spar": ("Feint to one side", "Wait for them to strike", "Back out of the ring"),
        "caught": ("Run", "Say you got lost", "Ask what they’re teaching"),
        "explore": ("Go closer", "Turn back"),
        "question": tuple(state.get("answers", ())) + ("Back away",),
        "offer": ("Become their apprentice", "Refuse and wake up"),
        "outcome": ("Wake up",),
        "end": ("Continue",),
    }.get(state.get("page"), ())


def respond(cat, state, index, owner, game, dark, rng):
    if (cat is not game.clan.your_cat or (cat.history.beginning or {}).get(KEY) is not state
            or index not in range(len(options(state)))):
        raise ValueError("This dream has already ended.")
    phase = state["page"]
    if phase in ("outcome", "end"):
        state.pop("page")
        for key in ("answers", "best", "text", "teacher", "lesson", "pupil"):
            state.pop(key, None)
        return
    if not eligible(cat):
        state.update(page="end", text="The trail slips away beneath your paws.")
        return
    if phase == "ring":
        story = forest_news.ceremony(game, owner) if index == 0 else None
        if story and story[0]["key"] == state.get("ceremony"):
            state.update(page="outcome", text=forest_news.share(game, story))
        else:
            state.update(page="outcome", text="You slip back into the mist. The voices fade behind you.")
        return
    if phase in ("caught", "spar"):
        dream_paths.finish(cat, state, owner, dark, index)
        return
    if phase in ("arrival", "look", "lesson"):
        area = dream_paths.location(cat, state, ARRIVALS)
        if index == 0:
            state.update(page="end", text=HIDE[state["escapes"] % len(HIDE)])
            state["escapes"] += 1
        elif phase == "lesson":
            dream_paths.watch(cat, state, owner, dark, rng, join=index == 2, game=game)
        elif area == "clearing" and index in (1, 3) and (news := forest_news.ceremony(game, owner)):
            state.update(page="ring", ceremony=news[0]["key"],
                         text="Beyond the oak, cats crowd shoulder to shoulder around a bare patch of earth. A tail lifts. The whole clearing falls silent.")
        elif index == 3 or (index == 1 and area == "clearing" and dream_paths.clearing(cat, state, owner, dark, rng)):
            dream_paths.examine(cat, state, owner, dark, rng)
        elif index == 1:
            state.update(**explore(cat, rng, area))
        else:
            available = teachers(cat, owner, dark)
            if not available:
                state.update(page="outcome", text="You follow a trail of pawprints to a rotting stump. They’re your own. You haven’t heard so much as a whisker brush the grass.")
                return
            spirit = rng.choice(available)
            prompt, answers, best = question(cat, spirit)
            feeling = disposition(spirit, cat)
            greeting = {
                "hostile": "You. Don’t come any closer.",
                "guarded": "Keep your paws where I can see them.",
                "friendly": "Well, there’s a face I know.",
                "close": "You came all this way to see me?",
                "devoted": "Oh, I’ve missed you. Let me get a good look at you.",
            }.get(feeling, f"They call me {spirit.name}.")
            if hasattr(game.clan, "age"):
                forest_news.df_meetings.remember((cat, spirit), game, "thorn_dream")
            state.update(page="question", teacher=spirit.ID, answers=list(answers), best=best,
                         text=f"A branch lifts. {spirit.name} steps out from under it.\n\n“{greeting} {prompt}”")
        return
    if phase == "explore":
        resolve_exploration(cat, state, index, rng)
        return
    spirit = owner.all_cats.get(state["teacher"])
    if spirit not in teachers(cat, owner, dark):
        state.update(page="outcome", text="The scent goes cold. You call once, but nobody answers.")
        return
    if phase == "question":
        if index == 3:
            state.update(page="outcome", text="You back into the bracken. No pawsteps follow you.")
        elif index == state["best"] and disposition(spirit, cat) != "hostile":
            state.update(page="offer", text=f"{spirit.name} tips one ear toward the trees.\n\n“{invitation(spirit)}”\n\nAccepting unlocks Dark Forest patrols at night.")
        else:
            state.update(page="outcome", text=f"“That’s your answer?” {spirit.name} turns away. “Then you’ve got nothing to learn from me.” The branches knit together again.")
        return
    if index == 1:
        state.update(page="outcome", text=f"“I’ve got a life to get back to.”\n\n{spirit.name} snorts. “Enjoy it while it lasts.”")
        return
    # Bind the actual cat from this scene before join_df can pick a random one.
    cat.df_mentor = spirit.ID
    cat.join_df()
    if cat.ID not in spirit.df_apprentices:
        spirit.df_apprentices.append(cat.ID)
    state.update(page="end", text=f"“Tomorrow night, then.” {spirit.name} presses a cold nose to your brow.\n\nYou wake with mud between your toes. Your Dark Forest mentor is {spirit.name}. Look for the Dark Forest symbol in Patrols at night.")


# Only solo, text-and-experience routes that don't assume a previous visit.
# The full patrol resolver owns injuries, new arrivals and party-wide effects.
ROUTES = {"life_df_og4": (1, 0), "life_df_J1": (2, 2), "life_df_J2": (3, 2)}


# The same encounters and rewards, told from the perspective of a first visit.
TRAILS = {
    "life_df_og4": (
        "Somewhere ahead, cats are fighting. You can hear claws tearing at bark. Through the brambles you see an empty clearing. The sounds go on.",
        "You edge backward until the noise fades. A torn tuft of fur clings to a thorn beside your ear.",
        "Two shadows break from the mist. One ducks beneath the other’s belly and hooks a hind paw. They vanish. When the fight begins again you watch the paws this time.",
        "A yowl splits the air. All at once there are cats everywhere, snapping at your heels. You wake kicking at the wall of your den.",
    ),
    "life_df_J1": (
        "Beyond a stand of dead birches, the ground drops away. Something’s been wearing a path down the bank. You can just make out the first few pawprints.",
        "A stick snaps behind you. You’re halfway up the bank before you realize it was your own tail.",
        "The fog swallows the path. You try following the slope with your whiskers instead. By the time the birches come back into view, you could find your way here blind.",
        "You follow the tracks until you find a splinter of birch bark caught in one print. You look down. The pad of your paw stings.",
    ),
    "life_df_J2": (
        "A hiss of pain comes from a tangle of dead branches. Your paws are already moving before it occurs to you to wonder what hurt the cat.",
        "You wait for the cat to call again. The silence follows you all the way back to your nest.",
        "The injured cat is gone. Under the roots you find a hollow just big enough for two cats, with a way out on either side. You tuck a white stone by the entrance.",
        "You call until your throat hurts. Every time you hear the cry again it’s farther away.",
    ),
}


def explore(cat, rng, area):
    from scripts.game_structure.localization import load_lang_resource

    paths = dream_paths.PATHS[area]
    choices = [dream_paths.solo(key) for key in paths if not key.startswith("life_df_")]
    for row in load_lang_resource("patrols/lifegen/df.json"):
        key = row["patrol_id"]
        if key not in paths:
            continue
        if key in dream_paths.SOLO:
            choices.append(dream_paths.solo(key, row["chance_of_success"]))
            continue
        if key not in ROUTES:
            continue
        if row.get("min_max_status") and str(cat.status.rank) not in row["min_max_status"]:
            continue
        win, lose = ROUTES[key]
        outcomes = [row["success_outcomes"][win], row["fail_outcomes"][lose]]
        if any(set(result) - {"text", "exp", "frequency"} for result in outcomes):
            continue
        intro, retreat, success, failure = TRAILS[key]
        outcomes = [dict(result, text=text) for result, text in zip(outcomes, (success, failure))]
        choices.append(dict(page="explore", route=key, text=intro,
                            decline=retreat, chance=row["chance_of_success"],
                            outcomes=outcomes))
    if not choices:
        return dict(page="outcome", text="The fog closes in. You feel your way back by the roots.")
    return rng.choice(choices)


def resolve_exploration(cat, state, index, rng):
    text = state.pop("decline")
    outcomes = state.pop("outcomes")
    chance = state.pop("chance")
    if index == 0:
        result = outcomes[0 if rng.randrange(100) < chance else 1]
        text = result["text"]
        cat.experience += result["exp"]
    state.update(page="outcome", text=text)
