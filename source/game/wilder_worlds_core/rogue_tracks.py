from contextlib import contextmanager
from copy import copy, deepcopy
from functools import wraps
from hashlib import sha256
from html import escape
import json
from math import isfinite
import random
import re
from types import SimpleNamespace

from integration.quarter_moon.clock import Calendar
from . import rogue_track_resources as resources
from .rogue_track_sources import INTRO, REFERENCE, STATES
from .hearing_jurisdiction import current_group
from .services import optional_callback

FIELD = "ww_rogue_track"
BOOK = "ww_rogue_encounters"
PENDING = "_ww_rogue_track_pending"
ACTIVE = "_ww_rogue_track_active"
STATS = ("like", "trust", "respect", "comfort", "romance")
FIELDS = frozenset(
    (
        "schema",
        "world",
        "group",
        "tick",
        "period",
        "place",
        "uid",
        "source",
        "subject",
        "subject_name",
        "observer",
        "people",
        "recognition",
        "identified",
        "recognized",
        "changes",
        "id",
    )
)


def tick(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def seal(row):
    value = {key: item for key, item in row.items() if key != "id"}
    return (
        "rogue_track|"
        + sha256(
            json.dumps(
                value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            ).encode("utf-8")
        ).hexdigest()
    )


def validate(row):
    if (
        not isinstance(row, dict)
        or set(row) != FIELDS
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or type(row.get("tick")) is not int
        or row["tick"] < 0
        or row.get("period") not in ("dawn", "daytime", "dusk", "night", None)
        or any(
            not isinstance(row.get(key), str) or not row[key]
            for key in (
                "world",
                "group",
                "uid",
                "subject",
                "subject_name",
                "observer",
                "id",
            )
        )
        or not isinstance(row.get("place"), (dict, type(None)))
        or not isinstance(row.get("people"), list)
        or not row["people"]
        or any(not isinstance(key, str) or not key for key in row["people"])
        or len(row["people"]) != len(set(row["people"]))
        or row["subject"] in row["people"]
        or row["observer"] not in row["people"]
        or not isinstance(row.get("recognition"), dict)
        or set(row["recognition"]) != set(row["people"])
        or type(row.get("identified")) is not bool
        or type(row.get("recognized")) is not bool
        or not isinstance(row.get("changes"), dict)
        or not isinstance(row.get("source"), dict)
    ):
        raise ValueError("The saved rogue-track encounter needs review.")
    resources.metadata(SimpleNamespace(_ww_rogue_track=row["source"]))
    for value in row["recognition"].values():
        if (
            not isinstance(value, dict)
            or set(value) != {"recognized", "named"}
            or any(type(flag) is not bool for flag in value.values())
        ):
            raise ValueError("The rogue encounter lost its observer knowledge.")
    knowledge = row["recognition"][row["observer"]]
    place = row["place"]
    if place is not None and (
        set(place) != {"group", "site", "name", "neighbor"}
        or place.get("group") != row["group"]
        or any(
            not isinstance(place.get(key), str) or not place[key]
            for key in ("site", "name")
        )
        or not isinstance(place.get("neighbor"), (str, type(None)))
    ):
        raise ValueError("The rogue encounter lost its actual border location.")
    if set(row["changes"]) != set(row["people"]):
        raise ValueError("The rogue encounter lost its participant consequences.")
    for directions in row["changes"].values():
        if not isinstance(directions, dict) or set(directions) != {
            "outgoing",
            "incoming",
        }:
            raise ValueError("The rogue encounter relationship directions need review.")
        for values in directions.values():
            if (
                not isinstance(values, dict)
                or set(values) != set(STATS)
                or any(
                    type(amount) not in (int, float)
                    or not isfinite(amount)
                    or not -200 <= amount <= 200
                    for amount in values.values()
                )
            ):
                raise ValueError(
                    "The rogue encounter relationship changes need review."
                )
    if (
        row["identified"] != knowledge["named"]
        or row["recognized"] != knowledge["recognized"]
        or any(
            value["named"] and not value["recognized"]
            for value in row["recognition"].values()
        )
        or row["id"] != seal(row)
    ):
        raise ValueError("The rogue encounter source no longer matches its record.")
    return row


def eligible_subject(event, cat, owner, game):
    outcome = getattr(event, ACTIVE, None)
    if outcome is None or resources.metadata(outcome) is None:
        return True
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        owner.all_cats.get(cat.ID) is cat
        and cat.status.is_outsider
        and not cat.dead
        and not getattr(cat, "faded", False)
        and cat.moons >= 12
        and not cat.not_working()
        and (away is None or not away(cat))
    )


def active(event):
    outcome = getattr(event, ACTIVE, None)
    return outcome is not None and resources.metadata(outcome) is not None


def reusable(event, cat, social, age, age_moons, parent1=None, parent2=None, *, native):
    if not active(event):
        return native(event, cat, social, age, age_moons, parent1, parent2)

    return (
        cat.status.social == social
        and cat.moons >= 12
        and all(
            parent is None or parent.ID in (cat.parent1, cat.parent2)
            for parent in (parent1, parent2)
        )
    )


def stats(first, second):
    relation = first.relationships.get(second.ID)
    return {key: getattr(relation, key, 0) for key in STATS}


def current(patrol, outcome=None):
    pending = getattr(patrol, PENDING, None)
    if pending is None or outcome is not None and pending["_outcome"] is not outcome:
        return None
    return pending


def linked(cat_id, name):
    from .name_mentions import target

    return f'<a href="{target([cat_id])}">{escape(name, quote=False)}</a>'


def introduce(people, subject, recognition, source, game):
    previous = book(subject)["encounters"]
    for cat in people:
        memory = recognition[cat.ID]
        if not memory["named"] and previous:
            for key, row in book(cat)["encounters"].items():
                if (row["world"] == str(game.clan.name) and row["subject"] == subject.ID
                        and row["subject_name"] == str(subject.name) and previous.get(key) == row
                        and row["recognition"].get(cat.ID, {}).get("named")):
                    memory.update(recognized=True, named=True)
                    break
    known = [cat for cat in people if recognition[cat.ID]["named"]]
    if len(known) == len(people):
        return ""
    for cat in people:
        recognition[cat.ID].update(recognized=True, named=True)
    if known:
        guide = known[0]
        speaker = "you murmur" if guide is game.clan.your_cat else linked(guide.ID, str(guide.name)) + " murmurs"
        return f"“I know that scent,” {speaker}. “It’s {REFERENCE}.” "
    branch = resources.BRANCHES[source["event"], source["bank"], source["index"]]
    return (
        f"A voice calls out ahead. “I’m {REFERENCE}. What do you want?” ",
        f"“The name’s {REFERENCE},” comes a growl from up ahead. “Stop following me.” ",
        f"“Looking for me?” A rough purr gives the rogue away. “Call me {REFERENCE}.” ",
    )[branch % 3]


def label(pending, *, first=False, html=False):
    if pending["identified"]:
        return linked(pending["subject"], pending["subject_name"]) if html else pending["subject_name"]
    if first:
        return (
            "a rogue with a familiar scent"
            if pending["recognized"]
            else "an unfamiliar rogue"
        )
    return "the rogue"


def render(text, pending, *, html=False):
    if not isinstance(text, str) or pending is None:
        return text

    def replacement(match):
        value = label(pending, first=match.group() == INTRO, html=html)
        before = text[: match.start()].rstrip()
        if not pending["identified"] and (not before or before[-1] in ".!?"):
            value = value[0].upper() + value[1:]
        return value

    return re.sub(INTRO + "|" + REFERENCE, replacement, text)


def history_subject(outcome, patrol, fallback):
    pending = current(patrol, outcome)
    return (
        pending["_subject"]
        if pending and pending["identified"]
        else None
        if pending
        else fallback
    )


def history_text(outcome, patrol, text):
    return render(text, current(patrol, outcome))


def book(cat):
    value = (cat.history.beginning or {}).get(BOOK, dict(schema=1, encounters={}))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("encounters"), dict)
    ):
        raise ValueError("The recorded rogue encounters need review.")
    for identifier, row in value["encounters"].items():
        validate(row)
        if identifier != row["id"] or cat.ID not in [*row["people"], row["subject"]]:
            raise ValueError("The rogue encounter lost an original participant.")
    return value


def attach(patrol, record, owner, game):
    pending = current(patrol)
    if pending is None:
        return
    if (
        pending["_world"] is not game.clan
        or pending["tick"] != tick(game)
        or record["patrol"]["id"] != pending["source"]["event"]
        or record["moon"] * 4 + record["week"] != pending["tick"]
    ):
        raise ValueError("The rogue encounter changed before its patrol record.")
    row = {key: deepcopy(pending[key]) for key in FIELDS - {"id", "uid"}}
    row["uid"] = record["uid"]
    row["id"] = seal(row)
    validate(row)
    people = [
        owner.all_cats.get(identifier)
        for identifier in [*row["people"], row["subject"]]
    ]
    if any(cat is None for cat in people):
        raise ValueError("The rogue encounter lost an actual cat before publication.")
    for cat in people:
        value = deepcopy(book(cat))
        previous = value["encounters"].get(row["id"])
        if previous is not None and previous != row:
            raise ValueError("The rogue encounter conflicts with its original account.")
        value["encounters"][row["id"]] = deepcopy(row)
        beginning = deepcopy(cat.history.beginning or {})
        beginning[BOOK] = value
        cat.history.beginning = beginning
    record["patrol"][FIELD] = deepcopy(row)


def solo_reflection(cat, encounter):
    from dialogue.voices import temperament, upbringing, voice

    if (cat is None or encounter["people"] != [cat.ID]
            or encounter["observer"] != cat.ID or (encounter["identified"] and not encounter.get("_intro"))):
        return None
    change = encounter["changes"][cat.ID]["outgoing"]
    if change["trust"] >= 0 and change["comfort"] >= 0:
        return None
    source = encounter["source"]
    spec = resources.specification(source["event"], source["bank"], source["index"])
    if not spec or spec["mode"] != "rogue":
        return None
    hurt = bool(spec["victim"])
    gone = source["status"] == "A"
    familiar = encounter["recognized"] and not encounter.get("_intro")
    tone = temperament(cat)
    traits = voice(getattr(getattr(cat, "personality", None), "trait", ""))
    home = upbringing(cat)
    if familiar:
        if hurt:
            return "You knew that scent. Why didn’t you stop the moment you caught it?"
        if gone:
            return "You know that scent now. If the rogue doubles back, you’ll be ready."
        return "That scent again. Next time you’ll bring someone who might know the name that goes with it."
    if home == "kittypet":
        if hurt:
            return "You catch yourself wishing for the click of a cat flap locking behind you."
        if gone:
            return "A fence used to be enough. You put down a fresh scent mark for good measure."
        return "For once, you miss the sound of a human sliding the bolt across the door."
    if home in ("rogue", "loner"):
        if hurt:
            return "Out of habit you back into a tangle of thorns. Let anyone try sneaking up on you in here."
        if gone:
            return "You know how easy it is to turn around once the border patrol leaves. You wait downwind."
        return "If you wanted to lose a tail, you’d double back. You stop and taste the air behind you."
    if traits & {"bloodthirsty", "dark_minded"}:
        if hurt:
            return "You lick the blood off your fur and fix that scent in your memory. Next time, you’ll strike first."
        if gone:
            return "Part of you almost wishes the rogue would put just one paw back over the line."
        return "You draw your claws through the dirt. You were so close."
    if hurt:
        return {
            "quiet": "Every few steps you stop to listen. Once, you’re sure you hear pawsteps stop with yours.",
            "blunt": "You start after the rogue. Three strides and the wound starts to bleed again. Fine. Let the coward run.",
            "wry": "Halfway home you work out exactly how you should’ve dodged. Wonderful timing.",
            "plain": "You keep turning to check behind you. What if the rogue is still close enough to hear you?",
        }[tone]
    if gone:
        return {
            "quiet": "Only when the last trace of that scent fades do you let your fur lie flat.",
            "blunt": "You rake a fresh mark into the ground. Let the rogue try claiming the border was hard to find.",
            "wry": "You give the empty trail one last stern look. There. That ought to settle it.",
            "plain": "You wait downwind a little longer. No pawsteps. Just the wind.",
        }[tone]
    return {
        "quiet": "You turn one ear toward the trail behind you and keep it there all the way home.",
        "blunt": "You hate losing the trail. You’d hate leading that rogue straight to camp even more.",
        "wry": "Now every rustle sounds like a pawstep. Even your own tail has managed to startle you.",
        "plain": "You take the long way home, stopping twice to make sure you aren’t being followed.",
    }[tone]


def install_outcome(cls, owner, game):
    if getattr(cls, "_ww_rogue_tracks", False):
        return
    native_new, native_execute = cls._handle_new_cats, cls.execute_outcome

    @wraps(native_new)
    def newcomers(outcome, patrol):
        source = resources.metadata(outcome)
        if source is None:
            return native_new(outcome, patrol)
        bank = getattr(patrol.patrol_event, source["bank"], ())
        if (
            source["event"] != patrol.patrol_event.patrol_id
            or source["index"] >= len(bank)
            or bank[source["index"]] is not outcome
        ):
            raise ValueError(
                "The rogue encounter no longer belongs to this selected patrol."
            )
        from scripts.cat.enums import CatStanding
        from .border_marks import familiar, place
        from .cat_recognition import knows_name

        group = current_group(patrol.patrol_leader, game.clan)
        previous = {
            cat.ID: deepcopy(cat.status.get_standing_with_group(group))
            for cat in owner.all_cats.values()
        }
        start = len(patrol.new_cats)
        native_new(outcome, patrol)
        if len(patrol.new_cats) != start + 1 or len(patrol.new_cats[start]) != 1:
            raise ValueError("The track encounter needs exactly one real outsider.")
        subject = patrol.new_cats[start][0]
        if not eligible_subject(patrol, subject, owner, game):
            raise ValueError(
                "The cat behind this trail cannot take part in the encounter."
            )
        indexed = owner.outside_cats.get(subject.ID)
        if indexed is not None and indexed is not subject:
            raise ValueError(
                "The outsider population index conflicts with the encountered cat."
            )
        owner.outside_cats[subject.ID] = subject
        if subject.ID in previous and previous[subject.ID]:
            standing = next(
                (
                    row
                    for row in subject.status.standing_history
                    if row["group"] == group
                ),
                None,
            )
            if standing is not None:
                standing["standing"] = previous[subject.ID]
        else:
            subject.status.make_standing_unknown(group)
        people = list(patrol.patrol_cats)
        observer = (
            game.clan.your_cat if game.clan.your_cat in people else patrol.patrol_leader
        )
        standings = previous.get(subject.ID, ()) or ()
        known = any(
            value in standings for value in (CatStanding.KNOWN, CatStanding.MEMBER)
        )
        recognition = {
            cat.ID: dict(
                recognized=familiar(cat, subject, game),
                named=knows_name(cat, subject, group, game, known=known),
            )
            for cat in people
        }

        introduction = introduce(people, subject, recognition, source, game)
        for cat in people:
            for first, second in ((cat, subject), (subject, cat)):
                if second.ID not in first.relationships:
                    first.create_one_relationship(second)
        before = {
            cat.ID: dict(outgoing=stats(cat, subject), incoming=stats(subject, cat))
            for cat in people
        }
        period = getattr(patrol, "_ww_activity_period", None)
        departure = optional_callback(game, "weekly.activity.departure-period")
        if departure is not None:
            period = departure(patrol)
        setattr(
            patrol,
            PENDING,
            dict(
                schema=1,
                world=str(game.clan.name),
                group=group,
                tick=tick(game),
                period=period,
                place=place(patrol, game),
                source=deepcopy(source),
                subject=subject.ID,
                subject_name=str(subject.name),
                observer=observer.ID,
                people=[cat.ID for cat in people],
                recognition=recognition,
                identified=recognition[observer.ID]["named"],
                recognized=recognition[observer.ID]["recognized"],
                changes={},
                _subject=subject,
                _world=game.clan,
                _outcome=outcome,
                _before=before,
                _intro=introduction,
            ),
        )
        return ""

    @wraps(native_execute)
    def execute(outcome, patrol, *args, **kwargs):
        source = resources.metadata(outcome)
        setattr(patrol, PENDING, None)
        if source is None:
            return native_execute(outcome, patrol, *args, **kwargs)
        setattr(patrol, ACTIVE, outcome)
        try:
            result = native_execute(outcome, patrol, *args, **kwargs)
        finally:
            setattr(patrol, ACTIVE, None)
        pending = current(patrol, outcome)
        if pending is None or not isinstance(result, tuple) or len(result) != 4:
            raise ValueError("The rogue result lost its actual encounter.")
        subject = pending["_subject"]
        for identifier in pending["people"]:
            cat = owner.all_cats[identifier]
            before = pending["_before"][identifier]
            after = dict(outgoing=stats(cat, subject), incoming=stats(subject, cat))
            pending["changes"][identifier] = {
                direction: {
                    key: after[direction][key] - before[direction][key] for key in STATS
                }
                for direction in after
            }
        pending["_reflection"] = solo_reflection(game.clan.your_cat, pending)
        branch = (source["event"], source["bank"], source["index"])
        if pending["_reflection"] and pending["identified"]:
            pending["_reflection"] = pending["_reflection"].replace("the rogue", pending["subject_name"])
        if pending["_reflection"] and not pending["_intro"] and resources.BRANCHES[branch] == 5:
            pending["_scene"] = (
                f"You catch a glimpse of {label(pending, first=True)}. "
                "Claws rake your flank. By the time you spin around, "
                "all you can hear is the grass whispering against your legs."
            )
        relationships = result[2]
        if isinstance(relationships, dict):
            relationships = {
                cat: render(text, pending, html=True)
                for cat, text in relationships.items()
                if pending["identified"] or cat is not subject
            }
        if not pending["identified"]:
            patrol.new_cats = [cats for cats in patrol.new_cats if subject not in cats]
        return (
            render(pending["_intro"] + result[0], pending, html=True),
            render(result[1], pending, html=True).replace(" got: claw-wound.", " has a claw wound."),
            relationships,
            result[3],
        )

    cls._handle_new_cats, cls.execute_outcome = newcomers, execute
    cls._ww_rogue_tracks = True


@contextmanager
def transaction(patrol, owner, game):

    from scripts.cat_relations.inheritance import Inheritance
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .leadership_journey import savepoint
    from .object_graph import Graph

    graph = Graph()
    for value in (
        patrol,
        patrol.patrol_event,
        game.clan.freshkill_pile,
        game.clan.herb_supply,
    ):
        graph.object(value)
    graph.visit(owner.outside_cats)
    graph.visit(Inheritance.all_inheritances)
    for value in Inheritance.all_inheritances.values():
        graph.object(value)
    for bank in ("success_outcomes", "fail_outcomes"):
        for value in getattr(patrol.patrol_event, bank, ()):
            graph.object(value)
    counter = copy(owner.id_iter)
    cache = {
        name: (
            getattr(owner, name),
            list(getattr(owner, name))
            if isinstance(getattr(owner, name), list)
            else None,
        )
        for name in ("_living_clan_cache", "_living_clan_cache_len")
    }
    patrolled = deepcopy(switch_get_value(Switch.patrolled))
    # The registry and the cats point at the same family trees. Use one
    # rollback snapshot so a patrol only visits each shared container once.
    with savepoint(owner, game, random, graph=graph):
        try:
            yield
        except BaseException:
            owner.id_iter = counter
            for name, (value, items) in cache.items():
                setattr(owner, name, value)
                if items is not None:
                    value[:] = items
            switch_set_value(Switch.patrolled, patrolled)
            raise


def install_patrol(cls, owner, game):
    if getattr(cls, "_ww_rogue_track_transaction", False):
        return
    native = cls.proceed_patrol

    @wraps(native)
    def proceed(patrol, *args, **kwargs):
        if patrol.patrol_event.patrol_id not in STATES:
            return native(patrol, *args, **kwargs)
        with transaction(patrol, owner, game):
            setattr(patrol, PENDING, None)
            setattr(patrol, ACTIVE, None)
            result = native(patrol, *args, **kwargs)
            pending = current(patrol)
            if pending is not None:
                journal = getattr(game.clan, "_ww_journal", None)
                identifier = getattr(patrol, "_ww_patrol_record", None)
                record = getattr(journal, "records", {}).get(identifier, {})
                receipt = record.get("patrol", {}).get(FIELD)
                if (
                    receipt is None
                    or receipt["subject"] != pending["subject"]
                    or receipt["source"] != pending["source"]
                ):
                    raise ValueError(
                        "The encounter could not be recorded. Its changes were not kept; try the outing again."
                    )
                validate(receipt)
            return result

    cls.proceed_patrol = proceed
    cls._ww_rogue_track_transaction = True
