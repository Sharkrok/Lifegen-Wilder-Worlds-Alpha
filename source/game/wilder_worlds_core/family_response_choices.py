from copy import deepcopy

QUESTIONS = {
    "target_name_pause": (
        "You’ve said it out loud. What now?",
        (("pause", "Take a quiet moment."), ("keep_talking", "Keep talking.")),
    ),
    "target_quiet_word": (
        "Do you feel ready to call them family?",
        (
            ("whisper_family", "Whisper, “We’re family.”"),
            ("not_ready", "I’m not ready yet."),
        ),
    ),
    "target_sibling_answer": (
        "How do you answer the younger cat?",
        (
            ("learning", "“We’re still getting the hang of it.”"),
            ("not_ready", "“Maybe I’ll tell you another time.”"),
        ),
    ),
    "player_origin_touch": (
        "Do you want to sit closer?",
        (
            ("touch", "Sit shoulder to shoulder."),
            ("listen", "Keep talking with some space."),
        ),
    ),
    "guardian_regret": (
        "You called them a stranger. What do you say now?",
        (
            ("regret", "“I shouldn’t have said that.”"),
            ("stand_by", "“I meant it.”"),
        ),
    ),
    "target_nest_distance": (
        "Where would you like to settle?",
        (
            ("near", "Settle beside them."),
            ("own_space", "Leave a little space between you."),
        ),
    ),
}


def first(game, one, two, command):
    player = game.clan.your_cat
    if player not in (one, two):
        raise ValueError("The family response needs the current player.")
    if command == "origin_touch":
        return "player_origin_touch"
    if player is one and command == "stranger_regret":
        return "guardian_regret"
    if player is two:
        if command in ("settle", "return_nest"):
            return "target_nest_choice_" + command
        return {
            "try_name": "target_name_pause",
            "quiet_family": "target_quiet_word",
            "younger_question": "target_sibling_answer",
        }.get(command)
    return None


def definition(label):
    if label.startswith("target_nest_choice_"):
        return (
            "Do you want to share the nest?",
            (
                ("settle", "Climb in."),
                ("hesitate_then_settle", "Hesitate, then climb in."),
                ("refuse", "“I’d rather sleep on my own.”"),
            ),
        )
    if label not in QUESTIONS:
        raise ValueError("Choose an available family response.")
    return QUESTIONS[label]


def question(game, one, two, command, answers=None, *, questioner=None):
    answers = {} if answers is None else answers
    if not isinstance(answers, dict):
        raise ValueError("The family response choices need review.")
    label = first(game, one, two, command)
    used = set()
    while label is not None:
        prompt, choices = definition(label)
        if label == "player_origin_touch":
            offering = game.clan.your_cat is one
            prompt = (
                "How do you want to comfort " + str(two.name) + "?"
                if offering
                else "Do you want " + str(one.name) + " to sit closer?"
            )
            choices = (
                (
                    "touch",
                    "Offer to sit shoulder to shoulder."
                    if offering
                    else "Lean against them.",
                ),
                (
                    "listen",
                    "Listen without touching."
                    if offering
                    else "Keep talking with some space.",
                ),
            )
        if label == "target_sibling_answer":
            if questioner is None:
                raise ValueError(
                    "The younger cat needs to be identified before you answer."
                )
            prompt = f"If {questioner.name} asks whether you’re siblings, what will you say?"
        if label not in answers:
            if set(answers) != used:
                raise ValueError("A family response was supplied out of order.")
            return dict(key=label, prompt=prompt, choices=choices)
        if answers[label] not in dict(choices):
            raise ValueError("That family response is unavailable.")
        used.add(label)
        label = (
            "target_nest_distance"
            if label.startswith("target_nest_choice_") and answers[label] != "refuse"
            else None
        )
    if set(answers) != used:
        raise ValueError("A family response does not belong to this choice.")
    return None


def validate(game, one, two, command, answers=None, *, questioner=None):
    result = deepcopy({} if answers is None else answers)
    if question(game, one, two, command, result, questioner=questioner) is not None:
        raise ValueError("Choose your character’s response before continuing.")
    return result
