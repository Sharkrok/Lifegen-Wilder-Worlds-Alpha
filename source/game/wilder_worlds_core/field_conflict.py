from copy import deepcopy
from .clan_relations import groups, score
from .clan_wars import active, TRENDS


def validate(value, group, tick):
    if (
        not isinstance(value, dict)
        or set(value)
        != {"schema", "world", "group", "tick", "relations", "war", "trend"}
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value["world"], str)
        or not value["world"]
        or value["group"] != group
        or type(value["tick"]) is not int
        or value["tick"] != tick
        or not isinstance(value["relations"], dict)
        or any(
            not isinstance(i, str)
            or not i
            or i == group
            or type(n) is not int
            or not 0 <= n <= 30
            for i, n in value["relations"].items()
        )
        or value["war"] is not None
        and value["war"] not in value["relations"]
        or (
            value["trend"] is not None
            if value["war"] is None
            else value["trend"] not in TRENDS
        )
    ):
        raise ValueError(
            "The saved departure conflict needs review. Its original data has been preserved."
        )
    return value


def capture(game, group, tick):
    world = game.clan
    clans = groups(world)
    war = active(world, group)
    value = dict(
        schema=1,
        world=str(world.name),
        group=group,
        tick=tick,
        relations={key: score(world, group, key) for key in clans if key != group},
        war=war.opponent if war else None,
        trend=war.trend if war else None,
    )
    return validate(value, group, tick)


def recorded(outing, game, group):
    value = outing.get("conflict_context")
    try:
        validate(value, group, outing.get("tick"))
    except ValueError:
        return None
    if (
        value["world"] != str(game.clan.name)
        or not set(value["relations"]) <= groups(game.clan).keys()
    ):
        return None
    return deepcopy(value)
