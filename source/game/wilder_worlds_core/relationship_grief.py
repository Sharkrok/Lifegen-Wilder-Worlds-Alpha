from contextvars import ContextVar
from copy import copy, deepcopy
from functools import wraps
from hashlib import sha256
import json

from . import remembrance, death_episodes
from .hearing_jurisdiction import current_group
from .services import history_beginning

KEY = "ww_shared_loss_conversations"
VARIANTS = {
    "comfort_inc_med2": (
        "shared",
        "m_c and r_c share stories of a Clanmate they didn't realize they both miss.",
    ),
    "dislike_inc_high1": (
        "dismissal",
        "m_c overhears r_c say something awful about a dead Clanmate.",
    ),
}
_FRAME = ContextVar("ww_relationship_loss_frame", default=None)


def seal(value):
    return sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def valid(row):
    fields = {
        "schema",
        "world",
        "tick",
        "group",
        "scene",
        "first",
        "second",
        "cause",
        "cause_name",
        "episode",
        "first_loss",
        "second_loss",
        "second_feelings",
        "chance",
        "roll",
        "id",
    }
    if (
        not isinstance(row, dict)
        or set(row) != fields
        or type(row["schema"]) is not int
        or row["schema"] != 1
        or type(row["tick"]) is not int
        or row["tick"] < 0
        or row["scene"] not in ("shared", "dismissal")
        or any(
            not isinstance(row[key], str) or not row[key]
            for key in (
                "world",
                "group",
                "first",
                "second",
                "cause",
                "cause_name",
                "episode",
                "id",
            )
        )
        or len({row["first"], row["second"], row["cause"]}) != 3
        or not remembrance.valid_loss(row["first_loss"], row["tick"])
        or row["first_loss"]["cause"] != row["cause"]
        or row["first_loss"]["episode"] != row["episode"]
        or type(row["chance"]) not in (int, float)
        or not 0 < row["chance"] <= 1
        or type(row["roll"]) not in (int, float)
        or not 0 <= row["roll"] < row["chance"]
    ):
        return False
    if row["scene"] == "shared":
        if (
            not remembrance.valid_loss(row["second_loss"], row["tick"])
            or row["second_loss"]["cause"] != row["cause"]
            or row["second_loss"]["episode"] != row["episode"]
            or row["second_feelings"] is not None
        ):
            return False
    else:
        feelings = row["second_feelings"]
        if (
            row["second_loss"] is not None
            or not isinstance(feelings, dict)
            or set(feelings) != {"like", "trust"}
            or any(
                type(value) not in (int, float) or not -100 <= value <= 100
                for value in feelings.values()
            )
            or min(feelings.values()) > -25
        ):
            return False
    return row["id"] == seal({key: value for key, value in row.items() if key != "id"})


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("records"), list)
        or any(
            not valid(row) or cat.ID not in (row["first"], row["second"])
            for row in value["records"]
        )
    ):
        raise ValueError("The saved conversations about lost companions need review.")
    return value


def known_loss(cat, cause, game):
    edge = cat.relationships.get(cause.ID)
    if edge is not None and min(edge.like, edge.trust, edge.comfort) <= -25:
        return None
    state = remembrance.book(cat)
    saved = (state or {}).get("losses", {}).get(death_episodes.token(cause))
    if remembrance.valid_loss(saved, remembrance.tick(game)) and remembrance.still_lost(
        saved, type(cat), game
    ):
        return deepcopy(saved)
    return remembrance.loss(cause, cat, game)


def candidates(relation, kind, game):
    first, second = relation.cat_from, relation.cat_to
    group = current_group(first, game.clan)
    from .childhood import present
    from .recovery_moments import contagious

    if (
        group is None
        or current_group(second, game.clan) != group
        or min(first.moons, second.moons) < 3
        or not all(
            present(cat, type(first), game) and not contagious(cat)
            for cat in (first, second)
        )
    ):
        return []
    now = remembrance.tick(game)
    for cat in (first, second):
        if any(
            row["world"] == str(game.clan.name)
            and row["tick"] == now
            and row["scene"] == kind
            and {row["first"], row["second"]} == {first.ID, second.ID}
            for row in book(cat)["records"]
        ):
            return []
    owner = type(first)
    pool = []
    from .death_knowledge import known

    for identifier in first.relationships:
        cause = owner.all_cats.get(identifier)
        if cause is None or cause in (first, second) or not cause.dead or cause.faded:
            continue
        first_loss = known_loss(first, cause, game)
        if first_loss is None:
            continue
        first_weight = remembrance.chance(first_loss, now)
        if not first_weight or not known(second, cause, game):
            continue
        second_loss = None
        feelings = None
        weight = first_weight
        if kind == "shared":
            second_loss = known_loss(second, cause, game)
            weight = (
                min(weight, remembrance.chance(second_loss, now))
                if second_loss is not None
                else 0
            )
        else:
            edge = second.relationships.get(cause.ID)
            if edge is None or min(edge.like, edge.trust) > -25:
                continue
            feelings = dict(like=edge.like, trust=edge.trust)
        if weight:
            pool.append((cause, first_loss, second_loss, feelings, weight))
    if not pool:
        return []

    chance = min(1, 20 * sum(row[4] for row in pool))
    roll = (
        int(seal([str(game.clan.name), now, sorted((first.ID, second.ID)), kind]), 16)
        / 2**256
    )
    return (
        [
            (cause, one, two, feelings, weight, chance, roll)
            for cause, one, two, feelings, weight in pool
        ]
        if roll < chance
        else []
    )


def filtered(original, relation, values, intensity, game):
    result = original(relation, values, intensity)
    revised = []
    for row in result:
        definition = VARIANTS.get(row.id)
        if definition is None or definition[1] not in row.interactions:
            revised.append(row)
            continue
        kind, text = definition
        pool = candidates(relation, kind, game)
        detached = copy(row)
        detached.interactions = list(row.interactions)
        if not pool:
            detached.interactions.remove(text)
        else:
            detached._ww_loss_context = (kind, text, pool)
        if detached.interactions:
            revised.append(detached)
    return revised


def adjusted(original, relation, text, game, rng):
    binding = getattr(relation.chosen_interaction, "_ww_loss_context", None)
    frame = _FRAME.get()
    if (
        binding is None
        or binding[1] != text
        or frame is None
        or frame["relation"] is not relation
    ):
        return original(relation, text)
    kind, _, pool = binding
    cause, one, two, feelings, _, chance, roll = rng.choices(
        pool, weights=[row[4] for row in pool]
    )[0]
    if not cause.dead or death_episodes.token(cause) != one["episode"]:
        raise ValueError(
            "The remembered cat’s death episode changed during the conversation."
        )
    name = str(cause.name)
    if kind == "shared":
        text = (
            f'“Sometimes I still turn to tell {name} something,” m_c admits. '
            '“Do you do that too?” r_c nods and moves a little closer.'
        )
    elif feelings["trust"] <= -25:
        text = (
            f'“I never could trust {name},” r_c says. '
            f'm_c turns away. “That’s not how I remember {name}.”'
        )
    else:
        text = (
            f'“I don’t miss {name},” r_c mutters. “Not for a heartbeat.” '
            'm_c flinches. “Well, I do.”'
        )
    source = dict(
        schema=1,
        world=str(game.clan.name),
        tick=remembrance.tick(game),
        group=current_group(relation.cat_from, game.clan),
        scene=kind,
        first=relation.cat_from.ID,
        second=relation.cat_to.ID,
        cause=cause.ID,
        cause_name=name,
        episode=one["episode"],
        first_loss=deepcopy(one),
        second_loss=deepcopy(two),
        second_feelings=deepcopy(feelings),
        chance=chance,
        roll=roll,
    )
    source["id"] = seal(source)
    if not valid(source):
        raise ValueError("The shared-loss conversation lost its actual source.")
    frame["source"] = source
    return original(relation, text)


def install(cls, game, rng):
    if getattr(cls, "_ww_loss_contexts", False):
        raise ValueError("Shared-loss relationship contexts are already installed")
    native_filter, native_adjust, native_start = (
        cls.get_relevant_interactions,
        cls.adjust_interaction_string,
        cls.start_interaction,
    )

    @wraps(native_filter)
    def choose(relation, possible_interactions, intensity=None):
        return filtered(native_filter, relation, possible_interactions, intensity, game)

    @wraps(native_adjust)
    def render(relation, string):
        return adjusted(native_adjust, relation, string, game, rng)

    @wraps(native_start)
    def execute(relation):
        frame = dict(relation=relation, source=None)
        token = _FRAME.set(frame)
        before = len(game.cur_events_list)
        previous_log = len(relation.log)
        try:
            result = native_start(relation)
            row = frame["source"]
            if row is not None:
                events = [
                    event
                    for event in game.cur_events_list[before:]
                    if {row["first"], row["second"]} <= set(event.cats_involved)
                ]
                if len(events) != 1:
                    raise ValueError(
                        "The shared-loss account has no exact published interaction."
                    )
                event = events[0]
                event.cats_involved = list(
                    dict.fromkeys([*event.cats_involved, row["cause"]])
                )
                fields = deepcopy(getattr(event, "_ww_event_unknown_fields", {}))
                fields[KEY] = deepcopy(row)
                event._ww_event_unknown_fields = fields
                for cat in (relation.cat_from, relation.cat_to):
                    value = deepcopy(book(cat))
                    value["records"].append(deepcopy(row))
                    history_beginning(cat)[KEY] = value
                if game.clan.your_cat not in (relation.cat_from, relation.cat_to):
                    game.cur_events_list.remove(event)

                    relation.log[previous_log:] = [
                        "The two shared a few words in private."
                        for _ in relation.log[previous_log:]
                    ]
            return result
        finally:
            _FRAME.reset(token)

    cls.get_relevant_interactions = choose
    cls.adjust_interaction_string = render
    cls.start_interaction = execute
    cls._ww_loss_contexts = True
