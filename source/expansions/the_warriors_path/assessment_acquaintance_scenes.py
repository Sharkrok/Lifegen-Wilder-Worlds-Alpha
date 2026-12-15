CASE = "progress_acquaintance"


def scenes(option, stage, catch):
    return {
        CASE: dict(
            title="Keep your own hunting route",
            kind="progress",
            observer=False,
            requires=("mouse", "known_contact"),
            success=("route_mouse",),
            actions=True,
            briefing="{assessor} assigns you a route through {site} and an agreed return point. "
            "Work independently, keep track of any prey you leave for collection, and give an accurate account afterward.",
            goal="Make an independent hunting attempt, return along the agreed route and explain your actual work.",
            verdict="Your hunt and account identify what to practise next. This is a progress check, not a final assessment.",
            progress_goals=dict(
                route_instructions="following the agreed route and giving a clear account of interruptions"
            ),
            stages=[
                stage(
                    "route",
                    "Your own route",
                    "{assessor} explains the route and return point. They will check parts of your work from a distance.",
                    option(
                        "confirm",
                        "Confirm the route and return point",
                        "You checked the assigned route and where to meet afterward.",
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
                    "A mouse moves near {cover}. Settle your weight and check the breeze before the approach.",
                    option(
                        "quiet",
                        "Keep your paws light and approach downwind",
                        "You kept your paws light and used the breeze for your approach.",
                        changes={"approach": 2},
                    ),
                    option(
                        "hurry",
                        "Hurry through the cover",
                        "You hurried through the cover before settling your stance.",
                        changes={"approach": -1},
                    ),
                ),
                stage(
                    "catch",
                    "Choose the pounce",
                    "The mouse pauses within reach. Choose your own moment to spring.",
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
                    "You can leave the caught mouse at a sheltered spot on your return route, or carry it as you continue.",
                    option(
                        "cache",
                        "Mark the storage place and return for it later",
                        "You left the mouse at a sheltered storage place on the agreed route.",
                        changes={"cached_mouse": 1},
                    ),
                    option(
                        "carry",
                        "Keep the mouse with you",
                        "You kept the caught mouse with you.",
                    ),
                    when=dict(check="route_mouse", success=True),
                ),
                stage(
                    "acquaintance",
                    "Movement beside the route",
                    "You recognise {visitor} near the edge of your route. You still have your assigned work to finish.",
                    option(
                        "greet",
                        "Greet them and explain that you are training",
                        "You greeted {visitor} and explained that you were on an assigned training hunt.",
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
                    "{visitor} asks how your training is going. You can share a little, ask about their news, or keep the conversation short.",
                    option(
                        "share",
                        "Tell them a little about your training",
                        "You chose to tell {visitor} a little about your training.",
                        changes={"contact_share": 1},
                    ),
                    option(
                        "news",
                        "Ask whether they have any news to share",
                        "You asked {visitor} whether they had any news to share.",
                    ),
                    option(
                        "leave",
                        "Keep it brief and return to work",
                        "You kept the greeting brief and returned to your work.",
                    ),
                    when=dict(evidence="contact_greeted", minimum=1),
                ),
                stage(
                    "training_reply",
                    "What you choose to tell them",
                    "{visitor} waits to hear how you feel about your life in the Clan.",
                    option(
                        "settling",
                        "Say that you are finding your place",
                        "You told {visitor} that you were finding your place in the Clan.",
                    ),
                    option(
                        "difficult",
                        "Admit that training has been difficult",
                        "You admitted to {visitor} that training had been difficult.",
                    ),
                    option(
                        "private",
                        "Keep your feelings private and return to work",
                        "You kept your feelings private and returned to your work.",
                    ),
                    when=dict(evidence="contact_share", minimum=1),
                ),
                stage(
                    "confidence",
                    "Something personal",
                    "{visitor} asks whether you are comfortable hearing something personal.",
                    option(
                        "promise",
                        "Promise to keep it between you",
                        "You promised to keep {visitor}’s confidence between you.",
                    ),
                    option(
                        "listen",
                        "Listen if they want to tell you",
                        "You left the choice to share with {visitor}.",
                    ),
                    option(
                        "decline",
                        "Suggest talking another time",
                        "You suggested talking another time.",
                    ),
                    when=dict(evidence="contact_private_offer", minimum=1),
                ),
                stage(
                    "news_reply",
                    "Your response",
                    "You have heard what {visitor} chose to share. There is time for a reply before you return to the hunt.",
                    option(
                        "source",
                        "Ask how they know",
                        "You asked {visitor} how they knew.",
                    ),
                    option(
                        "thanks",
                        "Thank them for telling you",
                        "You thanked {visitor} for telling you.",
                    ),
                    option(
                        "space",
                        "Let them know you need to get back to work",
                        "You explained that you needed to get back to your assigned hunt.",
                    ),
                    when=dict(evidence="contact_news", minimum=1),
                ),
                stage(
                    "refocus",
                    "Return to the task",
                    "The agreed route still leads back to your assessor. Check your surroundings before continuing.",
                    option(
                        "reset",
                        "Take a breath and check the route again",
                        "You reset your attention and checked the return route.",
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
                    "The storage place",
                    "Your return route passes the sheltered spot where you left the mouse.",
                    option(
                        "collect",
                        "Collect the mouse before returning",
                        "You collected the mouse from its recorded storage place.",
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
                    "Explain the interruption",
                    "{assessor} asks how the route went and whether anything interrupted your work.",
                    option(
                        "name",
                        "Name your acquaintance; keep their personal news private",
                        "You named the acquaintance you had spoken with, without repeating their personal news.",
                    ),
                    option(
                        "private",
                        "Explain the stop without naming your acquaintance",
                        "You explained the stop without naming your acquaintance.",
                    ),
                    option(
                        "deny",
                        "Say that you did not stop to talk",
                        "You said that you had not stopped to talk.",
                    ),
                    when=dict(evidence="contact_greeted", minimum=1),
                ),
                stage(
                    "review",
                    "Discuss the actual hunt",
                    "{assessor} reviews the hunting attempt and what you brought back. You can ask for a useful next practice goal.",
                    option(
                        "specific",
                        "Discuss your approach and the next lesson",
                        "You discussed the actual approach and agreed on a next practice goal.",
                        changes={"feedback": 1},
                    ),
                    option(
                        "short",
                        "Give a short account and leave the feedback there",
                        "You gave a short account without discussing a next practice step.",
                        changes={"feedback": -1},
                    ),
                ),
            ],
        )
    }
