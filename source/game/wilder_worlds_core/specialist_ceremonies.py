from .specialist_roles import ADULT, PUPIL, APPRENTICE, LABEL, retraining_from
from .services import rank

START = {
    "medicine": "m_c begins medicine cat training. There are healing skills to learn and new responsibilities ahead.",
    "mediator": "m_c begins mediator training, learning how to hear both sides of a dispute and help cats find common ground.",
    "nursery": "m_c begins training as a queen, learning how to support kits and the cats caring for them.",
}
FINISH = {
    "medicine": "m_c has completed medicine cat training and is ready to care for the Clan as a full medicine cat.",
    "mediator": "m_c has completed mediator training and is ready to help the Clan resolve disputes as a full mediator.",
    "nursery": "m_c has completed training as a queen and is ready to support the nursery in the full role.",
}
PLAYER = {
    "medicine": (
        "Your medicine cat training is complete. You are ready to put your healing skills to work for c_n.",
        "You have finished your medicine cat training. Caring for c_n will bring new responsibilities, and you are ready to take them on.",
    ),
    "mediator": (
        "Your mediator training is complete. You are ready to help the cats of c_n work through their disagreements.",
        "You have finished your mediator training. Listening carefully and helping cats find common ground are now part of your duties to c_n.",
    ),
    "nursery": (
        "Your training as a queen is complete. You are ready to take up your nursery duties in c_n.",
        "You have finished your training as a queen. Supporting the kits and their carers is now part of your duties to c_n.",
    ),
}


def rows(source):

    result = {}
    ranks = {tag for row in source.values() for tag in row[0]}
    for role, adult in ((role, rank) for rank, role in ADULT.items()):
        for stage, target, opening in (
            ("start", APPRENTICE[role], START[role]),
            ("finish", adult, FINISH[role]),
        ):
            if target not in ranks:
                continue
            base = [
                target,
                "all_traits",
                "general_parents",
                "general_leader",
                "general_backstory",
            ]
            if stage == "finish":
                base += ["early", "prepared", "unprepared"]
            for guided in (False, True):
                tag = (
                    ("yes_present_mentor" if stage == "start" else "alive_mentor")
                    if guided
                    else "general_mentor"
                )
                guide = (
                    (
                        " (mentor) will guide the new training."
                        if stage == "start"
                        else " (previous_mentor) acknowledges the work that went into this new qualification."
                    )
                    if guided
                    else ""
                )
                identifier = (
                    f"ww_retraining_{role}_{stage}_{'mentor' if guided else 'general'}"
                )
                result[identifier] = [
                    base + [tag],
                    opening + guide + " m_c keeps their earned name.",
                ]
    return result


def applies(identifier, cat):
    return identifier.startswith("ww_retraining_") == bool(retraining_from(cat))


def player_options(cat, mentor, speaker):
    role = ADULT.get(rank(cat))
    if role is None or not retraining_from(cat, role):
        return None
    guide = (
        " m_n acknowledges the training you have completed together."
        if mentor is not None
        else ""
    )
    welcome = (
        f" l_n welcomes you to the full {LABEL[role]} role."
        if speaker is not None
        else ""
    )
    return [
        text + guide + welcome + " You continue to serve under your earned name, y_c."
        for text in PLAYER[role]
    ]
