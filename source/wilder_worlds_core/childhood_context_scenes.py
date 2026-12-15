from .childhood_scenes import Scene, Choice


def returning_hunters(proof):
    from .litter_news import joined_names

    speaker = proof["names"][proof["speaker"]]
    companions = [
        proof["names"][identifier]
        for identifier in proof["catch"]["cats"]
        if identifier != proof["speaker"]
    ]
    company = (
        speaker + " explains that they went on that patrol alone."
        if not companions
        else speaker
        + " tells you that "
        + joined_names(companions)
        + " went on that patrol too."
    )
    return Scene(
        "returned_hunters",
        "Questions about a patrol",
        "care",
        speaker
        + " is back in camp after a recent patrol that brought prey into your Clan’s stores. "
        "There is time for a short conversation while you stay safely in camp.",
        (
            Choice(
                "Ask how hunters find their prey",
                "You ask "
                + speaker
                + " how hunters find prey. They explain how quiet paws and attention to the wind help an approach. "
                "You try listening carefully to the little sounds around camp. The hunting itself will wait until your apprenticeship.",
                "curiosity",
            ),
            Choice(
                "Ask who went on the patrol",
                "You ask "
                + speaker
                + " who went on the trip. "
                + company
                + " You listen, then thank "
                + speaker
                + " for helping bring food home. A patrol is becoming something you can ask about, rather than just a reason cats leave camp.",
                "connection",
            ),
        ),
    )


def shared_care(age, carer, others):
    names = " and ".join(others)
    if age < 4:
        return Scene(
            "shared_care_warmth",
            "Small voices beside the nests",
            "care",
            carer
            + " is looking after you and "
            + names
            + " this week. There are other small voices among the sounds around your bedding.",
            (
                Choice(
                    "Settle to the familiar voice",
                    "You grow quiet when "
                    + carer
                    + " answers your little mewl. "
                    + names
                    + " stir too; the familiar voice returns as the bedding is checked around you. You settle without needing to understand the words.",
                    "comfort",
                ),
                Choice(
                    "Answer the other little sounds",
                    "You answer the nearby mewling with a small sound of your own. "
                    + carer
                    + " checks that you and "
                    + names
                    + " are settled, then stays close while the little voices grow sleepy.",
                    "connection",
                ),
            ),
        )
    if age < 8:
        return Scene(
            "shared_care_company",
            "Someone else needs a turn",
            "care",
            carer
            + " has been looking after "
            + names
            + " as well as you. There is a quieter moment beside the nests while everyone settles.",
            (
                Choice(
                    "Make room beside the bedding",
                    "You shuffle over to make a little space for "
                    + names
                    + ". "
                    + carer
                    + " helps settle the loose bedding. You stay close enough for company without turning it into a tumbling game.",
                    "kindness",
                ),
                Choice(
                    "Let your carer know you want company too",
                    "You call softly to "
                    + carer
                    + " and wait for an answer. They check on you as well as "
                    + names
                    + ". Being one of several kits does not mean you have to stay silent when you need someone.",
                    "connection",
                ),
            ),
        )
    return Scene(
        "shared_care_turns",
        "Taking care of a small crowd",
        "care",
        carer
        + " is keeping an eye on you and "
        + names
        + ". You are beginning to notice how often there is another little interruption beside the nests.",
        (
            Choice(
                "Ask how they look after everyone",
                "You ask "
                + carer
                + " how they keep track of so many little needs. They tell you that asking for help matters, then check with you and "
                + names
                + " in turn. You listen without being asked to take an adult’s place.",
                "curiosity",
            ),
            Choice(
                "Offer the others a quiet bit of company",
                "You settle with "
                + names
                + " while "
                + carer
                + " stays nearby. There is room to talk a little, then rest. Keeping someone company does not have to mean starting another game.",
                "connection",
            ),
        ),
    )


def apprentice_plans(proof):
    teacher = proof["names"][proof["teacher"]]
    pupil = proof["names"][proof["learner"]]
    period = dict(dawn="dawn", daytime="the daytime", dusk="dusk", night="the night")[
        proof["assignment"]["period"]
    ]
    words = {
        "quiet": "“I like having time to practise without everyone watching,” "
        + pupil
        + " tells you. You listen, then wish them a good lesson without asking for a demonstration.",
        "eager": "“I want a turn at the exercise,” "
        + pupil
        + " tells you. “Hearing about it is different from trying it.” You wish them a good lesson, keeping your own paws firmly in camp.",
        "matter_of_fact": "“There is always something else to practise,” "
        + pupil
        + " tells you. “We will talk about how it went afterward.” You wish them well without asking them to hurry their lesson.",
    }[proof["voice"]]
    choices = [
        Choice(
            "Ask " + teacher + " what the lesson involves",
            teacher
            + " explains the plan with "
            + pupil
            + " listening: “This is planned for "
            + period
            + ". "
            + proof["explanation"]
            + "” "
            "You ask a little more about the exercise. They leave the actual practice for the apprentice; you remain in camp.",
            "curiosity",
        ),
        Choice(
            "Ask " + pupil + " what they look forward to",
            "You ask "
            + pupil
            + " what they look forward to about practising with "
            + teacher
            + ". "
            + words
            + " When they turn back to their preparations, you settle in your own corner of camp.",
            "connection",
        ),
    ]
    conversation = proof.get("conversation")
    if conversation:
        checking = conversation["purpose"] == "progress_check"
        question = (
            "Ask " + pupil + " how it feels to be assessed"
            if checking
            else "Ask " + pupil + " what happens if they make a mistake"
        )
        if conversation["openness"] == "guarded":
            reply = (
                pupil
                + " glances toward "
                + teacher
                + ". “We will see how it goes,” they say. You let the answer stand instead of pressing them."
            )
        else:
            feeling = {
                "quiet": "“I worry I will forget what to do when someone is watching,” "
                + pupil
                + " admits. You listen without making fun of the worry.",
                "eager": "“I want to show what I can do,” "
                + pupil
                + " says. “But wanting to do well makes the waiting harder.” You wish them luck.",
                "matter_of_fact": "“I want to know what I can manage on my own,” "
                + pupil
                + " tells you. “If something needs work, I would rather know.” You ask how they decide what to practise next.",
            }[proof["voice"]]
            reply = feeling
        guidance = (
            teacher
            + " explains that the check is a chance to find what needs more practice; it does not give anyone a warrior name."
            if checking
            else teacher
            + " explains that a mistake is a reason to slow down and try the movement again, not to stop learning."
        )
        choices.append(
            Choice(
                question,
                "You ask before the group leaves. "
                + reply
                + " "
                + guidance
                + " The actual exercise is still ahead of them. You stay in camp, thinking about what apprentice life might be like.",
                "connection",
            )
        )
    return Scene(
        "apprentice_preparations",
        "Questions about apprentice life",
        "care",
        teacher
        + " and "
        + pupil
        + " are still in camp. You have questions about what apprentice life is like, if they have time for a brief word.",
        tuple(choices),
    )


def litter(age, names):
    if age < 4:
        return Scene(
            "litter_warmth",
            "A sleeping heap",
            "litter",
            names
            + " are tucked into the bedding beside you. A small paw presses against your side; the warmth shifts as everyone tries to settle.",
            (
                Choice(
                    "Nuzzle into the familiar warmth",
                    "You press closer to "
                    + names
                    + ". The little heap shifts again, then settles into sleepy breathing. For now, being together is enough.",
                    "comfort",
                ),
                Choice(
                    "Answer the rustle with a tiny mewl",
                    "Your mewl draws little answering noises from "
                    + names
                    + ". You wriggle until there is room for your paws, then grow quiet together.",
                    "connection",
                ),
            ),
        )
    if age < 12:
        return Scene(
            "litter_game",
            "A game beside your nests",
            "litter",
            names
            + " have found a scrap of loose bedding beside your nests. It keeps catching under someone’s paws, which seems to make the game even better.",
            (
                Choice(
                    "Make room for everyone to have a turn",
                    "You push the scrap toward "
                    + names
                    + " and wait for it to come back. Soon the game has a rhythm: a pounce, a tumble, then room for another pair of paws.",
                    "kindness",
                ),
                Choice(
                    "Propose a race to catch the scrap",
                    "You and "
                    + names
                    + " agree on a starting point beside the nests. There is more scrambling than running, and the scrap ends up much closer than any of you expected.",
                    "play",
                ),
            ),
        )
    if age < 20:
        return Scene(
            "litter_routes",
            "A route of your own",
            "litter",
            names
            + " want to invent a little patrol inside camp. Before anyone starts, there is the difficult matter of who gets to choose the route.",
            (
                Choice(
                    "Let each of you choose one part",
                    "You and "
                    + names
                    + " each add a familiar spot to the route. You stop to argue over a pebble, then agree that everyone should get a turn reporting what they notice.",
                    "connection",
                ),
                Choice(
                    "Insist that everyone follow your route",
                    "You tell "
                    + names
                    + " that your route is the best one. The others follow for a little while, but the answers to your grand announcements grow shorter. It is less fun when nobody else gets a say.",
                    "friction",
                ),
            ),
        )
    return Scene(
        "litter_future",
        "Things you hope to learn",
        "litter",
        names
        + " sit beside you after a game. With apprenticeship getting closer, the talk turns to the things you each hope to learn.",
        (
            Choice(
                "Promise to find time together after lessons",
                "You tell "
                + names
                + " that lessons will come first, but you still want to find time together. You compare the things you hope to try, listening when someone wants something different.",
                "connection",
            ),
            Choice(
                "Admit that you want to follow your own interests",
                "You tell "
                + names
                + " that you want to find out what suits you, even if it takes you in a different direction. The answer leaves a thoughtful silence before the others begin talking about their own hopes.",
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
            + " is keeping you warm this week. The scent beside your nest is different from the one you last settled against, but a gentle muzzle is close when you stir.",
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
                    + " settles the bedding around you. There is time to learn this scent without being hurried out of your nest.",
                    "comfort",
                ),
            ),
        )
    return Scene(
        "changing_care",
        "Company beside your nest",
        "care",
        name
        + " has been looking after you this week. When you settle beside your nest, there is time for a quieter moment together.",
        (
            Choice(
                "Tell them what helps you settle",
                "You tell "
                + name
                + " how you like the bedding arranged. They listen, let you help with one loose piece, and wait while you find a comfortable spot.",
                "connection",
            ),
            Choice(
                "Ask them to stay while you rest",
                name
                + " stays nearby while you settle. You do not have to make a game or a conversation out of every visit.",
                "comfort",
            ),
        ),
    )


def news(name, fact):
    question = (
        "Would you like to hear about my family?"
        if fact.get("topic") == "starting_family"
        else "Would you like some Clan news?"
    )
    return Scene(
        "nursery_news",
        "A little more of the Clan",
        "news",
        name
        + " settles near your nest. “"
        + question
        + "” You can ask or leave the conversation for another time.",
        (
            Choice(
                "Ask what they know",
                "You ask "
                + name
                + " to tell you more. “"
                + fact["statement"]
                + "” They explain how they know: “"
                + fact["source_text"]
                + "” You listen, then thank them for answering.",
                "curiosity",
            ),
            Choice(
                "Say you would rather have quiet company",
                "You tell "
                + name
                + " that you would rather rest together for a while. The news can wait; your companion stays without pressing you to ask questions.",
                "comfort",
            ),
        ),
    )
