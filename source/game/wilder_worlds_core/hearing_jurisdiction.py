from .clan_relations import FOUNDING_GROUP


DISCLOSED_TO = "ww_hearing_clans"


def case_group(row):
    return row.get("clan_group", FOUNDING_GROUP)


def member(cat, group):
    if group is None or cat is None or cat.dead or getattr(cat, "faded", False):
        return False
    if group == FOUNDING_GROUP:
        return cat.status.alive_in_player_clan
    return not cat.status.is_outsider and str(cat.status.group_ID) == group


def registered(world, group):
    return group == FOUNDING_GROUP or any(
        str(clan.group_ID) == group for clan in getattr(world, "all_other_clans", ())
    )


def current_group(cat, world):
    if cat is None:
        return None
    group = str(cat.status.group_ID)
    return group if registered(world, group) and member(cat, group) else None


def council_group(owner, game, accused):
    actor = game.clan.your_cat
    group = current_group(actor, game.clan)
    if (
        group is None
        or owner.all_cats.get(str(actor.ID)) is not actor
        or not member(accused, group)
    ):
        raise ValueError("The hearing participants are unavailable")
    return group


def official(owner, world, group, rank):
    if group == FOUNDING_GROUP:
        cat = getattr(world, rank, None)
        return cat if member(cat, group) else None
    candidates = [
        cat
        for cat in owner.all_cats.values()
        if member(cat, group) and str(cat.status.rank) == rank
    ]
    return candidates[0] if len(candidates) == 1 else None


def shunned(cat, group):
    status = cat.status
    value = getattr(status, "is_shunned", False)
    if not callable(value):
        return value
    if hasattr(status, "get_standing_with_group"):
        return value(group)
    return value()


def disclosure_groups(reveal):
    if reveal.get("to_clan") is not True:
        return ()
    groups = reveal.get(DISCLOSED_TO, [FOUNDING_GROUP])
    if (
        not isinstance(groups, list)
        or any(not isinstance(group, str) or not group for group in groups)
        or len(groups) != len(set(groups))
    ):
        raise ValueError("The saved crime disclosure needs review")
    return groups


def record_disclosure(cat, world, reveal):

    previous = set(disclosure_groups(reveal))
    if (group := current_group(cat, world)) is not None:
        previous.add(group)
    reveal.update(to_clan=True, **{DISCLOSED_TO: sorted(previous)})
