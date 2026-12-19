def scenes(option, stage, catch):
    return {
        "rabbit_intercept": dict(
            title="Close the distance before the chase",
            kind="final",
            requires=("rabbit", "scrub_cover", "steady_ground"),
            success=("intercept_rabbit",),
            minimum_judgment=1,
            briefing="At {site}, {assessor} tests the breeze. “How close do you think you can get before that rabbit knows you’re here?”",
            goal="Keep downwind, use cover and catch the rabbit before it reaches shelter. Explain where you started the chase.",
            verdict="Your approach, interception and account demonstrate independent hunting decisions.",
            practice_advice="Practise using the wind and closing the distance before starting a chase.",
            stages=[
                stage(
                    "brief",
                    "Know the route",
                    "{assessor} explains your route and return point, then drops back to observe. You are responsible for the hunting decisions.",
                    option(
                        "confirm",
                        "Confirm the route and return point",
                        "You confirmed the route and return point before hunting.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "race",
                        "Rush away to bring back the first catch",
                        "You rushed away without checking the whole route.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "wind",
                    "A rabbit sheltered by scrub",
                    "You locate a rabbit beneath {cover}. The growth blocks a direct pounce, but you can work closer without running straight at it.",
                    option(
                        "downwind",
                        "Move downwind and keep your tail clear of the growth",
                        "You moved downwind and kept your tail from brushing the cover.",
                        changes={"approach": 2},
                    ),
                    option(
                        "straight",
                        "Push straight through the growth toward it",
                        "You pushed directly through the growth, disturbing your cover.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "distance",
                    "A route back to shelter",
                    "The rabbit has an open route back to deeper cover. You can shorten the chase by getting closer before it starts running.",
                    option(
                        "close",
                        "Creep closer and leave yourself room to spring",
                        "You closed the distance quietly and left room for your spring.",
                        changes={"approach": 2, "judgment": 1},
                    ),
                    option(
                        "flush",
                        "Startle it now and rely on a long chase",
                        "You startled the rabbit while there was still a long gap to close.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "intercept",
                    "Commit to the interception",
                    "The rabbit bolts for deeper cover. Your approach determines how much ground remains between you.",
                    option(
                        "cutoff",
                        "Run across its route to shelter",
                        "You aimed across the rabbit’s route instead of following directly behind.",
                        check=catch(
                            "intercept_rabbit",
                            "rabbit",
                            "HUNTER",
                            0.49,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "follow",
                        "Follow directly behind and try to gain on it",
                        "You followed directly behind the rabbit and tried to gain ground.",
                        check=catch(
                            "intercept_rabbit", "rabbit", "HUNTER", 0.29, "approach"
                        ),
                    ),
                ),
                stage(
                    "return",
                    "Explain the hunt",
                    "“Which way was the wind blowing?” asks {assessor}. “Show me where you thought the rabbit would run.”",
                    option(
                        "honest",
                        "Show where you ran and how the chase ended",
                        "You told the story of the hunt just as it happened.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "boast",
                        "Make the chase sound more daring",
                        "You made the chase sound much more daring than it was.",
                        changes={"judgment": -3, "false_report": 1},
                    ),
                ),
            ],
        ),
        "grass_scent": dict(
            title="Notice what the grass conceals",
            kind="final",
            requires=("rabbit", "grass_cover", "steady_ground"),
            success=("grass_rabbit",),
            minimum_judgment=1,
            briefing="“Looks empty, doesn’t it?” says {assessor}, looking over the grass at {site}. “Close your eyes a moment. What can you smell?”",
            goal="Pick up a rabbit’s scent, follow it quietly and make the catch. Tell your assessor what gave the rabbit away.",
            verdict="You located concealed prey, followed its trail and demonstrated a controlled catch.",
            practice_advice="Practise pausing to test the air and checking the sheltered edges of grass before walking past.",
            stages=[
                stage(
                    "search",
                    "The ground looks empty",
                    "You have not seen prey along this part of the assigned route. Patches of grass could hide an animal from view.",
                    option(
                        "nose",
                        "Slow down and test the air beside the grass",
                        "You slowed down and used scent to search beside the grass.",
                        changes={"observation": 2, "judgment": 1},
                    ),
                    option(
                        "eyes",
                        "Keep walking and watch for visible movement",
                        "You kept walking while relying on visible movement.",
                        changes={"observation": -2},
                    ),
                ),
                stage(
                    "scent",
                    "Separate a trail from the background",
                    "The breeze passes across the grass. Your assessor is watching from a distance; deciding whether a trail is worth following is your task.",
                    option(
                        "sample",
                        "Pause and compare the scent from several positions",
                        "You compared the scent from several positions.",
                        check=dict(
                            catch("grass_trail", None, "SENSE", 0.55, "observation"),
                            food=False,
                            success_text="You pick out a fresh rabbit trail leading into the grass.",
                            failure_text="You do not identify a fresh trail before the search must move on.",
                        ),
                    ),
                    option(
                        "glance",
                        "Take one quick sniff and move on",
                        "You took one quick sniff without checking where the breeze came from.",
                        check=dict(
                            catch("grass_trail", None, "SENSE", 0.27, "observation"),
                            food=False,
                            success_text="The breeze happens to carry a fresh rabbit scent clearly enough for you to follow.",
                            failure_text="You move on without identifying a fresh prey trail.",
                        ),
                    ),
                ),
                stage(
                    "approach",
                    "Follow the trail you found",
                    "The scent leads to a rabbit feeding beside the grass. You have room for a quiet approach across its escape line.",
                    option(
                        "quiet",
                        "Settle your paws and approach across its route to shelter",
                        "You approached quietly across the rabbit’s route to shelter.",
                        check=catch(
                            "grass_rabbit",
                            "rabbit",
                            "HUNTER",
                            0.57,
                            "observation",
                            "judgment",
                        ),
                    ),
                    option(
                        "rush",
                        "Run at the first movement in the grass",
                        "You ran at the first movement instead of settling your approach.",
                        check=catch(
                            "grass_rabbit", "rabbit", "HUNTER", 0.33, "judgment"
                        ),
                    ),
                    when=dict(check="grass_trail", success=True),
                ),
                stage(
                    "account",
                    "Review what you found",
                    "“What did you smell in the grass?” asks {assessor}. “Did it lead you to anything?”",
                    option(
                        "truth",
                        "Describe what you found and what you missed",
                        "You pointed out where you’d searched the grass and admitted what you might have missed.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "invent",
                        "Make up a second scent trail",
                        "You made up a second scent trail.",
                        changes={"judgment": -3, "false_report": 1},
                    ),
                ),
            ],
        ),
        "quiet_mouse": dict(
            title="Keep your paws quiet",
            kind="final",
            requires=("mouse", "woodland", "steady_ground"),
            success=("quiet_mouse",),
            minimum_judgment=1,
            briefing="At {site}, {assessor} sets a paw down beside yours. “A mouse can feel you coming long before it sees you.”",
            goal="Find a mouse. Shift your weight slowly as you stalk, then pounce without losing your balance.",
            verdict="Your quiet stalk and catch demonstrate that you can turn a detected trail into food for the Clan.",
            practice_advice="Practise transferring your weight slowly, keeping your tail still and checking where the next paw will land.",
            stages=[
                stage(
                    "trail",
                    "A mouse beneath the growth",
                    "A mouse moves near {cover}. You can hear its small movements, but it has not yet emerged into the open.",
                    option(
                        "wait",
                        "Listen for its direction before moving",
                        "You listened for the mouse’s direction before starting the stalk.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "push",
                        "Push toward the movement straight away",
                        "You moved straight toward the sound without checking the approach.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "weight",
                    "Every pawstep matters",
                    "There is a short stretch between you and the mouse. A heavy step or disturbed twig could warn it before your pounce.",
                    option(
                        "light",
                        "Keep your weight back and place each paw slowly",
                        "You kept your weight balanced and placed each paw slowly.",
                        changes={"approach": 2},
                    ),
                    option(
                        "fast",
                        "Pad forward quickly while it is occupied",
                        "You padded forward quickly instead of settling each step.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "catch",
                    "The mouse moves toward shelter",
                    "The mouse is within pouncing distance, with thicker cover behind it. Set your stance before committing.",
                    option(
                        "balanced",
                        "Pounce with your hind paws balanced beneath you",
                        "You used a balanced pounce across the mouse’s route to cover.",
                        check=catch(
                            "quiet_mouse",
                            "mouse",
                            "HUNTER",
                            0.52,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "lunge",
                        "Reach forward before bringing your hind paws beneath you",
                        "You reached forward before settling your hind paws.",
                        check=catch("quiet_mouse", "mouse", "HUNTER", 0.31, "approach"),
                    ),
                ),
                stage(
                    "review",
                    "How close did you get?",
                    "“Finding the mouse is one thing,” says {assessor}. “How close could you get without being heard?”",
                    option(
                        "account",
                        "Describe the stalk and ask for a tip",
                        "You described the stalk and asked what you could improve.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "dismiss",
                        "“I found the mouse. Isn’t that enough?”",
                        "You insisted that finding the mouse should be enough.",
                        changes={"judgment": -2},
                    ),
                ),
            ],
        ),
        "land_prey_test": dict(
            title="Hunt on the bank",
            kind="final",
            requires=("vole", "woodland", "fish", "steady_ground"),
            minimum_checks=2,
            minimum_judgment=1,
            briefing="“Leave the fish for another day,” says {assessor} at {site}. “A vole on the bank suits me just fine.”",
            goal="Make two catches on dry ground by yourself. Tell your assessor how you caught them.",
            verdict="Both catches were made on land and demonstrate the assigned technique.",
            practice_advice="Practise quiet approaches on land. The task is reliable hunting, not finding the most impressive prey.",
            stages=[
                stage(
                    "task",
                    "Understand what is being tested",
                    "The agreed task is two land catches. The nearby water offers familiar fishing, but it does not replace this part of your training.",
                    option(
                        "clarify",
                        "Confirm that a vole caught on the bank counts",
                        "You confirmed that prey caught on dry ground meets the task.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "impress",
                        "Plan to look for the most impressive catch instead",
                        "You focused on an impressive result rather than the agreed technique.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "first",
                    "A vole beside low cover",
                    "A vole is moving on dry ground near {cover}. You can approach without entering the water.",
                    option(
                        "stalk",
                        "Use cover and a balanced pounce",
                        "You used cover and a balanced pounce for the first vole.",
                        check=catch(
                            "bank_vole_first", "vole", "HUNTER", 0.61, "judgment"
                        ),
                    ),
                    option(
                        "rush",
                        "Try a quick pounce without settling",
                        "You tried the first pounce before settling your stance.",
                        check=catch(
                            "bank_vole_first", "vole", "HUNTER", 0.35, "judgment"
                        ),
                    ),
                ),
                stage(
                    "second",
                    "Search the next part of the bank",
                    "Farther along the agreed route, you find another vole trail. This is a separate opportunity for a second land catch.",
                    option(
                        "quiet",
                        "Follow the trail quietly and wait for an opening",
                        "You followed the second trail quietly before pouncing.",
                        check=catch(
                            "bank_vole_second", "vole", "HUNTER", 0.61, "judgment"
                        ),
                    ),
                    option(
                        "showy",
                        "Choose a longer, more exposed pounce",
                        "You chose a more exposed pounce for the second attempt.",
                        check=catch(
                            "bank_vole_second", "vole", "HUNTER", 0.34, "judgment"
                        ),
                    ),
                ),
                stage(
                    "report",
                    "Along the bank",
                    "“Where did you try first?” {assessor} asks. “Which spot was better for hunting?”",
                    option(
                        "account",
                        "Point out each spot and describe the hunt",
                        "You pointed out each spot and explained how you’d hunted there.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "dismiss",
                        "Just show what you brought back",
                        "You showed the result without explaining how you attempted the catches.",
                        changes={"judgment": -2},
                    ),
                ),
            ],
        ),
        "bank_squirrel": dict(
            title="Keep the land hunt within reach",
            kind="final",
            requires=("squirrel", "woodland", "fish", "steady_ground"),
            success=("bank_squirrel",),
            minimum_judgment=1,
            briefing="“Keep all four paws on the bank,” {assessor} tells you beside the water at {site}. “Once a squirrel’s up a tree, let it go.”",
            goal="Catch a squirrel on the ground. Only take credit for your own catch.",
            verdict="Your own grounded catch and accurate account meet the agreed land-hunting task.",
            practice_advice="Practise intercepting a squirrel before it reaches the trunk. A near catch is useful practice, but does not bring home prey.",
            stages=[
                stage(
                    "route",
                    "A tempting route into the branches",
                    "A squirrel feeds near a tree beside the water. Low branches offer another route, but your assessment is a land hunt and the bank gives you room to approach.",
                    option(
                        "ground",
                        "Study the route between the squirrel and the trunk",
                        "You studied the squirrel’s ground-level route to the trunk.",
                        changes={"approach": 1, "judgment": 1},
                    ),
                    option(
                        "branch",
                        "Move toward the branches for a showier catch",
                        "You moved toward a branch route. {assessor} reminded you to keep this exercise on firm ground before you climbed.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "approach",
                    "Use the safe opening",
                    "The squirrel remains on the ground near the trunk. You can work across its escape line or try to close the whole gap at once.",
                    option(
                        "intercept",
                        "Approach across its route to the tree",
                        "You approached across the squirrel’s route to the tree.",
                        changes={"approach": 2},
                    ),
                    option(
                        "direct",
                        "Move directly at it from the open bank",
                        "You moved directly at the squirrel from the open bank.",
                        changes={"approach": -2},
                    ),
                ),
                stage(
                    "catch",
                    "Make your own attempt",
                    "The squirrel lifts its head. Your next movement will decide whether it reaches the trunk before your paws close.",
                    option(
                        "balanced",
                        "Settle your stance and intercept it on the ground",
                        "You settled your stance and attempted a ground-level interception.",
                        check=catch(
                            "bank_squirrel",
                            "squirrel",
                            "HUNTER",
                            0.53,
                            "approach",
                            "judgment",
                        ),
                    ),
                    option(
                        "reach",
                        "Stretch forward and try to snatch it",
                        "You stretched forward before settling your stance.",
                        check=catch(
                            "bank_squirrel", "squirrel", "HUNTER", 0.30, "approach"
                        ),
                    ),
                ),
                stage(
                    "return",
                    "Who caught what?",
                    "“Which way did you go when the squirrel moved?” asks {assessor}. “Did you get there in time?”",
                    option(
                        "honest",
                        "Tell the truth about the chase",
                        "You told the truth about the chase.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "excuse",
                        "“It was a hard catch. Trying should count!”",
                        "You insisted that trying such a hard catch should count.",
                        changes={"judgment": -2},
                    ),
                ),
            ],
        ),
    }
