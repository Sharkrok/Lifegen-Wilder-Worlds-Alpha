from copy import deepcopy
from hashlib import sha256
from html import escape
import json
import random

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.sneaking import present
from .event_visibility import private_tag, audience
from .transfer_transaction import moving

KEY = "ww_mate_discoveries"
SCENE = "local_mate_observation"
SUSPICION = "local_mate_suspicion"
DISCOVERY = "local_mate_discovery"
MEETING = "local_romantic_meeting"
COOLDOWN = 32
ORIGINALS = {
    "affair139": (
        "Your gaze lands on a sight that makes your heart drop - your mate, r_c:0, "
        "sharing an intimate moment of laughter and playful nudges with another cat."
    ),
    "affair140": (
        "You look for your mate to ask {PRONOUN/r_c:0/object} out on a date, when you "
        "see {PRONOUN/r_c:0/object} pressing {PRONOUN/r_c:0/poss} pelt up against "
        "another cat. When r_c:0 sees you, {PRONOUN/r_c:0/subject} quickly "
        "{VERB/r_c:0/run/runs} up to you to explain."
    ),
}
SOURCES = {key: sha256(text.encode()).hexdigest() for key, text in ORIGINALS.items()}
OBSERVATIONS = (
    "You look for {mate} and find {mate} sitting close to {rival}, trading quiet jokes. "
    "Their whiskers brush before they notice you nearby.",
    "{mate} has saved a place beside {rival}. You notice how readily they lean together "
    "and how long their eyes linger on each other.",
    "You hear {mate} laughing with {rival} behind the dens. They fall quiet when you "
    "round the corner, and {mate} comes over to greet you.",
    "As the camp settles, {mate} and {rival} share a piece of fresh-kill. A playful "
    "nudge turns into a lingering touch before they draw apart.",
    "{mate} is picking a burr from {rival}’s fur. You pause at the tenderness of the "
    "gesture, wondering when they began spending so much time together.",
    "You find {mate} and {rival} beneath the shelter of the den wall, speaking too "
    "softly for you to hear. Neither seems eager to end the conversation.",
    "{rival} brings {mate} a small piece of moss for a nest. {mate} answers with a "
    "warm nuzzle, then hesitates on noticing you watching.",
    "When {rival} crosses camp, {mate} follows with an affectionate glance. Later, "
    "you see them settle together where the evening sun reaches the dens.",
)


def tick(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def require(condition):
    if not condition:
        raise ValueError(
            "Saved mate-discovery history needs review; existing records were kept."
        )


def decode(value, player, now):
    require(isinstance(player, str) and bool(player) and type(now) is int and now >= 0)
    if value is None:
        return dict(schema=1, player=player, sequence=0, last_tick=None, episodes={})
    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and value.get("player") == player
        and type(value.get("sequence")) is int
        and value["sequence"] >= 0
        and isinstance(value.get("episodes"), dict)
    )
    require(
        value.get("last_tick") is None
        or type(value["last_tick"]) is int
        and 0 <= value["last_tick"] <= now
    )
    require(value["sequence"] == len(value["episodes"]))
    dates = []
    for key, row in value["episodes"].items():
        require(
            isinstance(row, dict)
            and row.get("id") == key
            and all(
                isinstance(row.get(name), str) and row[name]
                for name in ("mate", "rival")
            )
            and len({player, row["mate"], row["rival"]}) == 3
            and type(row.get("sequence")) is int
            and 1 <= row["sequence"] <= value["sequence"]
            and key == f"mate-discovery|{player}|{row['sequence']}"
            and type(row.get("started_tick")) is int
            and 0 <= row["started_tick"] <= now
            and row.get("status") in ("observing", "resolved")
            and isinstance(row.get("seen"), list)
            and bool(row["seen"])
        )
        previous = -1
        for sighting in row["seen"]:
            require(
                isinstance(sighting, dict)
                and type(sighting.get("tick")) is int
                and row["started_tick"] <= sighting["tick"] <= now
                and sighting["tick"] > previous
                and isinstance(sighting.get("source"), str)
                and sighting["source"] in SOURCES
                and type(sighting.get("variant")) is int
                and 0 <= sighting["variant"] < len(OBSERVATIONS)
            )
            previous = sighting["tick"]
        dates.append(previous)
        if row["status"] == "resolved":
            require(
                row.get("decision") in ("stay", "leave")
                and type(row.get("resolved_tick")) is int
                and row["resolved_tick"] == previous
                and isinstance(row.get("reactions"), list)
            )
        else:
            require(row.get("decision") is None and row.get("resolved_tick") is None)
    require(value.get("last_tick") == (max(dates) if dates else None))
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        require(False)
    return deepcopy(value)


def read(player, now):
    beginning = player.history.beginning
    require(beginning is None or isinstance(beginning, dict))
    return decode((beginning or {}).get(KEY), str(player.ID), now)


def matches(key, row):
    return key in ORIGINALS and row.get("event") == ORIGINALS[key]


def enabled(game, affairs=None):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "interwoven-fates" not in runtime.selected:
        return False
    if affairs is None:
        from scripts.clan_package.settings import get_clan_setting

        affairs = get_clan_setting("affair")
    return affairs is True


def living_mates(cat, owner):
    return [
        other
        for identifier in dict.fromkeys(cat.mate)
        if (other := owner.all_cats.get(identifier)) is not None
        and not other.dead
        and not other.faded
        and cat.ID in other.mate
    ]


def exclusive(player, mate, owner):
    from .flirt_runtime import state
    from .flirt_drama import pair

    agreement = state(player)["agreements"].get(pair(player.ID, mate.ID))
    if agreement is not None:
        return agreement["kind"] == "exclusive"

    return len(living_mates(player, owner)) == 1


def opinion(first, second):
    relation = first.relationships.get(second.ID)
    return {
        name: getattr(relation, name, 0)
        for name in ("romance", "like", "trust", "comfort")
    }


def latest(book, mate, rival):
    return max(
        (
            row
            for row in book["episodes"].values()
            if row["mate"] == mate and row["rival"] == rival
        ),
        key=lambda row: row["sequence"],
        default=None,
    )


def eligible(game, owner, player, mate, rival, book, now):
    if (
        game.clan.your_cat is not player
        or len({player.ID, mate.ID, rival.ID}) != 3
        or any(
            cat.moons < 12 or not present(cat, owner, game)
            for cat in (player, mate, rival)
        )
    ):
        return False
    group = current_group(player, game.clan)
    if (
        any(current_group(cat, game.clan) != group for cat in (mate, rival))
        or mate.ID not in player.mate
        or player.ID not in mate.mate
        or rival.ID in player.mate
        or rival.ID in mate.mate
        or mate.ID in rival.mate
        or not exclusive(player, mate, owner)
        or not mate.is_potential_mate(rival, for_love_interest=True)
        or not rival.is_potential_mate(mate, for_love_interest=True)
    ):
        return False
    forward, reverse = opinion(mate, rival), opinion(rival, mate)
    if (
        forward["romance"] < 45
        or reverse["romance"] < 25
        or min(forward["like"], reverse["like"]) < 10
        or min(forward["trust"], reverse["trust"]) < 0
    ):
        return False
    old = latest(book, mate.ID, rival.ID)
    return (
        old is None
        or old["status"] != "resolved"
        or now - old["resolved_tick"] >= COOLDOWN
    )


def candidates(game, owner, *, affairs=None):
    if not enabled(game, affairs):
        return []
    player, now = game.clan.your_cat, tick(game)
    if player is None or player.dead or player.faded:
        return []
    book = read(player, now)
    if book["last_tick"] == now:
        return []
    result = [
        (mate, rival)
        for mate in living_mates(player, owner)
        for rival in owner.all_cats.values()
        if eligible(game, owner, player, mate, rival, book, now)
    ]
    pending = [
        (mate, rival)
        for mate, rival in result
        if (row := latest(book, mate.ID, rival.ID)) is not None
        and row["status"] == "observing"
    ]
    return pending or result


def plans(key, row, game, owner):
    if not matches(key, row):
        return []
    return [
        dict(
            scene=SCENE,
            source=SOURCES[key],
            source_id=key,
            player=game.clan.your_cat.ID,
            mate=mate.ID,
            rival=rival.ID,
            tick=tick(game),
        )
        for mate, rival in candidates(game, owner)
    ]


def owned(value):
    return isinstance(value, dict) and value.get("scene") == SCENE


def advance(book, player, mate, rival, now, source):

    value = decode(book, player, now)
    require(source in SOURCES and len({player, mate, rival}) == 3)
    if value["last_tick"] == now:
        return None
    row = latest(value, mate, rival)
    if (
        row is not None
        and row["status"] == "resolved"
        and now - row["resolved_tick"] < COOLDOWN
    ):
        return None
    if row is None or row["status"] == "resolved":
        value["sequence"] += 1
        identifier = f"mate-discovery|{player}|{value['sequence']}"
        row = dict(
            id=identifier,
            sequence=value["sequence"],
            mate=mate,
            rival=rival,
            started_tick=now,
            seen=[],
            status="observing",
            decision=None,
            resolved_tick=None,
        )
        value["episodes"][identifier] = row
    offset = int.from_bytes(
        sha256(f"{player}|{mate}|{rival}".encode()).digest()[:2], "big"
    )
    variant = (offset + len(row["seen"])) % len(OBSERVATIONS)
    row["seen"].append(dict(tick=now, source=source, variant=variant))
    value["last_tick"] = now
    count = len(row["seen"])
    chance = 0 if count < 2 else min(0.9, 0.25 + 0.2 * (count - 2))
    return value, row, chance


def _change(first, second, values, log=None):
    relation = first.relationships.get(second.ID) or first.create_one_relationship(
        second
    )
    changes = {}
    for field, delta in values.items():
        before = getattr(relation, field)
        setattr(relation, field, before + delta)
        changes[field] = getattr(relation, field) - before
    if log:
        relation.log.append(log)
    return changes


def _strength(first, second):
    row = opinion(first, second)
    return (
        0.55 * row["romance"]
        + 0.15 * row["like"]
        + 0.2 * row["trust"]
        + 0.1 * row["comfort"]
    )


def leave_chance(player, mate, rival):

    if (
        not mate.is_potential_mate(rival)
        or not rival.is_potential_mate(mate)
        or min(opinion(mate, rival)["romance"], opinion(rival, mate)["romance"]) < 40
    ):
        return 0
    existing = _strength(mate, player)
    mutual = (_strength(mate, rival) + _strength(rival, mate)) / 2
    if str(mate.personality.trait) in (
        "responsible",
        "careful",
        "thoughtful",
        "sincere",
    ):
        existing += 20
    return max(0.1, min(0.9, 0.5 + (mutual - existing) / 150))


def _memory(game, people, kind, text, details, key, factory=None):
    from wilder_worlds_core.life_events import brook_record_life

    ids = [cat.ID for cat in people]
    tag = private_tag(kind, details)
    recipients = list(audience(tag, ids))
    require(bool(recipients))
    group = current_group(game.clan.your_cat, game.clan)
    brook_record_life(
        people,
        game.clan.age,
        groups(game.clan)[group].name,
        kind,
        text,
        details,
        key=key,
        recipients=recipients,
        observers=recipients,
    )
    if factory is not None and game.clan.your_cat.ID in recipients:
        event = factory(text, ["relation", "alert", tag], ids)
        event._brook_private_news = True
        game.cur_events_list.insert(0, event)


def _close_secret(game, first, second, *, together):
    from wilder_worlds_core import neighbor_life

    if getattr(game.clan, neighbor_life.FIELD, None) is None:
        return
    world = neighbor_life.read(game.clan)
    key = neighbor_life._pair(first.ID, second.ID)
    if key not in world["bonds"]:
        return
    bond = world["bonds"][key]
    require(
        isinstance(bond, dict) and set(bond.get("cats", ())) == {first.ID, second.ID}
    )
    bond["secret"] = False
    if together:
        bond["revealed"] = True
    else:
        bond["cooldown_until"] = max(
            bond.get("cooldown_until", 0), tick(game) + COOLDOWN
        )
    neighbor_life.write(game.clan, world)


def _end_pair(game, first, second):

    from . import cross_clan_records as records

    pair = records.find(first, second)
    if pair is not None and pair["stage"] != "ended":
        pair["stage"] = "ended"
        pair["ww_mate_discovery_end"] = dict(tick=tick(game), moon=game.clan.age)
        records.store(pair, first, second, expected_revision=pair.get("revision", 0))
    _close_secret(game, first, second, together=False)


def publish(value, game, owner, factory, shown=None, signature=None, *, rng=random):
    if (
        not owned(value)
        or value.get("source_id") not in SOURCES
        or value.get("source") != SOURCES[value["source_id"]]
        or value.get("player") != game.clan.your_cat.ID
        or value.get("tick") != tick(game)
    ):
        return False
    player = game.clan.your_cat
    mate, rival = (owner.all_cats.get(value.get(role)) for role in ("mate", "rival"))
    if not any(mate is a and rival is b for a, b in candidates(game, owner)):
        return False
    before = read(player, tick(game))
    from wilder_worlds_core import neighbor_life

    had_world = hasattr(game.clan, neighbor_life.FIELD)
    old_world = getattr(game.clan, neighbor_life.FIELD, None)
    extra = Graph()
    extra.visit(shown)
    extra.object(getattr(game.clan, "_ww_journal", None))
    try:
        with moving(game, owner, rng=rng):
            result = advance(
                before, player.ID, mate.ID, rival.ID, tick(game), value["source_id"]
            )
            if result is None:
                return False
            updated, row, chance = result
            name, other = escape(str(mate.name)), escape(str(rival.name))
            observation = OBSERVATIONS[row["seen"][-1]["variant"]].format(
                mate=name, rival=other
            )
            uid = row["id"] + "|" + str(tick(game))
            changes = {
                first.ID: _change(first, second, dict(romance=2, comfort=1))
                for first, second in ((mate, rival), (rival, mate))
            }
            meeting = f"{name} and {other} share an affectionate moment in camp."
            _memory(
                game,
                [mate, rival],
                MEETING,
                meeting,
                dict(
                    private=True,
                    known_to_clans=False,
                    ww_tick=tick(game),
                    relationship_changes=changes,
                ),
                uid + "|meeting",
            )
            discovered = chance > 0 and rng.random() < chance
            details = dict(
                private=True,
                ww_tick=tick(game),
                episode=row["id"],
                observation=len(row["seen"]),
                discovery_chance=chance,
            )
            if discovered:
                leave = rng.random() < leave_chance(player, mate, rival)
                row.update(
                    status="resolved",
                    decision="leave" if leave else "stay",
                    resolved_tick=tick(game),
                    reactions=[],
                )
                if leave:
                    mate.unset_mate(player, breakup=True)
                    require(player.ID not in mate.mate and mate.ID not in player.mate)
                    _end_pair(game, player, mate)
                    mate.set_mate(rival)
                    require(rival.ID in mate.mate and mate.ID in rival.mate)
                    _close_secret(game, mate, rival, together=True)
                    text = (
                        observation
                        + f" When you ask, {name} admits having feelings for {other}. "
                        f"{name} ends your relationship, and {name} and {other} choose to become mates. "
                        "Hurt and jealousy make it difficult to look at either of them."
                    )
                    for target in (mate, rival):
                        actual = _change(
                            player,
                            target,
                            dict(like=-20, trust=-20),
                            f"{player.name} felt hurt and jealous after {mate.name} chose {rival.name}.",
                        )
                        row["reactions"].append(
                            dict(
                                actor=player.ID,
                                target=target.ID,
                                feeling="jealousy",
                                changes=actual,
                            )
                        )
                else:
                    relation = mate.relationships[rival.ID]
                    relation.romance = 0
                    _close_secret(game, mate, rival, together=False)
                    actual = _change(
                        rival,
                        player,
                        dict(like=-20, trust=-8),
                        f"{rival.name} resented {player.name} after {mate.name} ended their meetings.",
                    )
                    row["reactions"].append(
                        dict(
                            actor=rival.ID,
                            target=player.ID,
                            feeling="jealousy",
                            changes=actual,
                        )
                    )
                    _change(
                        player,
                        mate,
                        dict(trust=-12),
                        f"{player.name} struggled to trust {mate.name} after a difficult admission.",
                    )
                    text = (
                        observation
                        + f" When you ask, {name} admits having feelings for {other}, "
                        "but chooses to end those meetings and remain your mate. "
                        f"{other} looks between you with a tight expression. Rebuilding trust will take time."
                    )
                details.update(
                    decision=row["decision"], reactions=deepcopy(row["reactions"])
                )
            else:
                text = (
                    observation + " You are left wondering what their closeness means."
                )
            decode(updated, player.ID, tick(game))
            if player.history.beginning is None:
                player.history.beginning = {}
            player.history.beginning[KEY] = updated
            _memory(
                game,
                [mate, rival, player],
                DISCOVERY if discovered else SUSPICION,
                text,
                details,
                uid + "|observation",
                factory,
            )
            if shown is not None and signature is not None and signature not in shown:
                shown.append(signature)
            from scripts.game_structure.game.switches import Switch, switch_set_value

            switch_set_value(Switch.saved_clan, False)
            return True
    except BaseException:
        extra.restore()
        if had_world:
            setattr(game.clan, neighbor_life.FIELD, old_world)
        elif hasattr(game.clan, neighbor_life.FIELD):
            delattr(game.clan, neighbor_life.FIELD)
        raise
