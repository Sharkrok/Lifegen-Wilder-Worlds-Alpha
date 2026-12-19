from .hearing_jurisdiction import current_group, shunned


def permitted(cat, world):
    if cat is None:
        return False
    group = current_group(cat, world)

    return group is None or not shunned(cat, group)


def require(cat, world):
    if not permitted(cat, world):
        raise ValueError("This cat must await the Clan's judgment before leaving.")
