import random

from .hearing_jurisdiction import member
from .population_transaction import creating


def residents(owner, group):
    return [
        cat
        for cat in owner.all_cats.values()
        if member(cat, group)
        and not cat.faded
        and not getattr(cat, "example", False)
        and cat.moons >= 0
    ]


def neighboring_rosters(owner, groups):
    # Keep registry order for the weekly draw. Take a fresh snapshot after
    # encounters, since a cat may have moved or died in the meantime.
    rosters = {group: [] for group in groups}
    for cat in owner.all_cats.values():
        if cat.dead or cat.faded or getattr(cat, "example", False) or cat.moons < 0:
            continue
        group = str(cat.status.group_ID)
        if group in rosters and member(cat, group):
            rosters[group].append(cat)
    return rosters


def population(home_size, season, rng):
    # Use the selected Clan's actual roster, rather than giving every neighbor
    # the same large population regardless of the world the player chose.
    size = max(8, round(max(8, home_size) * rng.uniform(0.8, 1.2)))
    apprentices = rng.randint(max(1, size // 12), max(2, size // 5))
    kit_limit = max(2, size // (8 if season == "Leaf-bare" else 5))
    kits = rng.randint(0, kit_limit)
    elders = rng.randint(0, max(1, size // 10))
    medicine = 2 if size >= 35 and rng.random() < 0.35 else 1
    warriors = max(3, size - 2 - medicine - apprentices - kits - elders)
    return dict(warriors=warriors, apprentices=apprentices, kits=kits,
                elders=elders, medicine=medicine)


def mentors(owner, group, *, roster=None):
    if roster is None:
        roster = residents(owner, group)
    for apprentice in roster:
        if not apprentice.status.rank.is_any_apprentice_rank():
            continue
        if apprentice.status.is_shunned(group):
            apprentice.update_mentor(clear=True)
            continue
        eligible = [cat for cat in roster if apprentice.is_valid_mentor(cat)]
        current = owner.all_cats.get(apprentice.mentor)
        if current in eligible:
            if apprentice.ID not in current.apprentice:
                current.apprentice.append(apprentice.ID)
            continue
        if not eligible:
            apprentice.update_mentor(clear=True)
            continue
        working = [cat for cat in eligible if not cat.not_working()]
        teacher = min(
            working or eligible, key=lambda cat: (len(cat.apprentice), str(cat.ID))
        )
        apprentice.update_mentor(teacher.ID)


def ensure(game, owner, *, initialize=None):

    from .neighbor_life import read, write, observe
    from integration.quarter_moon.clock import Calendar
    from scripts.cat.enums import CatRank, CatSocial
    from scripts.events_module.consequences import create_new_cat

    world = read(game.clan)
    missing = [
        clan
        for clan in game.clan.all_other_clans
        if str(clan.group_ID) not in world["seeded"]
    ]
    if not missing:
        if initialize is not None:
            initialize(owner, game)
        return False
    home_size = len(residents(owner, "1"))
    with creating(owner, game, random):
        for clan in missing:
            group = str(clan.group_ID)
            roster = residents(owner, group)
            rng = random.Random(world["save_id"] + ":population:" + group)
            counts = population(home_size, game.clan.current_season, rng)
            target = counts["warriors"]

            def create(role, age, parents=()):
                selected = getattr(
                    getattr(game, "_wilder_worlds_runtime", None), "selected", ()
                )
                encounter = (
                    {"_ww_known_encounter": False}
                    if "beyond-the-borders" in selected
                    else {}
                )
                cat = create_new_cat(
                    owner,
                    outside=True,
                    new_name=True,
                    original_social=CatSocial.CLANCAT,
                    original_group=group,
                    rank=CatRank(role),
                    moons=age,
                    backstory="clanborn",
                    parent1=parents[0].ID if parents else None,
                    parent2=parents[1].ID if parents else None,
                    _ww_preserve_origin_rank=True,
                    **encounter,
                )[0]
                if str(cat.status.rank) != role or str(cat.status.group_ID) != group:
                    raise ValueError(
                        "Neighboring Clan generation changed the requested residence or role"
                    )
                cat.name.status = cat.status.rank
                cat._ww_weekly_age = Calendar(cat.moons).encode()
                current = Calendar.load(
                    game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                ).tick
                cat._ww_weekly_birth_cooldown = dict(
                    schema=1, due=current + 4 * cat.birth_cooldown, last_tick=current
                )
                cat.pronouns
                owner.outside_cats[cat.ID] = cat
                cat.create_inheritance_new_cat()
                roster.append(cat)
                return cat

            for role, count, low, high in (
                ("leader", 1, 40, 110),
                ("deputy", 1, 30, 100),
                ("medicine cat", counts["medicine"], 30, 120),
                ("warrior", target, 15, 110),
                ("elder", counts["elders"], 120, 150),
            ):
                for _ in range(
                    max(0, count - sum(str(c.status.rank) == role for c in roster))
                ):
                    create(role, rng.randint(low, high))

            adults = [
                cat
                for cat in roster
                if str(cat.status.rank) == "warrior"
                and 24 <= cat.moons <= 90
                and not cat.mate
            ]
            rng.shuffle(adults)
            pairs = []
            while adults and len(pairs) < 6:
                left = adults.pop()
                right = next(
                    (
                        cat
                        for cat in adults
                        if cat.gender != left.gender
                        and left.is_potential_mate(cat)
                        and cat.is_potential_mate(left)
                    ),
                    None,
                )
                if right is None:
                    continue
                adults.remove(right)
                left.set_mate(right)
                pairs.append((left, right))
            used_parents = set()
            for role, count, low, high in (
                ("apprentice", counts["apprentices"], 6, 11),
                ("kitten", counts["kits"], 1, 5),
            ):
                remaining = max(0, count - sum(str(c.status.rank) == role for c in roster))
                while remaining:
                    age = rng.randint(low, high)
                    suitable = [pair for pair in pairs
                                if pair[0].ID not in used_parents
                                and all(parent.moons - age >= 24 for parent in pair)]
                    parents = rng.choice(suitable) if suitable else ()
                    if parents:
                        used_parents.update(parent.ID for parent in parents)
                    # Littermates share an age; unrelated pupils need not form
                    # one identical age cohort in every Clan.
                    litter = min(remaining, rng.randint(1, 3))
                    for _ in range(litter):
                        create(role, age, parents)
                    remaining -= litter
            mentors(owner, group)
            world["seeded"][group] = dict(
                target_warriors=target,
                established_tick=Calendar.load(
                    game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
                ).tick,
            )
        if initialize is not None:
            initialize(owner, game)

        observe(world, game, owner.all_cats, baseline=True)
        write(game.clan, world)
    return True
