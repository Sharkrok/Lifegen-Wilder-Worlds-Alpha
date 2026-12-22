from contextvars import ContextVar
from copy import copy, deepcopy
from functools import wraps

from . import hunting_log, social_news as news
from .hearing_jurisdiction import current_group
from .relationship_occasions import friendly
from .services import history_beginning

KEY = "ww_relationship_patrol_memories"
EVENT = "like_inc_med3"
VARIANTS = {
    "pair": "m_c and r_c have a fun patrol and plan to tell stories about it later to their Clanmates.",
    "company": "A Clanmate that went on patrol with m_c and r_c says they talked the entire time and almost left them behind.",
}
_FRAME = ContextVar("ww_relationship_patrol_memory", default=None)


def valid(row):
    if (
        not isinstance(row, dict)
        or set(row)
        != {
            "schema",
            "world",
            "tick",
            "group",
            "first",
            "second",
            "third",
            "kind",
            "names",
            "catch",
            "id",
        }
        or type(row["schema"]) is not int
        or row["schema"] != 1
        or type(row["tick"]) is not int
        or row["tick"] < 0
        or row["kind"] not in VARIANTS
        or any(
            not isinstance(row[key], str) or not row[key]
            for key in ("world", "group", "first", "second", "id")
        )
        or row["first"] == row["second"]
    ):
        return False
    people = [row["first"], row["second"]]
    if row["kind"] == "company":
        if (
            not isinstance(row["third"], str)
            or not row["third"]
            or row["third"] in people
        ):
            return False
        people.append(row["third"])
    elif row["third"] is not None:
        return False
    receipt = row["catch"]
    if not isinstance(receipt, dict):
        return False
    try:
        hunting_log.validate(
            dict(schema=1, sequence=receipt.get("id"), records=[receipt]), row["tick"]
        )
    except (ValueError, TypeError):
        return False
    return (
        0 <= row["tick"] - receipt["tick"] <= 1
        and set(people) <= set(receipt["cats"])
        and isinstance(row["names"], dict)
        and set(row["names"]) == set(people)
        and all(isinstance(name, str) and name for name in row["names"].values())
        and row["id"]
        == news.seal({key: value for key, value in row.items() if key != "id"})
    )


def book(cat):
    value = (cat.history.beginning or {}).get(KEY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), list)
        or any(
            not valid(row) or cat.ID not in (row["first"], row["second"], row["third"])
            for row in value["records"]
        )
    ):
        raise ValueError("The saved shared patrol recollections need review.")
    return value


def candidates(relation, kind, game):
    from .mediator_crush import present
    from .clan_stories import willing_pair

    first, second = relation.cat_from, relation.cat_to
    if not willing_pair(first, second):
        return []
    owner = type(first)
    group = current_group(first, game.clan)
    if (
        group is None
        or current_group(second, game.clan) != group
        or min(first.moons, second.moons) < 6
        or not all(present(cat, owner, game) for cat in (first, second))
    ):
        return []
    previous = [*book(first)["records"], *book(second)["records"]]
    pair = {first.ID, second.ID}
    pool = []
    for receipt in hunting_log.read(game.clan, news.tick(game))["records"]:
        if (
            receipt["store"] != hunting_log.key(game)
            or not 0 <= news.tick(game) - receipt["tick"] <= 1
            or not pair <= set(receipt["cats"])
            or any(
                old["world"] == str(game.clan.name)
                and old["kind"] == kind
                and old["catch"]["id"] == receipt["id"]
                and old["catch"]["store"] == receipt["store"]
                and {old["first"], old["second"]} == pair
                for old in previous
            )
        ):
            continue

        if kind == "pair":
            pool.append((deepcopy(receipt), None))
            continue
        for identifier in receipt["cats"]:
            third = owner.all_cats.get(identifier)
            if (
                identifier in pair
                or third is None
                or current_group(third, game.clan) != group
                or not present(third, owner, game)
                or not willing_pair(first, third) or not willing_pair(second, third)
                or not all(
                    friendly(one, two)
                    for other in (first, second)
                    for one, two in ((third, other), (other, third))
                )
            ):
                continue
            book(third)
            pool.append((deepcopy(receipt), third))
    return pool


def install(cls, game, rng):
    if getattr(cls, "_ww_shared_patrol_memories", False):
        raise ValueError("Shared patrol recollections are already installed")
    native_filter = cls.get_relevant_interactions
    native_adjust = cls.adjust_interaction_string
    native_start = cls.start_interaction

    @wraps(native_filter)
    def choose(relation, possible_interactions, intensity=None):
        result = []
        for row in native_filter(relation, possible_interactions, intensity):
            if row.id != EVENT:
                result.append(row)
                continue
            detached = copy(row)
            detached.interactions = list(row.interactions)
            bindings = {}
            for kind, text in VARIANTS.items():
                if text not in detached.interactions:
                    continue
                pool = candidates(relation, kind, game)
                if pool:
                    bindings[text] = (kind, pool)
                else:
                    detached.interactions.remove(text)
            detached._ww_patrol_memory_context = bindings
            if detached.interactions:
                result.append(detached)
        return result

    @wraps(native_adjust)
    def render(relation, string):
        frame = _FRAME.get()
        binding = getattr(
            relation.chosen_interaction, "_ww_patrol_memory_context", {}
        ).get(string)
        if binding is None or frame is None or frame["relation"] is not relation:
            return native_adjust(relation, string)
        kind, pool = binding
        receipt, third = rng.choice(pool)
        people = [relation.cat_from, relation.cat_to] + (
            [third] if third is not None else []
        )
        row = dict(
            schema=1,
            world=str(game.clan.name),
            tick=news.tick(game),
            group=current_group(relation.cat_from, game.clan),
            first=relation.cat_from.ID,
            second=relation.cat_to.ID,
            third=third.ID if third is not None else None,
            kind=kind,
            names={cat.ID: str(cat.name) for cat in people},
            catch=receipt,
        )
        row["id"] = news.seal(row)
        frame["source"] = row
        when = "earlier this week" if receipt["tick"] == row["tick"] else "last week"
        text = (
            f"m_c and r_c are still swapping stories about the hunt {when}. "
            "By the time they’ve finished, the prey they brought back sounds twice as big."
            if third is None
            else f"m_c and r_c are halfway through the story of their hunt {when} when "
            f"{third.name} cuts in. “Hang on. You’ve left out the best bit!”"
        )
        return native_adjust(relation, text)

    @wraps(native_start)
    def execute(relation):
        frame = dict(relation=relation, source=None)
        token = _FRAME.set(frame)
        before, log_before = len(game.cur_events_list), len(relation.log)
        try:
            result = native_start(relation)
            row = frame["source"]
            if row is None:
                return result
            if not valid(row):
                raise ValueError("The recollection lost its actual shared patrol.")
            events = [
                event
                for event in game.cur_events_list[before:]
                if {row["first"], row["second"]} <= set(event.cats_involved)
            ]
            if len(events) != 1:
                raise ValueError(
                    "The shared patrol recollection has no exact published event."
                )
            people = [
                type(relation.cat_from).all_cats[identifier]
                for identifier in row["names"]
            ]
            event = events[0]
            event.cats_involved = list(
                dict.fromkeys([*event.cats_involved, *row["names"]])
            )
            fields = deepcopy(getattr(event, "_ww_event_unknown_fields", {}))
            fields[KEY] = deepcopy(row)
            event._ww_event_unknown_fields = fields
            for cat in people:
                value = deepcopy(book(cat))
                value["records"].append(deepcopy(row))
                history_beginning(cat)[KEY] = value
            if row["third"] is not None:
                third = type(relation.cat_from).all_cats[row["third"]]
                for other in (relation.cat_from, relation.cat_to):
                    for one, two in ((third, other), (other, third)):
                        edge = one.relationships.get(
                            two.ID
                        ) or one.create_one_relationship(two)
                        edge.like += 1
            if game.clan.your_cat not in people:
                game.cur_events_list.remove(event)
                relation.log[log_before:] = [
                    "A conversation affected this relationship."
                    for _ in relation.log[log_before:]
                ]
            else:
                from .relationship_memories import moment

                moment(
                    game, people, event, "shared_patrol_recollection", row["id"], rng
                )
            return result
        finally:
            _FRAME.reset(token)

    cls.get_relevant_interactions = choose
    cls.adjust_interaction_string = render
    cls.start_interaction = execute
    cls._ww_shared_patrol_memories = True
