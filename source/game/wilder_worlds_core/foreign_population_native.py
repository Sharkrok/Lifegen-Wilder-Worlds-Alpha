from . import foreign_population as rules
from .clan_relations import FOUNDING_GROUP
from .clan_wars import target_group
from .hearing_jurisdiction import current_group
from .population_transaction import Contacts, creating, meeting
from contextlib import nullcontext


def introduce(actor, group, role, owner, game):

    if not getattr(game, "_ww_population_transaction", False):
        raise ValueError("Participant creation requires a population transaction")
    if rules.established(game.clan, group):
        raise ValueError(
            "Established Clan participants must come from the saved roster"
        )
    from scripts.cat.enums import CatRank, CatSocial
    from scripts.events_module.consequences import create_new_cat
    from integration.quarter_moon.clock import Calendar
    from integration.quarter_moon.native_health import enabled
    from integration.quarter_moon import cooldowns

    spec = rules.generation_spec(
        actor, role, max(bounds[1] for bounds in owner.age_moons.values())
    )
    founding = group == "1"
    new = create_new_cat(
        owner,
        outside=not founding,
        new_name=founding,
        original_social=CatSocial.CLANCAT,
        original_group=group,
        rank=CatRank(spec["rank"]),
        moons=spec["moons"],
        backstory="clanborn",
    )
    if not isinstance(new, list) or len(new) != 1:
        raise ValueError("Native generation returned unexpected participants")
    cat = new[0]
    if owner.all_cats.get(str(cat.ID)) is not cat or str(cat.status.group_ID) != group:
        raise ValueError("Native participant was not registered in the requested Clan")
    if rules.rank(cat) != spec["rank"]:
        cat.status._change_rank(CatRank(spec["rank"]))
    if not rules.valid(cat, actor, group, role):
        raise ValueError("Generated participant does not match the requested role")

    if enabled(game):
        cat._ww_weekly_age = Calendar.load(
            cat.moons, getattr(cat, "_ww_weekly_age", None)
        ).encode()
        if getattr(cat, "_ww_weekly_birth_cooldown", None) is None:
            cooldowns.set_birth(game, cat, cat.birth_cooldown)
    cat.pronouns
    if not founding:
        owner.outside_cats[cat.ID] = cat
    cat.create_inheritance_new_cat()
    return cat


def pick(actor, clan, role, count, owner, game, rng, preferred=(), *, transaction=None):
    from scripts.cat.cats import Cat

    if (
        owner is not Cat
        or owner.all_cats.get(str(actor.ID)) is not actor
        or actor.dead
        or actor.faded
    ):
        raise ValueError("The encounter actor is unavailable")
    world = getattr(game, "clan", None)
    group = target_group(world, clan) if world is not None else None
    if group is None or (
        clan is not world and not any(clan is other for other in world.all_other_clans)
    ):
        raise ValueError("The foreign Clan identity changed")
    if group == FOUNDING_GROUP and current_group(actor, world) in (
        None,
        FOUNDING_GROUP,
    ):
        raise ValueError("Foreign population requires another Clan")
    chosen, pool = rules.select(
        actor, group, role, count, owner.all_cats, preferred=preferred
    )
    established = rules.established(world, group)
    if transaction is not None:
        if not getattr(
            game, "_ww_population_transaction", False
        ) or transaction is not getattr(game, "_ww_population_lease", None):
            raise ValueError("The foreign population transaction lease changed")
    if established and not chosen and not pool:
        return []
    if transaction is not None:
        if isinstance(transaction, Contacts) and not established:
            raise ValueError("A meeting cannot create a new Clan member")
        scope = nullcontext(transaction)
    elif established:
        scope = meeting(game, rng)
    else:
        scope = creating(owner, game, rng)
    with scope as snapshot:
        while len(chosen) < count:
            if pool:
                cat = rng.choice(pool)
                if not any(cat is value for value in pool):
                    raise ValueError("The foreign participant selection changed")
                pool = [value for value in pool if value is not cat]
            elif established:
                break
            else:
                cat = introduce(actor, group, role, owner, game)
            chosen.append(cat)
        if isinstance(snapshot, Contacts):
            snapshot.remember(actor, chosen)
        rules.store_links(actor, group, role, chosen)
        for cat in chosen:
            if cat.ID not in actor.relationships:
                actor.create_one_relationship(cat)
            if actor.ID not in cat.relationships:
                cat.create_one_relationship(actor)
        return chosen
