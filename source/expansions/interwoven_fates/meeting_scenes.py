def reply(key, label, text, **effects):
    return dict(id=key, label=label, text=text, effects=effects)


def scene(key, prompt, *replies, requires=()):
    return dict(id=key, prompt=prompt, replies=replies, requires=requires)


SCENES = (
    scene(
        "quiet_company",
        "{partner} settles a comfortable distance from you. “We do not have to spend the whole visit talking.”",
        reply(
            "stay",
            "Stay and enjoy the quiet",
            "You settle beside {partner}, letting the quiet be comfortable rather than filling it with questions.",
            comfort=4,
            trust=2,
        ),
        reply(
            "ask",
            "Ask what they would like to talk about",
            "You ask {partner} to choose the conversation. “Something ordinary, for once,” comes the answer.",
            like=3,
            respect=2,
        ),
    ),
    scene(
        "future",
        "“What would you like to do next season?” {partner} asks. The question gives you room to answer without accounting for every part of your life.",
        reply(
            "share",
            "Share one of your hopes",
            "You talk about what you would like the coming season to bring. {partner} listens without turning it into a promise.",
            trust=3,
            comfort=2,
        ),
        reply(
            "return",
            "Ask about their hopes first",
            "You return the question. {partner} thinks before answering that they would like more chances to choose how they spend their time.",
            like=3,
            respect=2,
        ),
    ),
    scene(
        "boundary",
        "{partner} stops on their own side of the boundary. “We can talk from here. There is no need to give anyone a reason to chase us off.”",
        reply(
            "respect",
            "Keep the boundary between you",
            "You respect {partner}’s caution and speak across the boundary. The visit stays friendly without becoming a trespass.",
            respect=4,
            trust=2,
        ),
        reply(
            "tease",
            "Lightly tease them, then stay on your side",
            "You make a gentle joke about the careful distance, then keep to your own side. {partner} answers with a brief, amused look.",
            like=3,
            comfort=1,
        ),
        requires=("border",),
    ),
    scene(
        "rain",
        "The ground is wet. {partner} picks a firmer place to sit. “Careful there—the mud is deeper than it looks.”",
        reply(
            "near",
            "Find a dry place together",
            "You find a firmer patch near {partner}. Neither of you manages to keep completely out of the mud, and the effort turns into a shared laugh.",
            comfort=3,
            like=3,
        ),
        reply(
            "short",
            "Keep the visit short and arrange a better time",
            "You agree to meet when the ground is drier rather than stand in the mud for long. {partner} appreciates having an easy way to leave.",
            respect=3,
            trust=2,
        ),
        requires=("wet",),
    ),
    scene(
        "cold",
        "{partner} shifts their paws against the cold ground. “I am glad to see you, but I should not stay until I go stiff.”",
        reply(
            "brief",
            "Make the short visit count",
            "You keep the conversation close and unhurried, then part before the cold becomes miserable.",
            comfort=3,
            respect=3,
        ),
        reply(
            "walk",
            "Suggest walking on your respective sides",
            "You keep moving along your side of the boundary while {partner} follows along theirs. Talking is easier when your paws keep warm.",
            like=3,
            trust=2,
        ),
        requires=("cold", "border"),
    ),
    scene(
        "night",
        "In the darkness, {partner} waits until you are close before speaking. “There you are. I did not want to call your name across the territory.”",
        reply(
            "thank",
            "Thank them for being careful",
            "You thank {partner} for keeping the visit discreet. You agree that caution need not mean distrusting each other.",
            trust=4,
            respect=2,
        ),
        reply(
            "ordinary",
            "Bring the conversation back to ordinary things",
            "You ask how {partner} is doing, leaving the tension of arriving behind. Their shoulders begin to relax.",
            comfort=4,
            like=2,
        ),
        requires=("night",),
    ),
    scene(
        "healer",
        "“I am off duty for a little while,” {partner} says. “I would rather be company than everyone’s medicine cat tonight.”",
        reply(
            "company",
            "Let them have a visit without requests",
            "You ask nothing of {partner} beyond their company. “Thank you,” they say, sounding less guarded.",
            comfort=4,
            trust=3,
        ),
        reply(
            "listen",
            "Offer to listen without pressing for patient details",
            "You offer to listen if {partner} wants to talk, making it clear that other cats’ private conditions need not be part of the conversation.",
            respect=4,
            trust=2,
        ),
        requires=("healer",),
    ),
    scene(
        "official",
        "{partner} lets out a long breath. “I can spend a little while here without giving an order, can I?”",
        reply(
            "equal",
            "Treat the visit as a meeting between equals",
            "You answer {partner} as a friend rather than an office holder. Neither of you has to direct the other’s evening.",
            comfort=4,
            trust=2,
        ),
        reply(
            "space",
            "Give them room to choose the conversation",
            "You let {partner} decide how much they want to say. The pause feels like relief rather than an awkward silence.",
            respect=3,
            comfort=3,
        ),
        requires=("official",),
    ),
    scene(
        "apprentice",
        "“I get tired of being measured against what I have not learned yet,” {partner} admits. “Sometimes I would like a conversation that is not a lesson.”",
        reply(
            "friend",
            "Talk as friends instead of comparing progress",
            "You leave assessments out of the visit and ask what {partner} enjoys. Their answer comes more readily than a report on their training.",
            comfort=4,
            like=3,
        ),
        reply(
            "encourage",
            "Offer encouragement without promising an easy graduation",
            "You tell {partner} that having more to learn does not make the work already done worthless. They listen, then nod.",
            trust=3,
            respect=2,
        ),
        requires=("apprentice",),
    ),
    scene(
        "awkward",
        "{partner} hesitates before settling. “I wanted to come. I was not sure whether we would spend the whole visit arguing.”",
        reply(
            "hear",
            "Give them time to speak first",
            "You let {partner} finish their thoughts without interrupting. The visit does not solve everything, but it does not become another argument.",
            trust=3,
            comfort=2,
        ),
        reply(
            "honest",
            "Say you would rather begin carefully",
            "You admit that a careful, short conversation may be better than pretending everything feels easy. {partner} agrees to try.",
            respect=3,
            trust=2,
        ),
        requires=("strained",),
    ),
    scene(
        "familiar",
        "{partner} recognizes you before you speak and shifts to leave you a place nearby. “I was hoping you would have time.”",
        reply(
            "settle",
            "Settle into the offered space",
            "You take the space {partner} leaves for you, close enough for an easy conversation without assuming more than was offered.",
            comfort=4,
            like=2,
        ),
        reply(
            "ask",
            "Ask what made them want company",
            "You ask {partner} what they would like from the visit. “Just this,” they reply. “Someone who chose to come.”",
            trust=3,
            comfort=3,
        ),
        requires=("comfortable",),
    ),
    scene(
        "different_clans",
        "“We do not have to agree about everything our Clans do,” {partner} says. “I would like to know what you think, though.”",
        reply(
            "explain",
            "Explain your own view without speaking for everyone",
            "You explain your view while making it clear that it belongs to you. {partner} answers in the same spirit.",
            respect=4,
            trust=2,
        ),
        reply(
            "question",
            "Ask how they see it before answering",
            "You ask a question instead of assuming what {partner} believes. The conversation becomes more thoughtful and less defensive.",
            trust=3,
            respect=3,
        ),
    ),
    scene(
        "mates",
        "{partner} steps closer, then pauses to let you decide whether you want the closeness. “I missed having time with you.”",
        reply(
            "affection",
            "Touch noses and stay close",
            "You touch noses with {partner} and settle close together. For this visit, affection does not have to compete with everyone else’s demands.",
            like=3,
            comfort=4,
            romance=3,
        ),
        reply(
            "talk",
            "Ask for conversation and company tonight",
            "You tell {partner} that you would like to talk and have their company. They accept the boundary and stay with you.",
            comfort=4,
            trust=3,
        ),
        requires=("mates",),
    ),
    scene(
        "privacy",
        "“I would rather this stay between us,” {partner} says. “Being private does not mean there has to be anything shameful about it.”",
        reply(
            "promise",
            "Agree to keep this conversation private",
            "You agree to keep the visit private. {partner} seems more at ease knowing that the choice is shared.",
            trust=4,
            comfort=2,
        ),
        reply(
            "boundaries",
            "Discuss what each of you is comfortable sharing",
            "You and {partner} talk about the difference between a confidence and a secret someone else has a right to know. You agree to ask before sharing this conversation.",
            respect=3,
            trust=3,
        ),
    ),
)


def eligible(context):
    return [row for row in SCENES if all(context.get(key) for key in row["requires"])]
