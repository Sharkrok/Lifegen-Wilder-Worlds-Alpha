from html import escape
import random

from .hearing_jurisdiction import current_group, official
from .departure_rules import permitted, require
from .sneaking import present

EVENT = "multi_misc_any_collar_accessory1"
DEFIANT = frozenset(("rebellious", "stubborn", "arrogant", "shameless", "troublesome"))


def authority(cat, owner, game):
    group = current_group(cat, game.clan)

    def available(other):
        return (
            other is not cat
            and present(other, owner, game)
            and current_group(other, game.clan) == group
        )

    if "apprentice" in str(cat.status.rank):
        mentor = owner.all_cats.get(cat.mentor)
        if available(mentor):
            return mentor
    for role in ("leader", "deputy"):
        other = official(owner, game.clan, group, role)
        if available(other):
            return other
    seniors = [
        other
        for other in owner.all_cats.values()
        if available(other)
        and str(other.status.rank) in ("medicine cat", "elder", "mediator", "warrior")
    ]
    return max(seniors, key=lambda other: (other.moons, str(other.ID)), default=None)


def departure_chance(cat):
    return 0.25 if str(cat.personality.trait).lower() in DEFIANT else 0.10


def depart(cat, game, item):
    require(cat, game.clan)
    from scripts.cat.enums import CatRank, CatSocial, CatGroup

    if str(cat.status.rank) in ("leader", "deputy"):
        if cat.rank_change(CatRank.WARRIOR, new_thought=False) is False:
            raise ValueError("The departing cat could not vacate their Clan office.")
    cat.leave_clan(CatSocial.KITTYPET, CatGroup.HOUSEHOLD_ID)
    cat.in_camp = False
    collars = set(cat.pelt.collar_accessories)
    cat.pelt.accessory = tuple(
        worn for worn in cat.pelt.accessory if worn not in collars
    ) + (item,)
    cat.pelt.rebuild_sprite = True
    cat.thought = (
        "Feels angry about the public reprimand and has chosen a home with Twolegs."
    )


def finish(event, displayed, owner, game, item):

    if event.event_id != EVENT:
        return None
    cat = event.main_cat
    group = current_group(cat, game.clan)
    if (
        group is None
        or not present(cat, owner, game)
        or item not in cat.pelt.collar_accessories
        or item not in cat.pelt.inventory
    ):
        return None
    speaker = authority(cat, owner, game)
    data = dict(
        clan_group=group,
        accessory=item,
        authority_id=speaker.ID if speaker else None,
        authority_role=str(speaker.status.rank) if speaker else None,
        departed_as_kittypet=False,
        departure_chance=None,
    )
    if not permitted(cat, game.clan):
        data["departure_blocked"] = "shunned"
        displayed.text += (
            f" As a shunned Clanmate, {escape(str(cat.name))} "
            "must remain for the Clan's judgment."
        )
        return data
    if speaker is None:
        return data
    name, speaker_name = escape(str(cat.name)), escape(str(speaker.name))
    displayed.text += (
        f" {speaker_name} publicly reprimands {name} for accepting "
        "a Twoleg collar and abandoning Clan duties."
    )
    data["departure_chance"] = departure_chance(cat)
    if random.random() < data["departure_chance"]:
        depart(cat, game, item)
        data["departed_as_kittypet"] = True
        displayed.text += (
            f" {name} snaps angrily at {speaker_name}, puts on the collar, "
            "and leaves the Clan to live with Twolegs as a kittypet."
        )
    else:
        displayed.text += f" {name} remains in the Clan after the reprimand."
    displayed.cats_involved = list(
        dict.fromkeys([*displayed.cats_involved, speaker.ID])
    )
    return data
