from dataclasses import dataclass


@dataclass(frozen=True)
class Choice:
    label: str
    result: str
    style: str


@dataclass(frozen=True)
class Scene:
    key: str
    title: str
    company: str
    opening: str
    choices: tuple[Choice, Choice]


SCENES = (
    Scene(
        "familiar_purr",
        "A familiar purr",
        "care",
        "A low purr trembles through the bedding as {name} settles nearby. You cannot make much sense of the world yet, but this warmth is familiar.",
        (
            Choice(
                "Nestle against the warm fur",
                "You wriggle closer. {name} makes room and rests a chin beside you; the purr continues until you settle.",
                "comfort",
            ),
            Choice(
                "Answer with a little squeak",
                "Your small squeak earns a soft answering trill. {name} stays close while you find a comfortable place to sleep.",
                "connection",
            ),
        ),
    ),
    Scene(
        "searching_paw",
        "A paw beyond the nest",
        "care",
        "Your paw slips over the edge of the bedding. Before you can lose the warmth behind you, {name} gently noses you back toward the nest.",
        (
            Choice(
                "Reach for the guiding muzzle",
                "You bump a tiny paw against {name} and feel a soft breath in reply. For a moment, exploring means discovering another familiar touch.",
                "curiosity",
            ),
            Choice(
                "Burrow into the bedding",
                "{name} tucks the loose bedding around you. You follow the warmth instead, drawing your paws beneath your body.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "nearby_voices",
        "Voices beside your bed",
        "care",
        "Voices drift past your bed, rising and falling. One belongs to {name}, who pauses nearby and speaks more softly.",
        (
            Choice(
                "Turn toward the familiar voice",
                "You lift your head toward the sound. {name} answers your searching movement with a quiet greeting, then waits while you settle.",
                "connection",
            ),
            Choice(
                "Listen without moving",
                "You remain tucked into the bedding. {name} keeps talking softly, giving you a familiar sound to follow as you grow drowsy.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "first_steps",
        "A few unsteady steps",
        "care",
        "The space immediately beside your bed suddenly seems enormous. {name} stays within reach while you test your paws on the ground.",
        (
            Choice(
                "Try a few steps toward the voice",
                "Your paws wobble, but {name} lets you find your balance before gently guiding you back. Those few steps feel like a very long journey.",
                "confidence",
            ),
            Choice(
                "Stay close and try again slowly",
                "You lean against {name}, lift one paw, and try again. There is no hurry; your companion waits for each careful little step.",
                "patience",
            ),
        ),
    ),
    Scene(
        "moss_ball",
        "The runaway moss ball",
        "play",
        "{name} nudges a little scrap of moss across the floor. It catches against your paws, ready for another push.",
        (
            Choice(
                "Pounce before it escapes",
                "Your pounce sends the moss tumbling. {name} bats it back, and soon you are following its unpredictable little hops together.",
                "play",
            ),
            Choice(
                "Roll it back for another turn",
                "You give the moss a careful push toward {name}. The game becomes a gentle back-and-forth, with both of you waiting for the next turn.",
                "kindness",
            ),
        ),
    ),
    Scene(
        "learning_names",
        "Putting a name to a face",
        "care",
        "You have heard {name} being called across camp. Now that familiar sound has a face, a scent, and someone looking back at you.",
        (
            Choice(
                "Try saying the name aloud",
                "You work your way through the name. {name} repeats it slowly and answers when you try again, making the unfamiliar syllables feel friendlier.",
                "connection",
            ),
            Choice(
                "Ask how your own name sounds",
                "{name} says your name clearly, then lets you repeat it. Hearing someone say it so warmly makes it feel especially yours.",
                "confidence",
            ),
        ),
    ),
    Scene(
        "little_sounds",
        "Sounds around your bed",
        "care",
        "The quiet space around your bed is full of little noises. {name} sits with you while you listen to soft paws and rustling bedding.",
        (
            Choice(
                "Ask about the different sounds",
                "{name} helps you separate the little noises. They become something to notice together rather than one large, confusing sound.",
                "curiosity",
            ),
            Choice(
                "Curl up beside the company",
                "You settle close to {name}. With another cat beside you, the familiar noises become a comfortable background to a quiet rest.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "taking_turns",
        "Whose turn is it?",
        "play",
        "A game with {name} has become very exciting. You both reach for the same little scrap of bedding at once.",
        (
            Choice(
                "Let the other paws have this turn",
                "You loosen your grip. {name} gets a turn, then pushes the scrap toward you again; waiting makes the next pounce feel like part of the game.",
                "kindness",
            ),
            Choice(
                "Suggest a friendly contest",
                "You crouch opposite {name} and propose a race to the scrap. This time you both know when the pounce is meant to begin.",
                "confidence",
            ),
        ),
    ),
    Scene(
        "returning_paws",
        "Paws at the entrance",
        "care",
        "The air around camp carries many different smells. {name} notices you sniffing from a safe spot nearby.",
        (
            Choice(
                "Ask about the different scents",
                "{name} helps you separate the smell of the ground from the bedding near your paws. You listen closely, trying to recognize each for yourself.",
                "curiosity",
            ),
            Choice(
                "Tell them which smell you like best",
                "You describe your favorite scent as best you can. {name} listens seriously, even when finding the right words takes you a little while.",
                "connection",
            ),
        ),
    ),
    Scene(
        "invented_story",
        "A story with a crooked ending",
        "elder",
        "{name} makes up a story about a very proud cat who cannot catch a feather. Just as the pounce begins, the storyteller pauses.",
        (
            Choice(
                "Invent a ridiculous ending",
                "You decide that the feather lands on the proud cat’s nose. {name} follows your ending with an exaggerated sneeze, and the story belongs to both of you.",
                "play",
            ),
            Choice(
                "Ask whether the cat learns to wait",
                "{name} lets the proud cat pause and watch the feather before trying again. You follow the story all the way to its smaller, quieter victory.",
                "patience",
            ),
        ),
    ),
    Scene(
        "loose_bedding",
        "A loose piece of bedding",
        "care",
        "A loose piece of bedding has caught against {name}’s paw beside your bed. It drags along every time your companion tries to move.",
        (
            Choice(
                "Offer a small helping paw",
                "You hold the loose piece still while {name} works free. It is a tiny job, but your companion makes a point of thanking you for doing it together.",
                "kindness",
            ),
            Choice(
                "Watch how the snag comes undone",
                "You ask {name} to go slowly so you can see what caught. The troublesome little loop finally makes sense, and you help pat it back down.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "pretend_patrol",
        "A patrol that stays in camp",
        "play",
        "{name} agrees to a pretend patrol between two familiar spots inside camp. The route is short enough to keep you well within sight.",
        (
            Choice(
                "Take the first turn leading",
                "You announce every tuft and pebble with great importance. {name} follows your route, and you remember to stop where the little patrol agreed to end.",
                "confidence",
            ),
            Choice(
                "Be the lookout for your companion",
                "You watch the familiar route while {name} leads. Spotting a rustling piece of bedding gives you something to report without needing to leave camp.",
                "connection",
            ),
        ),
    ),
    Scene(
        "missed_pounce",
        "The pounce that went sideways",
        "care",
        "A practice pounce ends with your paws in an untidy heap. {name} sees you scramble upright and waits to find out how you feel about it.",
        (
            Choice(
                "Admit that it was frustrating",
                "{name} listens instead of laughing. Once the embarrassment has eased, the mistake feels small enough to talk about.",
                "comfort",
            ),
            Choice(
                "Ask to try the approach slowly",
                "You and {name} work out where your paws tangled. The slower attempt is less dramatic, but this time you stay upright.",
                "patience",
            ),
        ),
    ),
    Scene(
        "bumped_paws",
        "A game gets a little rough",
        "play",
        "Your paws collide with {name}’s during a lively game. Neither of you is hurt, but the game comes to an awkward stop.",
        (
            Choice(
                "Check that your companion is all right",
                "You pause to ask. {name} answers, and you both agree how much space to leave before starting again.",
                "kindness",
            ),
            Choice(
                "Explain what you were trying to do",
                "You show {name} where you meant to land. Talking it through turns the muddled pounce into a game you both understand better.",
                "connection",
            ),
        ),
    ),
    Scene(
        "green_leaf",
        "A leaf worth looking at",
        "care",
        "A fallen leaf has come to rest near your bed. {name} finds you examining its edge with great concentration.",
        (
            Choice(
                "Ask why leaves have different shapes",
                "{name} looks with you, tracing the edge without pretending to know every answer. There will be more plants, and more questions, when you are older.",
                "curiosity",
            ),
            Choice(
                "Compare it with the shape of a paw",
                "You set your paw beside the leaf. {name} joins your comparison, and an ordinary fallen leaf becomes the start of a surprisingly long conversation.",
                "play",
            ),
        ),
    ),
    Scene(
        "future_games",
        "Plans for another game",
        "play",
        "{name} proposes a game together and wants to know what you would like to try.",
        (
            Choice(
                "Plan something you can share",
                "You work out a game with a turn for each of you. {name} repeats the plan back so you both have something to look forward to.",
                "connection",
            ),
            Choice(
                "Ask to practice the difficult part together",
                "You point out the part you have not mastered yet. {name} agrees to another gentle try, and asking for help feels easier than hiding the difficulty.",
                "patience",
            ),
        ),
    ),
    Scene(
        "hiding_spot",
        "A very small hiding place",
        "play",
        "You find a hiding place behind a familiar clump of bedding inside camp. {name} is nearby, making the spot part of a game rather than a trip away.",
        (
            Choice(
                "Give a little clue from your hiding place",
                "You let your tail tip move where {name} can see it. Being found becomes part of the fun, and you trade places for the next turn.",
                "play",
            ),
            Choice(
                "Invite your companion to inspect the spot",
                "You call {name} over and show off your discovery. Together you decide it is a good hiding place for a game, even if it is not much of a secret now.",
                "connection",
            ),
        ),
    ),
    Scene(
        "sudden_rustle",
        "A surprising little noise",
        "play",
        "A sudden rustle interrupts your time with {name}. For a heartbeat you both turn toward the sound, then discover a harmless loose leaf.",
        (
            Choice(
                "Laugh gently and start the game again",
                "You turn the surprise into a tiny joke rather than teasing your companion. {name} relaxes as the ordinary sounds of camp settle around you again.",
                "play",
            ),
            Choice(
                "Stay beside your companion for a moment",
                "You wait with {name} until the startled moment has passed. There is no need to make a great fuss of simply staying close.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "asking_help",
        "An awkward question",
        "care",
        "You have been wondering how older cats always seem to know what they are doing. {name} notices you watching and gives you time to ask.",
        (
            Choice(
                "Ask whether grown cats make mistakes too",
                "{name} answers that learning does not stop when a cat grows up. You are allowed to ask questions before you know how to do everything.",
                "comfort",
            ),
            Choice(
                "Ask how to tell when someone needs help",
                "You and {name} talk about looking, listening, and asking first. The answer gives you something useful to notice around the cats you already know.",
                "kindness",
            ),
        ),
    ),
    Scene(
        "small_responsibility",
        "Something small to put right",
        "care",
        "A little scrap has been pushed out of your bedding. {name} waits beside you while you decide whether to put it back or explain what happened.",
        (
            Choice(
                "Put the scrap back carefully",
                "You work it back into place while {name} steadies the edge. Seeing the small repair stay where you put it is satisfying.",
                "patience",
            ),
            Choice(
                "Own up to scattering it during a game",
                "{name} thanks you for saying so. You put the bedding right together, with no need to pretend the game was someone else’s idea.",
                "connection",
            ),
        ),
    ),
    Scene(
        "apprentice_questions",
        "Questions about training",
        "care",
        "The older apprentices look very busy. You ask {name} what it will be like when you are ready to learn beside them.",
        (
            Choice(
                "Ask what makes a good learner",
                "{name} talks about listening, trying again, and telling a mentor when something is unclear. You can begin practicing those habits long before a difficult lesson.",
                "patience",
            ),
            Choice(
                "Talk about what you hope to discover",
                "You tell {name} what you are most curious about beyond your present routine. Your companion listens without deciding your future for you.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "changing_den",
        "Will things feel different?",
        "play",
        "You ask {name} how camp might feel as you grow. Even familiar places can feel different when something new is getting closer.",
        (
            Choice(
                "Promise to make time for familiar company",
                "You tell {name} that growing up need not mean forgetting the cats you enjoy. Saying it aloud makes the next change seem less lonely.",
                "connection",
            ),
            Choice(
                "Admit that you are a little nervous",
                "{name} stays with you while you talk. Being excited about the future does not mean you have to be fearless about it.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "careful_practice",
        "A last little practice",
        "care",
        "With {name} watching, you try a quiet, pretend stalk inside camp. This is a chance to practice patience, not a hunt for real prey.",
        (
            Choice(
                "Slow down and watch where you place each paw",
                "{name} waits while you work your way across the little space. You remember the careful approach better than any hurried leap.",
                "patience",
            ),
            Choice(
                "Ask for one piece of advice before trying",
                "You listen to {name}, choose one suggestion, and try again. Sharing what you are learning feels better than pretending you already know it all.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "before_apprenticeship",
        "Keeping something of the nursery",
        "care",
        "Your apprenticeship is drawing closer. Beside {name}, you look around the familiar little world that has held so much of your life so far.",
        (
            Choice(
                "Thank your companion for the time together",
                "You tell {name} something you appreciate about the company. Growing up does not make a small kindness any smaller, and your companion is glad you said so.",
                "connection",
            ),
            Choice(
                "Share one hope for the weeks ahead",
                "You describe something you hope to learn. {name} lets the hope remain yours, while reminding you that you can seek out familiar company as you grow.",
                "confidence",
            ),
        ),
    ),
)


@dataclass(frozen=True)
class FollowUp:
    week: int
    earlier_week: int
    scenes: tuple[str, ...]
    styles: tuple[str, ...]
    scene: Scene


FOLLOW_UPS = (
    FollowUp(
        7,
        4,
        ("moss_ball",),
        ("play",),
        Scene(
            "moss_rematch",
            "A rematch with the moss ball",
            "play",
            "{name} pushes a scrap of moss between you. “You pounced on it before I could blink last time! Think you can do it again?”",
            (
                Choice(
                    "Wait for a tricky bounce this time",
                    "“Make it a difficult one,” you tell {name}. The moss skips sideways, and your friend waits while you work out where to put your paws. Neither of you can stop laughing when it rolls between you both.",
                    "patience",
                ),
                Choice(
                    "Challenge your friend to catch your throw",
                    "“Your turn to pounce!” You nudge the moss toward {name}, then race after it when it escapes both sets of paws. This rematch needs rather more running than either of you expected.",
                    "play",
                ),
            ),
        ),
    ),
    FollowUp(
        7,
        4,
        ("moss_ball",),
        ("kindness",),
        Scene(
            "moss_shared_turn",
            "A turn kept for you",
            "play",
            "“You waited for me last time,” {name} says, setting down a scrap of moss. “So you can go first today.” Your friend settles back to watch your pounce.",
            (
                Choice(
                    "Take one turn, then pass it back",
                    "You give the moss your best pounce, then push it back. “Now you!” {name} springs after it. Taking turns is becoming a rule neither of you has to argue about.",
                    "kindness",
                ),
                Choice(
                    "Keep the moss for another pounce",
                    "“Just one more!” You pull the moss back when {name} reaches for it. Your friend draws away. “You said I could have a turn.” The game loses some of its fun when neither of you wants to let go.",
                    "friction",
                ),
            ),
        ),
    ),
    FollowUp(
        11,
        7,
        ("taking_turns", "moss_rematch", "moss_shared_turn"),
        ("kindness", "confidence", "patience", "play", "friction"),
        Scene(
            "pretend_patrol_leaders",
            "Who gets to lead?",
            "play",
            "You and {name} plan a pretend patrol inside camp. After your earlier games, you both have plenty of ideas. “I want to be the leader this time,” {name} announces. You had been about to say the same thing.",
            (
                Choice(
                    "Let your friend lead the first circuit",
                    "“You lead to the bedding, then I lead back.” {name} considers that and agrees. You take turns inventing things to report, stopping at the little boundary you chose together.",
                    "connection",
                ),
                Choice(
                    "Insist on leading the whole patrol",
                    "“It was my idea, so I should lead.” {name} follows for a few paces, then sits down. “Then you can do your patrol without me.” You finish the small circuit alone, wishing it felt more like a victory.",
                    "friction",
                ),
            ),
        ),
    ),
    FollowUp(
        13,
        11,
        ("pretend_patrol_leaders",),
        ("friction",),
        Scene(
            "patrol_argument",
            "An unfinished argument",
            "play",
            "{name} looks toward the route of the pretend patrol you insisted on leading. “Would I get a turn this time?” The question makes it clear your friend has not forgotten how the last game ended.",
            (
                Choice(
                    "Apologize and let your friend choose a route",
                    "“I should have let you lead too.” You wait while {name} chooses a little route inside camp. Your friend takes time to answer, but eventually asks you to come along as the lookout.",
                    "kindness",
                ),
                Choice(
                    "Say a patrol only needs one leader",
                    "“You cannot both be leader,” you argue. “But it was meant to be a game,” {name} replies, and goes to sit elsewhere. Neither of you feels much like playing together today.",
                    "friction",
                ),
            ),
        ),
    ),
    FollowUp(
        15,
        13,
        ("patrol_argument",),
        ("kindness",),
        Scene(
            "a_game_for_both",
            "A game for both of you",
            "play",
            "{name} comes looking for you. “Shall we make up another game? One where we both choose what happens?” After talking through the pretend patrol argument, the invitation feels especially welcome.",
            (
                Choice(
                    "Work out the rules together first",
                    "You each suggest one rule, then try the game. When something does not work, you stop and change it together. {name} looks pleased when you ask what your friend wants to try next.",
                    "connection",
                ),
                Choice(
                    "Ask your friend to teach you a game instead",
                    "“Show me one you like.” You listen while {name} explains, then ask about the part you do not understand. Following someone else’s idea turns out to be fun when you both have room to play.",
                    "curiosity",
                ),
            ),
        ),
    ),
    FollowUp(
        17,
        16,
        ("hiding_spot",),
        ("play",),
        Scene(
            "a_better_hiding_clue",
            "A clue for the next game",
            "play",
            "“I saw your tail last time,” {name} says, glancing at the hiding place where you gave that little clue. “Was that on purpose?” Your friend sounds half suspicious and half amused.",
            (
                Choice(
                    "Admit it and invent a harder clue together",
                    "“Of course! You had to find me eventually.” You and {name} decide on a tiny rustle as the next clue. Finding the right balance between hiding and being found becomes a game of its own.",
                    "connection",
                ),
                Choice(
                    "Offer to be the seeker this time",
                    "“Your turn to hide. See if you can fool me.” You give {name} time to settle into a safe spot inside camp, then start looking. Even a familiar clump of bedding looks different from the other side of the game.",
                    "play",
                ),
            ),
        ),
    ),
    FollowUp(
        17,
        16,
        ("hiding_spot",),
        ("connection",),
        Scene(
            "our_little_hiding_place",
            "Not quite a secret",
            "play",
            "{name} peers around the spot you showed off during your last game. “It is not much of a secret now that I know where it is. Can it still be our hiding place?”",
            (
                Choice(
                    "Say that knowing it together makes it better",
                    "“You have to know where I am if we are going to trade places.” {name} laughs and squeezes beside the bedding to inspect it again. A shared secret seems much more useful for a game.",
                    "connection",
                ),
                Choice(
                    "Suggest finding a different spot inside camp",
                    "You and {name} look for another little place to hide while staying within camp. Your friend checks each suggestion with you; finding it together becomes more exciting than keeping the old place secret.",
                    "curiosity",
                ),
            ),
        ),
    ),
    FollowUp(
        21,
        15,
        ("future_games", "a_game_for_both"),
        ("connection",),
        Scene(
            "games_after_the_nursery",
            "A promise about later",
            "play",
            "“We planned that game together,” {name} says. “Will we still have time for things like that when we are apprentices?” The question makes the coming change feel much closer.",
            (
                Choice(
                    "Promise to look for time together after duties",
                    "“We will have to finish our lessons first. But I will look for you when I can.” {name} nods. You cannot promise every day will be the same, but you can make it clear that your friend still matters.",
                    "connection",
                ),
                Choice(
                    "Admit you may both want different things",
                    "“I want to try new things too,” you say. {name} is quiet, then admits to having plans of their own. The thought leaves a little distance between you, even as you agree that each of you should be allowed to grow.",
                    "independence",
                ),
            ),
        ),
    ),
    FollowUp(
        20,
        18,
        ("asking_help",),
        ("comfort",),
        Scene(
            "asking_about_mistakes",
            "Another question about mistakes",
            "care",
            "“Still wondering whether grown cats make mistakes?” {name} asks when you settle nearby. You remember asking that before. With apprenticeship getting closer, you have thought of a harder question.",
            (
                Choice(
                    "Ask what to do after letting someone down",
                    "“Tell them what happened, and listen,” {name} says. “You might not put everything right at once.” You ask a few more questions, glad you do not have to work out every difficult thing alone.",
                    "curiosity",
                ),
                Choice(
                    "Ask how to keep trying after a mistake",
                    "“Start with the part you understand,” {name} suggests. You talk about asking a mentor to show you again when something is unclear. The advice makes starting lessons feel a little less daunting.",
                    "patience",
                ),
            ),
        ),
    ),
)


def follow_up(week, memory):

    return next(
        (
            rule.scene
            for rule in FOLLOW_UPS
            if rule.week == week
            and memory["age"] == rule.earlier_week
            and memory["scene"] in rule.scenes
            and memory["style"] in rule.styles
        ),
        None,
    )


EFFECTS = {
    "comfort": {"comfort": 3, "trust": 1},
    "connection": {"like": 2, "trust": 2},
    "curiosity": {"trust": 1, "respect": 2},
    "confidence": {"respect": 2, "comfort": 1},
    "patience": {"trust": 2, "respect": 1},
    "play": {"like": 3, "comfort": 1},
    "kindness": {"like": 1, "comfort": 2, "trust": 1},
    "friction": {"like": -2, "trust": -1},
    "independence": {"respect": 2, "comfort": -1},
}


def quiet_scene(week, *, recovering=False):

    if week < 4:
        return Scene(
            "quiet_nest",
            "A quiet moment in your bed",
            "alone",
            "The sounds around your bed rise and fall. For now, there is only a small, familiar space to explore.",
            (
                Choice(
                    "Listen for a familiar sound",
                    "You turn toward the sounds around you, then settle against the bedding. You have a little more of the world to recognize next time.",
                    "curiosity",
                ),
                Choice(
                    "Tuck your paws in and rest",
                    "You draw your paws close and rest. There is no task you have to finish before you are allowed to be tired.",
                    "comfort",
                ),
            ),
        )
    return Scene(
        "resting_day" if recovering else "quiet_corner",
        "A resting day" if recovering else "A little time to yourself",
        "alone",
        "You can let the busy life around camp carry on while you spend a quiet moment in your bed.",
        (
            Choice(
                "Notice something small nearby",
                "You study the familiar space around you and find one small detail you had not noticed before. There will be more to explore when you are ready.",
                "curiosity",
            ),
            Choice(
                "Let yourself have a proper rest",
                "You settle into a comfortable position and let yourself rest. A quiet choice is still part of your week.",
                "comfort",
            ),
        ),
    )


def bedside_scene(week):
    if week < 4:
        return Scene(
            "bedside_purr",
            "A quiet voice near your bed",
            "care",
            "{name} stays near your bed, keeping the company quiet while you need to rest.",
            (
                Choice(
                    "Answer the quiet voice with a mewl",
                    "{name} answers softly and lets you settle again. You can have company without needing to struggle out of your bed.",
                    "connection",
                ),
                Choice(
                    "Rest with the familiar voice nearby",
                    "You settle into the bedding while {name} stays nearby. Rest does not have to mean being alone.",
                    "comfort",
                ),
            ),
        )
    return Scene(
        "bedside_company",
        "Rest and company",
        "care",
        "{name} pauses beside your bed. You can have a little company without getting up or joining a game.",
        (
            Choice(
                "Ask for a quiet visit",
                "{name} stays to listen while you talk about small, familiar things. There is no lesson or task to finish during the visit.",
                "connection",
            ),
            Choice(
                "Say that you would rather rest together",
                "You tell {name} that you are tired. Your companion keeps the visit quiet and lets you drift back toward rest.",
                "comfort",
            ),
        ),
    )
