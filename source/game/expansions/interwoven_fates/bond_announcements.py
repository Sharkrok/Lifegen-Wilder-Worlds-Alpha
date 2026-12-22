from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, official


STRICT = frozenset(("strict", "righteous", "loyal", "responsible"))
SYMPATHETIC = frozenset(("compassionate", "loving", "benevolent", "empathetic"))


def reaction(clan, leader):
    temperament = getattr(clan, "temperament", ())
    if not isinstance(temperament, str):
        temperament = " ".join(str(value) for value in temperament)
    temperament = temperament.casefold()
    trait = str(leader.personality.trait).casefold() if leader is not None else ""
    if trait in STRICT or any(
        word in temperament for word in ("proud", "wary", "bloodthirsty", "aggressive")
    ):
        return "hostile"
    if trait in SYMPATHETIC or any(
        word in temperament for word in ("kind", "gracious", "amiable", "mellow")
    ):
        return "sympathetic"
    return "uneasy"


def describe(pair, first, second, owner, game):

    if not pair["revealed"] or pair["stage"] != "secret_mates":
        return "", []
    world = game.clan
    memberships = [current_group(cat, world) for cat in (first, second)]
    if (
        None in memberships
        or memberships[0] == memberships[1]
        or any(owner.all_cats.get(str(cat.ID)) is not cat for cat in (first, second))
    ):
        raise ValueError("The public cross-Clan bond participants have changed.")
    registered = groups(world)
    lines, snapshots = [], []
    for side, (group, local) in enumerate(zip(memberships, (first, second))):
        clan = registered[group]
        leader = official(owner, world, group, "leader")
        kind = reaction(clan, leader)
        name = str(clan.name)
        label = name if name.endswith("Clan") else name + "Clan"
        if kind == "hostile":
            line = (
                f'In {label}, an angry voice rises above the rest. "Whose side will '
                f'{local.name} take if we fight?"'
                if not side else
                f'"How can we trust {local.name} on a border patrol?" a cat in {label} snaps.'
            )
        elif kind == "sympathetic":
            line = (
                f'"It must be hard, always having to say goodbye," someone in {label} murmurs.'
                if not side else
                f'A cat in {label} speaks up for {local.name}. "Would you give up your mate that easily?"'
            )
        else:
            line = (
                f"In {label}, a few cats glance at {local.name}, then look away."
                if not side else
                f"A hush falls over {label}. No one quite knows what to say to {local.name}."
            )
        lines.append(line)
        snapshots.append(
            dict(
                group=group,
                clan=name,
                leader=leader.ID if leader is not None else None,
                reaction=kind,
            )
        )
    return " " + " ".join(lines), snapshots
