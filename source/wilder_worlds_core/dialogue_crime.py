from .hearing_jurisdiction import current_group, shunned


def present_member(cat, world):
    group = current_group(cat, world)
    return (
        group is not None
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
    )


def same_case(one, two):
    return all(
        getattr(one, field) == getattr(two, field)
        for field in ("killer", "victim", "moon", "occurrence")
    )


def public_case_known(observer, case, world, registry):

    if registry.get(str(observer.ID)) is not observer or not present_member(
        observer, world
    ):
        return False
    group = current_group(observer, world)
    from integration.core_features.murders import cases

    histories = {
        identifier: cat.history.murder
        for identifier in (case.killer, case.victim)
        if (cat := registry.get(identifier)) is not None
    }
    try:
        return any(
            same_case(row, case) and row.clan_knows is True
            for row in cases(histories, group=group)
        )
    except (AttributeError, TypeError, ValueError, KeyError):
        return False


def shared_shunning(killer, observer, world):
    group = current_group(observer, world)
    return (
        group is not None
        and present_member(observer, world)
        and current_group(killer, world) == group
        and shunned(killer, group)
    )
