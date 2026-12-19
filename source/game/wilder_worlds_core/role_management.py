from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member
from .leader_lives import counter

def record_manual(cat, previous, game):
    from .services import rank, history_beginning
    from integration.quarter_moon.clock import Calendar
    current = rank(cat)
    if current == previous:
        return
    row = dict(moon=game.clan.age, tick=Calendar.load(game.clan.age, getattr(game.clan, '_ww_weekly_clock', None)).tick, group=str(cat.status.group_ID), **{'from': previous, 'to': current})
    records = history_beginning(cat).setdefault('brook_manual_roles', [])
    if row not in records:
        records.append(row)

def role_group(cat, game):
    world = game.clan
    group = current_group(world.your_cat, world)
    return group if member(cat, group) else None

def office_vacant(owner, world, group, rank):
    holder = getattr(world, str(rank), None)
    if group == FOUNDING_GROUP and member(holder, group) and (holder.status.rank == rank):
        return False
    return not any((cat.status.rank == rank and member(cat, group) for cat in owner.all_cats.values()))

def _promote_leader(cat, group, owner, game):
    from scripts.cat.enums import CatRank
    from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value
    world = game.clan
    if group not in groups(world) or owner.all_cats.get(cat.ID) is not cat or (not member(cat, group)) or (cat.status.rank == CatRank.LEADER) or (not office_vacant(owner, world, group, CatRank.LEADER)):
        return False
    if group == FOUNDING_GROUP:
        world.new_leader(cat)
        if world.deputy is cat:
            world.deputy = None
        if switch_get_value(Switch.sort_type) == 'rank':
            owner.sort_cats()
    else:
        if game.used_group_IDs.get(group) != 'other_clan' or sum((str(clan.group_ID) == group for clan in world.all_other_clans)) != 1:
            return False
        lives = counter(cat, game)
        lives.record()
        cat.generate_lead_ceremony()
        cat.rank_change(CatRank.LEADER, resort=True)
        from .leader_memories import initial_lives
        lives.remaining = initial_lives(cat, game)
    if cat.status.rank != CatRank.LEADER:
        return False
    switch_set_value(Switch.saved_clan, False)
    return True

def change_role(cat, rank, owner, game):
    from scripts.cat.enums import CatRank
    from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value
    world = game.clan
    group = role_group(cat, game)
    if group is None or owner.all_cats.get(cat.ID) is not cat or cat.status.rank == rank:
        return False
    if rank in (CatRank.LEADER, CatRank.DEPUTY) and (not office_vacant(owner, world, group, rank)):
        return False
    previous = str(cat.status.rank)
    from . import leadership_journey as journey
    if rank == CatRank.LEADER and cat is game.clan.your_cat and hasattr(world, '_ww_weekly_clock') and (getattr(game, journey.PROMOTING, None) is not cat):
        journey.request(cat, owner, game)
        return False
    if rank == CatRank.LEADER:
        if not _promote_leader(cat, group, owner, game):
            return False
    else:
        cat.rank_change(rank, resort=True)
        if rank == CatRank.DEPUTY and group == FOUNDING_GROUP and (cat.status.rank == rank):
            world.deputy = cat
    if cat.status.rank != rank:
        return False
    record_manual(cat, previous, game)
    switch_set_value(Switch.saved_clan, False)
    return True

def ceremony_clan(cat, world):
    return groups(world).get(str(cat.status.group_ID), world)

def clan_name(cat, world):
    clan = ceremony_clan(cat, world)
    return world.displayname if clan is world else str(clan.name).removesuffix('Clan')

def ceremony_donors(clan, world, owner):
    if clan is world:
        return None
    group = str(clan.group_ID)
    guides = (world.instructor, world.demon)
    return {cat.ID for cat in owner.all_cats.values() if cat.dead and cat not in guides and (cat.status.get_last_living_group() == group)}
