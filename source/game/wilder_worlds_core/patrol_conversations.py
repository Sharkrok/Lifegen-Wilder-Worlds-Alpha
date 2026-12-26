"""Small decisions that grow out of a patrol you actually shared."""

import re
from typing import NamedTuple

from dialogue.voices import temperament


class Question(NamedTuple):
    label: str
    conversation: str
    # Each speaker asks the follow-up in their own way.
    quiet: str
    blunt: str
    wry: str
    plain: str
    first: tuple[str, str]
    second: tuple[str, str]


QUESTIONS = {
    "mouse": Question(
        "Compare stalking steps",
        "You ask {name} to shut their eyes. You barely shift your weight before one ear flicks your way. “I felt that through my paws. A mouse would freeze the instant it felt that.”",
        "Would you close your eyes for me? I want to see if you can feel me coming.",
        "Your turn to close your eyes. This time I’ll do the stalking.",
        "You can be the mouse this time. Try to look delicious.",
        "I think I know how to keep my paws light. Will you listen?",
        ("Test each pawstep", "You feel a faint thud under one paw. {name} tries again, keeping more weight on their haunches. This time a whisker brushes your cheek before you stir."),
        ("Try it on dry leaves", "You nudge a brittle leaf into the way. {name} steps over it, only to catch it with their tail. You both jump at the crackle."),
    ),
    "squirrel": Question(
        "Practice hunting as a pair",
        "You draw a circle in the dust for a tree trunk. “A squirrel can keep that trunk between us all day,” {name} says. “Unless one of us stays put.”",
        "Would you wait on the far side? I’d like to try moving first.",
        "Moving too soon would ruin it. Let’s try that squirrel trick again.",
        "I’ve been running round a tree in my head. Give me a paw before I get dizzy?",
        "What if one of us creeps round the trunk while the other keeps still?",
        ("Wait for a tail flick", "You hold still as {name} circles the imaginary trunk. Only when their tail flicks do you take a step. This time you both reach the same spot."),
        ("Switch places", "You creep around the circle. {name} moves at the rustle of your paws. “There goes our squirrel,” you murmur. You agree to wait for a nod next time."),
    ),
    "bird": Question(
        "Talk about stalking birds",
        "You trace a bird’s hopping tracks in the dust. “I freeze when it looks up,” {name} says. “By the time I see its wings open, I’ve missed my chance.”",
        "I think I know what gives me away when I stalk a bird. Can I show you?",
        "Your shadow can reach a bird before you do. Which side would you stalk from?",
        "If I were a thrush, I’d have flown off by now. Want to know why?",
        "When you stalk a bird, do you ever watch where your shadow falls?",
        ("Work out where to crouch", "You draw the sun on one side of the tracks and put your paw on the other. “There,” {name} agrees. “Your shadow falls behind you.”"),
        ("Let them play the bird", "You creep forward. {name} springs up with a terrible squawk. Heads turn across camp, and you tuck your nose into your chest to hide a grin."),
    ),
    "scent": Question(
        "Weigh a doubtful scent",
        "You ask how far a strange scent has to reach before it means trouble. {name} sniffs your shoulder. “I could carry your scent halfway across the border now. Would that put you there?”",
        "I’d hate to start a fight over a wisp of scent. What would you tell the next patrol?",
        "One strange scent and every cat wants claws out. What proof would you ask for?",
        "Do we chase every breeze that smells of another Clan? Where would you draw the line?",
        "I keep thinking about that border question. When would you warn the next patrol?",
        ("Ask for a trail first", "You draw a line through the dust. “If the scent leads away from the border, I want to know where it goes.” {name} adds a second line. “And whether it goes back.”"),
        ("Pass on the uncertainty", "“I’d tell them what I smelled and let them use their own noses,” you say. {name} nods. “Before some cat turns one scent into a whole patrol.”"),
    ),
    "quarry": Question(
        "Debate a chase at the border",
        "“Suppose you’ve nearly caught a rabbit,” you begin. {name} guesses the rest. “And it bolts over the border? I hope you’ve got better luck stopping than I have.”",
        "Would you believe a stranger who said they only crossed by mistake?",
        "A cat chases prey onto our side. Do you hear them out or send them back?",
        "Would you believe a trespasser who blamed a rabbit? I’d want to question the rabbit.",
        "What if it were their hunter on our side? Would you let them explain?",
        ("Hear the hunter out", "You explain that you’d check for the rabbit’s trail while the hunter spoke. “With my luck,” {name} murmurs, “the rabbit would sit there watching us argue.”"),
        ("Escort them back first", "“We can talk with our paws on our own sides.” {name} places a twig between you. For the rest of the debate neither of you so much as puts a whisker over it."),
    ),
    "lesson": Question(
        "Talk about being corrected",
        "You ask which part of training is hardest. {name} looks across camp. “Doing something wrong a second time when you know every cat is watching.”",
        "Could we go over that move where no one else can see?",
        "I want to know straight away if I put a paw wrong. What about you?",
        "I can fall over perfectly well without an audience. How do you like to learn?",
        "Would you rather have a mistake pointed out or see the move again?",
        ("Trade quiet signals", "You settle on a twitch of the ear. {name} tries it while you’re still explaining, and you look down to find your forepaws crossed."),
        ("Take turns demonstrating", "You show the move slowly. Halfway through, {name} spots a way to keep your balance. By the time you swap places, you’ve learned as much as you’ve taught."),
    ),
    "herbs": Question(
        "Compare herb scents",
        "You ask how to pick out one leaf among a dozen smells. {name} wrinkles their nose. “Especially once you’ve carried a mouthful all the way home.”",
        "After we talked, I wondered if I’d know a crushed leaf by smell alone. Would you?",
        "Smell stays on your paws. How would you check a leaf twice?",
        "I’ve got a fine nose for herbs. Every leaf smells like my paws. Any ideas?",
        "How would you tell two similar leaves apart if their scents got mixed?",
        ("Compare the leaf edges", "You run a claw along the edge of a fallen leaf. {name} turns it over to trace the veins. Between you, you find more differences than you could smell."),
        ("Ask for another nose", "You’d leave a doubtful leaf where it grew and bring someone back to check. “Good,” says {name}. “I was wondering how to admit I wasn’t sure.”"),
    ),
    "pace": Question(
        "Discuss the pace on long walks",
        "You ask {name} where they like to walk in a group. “At the back. You can tell who’s struggling long before they ask to stop.”",
        "If I ever needed a rest, I’d hate having to call out to every cat ahead of me. What would you do?",
        "The cat at the front sets the pace. How do you get them to look behind them?",
        "If I stop to lick one paw, the whole patrol vanishes. How do we give a cat a break?",
        "How do you let a tired cat rest without singling them out?",
        ("Let them set the pace", "You suggest putting the tired cat up front with you. {name} falls into step at your side, matching you even when you shorten your stride."),
        ("Call a halt for yourself", "“I’d say my paws were sore.” {name} studies you. “Next time you say that, I’m going to look behind you.”"),
    ),
    "danger": Question(
        "Agree on a warning signal",
        "You ask what you’d do if you lost sight of each other in danger. {name} presses close enough for you to feel the quick beat of their heart. “I’ve been wondering that too.”",
        "If we get separated, how will I know you’re calling me back?",
        "If there’s trouble, I want to know when to run. Let’s agree now.",
        "What’s the signal for getting our tails out of trouble in one piece?",
        "If we’re in danger again, how will I know when you want me to fall back?",
        ("Choose a short call", "You try a sharp, low call. {name} answers from behind you. For a heartbeat you’re back on patrol, only this time you know exactly where to turn."),
        ("Practice a silent signal", "You sweep your tail low. {name} steps back at once. “And if I can’t see you?” You agree to call out if either of you slips from sight."),
    ),
}

TOPICS = {
    "hunting": ("mouse", "bird", "squirrel"),
    "border": ("scent", "quarry"),
    "training": ("lesson",),
    "herb-gathering": ("herbs",),
    "patrol": ("pace",),
}
ACTIONS = {}
for key, question in QUESTIONS.items():
    ACTIONS["story_ask_" + key] = question.label
    ACTIONS["story_first_" + key] = question.first[0]
    ACTIONS["story_second_" + key] = question.second[0]


def hunting_topic(report):
    """Pick a lesson from a clear prey mention, without inferring a catch or copying the report."""
    species = set(re.findall(
        r"\b(?:a|the|an|two|three) (?:small |plump |young |fat )?"
        r"(mice|mouse|squirrels?|birds?|sparrows?|thrush(?:es)?|robins?|blackbirds?)\b",
        report.get("outcome", "").lower(),
    ))
    kinds = {"mouse" if word in ("mouse", "mice") else "squirrel" if word.startswith("squirrel")
             else "bird" for word in species}
    if len(kinds) == 1:
        return kinds.pop()
    return None


def offer(row, receipt, turn, previous=None):
    options = TOPICS.get(receipt["purpose"], ())
    if receipt["outcome"] == "danger":
        options = ("danger",)
    if options:
        topic = options[turn % len(options)]
        if receipt["purpose"] == "hunting" and receipt["outcome"] != "danger":
            if receipt.get("quarry") in options:
                topic = receipt["quarry"]
            elif receipt.get("pair"):
                topic = "squirrel"
            if previous == topic:
                topic = options[(options.index(topic) + 1) % len(options)]
        row["topic"] = topic
        row["choices"] += ("story_ask_" + topic,)


def follow_up(row, other):
    topic = row.get("topic")
    if not isinstance(topic, str) or topic not in QUESTIONS or row.get("intent") != "story_ask_" + topic:
        return False
    question = QUESTIONS[topic]
    row.update(words=f"“{getattr(question, temperament(other))}”",
               choices=("story_first_" + topic, "story_second_" + topic, "story_patrol_plan"))
    return True


def valid(row):
    topic = row.get("topic")
    choices = row.get("choices")
    if not isinstance(choices, (tuple, list)) or not choices:
        return False
    for action in choices:
        if action in ("story_patrol_thanks", "story_patrol_plan", "story_patrol_reflect"):
            continue
        if not isinstance(topic, str) or topic not in QUESTIONS:
            return False
        if row.get("stage") == 0:
            if action != "story_ask_" + topic:
                return False
        elif row.get("intent") != "story_ask_" + topic or action not in ("story_first_" + topic, "story_second_" + topic):
            return False
    return True


def answer(other, row, action):
    question = QUESTIONS[row["topic"]]
    if action.startswith("story_ask_"):
        return {"comfort": 3, "trust": 2}, question.conversation.format(name=other.name)
    if action.startswith("story_first_"):
        return {"respect": 3, "trust": 3}, question.first[1].format(name=other.name)
    return {"like": 3, "comfort": 3}, question.second[1].format(name=other.name)
