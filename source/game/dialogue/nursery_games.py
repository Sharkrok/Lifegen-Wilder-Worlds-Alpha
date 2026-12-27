"""Nursery games told from the playing kit's point of view."""
from html import escape

from .voices import disposition, temperament


PEBBLE = {
    "unruly": "You mark out a circle for the pebble. {cat} promptly bats it over the edge. “Now we get to chase it!”",
    "shy": "{cat} watches from behind a tuft of moss. You roll the pebble over. A little paw pokes out and sends it back.",
    "impulsive": "“Ready?” The pebble bumps your paw before you can answer. “Oh,” says {cat}. “I was meant to wait.”",
    "bullying": "“Too slow!” {cat} plants both paws over the pebble. You turn away. A moment later it rolls past your nose. “Your turn.”",
    "attention-seeker": "“Did you see that?” {cat} looks around for an audience. You ask for another go at catching it, just to see that flick again.",
    "daydreamer": "The pebble lies still between you. “If we buried it,” {cat} wonders, “would we grow a whole rock?”",
    "charming": "“How did you do that?” {cat} asks. You show off your best paw flick. It takes you three tries, but {cat} cheers every time.",
    "fearless": "“As hard as you can!” {cat} crouches nose to the ground. You roll the pebble straight between those waiting paws.",
    "skittish": "The pebble clicks against a root. You and {cat} both jump. “I thought it had teeth!”",
    "quiet": "You and {cat} roll the pebble back and forth so quietly you can hear it rustling over each blade of grass.",
    "self-conscious": "“You won’t laugh if I miss?” {cat} asks. You miss on purpose first. Somehow that makes you both laugh.",
    "know-it-all": "“It rolls crooked because one side’s flat,” {cat} explains. You turn the pebble over and try again. This time it curves right around a leaf.",
    "sweet": "{cat} nudges the pebble toward your paws. “You can have my turn. I want to see you do that again.”",
    "polite": "“After you.” You push the pebble back to {cat}. “No, after you.” You’ve played half the game before either of you gets to go first.",
    "bossy": "“Your paws go here.” {cat} draws a line in the dust. You draw a line for {cat} too. “That close? That’s hardly fair!”",
    "noisy": "“I CAUGHT IT!” {cat} flattens both ears at a sleepy hiss from the nursery. “I caught it,” comes a much smaller voice.",
    "smug": "“I never miss,” {cat} informs you. The pebble rolls right under a tail. “I meant to do that.”",
    "secretive": "“Shut your eyes.” When you open them, {cat} is sitting very still. You can just see the pebble under one paw.",
    "grumpy": "“It’s got mud on it.” {cat} rubs the pebble clean and rolls it back. You steer it around the damp patch this time.",
    "manipulative": "“If you let me go twice, I’ll show you my best trick.” You wait. {cat} grins. “That was it.”",
    "leader-like": "{cat} makes a tunnel out of two paws. “You roll it through, then we’ll swap.” You’re already digging a second tunnel.",
    "passionate": "You almost stop when the pebble rolls away. “One more!” {cat} begs. “We’re so close to ten without a miss!”",
    "disciplined": "{cat} sets the pebble back on the same mark after every throw. By the fifth try you can catch it with one paw.",
    "patient": "You keep sending the pebble sideways. Each time, {cat} rolls it gently back. At last you send it straight between two roots.",
    "rebellious": "“Who says we have to use our paws?” {cat} noses the pebble forward and sneezes dust all over you.",
    "honest": "“I missed that one,” {cat} admits, fishing the pebble out of the moss. “I caught it on the bounce. Does that count?”",
}

# Alternate with shared play so a favourite trick doesn't become a catchphrase.
MORE = {
    "quiet": ("You make a little hollow between your paws. {cat} rolls the pebble straight into it and purrs.",
              "{cat} scratches a winding trail in the earth. You take turns nudging the pebble around the bends."),
    "blunt": ("“Bet you can’t get it past me.” You wait until {cat} blinks, then flick the pebble between two paws.",
              "{cat} draws a line with one claw. Your pebble stops just short. You take a deep breath and blow."),
    "wry": ("The pebble vanishes. You search the moss until {cat} starts giggling. You’ve been sitting on it.",
            "“Mouse!” {cat} squeaks each time you roll the pebble. It gets harder to catch when you’re both shaking with laughter."),
    "plain": ("You find a leaf to wrap around the pebble. {cat} sends it spinning back to you like a tiny green hedgehog.",
              "{cat} digs a shallow pit. It takes both of you to coax the pebble out once you’ve rolled it in."),
}

TWIG = {
    "quiet": ("You touch noses with {cat} before stepping onto the twig.", "“Stay near me.” You sit close as {cat} inches along the twig."),
    "blunt": ("{cat} gets to the fork first. “Race you down!”", "“No tails for balance!” {cat} lasts half a heartbeat before wobbling."),
    "wry": ("{cat} pretends the twig is a fallen tree. You can almost hear the river rushing below.", "“I can see our whole territory!” From beside {cat}, you can just see over the moss."),
    "plain": ("You test the twig with a paw. {cat} tries the other end.", "{cat} shows you where the bark is rough enough for your claws to catch."),
}
REST = {
    "quiet": "“Maybe when it’s quieter.” {cat} curls up with a paw over each ear.",
    "blunt": "“I just got comfortable!” {cat} bats a scrap of moss your way and settles down again.",
    "wry": "“I’m playing sleeping badger.” {cat} gives a tremendous snore.",
    "plain": "“Can we play another time?” {cat} yawns so widely you yawn too.",
}


PROPS = {"stone": "smooth_stone", "branch": "low_crooked_twig", "moss": "moss_ball", "leaf": "dry_leaf"}
MOVES = {"moss": ("pass", "feint"), "leaf": ("left", "right")}

MOSS = {
    "unruly": "{cat} sends it sailing over your head. “That counts if you catch it on your tail!”",
    "shy": "The moss rolls back with a tiny push. By the third pass {cat} is calling for a faster one.",
    "impulsive": "{cat} pounces before the ball stops rolling and ends up with a nose full of moss.",
    "bullying": "“You can fetch it.” You wait. {cat} waits too. At last a paw hooks the ball back between you.",
    "attention-seeker": "“Look! No paws!” {cat} tilts back and balances the ball on the tip of their nose.",
    "daydreamer": "{cat} peers into the moss. “Do you think a mouse would like living in here? Apart from all the rolling?”",
    "charming": "“You’re good at this.” {cat} leans in. “Want to be on my side next time we play against the others?”",
    "fearless": "{cat} dives headfirst into the moss and comes up grinning, green from nose to ears.",
    "skittish": "{cat} jumps as something wriggles out of the ball. You watch a very cross beetle march away.",
    "quiet": "{cat} taps the moss twice before each pass. Soon you’ve picked up the rhythm too.",
    "self-conscious": "“Did anyone see me miss?” {cat} whispers. You flick the ball back. “See what?”",
    "know-it-all": "“It’s the wind,” {cat} explains when the moss veers off. You can’t feel so much as a breeze.",
    "sweet": "{cat} splits the ball in two. “Now we can both have one to take back to our nests.”",
    "polite": "“May I have another turn?” {cat} asks, already crouching. You nudge the moss closer.",
    "bossy": "“From here to that root. No claws. And I go first.” You point out to {cat} that the game has already started.",
    "noisy": "“It’s getting away!” {cat} wails. The moss has rolled barely a whisker away.",
    "smug": "{cat} pins the ball with one paw. “I could do that with my eyes shut.” You invite a demonstration.",
    "secretive": "The moss is gone. {cat} looks innocent until a green tuft peeks out from under a tail.",
    "grumpy": "“It’s falling apart.” {cat} spends ages patting the moss back into shape for one more round.",
    "manipulative": "“You get to be leader,” {cat} offers. “Leaders fetch the moss when it rolls away.”",
    "leader-like": "{cat} draws two lines. “We’ll swap ends after every turn. That way we both get the slope.”",
    "passionate": "{cat} pleads for one last pass. That’s the fourth last pass so far.",
    "disciplined": "{cat} lines the ball up with a crack in the earth and practises getting it to stop on the mark.",
    "patient": "The moss breaks up between your paws. Without hurrying you, {cat} shows you how to tuck the ends in.",
    "rebellious": "“Why does it have to be a ball?” {cat} rolls the moss into a long, wriggling snake.",
    "honest": "“I used my claws,” {cat} admits. “I thought you’d be able to tell by the holes.”",
}

# The hiding place and clue stay fixed while a kit considers a guess.
def clue(kit, draw):
    side = MOVES["leaf"][draw % 2]
    opposite = MOVES["leaf"][1 - draw % 2]
    options = {
        "quiet": ("You can hear a faint crackle under the {side} paw.", "One tiny stem sticks out on the {side}."),
        "blunt": ("“You’ll never guess!” The {side} paw presses down a little harder.", "The {opposite} paw lifts to scratch an ear. Nothing underneath."),
        "wry": ("“It’s definitely on the {opposite},” comes a suspiciously quick whisper.", "Both paws look empty until a breeze stirs a curled edge on the {side}."),
        "plain": ("A scrap of leaf crumbles away from the {side} paw.", "The {opposite} paw slips. All you can see beneath it is bare earth."),
    }
    line = options[temperament(kit)][(draw // 2) % 2]
    return f"{kit.name} hides a leaf under one paw. " + line.format(side=side, opposite=opposite)


def new_game(kit, kind, move, past, draw):
    style = temperament(kit)
    name = str(kit.name)
    if kind == "leaf":
        side = MOVES["leaf"][draw % 2]
        found = move == side
        first = f"You tap the {move} paw. "
        if found:
            responses = {"quiet": "“Was it sticking out?” {cat} peers underneath to check.",
                         "blunt": "“Again!” {cat} scoops up the leaf. “This time I’m hiding the stem too.”",
                         "wry": "“How did you know?” {cat} gasps. “Can you smell leaves through paws?”",
                         "plain": "“You found it!” {cat} passes you the leaf. “Your turn to hide it.”"}
            first += "There it is! "
        else:
            first += f"Empty. The leaf was under the {side} one. "
            responses = {"quiet": "{cat} tries to hide a pleased little smile.",
                         "blunt": "“Tricked you!” {cat} lifts both paws to prove it.",
                         "wry": "{cat} looks under the empty paw too. “Where could it possibly have gone?”",
                         "plain": "“I nearly gave it away,” {cat} confesses, brushing crumbs of leaf off a paw."}
        if past and any(g.get("found") != found for g in past):
            first += ("Now you’ve caught on. " if found else "So much for your knack for finding it. ")
        return first + responses[style].format(cat=name), {"move": move, "found": found}
    trait = str(getattr(getattr(kit, "personality", None), "trait", ""))
    if move == "pass":
        start = "You roll the moss ball gently to {cat} and spread your paws to catch it on the way back. "
    else:
        start = "You look one way and bat the moss ball the other. "
        if any(g.get("move") == "feint" for g in past):
            start += "This time {cat} watches your paws instead of your eyes. "
    if move == "pass":
        reply = {
            "quiet": "You lose count of the passes. “Seventeen,” {cat} says softly. “Shall we try for twenty?”",
            "blunt": "“Harder!” {cat} calls. The next pass sends {cat} tumbling backward.",
            "wry": "The moss lands on your head. {cat} blinks. “I think it likes you.”",
            "plain": "“Can we get all the way to the den without missing?” {cat} asks. You get as far as the first root.",
        }
    else:
        reply = {
            "quiet": "{cat} catches it. A whisker twitches. Before you know it, the same trick works on you.",
            "blunt": "“Got it!” {cat} leaps up with the moss between both paws and lands in a heap.",
            "wry": "“I knew you’d do that,” {cat} says, chasing the ball into the brambles.",
            "plain": "{cat} stops the ball with an outstretched paw. “You’ll have to be quicker than that!”",
        }
    options = (MOSS.get(trait, "{cat} bats it back with a purr."), reply[style],
               "You and {cat} race to put the ball back together before a gust of wind carries the last scrap away.",
               "“Let’s make two.” {cat} splits the moss. You each send a ball skimming across the ground and watch them collide.")
    return (start + options[len(past) % len(options)]).format(cat=name), {"move": move}


def leaf_draw(game, one, two, stamp):
    from random import Random
    return Random(f"{game.clan.name}|{one.ID}|{two.ID}|{stamp}|leaf").randrange(4)


PEBBLE_AGAIN = {
    "quiet": ("{cat} puts a paw against yours to show you how softly you can roll the pebble.",
              "You nearly pass {cat} without noticing the pebble waiting between two outstretched paws."),
    "blunt": ("“Between those two roots.” {cat} points them out. “If it touches either one, we start over.”",
              "{cat} draws a tiny circle in the dust. “You were getting too good with the big one.”"),
    "wry": ("“It’s an egg,” {cat} whispers as you catch it. “What do you think will hatch?”",
            "You both dive for the pebble and bump noses. {cat} eyes it crossly. “That was its fault.”"),
    "plain": ("{cat} has smoothed the earth between you. The pebble rolls much faster this time.",
              "You press a leaf into the dust to mark the finish. {cat} gets the pebble to stop right on the stem."),
}


LESSON_GAMES = {
    "Climbing": ("branch",),
    "Ambush": ("leaf", "moss"),
    "Footwork": ("stone", "moss"),
    "Sparring": ("moss", "leaf"),
    "Brawling": ("moss",),
}


def _playmate(learner, other, now):
    """Remember a Clanmate without learning a departed cat's new name or fate."""
    unknown = ("your old playmate", "neutral")
    if other is None or getattr(other, "faded", False):
        return unknown
    status = getattr(other, "status", None)
    if getattr(other, "dead", False):
        from wilder_worlds_core import death_knowledge, remembrance

        # Death moves a Clanmate to a different group. Only use a name from
        # the learner's own Clan, as in the ordinary Clan death reports.
        if not status or death_knowledge.last_group(other) != str(learner.status.group_ID):
            return unknown
        close = remembrance.strength(learner, other) >= remembrance.CLOSE
        book = remembrance.book(learner)
        if book and not close:
            saved = book["losses"].get(death_knowledge.episode(other))
            close = remembrance.valid_loss(saved, now)
        return escape(str(other.name)), "missing" if close else "lost"
    if status and (status.is_outsider or status.group_ID != learner.status.group_ID):
        return unknown
    return escape(str(other.name)), disposition(learner, other)


def _game(learner, owner, archive, home, now, kinds, used):
    from wilder_worlds_core.knowledge_receipts import tick

    ident = str(learner.ID)
    candidates = []
    for uid, memory in archive["kit_memories"].items():
        kind = memory["game"]
        if (kind not in kinds or kind in used or ident not in memory["ages"]
                or memory.get("home") != home or memory["ages"][ident] > learner.moons):
            continue
        event = archive["receipts"]["events"][uid]
        when = tick(event["clock"])
        if when >= now or event["outcome"] != "completed":
            continue
        candidates.append((kinds.index(kind), -when, uid))
    if not candidates:
        return
    _, _, uid = min(candidates)
    game = archive["kit_memories"][uid]
    roles = archive["receipts"]["events"][uid]["roles"]
    led = roles["actor"] == ident
    other = owner.all_cats.get(roles["target" if led else "actor"])
    name, feeling = _playmate(learner, other, now)
    return uid, game, led, name, feeling


def hunting_lessons(learner, owner, archive, home, now):
    """Preview only. A demonstration or an unchosen encounter costs nothing."""
    used = (learner.history.beginning or {}).get("ww_nursery_hunts", {})
    if not isinstance(used, dict):
        return {}
    lessons = {}
    for label, kinds in (
        ("choose the pounce", ("moss", "stone")),
        ("move quietly", ("branch", "stone", "leaf")),
        ("follow the trail", ("leaf", "moss")),
    ):
        match = _game(learner, owner, archive, home, now, kinds, used)
        if not match:
            continue
        uid, game, led, name, feeling = match
        kind = game["game"]
        if kind == "branch":
            thought = (f"You remember the crack of the twig you climbed with {name}." if game.get("breaker")
                       else f"You remember balancing on that low twig with {name}.")
        elif kind == "stone":
            thought = f"You remember planting one paw to stop the pebble you rolled with {name}."
        elif kind == "leaf":
            if led:
                thought = (f"You remember spotting the leaf under {name}’s paw." if game["found"] else
                           f"You tapped the wrong paw when {name} hid that leaf. You were so sure, too.")
            else:
                thought = f"You remember trying to keep perfectly still while {name} guessed which paw hid the leaf."
        elif game["move"] == "feint":
            thought = (f"You remember trying to fool {name} with the moss ball." if led else
                       f"You remember how {name} looked one way and sent the moss ball the other.")
        else:
            thought = f"You remember crouching low to catch the moss ball when you played with {name}."
        move, good, bad = {
            "choose the pounce": ("Wait until it’s close", "You still know just when to spring.",
                                  "It was easier to judge the distance in the nursery."),
            "move quietly": ("Test each foothold", "All that practice keeping still paid off.",
                             "It’s harder to keep four paws quiet than one."),
            "follow the trail": ("Watch for a twitch", "This time you knew just where to look.",
                                 "You’ll watch for the first twitch next time."),
        }[label]
        if feeling in ("missing", "lost"):
            end = f"You wish you could tell {name} about this hunt."
        elif feeling in ("guarded", "hostile"):
            end = "You got along better in those days. At least you still remember the trick."
        else:
            end = f"You wonder if {name} still remembers that game."
        lessons[label] = dict(uid=uid, game=kind, thought=thought, move=move,
                              caught=f"{good} {end}", missed=f"{bad} {end}")
    return lessons


def recollection(record, learner, owner, archive, home, now):
    """Return a pupil's own memory of a completed game, once per game type."""
    used = learner.history.beginning.get("ww_nursery_lessons", {})
    if not isinstance(used, dict) or record.get("demonstration"):
        return ""
    match = _game(learner, owner, archive, home, now, LESSON_GAMES.get(record["focus"], ()), used)
    if not match:
        return ""
    uid, game, led, name, feeling = match
    kind = game["game"]
    if kind == "branch":
        if game.get("breaker"):
            words = f"You remember the crack of the twig and the startled look you and {name} exchanged in the moss. You test the branch before putting your weight on it."
        else:
            words = f"Once, a twig barely off the ground seemed awfully high to you and {name}. You find the same balance again, one paw at a time."
    elif kind == "stone":
        words = f"You remember rolling a pebble back and forth with {name}. You always had to plant one paw before reaching out with the other."
    elif kind == "leaf":
        if led:
            words = (f"You think of the leaf you found under {name}’s paw. " if game["found"] else
                     f"You remember tapping the wrong paw when {name} hid a leaf. ")
            words += "This time you look for the slightest shift of weight."
        else:
            words = f"You remember hiding a leaf from {name}. Even a twitch of your whiskers could give you away."
    elif game["move"] == "feint":
        words = (f"You remember trying to fool {name} with a moss ball. " if led else
                 f"You remember how {name} used to look one way and send the moss ball the other. ")
        words += "This time you watch the paws instead of the eyes."
    else:
        words = f"You crouch low, ready to spring either way, just as you did when {name} passed you the moss ball."
    success = record["exercise_success"]
    if feeling == "missing":
        if success:
            words += f" For a heartbeat you turn to see if {name} saw you do it. Then you remember. You wish you could have shown your friend."
        else:
            words += f" You wish you could have one more turn with {name}. You take a moment before you try again."
    elif feeling == "lost":
        words += (f" You never got to thank {name} for that lesson." if success else
                  f" It’s strange how clearly you can still hear {name} laughing in the nursery. You try again.")
    elif feeling in ("guarded", "hostile"):
        words += (" It’s been a while since you got along that well. You still remember the trick, though." if success else
                  " You’re glad you don’t have to hear what your old playmate would say about that attempt.")
    elif feeling in ("close", "devoted"):
        if success:
            words += (f" You save the story for the next time you and {name} can sit somewhere quiet."
                      if temperament(learner) == "quiet" else
                      f" You can hardly wait to tell {name} what the two of you were practising without knowing it.")
        else:
            words += f" Maybe you can persuade {name} to play another round when you get back."
    elif success:
        words += (" You catch yourself purring. Who knew you’d been practising all that time?"
                  if kind in ("leaf", "branch") else " This time you get it just right.")
    else:
        words += (" It was easier in the nursery. You set your paws for another try."
                  if kind in ("leaf", "branch") else " You’ll need a little more practice.")
    learner.history.beginning["ww_nursery_lessons"] = {**used, kind: uid}
    return words


def reunion(speaker, memory, *, player_led, tense, close, reconciled=False, warriors=False, hunt=None):
    """The other kit remembers their side of the same game."""
    game = memory["game"]
    if game == "leaf":
        if player_led:
            opening = ("You guessed right! Was it my whiskers? They twitch when I’m trying not to laugh."
                       if memory["found"] else "I had the leaf under my other paw. You looked so sure!")
        else:
            opening = ("I knew which paw you had it under. You kept glancing down at it."
                       if memory["found"] else "I picked the wrong paw. I was sure you’d moved that leaf!")
        lesson = "It helped me at training."
        answer = ("Next time, watch the ears. Mine twitch even when I’m keeping my paws still."
                  if player_led else "Then I taught you something! Does that make me your first mentor?")
        if warriors:
            lesson = "I still watch for little twitches."
            answer = ("Good. Next time we hunt together, see if you can spot a mouse before I do."
                      if player_led else "Well, I’ve learned a thing or two since then. Find a leaf. I want another go.")
    elif game == "branch":
        opening = ("I remember the crack! I was picking moss out of my ears for ages."
                   if memory.get("breaker") else "That little twig? It seemed as high as the trees over camp.")
        lesson = "I test each branch now."
        answer = "Well, if you ever find a tree with a nest of moss underneath, save it for me."
    elif game == "stone":
        opening = "I can still hear that pebble rattling over the roots."
        lesson = "It helped my balance."
        answer = "I used to lean so far trying to catch it that I’d fall right on my nose."
    else:
        if memory["move"] == "feint":
            opening = ("I remember watching your eyes and losing sight of the moss ball."
                       if player_led else "I looked one way and sent the moss ball the other. Remember?")
        else:
            opening = "I remember crouching so low my belly brushed the ground, waiting for the moss ball."
        lesson = "It taught me footwork."
        answer = "All that chasing about after a bit of moss, and it actually helped?"

    voice = temperament(speaker)
    if hunt:
        quarry = escape(hunt["quarry"])
        if hunt["caught"]:
            lesson = f"It helped me catch {quarry}."
            answer = {
                "quiet": "You thought of me out there? I’ll be smiling about that all day.",
                "blunt": "You owe me a bite of your next catch, then.",
                "wry": "Should I start taking apprentices? I can fit two in the nursery.",
                "plain": "And I thought we were just playing! We should have asked for apprentice names then.",
            }[voice]
        else:
            lesson = f"I tried it on {quarry} and missed."
            answer = {
                "quiet": "I’m glad you told me. Everyone else only talks about the ones they caught.",
                "blunt": "So you missed. I’d still pick you for my hunting patrol.",
                "wry": "Good of you to let it win a round. Very sporting.",
                "plain": "It’s harder when your playmate won’t come back for another turn.",
            }[voice]
    if tense:
        return (opening + " We got along better then, didn’t we?", {
            "tell": (lesson, "I’m glad you got something out of it. I did too.", "respect"),
            "miss": ("I miss talking like this.",
                     "So do I. I’d like to leave it there for now.", "comfort"),
        })
    miss_label = "I miss playing with you."
    if reconciled and close:
        miss_label = "I missed you when we fell out."
        miss = {
            "quiet": "Me too. When we were quarreling, I kept thinking of things I wanted to tell you.",
            "blunt": "Then budge over. We’ve wasted enough time glaring at each other.",
            "wry": "Me too. Do you know how hard it was to walk past you with my nose in the air?",
            "plain": "I missed you. I’m glad we can laugh about this together again.",
        }[voice]
    elif close:
        miss = {
            "quiet": "Sometimes I wish we could tuck ourselves behind the nests again. Just us.",
            "blunt": "Then sit over here. You’re taking up twice as much room as you used to.",
            "wry": "I could still bowl you over, you know. Well… if you held still long enough.",
            "plain": "I miss it too. I’m glad you still come looking for me.",
        }[voice]
    else:
        miss = {
            "quiet": "I didn’t think you’d remember. I’m glad you do.",
            "blunt": "You could always come and sit with me. You know where to find me.",
            "wry": "I thought you’d forgotten all about me. I was about to start dropping moss on your head.",
            "plain": "It was fun, wasn’t it? I can almost feel the moss under my paws.",
        }[voice]
    return opening, {
        "tell": (lesson, answer, "respect"),
        "miss": (miss_label, miss, "comfort"),
    }


def chance_to_play(kit, bond, chance):
    trait = str(getattr(getattr(kit, "personality", None), "trait", ""))
    if trait in {"shy", "secretive", "skittish", "self-conscious", "quiet"}:
        chance += .08 if min(bond.like, bond.trust) >= 20 else -.14
    elif trait in {"unruly", "impulsive", "fearless", "passionate", "attention-seeker", "noisy", "charming"}:
        chance += .1
    elif trait in {"grumpy", "bullying", "smug"}:
        chance -= .08
    if min(bond.like, bond.trust) < -10:
        chance -= .2
    return max(.1, min(.95, chance))


def describe(kit, kind, accepted, broken, past):
    style = temperament(kit)
    name = str(kit.name)
    if not accepted:
        return REST[style].format(cat=name)
    count = len(past)
    if kind == "stone":
        trait = str(getattr(getattr(kit, "personality", None), "trait", ""))
        options = (PEBBLE.get(trait, MORE[style][1]), *MORE[style], *PEBBLE_AGAIN[style],
                   "{cat} nudges the pebble up a slope. It comes rolling back twice as fast. You catch it just in time.")
        return options[count % len(options)].format(cat=name)
    intro = TWIG[style][count % 2].format(cat=name)
    if count % 3 == 1 and any(game["breaker"] for game in past):
        intro = f"Remembering the twig that snapped, you and {name} give this one a good shake first."
    if broken:
        end = ("The twig snaps as {cat} springs off. You both tumble safely into the moss.",
               "There’s a crack under {cat}’s paws. You land side by side, unhurt, with bits of bark in your fur.",
               "{cat} jumps. The twig gives way and you both land safely on the soft ground. “I think we won.”")
    else:
        end = ("The twig dips under your paws, then springs back up. You and {cat} take turns until it’s time to rest.",
               "You make it to the end. {cat} follows your pawprints and lands neatly beside you.")
    if count >= 2 and count % 2 == 0 and count % 3 != 1:
        intro = {
            "quiet": "“Will you go first?” {cat} asks, already making room for you.",
            "blunt": "“Bet I can balance on three paws.” {cat} tries it before you can answer.",
            "wry": "“Fox below!” {cat} squeaks. You scramble onto the twig to escape an imaginary set of jaws.",
            "plain": "You and {cat} take opposite ends to see whether you can make the twig bounce.",
        }[style].format(cat=name)
    if count >= 2:
        end += (("You hear a snap, then land safely on a bed of leaves. {cat} pokes a head out beside you.",)
                if broken else ("You and {cat} make it all the way across and touch noses at the end.",))
    return intro + " " + end[count % len(end)].format(cat=name)
