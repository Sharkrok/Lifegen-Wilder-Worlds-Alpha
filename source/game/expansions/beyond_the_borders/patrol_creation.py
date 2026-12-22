from wilder_worlds_core.border_greeting import JOIN, authored
from wilder_worlds_core.border_kits import TRANSFER
from wilder_worlds_core import border_patrol_cast
from wilder_worlds_core.border_exiles import WELCOME
from wilder_worlds_core.border_foundlings import HANDOFF, RESCUE
from wilder_worlds_core.border_recruit import ADMIT
from wilder_worlds_core.kit_reception import FOUND_KIT, NURSERY_FRIEND, healer_arrival
from wilder_worlds_core.resident_den_outsiders import mark_local
from .territory_records import TWOLEG_BEACH, TWOLEG_PLAINS

APPRENTICE_EVENT = border_patrol_cast.BORDER_RECRUIT
LEADER_STROLL = "simplestroll_leader_H1"
TWOLEG_MEETINGS = {
    "life_warrior_og3": ("kittypet", "loner"),
    "LG_halloween_H1": ("kittypet",),
}
NAMED_CROSSINGS = frozenset((APPRENTICE_EVENT, border_patrol_cast.BORDER_EXILE))
APPRENTICE_ROOT = frozenset(("status:apprentice", "backstory:otherclan2"))


def apprentice_blocks(blocks):
    if not isinstance(blocks, list) or len(blocks) != 1:
        return False
    block = blocks[0]
    return (
        isinstance(block, list)
        and all(isinstance(tag, str) for tag in block)
        and len(block) == len(set(block))
        and frozenset(block) == APPRENTICE_ROOT
    )


def outcomes(event):
    return [
        outcome
        for field in (
            "success_outcomes",
            "fail_outcomes",
            "antag_success_outcomes",
            "antag_fail_outcomes",
        )
        for outcome in (getattr(event, field, ()) or ())
    ]


def twoleg_meeting(event_id, site):
    return event_id in TWOLEG_MEETINGS and (
        (site["id"], site.get("biome"))
        in ((TWOLEG_BEACH, "beach"), (TWOLEG_PLAINS, "plains"))
    )


def twoleg_meeting_blocks(event_id):
    return [["meeting", social] for social in TWOLEG_MEETINGS[event_id]]


def nursery_arrival(event, site):
    return (
        getattr(event, "patrol_id", None) == NURSERY_FRIEND
        and site["category"] == "camp"
        and all(
            not blocks or blocks == [list(FOUND_KIT)] or healer_arrival(event, blocks)
            for blocks in (
                getattr(outcome, "new_cat", []) for outcome in outcomes(event)
            )
        )
    )


def clan_story_tags(backstories):

    categories = backstories["backstory_categories"]
    names = set(categories["former_clancat_backstories"]) | set(
        categories["baby_clancat_backstories"]
    )
    return names | {
        key
        for key, values in categories.items()
        if any(value in names for value in values)
    }


def compatible(event, site, *, clan_stories=None):
    blocks = [getattr(outcome, "new_cat", []) for outcome in outcomes(event)]
    event_id = getattr(event, "patrol_id", None)
    named = site["category"] == "border" and site.get("kind") == "clan"
    if authored(event):
        return named and all(not block or block == [[JOIN]] for block in blocks)
    if event_id in border_patrol_cast.KIT_ENCOUNTERS:
        return (
            named
            and border_patrol_cast.authored(event)
            and all(not block or block == [[TRANSFER]] for block in blocks)
        )
    if event_id == border_patrol_cast.BORDER_EXILE:
        return (
            named
            and border_patrol_cast.authored(event)
            and all(not block or block == [[WELCOME]] for block in blocks)
        )
    if event_id == border_patrol_cast.SECRET_MATES:
        return named and border_patrol_cast.authored(event) and not any(blocks)
    if (
        event_id in border_patrol_cast.FOUNDLING_ENCOUNTERS
        and border_patrol_cast.authored(event)
    ):
        return (
            site["category"] == "border"
            and site.get("kind") in ("clan", "outer")
            and all(not block or block in ([[RESCUE]], [[HANDOFF]]) for block in blocks)
        )
    if event_id == APPRENTICE_EVENT:
        if border_patrol_cast.authored(event):
            return named and all(not block or block == [[ADMIT]] for block in blocks)
        return named and all(not block or apprentice_blocks(block) for block in blocks)
    if event_id == NURSERY_FRIEND:
        return nursery_arrival(event, site)
    if twoleg_meeting(event_id, site):
        allowed = twoleg_meeting_blocks(event_id)
        return all(
            not block or len(block) == 1 and block[0] in allowed for block in blocks
        )
    if not any(blocks):
        return True
    if site["category"] != "border" or site.get("kind") != "outer":
        return False
    if event_id == LEADER_STROLL:
        return all(
            not block or block == [["meeting", "exists", "loner"]] for block in blocks
        )
    for group in blocks:
        if not isinstance(group, list):
            return False
        for block in group:
            if not isinstance(block, list) or any(
                not isinstance(tag, str) for tag in block
            ):
                return False
            if "clancat" in block and "former clancat" not in block:
                return False

    return True


def bind_origin(patrol, index, attributes, proposed_group, other_clan):
    """Bind reviewed crossing generation to its actual neighboring Clan.

    Called after native social/backstory preparation, before reuse/generation.
    It supplies provenance, not a renamed display label or a new participant.
    """
    context = getattr(patrol, "_ww_territory_route", None)
    event_id = getattr(getattr(patrol, "patrol_event", None), "patrol_id", None)
    if context is None or event_id != APPRENTICE_EVENT:
        return proposed_group
    site = context["site"]
    expected = context["neighbor"]
    expected_group = getattr(expected, "group_ID", None)
    if expected_group is None and site.get("neighbor") == "1" and expected is not None:
        expected_group = "1"
    if (
        site["category"] != "border"
        or site.get("kind") != "clan"
        or expected is None
        or other_clan is not expected
        or patrol.other_clan is not expected
        or str(expected_group) != site.get("neighbor")
        or not isinstance(attributes, list)
        or any(not isinstance(tag, str) for tag in attributes)
        or type(index) is not int
        or index != 0
        or len(attributes) != len(set(attributes))
        or frozenset(attributes) != APPRENTICE_ROOT
    ):
        raise ValueError("The border crossing origin changed before its encounter.")
    return expected_group


def bind_creation(patrol, index, attributes, social, group, other_clan, parent=None):

    context = getattr(patrol, "_ww_territory_route", None)
    if context is None:
        return social, group, False
    event_id = getattr(getattr(patrol, "patrol_event", None), "patrol_id", None)
    if event_id == APPRENTICE_EVENT:
        return social, bind_origin(patrol, index, attributes, group, other_clan), True
    site = context["site"]
    if twoleg_meeting(event_id, site):
        if (
            index != 0
            or attributes not in twoleg_meeting_blocks(event_id)
            or any(
                clan is not None
                for clan in (other_clan, context["neighbor"], patrol.other_clan)
            )
        ):
            raise ValueError("The Twolegplace meeting needs its original outsider.")
        return attributes[1], None, True
    if site["category"] != "border" or site.get("kind") != "outer":
        return social, group, False
    if (
        other_clan is not None
        or context["neighbor"] is not None
        or patrol.other_clan is not None
    ):
        raise ValueError("An outer-border encounter cannot use a neighboring Clan.")
    if event_id == LEADER_STROLL:
        if index != 0 or attributes != ["meeting", "exists", "loner"]:
            raise ValueError("The stroll needs its original loner encounter.")
        return "loner", None, True
    if "clancat" in attributes and "former clancat" not in attributes:
        raise ValueError("A current foreign Clan encounter needs its own crossing.")
    explicit = any(
        tag in attributes
        for tag in ("clancat", "former clancat", "loner", "rogue", "kittypet")
    )
    if parent is not None and "former clancat" not in attributes:
        for stated in ("kittypet", "rogue", "loner"):
            if stated in attributes:
                return stated, None, True
    if parent is not None and not explicit:
        for record in reversed(parent.status.group_history):
            previous = parent.status.social_lookup.get(record["rank"])
            if record["group"] is None and previous in ("loner", "rogue", "kittypet"):
                return previous, None, True
        raise ValueError(
            "The outside family origin needs review before generating its kits."
        )
    if social == "clancat":
        return "former clancat", group, False
    return social, group, False


def reusable(patrol, cat, social, age, age_moons, parent1=None, parent2=None):

    if getattr(patrol, "_ww_territory_route", None) is None:
        return not (
            social != cat.status.social
            or (social == "former clancat" and not cat.status.is_former_clancat)
        ) and not (age and age not in age_moons[cat.age])
    if social == "former clancat":
        if not cat.status.is_outsider or not cat.status.is_former_clancat:
            return False
    elif social != cat.status.social:
        return False
    if age is not None:
        lower, upper = age_moons[cat.age]
        if not lower <= age <= upper:
            return False
    if any(
        cat is previous
        for group in getattr(patrol, "new_cats", ())
        for previous in group
    ):
        return False

    return all(
        parent is None or parent.ID in (cat.parent1, cat.parent2)
        for parent in (parent1, parent2)
    )


def welcome(cat, group, game, owner, rank=None, *, reused=False):

    from wilder_worlds_core.resident_den_outsiders import (
        resident_clan,
        settle_rank,
        welcome as admit,
    )
    from wilder_worlds_core.specialist_roles import recruiting

    with recruiting(cat, rank, owner, game, group or "1", reused=reused):
        if group is None:
            cat.add_to_clan()
            if rank is not None:
                settle_rank(cat, requested=rank)
            return
        world = game.clan
        children = admit(cat, group, resident_clan(world, group), world, owner)
        if rank is not None:
            settle_rank(cat, requested=rank)
        cat.name.status = cat.status.rank
        for identifier in (cat.ID, *children) if reused else children:
            recruit = owner.all_cats[identifier]
            if recruit is not cat:
                settle_rank(recruit)
            recruit.create_relationships_new_cat()


def is_local_member(patrol, cat):
    from wilder_worlds_core.hearing_jurisdiction import member
    from .patrol_native import creation_group

    group = creation_group(patrol)
    if group is None:
        return not (cat.status.is_outsider or cat.status.is_other_clancat)
    return member(cat, group)
