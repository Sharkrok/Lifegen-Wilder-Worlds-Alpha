"""A kit and a parent make room for a new apprentice in their routine."""
from dialogue.voices import disposition, temperament
from . import kit_care, social_news as news
from .hearing_jurisdiction import current_group
from .litter_apprentices import named_parents
from .services import history_beginning

KEY = "ww_time_after_ceremony"


def notice(pupil, people, owner, game):
    player = game.clan.your_cat
    parent = owner.all_cats.get(getattr(pupil, "mentor", None))
    if (not parent or not player or player.ID not in people
            or parent is pupil or player is pupil or news.history(player) is None):
        return
    if player is not parent and not (2 <= player.moons < 6 and parent.ID in people and hasattr(player, "adoptive_parents") and parent.ID in named_parents(player)):
        return
    old = news.history(player).get(KEY)
    if old is not None and (not isinstance(old, dict) or old.get("version") != 1):
        return
    history_beginning(player)[KEY] = dict(version=1, player=player.ID, parent=parent.ID, pupil=pupil.ID,
                                          group=current_group(parent, game.clan), tick=news.tick(game),
                                          world=str(game.clan.name), visits={})


def offer(speaker, player, owner, game):
    saved = (news.history(player) or {}).get(KEY)
    if (not isinstance(saved, dict) or saved.get("version") != 1 or saved.get("player") != player.ID
            or saved.get("world") != str(game.clan.name) or type(saved.get("tick")) is not int
            or not isinstance(saved.get("pupil"), str) or not isinstance(saved.get("visits"), dict)):
        return None
    parent, kit = (player, speaker) if player.ID == saved.get("parent") else (speaker, player)
    now = news.tick(game)
    if (parent.ID != saved.get("parent") or not 2 <= kit.moons < 6
            or not 0 <= now - saved["tick"] <= 4 or not hasattr(kit, "adoptive_parents") or parent.ID not in named_parents(kit)):
        return None
    pupil = owner.all_cats.get(saved["pupil"])
    group = current_group(player, game.clan)
    if (pupil is None or pupil.dead or getattr(pupil, "mentor", None) != parent.ID or group is None
            or group != saved.get("group") or current_group(pupil, game.clan) != group):
        return None
    prior = saved["visits"].get(kit.ID)
    if prior is not None and (not isinstance(prior, dict) or type(prior.get("tick")) is not int
                              or prior["tick"] >= now or prior.get("done")
                              or prior.get("reply") not in ("ask", "challenge", "leave")):
        return None
    bond = kit.relationships.get(parent.ID)
    trust = getattr(bond, "trust", 0)
    care = any(row["carer"] == parent.ID and row["tick"] <= now for row in kit_care.read(kit))
    feeling = ("wary" if trust < 0 or getattr(bond, "comfort", 0) < -10 else
               "secure" if care or trust >= 25 else "unsure")
    return dict(kind="family_time", parent=parent is player, tick=now, speaker=speaker.ID,
                player=player.ID, pupil=pupil.ID, feeling=feeling, prior=prior and prior["reply"],
                voice=temperament(speaker))


def lines(ticket):
    last = ticket["prior"]
    voice = ticket.get("voice", "plain")
    if ticket["parent"]:
        if last == "ask":
            opening = {
                "quiet": "[A leaf slides under your paw.] Can you watch me again? Just you, though.",
                "blunt": "I can do it now. Stand over there. You’re the mouse.",
                "wry": "Guess how many leaves I caught! Go on, guess!",
                "plain": "Look! I’ve been practising. Did you see how still I kept my tail?",
            }[voice]
            return opening, "Show me. I’ll watch from here.", "I have to go. Show me later."
        if last == "challenge":
            opening = ("[t_c starts towards you, then stops.] Are you still busy?" if voice == "quiet"
                       else "You said I had to wait. I waited.")
        elif ticket["feeling"] == "wary":
            opening = "[At the nursery entrance t_c catches sight of you and looks down at the moss.]"
        elif last == "leave":
            opening = "[This time t_c keeps playing when you come over. One ear turns your way.]"
        elif ticket["feeling"] == "secure":
            opening = {
                "quiet": "Could I watch you teach your apprentice? I’d stay out of the way.",
                "blunt": "I’m big enough to learn too. Watch me!",
                "wry": "I’ve got a warrior name already. Can I skip straight to the hunting bit?",
                "plain": "Will you show me something you’re going to teach your apprentice? Just one little thing?",
            }[voice]
        else:
            opening = "Now you’ve got an apprentice, when will I see you?"
        return opening, "Come on. Let’s see if we can stalk that leaf.", "My apprentice needs me. You’ll have to wait."
    if last == "ask":
        return ("[You’ve been practising the way t_c showed you. This time you creep up from behind.]",
                "Did you hear me coming?", "Am I as good as your apprentice yet?")
    if last == "challenge":
        return ("[You’ve been thinking about what t_c said when you asked about the new apprentice.]",
                "Could you teach me something too?", "Are you sure you don’t like your apprentice better?")
    elif ticket["feeling"] == "wary":
        opening = "[You’ve stopped waiting at the den entrance. Today t_c comes close enough for you to ask.]"
    elif last == "leave":
        opening = "[There’s t_c again. You take a breath before you call out.]"
    else:
        opening = "[You picture yourself padding out beside t_c in the new apprentice’s place.]"
    return opening, "Could you teach me something too?", "Do you like your apprentice better than me?"


def respond(player, speaker, ticket, reply):
    saved = history_beginning(player)[KEY]
    kit = speaker if ticket["parent"] else player
    last = ticket["prior"]
    saved["visits"][kit.ID] = dict(reply=reply, tick=ticket["tick"], done=bool(last))
    if reply == "leave":
        return "[You let the moment pass.]"
    voice = temperament(speaker)
    wary = ticket["feeling"] == "wary"
    if ticket["parent"]:
        if reply == "challenge":
            if last == "challenge":
                return "You said that last time. [t_c turns away before you can answer.]"
            if last == "ask":
                return "[The tip of t_c’s tail droops.] But I wanted you to see how good I got."
            if wary:
                return "[t_c nods without looking up. You can barely hear the reply.] I know."
            return {
                "quiet": "Oh. [By the time you turn to go, t_c has slipped back into the nursery.]",
                "blunt": "When I’m an apprentice, I’ll be too busy for you, too!",
                "wry": "Fine. I’ll teach myself. [t_c pounces on your shadow as you walk away.]",
                "plain": "Oh. I’ll find someone else to play with.",
            }[voice]
        if last == "ask":
            return "[You hold still. A tiny paw lands squarely on your tail.] Got you!"
        if last == "challenge" or wary:
            return "[You crouch and wait. At last t_c edges forward.] You’ll stay till I catch it?"
        return {
            "quiet": "[You show t_c how to hold a tail still. A whisper tickles your ear.] Like this?",
            "blunt": "[You barely finish showing t_c how to hold a tail low before the leaf disappears under two paws.] Again!",
            "wry": "[You show t_c how to keep a tail still. The tip twitches madly.] Did the leaf see me?",
            "plain": "[You lower your tail. Beside you, a much smaller one sinks to the ground.] Now what?",
        }[voice]

    # The kit’s fear of being replaced and the parent’s feelings can differ.
    distant = disposition(speaker, player) in ("guarded", "hostile")
    if last == "ask":
        if reply == "challenge":
            return ("You’ve a long way to go yet." if distant else
                    "Ask me again when you can keep from purring the whole way over here.")
        if distant:
            return "Your tail brushed the ground. Try again."
        return {
            "quiet": "Only at the very end. [t_c lowers their voice.] I’d have missed you if I hadn’t felt your whiskers.",
            "blunt": "Yes. See that dry leaf? Next time, step over it. Go on, have another try.",
            "wry": "Who said that? [t_c peers over your head.] Funny. I could’ve sworn I heard a kit.",
            "plain": "I nearly missed you that time! Try it again. I’ll keep my eyes open.",
        }[voice]
    if reply == "challenge":
        if distant:
            return "I never said that. [You wish t_c had just said no.]"
        if last == "challenge":
            return "Still worried about that? Come and sit with me. We’ve got time."
        if wary:
            return "No. [t_c settles a little way off.] I haven’t been here much, have I?"
        return {
            "quiet": "No, little one. [t_c lowers their head until your noses touch.] I missed you today.",
            "blunt": "Of course I don’t. You’re my kit. Who’s been putting that idea in your head?",
            "wry": "Does my apprentice get to use my tail for a pillow? [A familiar tuft of fur tickles your ear.]",
            "plain": "No. I love you just as much as I did before the ceremony.",
        }[voice]
    if distant or wary:
        return "Start with your tail. Hold it still. [You watch t_c crouch and try to copy the movement.]"
    return {
        "quiet": "Come closer. Watch the tip of my tail. [You both crouch until the grass brushes your chin.]",
        "blunt": "Tail down. Belly low. Good! Now see if you can reach that leaf without making a sound.",
        "wry": "First lesson. How to sneak up on a very dangerous leaf. Mind your tail, or it’ll spot you.",
        "plain": "Watch my tail. Keep yours just like that. [You try to hold it steady until a leaf skitters past.]",
    }[voice]
