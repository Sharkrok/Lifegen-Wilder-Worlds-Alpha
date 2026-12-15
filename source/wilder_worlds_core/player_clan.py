from types import SimpleNamespace

from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member, official


def current(world):
    group = current_group(world.your_cat, world)
    return group, groups(world).get(group)


def flavor_group(world):

    group, clan = current(world)
    player = world.your_cat
    if group is None and player is not None and player.dead:
        previous = player.status.get_last_living_group()
        previous = str(previous) if previous is not None else None
        clan = groups(world).get(previous)
        if clan is not None:
            group = previous
    return group, clan


def belonged_to_clan(cat, clan_group):
    return any(record.get("group") == clan_group for record in cat.status.group_history)


def eligible_storyteller(cat, group):
    return member(cat, group) and cat.moons > 0 and str(cat.status.rank) == "elder"


def eligible_mediator(cat, group):
    return (
        member(cat, group) and cat.moons > 0 and cat.status.rank.is_any_mediator_rank()
    )


def event_group_matches(block, cat, player):
    status = cat.status
    if block.get("ww_former_starclan_friend") and not belonged_to_clan(
        cat, player.status.group_ID
    ):
        return False
    if "ww_dream_trainee" in block and (
        cat.dead or cat.joined_df != block["ww_dream_trainee"]
    ):
        return False
    same_group = status.group_ID == player.status.group_ID
    if "group" not in block:
        return "residence" in block or same_group

    tags = block["group"]
    if "your_group" in tags and not same_group:
        return False
    group = status.group or "none"
    if (
        not player.dead
        and player.status.group.is_any_clan_group()
        and status.group.is_any_clan_group()
    ):
        group = "player_clan" if same_group else "other_clan"
    return (
        f"not_{group}" not in tags
        and f"-{group}" not in tags
        and (group in tags or "your_group" in tags)
    )


def flavor_context(world, owner):
    from scripts.cat.enums import CatRank
    from scripts.game_structure import game
    from .medical_care import medics as clinic_medics

    group, clan = flavor_group(world)
    if group in (None, FOUNDING_GROUP):
        return world, world.all_other_clans, None
    neighbors = [
        SimpleNamespace(
            name=str(getattr(other, "displayname", other.name)).removesuffix("Clan")
        )
        for key, other in groups(world).items()
        if key != group
    ]
    if world.your_cat.dead:
        medics = sorted(
            (
                cat
                for cat in owner.all_cats.values()
                if member(cat, group)
                and cat.status.rank == CatRank.MEDICINE_CAT
                and not cat.not_working()
            ),
            key=lambda cat: cat.moons,
            reverse=True,
        )
    else:
        medics = clinic_medics(
            owner, game, world.your_cat, [CatRank.MEDICINE_CAT], working=True, sort=True
        )
    roles = {
        "lead_name": official(owner, world, group, "leader"),
        "dep_name": official(owner, world, group, "deputy"),
        "med_name": medics[0] if medics else None,
    }
    return (
        SimpleNamespace(
            displayname=str(clan.name).removesuffix("Clan"),
            biome=getattr(clan, "biome", None) or world.biome,
        ),
        neighbors,
        roles,
    )


def camp_biome(world):
    _, clan = current(world)
    return getattr(clan, "biome", None) or world.biome


def dialogue_camp(world):

    group, clan = current(world)
    if group in (None, FOUNDING_GROUP):
        return world.biome, world.camp_bg
    return camp_biome(world), getattr(clan, "camp_bg", None) or "camp1"


def camp_art(world, camp):

    biome = str(camp_biome(world)).capitalize()
    if biome in ("Forest", "Mountainous", "Plains", "Beach"):
        return biome, camp
    return "Forest", "camp1"
