from hashlib import sha256
import json

from dialogue.voices import voice
from .hearing_jurisdiction import current_group, shunned

GRIEF = frozenset({"grief stricken", "heartbroken"})
FACE_SCARS = frozenset(
    {
        "SNOUT",
        "CHEEK",
        "FACE",
        "BRIGHTHEART",
        "BRIDGE",
        "RIGHTBLIND",
        "LEFTBLIND",
        "BOTHBLIND",
        "BEAKCHEEK",
        "BEAKLOWER",
        "FROSTFACE",
    }
)


def beginning(cat):
    value = cat.history.beginning
    return value if isinstance(value, dict) else {}


def visible(rows):
    return {
        name: row
        for name, row in (rows or {}).items()
        if isinstance(row, dict) and row.get("revealed", True) is True
    }


def appearance(cat):
    from scripts.cat.cats import BACKSTORIES
    from scripts.cat.pelts import Pelt

    categories = BACKSTORIES["backstory_categories"]
    former = set(categories.get("kittypet_backstories", ())) | set(
        categories.get("baby_kittypet_backstories", ())
    )
    result = set()
    if cat.backstory in former:
        result.add("former_kittypet")
    if set(cat.pelt.accessory) & set(Pelt.collar_accessories):
        result.add("wears_collar")
    return result


def mate_loss(cat, you, game):

    from integration.quarter_moon.clock import Calendar
    from .death_episodes import matches, token

    grief = visible(cat.illnesses).get("grief stricken")
    if grief is None:
        return False
    identity = grief.get("grief_cat")
    if not isinstance(identity, str):
        return False
    cause = type(cat).all_cats.get(identity)
    if cause is None or cause.ID not in cat.mate or not matches(cat, cause):
        return False
    now = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    rows = beginning(cat).get("ww_grief_episodes", [])
    if not isinstance(rows, list):
        return False
    current = token(cause)
    return any(
        isinstance(row, dict)
        and type(row.get("schema")) is int
        and row["schema"] == 1
        and row.get("cause") == cause.ID
        and row.get("episode") == current
        and type(row.get("tick")) is int
        and 0 <= row["tick"] <= now
        and isinstance(row.get("known_by"), list)
        and all(isinstance(i, str) for i in row["known_by"])
        and {cat.ID, you.ID} <= set(row["known_by"])
        for row in rows
    )


def states(cat, prefix=""):
    illnesses = set(visible(cat.illnesses))
    result = set()
    if illnesses - GRIEF:
        result.add(prefix + "sick")
    if illnesses & GRIEF:
        result.add(prefix + "grieving")
    if shunned(cat, str(cat.status.group_ID)):
        result.add(prefix + "shunned")
    if set(visible(cat.injuries)) - {"pregnant", "recovering from birth"}:
        result.add(prefix + "injured")
    if not prefix:
        if cat.not_working():
            result.add("target_resting")
        if any(
            not row.get("born_with") or row.get("moons_until") == -2
            for row in visible(cat.permanent_condition).values()
        ):
            result.add("visible_condition")
    return result


def shared_rows(one, two, key):
    def rows(cat):
        data = beginning(cat).get(key, [])
        if not isinstance(data, list):
            return {}
        return {
            sha256(
                json.dumps(row, sort_keys=True, default=str).encode()
            ).hexdigest(): row
            for row in data
            if isinstance(row, dict)
        }

    a, b = rows(one), rows(two)
    return tuple(row for identity, row in a.items() if identity in b)


def reported_knowledge(cat, you, game):

    from expansions.beneath_silverpelt import records, knowledge_sharing
    from integration.quarter_moon.clock import Calendar

    states = [beginning(person).get(records.KEY) for person in (cat, you)]
    participants = {cat.ID, you.ID}

    def addressed(row):
        return (
            isinstance(row, dict)
            and isinstance(row.get("speaker"), str)
            and row["speaker"] in participants
            and isinstance(row.get("recipients"), list)
            and all(isinstance(value, str) for value in row["recipients"])
            and bool((participants - {row["speaker"]}) & set(row["recipients"]))
        )

    if any(
        not isinstance(state, dict)
        or not isinstance(state.get("knowledge_shares"), list)
        or not any(addressed(row) for row in state["knowledge_shares"])
        for state in states
    ):
        return set()
    try:
        clock = Calendar.load(
            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
        )
        copies = []
        for state in states:
            records.validate(state, str(game.clan.name), clock.moon)
            knowledge_sharing.validate(state, clock.moon, tick=clock.tick)
            copies.append(
                {row["id"]: row for row in state["knowledge_shares"] if addressed(row)}
            )
        result = set()
        for identity, row in copies[0].items():
            if copies[1].get(identity) != row:
                continue
            result.update(
                (
                    "omen_shared_knowledge",
                    "knowledge_reported_by_speaker"
                    if row["speaker"] == cat.ID
                    else "knowledge_reported_by_player",
                )
            )
        return result
    except (ValueError, TypeError, KeyError):
        return set()


def experiences(cat, you, game):
    result = set()
    for row in shared_rows(cat, you, "brook_life_events"):
        ids = row.get("involved", ())
        if (
            not isinstance(ids, list)
            or any(not isinstance(i, str) for i in ids)
            or not {cat.ID, you.ID} <= set(ids)
        ):
            continue
        details = row.get("details", {})
        if not isinstance(details, dict):
            continue
        kind = str(row.get("kind", "")).lower()
        if (
            kind == "rescue"
            and details.get("rescuer") == you.ID
            and details.get("rescued") == cat.ID
        ):
            result.add("rescued_by_player")
        if kind == "gathering_rumour":
            result.add("heard_same_gathering_rumour")
        if kind == "dark_training" and details.get("shared_secret") is True:
            result.add("dark_training_shared_secret")
        if kind == "omen_discussed":
            result.add("omen_shared_knowledge")

    history = beginning(cat).get("brook_warrior_assessment", {})
    if not isinstance(history, dict):
        history = {}
    attempts = history.get("attempts", [])
    if (
        str(cat.status.rank) == "apprentice"
        and history.get("passed") is not True
        and isinstance(attempts, list)
        and attempts
        and isinstance(attempts[-1], dict)
    ):
        attempt = attempts[-1]
        if (
            attempt.get("passed") is False
            and attempt.get("mentor") == you.ID
            and attempt.get("assessor", you.ID) == you.ID
            and any(
                row.get("apprentice") == cat.ID
                and row.get("passed") is False
                and row.get("text") == attempt.get("text")
                for row in shared_rows(cat, you, "brook_warrior_assessment_records")
            )
        ):
            result.add("assessment_failed")

    losses = []
    for person in (cat, you):
        rows = beginning(person).get("ww_grief_episodes", [])
        losses.append(
            {
                row["episode"]
                for row in rows
                if isinstance(row, dict)
                and type(row.get("schema")) is int
                and row["schema"] == 1
                and isinstance(row.get("episode"), str)
                and isinstance(row.get("known_by"), list)
                and person.ID in row["known_by"]
            }
            if isinstance(rows, list)
            else set()
        )
    if losses[0] & losses[1]:
        result.add("shared_memory_of_deceased")
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    enabled = getattr(runtime, "selected", ())
    if "beneath-silverpelt" in enabled:
        result.update(reported_knowledge(cat, you, game))
    if "echoes-and-embers" in enabled:
        from expansions.echoes_and_embers.shared_training import shared

        if shared(cat, you, game):
            result.add("dark_training_shared_secret")
    if "interwoven-fates" in enabled:
        from expansions.interwoven_fates import qpr, cross_clan_records

        try:
            if qpr.state(cat, you) == "active":
                result.add("qpr_partner")
            pair = cross_clan_records.find(cat, you)
            trial = pair.get("trials") if isinstance(pair, dict) else None
            if (
                isinstance(trial, dict)
                and trial.get("incoming_id") == cat.ID
                and not any(
                    trial.get(flag) for flag in ("complete", "approved", "rejected")
                )
            ):
                result.add("transfer_trial")
        except (ValueError, TypeError, KeyError):
            pass
    return result


def facts(cat, you, game):
    from integration.core_features.lesson_support import away

    group = current_group(you, game.clan)

    if (
        you is not game.clan.your_cat
        or cat is you
        or group is None
        or any(
            type(c).all_cats.get(c.ID) is not c
            or c.dead
            or c.faded
            or c.moons < 1
            or current_group(c, game.clan) != group
            or c.status.is_lost(group)
            or away(game, c)
            for c in (cat, you)
        )
    ):
        return frozenset()
    age = (
        "target_adult"
        if cat.moons >= 12
        else "target_adolescent"
        if cat.moons >= 6
        else "target_kit"
    )
    result = (
        {"action_allowed", age}
        | states(cat)
        | states(you, "player_")
        | set(voice(cat.personality.trait))
        | appearance(cat)
    )
    if mate_loss(cat, you, game):
        result.add("mate_deceased")
    relation = cat.relationships.get(you.ID)
    if relation is not None:
        if relation.like >= 30:
            result.add("close")
        if relation.like <= -30:
            result.add("hostile")
        if relation.trust >= 30:
            result.add("trust_high")
        if relation.trust <= -30:
            result.add("trust_low")
    if you.ID in cat.mate and cat.ID in you.mate:
        result.add("mate")
    if you.ID in cat.previous_mates and cat.ID not in you.mate:
        result.add("former_mates")
    from integration.core_features.family_visibility import public_parents
    from .affectionate_gifts import public_parents as disclosed_parents

    parents = set(public_parents(you)) & set(disclosed_parents(you))
    other = set(public_parents(cat)) & set(disclosed_parents(cat))
    if cat.ID in parents:
        result.add("parent_of_player")
    if parents & other:
        result.add("sibling_of_player")
    rank = str(cat.status.rank)
    if rank == "leader":
        result.add("leader")
    if rank in ("medicine cat", "medicine cat apprentice"):
        result.add("medicine_cat")
    if rank == "elder":
        result.add("elder")
        if cat.moons >= 120:
            result.add("elder_senior")
    if you.mentor == cat.ID:
        result.add("mentor_of_player")
    scars = {str(getattr(s, "value", s)) for s in cat.pelt.scars}
    if scars & FACE_SCARS and result & {"insecure", "shy"}:
        result.add("scar_self_conscious")
    result.update(experiences(cat, you, game))
    return frozenset(result)
