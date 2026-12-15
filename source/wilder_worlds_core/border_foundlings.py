import random

from .border_kits import ARRIVAL
from .border_patrol_cast import CONTACT, adult, available, neighboring_group
from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group
from .litter_news import record
from .population_transaction import creating
from .resident_den_outsiders import mark_local
from .services import history_beginning, optional_callback, rank


RESCUE = "ww_rescue_border_foundling"
HANDOFF = "ww_handoff_border_foundling"
UNAVAILABLE = "foundling recipient unavailable"


def eligible(cat, group, owner, world, away):
    return (
        cat is not None
        and cat.ID in world.clan_cats
        and available(cat, group, owner, world, away)
        and adult(cat)
    )


def without_handoff(event):
    from integration.core_features.patrol_choices import apply_outcome_subset

    if event.antag_success_outcomes:
        apply_outcome_subset(
            event, {"antag_success_outcomes": [], "antag_fail_outcomes": []}
        )


def choose(patrol, event, game, owner, away, draw):
    world = game.clan
    group = neighboring_group(patrol, world)
    candidates = (
        []
        if group is None
        else [
            cat
            for cat in owner.all_cats.values()
            if eligible(cat, group, owner, world, away)
        ]
    )
    event._ww_foundling_recipient = draw(candidates) if candidates else None
    if candidates:
        return {CONTACT: event._ww_foundling_recipient}
    without_handoff(event)
    return {"p_l": patrol.patrol_leader}


def check(patrol, group, game, owner, away, path):
    event = patrol.patrol_event
    if path != "antag":
        return []
    recipient = event._ww_foundling_recipient
    actual = event.chosen_lifegen_cats
    if (
        group is None
        or len(actual) != 1
        or actual[0] is not recipient
        or not eligible(recipient, group, owner, game.clan, away)
    ):
        event._ww_foundling_recipient = None
        return []
    return actual


def settle(patrol, game, owner, *, handoff):
    from scripts.cat.enums import CatRank, CatSocial
    from scripts.events_module.consequences import create_new_cat

    world = game.clan
    home = current_group(patrol.patrol_leader, world)
    group, carer = home, patrol.patrol_leader
    if handoff:
        group = neighboring_group(patrol, world)
        away = optional_callback(game, "native.camp.away_on_journey")
        recipients = check(patrol, group, game, owner, away, "antag")
        if not recipients or patrol.chosen_lifegen_cats != recipients:
            raise ValueError("The receiving cat is no longer at this border.")
        carer = recipients[0]
    if home is None or patrol.new_cats:
        raise ValueError("This patrol cannot settle another foundling.")

    clan = groups(world)[group]
    with creating(owner, game, random):
        (kit,) = create_new_cat(
            owner,
            kit=True,
            new_name=True,
            rank=CatRank.KITTEN,
            original_social=CatSocial.CLANCAT,
            original_group=group,
            backstory="abandoned1",
            outside=True,
        )
        if (
            current_group(kit, world) != group
            or rank(kit) != "kitten"
            or kit.ID not in world.clan_cats
        ):
            raise ValueError("The foundling did not enter the receiving Clan.")
        kit.status.change_current_moons_as(0)
        if group == FOUNDING_GROUP:
            kit.change_name()
        kit.clan = str(getattr(clan, "displayname", clan.name))
        kit.in_camp = True
        kit.pelt.inventory = []
        if group == FOUNDING_GROUP:
            owner.outside_cats.pop(kit.ID, None)
        else:
            owner.outside_cats[kit.ID] = kit
        mark_local(kit, home, generated=True)
        kit.create_inheritance_new_cat()
        record([kit], "arrival", world.age, carers=(carer,))
        if handoff:
            history_beginning(kit)[ARRIVAL] = dict(
                origin=home,
                group=group,
                moon=world.age,
                members=[kit.ID],
                carer=carer.ID,
            )
    patrol.new_cats.append([kit])
    return kit
