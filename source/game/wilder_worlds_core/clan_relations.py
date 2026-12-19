KEY = "ww_neighbor_relations"
FIELD = "_ww_neighbor_relations"
NEUTRAL = 15
FOUNDING_GROUP = "1"


def groups(clan):
    return {
        FOUNDING_GROUP: clan,
        **{
            str(other.group_ID): other for other in getattr(clan, "all_other_clans", ())
        },
    }


def _validated(value, clan):
    neighbors = {str(other.group_ID) for other in clan.all_other_clans}
    if not isinstance(value, dict):
        raise ValueError("Saved relations between neighboring Clans need review")
    for key, score in value.items():
        parts = key.split("|") if isinstance(key, str) else []
        if (
            len(parts) != 2
            or parts[0] >= parts[1]
            or FOUNDING_GROUP in parts
            or not set(parts) <= neighbors
            or type(score) is not int
            or not 0 <= score <= 30
        ):
            raise ValueError(
                "A saved relationship between neighboring Clans needs review"
            )
    return dict(value)


def restore(clan, data):
    if KEY in data:
        setattr(clan, FIELD, _validated(data[KEY], clan))


def save(clan, data):
    if (value := getattr(clan, FIELD, None)) is not None:
        data[KEY] = _validated(value, clan)


def _pair(clan, first, second):
    registered = groups(clan)
    if first == second or first not in registered or second not in registered:
        raise ValueError("Both Clans must be distinct and available")
    if FOUNDING_GROUP in (first, second):
        return registered[second if first == FOUNDING_GROUP else first], None
    return None, "|".join(sorted((first, second)))


def score(clan, first, second):
    neighbor, key = _pair(clan, first, second)
    if neighbor is not None:
        return neighbor.relations
    return getattr(clan, FIELD, {}).get(key, NEUTRAL)


def change(game, first, second, amount):
    clan = game.clan
    neighbor, key = _pair(clan, first, second)
    if neighbor is not None:
        before = neighbor.relations
        neighbor.relations = max(0, min(30, before + amount))
        return neighbor.relations - before
    pairs = _validated(getattr(clan, FIELD, {}), clan)
    before = pairs.get(key, NEUTRAL)
    pairs[key] = max(0, min(30, before + amount))
    setattr(clan, FIELD, pairs)
    return pairs[key] - before
