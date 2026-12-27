"""Conversations on the way to a personal date's single patrol decision."""

from dialogue.voices import disposition, temperament
from wilder_worlds_core.talk_replies import TALK_TOPICS

TIMES = {
    "date_sunrise": ("dawn",),
    "sunrise_cliff": ("dawn",),
    "hawk_nest": ("dawn",),
    "shunned_date_J1": ("dawn", "daytime"),
    "shunned_date_J2": ("dawn", "daytime"),
    "new_leaf_crush": ("dawn", "daytime"),
    "poly_date_J4": ("daytime",),
    "butterfly_date_J1": ("dusk",),
    "Life_alreadymates_date_H1": ("dusk",),
    "shunned_date_J4": ("dusk",),
    "ww_date_desert": ("dusk",),
    "date_evening_patrol": ("dusk",),
    "date_star": ("dusk", "night"),
    "forest_fireflies": ("dusk", "night"),
    "blue_supermoon": ("dusk", "night"),
    "moon_high_patrol": ("night",),
}


def fits_time(key, period, site):
    if period and key in TIMES and period not in TIMES[key]:
        return False
    if site.get("id") == "fourtrees":
        return not (key.startswith("ww_date_") or key in {
            "mountain_twoleg_kit", "date_sea", "date_storm", "date_flower",
            "sunrise_cliff", "edge_leafbrush", "beach_coquina", "fishing_encounter",
            "pond_encounter", "halloween_date_J1", "halloween_date_J2",
        })
    return True


LIGHT = {
    "dawn": "The first light catches on the tips of your whiskers.",
    "daytime": "A little breeze ruffles your fur in the sunshine.",
    "dusk": "The last strip of sunlight slips out from under your paws.",
    "night": "Even in the dark you know the sound of those pawsteps.",
}


def begin(patrol, player, tick):
    from wilder_worlds_core import bond_bars

    route = getattr(patrol, "_ww_territory_route", None) or {}
    if (route.get("category") != "date" or route.get("npc_dispatch")
            or getattr(patrol, "_ww_dream_date", None)
            or (route.get("residence") or {}).get("kind") == "realm"
            or len(patrol.patrol_cats) != 2 or player not in patrol.patrol_cats):
        return None
    cat = next(c for c in patrol.patrol_cats if c is not player)
    rank = str(cat.status.rank)
    place = route["site"]
    context = dict(place=place, tick=tick, date=True, healer=rank.startswith("medicine"),
                   apprentice=rank.endswith("apprentice"), official=rank in ("leader", "deputy"))
    period = getattr(patrol, "_ww_activity_period", None) or "daytime"
    return dict(context=context, period=period, phase="arrive", topics=[],
                starting_opinion=bond_bars.values(cat, player))


CLIMB = ("You spring onto the ledge where the deputies sit.",
         "One more leap and you’re on top of the Great Rock.",
         "“Let all the Clans speak!”")


def setting(place):
    if place["id"] == "fourtrees":
        return ("Beneath the four great oaks, the hollow looks enormous with just two cats in it.",
                "Call a Gathering for two", " ".join(CLIMB))
    if place.get("category") == "water":
        return ("Ripples break your reflections into tiny pieces.",
                "Try to catch a reflection", "Your paw splashes down on a twitching ear. The other one is still dry.")
    if place.get("category") in ("cave", "refuge"):
        return ("In the shelter of the hollow, even a purr sounds loud.",
                "Try to make an echo", "You let out a very small roar. A much bigger one comes back from behind you.")
    if place.get("category") == "border":
        return ("You find a patch of soft earth well back from the scent line.",
                "Leave a puzzling trail", "You walk backwards in a circle, then step neatly into the middle.")
    return ("A dry leaf skitters across the path. Two sets of whiskers twitch.",
            "Ambush the leaf", "You flatten yourself against the ground and creep towards your unsuspecting prey.")


def turn(saved, cat, player):
    """Return the current words and only the actions still open on this turn."""
    phase = saved["phase"]
    if phase == "arrive":
        where, play, _ = setting(saved["context"]["place"])
        name = cat.name
        words = ("“I wasn’t sure you’d still want to come,” you admit. “Neither was I,”"
                 if disposition(cat, player) in ("guarded", "hostile") else
                 "“I like having you to myself for a change,”" if cat.ID in player.mate else
                 "“I nearly turned around twice on the way here,”")
        return (f"{LIGHT[saved['period']]} {where}\n\n{words} {name} murmurs.",
                [(play, "play"), ("Find a quiet spot", "quiet"), ("Say what drew you here", "honest")])
    if phase == "reply":
        return saved["latest"], saved["replies"]
    if phase == "topics":
        return saved["latest"], [(label, key) for key, label in TALK_TOPICS.items()
                                 if key not in saved["topics"]] + [("Back", "back")]
    if phase == "question":
        q = saved["question"]
        return q["prompt"], [(q["label"], "answer"), ("Just listen", "listen")]
    options = [("One last moment", "finish")]
    if len(saved["topics"]) < 3:
        options.insert(0, ("Talk about...", "topics"))
    return saved["latest"], options


def approach(saved, cat, player, action):
    place = saved["context"]["place"]
    voice = temperament(cat)
    if action == "play":
        start = setting(place)[2]
        if place["id"] == "fourtrees":
            reply = {"quiet": "I have a request. May I sit up there with you?",
                     "blunt": "I claim half that rock for my Clan. Move over.",
                     "wry": "My Clan has one cat, and we’ve voted to take your seat.",
                     "plain": "My Clan would like to share your territory. Just that bit beside you."}[voice]
            return (f"{start}\n\n{cat.name} lifts a paw. “{reply}”",
                    [("Negotiate a treaty", "treaty"), ("Make room beside you", "share")])
        reply = {"quiet": "Can I try too?", "wry": "Do we tell the elders, or is this our secret?",
                 "blunt": "My turn. Watch closely.", "plain": "I bet I can do that."}[voice]
        return f"{start}\n\n{cat.name} grins. “{reply}”", [("Take turns", "again"), ("Swear them to secrecy", "secret")]
    if action == "quiet":
        reply = {"quiet": "I had all these things ready to say. Is it all right if I forget them?",
                 "wry": "Listen. That’s the sound of nobody asking us to do anything.",
                 "blunt": "I needed this. It’s been a long week.",
                 "plain": "Can we stay here like this for a bit?"}[voice]
        return (f"You pat the ground beside you. {cat.name} settles down with a sigh.\n\n“{reply}”",
                [("Listen to the wind together", "still"), ("Offer your shoulder", "lean")])
    reply = ("Do you really mean it? Even after everything?" if disposition(cat, player) in ("guarded", "hostile")
             else "Even when I steal all the moss?" if cat.ID in player.mate
             else "How long have you been wanting to tell me that?")
    return (f"“I like who I am when I’m with you,” you say.\n\n{cat.name} blinks. “{reply}”",
            [("Risk a little more honesty", "truth"), ("Admit you’re nervous", "nerves")])


def respond(saved, cat, player, action):
    reserved = disposition(cat, player) in ("guarded", "hostile")
    lines = {
        "treaty": f"You bound back down to negotiate. “On one condition. My Clan wants the sunny side next leaf-bare.” {cat.name} considers. “Agreed. We get the shade in greenleaf.”",
        "share": f"You scoot over. Two quick leaps and {cat.name} is beside you. “That was easy,” {cat.name} whispers. “Why do Gatherings take so long?”",
        "secret": f"“On your honor as a warrior.” {cat.name} nods solemnly. “Especially the part where you nearly fell over.”",
        "again": f"By the time you’ve each had three turns, {cat.name} is laughing too hard to take a fourth.",
        "still": f"You let the wind do the talking. Slowly, {cat.name}’s breathing falls into step with yours.",
        "lean": (f"“I’m fine here.” You settle back, leaving {cat.name} room to stretch."
                 if reserved else f"“You can lean on me.” {cat.name} rests a chin on your shoulder. The purr goes right down to your paws."),
        "truth": (f"“I meant it. I miss us.” {cat.name} looks down. “Give me a little time.”" if reserved else
                  f"“Even then. I saved you the soft bit.” {cat.name} starts to purr." if cat.ID in player.mate else
                  f"“Since the first time I caught myself looking for you in a crowd.” {cat.name} ducks out of sight behind a paw. “Oh.”"),
        "nerves": f"“I’m so nervous I can’t feel my paws.” {cat.name} peeks down at them. “They’re still there.” You laugh, and it gets easier to breathe.",
    }
    return lines[action]


def choose(saved, cat, player, action):
    from expansions.interwoven_fates.visit_topics import exchange

    if saved["phase"] in ("finish", "completed") or not any(
            key == action for _, key in turn(saved, cat, player)[1]):
        raise ValueError("That moment has passed.")
    phase = saved["phase"]
    if phase == "arrive":
        words, replies = approach(saved, cat, player, action)
        saved.update(phase="reply", latest=words, replies=replies)
    elif phase == "reply":
        saved.update(phase="together", latest=respond(saved, cat, player, action), moment=action)
    elif action in TALK_TOPICS:
        question = exchange(action, saved, cat, player)
        saved["topics"].append(action)
        saved.update(phase="question", question=question)
    elif phase == "question":
        question = saved.pop("question")
        if action == "answer":
            words = question["answer"]
            if question["label"].endswith(("?", ".")):
                words = f"“{question['label']}”\n\n{words}"
        else:
            words = f"You wait until {cat.name} has finished. “I’m glad you told me.”"
        saved.setdefault("topic_stat", "comfort" if action == "listen" else
                         "trust" if question["topic"] in ("family", "recent", "faith") else "like")
        saved.update(phase="together", latest=words)
    else:
        saved["phase"] = "together" if action == "back" else action


def conclude(patrol, player, result):
    """Record the shared moment inside the patrol's once-only outcome."""
    from expansions.interwoven_fates.courtship_controller import _opinions, _apply

    saved = patrol._ww_date_scene
    cat = next(c for c in patrol.patrol_cats if c is not player)
    moment = saved["moment"]
    memory, stat = {
        "treaty": ("agree to share the shade beneath the Great Rock", "like"),
        "share": ("hold a Gathering for two on the Great Rock", "comfort"),
        "secret": ("make a pact to keep a very silly secret", "trust"),
        "again": ("take turns making each other laugh", "like"),
        "still": ("sit quietly and listen to the wind", "comfort"),
        "lean": ("take a breather together", "comfort"),
        "truth": ("speak from the heart", "trust"),
        "nerves": ("laugh away a case of nerves", "like"),
    }[moment]
    if disposition(cat, player) not in ("hostile", "guarded") and saved["starting_opinion"] is not None:
        opinions = _opinions(player, cat)
        for key in (stat, saved.get("topic_stat")):
            if key:
                opinions[1][key] = min(100, opinions[1][key] + 1)
        _apply(player, cat, opinions, memory)
    line = f"You and {cat.name} {memory}."
    return (line + "<br><br>" + result[0], *result[1:])
