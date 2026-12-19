from integration.quarter_moon.clock import Calendar
from hashlib import sha256
from .services import history_beginning, rank


ELDEST = "The eldest of the medicine cats"
VISITING = "one of the other Clans' medicine cats"
WARNING = ", whilst the oldest medicine cat in the Clans warns"
SPEAKER = "WW_ELDEST_HEALER"
NAMING = "ww_medicine_naming"
MENTOR_NAMING = frozenset(
    (
        "8e75571d69235135e3f5dfdb9f9ea65f7653b2af4ba5edfd9dcfc005b16d149b",
        "31680899a4b53ded266f518d7be533c1d7a14f93d460066f91d176a06c5ecc34",
        "fbf5bc3ec80c6d1c1c8b7dee499b4f24c23ff0a1703fe208b6d5dac4cfcfae9f",
        "ab4add0d1a4aa2ff99e6f2ba9c2c32e2cd5623867120add567fc0dc8c7d1fe73",
    )
)


def bind(text, promoted, owner, game, *, mentor=None):
    if sha256(text.encode()).hexdigest() in MENTOR_NAMING:
        from .ceremony_mentors import former

        if mentor is not None and mentor.ID in former(
            promoted, owner, game, ("medicine cat",)
        ):
            return text, mentor, True
        return (
            "(old_name) receives the name m_c and becomes a full medicine cat.",
            None,
            False,
        )
    naming = ELDEST in text and VISITING in text
    warning = WARNING in text
    if not (naming or warning):
        return text, None, False
    home = str(promoted.status.group_ID)
    groups = {"1", *(str(clan.group_ID) for clan in game.clan.all_other_clans)}
    healers = [
        cat
        for cat in owner.all_cats_list
        if cat is not promoted
        and not cat.dead
        and not getattr(cat, "faded", False)
        and not getattr(cat, "example", False)
        and rank(cat) == "medicine cat"
        and not cat.status.is_outsider
        and str(cat.status.group_ID) in groups
    ]

    def age(cat):
        return Calendar.load(cat.moons, getattr(cat, "_ww_weekly_age", None)).tick

    if (
        not healers
        or rank(promoted) == "medicine cat"
        and age(promoted) > max(age(cat) for cat in healers)
    ):
        if warning:
            return text.split(WARNING, 1)[0] + ".", None, False
        return (
            "At the Moonpool, (old_name) receives the name m_c and becomes a full medicine cat.",
            None,
            False,
        )

    eldest = min(healers, key=lambda cat: (-age(cat), str(cat.ID)))
    title = (
        "one of the eldest medicine cats among the Clans"
        if sum(age(cat) == age(eldest) for cat in healers)
        + (rank(promoted) == "medicine cat" and age(promoted) == age(eldest))
        > 1
        else "the eldest medicine cat among the Clans"
    )
    if warning:
        return text.replace(WARNING, f". {SPEAKER}, {title}, warns"), eldest, False
    if str(eldest.status.group_ID) == home:
        text = text.replace(VISITING, title)
    return text.replace(ELDEST, f"{SPEAKER}, {title},"), eldest, True


def remember(promoted, healer, *, ceremony_text=None, naming=True, moon=None):
    if rank(promoted) != "medicine cat":
        return
    from .specialist_roles import retraining_from

    if retraining_from(promoted, "medicine"):
        return
    if healer is None or not naming:
        if promoted.history.beginning is not None:
            promoted.history.beginning.pop(NAMING, None)
        if healer is not None and ceremony_text:
            record_exchange(promoted, healer, ceremony_text, ((3, 2), (2, 1)))
        return
    beginning = history_beginning(promoted)
    record = {
        "healer": str(healer.ID),
        "healer_name": str(healer.name),
        "name": str(promoted.name),
    }
    if moon is not None:
        record["moon"] = moon
    if beginning.get(NAMING) == record:
        return
    if ceremony_text:
        record_exchange(promoted, healer, ceremony_text, ((6, 3), (3, 2)))
    beginning[NAMING] = record


def record_exchange(promoted, healer, text, effects):
    if getattr(healer, "dead", False) or str(promoted.status.group_ID) == str(
        healer.status.group_ID
    ):
        return
    for (cat, other), (respect, trust) in zip(
        ((promoted, healer), (healer, promoted)), effects, strict=True
    ):
        relationship = cat.create_one_relationship(other)
        if text not in relationship.log:
            relationship.respect = min(100, relationship.respect + respect)
            relationship.trust = min(100, relationship.trust + trust)
            relationship.log.append(text)
