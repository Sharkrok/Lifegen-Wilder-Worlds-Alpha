from copy import deepcopy

QUESTIONS = {
    "target_name_pause": (
        "After trying the family word, what do you do?",
        (("pause", "Take a quiet moment."), ("keep_talking", "Keep talking.")),
    ),
    "target_quiet_word": (
        "Do you feel ready to call them family?",
        (
            ("whisper_family", "Call them family quietly."),
            ("not_ready", "Leave the word for another time."),
        ),
    ),
    "target_sibling_answer": (
        "How do you answer the younger cat?",
        (
            ("learning", "Explain that you are still learning to be siblings."),
            ("not_ready", "Say you are not ready to discuss it."),
        ),
    ),
    "player_origin_touch": (
        "Would you like physical comfort during this conversation?",
        (
            ("touch", "Offer or accept a gentle shoulder touch."),
            ("listen", "Keep talking with some space."),
        ),
    ),
    "guardian_regret": (
        "What do you say about the hurtful word you used?",
        (
            ("regret", "Acknowledge that it was hurtful."),
            ("stand_by", "Do not take the word back."),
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
            "How do you answer the invitation to share the nest?",
            (
                ("settle", "Accept the invitation."),
                ("hesitate_then_settle", "Accept after a moment’s hesitation."),
                ("refuse", "Decline and keep your own space."),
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
                "Would you like to offer physical comfort?"
                if offering
                else "How would you like to be comforted?"
            )
            choices = (
                (
                    "touch",
                    "Offer a gentle shoulder touch."
                    if offering
                    else "Accept a gentle shoulder touch.",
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
            prompt = "How do you answer " + str(questioner.name) + "?"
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
