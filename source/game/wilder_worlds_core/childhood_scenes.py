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
    "parent_rebuff": {"like": -2, "trust": -3, "comfort": -3},
    "parent_wary": {"trust": -1, "comfort": -2},
}


PARENT_VOICES = {
    "shy": ("Would you like to sit here with me?", "I need some quiet. Go somewhere else for a while.", "I'm sorry I frightened you. You can come closer if you like."),
    "playful": ("Come here, you little bundle of trouble! What are you up to?", "I'm not in the mood for games. Find another kit.", "What if we start with a game? No teasing this time."),
    "proud": ("Come show me something you've learned. I bet you've got a good trick by now.", "That's nothing special. Come back when you've practiced it properly.", "I've been expecting a lot of you. Perhaps I should listen for a change."),
    "compassionate": ("I've been looking for you. How's my little one doing?", "Please, not now. I haven't got the patience today.", "I don't want you to be afraid to come to me. I'm here if you need me."),
    "abrasive": ("Come on, then. Tell me what you've been up to.", "Stop hanging round my paws. I'm trying to get something done.", "I shouldn't have snapped at you. There. I've said it."),
    "reserved": ("There's room here if you want some company.", "I'd rather be alone just now. Go on.", "I'm not always good at telling you how much you matter to me."),
    "insecure": ("I hope you've had a good day. Would you like to tell me about it?", "I can't deal with another thing right now. Find somebody else, please.", "I worry about getting things wrong with you. I think I've been making that worse."),
    "wise": ("I have a little time. What's on your mind today?", "I've told you enough times. You need to work that out for yourself.", "I should have been more patient with you. Would you like to try again?"),
    "bloodthirsty": ("Come and show me your fiercest pounce. Mind your claws.", "You're making a fuss over nothing. Go toughen up.", "I don't need you to be brave every heartbeat. It's all right to tell me when you're scared."),
    "dark_minded": ("Come here. I'll teach you how to get a little better at sneaking up on things.", "If you want everyone to notice you, you're going to be disappointed.", "I know you've been keeping your distance. I can see why."),
    "loyal": ("What's my little one got to tell me today?", "I've duties to see to. You'll have to learn to wait.", "You shouldn't have to wonder whether I have time for you. I need to do better."),
    "bold": ("Show me the boldest thing you've tried today!", "You've got four paws of your own. Go find something to do.", "You can tell me when I get something wrong. I won't bite your head off."),
    "clever": ("I've got a question for you. Come and see if you can work it out.", "I've already answered that. I wish you'd pay a little more attention.", "I've been thinking about what I said. It wasn't very fair, was it?"),
    "gentle": ("Would you like a little quiet time together? I've missed your company.", "I need to be on my own right now, little one.", "We can sit together without talking, if that feels easier."),
    "honest": ("Come tell me how you're feeling. I want to hear it from you.", "I don't feel like playing with you right now. That's the truth of it.", "I hurt your feelings. I know I did. I'm sorry."),
    "disciplined": ("I've finished my work for now. What would you like to do?", "I don't have time for this. I've already given you something to do.", "I've been too demanding of you. We'll go at your pace today."),
    "eccentric": ("Come look! I found something I thought you'd like.", "What? Oh. I was thinking about something else. Go and play.", "I haven't been paying enough attention, have I? Tell me what I've missed."),
    "sociable": ("There you are! Come and tell me everything that's happened today.", "Go play with the other kits. I've got other cats to talk to.", "I've been talking to everyone except you lately. Come sit with me, if you'd like."),
    "gloomy": ("Come sit by me. The day might be a little nicer with you here.", "I don't feel like having anyone near me at the moment. Please go.", "I know I haven't been easy to be around. It isn't your fault."),
}


PARENT_VOICE_VARIANTS = {
    "shy": (
        ("Oh, there you are. I've saved a quiet patch of moss for us.", "I can't think with you bouncing about. Please, give me a moment.", "I've been hoping you'd come over. I didn't quite know how to ask."),
        ("If you'd like to talk, I'll listen. We can find somewhere less busy.", "There are too many cats around me already. Go on, little one.", "I know I went quiet when you needed me. Can we sit together?"),
    ),
    "playful": (
        ("You look like you're up to something. Have room for one more?", "I've had enough pounces landed on me for today. Go find some willing paws.", "I thought making a joke would help. It didn't, did it?"),
        ("Well, look what the wind blew in! Come spend a little time with me.", "Save that energy for your littermates. I don't have any left.", "I owe you a proper bit of time. What would you like to do?"),
    ),
    "proud": (
        ("There you are. Come tell me what you've been practicing.", "I expected you to remember what I showed you. I'm disappointed.", "I wanted you to do well and I let that get the better of me."),
        ("I want to hear what my little one has been doing today.", "You'll get nowhere if you expect me to praise everything you do.", "You have your own strengths. I ought to give you time to find them."),
    ),
    "compassionate": (
        ("I haven't had nearly enough time with you today. Come here.", "Oh, little one, please give me a little space. I'm awfully tired today.", "I've missed having you close. Is there anything I can do to make things easier?"),
        ("I've been wondering how you've been getting on. Want to stay a while?", "I need to be alone for a bit. Go find someone who can keep you company.", "You can be upset with me. I still want to hear what you have to say."),
    ),
    "abrasive": (
        ("Well? Are you going to hover there all day? Come sit down.", "Off you go. I've enough claws at my heels without yours.", "I was short with you. You didn't deserve all of it."),
        ("I've got a moment. Best make use of it while you can.", "How many times do I have to tell you to leave me be?", "Come on, little one. Let's try that again without the shouting."),
    ),
    "reserved": (
        ("You needn't explain yourself. There's space here.", "I came here for some solitude. Please find another spot.", "I've left a space beside me, if you want it."),
        ("I thought you might like some company. Sit wherever you're comfortable.", "I'm not in the mood for a conversation right now.", "I've been thinking about the way I spoke to you. It was unfair."),
    ),
    "insecure": (
        ("I wasn't sure if you'd want to see me. I made some time, just in case.", "I can't manage this properly today. Could you find someone else?", "I kept thinking I'd make it worse if I spoke. I'm trying anyway."),
        ("There you are! Is there anything you want us to do together?", "I'm already worried enough without having to look after you as well.", "I can't promise I'll always get it right. I can promise to listen."),
    ),
    "wise": (
        ("You've had a whole day of little lessons. What did you learn?", "I can't answer every question for you. Let me have some peace.", "I forgot how new everything must seem to you. I should have remembered."),
        ("Come settle beside me. There is no hurry to be anywhere else.", "I'm tired of repeating myself. Think about what you've already been told.", "What would you have liked me to do differently?"),
    ),
    "bloodthirsty": (
        ("Come on. Show me those mighty little paws of yours.", "A real fighter wouldn't whine about every little thing.", "You shouldn't have to put on a brave face even around me."),
        ("I'd wager you've found another way to get yourself into trouble. Tell me.", "Stop making such a noise over nothing.", "I know I can be frightening. I want you to be able to come to me anyway."),
    ),
    "dark_minded": (
        ("Come closer. I noticed something today I think you'll find interesting.", "I haven't the patience to entertain you every time you're bored.", "I know I've given you reasons to doubt me. Can we talk?"),
        ("What have you been getting up to, little one? I'm curious.", "Find someone else if all you want is attention.", "You don't have to pretend you're happy with me. Tell me the truth."),
    ),
    "loyal": (
        ("I've just finished my duties. Now I've got some time for you.", "I've a Clan to think of. You'll have to manage without me for now.", "I should be someone you can depend on. I've let you down lately."),
        ("I've been looking forward to spending a little time with you.", "This will have to wait. I've already told you I'm busy.", "Whatever else I have to do, you matter to me. I need to remember that."),
    ),
    "bold": (
        ("What adventures have you got to report today?", "Go on, find your own adventure. I'm busy with mine.", "It takes courage to admit you're hurt. I'm listening."),
        ("Come here, brave little paws. I've got some time for you.", "I'm not going to hold your paw every time something scares you.", "I pushed you too far. We'll take it at your pace for a while."),
    ),
    "clever": (
        ("I have a funny story to tell you. See if you can guess how it ends.", "I've explained it already. I don't intend to explain it again.", "I was so busy proving my point that I didn't hear yours."),
        ("I wonder what those clever little ears have heard today. Come tell me.", "Go keep yourself amused. I'm trying to concentrate.", "I thought I had all the answers. Perhaps I should have listened first."),
    ),
    "gentle": (
        ("You look like you could do with a bit of company. Come over if you'd like.", "Please go and play elsewhere for a little while. I need some rest.", "I wish I'd understood how much that upset you. I'm here now."),
        ("Would you like me to keep you company for a bit?", "I'm too tired to give you the attention you need right now.", "We don't have to hurry. You can decide when you're ready to come closer."),
    ),
    "honest": (
        ("I've missed you today. Let's spend a little time together.", "I haven't got the patience for this today, and I won't pretend I do.", "I was wrong. You deserve to hear me say it plainly."),
        ("How are you doing, really? There's time to tell me.", "I need some time without company. Please respect that.", "I haven't been very fair to you. I would like to put that right."),
    ),
    "disciplined": (
        ("I've set aside this part of the day for you. What shall we do?", "I have things to finish. You'll have to wait until I'm done.", "I've treated our time together like another duty. That wasn't fair."),
        ("Come sit with me. Everything else can wait a little while.", "We agreed I would have this time to myself. Go find another cat.", "There's no right way to spend this time. We can do whatever makes you happy."),
    ),
    "eccentric": (
        ("I found the oddest little thing today! Come have a look.", "Wait, what were you saying? No, never mind. I'm thinking.", "I got lost in my own thoughts when you wanted to talk. I'm paying attention now."),
        ("Oh! I was just thinking about you. Do you have a moment?", "You're interrupting something rather important. At least I think it is.", "I keep forgetting that my little world isn't the whole world. Tell me about yours."),
    ),
    "sociable": (
        ("I've heard enough from the grown cats today. I want to hear from you.", "I'm in the middle of talking to someone. Can't you see that?", "I've been making time for everyone but you. I want to change that."),
        ("Here comes my favorite little storyteller. What news do you have?", "Run along and entertain the other kits for a change.", "I shouldn't have let our conversation get lost among all the others."),
    ),
    "gloomy": (
        ("It's been a long day. A little time with you might make it better.", "I can't bear any more noise today. Please leave me alone.", "I've been carrying my troubles into our time together. You don't deserve that."),
        ("Come and stay a little while, if you're not too busy.", "I don't have it in me to be good company right now.", "I've missed you, even when I haven't been able to say so."),
    ),
}


PARENT_ENCOURAGEMENT = {
    "shy": "I was frightened too. Take it one pawstep at a time.",
    "playful": "Every new apprentice trips over a few roots. You'll have funny stories to tell me.",
    "proud": "I know what you're capable of. You have time to prove it to yourself.",
    "compassionate": "Come find me whenever it feels too much. You can always do that.",
    "abrasive": "You'll make mistakes. Everybody does. Just keep your paws moving.",
    "reserved": "You'll find your own way. You don't need to impress everyone on the first day.",
    "insecure": "I was so worried I'd get things wrong. We learn as we go.",
    "wise": "You have no need to know everything yet. That is what training is for.",
    "bloodthirsty": "Being scared doesn't make you weak. Listen to that feeling when you're in danger.",
    "dark_minded": "Watch and listen. You'll learn more from that than from trying to look fearless.",
    "loyal": "Your Clanmates have a duty to help you learn. Lean on them when you need to.",
    "bold": "Everyone feels their heart racing before the first big adventure. You'll be all right.",
    "clever": "Ask questions. Even the cats who seem to know it all had to learn somehow.",
    "gentle": "You can learn at your own pace, little one. There's room for mistakes.",
    "honest": "Some days will be difficult. You can tell me about those days too.",
    "disciplined": "Take one lesson at a time. You needn't master everything at once.",
    "eccentric": "You'll discover a whole world of peculiar things. Keep looking.",
    "sociable": "Your mentor is a cat just like us. Get to know them and tell them when you're worried.",
    "gloomy": "Even the difficult days end eventually. You won't face all of them alone.",
}


def parent_scene(week, kit, parent, previous, cared_for):
    from dialogue.voices import disposition, voice

    feelings = disposition(kit, parent)
    response = disposition(parent, kit)
    traits = voice(parent.personality.trait)
    temperament = next((trait for trait in PARENT_VOICES if trait in traits), "")
    base_voice = PARENT_VOICES.get(
        temperament,
        ("Come sit with me for a bit.", "Not now. Go and play somewhere else.", "I'm sorry things have been difficult between us."),
    )
    phase = sum(ord(character) for character in str(parent.ID))
    variants = (base_voice, *PARENT_VOICE_VARIANTS.get(temperament, ()))
    invitation, refusal, repair = variants[(week + week // 3 + phase) % len(variants)]
    hurt = response in ("hostile", "guarded")
    wary = feelings in ("hostile", "guarded")
    bad_memory = previous and previous.get("style") in ("friction", "parent_rebuff", "parent_wary")
    # A parent who has been short with their kit can sometimes attempt to repair the bond.
    # Deep hostility remains a different circumstance.
    reconciliation = response == "guarded" and bad_memory and week >= 8 and (
        (week + phase) % (2 if temperament in ("compassionate", "gentle", "wise", "honest", "loyal") else 3) == 0
    )
    if reconciliation:
        hurt = False
    if kit.not_working() and not hurt:
        return Scene("parent_bedside", "While you rest", "care",
                     "{name} comes to check on you while you rest. They settle nearby, letting you choose how much company you want.", (
                         Choice("Ask them to stay" if week >= 8 else "Reach a paw toward them",
                                "{name} remains near you until your eyelids start to feel heavy.", "comfort"),
                         Choice("Try to rest alone", "{name} gives you room to rest, checking on you quietly before going about their day.", "independence")))
    if week < 8:
        if hurt:
            return Scene("parent_early_rebuff", "A restless nest", "care",
                         "You wriggle toward {name}'s familiar scent, letting out a squeak. They shift away before you've found a comfortable spot.", (
                             Choice("Try again", "You squeak a little louder. There is a sigh, but you are still left to settle yourself.", "parent_rebuff"),
                             Choice("Curl up alone", "You tuck your face under a paw, waiting for the nest to feel warm again.", "parent_wary")))
        if wary:
            return Scene("parent_early_wary", "A familiar scent", "care",
                         "{name} settles close to the nest. You know that scent, but you don't feel quite sure about moving closer.", (
                             Choice("Stay where you are", "You hold still. {name} leaves you room to settle on your own.", "independence"),
                             Choice("Reach toward them", "{name} noses your paw gently and waits until you move closer.", "connection")))
        if week >= 4 and (week + phase) % 2:
            return Scene("parent_early_play", "A moving tail", "care",
                         "{name} trails their tail past your nose. You follow it with enormous concentration, almost losing your balance.", (
                             Choice("Pounce on the tail", "You catch it between your little paws. {name} pulls it away again and gives you another chance.", "play"),
                             Choice("Hide against their fur", "You scramble closer instead, and {name} curls their tail around you.", "comfort")))
        return Scene("parent_early_care", "Close to home", "care",
                     "{name} curls beside you, their fur warm against your flank." if cared_for else "A familiar nose nudges your little paws. {name} settles beside the nest.", (
                         Choice("Nestle against them", "You press into their warm fur until your little paws stop twitching.", "comfort"),
                         Choice("Squeak at them", "{name} gives a small answering trill. You squeak again, delighted by the sound.", "connection")))
    if hurt:
        return Scene("parent_rebuff", "Trying to get their attention", "care",
                     "You hurry over to {name}, hoping to spend some time with them. “" + refusal + "”", (
                         Choice("Ask them to stay a little longer", "You shuffle closer, but {name} makes it clear they want to be left alone. You wish they wanted to be with you.", "parent_rebuff"),
                         Choice("Tell them that hurt your feelings", "You finally tell {name} how unfair it feels. They look irritated. You turn away, your ears hot.", "friction"),
                         Choice("Find something else to do", "You leave {name} alone, trying to think of something fun to do by yourself.", "parent_wary")))
    if wary or bad_memory:
        return Scene("parent_repair", "A careful invitation", "care",
                     "{name} approaches without crowding you. “" + repair + "”", (
                         Choice("Tell them how you've been feeling", "You admit how you've felt around {name}. They listen without interrupting this time.", "connection"),
                         Choice("Give them another chance", "You sit near {name}, still uncertain. They make no demand that you move any closer.", "patience"),
                         Choice("Say you'd rather be alone", "You turn toward the nursery. {name} doesn't try to stop you.", "parent_wary")))
    if week >= 16 and not kit.status.is_outsider:
        opening = (
            "You watch the apprentices leave camp. {name} catches you staring. “You'll be doing that soon enough. What are you looking forward to?”",
            "You catch a glimpse of the apprentices coming home from training. {name} asks whether you've thought much about the day it will be your turn.",
            "{name} watches you trying to copy a move you saw the apprentices practice in camp. “That's a good start. How do you feel about growing up?”",
        )[(week + phase) % 3]
        encouragement = PARENT_ENCOURAGEMENT.get(
            temperament, "Every apprentice starts somewhere. You'll have time to learn."
        )
        return Scene("parent_future", "Growing up", "care", opening, (
                         Choice("Tell them what you hope to learn", "You talk about everything you want to try. {name} listens, then tells you what they remember about their own training.", "confidence"),
                         Choice("Admit you're a little afraid", "You tell {name} you're not sure you'll be good at it. “" + encouragement + "”", "comfort"),
                         Choice("Ask to enjoy being a kit for now", "You decide there's no need to hurry. {name} smiles and makes room for you.", "connection")))
    if week >= 16:
        return Scene("parent_outside_future", "Learning to be independent", "care",
                     "{name} watches you explore a little farther than usual. “You're getting quite good at looking after yourself, aren't you?”", (
                         Choice("Ask what else you should learn", "{name} tells you about things to watch for as you grow older. You ask so many questions that they laugh.", "curiosity"),
                         Choice("Say you want to stay close", "You tell {name} you don't want to go much farther without them. They settle beside you for a while.", "comfort")))
    if week % 3 == 0 and cared_for:
        return Scene("parent_familiar", "A welcome routine", "care",
                     "You spot {name} and hurry over. You're used to finding comfort with them. “" + invitation + "”", (
                         Choice("Ask to be groomed", "{name} starts smoothing the fur above your ears. You relax, enjoying the familiar feeling.", "comfort"),
                         Choice("Try grooming them in return", "You lick a stray tuft of {name}'s fur. It sticks up even farther than before, and they laugh.", "kindness")))
    if week % 3 == 1:
        return Scene("parent_learning", "Pick up a little skill", "care",
                     "You see {name} nearby and wonder what they could teach you. “" + invitation + "”", (
                         Choice("Ask how to move without being heard", "{name} shows you how to set each paw down slowly. You practice on a patch of soft ground until you can barely hear yourself.", "confidence"),
                         Choice("Ask what they enjoyed doing as a kit", "{name} tells you a story about growing up, stopping to answer your questions along the way.", "connection")))
    return Scene("parent_company", "A little time together", "care",
                 "{name} catches sight of you. “" + invitation + "”", (
                     Choice("Tell them about your day", "You recount all the little things that have happened. {name} asks you what you enjoyed most.", "connection"),
                     Choice("Ask them to show you something", "{name} sits down beside you and takes the time to show you a little trick with their paws. You practice until you manage it yourself.", "curiosity"),
                     Choice("Curl up beside them", "You lean into {name}'s flank and enjoy a few quiet moments together.", "comfort")))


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
                "You point to the spot under your chin. {name} tests it with one paw. “You’re right. Best spot here.”",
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
                "Ask what’s happened today",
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
    # Keep the original memory key for a kit who needs to rest.
    return replace(scene, key="resting_day") if recovering else scene


def bedside_scene(week):
    return _PURR[week] if week < 4 else _VISIT[week % len(_VISIT)]


_OUTSIDE = {
    6: Scene("outside_noise", "Something beyond the nest", "care",
             "A sudden scrape wakes you. {name} lifts their head to listen.", (
                 Choice("Ask what made it", "“There are things bigger than us out there,” {name} whispers. You listen together until the sound is gone.", "curiosity"),
                 Choice("Stay close", "You press into {name}’s fur and feel their tail settle across your back.", "comfort"))),
    8: Scene("outside_scents", "Where have you been?", "care",
             "{name} has returned to the nest smelling different from before.", (
                 Choice("Sniff their paws", "“You’ll learn every scent around here in time,” {name} says, letting you investigate.", "curiosity"),
                 Choice("Tell them you missed them", "{name} gives your forehead a thorough wash. You decide that familiar smell suits them best.", "connection"))),
    9: Scene("outside_tale", "A story from far away", "care",
             "{name} tells you about a cat who once wandered farther than the eye could see.", (
                 Choice("Ask about home again", "“How did they find their way back?” you ask. {name} tells you to remember scents and landmarks.", "curiosity"),
                 Choice("Invent a grand ending", "You declare the cat returned with a mouse as big as a fox. {name} laughs and asks how they'd have carried it.", "play"))),
    11: Scene("outside_hide_seek", "Who can stay hidden?", "play",
              "{name} challenges you to find a hiding place without making a sound.", (
                  Choice("Take the challenge", "You wait until {name} walks right past before making them jump.", "confidence"),
                  Choice("Hide together", "You squeeze into the same hiding place and try not to giggle when your whiskers meet.", "connection"))),
    20: Scene("outside_first_trail", "Finding the way back", "care",
              "{name} asks if you know how to find the nest from farther away.", (
                  Choice("Memorize the path", "You point out familiar scents one by one until you’re sure you can remember them.", "patience"),
                  Choice("Ask for more lessons", "{name} agrees to show you again, and you try to commit every turn to memory.", "curiosity"))),
    21: Scene("outside_growing", "Growing paws", "care",
              "“You’re getting big,” {name} says. Your old sleeping spot suddenly seems rather small.", (
                  Choice("Look for a place of your own", "You try out a larger spot beside the nest. {name} helps you make it comfortable.", "independence"),
                  Choice("Stay together", "You push your nose into {name}’s fur. You’re glad there’s room for one more night.", "comfort"))),
    23: Scene("outside_future", "What lies ahead", "care",
              "You watch {name} for a while, wondering how different life will be once you can go out on your own.", (
                  Choice("Share your hopes", "You tell {name} you want to find out what lies beyond the places you already know.", "confidence"),
                  Choice("Promise to come back", "“Even when I’m bigger, I’ll still come to see you.” {name} touches their nose to yours.", "connection"))),
}

_HOUSE = {
    4: Scene("house_toy", "A strange little ball", "care",
             "A soft, bright ball rolls toward you. {name} taps it back when it escapes your paws.", (
                 Choice("Chase it", "You tumble over your own paws chasing the ball. {name} catches it for you.", "play"),
                 Choice("Play together", "You roll it gently to {name} and wait for them to send it back.", "connection"))),
    6: Scene("house_footsteps", "The heavy footsteps", "care",
             "The floor trembles as a Twoleg walks past. {name} stops you from running out to investigate.", (
                 Choice("Watch from the nest", "The huge feet disappear, and {name} explains which footsteps belong to your housefolk.", "curiosity"),
                 Choice("Nestle close", "You hide between {name}’s forelegs until the trembling stops.", "comfort"))),
    8: Scene("house_window", "Birds behind the glass", "care",
             "Light pours through a window. {name} sits beside it, watching wings flutter outside.", (
                 Choice("Watch the birds", "You compare their movements to {name}’s twitching tail, and both of you chatter at the glass.", "connection"),
                 Choice("Try to touch one", "Your paw meets the cold glass. {name} shows you how to watch patiently from the ledge.", "patience"))),
    11: Scene("house_box", "The Twoleg nest", "play",
              "A hollow square of cardboard stands in the corner. {name} scrambles inside.", (
                  Choice("Ambush them", "You leap through the opening and tumble into {name}. The whole box shudders.", "play"),
                  Choice("Make it a den together", "You both settle inside until a Twoleg peers in and laughs.", "connection"))),
    20: Scene("house_door", "The great door", "care",
              "The Twoleg door opens for a heartbeat. {name} watches the scents of the outside drift in.", (
                  Choice("Ask what’s beyond it", "{name} tells you about gardens, fences and the strange cats whose scents reach the doorstep.", "curiosity"),
                  Choice("Wait beside them", "You watch the doorway shut again. There will be more chances to look outside.", "patience"))),
    21: Scene("house_high_place", "A place of your own", "care",
              "You can almost reach the ledge where {name} likes to sleep.", (
                  Choice("Try to climb up", "You scramble until your front paws reach the ledge, and {name} watches you find your footing.", "confidence"),
                  Choice("Ask them to come down", "{name} settles beside you instead, in the warm patch of sunlight.", "comfort"))),
    23: Scene("house_future", "Beyond the garden", "care",
              "You sit at the window with {name}. The world looks much bigger now than when your eyes first opened.", (
                  Choice("Dream about exploring", "You tell {name} you'd like to see what lies beyond the rooftops someday.", "confidence"),
                  Choice("Enjoy the warmth together", "You lean against {name}. Here, at least, you know where you belong.", "connection"))),
}

_ROGUE = {
    8: Scene("rogue_warning", "An unfamiliar scent", "care",
             "{name} pauses at the entrance to your shelter and sniffs the ground.", (
                 Choice("Ask whose scent it is", "“Someone I don’t know,” {name} says. “Remember it, but don't go looking for them.”", "curiosity"),
                 Choice("Stay out of sight", "You creep deeper into the shelter until {name} tells you it's safe.", "patience"))),
    20: Scene("rogue_escape", "A second way out", "care",
              "{name} shows you a narrow gap behind the nest.", (
                  Choice("Practice squeezing through", "You wriggle through and find you've come out behind the shelter. {name} nods approvingly.", "confidence"),
                  Choice("Ask why it matters", "“Sometimes you can't leave the way you came in,” {name} says. You remember the gap.", "curiosity"))),
    23: Scene("rogue_future", "Your own claws", "care",
              "{name} examines the scratches you've left on a piece of wood. “Those claws are getting strong.”", (
                  Choice("Promise to look after yourself", "You flex your paws. {name} tells you to use your head before your claws.", "independence"),
                  Choice("Promise to look after them too", "{name} blinks slowly and presses their forehead to yours.", "connection"))),
}


def outside_scene(week, role):
    specific = _HOUSE if role == "kittypet" else _ROGUE if role == "rogue" else {}
    return specific.get(week, _OUTSIDE.get(week, SCENES[week]))
