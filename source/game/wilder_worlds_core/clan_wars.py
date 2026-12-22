from copy import deepcopy
from dataclasses import dataclass

from . import clan_relations
from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group


KEY = "ww_neighbor_wars"
FIELD = "_ww_neighbor_wars"
TRENDS = ("rel_up", "neutral", "rel_down")
_CALM = {"mellow", "amiable", "gracious"}
_MESSAGES = {
    "start": "{first} and {second} are now at war.",
    "rel_up": "Tensions ease between {first} and {second}, though the war continues.",
    "neutral": "The war between {first} and {second} continues.",
    "rel_down": "Hostilities deepen between {first} and {second}.",
    "end": "{first} and {second} agree to end their war.",
}


@dataclass(frozen=True)
class War:
    opponent: str
    trend: str


def native_enemy(world):
    war = getattr(world, "war", None)
    if not isinstance(war, dict) or war.get("at_war") is not True:
        return None
    registered = groups(world)
    for key in ("enemy_group_id", "enemy_id"):
        if war.get(key) is not None:
            enemy = str(war[key])
            return enemy if enemy in registered and enemy != FOUNDING_GROUP else None
    enemy = war.get("enemy")
    if not isinstance(enemy, str) or not enemy:
        return None
    if enemy in registered and enemy != FOUNDING_GROUP:
        return enemy
    matches = [
        group
        for group, clan in registered.items()
        if group != FOUNDING_GROUP
        and enemy in (str(clan.name), str(clan.name).removesuffix("Clan") + "Clan")
    ]
    return matches[0] if len(matches) == 1 else None


def native_opponent(world):
    enemy = native_enemy(world)
    return groups(world)[enemy] if enemy is not None else None


def start_native(world, clan):
    world.war.update(
        at_war=True,
        enemy=clan.name,
        enemy_group_id=str(clan.group_ID),
        duration=0,
        ww_trend="rel_down",
    )


def end_native(world):
    world.war.update(at_war=False, enemy=None, duration=0)
    world.war.pop("enemy_group_id", None)
    world.war.pop("enemy_id", None)
    world.war.pop("ww_trend", None)


def target_group(world, target):
    if target is None:
        return None
    if target is world:
        return FOUNDING_GROUP
    group = str(getattr(target, "group_ID", None))
    native = groups(world).get(group)
    return (
        group
        if native is not None
        and (target is native or getattr(target, "clan", None) is native)
        else None
    )


def _pair(first, second):
    return "|".join(sorted((first, second)))


def _review(world, state):
    if (
        not isinstance(state, dict)
        or set(state) != {"moon", "pairs"}
        or type(state["moon"]) is not int
        or not 0 <= state["moon"] <= world.age
        or not isinstance(state["pairs"], dict)
    ):
        raise ValueError("Saved neighboring Clan wars need review")
    registered = groups(world)
    occupied = set()
    for key, row in state["pairs"].items():
        parts = key.split("|") if isinstance(key, str) else []
        if (
            len(parts) != 2
            or parts[0] >= parts[1]
            or FOUNDING_GROUP in parts
            or not set(parts) <= registered.keys()
            or occupied.intersection(parts)
            or not isinstance(row, dict)
            or set(row) != {"initiator", "started", "duration", "trend"}
            or row["initiator"] not in parts
            or type(row["started"]) is not int
            or not 0 <= row["started"] <= state["moon"]
            or type(row["duration"]) is not int
            or not 0 <= row["duration"] <= state["moon"] - row["started"]
            or row["trend"] not in TRENDS
        ):
            raise ValueError("A saved neighboring Clan war needs review")
        occupied.update(parts)
    return state


def restore(world, data):
    if KEY in data:
        setattr(world, FIELD, deepcopy(_review(world, data[KEY])))


def save(world, data):
    if (state := getattr(world, FIELD, None)) is not None:
        data[KEY] = deepcopy(_review(world, state))


def foreign_occupied(world, group):
    return any(
        group in key.split("|") for key in getattr(world, FIELD, {}).get("pairs", ())
    )


def _war_row(world, group):
    if group is None:
        return None, None
    enemy = native_enemy(world)
    if enemy is not None and group in (FOUNDING_GROUP, enemy):
        return (enemy if group == FOUNDING_GROUP else FOUNDING_GROUP), world.war
    for key, row in getattr(world, FIELD, {}).get("pairs", {}).items():
        first, second = key.split("|")
        if group in (first, second):
            return (second if group == first else first), row
    return None, None


def active(world, group, *, native_trend=None):
    opponent, row = _war_row(world, group)
    if row is None:
        return None
    trend = (
        row.get("trend")
        if FOUNDING_GROUP not in (group, opponent)
        else row.get("ww_trend", native_trend)
    )
    return War(opponent, trend if trend in TRENDS else "rel_down")


def at_war_with(world, first, second):
    opponent, _ = _war_row(world, first)
    return opponent is not None and opponent == second


def duration(world, group):
    _, row = _war_row(world, group)
    return row.get("duration", 0) if row is not None else None


def threshold(temperament, *, start):
    if _CALM.intersection(temperament):
        return 3 if start else 7
    if "bloodthirsty" in temperament:
        return 10 if start else 12
    return 5 if start else 10


def advance(game, rng, event_factory, translate, *, guarded=()):

    world = game.clan
    moon = world.age
    group = current_group(world.your_cat, world)
    state = getattr(world, FIELD, None)
    if moon <= 4 or (state is None and group in (None, FOUNDING_GROUP)):
        return
    if state is not None and _review(world, state)["moon"] == moon:
        return
    pairs = deepcopy(state["pairs"]) if state is not None else {}
    registered = groups(world)
    occupied = {part for key in pairs for part in key.split("|")}
    enemy = native_enemy(world)
    if enemy is not None:
        occupied.add(enemy)
    updates = []
    notices = []
    for key, row in list(pairs.items()):
        first, second = key.split("|")
        opponent = second if row["initiator"] == first else first
        standing = clan_relations.score(world, first, second)
        ending = (
            threshold(registered[opponent].temperament, start=False) - row["duration"]
        )
        if row["duration"] > 1 and standing >= ending:
            del pairs[key]
            action, delta = "end", 2
        else:
            action = "neutral" if frozenset((first, second)) in guarded else rng.choice(TRENDS)
            row.update(duration=row["duration"] + 1, trend=action)
            delta = (
                2
                if action == "rel_up"
                else -1
                if action == "rel_down" and standing > 1
                else 0
            )
        updates.append((first, second, delta))
        if group in (first, second):
            notices.append((first, second, action))
    if group not in (None, FOUNDING_GROUP) and group not in occupied:
        for neighbor, clan in registered.items():
            if neighbor in occupied or neighbor in (FOUNDING_GROUP, group):
                continue
            if frozenset((group, neighbor)) in guarded:
                continue
            standing = clan_relations.score(world, group, neighbor)
            if standing <= threshold(clan.temperament, start=True) and not int(
                rng.random() * standing
            ):
                pairs[_pair(group, neighbor)] = dict(
                    initiator=group, started=moon, duration=0, trend="rel_down"
                )
                notices.append((group, neighbor, "start"))
                break
    proposed = _review(world, dict(moon=moon, pairs=pairs))
    events = [
        event_factory(
            _MESSAGES[action].format(
                first=translate(
                    "general.clan",
                    name=str(registered[first].name).removesuffix("Clan"),
                ),
                second=translate(
                    "general.clan",
                    name=str(registered[second].name).removesuffix("Clan"),
                ),
            ),
            "other_clans",
        )
        for first, second, action in notices
    ]
    from .event_records import clan_notice

    for event in events:
        clan_notice(event, game, group)
    for first, second, delta in updates:
        if delta:
            clan_relations.change(game, first, second, delta)
    setattr(world, FIELD, proposed)
    game.cur_events_list.extend(events)
