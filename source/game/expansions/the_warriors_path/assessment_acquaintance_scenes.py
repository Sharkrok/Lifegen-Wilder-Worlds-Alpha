CASE = "progress_acquaintance"


def scenes(option, stage, catch):
    return {
        CASE: dict(
            title="A hunt on your own",
            kind="progress",
            observer=False,
            requires=("mouse", "known_contact"),
            success=("route_mouse",),
            actions=True,
            briefing="{assessor} walks with you as far as {site}. “Remember where we’re meeting. I’ll want to hear all about your hunt.”",
            goal="Hunt on your own, remember where you left any prey and follow the agreed path back.",
            verdict="“Tell me how it went,” says {assessor}. “We’ve got time to practice before your final assessment.”",
            progress_goals=dict(
                route_instructions="sticking to the trail and explaining any stops along the way"
            ),
            stages=[
                stage(
                    "route",
                    "Your own route",
                    "“We’ll meet back here,” {assessor} says. “I’ll hang back far enough that the prey won’t scent me.”",
                    option(
                        "confirm",
                        "Go over the trail together",
                        "You made sure you knew the way back.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "rush",
                        "Set off before checking the whole route",
                        "You set off before checking the whole route.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "approach",
                    "A mouse among the low cover",
                    "A mouse rustles near {cover}. You feel a faint breeze against your whiskers.",
                    option(
                        "quiet",
                        "Keep your paws light and approach downwind",
                        "You kept your paws light and used the breeze for your approach.",
                        changes={"approach": 2},
                    ),
                    option(
                        "hurry",
                        "Hurry through the cover",
                        "You pushed through the cover a little too quickly.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "catch",
                    "Choose the pounce",
                    "The mouse sits up. Its nose twitches. One leap should do it.",
                    option(
                        "balanced",
                        "Wait for a balanced pounce",
                        "You waited for a balanced pounce.",
                        check=catch("route_mouse", "mouse", "HUNTER", 0.56, "approach"),
                    ),
                    option(
                        "reach",
                        "Stretch forward before settling your paws",
                        "You reached before settling your paws.",
                        check=catch("route_mouse", "mouse", "HUNTER", 0.34, "approach"),
                    ),
                ),
                stage(
                    "store_mouse",
                    "Keep track of the catch",
                    "You’ll pass this way again. There’s a good spot here to hide your mouse.",
                    option(
                        "cache",
                        "Hide the mouse here for later",
                        "You tucked the mouse out of sight and marked the spot.",
                        changes={"cached_mouse": 1},
                    ),
                    option(
                        "carry",
                        "Carry it with you",
                        "You carried the mouse along.",
                    ),
                    when=dict(check="route_mouse", success=True),
                ),
                stage(
                    "acquaintance",
                    "A flick of a tail",
                    "You’d know that tail anywhere. It’s {visitor}! There’s still a stretch of trail ahead of you.",
                    option(
                        "greet",
                        "“Hey! I’m out here practicing my hunting.”",
                        "You told {visitor} you were out practicing your hunting.",
                        changes={"contact_greeted": 1},
                    ),
                    option(
                        "continue",
                        "Keep to your hunting route",
                        "You kept to your hunting route.",
                    ),
                ),
                stage(
                    "conversation",
                    "A familiar face",
                    "“Look at you, out hunting on your own!” {visitor} purrs.",
                    option(
                        "share",
                        "Tell them about practice",
                        "You paused beside {visitor}.",
                        changes={"contact_share": 1},
                    ),
                    option(
                        "news",
                        "“What’s new with you?”",
                        "“What’s new with you?” you ask.",
                    ),
                    option(
                        "leave",
                        "“I’d better get back to hunting.”",
                        "You kept the greeting brief and returned to your work.",
                    ),
                    when=dict(evidence="contact_greeted", minimum=1),
                ),
                stage(
                    "training_reply",
                    "Life in the Clan",
                    "“So, how do you like Clan life?” {visitor} asks.",
                    option(
                        "settling",
                        "“I’m starting to feel at home.”",
                        "“I’m starting to feel at home,” you tell {visitor}.",
                    ),
                    option(
                        "difficult",
                        "“It’s harder than I thought it’d be.”",
                        "“It’s harder than I thought it’d be,” you admit.",
                    ),
                    option(
                        "private",
                        "“It’s a long story. I should get going.”",
                        "You waved your tail in farewell and went back to hunting.",
                    ),
                    when=dict(evidence="contact_share", minimum=1),
                ),
                stage(
                    "confidence",
                    "Something personal",
                    "{visitor} lowers their voice. “Can I tell you something? Just between us?”",
                    option(
                        "promise",
                        "“I won’t tell a soul.”",
                        "“I won’t tell a soul,” you promise.",
                    ),
                    option(
                        "listen",
                        "“I’m listening, if you want to tell me.”",
                        "“I’m listening,” you murmur.",
                    ),
                    option(
                        "decline",
                        "“Can we talk later?”",
                        "You suggested talking another time.",
                    ),
                    when=dict(evidence="contact_private_offer", minimum=1),
                ),
                stage(
                    "news_reply",
                    "Your response",
                    "{visitor} glances down the trail. You have time for a few more words.",
                    option(
                        "source",
                        "“How did you find out?”",
                        "“How did you find out?” you ask.",
                    ),
                    option(
                        "thanks",
                        "“I’m glad you told me.”",
                        "You thanked {visitor} for telling you.",
                    ),
                    option(
                        "space",
                        "“I’d better get back before I’m missed.”",
                        "You said goodbye and turned back to the trail.",
                    ),
                    when=dict(evidence="contact_news", minimum=1),
                ),
                stage(
                    "refocus",
                    "Return to the task",
                    "It’s time to meet {assessor}. A tangle of scents crosses your trail.",
                    option(
                        "reset",
                        "Take a breath and check the route again",
                        "You stopped to pick out the right trail.",
                        changes={"judgment": 1},
                    ),
                    option(
                        "drift",
                        "Let your attention wander as you walk",
                        "You let your attention wander instead of checking the route.",
                        changes={"judgment": -1},
                    ),
                ),
                stage(
                    "collect_mouse",
                    "Your hidden catch",
                    "There’s the spot where you hid the mouse.",
                    option(
                        "collect",
                        "Collect the mouse before returning",
                        "You picked up the mouse you’d hidden on the way out.",
                    ),
                    option(
                        "leave",
                        "Return without collecting it",
                        "You returned without collecting the mouse left on the route.",
                    ),
                    when=dict(
                        check="route_mouse",
                        success=True,
                        evidence="cached_mouse",
                        minimum=1,
                    ),
                ),
                stage(
                    "contact_report",
                    "Back at the meeting place",
                    "“How was the trail?” asks {assessor}. “Anything hold you up?”",
                    option(
                        "name",
                        "Tell them who you met",
                        "You said who you’d stopped to talk to and kept the rest between you.",
                    ),
                    option(
                        "private",
                        "Mention the stop but leave out the name",
                        "You explained the stop without naming your acquaintance.",
                    ),
                    option(
                        "deny",
                        "“I didn’t stop to talk to anyone.”",
                        "You said that you had not stopped to talk.",
                    ),
                    when=dict(evidence="contact_greeted", minimum=1),
                ),
                stage(
                    "review",
                    "Back to the hunt",
                    "“Let’s go back to the mouse,” says {assessor}. “Is there a part you’d like to try again?”",
                    option(
                        "specific",
                        "Talk about the stalk and ask for another lesson",
                        "You talked through the stalk and settled on something to try next time.",
                        changes={"feedback": 1},
                    ),
                    option(
                        "short",
                        "Sum it up and leave it there",
                        "You kept it short and left the next lesson for another day.",
                        changes={"feedback": -1},
                    ),
                ),
            ],
        )
    }
