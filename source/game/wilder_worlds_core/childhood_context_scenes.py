from .childhood_scenes import Scene, Choice


def returning_hunters(proof, hunter=None, kit=None, *, parent=False):
    from dialogue.voices import disposition, temperament, upbringing
    from .litter_news import joined_names

    speaker = proof["names"][proof["speaker"]]
    bond = disposition(hunter, kit)
    manner = temperament(hunter)
    origin = upbringing(hunter) if hunter is not None else "clan"
    if bond in ("hostile", "guarded"):
        opening = f"“Mind my paws.” {speaker} steps around you on the way to the fresh-kill pile."
        advice = "“Sit still. You’ll hear a lot more if you stop asking questions.”"
        game = f"“Can I have a turn?” you ask. “Another time.” {speaker} is already walking away."
        style = "friction"
    else:
        if parent:
            opening = (f"You smell {speaker} before you see the fresh-kill. "
                       "You race over and bury your nose in familiar fur.")
        elif bond in ("close", "devoted"):
            opening = f"{speaker} spots you peering out of the nursery. “There’s my hunting partner!”"
        else:
            opening = f"{speaker} smells of fresh prey. You trot over before anyone else can get a word in."
        if origin == "kittypet":
            advice = ("“I used to wait for the rattle of a bowl. Much easier. "
                      "Now I listen for little feet under the leaves.”")
        elif origin in ("loner", "rogue"):
            advice = ("“When I hunted alone, I’d sit by a hole and wait. "
                      "Mice forget you’re there if you wait long enough.”")
        elif manner == "quiet":
            advice = "“Lie down beside me. Hear that? Something’s moving under the leaves.”"
        elif manner == "blunt":
            advice = "“Ears first. If you wait till you see the mouse, it’s probably seen you.”"
        else:
            advice = ("“Try closing your eyes.” You hear a tiny scrape behind you. “Mouse!” you squeak. "
                      f"“Almost.” {speaker} lifts a claw off a dry leaf.")
        if manner == "blunt":
            game = (f"“Watch me!” You spring at the tip of {speaker}’s tail. “Too high. "
                    "Try again.” The second time you pin it. “Better.”")
        elif bond in ("close", "devoted") or parent or manner == "wry":
            game = (f"“My turn to hunt!” You pounce on {speaker}’s tail. “Oh, help!” "
                    "The tail wriggles under your paws. “Tell the Clan I fought bravely!”")
        else:
            game = (f"“Can I try?” {speaker} flicks a scrap of moss past your nose. "
                    "You catch it on the second bounce. “Quick paws!”")
        style = "play"
    companions = [
        proof["names"][identifier]
        for identifier in proof["catch"]["cats"]
        if identifier != proof["speaker"]
    ]
    company = (
        "“Just me.”" if not companions
        else "“" + joined_names(companions) + " came with me.”"
    )
    return Scene(
        "returned_hunters",
        "Back from the hunt",
        "care",
        opening,
        (
            Choice(
                "How do you find prey?",
                f"“How do you know where to look?” you ask {speaker}. {advice}",
                "curiosity",
            ),
            Choice(
                "Who went with you?",
                f"“Who went hunting with you?” you ask {speaker}. {company}",
                "connection",
            ),
            Choice("Ask for a turn at hunting", game, style),
        ),
    )


def patrol_trail(carer):
    return Scene(
        "patrol_trail",
        "One paw out of the nursery",
        "care",
        "You fit a paw into one of the hunting patrol’s tracks. If you follow them "
        "backwards, you might find the way out of camp. You’ve barely poked your nose "
        f"out of the nursery when {carer} calls your name.",
        (
            Choice(
                "Duck into the moss",
                "You dive into the bedding to hide your muddy paws. "
                f"“Funny,” {carer} murmurs. “I don’t remember that nest having a tail.” "
                "By the time you’ve picked out the muddy bits together, your paws are clean too.",
                "patience",
            ),
            Choice(
                "Call for help",
                f"“{carer}! I can’t get my paw out!” A loop of grass has caught around your ankle. "
                f"{carer} nips it loose and sits with you in the nest until you stop shaking.",
                "comfort",
            ),
            Choice(
                "Tell the truth",
                "“I wanted to see where the hunters went.” "
                f"“I did too, when I was your age,” {carer} admits. "
                "“See those prints? Try following mine instead.” "
                "The trail winds around three nests and ends right at your own.",
                "connection",
            ),
        ),
    )


def shared_care(age, carer, others):
    from .litter_news import joined_names

    names = joined_names(others)
    if age < 4:
        return Scene(
            "shared_care_warmth",
            "Small voices beside the nests",
            "care",
            f"{carer} curls around you and {names}. A sleepy squeak tickles your ear.",
            (
                Choice(
                    "Listen to the purring",
                    f"You tuck your chin against {carer}. The squeaks fade, but the rumbling goes on and on.",
                    "comfort",
                ),
                Choice(
                    "Squeak back",
                    f"You squeak. An answer comes from somewhere near your paws. {carer} noses you closer to {names}.",
                    "connection",
                ),
            ),
        )
    if age < 8:
        return Scene(
            "shared_care_company",
            "Someone else needs a turn",
            "care",
            f"{carer} is looking after you and {names}. Everyone seems to want the same warm spot.",
            (
                Choice(
                    "Scoot over",
                    f"You make room for {names}. A paw ends up on your nose, but it’s a very warm paw.",
                    "kindness",
                ),
                Choice(
                    "Call for attention",
                    f"“Me too!” you squeak. {carer} gives you a lick so big it flattens both ears.",
                    "connection",
                ),
            ),
        )
    return Scene(
        "shared_care_turns",
        "Taking care of a small crowd",
        "care",
        f"Every time {carer} settles down beside you and {names}, someone needs something.",
        (
            Choice(
                "Ask how they keep track",
                f"“I count the ears,” {carer} says. You flatten yours. “Oh dear. I seem to have lost a kit.”",
                "curiosity",
            ),
            Choice(
                "Keep the others company",
                f"You curl up with {names} and start a whispering game. By the third round, {carer} is snoring.",
                "connection",
            ),
        ),
    )


def apprentice_plans(proof):
    teacher = proof["names"][proof["teacher"]]
    pupil = proof["names"][proof["learner"]]
    when = {
        "dawn": "at dawn", "daytime": "during the day", "dusk": "at dusk", "night": "at night"
    }[proof["assignment"]["period"]]
    words = {
        "quiet": "Just getting out of camp for a bit. It’s easier to think without so many eyes on me.",
        "eager": "My turn! I’ve been going over it in my head all day.",
        "matter_of_fact": "Finding out if I can do it without a hint this time.",
    }[proof["voice"]]
    choices = [
        Choice(
            f"Ask {teacher} what they’ll teach",
            f"“We’re heading out {when},” {teacher} tells you. “{proof['explanation']}” "
            f"You try to look tall enough to go along. {pupil} bends down to whisper, “Nice try.”",
            "curiosity",
        ),
        Choice(
            f"Ask {pupil} about the best part",
            f"“{words}” {pupil} catches you watching their paws. “Go on, then. Show me your best crouch.” "
            "You flatten yourself against the ground. “Good. Now tuck that tail in.”",
            "connection",
        ),
    ]
    conversation = proof.get("conversation")
    if conversation:
        checking = conversation["purpose"] == "progress_check"
        question = (
            f"Ask {pupil} about nerves"
            if checking
            else f"Ask {pupil} what happens if they get it wrong"
        )
        if conversation["openness"] == "guarded":
            reply = f"{pupil} glances at {teacher}. “Ask me when I get back, mouse-brain.”"
        elif checking:
            words = {
                "quiet": "A bit. What if I tread on a twig before I’ve even seen anything?",
                "eager": "I wasn’t until you asked! Feel how fast my heart’s going.",
                "matter_of_fact": "Only about the wind. One change and they’ll smell me coming.",
            }[proof["voice"]]
            reply = f"{pupil} leans close. “{words}”"
        else:
            words = {
                "quiet": "I get embarrassed. Then I ask to try again while nobody’s looking.",
                "eager": "I have another go! Sometimes I’m halfway through it before I hear what I did wrong.",
                "matter_of_fact": f"I watch {teacher} do it again. Usually I’ve missed something small.",
            }[proof["voice"]]
            reply = f"“{words}” {pupil} says."
        guidance = (
            "It’s practice. Nobody’s getting their warrior name over a single mouse."
            if checking else "Want to know how many times I fell on my nose as an apprentice?"
        )
        choices.append(
            Choice(question, f"{reply} {teacher} flicks an ear. “{guidance}”", "connection")
        )
    return Scene(
        "apprentice_preparations",
        "Questions about apprentice life",
        "care",
        f"{teacher} and {pupil} are getting ready to leave. You trot over before they slip out of camp.",
        tuple(choices),
    )


def litter(age, names):
    if age < 4:
        return Scene(
            "litter_warmth",
            "A sleeping heap",
            "litter",
            f"You’re tucked in beside {names}. A tiny paw pushes against your belly.",
            (
                Choice("Nuzzle closer", "You nose your way into a warmer spot. The paw follows.", "comfort"),
                Choice("Mew", "A sleepy mew answers yours. You wriggle until your paws are free.", "connection"),
            ),
        )
    if age < 12:
        return Scene(
            "litter_game",
            "A game beside your nests",
            "litter",
            f"You and {names} find a scrap of moss. Every time you bat it, it sticks to someone’s paw.",
            (
                Choice("Take turns", f"You roll the moss toward {names}. It comes sailing back and lands on your head.", "kindness"),
                Choice("Race for it", "“Ready, set—” You tumble into a heap. Nobody said go. Nobody got the moss, either.", "play"),
            ),
        )
    if age < 20:
        return Scene(
            "litter_routes",
            "A route of your own",
            "litter",
            f"You and {names} are on patrol. Your territory stretches from the nursery to the middle of camp.",
            (
                Choice(
                    "Take turns leading",
                    "You lead the way out. By the time it’s your turn again, you’ve crossed three rivers and fought a pebble.",
                    "connection",
                ),
                Choice(
                    "Insist on leading the whole way",
                    "“Patrol, halt!” you call for the fifth time. Behind you, someone mutters, “I liked this better when I was a badger.”",
                    "friction",
                ),
            ),
        )
    return Scene(
        "litter_future",
        "Things you hope to learn",
        "litter",
        f"You flop down beside {names}. “What if our mentors take us out at different times? When will we play?”",
        (
            Choice(
                "Promise to meet after lessons",
                "“Last one back has to be the badger.” You’re still arguing about whether it counts if your mentor walks slowly.",
                "connection",
            ),
            Choice(
                "Admit you want to try things on your own",
                "“I want to find out what I’m good at first.” There’s a pause. “You’ll tell me all about it, though?”",
                "independence",
            ),
        ),
    )


def care_change(age, name):
    if age < 4:
        return Scene(
            "changing_care",
            "A different familiar scent",
            "care",
            name
            + " curls around you. You sniff twice. That’s a different smell. You tuck your nose under a warm foreleg and sniff again.",
            (
                Choice(
                    "Reach toward the new warmth",
                    "You reach a little paw toward "
                    + name
                    + ". A soft answering breath brushes your fur, and you gradually settle against the warmth.",
                    "connection",
                ),
                Choice(
                    "Stay tucked in while you get used to the scent",
                    "You keep your paws close while "
                    + name
                    + " tucks the moss around you. With each breath the scent grows a little more familiar.",
                    "comfort",
                ),
            ),
        )
    return Scene(
        "changing_care",
        "Company beside your nest",
        "care",
        name
        + " noses a loose tuft of moss into your nest. “How’s that?”",
        (
            Choice(
                "Tell them what helps you settle",
                f"“There’s a lump.” You dig it out and drop it on {name}’s paw. “Oh! That’s where my pinecone went!”",
                "connection",
            ),
            Choice(
                "Ask them to stay while you rest",
                name
                + " stays. Every time you open an eye to check, a whisker brushes your ear.",
                "comfort",
            ),
        ),
    )


def _rest(name, speaker, player):
    from dialogue.voices import disposition, temperament, upbringing

    mood = disposition(speaker, player)
    if disposition(player, speaker) in ("hostile", "guarded"):
        return Choice("Pretend to be asleep",
                      f"You shut your eyes and make a very small snoring noise. {name} pauses. You keep it up until the pawsteps fade.",
                      "independence")
    if mood in ("hostile", "guarded"):
        return Choice("Say you're sleepy", f"“Maybe later.” You turn over. {name} leaves you to it.", "patience")
    if mood in ("close", "devoted"):
        if upbringing(speaker) == "kittypet":
            line = "“My housefolk used to say I’d sleep through anything.” A purr tickles your ear as you doze off."
        elif temperament(speaker) == "wry":
            line = "“Only if you promise not to kick me this time.” You tuck all four paws under your belly. Just in case."
        else:
            line = "“Move over, then.” A warm chin settles between your ears."
        return Choice("Ask them to stay", f"“Can we just sleep?” you ask {name}. {line}", "comfort")
    return Choice("Yawn and curl up", f"“I’m lis...” Your jaws stretch wide. {name} gives a soft snort. “Later, then.”", "comfort")


def _invitation(name, speaker, player, hint):
    from dialogue.voices import disposition, temperament, upbringing

    mood = disposition(speaker, player)
    if mood in ("guarded", "hostile"):
        return f"{name} stops at the entrance. “You wanted to ask me something?”"
    if mood in ("close", "devoted"):
        if temperament(speaker) == "quiet":
            return f"{name} waits for the den to settle before leaning close. “Still awake? {hint}”"
        if upbringing(speaker) == "kittypet":
            return f"“I used to have a cushion just that shape.” {name} nudges your nest. “Any room for me? {hint}”"
        return f"{name} lies down with one ear in easy reach. You give it a nip. “Ouch! {hint}”"
    if temperament(speaker) == "blunt":
        return f"“Up you get, sleepyhead.” {name} flicks a whisker against your nose. “{hint}”"
    return f"You catch {name} peering into the nursery. “There you are. {hint}”"


def news(name, fact, *, player=None, speaker=None, owner=None):
    from dialogue.voices import disposition
    from . import social_news_ui

    rest = _rest(name, speaker, player)
    guarded = disposition(speaker, player) in ("hostile", "guarded")
    wary = disposition(player, speaker) in ("hostile", "guarded")
    if fact.get("kind") == "ceremony":
        from .ceremony_news import attended

        own = fact.get("firsthand")
        shared = own and player is not None and attended(player, fact)
        if shared:
            greeting = "You were there for my ceremony, weren’t you?"
            start = f"“I saw you up there,” you tell {name}."
        elif own:
            greeting = "Did you hear them calling my name?"
            start = f"“Was it your ceremony?” you ask {name}. “{fact['promotion']}”"
        else:
            greeting = "Did you hear who had a ceremony?"
            start = f"“Whose ceremony?” you ask {name}. “{fact['statement']}”"
        ask = "What did it feel like?" if own else "Who told you?"
        extra = (f"“Can I practice with you?” {name} holds out a paw. “Stand there. When I call your name, walk toward me.” "
                 "You make it two steps before you start to purr.")
        if guarded or wary:
            extra = "You wait until you’re alone before trying out the slow, solemn walk to your own ceremony."
        return Scene(
            "nursery_news", "A ceremony in camp", "news",
            f'{name} pauses beside your nest. “{greeting}”',
            (Choice("Ask about the ceremony", f"{start} “{ask}” {name} flicks an ear. “{fact['source_text']}”", "curiosity"),
             rest,
             Choice("Practice a ceremony", f"{start} {extra}", "confidence")),
        )

    topic = fact.get("topic")
    if fact.get("kind") == "patrol" and fact.get("account"):
        from .patrol_accounts import rescue, for_kit
        words, follow, answer = for_kit(fact, speaker, player, owner)
        if rescue(fact["account"]):
            title, hint, ask, label = "A new denmate", "Have you met the new kit?", "Who’s the new kit?", "Ask about the new kit"
        else:
            title, hint, ask, label = "Beyond the camp entrance", "Have you heard about the patrol?", "What did they do?", "Ask about the patrol"
    else:
        block = social_news_ui.conversation(fact, speaker=speaker, player=player, owner=owner)
        words = " ".join(block["intro"])
        follow = block["intro_choices"]["source"]["text"]
        answer = " ".join(block["source"])
        title, hint, ask, label = {
            "arrival": ("A new nest", "Want to hear about a kit who came to live here?", "How did it happen?", "Ask about the nursery"),
            "nursery_birth": ("Tiny paws", "Want to hear about the day the kits came?", "Who are they?", "Ask about the kits"),
            "starting_family": ("Before you knew me", "Want to hear about my family?", "What were they like?", "Ask about family"),
            "assessment": ("An apprentice’s turn", "Have you heard about the assessment?", "How did it go?", "Ask how it went"),
            "assessment_catch": ("The hunt", "Want to hear about a catch?", "What did they catch?", "Ask about the hunt"),
            "congratulations": ("After the ceremony", "Guess who went to say congratulations.", "Who?", "Find out who"),
            "family_reunion": ("Back in camp", "Did you hear who came home?", "Who came back?", "Ask who came home"),
            "border_report": ("At the border", "Have you heard the warning?", "What’s wrong?", "Ask about the warning"),
        }.get(topic, ("News from camp", "Have you heard what everyone’s talking about?", "What happened?", "Listen to the news"))
        if fact.get("announcement"):
            title, hint, ask, label = "Under the full moon", "Want to hear about the Gathering?", "What did they say?", "Ask about the Gathering"
        if player is not None and player.ID in fact.get("origin", {}).get("members", ()) and topic in ("arrival", "nursery_birth"):
            title, hint, ask, label = "When you were tiny", "Do you remember your first day here?", "What was I like?", "Ask about yourself"
    if topic == "death" or fact.get("source_text", "").startswith("The death was reported"):
        title, ask, label = "A quiet voice", "What’s wrong?", "Ask what's wrong"
        opening = f"{name} crouches beside you. “I’ve got something sad to tell you. Do you want to hear it now?”"
    else:
        opening = _invitation(name, speaker, player, hint)
    first = f"“{ask}” You look up at {name}. “{words}”"
    if wary:
        first = f"“{ask}” You keep one eye on the entrance as {name} answers. “{words}”"
    return Scene(
        "nursery_news", title, "news", opening,
        (Choice(label, first, "curiosity"), rest,
         Choice("Listen and ask a question", f"{first}\n\n“{follow}”\n“{answer}”",
                "patience" if wary else "connection")),
    )
