from copy import deepcopy
from hashlib import sha256
import json

KEY = "ww_writing_dialogue"
PROFILES = frozenset(
    {
        "clipped",
        "rambling",
        "wry",
        "ceremonial",
        "gentle",
        "guarded",
        "boisterous",
        "scholarly",
        "hesitant",
        "blunt_affectionate",
        "storyteller",
        "restless",
    }
)


def digest(value):
    return sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()


def voice(cat):

    from dialogue.voices import voice as traits

    tags = traits(cat.personality.trait)
    trait = str(cat.personality.trait).lower()
    if tags & {"shy", "insecure"}:
        return "hesitant"
    if tags & {"gentle", "compassionate"}:
        return "gentle"
    if trait in {"methodical", "thoughtful", "know-it-all", "obsessive"}:
        return "scholarly"
    if trait in {"responsible", "righteous", "disciplined", "justified", "faithful"}:
        return "ceremonial"
    if tags & {"reserved", "dark_minded"}:
        return "guarded"
    if tags & {"clever"}:
        return "wry"
    if trait in {"impulsive", "spontaneous", "energetic", "rebellious"}:
        return "restless"
    if tags & {"playful", "bold"}:
        return "boisterous"
    if tags & {"sociable"}:
        return "rambling"
    if tags & {"eccentric", "wise"}:
        return "storyteller"
    if trait in {"grumpy", "strict", "confident", "honest", "sincere"}:
        return "blunt_affectionate"
    return "clipped"


def available(game, one, two):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "interwoven-fates" not in runtime.selected:
        return None
    import i18n
    from scripts.cat.cats import Cat

    state = getattr(game.clan, "_ww_journal", None)
    if (
        i18n.config.get("locale") != "en"
        or state is None
        or state.error
        or state.save_error
        or (state.clan != str(game.clan.name))
    ):
        return None
    if str(one.ID) == str(two.ID):
        return None
    for cat in (one, two):
        if (
            Cat.all_cats.get(str(cat.ID)) is not cat
            or cat.dead
            or cat.faded
            or (cat.moons < 6)
            or (not cat.status.alive_in_player_clan)
            or (not cat.in_camp)
        ):
            return None
    return state


def compatible(candidate, profiles):
    return profiles[candidate["speaker"]] in candidate["styles"] and all(
        (
            profiles[role] in styles
            for role, styles in candidate.get("other_styles", {}).items()
        )
    )


def rendered(candidate, names):
    bindings = dict(names)
    bindings.update(
        {key: names[value] for key, value in candidate.get("roles", {}).items()}
    )
    text = candidate["text"].format(**bindings)
    if candidate.get("spoken"):
        text = names[candidate["speaker"]] + ": " + text
    if candidate.get("stage") == "departure":
        text = "Before the patrol, " + text
    return text


def select(game, state, receipt, actor, target, options):

    from .dialogue_bank import HISTORICAL_TEXTS, REVISION

    CANDIDATES = candidates()
    with state.lock:
        old = state.extra.get(KEY, {"schema": 1, "voices": {}, "episodes": {}})
        if (
            not isinstance(old, dict)
            or type(old.get("schema")) is not int
            or old["schema"] != 1
            or (not isinstance(old.get("voices"), dict))
            or (not isinstance(old.get("episodes"), dict))
        ):
            return None
        if any(
            (
                not isinstance(k, str) or not isinstance(v, str) or v not in PROFILES
                for k, v in old["voices"].items()
            )
        ):
            return None
        if not options or any((i not in CANDIDATES for i in options)):
            return None
        uid = digest([str(game.clan.name), receipt])
        existing = old["episodes"].get(uid)
        if existing is None:
            matching = [
                row
                for row in old["episodes"].values()
                if isinstance(row, dict)
                and row.get("receipt") == receipt
                and (row.get("actor") == str(actor.ID))
                and (row.get("target") == str(target.ID))
            ]
            if len(matching) > 1:
                return None
            if matching:
                existing = matching[0]
        if existing is not None:
            if (
                not isinstance(existing, dict)
                or existing.get("receipt") != receipt
                or existing.get("actor") != str(actor.ID)
                or (existing.get("target") != str(target.ID))
                or (existing.get("candidate") not in options)
                or (not isinstance(existing.get("text"), str))
                or (not isinstance(existing.get("names"), dict))
                or (set(existing["names"]) != {"actor", "target"})
                or (not all((isinstance(v, str) for v in existing["names"].values())))
            ):
                return None
            identifier = existing["candidate"]
            names = existing["names"]
            if existing.get("revision") is None:
                historic = HISTORICAL_TEXTS.get(identifier)
                if historic is None:
                    return None
                expected = historic["text"].format(**names)
                if historic["spoken"]:
                    expected = names["actor"] + ": " + expected
            elif existing["revision"] == REVISION:
                candidate = CANDIDATES[identifier]
                expected = rendered(candidate, names)
                speaker = actor if candidate["speaker"] == "actor" else target
                if (
                    existing.get("speaker") != str(speaker.ID)
                    or old["voices"].get(str(speaker.ID)) not in candidate["styles"]
                    or existing.get("voice") != old["voices"].get(str(speaker.ID))
                ):
                    return None
                profiles = {
                    role: old["voices"].get(str(cat.ID))
                    for role, cat in (("actor", actor), ("target", target))
                }
                if not compatible(candidate, profiles):
                    return None
            else:
                return None
            if existing["text"] != expected:
                return None
            if (
                not isinstance(existing.get("knowledge"), dict)
                or set(existing["knowledge"]) != {str(actor.ID), str(target.ID)}
                or any(
                    (
                        not isinstance(v, dict)
                        or v.get("source") != "direct_participation"
                        for v in existing["knowledge"].values()
                    )
                )
            ):
                return None
            return deepcopy(existing)
        data = deepcopy(old)
        profiles = {
            role: data["voices"].setdefault(str(cat.ID), voice(cat))
            if cat.moons >= 6
            else None
            for role, cat in (("actor", actor), ("target", target))
        }
        eligible = [i for i in options if compatible(CANDIDATES[i], profiles)]

        stamp = list(clock(game))
        if not eligible:
            return None
        previous = [
            row["candidate"]
            for row in data["episodes"].values()
            if isinstance(row, dict)
            and row.get("actor") == str(actor.ID)
            and (row.get("target") == str(target.ID))
            and (row.get("candidate") in eligible)
        ]
        avoid = previous[-(len(eligible) - 1) :] if len(eligible) > 1 else []
        choices = [i for i in eligible if i not in avoid] or eligible
        identifier = choices[int(uid[:16], 16) % len(choices)]
        candidate = CANDIDATES[identifier]
        names = {"actor": str(actor.name), "target": str(target.name)}
        speaker = actor if candidate["speaker"] == "actor" else target
        row = dict(
            receipt=deepcopy(receipt),
            candidate=identifier,
            text=rendered(candidate, names),
            actor=str(actor.ID),
            target=str(target.ID),
            speaker=str(speaker.ID),
            voice=profiles[candidate["speaker"]],
            revision=REVISION,
            names=names,
            knowledge={
                str(cat.ID): dict(source="direct_participation", learned_at=stamp)
                for cat in (actor, target)
            },
        )
        data["episodes"][uid] = row
        state.extra[KEY] = data
        state.dirty = True
        return deepcopy(row)


def qpr_text(game, one, two, action):
    from expansions.interwoven_fates import qpr

    state = available(game, one, two)
    if state is None or min(one.moons, two.moons) < 12 or one.is_related(two, True):
        return None
    if action not in ("offer", "accept", "decline", "end", "autonomy"):
        return None
    if action == "autonomy" and str(game.clan.your_cat.ID) in (
        str(one.ID),
        str(two.ID),
    ):
        return None
    first, second = (qpr.read(one), qpr.read(two))
    if not first["events"] or not second["events"]:
        return None
    source = first["events"][-1]
    if (
        source != second["events"][-1]
        or source.get("moon") != game.clan.age
        or len(source.get("participants", [])) != 2
        or (set(source["participants"]) != {str(one.ID), str(two.ID)})
    ):
        return None
    actual = qpr.state(one, two)
    kind = {
        "active": "qpr_accepted",
        "declined": "qpr_declined",
        "ended": "qpr_ended",
    }.get(actual)
    expected = {"accept": "qpr_accepted", "decline": "qpr_declined", "end": "qpr_ended"}
    if source.get("kind") != kind or (action in expected and expected[action] != kind):
        return None
    if action in expected and source["participants"][0] != str(one.ID):
        return None
    if action == "offer" and source["participants"][1] != str(one.ID):
        return None
    if actual in ("active", "declined"):
        link = first["partners"].get(str(two.ID))
        if not link or link["proposer"] not in (str(one.ID), str(two.ID)):
            return None
        actor, target = (one, two) if link["proposer"] == str(one.ID) else (two, one)
        if source["participants"] != [str(target.ID), str(actor.ID)]:
            return None
    elif actual == "ended":
        target, actor = (
            (one, two) if source["participants"][0] == str(one.ID) else (two, one)
        )
    else:
        return None
    options = route(kind)
    npc = str(game.clan.your_cat.ID) not in (str(one.ID), str(two.ID))
    if not npc:
        options = [
            i
            for i in options
            if not i.startswith(("WW_B009_AUTONOMOUS", "WW_B018_AUTONOMOUS"))
        ]
    from dialogue.voices import voice as traits

    if "reserved" not in traits(target.personality.trait):
        options = [i for i in options if i != "WW_B007_QPR_CONSENT_RESPONSES_03"]
    if not qpr.npc_accepts(actor, target):
        options = [i for i in options if i != "WW_B008_QPR_NONROMANTIC_ACCEPTANCE_01"]
    if actual == "declined":
        relations = [
            a.relationships.get(str(b.ID)) for a, b in ((one, two), (two, one))
        ]
        if not all((r is not None and r.like >= 30 for r in relations)):
            return None
    receipt = dict(
        kind=kind,
        source=deepcopy(source),
        indices={
            str(one.ID): len(first["events"]) - 1,
            str(two.ID): len(second["events"]) - 1,
        },
    )
    chosen = select(game, state, receipt, actor, target, options)
    return chosen["text"] if chosen else None


def clock(game):
    if getattr(game, "_ww_weekly_loop_enabled", False):
        from integration.quarter_moon.clock import Calendar

        return (
            "week",
            Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            ).tick,
        )
    return ("moon", game.clan.age)


def candidates():
    from .dialogue_bank import CANDIDATES

    return CANDIDATES


def route(name):
    return [key for key, row in candidates().items() if row["route"] == name]
