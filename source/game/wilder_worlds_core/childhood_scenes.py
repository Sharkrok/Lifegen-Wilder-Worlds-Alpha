from dataclasses import dataclass, replace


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
    choices: tuple[Choice, ...]


SCENES = (
    Scene(
        "familiar_purr",
        "A familiar purr",
        "care",
        "Your nest dips as {name} curls around you. A purr hums right through your belly.",
        (
            Choice(
                "Snuggle in",
                "You squirm under {name}’s chin. The purr gets louder, then fades as you fall asleep.",
                "comfort",
            ),
            Choice(
                "Squeak back",
                "You squeak. {name} trills back. You try it again, just to see if it works. It does.",
                "connection",
            ),
        ),
    ),
    Scene(
        "searching_paw",
        "A paw over the edge",
        "care",
        "One paw slips over the rim of the nest. Something cold and damp nudges it back. It’s {name}’s nose.",
        (
            Choice(
                "Reach for that nose",
                "You pat {name} on the nose and get a sneeze in return. Your whole face feels damp now.",
                "curiosity",
            ),
            Choice(
                "Burrow into the nest",
                "You wriggle down until only the tips of your ears stick out. {name} tucks a stray paw back in.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "nearby_voices",
        "A voice you know",
        "care",
        "A jumble of voices wakes you. You pick out {name}’s voice just above your head.",
        (
            Choice(
                "Lift your head",
                "“Oh, did I wake you?” {name} whispers. You yawn so wide your head tips back.",
                "connection",
            ),
            Choice(
                "Keep listening",
                "You lie still. Every few breaths, {name}’s voice drops to a soft rumble you can feel through the nest.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "first_steps",
        "Wobbly paws",
        "care",
        "“Over here.” {name} is only a tail-length away. It looks like a long way on such wobbly legs.",
        (
            Choice(
                "Walk toward the voice",
                "One step, two, three. Your legs give out just as you reach {name}’s paws. “Made it!”",
                "confidence",
            ),
            Choice(
                "Lean on them first",
                "You lean against {name}’s leg until your paws stop wobbling. This time you can lift one without falling over.",
                "patience",
            ),
        ),
    ),
    Scene(
        "moss_ball",
        "The runaway moss ball",
        "play",
        "A ball of moss bumps your nose. Across the nest, {name} is already crouching for the next pounce.",
        (
            Choice(
                "Pounce on it",
                "You land squarely on the moss. It shoots out from under your belly and {name} has to duck.",
                "play",
            ),
            Choice(
                "Roll it back",
                "You roll the moss to {name}. It comes back a little faster each time, until you’re both batting it as hard as you can.",
                "kindness",
            ),
        ),
    ),
    Scene(
        "learning_names",
        "Names",
        "care",
        "Someone calls for {name} outside. Two ears prick up right beside you.",
        (
            Choice(
                "Try saying the name",
                "You try to say it too. {name} turns around. “Yes?” You say it again, just to watch those ears turn.",
                "connection",
            ),
            Choice(
                "Ask them to say yours",
                "{name} whispers your name. You twitch one ear. “Oh, so you CAN hear me!” You twitch the other one.",
                "confidence",
            ),
        ),
    ),
    Scene(
        "little_sounds",
        "What was that?",
        "care",
        "Scritch. Scritch. Something’s moving outside the nursery. {name}’s ears flick toward the noise.",
        (
            Choice(
                "Ask what’s out there",
                "“Claws on bark,” {name} murmurs. “Listen for the little thump at the end.” You hear it. Someone’s jumped down!",
                "curiosity",
            ),
            Choice(
                "Curl up together",
                "You tuck your nose against {name}’s side. You can barely hear the scratching over that purr.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "taking_turns",
        "Whose turn?",
        "play",
        "You and {name} catch the same scrap of moss. Neither of you lifts a paw.",
        (
            Choice(
                "Let them have it",
                "You lift your paw first. {name} flicks the moss straight up in the air. “Quick, catch!”",
                "kindness",
            ),
            Choice(
                "See who can catch it first",
                "“Paws off on three!” you say. {name} barely gets to two before you both pounce.",
                "confidence",
            ),
        ),
    ),
    Scene(
        "returning_paws",
        "A noseful of scents",
        "care",
        "You poke your nose through the nursery entrance. “What can you smell?” {name} asks.",
        (
            Choice(
                "Ask about the sharp smell",
                "“Something sharp,” you say. “What is it?” {name} holds out a paw. “Crushed leaves. See the green between my toes?”",
                "curiosity",
            ),
            Choice(
                "Tell them which scent you like best",
                "“I like the smell of fresh moss,” you tell {name}. “Especially when someone else brings it,” comes the reply.",
                "connection",
            ),
        ),
    ),
    Scene(
        "invented_story",
        "The mighty hunter",
        "elder",
        "“The greatest hunter in the Clan crept up on a single feather,” {name} whispers. “One mighty leap and…”",
        (
            Choice(
                "Make up the ending",
                "“It went right up the hunter’s nose!” you squeal. {name} gives such a tremendous pretend sneeze that you topple over.",
                "play",
            ),
            Choice(
                "Ask if the hunter caught it",
                "“Did the hunter catch it?” you ask. “No,” {name} sighs. “If only that mouse-brain had waited for it to land.”",
                "patience",
            ),
        ),
    ),
    Scene(
        "loose_bedding",
        "A stowaway",
        "care",
        "A long strand of moss trails behind {name}. Every time a paw lifts, the moss hops after it.",
        (
            Choice(
                "Help pull it free",
                "You pin the moss to the ground while {name} takes one more step. “My brave rescuer,” {name} says with a deep bow.",
                "kindness",
            ),
            Choice(
                "Look for the snag",
                "You spot a loop around one claw. “There!” {name} draws the claw in and the moss drops right off.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "pretend_patrol",
        "On patrol",
        "play",
        "“The nest is camp and that pebble’s the border,” {name} declares. “Who’s leading?”",
        (
            Choice(
                "Lead the patrol",
                "You march up to the pebble. “Mouse tracks!” {name} sniffs your pawprints and nods gravely. “Big mouse.”",
                "confidence",
            ),
            Choice(
                "Keep watch",
                "You stand guard while {name} checks the border. A tail brushes your ear. “Intruder!” It’s your own tail.",
                "connection",
            ),
        ),
    ),
    Scene(
        "missed_pounce",
        "A missed pounce",
        "care",
        "You land in a heap beside the moss ball. {name} nudges it back, but you’re still untangling your paws.",
        (
            Choice(
                "Admit you’re frustrated",
                "“I keep missing!” you hiss. {name} lies down beside you. “Want me to hold it still for a bit?”",
                "comfort",
            ),
            Choice(
                "Try again, slowly",
                "You tuck your paws under you the way {name} shows you. This time you land with the moss between them.",
                "patience",
            ),
        ),
    ),
    Scene(
        "bumped_paws",
        "A bump",
        "play",
        "Your paw knocks against {name}’s with a thud. Both of you freeze.",
        (
            Choice(
                "Ask if that hurt",
                "“You all right?” you ask. {name} flexes each toe. “I think so. How’s yours?”",
                "kindness",
            ),
            Choice(
                "Explain what happened",
                "“I thought you were going the other way!” you blurt out. “So did I,” says {name}. You both scoot apart to try again.",
                "connection",
            ),
        ),
    ),
    Scene(
        "green_leaf",
        "A leaf in the nest",
        "care",
        "A leaf with five pointed tips has landed in your nest. {name} watches you turn it over.",
        (
            Choice(
                "Ask why leaves look different",
                "“Each tree has its own kind,” {name} tells you. “See those little lines? Follow one all the way to the tip.”",
                "curiosity",
            ),
            Choice(
                "Compare it to a paw",
                "You lay a paw over the leaf. “Nearly a match,” {name} says. You stick out your claws to get the points right.",
                "play",
            ),
        ),
    ),
    Scene(
        "future_games",
        "A new game",
        "play",
        "{name} drops a pebble at your paws. “Your game this time. What are we playing?”",
        (
            Choice(
                "Make up a game together",
                "You draw a circle in the dust. {name} adds another, farther away. By the time you’ve flicked the pebble into both, you’ve thought up three more rules.",
                "connection",
            ),
            Choice(
                "Practice the tricky part together",
                "You show {name} how the pebble keeps rolling off your paw. You take turns trying until you can both flick it in a straight line.",
                "patience",
            ),
        ),
    ),
    Scene(
        "hiding_spot",
        "A hiding place",
        "play",
        "You squeeze behind a pile of moss. “Now where could you be?” {name} wonders aloud, looking right past you.",
        (
            Choice(
                "Give a little hint",
                "You poke the tip of your tail out. {name} pounces on it. “Found you!” You pull it back, laughing.",
                "play",
            ),
            Choice(
                "Show them your hiding place",
                "“Psst! Over here!” You scoot over to let {name} in. There’s room for two if you both hold your breath.",
                "connection",
            ),
        ),
    ),
    Scene(
        "sudden_rustle",
        "A sudden rustle",
        "play",
        "Something rustles right behind you. You and {name} whirl around together. A leaf tumbles to a stop at your paws.",
        (
            Choice(
                "Pounce on the leaf",
                "“I’ve got it!” you cry. {name} bats the leaf out from under you and the chase is on.",
                "play",
            ),
            Choice(
                "Stay close for a bit",
                "You press against {name} until your fur lies flat again. “That was a very big leaf,” {name} whispers.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "asking_help",
        "Grown cats",
        "care",
        "You watch {name} fix the edge of a nest with two quick sweeps of a paw. Grown cats make everything look so easy.",
        (
            Choice(
                "Ask if grown cats make mistakes",
                "“Me? Never!” {name} says. The edge of the nest promptly falls in. “Well. Almost never.”",
                "comfort",
            ),
            Choice(
                "Ask how to tell when someone needs help",
                "“Sometimes you have to ask,” {name} says, wrestling with a loose tuft. You offer a paw. “Yes, please!”",
                "kindness",
            ),
        ),
    ),
    Scene(
        "small_responsibility",
        "The mess",
        "care",
        "There’s a trail of moss leading from your nest to {name}’s paws. “Any idea how it got all the way over here?”",
        (
            Choice(
                "Put the moss back",
                "You gather up the moss, tuft by tuft. {name} points out the last piece. It’s stuck to your chest.",
                "patience",
            ),
            Choice(
                "Own up to the game",
                "“I was chasing a mouse,” you admit. One of {name}’s ears twitches. “A moss mouse,” you add. “A very fast one.”",
                "connection",
            ),
        ),
    ),
    Scene(
        "apprentice_questions",
        "First lessons",
        "care",
        "An apprentice trots past the nursery, barely keeping up with a mentor. “That’ll be you soon,” {name} says.",
        (
            Choice(
                "Ask how to be a good apprentice",
                "“Watch where your mentor puts each paw,” {name} says. “And if you miss something, ask to see it again.”",
                "patience",
            ),
            Choice(
                "Tell them what you want to find out",
                "“I want to see where all the trails go.” You trace a path in the dust. {name} adds a fork. “Which way first?”",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "changing_den",
        "Leaving the nursery",
        "play",
        "You try to picture waking up in the apprentices’ den. “I wonder who’ll sleep in my nest,” you tell {name}.",
        (
            Choice(
                "Promise to keep visiting",
                "“I’ll still come looking for you,” you promise. {name} nudges your shoulder. “I’ll hold you to that.”",
                "connection",
            ),
            Choice(
                "Admit you’re nervous",
                "“What if I can’t sleep there?” you whisper. {name} leans closer. “Take a little of your old moss with you.”",
                "comfort",
            ),
        ),
    ),
    Scene(
        "careful_practice",
        "Quiet paws",
        "care",
        "“See if you can sneak up on me.” {name} turns away. A dry leaf crackles under your very first step.",
        (
            Choice(
                "Watch where you step",
                "You pick your way around every scrap of leaf. When you tap {name} on the shoulder, the startled jump is worth the wait.",
                "patience",
            ),
            Choice(
                "Ask for a tip",
                "“Try putting your back paws where your front paws just were,” {name} suggests. You look back at the single neat pair of tracks.",
                "curiosity",
            ),
        ),
    ),
    Scene(
        "before_apprenticeship",
        "Almost time",
        "care",
        "You stretch out beside {name}. Your paws stick out over the rim of the nest now.",
        (
            Choice(
                "Thank them for spending time with you",
                "“I’m glad you came to sit with me,” you tell {name}. “Me too.” For a while you lie there with your paws dangling side by side.",
                "connection",
            ),
            Choice(
                "Share a hope for your first outing",
                "“I hope I get to see the whole territory,” you say. “All in one day?” {name} asks. You think it over. “Maybe two.”",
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
            "A rematch",
            "play",
            "{name} drops a moss ball between you. “Last time you caught it before I could blink. Bet you can’t do it twice.”",
            (
                Choice(
                    "Wait for the bounce",
                    "“Try me.” You wait for the moss to bounce. {name} sends it skidding along the ground instead, right between your paws.",
                    "patience",
                ),
                Choice(
                    "Make them catch it",
                    "“Your turn!” You flick the moss toward {name}. It sails over both your heads and you race to see who can get there first.",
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
            "You go first",
            "play",
            "“You let me go first last time,” {name} says, rolling the moss toward you. “Your turn.”",
            (
                Choice(
                    "Pounce, then pass it back",
                    "You pounce, then send the moss spinning back. {name} catches it against one cheek. “Does that count?”",
                    "kindness",
                ),
                Choice(
                    "Keep it for another turn",
                    "“Just one more!” You drag the moss back. {name} tucks both paws out of reach. “Fine. Play by yourself.”",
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
            "Two patrol leaders",
            "play",
            "You’re barely a step out of the nest when {name} announces, “I’m leading this patrol!” You’d been about to say the very same thing.",
            (
                Choice(
                    "Take turns leading",
                    "“You lead us out. I’ll lead us home.” {name} points to a pebble with one paw. “All right. That’s the border.”",
                    "connection",
                ),
                Choice(
                    "Insist on leading",
                    "“My patrol, my rules.” You march off. When you turn around, {name} is still sitting by the nest. “Have fun, then.”",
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
            "Another patrol?",
            "play",
            "{name} glances toward the spot where you marched off alone. “Would I get a turn this time?”",
            (
                Choice(
                    "Apologize and let them lead",
                    "“I’m sorry. I should’ve let you lead too.” {name} studies the ground for a bit. “All right. I need a lookout. Coming?”",
                    "kindness",
                ),
                Choice(
                    "Say a patrol only needs one leader",
                    "“We can’t both lead,” you argue. “It was supposed to be a game,” {name} mutters, turning away.",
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
            "A game for two",
            "play",
            "“No patrols today,” {name} says, pushing a pebble toward you. “How about a game where we both get a say?”",
            (
                Choice(
                    "Make up the rules together",
                    "You draw a circle in the dirt. {name} adds a second one. You spend half the game arguing over whether the line counts and the other half trying to hit it.",
                    "connection",
                ),
                Choice(
                    "Ask them to teach you a game",
                    "“Show me your favorite.” {name} hides the pebble under one paw. You guess wrong three times before you spot it tucked under a tail.",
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
            "A giveaway",
            "play",
            "“I saw your tail last time,” {name} says, eyeing the moss pile. “Did you do that on purpose?”",
            (
                Choice(
                    "Admit it and plan a better clue",
                    "“You were taking forever!” you tell {name}. You agree that next time, whoever’s hiding gets to rustle the moss just once.",
                    "connection",
                ),
                Choice(
                    "Offer to look for them this time",
                    "“Your turn to hide,” you say. You shut your eyes until {name} calls out. There’s a suspicious lump in the moss that wasn’t there before.",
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
            "Our hiding place",
            "play",
            "{name} peeks behind the moss you showed off last time. “It isn’t a secret anymore, is it? Can we still hide here?”",
            (
                Choice(
                    "Keep it between you",
                    "“It’s still a secret if it’s just us,” you whisper, squeezing in beside {name}. Two tails stick out in plain sight.",
                    "connection",
                ),
                Choice(
                    "Look for another spot together",
                    "You and {name} inspect every corner of the nursery. The best spot fits both of you perfectly, until someone wants their nest back.",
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
            "Time to play",
            "play",
            "“What about that game we made up?” {name} asks. “Will we still get to play when we’re apprentices?”",
            (
                Choice(
                    "Promise to find time after training",
                    "“I’ll come find you after training,” you promise. {name} grins. “Good. I’ve thought of a new rule.”",
                    "connection",
                ),
                Choice(
                    "Say you might want different things",
                    "“Maybe I’ll want to do other things by then,” you say. {name} looks away. “Oh. I thought we’d still play sometimes.”",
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
            "What if I get it wrong?",
            "care",
            "“Still wondering if grown cats ever get things wrong?” {name} asks. This time you’re more worried about your first few days as an apprentice.",
            (
                Choice(
                    "Ask what to do if you let someone down",
                    "“Tell them yourself,” {name} says. “It’s much worse hearing it from someone else. Then ask if you can help put it right.”",
                    "curiosity",
                ),
                Choice(
                    "Ask what to do if you keep getting it wrong",
                    "“Ask your mentor to do it again, slowly,” says {name}. “I had to see the same crouch about ten times before I stopped tipping over.”",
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


_NEST = (
    Scene(
        "quiet_nest",
        "A tickle",
        "alone",
        "Something tickles the tip of your nose.",
        (
            Choice(
                "Sniff it",
                "A bit of moss clings to your nose until you sneeze it away.",
                "curiosity",
            ),
            Choice(
                "Tuck your nose away",
                "You tuck your nose under a paw. The tickle stops.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "quiet_nest",
        "A little hollow",
        "alone",
        "There’s a warm dip in the middle of the nest.",
        (
            Choice(
                "Feel around the edges",
                "Your paws find the rim. A loose tuft springs back each time you pat it.",
                "curiosity",
            ),
            Choice(
                "Curl up in the middle",
                "You wriggle deeper into the hollow until you’re warm all the way to your toes.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "quiet_nest",
        "Soft steps",
        "alone",
        "You hear paws padding past the nest.",
        (
            Choice(
                "Follow the sound",
                "Your ears turn one after the other as the pawsteps fade.",
                "curiosity",
            ),
            Choice(
                "Doze off",
                "The steady patter follows you into sleep.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "quiet_nest",
        "A loose tuft",
        "alone",
        "A tuft of moss pokes out between your toes.",
        (
            Choice(
                "Give it a tug",
                "It comes free all at once. You roll onto your back with a pawful of moss.",
                "curiosity",
            ),
            Choice(
                "Rest your chin on it",
                "You fold both paws under your chin. Soft enough.",
                "comfort",
            ),
        ),
    ),
)

_ALONE = (
    Scene(
        "quiet_corner",
        "A tiny visitor",
        "alone",
        "An ant picks its way along the rim of your nest.",
        (
            Choice(
                "See where it goes",
                "You watch the ant scale a stem twice its height and march straight down the other side.",
                "curiosity",
            ),
            Choice(
                "Let it pass",
                "You draw your paws in to give the ant room. By the time you look again, it’s gone.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "quiet_corner",
        "A funny shape",
        "alone",
        "A twist of moss in your nest looks just like a rabbit.",
        (
            Choice(
                "Look for more shapes",
                "There’s a mouse next to the rabbit. You even find a tiny tail.",
                "curiosity",
            ),
            Choice(
                "Make a pillow",
                "You flatten the rabbit’s ears and rest your cheek on them.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "quiet_corner",
        "A new scent",
        "alone",
        "There’s a sharp, green smell tucked away in your bedding.",
        (
            Choice(
                "Sniff it out",
                "You find half a leaf buried in the moss. A single prick of your claw makes the scent twice as strong.",
                "curiosity",
            ),
            Choice(
                "Find a cozier spot",
                "You turn over and bury your nose in the soft, familiar side of the nest.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "quiet_corner",
        "A twitching tail",
        "alone",
        "Every time you close your eyes, something brushes your whiskers.",
        (
            Choice(
                "Catch it",
                "You trap the culprit under a paw. It’s the tip of your own tail.",
                "curiosity",
            ),
            Choice(
                "Curl up tighter",
                "You tuck your tail under your chin and finally drift off.",
                "comfort",
            ),
        ),
    ),
)

_PURR = (
    Scene(
        "bedside_purr",
        "A soft hum",
        "care",
        "A low hum runs through the nest as {name} settles nearby.",
        (
            Choice(
                "Mew back",
                "Your mew breaks the hum. {name} answers with a soft trill.",
                "connection",
            ),
            Choice(
                "Keep still",
                "Your breathing slows to the rise and fall of {name}’s flank.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "bedside_purr",
        "Cold nose",
        "care",
        "A cool nose touches your forehead. It’s {name} checking on you.",
        (
            Choice(
                "Give a little squeak",
                "You squeak and {name} gives your ears a gentle lick.",
                "connection",
            ),
            Choice(
                "Nuzzle closer",
                "You press your face into {name}’s fur and doze.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "bedside_purr",
        "A familiar sound",
        "care",
        "{name} whispers beside the nest.",
        (
            Choice(
                "Answer with a mewl",
                "You mewl once. “I hear you,” {name} murmurs.",
                "connection",
            ),
            Choice(
                "Listen",
                "You listen to {name}’s voice until you can barely keep your head up.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "bedside_purr",
        "Warm paws",
        "care",
        "{name} rests a paw beside yours.",
        (
            Choice(
                "Tap it",
                "You tap one toe and {name} taps back.",
                "connection",
            ),
            Choice(
                "Rest your head",
                "You use {name}’s paw as a pillow. It stays there until you wake.",
                "comfort",
            ),
        ),
    ),
)

_VISIT = (
    Scene(
        "bedside_company",
        "A short story",
        "care",
        "“Room for a visitor?” {name} peeks over the edge of your nest.",
        (
            Choice(
                "Ask for a short story",
                "{name} tells you about a mouse that scared off a fox. You’re fairly sure the mouse gets bigger with each telling.",
                "connection",
            ),
            Choice(
                "Ask them to stay while you sleep",
                "“Just till I fall asleep,” you mumble. When you wake, {name} is still there.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "bedside_company",
        "A bit of company",
        "care",
        "{name} sits beside you, a stray feather caught in one ear.",
        (
            Choice(
                "Point out the feather",
                "“I was saving that,” {name} says, trying to look serious. You both start to giggle.",
                "connection",
            ),
            Choice(
                "Make room for a nap",
                "You shuffle over. {name} settles down and the feather drifts onto the moss.",
                "comfort",
            ),
        ),
    ),
    Scene(
        "bedside_company",
        "An important question",
        "care",
        "“I need an expert,” {name} whispers. “Which end of this nest is the softest?”",
        (
            Choice(
                "Offer an opinion",
                "You point to the spot under your chin. {name} tests it with one paw. “You’re right. Best spot in camp.”",
                "connection",
            ),
            Choice(
                "Keep the best spot",
                "You close your eyes and sink deeper into the moss. “Ah,” {name} whispers. “That end.”",
                "comfort",
            ),
        ),
    ),
    Scene(
        "bedside_company",
        "A quiet visit",
        "care",
        "{name} curls up just close enough for your whiskers to touch.",
        (
            Choice(
                "Ask about the rest of camp",
                "“Somebody sneezed in the middle of a stalk,” {name} confides. “No, I’m not telling you who.” You have a pretty good guess.",
                "connection",
            ),
            Choice(
                "Ask for a little quiet",
                "“Can we just lie here?” you ask. {name} nods and settles in beside you.",
                "comfort",
            ),
        ),
    ),
)


def quiet_scene(week, *, recovering=False):
    if week < 4:
        return _NEST[week]
    scene = _ALONE[week % len(_ALONE)]
    return replace(scene, key="resting_day") if recovering else scene


def bedside_scene(week):
    return _PURR[week] if week < 4 else _VISIT[week % len(_VISIT)]
