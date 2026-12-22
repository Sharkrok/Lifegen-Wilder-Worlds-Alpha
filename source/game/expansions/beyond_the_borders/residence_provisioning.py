from wilder_worlds_core.medical_care import presence_scope

from .residence_resources import resource_scope


def requirement(cat, rank, game, requirements, condition_increase):

    amount = requirements[rank]
    if (
        game.clan is not None
        and game.clan.game_mode == "cruel season"
        and "pregnant" not in cat.injuries
    ):
        with presence_scope(game, (cat,)):
            if cat.not_working():
                amount += condition_increase
    return amount


def feeding_order(native, cats):

    result = list(native)
    ranks = {str(cat.status.rank) for cat in cats}
    for rank in ("loner", "rogue", "kittypet"):
        if rank in ranks and rank not in result:
            result.append(rank)
    return result


def outside_groups(owner, game):
    groups = {}
    for cat in list(owner.all_cats.values()):
        if cat.dead or getattr(cat, "faded", False):
            continue
        kind = str(cat.status.group)
        if kind not in ("loner_group", "rogue_group", "household", ""):
            continue
        identifier = cat.status.group_ID
        if owner.all_cats.get(cat.ID) is not cat:
            raise ValueError("Provisioning requires registered resident identities.")
        if (
            not cat.status.is_outsider
            or kind
            and game.used_group_IDs.get(identifier) != kind
            or not kind
            and identifier is not None
        ):
            raise ValueError("Outsider food residence needs review.")
        identity = (identifier, cat.ID if identifier is None else None)
        if (
            identity in groups
            and groups[identity][0]["residence"]["group_type"] != kind
        ):
            raise ValueError("Outsider food residence has conflicting types.")
        context = dict(
            category="lifegen",
            player_ref=cat,
            residence=dict(
                kind="outside", group=identifier, group_type=kind, player=cat.ID
            ),
        )
        groups.setdefault(identity, (context, []))[1].append(cat)
    return [
        groups[identity]
        for identity in sorted(groups, key=lambda row: (row[0] or "", row[1] or ""))
    ]


def _dependent_kits(game, groups):
    from types import SimpleNamespace

    from wilder_worlds_core.kit_care import direct_carers
    from wilder_worlds_core.refuge_move import KEY, outside_together
    from wilder_worlds_core.services import optional_callback

    solitary = {
        cat.ID: (cat, context)
        for context, residents in groups
        if context["residence"]["group"] is None
        for cat in residents
    }
    owner = SimpleNamespace(all_cats={key: cat for key, (cat, _) in solitary.items()})
    away = optional_callback(game, "native.camp.away_on_journey")
    dependents = {}
    for kit, context in solitary.values():
        if kit.moons >= 12:
            continue
        history = getattr(getattr(kit, "history", None), "beginning", None) or {}
        if not history.get(KEY) or (away and away(kit)):
            continue
        for parent in direct_carers(kit, owner):
            if (outside_together(kit, parent) and not (away and away(parent))
                    and not parent.not_working()):
                dependents.setdefault(parent.ID, []).append(context)
                break
    return dependents


def _share_catch(game, home, kits, amount, limits, randint):
    pile = game.clan.freshkill_pile
    shares = []
    for context in kits:
        with resource_scope(game, context):
            missing = max(0, pile.amount_food_needed() - pile.total_amount)
            if missing:
                shares.append((context, missing))
    if not shares:
        return amount

    with resource_scope(game, home):
        needed = max(0, pile.amount_food_needed() - pile.total_amount)
    needed += sum(portion for _, portion in shares)
    for _ in range(3):
        if amount >= needed:
            break
        amount += randint(*limits)
    for context, portion in shares:
        if amount <= 0:
            break
        portion = min(amount, portion)
        with resource_scope(game, context):
            pile.add_freshkill(portion, apply_outsider_yield=False)
        amount -= portion
    return amount


def hunt(game, groups, prey_config, randint):

    pile = game.clan.freshkill_pile
    if pile is None or game.clan.game_mode not in ("expanded", "cruel season"):
        return
    dependents = _dependent_kits(game, groups)
    family_catches = []
    for context, residents in groups:
        if context["residence"]["group_type"] == "household":
            continue
        amount = 0
        for cat in residents:
            if cat.moons < 6 or cat.not_working():
                continue
            limits = prey_config[
                "auto_apprentice_prey" if cat.moons < 12 else "auto_warrior_prey"
            ]
            caught = randint(*limits)
            if cat.ID in dependents:
                family_catches.append((context, dependents[cat.ID], caught, limits))
            else:
                amount += caught
        if amount:
            with resource_scope(game, context):
                pile.add_freshkill(amount, apply_outsider_yield=False)

    for context, kits, caught, limits in family_catches:
        remaining = _share_catch(game, context, kits, caught, limits, randint)
        if remaining:
            with resource_scope(game, context):
                pile.add_freshkill(remaining, apply_outsider_yield=False)


def households(game, groups):

    pile = game.clan.freshkill_pile
    if pile is None or game.clan.game_mode not in ("expanded", "cruel season"):
        return
    for context, residents in groups:
        if context["residence"]["group_type"] != "household":
            continue
        with resource_scope(game, context):
            amount = max(0, pile.amount_food_needed() * 2 - pile.total_amount)
            if amount:
                pile.add_freshkill(amount, apply_outsider_yield=False)
