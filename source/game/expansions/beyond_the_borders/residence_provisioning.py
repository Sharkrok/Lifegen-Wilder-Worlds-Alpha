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


def hunt(game, groups, prey_config, randint):

    pile = game.clan.freshkill_pile
    if pile is None or game.clan.game_mode not in ("expanded", "cruel season"):
        return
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
            amount += randint(*limits)
        if amount:
            with resource_scope(game, context):
                pile.add_freshkill(amount, apply_outsider_yield=False)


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
