from . import vengeance_clans as clans
from wilder_worlds_core.refuge_family import parents


def children(parent, owner, group):

    result = []
    native = set(map(str, getattr(parent, "get_children", lambda: [])()))
    for cat in owner.all_cats.values():
        if cat.moons >= 6 or not clans.member(cat, group):
            continue
        known = parent.ID in parents(cat, parent)
        if known or cat.ID in native and not hasattr(cat, "parent1"):
            result.append(cat)
    return result


def staying_parents(kit, moving, owner, group):
    known = set(parents(kit, kit))
    for identifier in moving:
        known.update(parents(kit, owner.all_cats[identifier]))
    return [
        owner.all_cats[i]
        for i in sorted(known - moving)
        if i in owner.all_cats
        and owner.all_cats[i].moons >= 12
        and clans.member(owner.all_cats[i], group)
    ]


def carer_available(parent, game):
    return clans.on_site(parent, game) and not parent.not_working()


def extend(plan, owner, game, rng):

    group = plan["home_group"]
    moving = set([plan["fugitive_id"], *plan["companion_ids"]])
    dependents = {}
    permissions = {}
    staying = []
    for identifier in sorted(moving):
        parent = owner.all_cats[identifier]
        for kit in children(parent, owner, group):
            dependents.setdefault(kit.ID, []).append(identifier)
    for identifier, carriers in dependents.items():
        kit = owner.all_cats[identifier]
        others = staying_parents(kit, moving, owner, group)
        carers = [cat for cat in others if carer_available(cat, game)]

        if game.clan.your_cat in others:
            if game.clan.your_cat not in carers:
                return None
            moving.discard(identifier)
            staying.append(identifier)
            continue

        if identifier not in moving and carers:
            staying.append(identifier)
            continue
        if not clans.on_site(kit, game):
            return None
        allowed = True
        for parent in others:
            if not clans.on_site(parent, game):
                return None
            speaker = owner.all_cats[carriers[0]]
            rel = parent.relationships.get(speaker.ID)
            chance = min(
                0.95,
                max(
                    0.05,
                    0.45
                    + getattr(rel, "trust", 0) / 250
                    + getattr(rel, "like", 0) / 300,
                ),
            )
            roll = rng.random()
            if type(roll) not in (int, float) or not 0 <= roll < 1:
                raise ValueError("The dependent-care answer needs review.")
            answer = dict(
                agreed=roll < chance, chance=chance, roll=roll, speaker=speaker.ID
            )
            permissions.setdefault(identifier, {})[parent.ID] = answer
            allowed = allowed and answer["agreed"]
        if not allowed:
            if not carers:
                return None
            moving.discard(identifier)
            staying.append(identifier)
        else:
            moving.add(identifier)
    return dict(
        plan,
        companion_ids=sorted(moving - {plan["fugitive_id"]}),
        dependent_care=dict(
            version=1,
            dependents=dependents,
            permissions=permissions,
            staying=sorted(staying),
        ),
    )


def error(plan, ids, owner, game):

    group = plan.get(
        "home_group", str(owner.all_cats[plan["fugitive_id"]].status.group_ID)
    )
    moving = set(ids)
    saved = plan.get("dependent_care", {})
    if (
        not isinstance(saved, dict)
        or saved
        and (
            saved.get("version") != 1 or not isinstance(saved.get("permissions"), dict)
        )
    ):
        raise ValueError("The saved escape dependent-care agreement needs review.")
    permissions = saved.get("permissions", {})
    for identifier in saved.get("dependents", {}):
        kit = owner.all_cats.get(identifier)
        if (
            identifier in plan["companion_ids"]
            and identifier not in moving
            and kit is not None
            and kit.moons < 6
            and clans.member(kit, group)
            and not any(
                carer_available(cat, game)
                for cat in staying_parents(kit, moving, owner, group)
            )
        ):
            return "previously_carried_kit_needs_new_care_plan"
    dependent_ids = set()
    for identifier in moving:
        for kit in children(owner.all_cats[identifier], owner, group):
            dependent_ids.add(kit.ID)
            others = staying_parents(kit, moving, owner, group)
            if kit.ID not in moving:
                if not any(carer_available(cat, game) for cat in others):
                    return "dependent_kit_needs_travelling_family_or_present_parent"
            elif any(
                not permissions.get(kit.ID, {}).get(parent.ID, {}).get("agreed")
                for parent in others
            ):
                return "other_parent_has_not_agreed_to_kit_leaving"

    if any(owner.all_cats[i].moons < 6 and i not in dependent_ids for i in moving):
        return "dependent_kit_has_no_travelling_parent"
    return ""
