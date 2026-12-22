from copy import deepcopy
from html import escape

from integration.quarter_moon.clock import Calendar
from .object_graph import Graph
from .services import optional_callback

KEY = "ww_df_meetings"
CALLBACK = "native.dark_forest.companion"
ORIGINAL = {
    "df80": "4b2a5e6c95a2ee416859fe3d1a0cf84d672fe92b49d3f8937b6c733fc643dcaf",
    "df90": "e57f76b55f295e7bb4bbc1c77fab14bd522cca3bb9bbab7ae2460b6da12d7bf1",
}


def clock(game):
    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))


def member(cat):
    if cat is None or getattr(cat, "faded", False):
        return False
    if (getattr(getattr(cat, "history", None), "beginning", None) or {}).get("brook_soul_lost"):
        return False
    if getattr(cat, "dead", False):
        return str(cat.status.group) == "dark_forest"
    return getattr(cat, "joined_df", False) is True


def audience(event, viewer):
    recipient = (getattr(event, "_ww_event_unknown_fields", None) or {}).get("ww_forest_viewer")
    if recipient is not None:
        return viewer is not None and recipient == viewer.ID
    text = getattr(event, "text", None)
    if isinstance(text, str) and "Dark Forest" in text and (
        " assumes command of the Dark Forest," in text
        or " is recognized as deputy to the Dark Forest commander " in text
        or text.startswith(("The Dark Forest deputy stands down", "Beneath the shadowed trees,",
                            "The Dark Forest offensive disperses"))
        or " accepted the invitation to join the Dark Forest during a patrol" in text
        or " rallies the living followers of the Dark Forest." in text
    ):
        return member(viewer)
    return None


def present(cat, owner, game):
    if (
        cat is None
        or owner.all_cats.get(str(cat.ID)) is not cat
        or cat.faded
        or (cat.history.beginning or {}).get("brook_soul_lost")
    ):
        return False
    if cat.dead:
        valid = str(cat.status.group) == "dark_forest"
    else:
        valid = cat.joined_df is True
    away = optional_callback(game, "native.camp.away_on_journey")
    return valid and not (away is not None and away(cat))


def read(cat):
    value = (cat.history.beginning or {}).get(KEY, {"version": 1, "known": {}})
    if (
        not isinstance(value, dict)
        or type(value.get("version")) is not int
        or value["version"] != 1
        or not isinstance(value.get("known"), dict)
    ):
        raise ValueError("Saved Dark Forest meeting evidence needs review.")
    for other, row in value["known"].items():
        if (
            not isinstance(other, str)
            or not other
            or not isinstance(row, dict)
            or not isinstance(row.get("world"), str)
            or not row["world"]
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or not isinstance(row.get("source"), str)
            or not row["source"]
            or row.get("participants") != sorted({str(cat.ID), other})
            or len(row["participants"]) != 2
        ):
            raise ValueError("Saved Dark Forest meeting participants need review.")
    return value


def known(first, second, game):
    now = clock(game).tick
    for actor, other in ((first, second), (second, first)):
        row = read(actor)["known"].get(str(other.ID))
        if (
            row is not None
            and row["world"] == str(game.clan.name)
            and row["tick"] <= now
        ):
            return True

    for actor in (first, second):
        for row in (actor.history.beginning or {}).get("brook_life_events", ()):
            if not isinstance(row, dict) or row.get("kind") != "Dark Forest encounter":
                continue
            details = row.get("details", {})
            if (
                isinstance(details, dict)
                and details.get("source_event") == "df88"
                and type(details.get("ww_tick")) is int
                and 0 <= details["ww_tick"] <= now
                and isinstance(details.get("known_ids"), (list, tuple))
                and {first.ID, second.ID} <= set(details.get("known_ids", ()))
            ):
                return True
    callback = optional_callback(game, "native.dark_forest.shared-training")
    return bool(callback is not None and callback(first, second))


def remember(actors, game, source):

    actors = tuple(actors)
    if len(actors) < 2 or len({cat.ID for cat in actors}) != len(actors):
        return False
    now = clock(game).tick
    updates = []
    for actor in actors:
        value = deepcopy(read(actor))
        changed = False
        for other in actors:
            if other is actor or str(other.ID) in value["known"]:
                continue
            value["known"][str(other.ID)] = dict(
                world=str(game.clan.name),
                tick=now,
                source=source,
                participants=sorted((str(actor.ID), str(other.ID))),
            )
            changed = True
        if changed:
            updates.append((actor, value))
    for actor, value in updates:
        if actor.history.beginning is None:
            actor.history.beginning = {}
        actor.history.beginning[KEY] = value
    return bool(updates)


def narration(first, second, game, source, rng):
    callback = optional_callback(game, CALLBACK)
    special = callback(first, second, source, rng) if callback is not None else None
    if special is not None:
        return special
    name = escape(str(second.name))
    if known(first, second, game):
        return dict(
            text=f"In the Dark Forest, you recognize {name} beneath the twisted trees. "
            f"{name} pauses at your approach. After a quiet exchange, you take separate paths.",
            kind="familiar",
            effects={"trust": 1},
        )
    if source == "df90":
        return dict(
            text=f"As you trek through the Dark Forest, you find {name} laughing at a shifting shadow. "
            f"Noticing you, {name} falls silent and slips away between the trees.",
            kind="unexpected",
            effects={"comfort": -1},
        )
    return dict(
        text=f"In the ghostly twilight of the Dark Forest, you bump into {name}. "
        f"{name} looks just as startled to see you. After an awkward silence, "
        f"{name} hurries away, leaving you alone once more.",
        kind="unexpected",
        effects={"comfort": -1},
    )


def apply(first, second, game, source, rng):
    result = narration(first, second, game, source, rng)
    text, changes = result["text"], result["effects"]
    for actor, other in ((first, second), (second, first)):
        relation = actor.create_one_relationship(other)
        relation.link_relationship()
        for field, amount in changes.items():
            setattr(
                relation, field, max(-100, min(100, getattr(relation, field) + amount))
            )
        relation.log.append(text)
    remember((first, second), game, source)
    return result


def record_story(first, second, game, source, result):
    from .life_events import brook_record_life

    actors = [first, second]
    brook_record_life(
        actors,
        game.clan.age,
        str(game.clan.name),
        "Dark Forest meeting",
        result["text"],
        dict(
            ww_tick=clock(game).tick,
            source_event=source,
            public=False,
            major_life_event=False,
            kind=result["kind"],
        ),
        key=f"df-meeting|{game.clan.name}|{clock(game).tick}|{source}|{first.ID}|{second.ID}",
        observers=[cat.ID for cat in actors],
    )


def patrol_context(game, patrol, participants):
    from .patrol_dispatch import category

    if category() != "df" or len(participants) < 2:
        return None
    from scripts.cat.cats import Cat

    if any(Cat.all_cats.get(str(cat.ID)) is not cat for cat in participants):
        return None
    return game.clan, clock(game), tuple(participants), Cat


def patrol_completed(context, game, patrol, path, result, uid):
    if context is None or path == "decline" or uid is None:
        return
    world, when, actors, owner = context
    if (
        game.clan is not world
        or clock(game) != when
        or not isinstance(result, tuple)
        or len(result) != 4
        or any(owner.all_cats.get(str(cat.ID)) is not cat for cat in actors)
    ):
        return

    graph = Graph()
    for cat in actors:
        graph.object(cat.history)
    try:
        remember(actors, game, "patrol:" + str(patrol.patrol_event.patrol_id))
    except BaseException:
        graph.restore()
        raise
