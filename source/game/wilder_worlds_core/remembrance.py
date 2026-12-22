from contextvars import ContextVar
from copy import deepcopy
from functools import wraps
from hashlib import sha256
from html import escape, unescape
import json
import random
import re

from integration.quarter_moon.clock import Calendar
from . import death_episodes, death_knowledge


KEY = "ww_remembrance"
EVENT_KEY = "ww_private_remembrance"
CLOSE = 65
LASTING = 90


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def book(actor, create=False):
    beginning = getattr(actor.history, "beginning", None)
    if beginning is not None and not isinstance(beginning, dict):
        return None
    value = (beginning or {}).get(KEY)
    if value is None:
        if beginning is not None and KEY in beginning:
            return None
        if not create:
            return None
        if beginning is None:
            actor.history.beginning = beginning = {}
        value = beginning[KEY] = dict(schema=1, moments={}, losses={}, reactions={})
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or any(
            not isinstance(value.get(key), dict)
            for key in ("moments", "losses", "reactions")
        )
    ):
        return None
    return value


def strength(actor, other):
    relation = getattr(actor, "relationships", {}).get(other.ID)
    if relation is None:
        return 0

    def value(field):
        raw = getattr(relation, field, 0)
        return min(100, max(0, raw)) if type(raw) in (int, float) else 0

    friendship = (2 * value("like") + value("trust") + value("comfort")) / 4
    romance = sum(value(field) for field in ("romance", "like", "trust", "comfort")) / 4
    return max(friendship, romance)


def loss(cause, actor, game, *, bond=None):
    if cause is actor or not cause.dead or getattr(actor, "dead", False):
        return None
    if not death_knowledge.known(actor, cause, game):
        return None
    score = strength(actor, cause) if bond is None else bond
    if score < CLOSE:
        return None
    episode = death_episodes.saved(cause)
    when = episode.get("tick") if episode is not None else None
    moon = None
    if when is None:
        rows = getattr(cause.history, "died_by", None) or []
        if rows and isinstance(rows[-1], dict) and type(rows[-1].get("moon")) is int:
            moon = rows[-1]["moon"]
    if (
        when is not None
        and when > tick(game)
        or moon is not None
        and not 0 <= moon <= game.clan.age
    ):
        return None
    return dict(
        schema=1,
        cause=str(cause.ID),
        name=str(cause.name),
        episode=death_episodes.token(cause),
        death_tick=when,
        death_moon=moon,
        strength=score,
        known=True,
    )


def remember_loss(cause, actor, game, *, bond=None):
    value = loss(cause, actor, game, bond=bond)
    if value is None:
        return None
    state = book(actor, True)
    if state is None:
        return None
    old = state["losses"].get(value["episode"])
    if old is not None:
        return old if valid_loss(old, tick(game)) else None
    state["losses"][value["episode"]] = deepcopy(value)
    return value


def valid_loss(value, now):
    return (
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and all(
            isinstance(value.get(key), str) and value[key]
            for key in ("cause", "name", "episode")
        )
        and value["episode"].startswith(value["cause"] + "@")
        and value.get("known") is True
        and type(value.get("strength")) in (int, float)
        and CLOSE <= value["strength"] <= 100
        and (
            value.get("death_tick") is None
            or type(value["death_tick"]) is int
            and 0 <= value["death_tick"] <= now
        )
        and (
            value.get("death_moon") is None
            or type(value["death_moon"]) is int
            and 0 <= value["death_moon"] <= now // 4
        )
    )


def elapsed(value, now):
    if type(value.get("death_tick")) is int:
        return now - value["death_tick"]
    if type(value.get("death_moon")) is int:
        return max(0, now - (value["death_moon"] * 4 + 3))
    return None


def chance(value, now, *, scent=False):
    if not valid_loss(value, now):
        return 0
    age = elapsed(value, now)
    score = value["strength"]
    if age is None:
        return 0.001 if score >= LASTING else 0
    required = CLOSE if age <= 4 else 75 if age <= 24 else 82 if age <= 48 else LASTING
    if score < required:
        return 0
    base = 0.08 if scent else 0.05
    return min(
        base,
        base * score / 100 / (1 + age / 4) ** 1.2 + (0.001 if score >= LASTING else 0),
    )


def still_lost(value, owner, game):
    if not valid_loss(value, tick(game)):
        return False
    cause = owner.all_cats.get(value["cause"])

    return (
        cause is None or cause.dead and death_episodes.token(cause) == value["episode"]
    )


def context(category, detail="", site=None):
    return json.dumps(
        [category, detail, site], ensure_ascii=False, separators=(",", ":")
    )


def remember_moment(actor, game, cue, source, people):
    if (
        actor.dead
        or actor not in people
        or not isinstance(cue, str)
        or not isinstance(source, str)
        or not source
    ):
        return
    others = [
        cat
        for cat in people
        if cat is not actor and not cat.dead and not getattr(cat, "faded", False)
    ]
    if not others:
        return
    state = book(actor, True)
    if state is None:
        return
    values = state["moments"].setdefault(cue, {})
    if not isinstance(values, dict) or source in values:
        return
    values[source] = dict(
        tick=tick(game),
        source=source,
        companions={str(cat.ID): str(cat.name) for cat in others},
    )


def remembered(actor, cue, cause, game):
    state = book(actor)
    if state is None:
        return []
    values = state["moments"].get(cue, {})
    if not isinstance(values, dict):
        return []
    return [
        row["source"]
        for row in values.values()
        if isinstance(row, dict)
        and isinstance(row.get("companions"), dict)
        and cause in row["companions"]
        and type(row.get("tick")) is int
        and 0 <= row["tick"] <= tick(game)
        and isinstance(row.get("source"), str)
        and row["source"]
    ]


def sentence(value, cue, game, *, scent=False, observed=False):
    name = escape(value["name"])
    age = elapsed(value, tick(game))
    if scent:
        return (
            f"For a heartbeat, the familiar scent makes it feel as though {name} could step out beside you. "
            "Then the loss catches at your chest all over again."
        )
    category = json.loads(cue)[0]
    reminders = {
        "patrol": "This patrol brings back one you shared",
        "training": "The familiar exercise brings back a lesson you shared",
        "gift": "The gift brings back a small kindness you shared",
        "ceremony": "The ceremony brings back a day you shared",
        "gathering": "The Gathering brings back another you attended",
        "childhood": "A childhood memory returns: a moment you shared",
        "shared_event": "This moment brings back a similar one you shared",
        "assessment": "This assessment brings back another you shared",
        "progress_check": "This training check brings back another you shared",
    }
    lead = reminders.get(category, "This moment brings back an experience you shared")
    if observed:
        lead = {
            "shared_event": "Watching this brings back a moment you shared",
            "ceremony": "Watching the ceremony brings back one you shared",
            "gathering": "Seeing them together brings back another Gathering you attended",
        }.get(category, lead)
    end = (
        "Their absence still feels painfully new."
        if age is not None and age <= 4
        else "Even after all this time, you wish they were here to share this."
        if age is not None and age > 48
        else "For a moment, you miss them as sharply as ever."
    )
    return f"{lead} with {name}. {end}"


def respond(
    actor,
    owner,
    game,
    cue,
    occurrence,
    *,
    fixed=None,
    scent=False,
    sources=None,
    observed=False,
    rng=random,
):
    state = book(actor)
    if state is None or actor.dead:
        return ""
    existing = state["reactions"].get(occurrence)
    if existing is not None:
        if not isinstance(existing, dict) or existing.get("tick") != tick(game):
            return ""
        cause = owner.all_cats.get(existing.get("cause"))
        return (
            existing.get("text", "")
            if cause is None
            or cause.dead
            and death_episodes.token(cause) == existing.get("episode")
            else ""
        )
    now = tick(game)
    if state.get("last_pang_tick") == now:
        return ""
    candidates = []
    for value in [fixed] if fixed is not None else state["losses"].values():
        if value is None or not still_lost(value, owner, game):
            continue
        shared = (
            list(sources or ())
            if scent
            else remembered(actor, cue, value["cause"], game)
        )
        probability = chance(value, now, scent=scent)
        if shared and probability:
            candidates.append((value, shared, probability))
    if not candidates:
        return ""

    ceiling = max(row[2] for row in candidates)
    chosen = None
    if rng.random() < ceiling:
        total = sum(row[2] for row in candidates)
        pick = rng.random() * total if len(candidates) > 1 else 0
        for row in candidates:
            pick -= row[2]
            if pick < 0:
                chosen = row
                break
    result = dict(tick=now, cue=cue, text="")
    if chosen is not None:
        value, shared, _ = chosen
        result.update(
            cause=value["cause"],
            episode=value["episode"],
            shared_sources=shared,
            text=sentence(value, cue, game, scent=scent, observed=observed),
        )
        state["last_pang_tick"] = now
    state["reactions"][occurrence] = result
    return result["text"]


def scent_line(actor, cause, owner, game, visit, source, occurrence, *, rng=random):
    episode = death_episodes.saved(cause) if cause.dead else None
    if (
        episode is None
        or type(episode.get("tick")) is not int
        or not visit["tick"] <= episode["tick"] <= tick(game)
    ):
        return ""
    value = remember_loss(cause, actor, game)
    return (
        respond(
            actor,
            owner,
            game,
            context("scent", "", visit["site"]),
            occurrence,
            fixed=value,
            scent=True,
            sources=[source],
            rng=rng,
        )
        if value is not None
        else ""
    )


def install_death(owner, game):
    if getattr(owner, "_ww_remembrance_deaths", False):
        return
    native = owner.die

    @wraps(native)
    def die(cause, *args, **kwargs):
        actor = getattr(getattr(game, "clan", None), "your_cat", None)
        before = (
            strength(actor, cause)
            if actor is not None and actor is not cause and not cause.dead
            else 0
        )
        result = native(cause, *args, **kwargs)
        if before >= CLOSE and cause.dead and actor is game.clan.your_cat:
            remember_loss(cause, actor, game, bond=before)
        return result

    owner.die = die
    owner._ww_remembrance_deaths = True


def environment():

    import sys

    game = getattr(sys.modules.get("scripts.game_structure"), "game", None)
    owner = getattr(sys.modules.get("scripts.cat.cats"), "Cat", None)
    return game, owner


def life_context(kind, details):
    if kind == "Warrior assessment":
        return context("assessment")
    if kind == "Training progress check":
        return context("progress_check")
    if kind in ("Gathering", "Gathering interaction", "Gathering attendance"):
        return context(
            "gathering",
            "interaction" if kind == "Gathering interaction" else "attendance",
        )
    if kind == "Weekly activity":
        category = "training" if details.get("kind") == "training" else "patrol"
        return context(category, str(details.get("kind") or ""), details.get("focus"))
    if kind == "Childhood memory":
        return context("childhood", str(details.get("childhood_scene") or ""))
    if kind in (
        "Monthly accessory gift",
        "Accessory received",
        "Patrol accessory received",
    ):
        return context(
            "gift", str(details.get("accessory") or details.get("item") or "")
        )
    if "ceremony" in kind.casefold() and not any(
        word in kind.casefold() for word in ("death", "vigils")
    ):
        return context("ceremony", kind)
    return None


def short_history(row):

    if row["kind"] not in (
        "Battle hesitation and confrontation",
        "Witnessed battle hesitation",
        "Outsider encounter",
        "Explained outsider greeting",
        "Twoleg food encounter",
    ):
        return None
    from . import (
        battle_accounts,
        war_injury_actors,
        outsider_encounters,
        outsider_greetings,
    )

    details = row.get("details", {})
    if row["kind"] in (battle_accounts.CONFRONTATION, battle_accounts.OBSERVATION):
        value = details.get("battle_hesitation")
        if battle_accounts.valid(value) and battle_accounts.matching_row(row, value):
            return (
                context("shared_event", war_injury_actors.HESITATION),
                [value[role] for role in ("actor", "victim", "enemy")],
                value["tick"],
            )
        return None, [], None
    for kind, module in (
        ("Outsider encounter", outsider_encounters),
        ("Explained outsider greeting", outsider_greetings),
    ):
        if row["kind"] != kind:
            continue
        participants = [details.get("actor"), details.get("partner")]
        when = details.get("tick")
        if (
            details.get("event") in module.EVENTS
            and row.get("key") == details.get("id")
            and type(when) is int
            and when >= 0
            and when // 4 == row.get("moon")
            and all(isinstance(i, str) and i for i in participants)
            and len(set(participants)) == 2
            and set(participants) <= set(row.get("involved", ()))
        ):
            return context("shared_event", details["event"]), participants, when
        return None, [], None

    if row["kind"] == "Twoleg food encounter":
        return None, [], None
    return None


def bootstrap(actor, owner, game, cue):

    from .personal_history import witnesses

    beginning = actor.history.beginning or {}
    rows = beginning.get("brook_life_events", [])
    if not isinstance(rows, list):
        return
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("kind"), str)
            or not isinstance(row.get("details", {}), dict)
            or actor.ID not in witnesses(row)
            or type(row.get("moon")) is not int
            or not 0 <= row["moon"] <= game.clan.age
        ):
            continue
        short = short_history(row)
        if short is not None:
            source_cue, participants, when = short
            if source_cue != cue or actor.ID not in participants or when > tick(game):
                continue
            others = [
                identifier for identifier in participants if identifier != actor.ID
            ]
        else:
            if life_context(row["kind"], row.get("details", {})) != cue:
                continue
            others = [
                identifier
                for identifier in row.get("involved", [])
                if identifier != actor.ID
            ]
            when = row.get("details", {}).get("ww_tick")
            when = (
                when
                if type(when) is int and when // 4 == row["moon"]
                else row["moon"] * 4
            )
        if not others or not isinstance(row.get("key"), str):
            continue
        state = book(actor, True)
        if state is None:
            return
        moments = state["moments"].setdefault(cue, {})
        if not isinstance(moments, dict):
            continue
        if row["key"] not in moments:
            moments[row["key"]] = dict(
                tick=when,
                source=row["key"],
                companions={identifier: "" for identifier in others},
            )
    state = book(actor)
    if state is not None:
        values = state["moments"].get(cue, {})
        if isinstance(values, dict):
            for row in values.values():
                for identifier in (
                    row.get("companions", {}) if isinstance(row, dict) else ()
                ):
                    cause = owner.all_cats.get(identifier)
                    if cause is not None and cause.dead:
                        remember_loss(cause, actor, game)


def narrative_key(text):
    return sha256(
        re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]*>", "", text))).strip().encode()
    ).hexdigest()


def witnessed_moment(actor, owner, game, cue, source, participants, *, observers=()):

    people = tuple({str(cat.ID): cat for cat in (*participants, *observers)}.values())
    if (
        actor is not getattr(game.clan, "your_cat", None)
        or actor.dead
        or actor not in people
        or any(
            owner.all_cats.get(cat.ID) is not cat or cat.dead or cat.faded
            for cat in people
        )
        or not isinstance(source, str)
        or not source
        or not isinstance(cue, str)
    ):
        return ""
    bootstrap(actor, owner, game, cue)
    line = respond(actor, owner, game, cue, source, observed=actor not in participants)
    if actor in participants:
        remember_moment(actor, game, cue, source, participants)
    return line


def ceremony_moment(subject, row, event, participants, owner, game):

    from .ceremony_news import valid, witnesses

    actor = game.clan.your_cat
    if (
        event is None
        or not valid(row)
        or row["origin"]["tick"] != tick(game)
        or row["origin"]["world"] != str(game.clan.name)
        or row["origin"]["subject"] != subject.ID
    ):
        return
    present = witnesses(row)
    if actor.ID not in present or subject.ID not in present:
        return
    # A parent in the crowd can remember seeing a naming without taking
    # credit for giving the new name.
    active = {cat.ID: cat for cat in participants if cat is not None and cat.ID in present}
    attending = tuple(owner.all_cats[i] for i in present if i not in active)
    active = tuple(active.values())
    cue = context("ceremony", "promotion:" + row["origin"]["role"])
    source = "ceremony|" + row["id"]
    line = witnessed_moment(
        actor, owner, game, cue, source, active, observers=attending
    )
    if line:
        _append_short_reflection(event, actor, source, line)
        reaction = book(actor)["reactions"][source]
        event.cats_involved = list(
            dict.fromkeys([*event.cats_involved, actor.ID, reaction["cause"]])
        )


def life_moment(
    people, moon, kind, text, details, source, witnessed, *, game=None, owner=None
):
    if game is None or owner is None:
        game, owner = environment()
    actor = getattr(getattr(game, "clan", None), "your_cat", None)
    if (
        actor is None
        or owner is None
        or actor.dead
        or moon != game.clan.age
        or witnessed is None
        or actor.ID not in witnessed
        or actor not in people
        or not isinstance(text, str)
        or (cue := life_context(kind, details)) is None
    ):
        return
    bootstrap(actor, owner, game, cue)
    remember_moment(actor, game, cue, source, people)
    pending = [
        row
        for row in getattr(game, "_ww_remembrance_pending", [])
        if row["tick"] == tick(game)
    ]
    key = "life|" + str(tick(game)) + "|" + source
    if not any(row["source"] == key for row in pending):
        pending.append(
            dict(
                tick=tick(game),
                actor=actor.ID,
                cue=cue,
                source=key,
                text=narrative_key(text),
                people=[str(cat.ID) for cat in people],
            )
        )
    game._ww_remembrance_pending = pending
    for event in getattr(game, "cur_events_list", ()):
        publish_pending(event, owner, game)


def publish_pending(event, owner, game):
    actor = getattr(getattr(game, "clan", None), "your_cat", None)
    if actor is None or actor.dead or not isinstance(event.text, str):
        return
    pending = getattr(game, "_ww_remembrance_pending", [])
    for row in list(pending):
        ids = {str(getattr(value, "ID", value)) for value in event.cats_involved}
        if (
            row["tick"] != tick(game)
            or row["actor"] != actor.ID
            or not ids <= set(row["people"])
            or narrative_key(short_public_narrative(event)) != row["text"]
        ):
            continue
        line = respond(actor, owner, game, row["cue"], row["source"])
        if line and line not in event.text:
            _append_short_reflection(event, actor, row["source"], line)
            reaction = book(actor)["reactions"][row["source"]]
            event.cats_involved = list(
                dict.fromkeys([*event.cats_involved, actor.ID, reaction["cause"]])
            )
        pending.remove(row)


def install_events(cls, owner=None, game=None):
    if getattr(cls, "_ww_remembrance_events", False):
        return
    from .event_records import ORIGIN, VIEWPOINT, capture_origin

    native = cls.__init__
    reading = ContextVar("reading_saved_event", default=False)

    @wraps(native)
    def create(event, *args, **kwargs):
        native(event, *args, **kwargs)
        # Rebuilding an old event must never spend a pending memory.
        if reading.get():
            return
        active_game, active_owner = (
            (game, owner) if game is not None and owner is not None else environment()
        )
        if active_game is not None and active_owner is not None:
            capture_origin(event, active_owner, active_game)
            publish_pending(event, active_owner, active_game)

    cls.__init__ = create
    native_save, native_load = cls.to_dict, cls.from_dict

    @wraps(native_save)
    def save(event):
        if getattr(event, "_ww_short_remembrance", None) is not None:
            short_public_narrative(event)
        value = native_save(event)
        if hasattr(event, "_ww_alert_viewer"):
            value[VIEWPOINT] = event._ww_alert_viewer
        if hasattr(event, "_ww_event_origin"):
            value[ORIGIN] = deepcopy(event._ww_event_origin)
        if getattr(event, "_ww_short_remembrance", None) is not None:
            value[EVENT_KEY] = deepcopy(event._ww_short_remembrance)
        return value

    @wraps(native_load)
    def load(record, Cat):
        token = reading.set(True)
        try:
            event = native_load(record, Cat)
        finally:
            reading.reset(token)
        if event is not None and VIEWPOINT in record:
            event._ww_alert_viewer = deepcopy(record[VIEWPOINT])
            getattr(event, "_ww_event_unknown_fields", {}).pop(VIEWPOINT, None)
        if event is not None and ORIGIN in record:
            event._ww_event_origin = deepcopy(record[ORIGIN])
            # Keep recognized provenance out of unrelated expansion metadata.
            getattr(event, "_ww_event_unknown_fields", {}).pop(ORIGIN, None)
        if event is not None and EVENT_KEY in record:
            event._ww_short_remembrance = deepcopy(record[EVENT_KEY])

            short_public_narrative(event)
        return event

    cls.to_dict = save
    cls.from_dict = staticmethod(load)
    cls._ww_remembrance_events = True


def short_public_narrative(event):

    value = getattr(event, "_ww_short_remembrance", None)
    if value is None:
        return event.text
    if (
        not isinstance(value, dict)
        or set(value) != {"schema", "actor", "participants", "reflections"}
        or type(value["schema"]) is not int
        or value["schema"] != 1
        or not isinstance(value["actor"], str)
        or not value["actor"]
        or not isinstance(value["participants"], list)
        or any(
            not isinstance(identifier, str) or not identifier
            for identifier in value["participants"]
        )
        or not isinstance(value["reflections"], list)
        or not value["reflections"]
        or not isinstance(event.text, str)
    ):
        raise ValueError("The event account no longer matches its private reflection.")
    parts = []
    end = 0
    sources = set()
    for row in value["reflections"]:
        if (
            not isinstance(row, dict)
            or set(row) != {"source", "offset", "text"}
            or not isinstance(row["source"], str)
            or not row["source"]
            or row["source"] in sources
            or type(row["offset"]) is not int
            or row["offset"] < end
            or not isinstance(row["text"], str)
            or not row["text"].startswith("\n\n")
            or not row["text"][2:]
            or event.text[row["offset"] : row["offset"] + len(row["text"])]
            != row["text"]
        ):
            raise ValueError(
                "The event account no longer matches its private reflection."
            )
        parts.append(event.text[end : row["offset"]])
        end = row["offset"] + len(row["text"])
        sources.add(row["source"])
    parts.append(event.text[end:])
    return "".join(parts)


def short_public_participants(event):

    short_public_narrative(event)
    value = getattr(event, "_ww_short_remembrance", None)
    return list(event.cats_involved if value is None else value["participants"])


def replace_short_narrative(event, text, *, participants=None):

    short_public_narrative(event)
    if not isinstance(text, str):
        raise ValueError("The revised event needs its public narrative.")
    old = getattr(event, "_ww_short_remembrance", None)
    if participants is None:
        participants = short_public_participants(event)
    if not isinstance(participants, (list, tuple)) or any(
        not isinstance(i, str) or not i for i in participants
    ):
        raise ValueError("The revised event needs its actual public participants.")
    public = list(dict.fromkeys(participants))
    private = (
        []
        if old is None
        else [i for i in event.cats_involved if i not in old["participants"]]
    )
    value = deepcopy(old)
    if value is not None:
        value["participants"] = public
        for row in value["reflections"]:
            row["offset"] = len(text)
            text += row["text"]
    event.text = text
    event.cats_involved = list(dict.fromkeys([*public, *private]))
    if value is not None:
        event._ww_short_remembrance = value


def _append_short_reflection(event, actor, source, line):
    public = short_public_narrative(event)
    if (
        not isinstance(public, str)
        or not isinstance(source, str)
        or not source
        or not isinstance(line, str)
        or not line
    ):
        raise ValueError("The personal reflection needs its actual event account.")
    previous = getattr(event, "_ww_short_remembrance", None)
    if previous is not None and previous["actor"] != actor.ID:
        raise ValueError("The observer of this personal reflection changed.")
    value = (
        deepcopy(previous)
        if previous is not None
        else dict(
            schema=1,
            actor=actor.ID,
            participants=list(dict.fromkeys(event.cats_involved)),
            reflections=[],
        )
    )
    if any(row["source"] == source for row in value["reflections"]):
        raise ValueError("This personal reflection was already appended.")
    block = "\n\n" + line
    value["reflections"].append(dict(source=source, offset=len(event.text), text=block))
    event._ww_short_remembrance = value
    event.text += block


def short_attendance(scene, event, actor, owner, game, routes):

    from . import battle_accounts, war_injury_actors
    from .hearing_jurisdiction import current_group
    from .personal_history import witnesses

    markers = getattr(event, "_ww_event_unknown_fields", {})
    if (
        not isinstance(markers, dict)
        or scene.main_cat is None
        or owner.all_cats.get(actor.ID) is not actor
        or owner.all_cats.get(scene.main_cat.ID) is not scene.main_cat
    ):
        return None
    if scene.event_id == war_injury_actors.HESITATION:
        value = markers.get("ww_battle_hesitation")
        if (
            battle_accounts.valid(value)
            and value["tick"] == tick(game)
            and value["actor"] == scene.main_cat.ID
            and scene.random_cat is not None
            and value["victim"] == scene.random_cat.ID
            and actor.ID in (value["actor"], value["victim"], value["witness"])
            and actor.ID in event.cats_involved
            and battle_accounts.shared(value, owner, game)
        ):
            people = tuple(
                owner.all_cats[value[role]] for role in ("actor", "victim", "enemy")
            )
            return people, value["uid"] if value["witness"] == actor.ID else None
        return None
    for events, module, kind in routes:
        if scene.event_id not in events:
            continue
        identifier = markers.get(module.EVENT_KEY)
        if not isinstance(identifier, str) or not identifier:
            return None
        rows = (scene.main_cat.history.beginning or {}).get("brook_life_events", ())
        if not isinstance(rows, (list, tuple)):
            return None
        saved = next(
            (
                row
                for row in reversed(rows)
                if isinstance(row, dict)
                and row.get("key") == identifier
                and row.get("kind") == kind
            ),
            None,
        )
        if saved is None or actor.ID not in witnesses(saved):
            return None
        row = saved.get("details", {})
        participants = [row.get("actor")] + (
            [row.get("partner")] if kind != "Twoleg food encounter" else []
        )
        if (
            row.get("actor") != scene.main_cat.ID
            or row.get("id") != identifier
            or row.get("tick") != tick(game)
            or saved.get("moon") != game.clan.age
            or row.get("event", scene.event_id) != scene.event_id
            or row.get("group") != current_group(scene.main_cat, game.clan)
            or actor.ID not in event.cats_involved
            or any(
                not isinstance(i, str) or owner.all_cats.get(i) is None
                for i in participants
            )
            or len(set(participants)) != len(participants)
        ):
            return None
        if actor.ID in participants:
            return tuple(owner.all_cats[i] for i in participants), None
        ledger = module.ledger(actor)
        observed = ledger["encounters"].get(identifier) if ledger is not None else None
        if (
            row.get("witness") == actor.ID
            and observed is not None
            and all(
                observed.get(field) == row.get(field)
                for field in ("actor", "partner", "witness", "tick", "group", "event")
            )
            and row["group"] == current_group(actor, game.clan)
        ):
            return tuple(owner.all_cats[i] for i in participants), identifier
        return None
    return None


def install_short(cls, owner, game):
    if getattr(cls, "_ww_remembrance_short", False):
        return
    from . import (
        war_injury_actors,
        twoleg_food,
        outsider_encounters,
        outsider_greetings,
    )

    routes = (
        (frozenset((twoleg_food.EVENT,)), twoleg_food, "Twoleg food encounter"),
        (
            frozenset(outsider_encounters.EVENTS),
            outsider_encounters,
            "Outsider encounter",
        ),
        (
            frozenset(outsider_greetings.EVENTS),
            outsider_greetings,
            "Explained outsider greeting",
        ),
    )
    observed_events = {
        war_injury_actors.HESITATION,
        *(identifier for events, _, _ in routes for identifier in events),
    }
    native = cls.execute_event

    @wraps(native)
    def execute(scene, *args, **kwargs):
        actor = getattr(getattr(game, "clan", None), "your_cat", None)
        people = tuple(
            {
                str(cat.ID): cat
                for cat in (scene.main_cat, scene.random_cat)
                if cat is not None
            }.values()
        )
        participating = any(cat is actor for cat in people)
        eligible = (
            actor is not None
            and not actor.dead
            and (participating or scene.event_id in observed_events)
        )
        previous = {id(event) for event in game.cur_events_list} if eligible else set()
        result = native(scene, *args, **kwargs)
        if not eligible or actor is not game.clan.your_cat:
            return result
        published = [
            event
            for event in game.cur_events_list
            if id(event) not in previous
            and (
                scene.event_id in observed_events
                or {cat.ID for cat in people} <= set(event.cats_involved)
            )
        ]
        if not published:
            return result
        observation = None
        event = published[-1]
        if scene.event_id in observed_events:
            found = next(
                (
                    (value, attendance)
                    for value in reversed(published)
                    if (
                        attendance := short_attendance(
                            scene, value, actor, owner, game, routes
                        )
                    )
                    is not None
                ),
                None,
            )
            if found is None:
                return result
            event, (people, observation) = found
            participating = actor in people
        cue = context("shared_event", str(scene.event_id))
        if observation is not None:
            bootstrap(actor, owner, game, cue)
        state = book(actor)
        if state is not None:
            values = state["moments"].get(cue, {})
            if isinstance(values, dict):
                for row in values.values():
                    for identifier in (
                        row.get("companions", {}) if isinstance(row, dict) else ()
                    ):
                        cause = owner.all_cats.get(identifier)
                        if cause is not None and cause.dead:
                            remember_loss(cause, actor, game)
        sequence = len(book(actor)["moments"].get(cue, {})) if book(actor) else 0
        source = f"short|{tick(game)}|{scene.event_id}|{sequence}|" + ",".join(
            cat.ID for cat in people
        )
        if observation is not None:
            source = f"short-observer|{tick(game)}|{observation}"
        line = respond(
            actor, owner, game, cue, source, observed=observation is not None
        )
        if line:
            _append_short_reflection(event, actor, source, line)
            reaction = book(actor)["reactions"][source]
            event.cats_involved = list(
                dict.fromkeys([*event.cats_involved, reaction["cause"]])
            )
        if participating:
            remember_moment(actor, game, cue, source, people)
        return result

    cls.execute_event = execute
    cls._ww_remembrance_short = True


def life_recorder(native):
    @wraps(native)
    def record(
        cats,
        moon,
        clan,
        kind,
        text,
        details=None,
        key=None,
        *,
        recipients=None,
        observers=None,
    ):
        people = tuple({str(cat.ID): cat for cat in cats if cat is not None}.values())
        result = native(
            people,
            moon,
            clan,
            kind,
            text,
            details,
            key,
            recipients=recipients,
            observers=observers,
        )
        witnessed = observers if observers is not None else recipients
        source = str(
            key
            or (
                str(clan)
                + "|"
                + str(moon)
                + "|"
                + kind
                + "|"
                + "|".join(str(cat.ID) for cat in people)
                + "|"
                + text
            )
        )
        life_moment(people, moon, kind, text, details or {}, source, witnessed)
        return result

    return record


def install_patrol(cls, owner, game):
    if getattr(cls, "_ww_remembrance_patrols", False):
        return
    native = cls.setup_patrol

    @wraps(native)
    def setup(patrol, people, kind):
        patrol._ww_remembrance_departure = None
        patrol._ww_remembrance_result = None
        result = native(patrol, people, kind)
        actor = game.clan.your_cat
        if actor not in patrol.patrol_cats or actor.dead:
            return result
        route = getattr(patrol, "_ww_territory_route", None)
        site = route.get("site") if isinstance(route, dict) else None
        if isinstance(site, dict):
            site = site.get("id")
        from .patrol_dispatch import category

        mode = category()
        binding = getattr(patrol, "_ww_week_activity", None)
        focus = (
            binding.get("focus")
            if isinstance(binding, dict) and kind == "training"
            else kind
        )
        patrol._ww_remembrance_departure = dict(
            world=game.clan,
            actor=actor,
            people=tuple(patrol.patrol_cats),
            tick=tick(game),
            kind=kind if mode == "clangen" else mode,
            focus=focus,
            site=site,
            event=(str(patrol.patrol_event.patrol_id) if patrol.patrol_event else None),
        )
        return result

    cls.setup_patrol = setup
    cls._ww_remembrance_patrols = True


def completed_patrol(patrol, game, owner, path, result):
    before = getattr(patrol, "_ww_remembrance_departure", None)
    if (
        before is None
        or before["world"] is not game.clan
        or before["actor"] is not game.clan.your_cat
        or before["tick"] != tick(game)
        or path != "proceed"
        or before["actor"].dead
        or before["people"] != tuple(patrol.patrol_cats)
        or not isinstance(result, tuple)
        or len(result) != 4
        or patrol.patrol_event.patrol_id != before["event"]
    ):
        return result
    state = getattr(game.clan, "_ww_journal", None)
    if state is None or getattr(state, "error", ""):
        return result
    actor = before["actor"]
    category = "training" if before["kind"] == "training" else "patrol"
    cue = context(
        category,
        before["focus"] if category == "training" else before["kind"],
        before["site"],
    )
    source = f"patrol|{before['tick']}|{int(state.extra.get('interaction_sequence', 0)) + 1}|{before['event']}"
    from .clan_stories import safe_return

    bootstrap(actor, owner, game, cue)
    quiet = (before["kind"] in ("hunting", "border")
             and (before["kind"] == "border" or len(before["people"]) > 1)
             and not getattr(patrol, "_ww_peer_ticket", None)
             and not getattr(patrol, "_ww_mentor_trust_ticket", None)
             and safe_return(patrol))
    line = respond(actor, owner, game, cue, source) if quiet else None
    remember_moment(actor, game, cue, source, before["people"])
    if not line:
        return result
    patrol._ww_remembrance_result = deepcopy(book(actor)["reactions"][source])
    patrol._ww_remembrance_private_lines = [
        *getattr(patrol, "_ww_remembrance_private_lines", ()),
        line,
    ]
    return (result[0] + "\n\n" + line, *result[1:])


def attach_patrol(patrol, record):
    value = getattr(patrol, "_ww_remembrance_result", None)
    if value is None:
        return
    record["patrol"]["ww_remembrance"] = deepcopy(value)
    state = book(patrol._ww_remembrance_departure["actor"])
    cause = value["cause"]
    loss = state["losses"][value["episode"]]
    record["actors"][cause] = dict(name=loss["name"], pronouns={})
    record["cats"] = sorted(set(record["cats"]) | {cause})


def public_narrative(patrol, narrative):
    for line in getattr(patrol, "_ww_remembrance_private_lines", ()):
        plain = unescape(re.sub(r"<[^>]*>", "", line))
        narrative = narrative.replace(plain, "").strip()
    return narrative
