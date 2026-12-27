"""Private conversations about an old escape or a confidence broken before it."""

from dialogue.voices import temperament
from .services import history_beginning, rank

KEY = "ww_outing_memories"
ACTIONS = {
    "story_outing_sorry": "Apologize for going behind their back",
    "story_outing_safety": "Explain why you were worried",
    "story_outing_path": "Trace the route together",
    "story_outing_scared": "Admit you were scared",
    "story_outing_stride": "Try a warrior’s stride again",
    "story_outing_tracks": "Draw the webbed tracks",
    "story_outing_cave": "Make the cave breathe again",
    "story_outing_border": "Test each other’s noses",
}

# Only use details both cats experienced on the original trail.
TRAILS = {
    "training": ("story_outing_stride", "You had to jump to fit your paws into a warrior’s tracks."),
    "water": ("story_outing_tracks", "I can still picture those webbed tracks ending right at the water."),
    "cave": ("story_outing_cave", "I thought something huge was breathing on us from inside."),
    "border": ("story_outing_border", "That scent line made my eyes water. I couldn’t pick out a single cat."),
}


def remember(actor, peer, tick, outcome, place, *, trail=None):
    kit = rank(actor) == "kitten" or rank(peer) == "kitten"
    if outcome != "reported" and (not kit or not place):
        return
    history = history_beginning(actor)
    memories = history.setdefault(KEY, {})
    # A friend can grow into their apprentice name before both cats are free.
    for key, row in list(memories.items()):
        if tick - row["tick"] > 24:
            del memories[key]
    memories[peer.ID] = dict(tick=tick, outcome=outcome, place=place)
    if trail in TRAILS:
        memories[peer.ID]["trail"] = trail


def read(actor, peer):
    return (actor.history.beginning or {}).get(KEY, {}).get(peer.ID)


def proposal(actor, peer, now):
    memory = read(actor, peer)
    if (not memory or "offered" in memory or not 1 <= now - memory["tick"] <= 24
            or any(c.moons < 6 or rank(c) == "kitten" or c.illnesses or c.not_working()
                   for c in (actor, peer))):
        return
    from .affectionate_gifts import public_parents

    siblings = bool(public_parents(actor) & public_parents(peer))
    style = temperament(peer)
    outcome = memory["outcome"]
    if outcome == "reported":
        words = {
            "quiet": "“I keep thinking about the time I asked you to sneak out. Did I scare you that much?”",
            "wry": "“I asked you to sneak out with me and got my very own guard instead. Why did you tell?”",
            "blunt": "“You could have told me to my face that sneaking out was a mouse-brained idea. Why tell on me?”",
            "plain": "“When I asked you to sneak out, I thought you’d keep it between us. Why did you tell?”",
        }[style]
        choices = ("story_outing_sorry", "story_outing_safety")
    else:
        place = memory["place"]
        lead = ("I wonder if I could still find the way back. You always knew where to turn."
                if style != "wry" else "Think they’d let us lead a patrol if we told them we already know the way?")
        if siblings:
            lead = ("I used to think I could find you anywhere by the sound of your paws. You were so quiet out there."
                    if style != "wry" else "All that practice creeping up on each other in the nursery finally paid off.")
        if outcome == "caught":
            lead = ("My ears still burn when I remember getting caught." if style == "quiet" else
                    "I thought getting caught would be the end of our chances of ever going on a real patrol.")
        choices = ("story_outing_path", "story_outing_scared")
        if detail := TRAILS.get(memory.get("trail")):
            action, observation = detail
            lead = observation + " " + lead if outcome == "caught" or siblings else observation
            choices = (action, *choices)
        words = f"“Remember sneaking out to {place}? {lead}”"
    return dict(kind="outing", actor=actor.ID, partner=peer.ID, stage=0, siblings=siblings,
                next_tick=memory["tick"] + 1, incident=memory["tick"], outcome=outcome,
                choices=choices, words=words)


def valid(actor, peer, story, now):
    memory = read(actor, peer)
    return bool(memory and "answer" not in memory and memory.get("offered") == now
                and memory["tick"] == story.get("incident") and memory["outcome"] == story.get("outcome"))


def answer(peer, story, action):
    style = temperament(peer)
    name = peer.name
    if action == "story_outing_sorry":
        reply = ("“I’d rather hear you say no than have to guess who else knows.”" if style == "quiet" else
                 "“Next time, tell me first. Even if you still have to tell someone else.”")
        if story.get("siblings"):
            reply = "“I told you first because you’re my sibling. I wanted you on my side.”"
        return {"trust": 2}, f"“I’m sorry I went behind your back.” {name} studies your face. {reply}"
    if action == "story_outing_safety":
        reply = ("“You could have started with that.”" if style == "blunt" else
                 "“I didn’t think about you sitting here, waiting for me.”")
        return {"trust": 1, "respect": 1}, f"“If you went alone and got hurt, who’d know where to look?” {name} falls quiet. {reply}"
    if action == "story_outing_stride":
        reply = {
            "quiet": "“Look.” Two sets of tracks, side by side. “We both fit.”",
            "blunt": "“Too easy. Now keep up with me.” You have to run to catch up.",
            "wry": "“That warrior’s legs must have gotten shorter.”",
            "plain": "“One day some kit’s going to try to step in ours.”",
        }[style]
        return {"like": 2}, f"You mark out the distance in the dust. You and {name} step across it without a hop. {reply}"
    if action == "story_outing_tracks":
        reply = ("“A duck.” A paw smooths away the last print. “Or a very determined frog.”"
                 if style == "wry" else "“See how deep the toes went? I think it took off.”")
        return {"respect": 2}, f"You sketch the tracks in the dirt. {name} adds a line for the water. {reply}"
    if action == "story_outing_cave":
        reply = (f"“I knew it was you.” {name}’s tail is still twice its usual size."
                 if style == "blunt" else "A moment later, a tiny puff of air tickles your ear.")
        return {"like": 2}, f"You blow softly across {name}’s whiskers, just like the cold draft at the cave mouth. {reply}"
    if action == "story_outing_border":
        reply = ("“You first. I want to see if you catch the scent underneath.”"
                 if style == "quiet" else "“Two cats. No, three. You walked over it while I was sniffing!”")
        return {"respect": 2}, f"You ask {name} who last crossed the camp entrance. Two noses dip to the trail. {reply}"
    if action == "story_outing_path":
        end = ("“And here’s where we got caught.”" if story["outcome"] == "caught" else
               "“And here’s where we crept back in.”")
        return {"comfort": 2}, f"You draw the trail in the dust. {name} adds two tiny pawprints beside yours. {end}"
    return {"trust": 2}, f"“I was so scared I kept counting your pawsteps.” {name} leans close. “I was counting yours.”"
