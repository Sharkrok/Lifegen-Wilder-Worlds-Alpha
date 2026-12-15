from copy import deepcopy

KEY = "brook_encounter_links"
ROLES = frozenset(
    (
        "rival",
        "cat",
        "patrol",
        "warrior",
        "apprentice",
        "medicine cat",
        "medicine cat apprentice",
        "leader",
        "deputy",
    )
)


def rank(cat):
    return str(getattr(cat.status.rank, "value", cat.status.rank))


def established(world, group):

    if group == "1":
        return True
    from .neighbor_life import FIELD, validate

    saved = getattr(world, FIELD, None)
    return saved is not None and group in validate(saved)["seeded"]


def links(actor):
    beginning = actor.history.beginning
    if beginning is None:
        return {}
    if not isinstance(beginning, dict):
        raise ValueError("Saved encounter history needs review")
    values = beginning.get(KEY, {})
    if not isinstance(values, dict):
        raise ValueError("Saved encounter links need review")
    return values


def valid(cat, actor, group, role):
    if (
        cat is None
        or cat is actor
        or cat.dead
        or cat.faded
        or str(cat.status.group_ID) != group
        or cat.status.is_outsider
    ):
        return False
    if role == "rival":
        return cat.moons >= 6 and abs(cat.moons - actor.moons) <= max(
            12, actor.moons * 0.5
        )
    expected = "warrior" if role in ("cat", "patrol") else role
    return rank(cat) == expected and cat.moons >= (
        6 if expected.endswith("apprentice") else 12
    )


def select(actor, group, role, count, registry, *, preferred=()):

    if (
        not isinstance(group, str)
        or not group
        or not isinstance(role, str)
        or role not in ROLES
        or type(count) is not int
        or count < 1
    ):
        raise ValueError("Unsupported foreign population request")
    if role in ("leader", "deputy") and count != 1:
        raise ValueError("A Clan has one official in this role")
    key = group + "|" + role
    known = links(actor).get(key, [])
    if not isinstance(known, list) or any(
        not isinstance(value, str) or not value for value in known
    ):
        raise ValueError("Saved encounter participant identities need review")
    pool = [cat for cat in registry.values() if valid(cat, actor, group, role)]
    if role in ("leader", "deputy") and len(pool) > 1:
        raise ValueError("Conflicting foreign Clan officials need review")
    chosen = []
    for cat in (*preferred, *(registry.get(value) for value in known)):
        if (
            cat is None
            or registry.get(str(cat.ID)) is not cat
            or not valid(cat, actor, group, role)
        ):
            continue
        if not any(cat is previous for previous in chosen):
            chosen.append(cat)
        if len(chosen) == count:
            break
    return chosen, [
        cat for cat in pool if not any(cat is previous for previous in chosen)
    ]


def generation_spec(actor, role, maximum_moons):
    if (
        not isinstance(role, str)
        or role not in ROLES
        or type(maximum_moons) is not int
        or maximum_moons < 13
    ):
        raise ValueError("Unsupported foreign population age policy")
    if type(actor.moons) is not int or actor.moons < 0:
        raise ValueError("Unsupported actor age")
    requested = "warrior" if role in ("rival", "cat", "patrol") else role
    if role == "rival":
        age = max(6, min(actor.moons, maximum_moons - 1))
        requested = "apprentice" if age < 12 else "warrior"
        if abs(age - actor.moons) > max(12, actor.moons * 0.5):
            raise ValueError(
                "No age-appropriate peer is available within the lifespan policy"
            )
    elif requested.endswith("apprentice"):
        age = max(6, min(11, actor.moons))
    else:
        age = max(12, min(96, actor.moons, maximum_moons - 1))
    return dict(rank=requested, moons=age)


def store_links(actor, group, role, chosen):
    values = deepcopy(links(actor))
    values[group + "|" + role] = [cat.ID for cat in chosen]
    beginning = (
        deepcopy(actor.history.beginning) if actor.history.beginning is not None else {}
    )
    beginning[KEY] = values
    actor.history.beginning = beginning
