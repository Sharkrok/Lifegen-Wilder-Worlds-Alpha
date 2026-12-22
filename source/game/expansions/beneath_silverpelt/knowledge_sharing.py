from copy import deepcopy
from dataclasses import dataclass
import hashlib, json
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, member
from . import records
from .actions import population, BusyAction, StaleAction
from .availability import traveling

FIELD = "knowledge_shares"


def identity(arc, key, speaker, recipients, mode):
    value = [arc, key, speaker, sorted(recipients), mode]
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
    ).hexdigest()


def source(state, arc_id, key, speaker, moon):
    arcs = [*state["completed"], *([state["active"]] if state["active"] else [])]
    matches = [
        (arc, row)
        for arc in arcs
        if arc["id"] == arc_id
        for row in arc.get("knowledge", [])
        if row.get("key") == key
        and row.get("observer") == speaker
        and row.get("private") is True
    ]
    records.require(
        len(matches) == 1, "The personal observation is missing or duplicated"
    )
    arc, row = matches[0]
    records.require(
        isinstance(row.get("description"), str)
        and bool(row["description"])
        and type(row.get("moon")) is int
        and arc["started"] <= row["moon"] <= moon,
        "Personal observation details",
    )
    records.ids(row.get("ids"), "Observation subjects")
    records.require(bool(row["ids"]), "Observation subjects")
    if row.get("ww_tick") is not None:
        records.require(
            type(row["ww_tick"]) is int and row["ww_tick"] // 4 == row["moon"],
            "Observation week",
        )
    return arc, row


RESPONSE_KINDS = frozenset(("named", "supportive", "skeptical", "cautious"))


def response_text(kind, speaker, listener):
    lines = {
        "named": listener
        + " asks "
        + speaker
        + " to explain exactly what they saw, and wants a chance to answer for themself.",
        "supportive": listener
        + " takes "
        + speaker
        + "'s account seriously and offers to help check what happened.",
        "skeptical": listener
        + " is reluctant to trust "
        + speaker
        + "'s account and asks for something they can verify.",
        "cautious": listener
        + " listens to "
        + speaker
        + " and asks what could help confirm the account.",
    }
    return lines[kind]


def responses(speaker, targets, observation):
    result = []
    for listener in targets:
        relation = listener.relationships.get(speaker.ID)
        trust = getattr(relation, "trust", 0) if relation is not None else 0
        kind = (
            "named"
            if listener.ID in observation["ids"]
            else "supportive"
            if trust >= 40
            else "skeptical"
            if trust <= -30
            else "cautious"
        )
        result.append(
            dict(
                listener=listener.ID,
                kind=kind,
                text=response_text(kind, str(speaker.name), str(listener.name)),
            )
        )
    return result


def validate(state, moon, *, tick=None):
    rows = state.get(FIELD, [])
    records.require(isinstance(rows, list), "Shared observation records")
    seen = set()
    for row in rows:
        records.require(
            isinstance(row, dict)
            and type(row.get("version")) is int
            and row["version"] == 1,
            "Shared observation version",
        )
        records.require(
            all(
                isinstance(row.get(k), str) and row[k]
                for k in ("id", "arc", "key", "speaker", "speaker_name", "description")
            ),
            "Shared observation identity",
        )
        records.ids(row.get("recipients"), "Shared observation audience")
        records.require(
            bool(row["recipients"])
            and row["speaker"] not in row["recipients"]
            and row.get("mode") in ("private", "clan"),
            "Shared observation audience",
        )
        names = row.get("recipient_names")
        records.require(
            isinstance(names, dict)
            and set(names) == set(row["recipients"])
            and all(isinstance(v, str) and v for v in names.values()),
            "Shared audience names",
        )
        _, original = source(state, row["arc"], row["key"], row["speaker"], moon)
        records.require(
            row["description"] == original["description"]
            and row.get("discovered_moon") == original["moon"]
            and row.get("discovered_tick") == original.get("ww_tick"),
            "Shared observation provenance",
        )
        records.require(
            type(row.get("tick")) is int
            and original["moon"] * 4
            <= row["tick"]
            <= (moon * 4 + 3 if tick is None else tick),
            "Shared observation date",
        )
        records.require(
            row["id"]
            == identity(
                row["arc"], row["key"], row["speaker"], row["recipients"], row["mode"]
            )
            and row["id"] not in seen,
            "Shared observation receipt",
        )
        if "responses" in row:
            replies = row["responses"]
            records.require(
                isinstance(replies, list) and len(replies) == len(row["recipients"]),
                "Shared report responses",
            )
            for listener, reply in zip(row["recipients"], replies):
                records.require(
                    isinstance(reply, dict)
                    and reply.get("listener") == listener
                    and reply.get("kind") in RESPONSE_KINDS,
                    "Shared report responder",
                )
                records.require(
                    (reply["kind"] == "named") == (listener in original["ids"]),
                    "Shared report named response",
                )
                records.require(
                    reply.get("text")
                    == response_text(
                        reply["kind"], row["speaker_name"], names[listener]
                    ),
                    "Shared report response text",
                )

        seen.add(row["id"])


def available(cat):
    return (
        cat is not None
        and not cat.dead
        and not getattr(cat, "faded", False)
        and not (cat.history.beginning or {}).get("brook_soul_lost")
    )


def residence(world, cat):
    return cat.status.group_ID, current_group(cat, world)


def audience(world, cats, state, speaker, mode, listener_id=None):
    group, clan_group = residence(world, speaker)
    records.require(
        available(speaker) and group is not None,
        "A present living observer must share the report",
    )
    active = state["active"] or {}
    speaker_away = traveling(speaker, world, active)

    def together(cat):
        return (
            available(cat)
            and cat is not speaker
            and cat.status.group_ID == group
            and traveling(cat, world, active) == speaker_away
        )

    if mode == "clan":
        records.require(
            clan_group is not None and not speaker_away and listener_id is None,
            "Return to the Clan before reporting to Clanmates",
        )
        return tuple(
            sorted(
                (cat for cat in cats if together(cat) and member(cat, clan_group)),
                key=lambda cat: (len(cat.ID), cat.ID),
            )
        )
    records.require(
        mode == "private" and isinstance(listener_id, str), "Choose a report audience"
    )
    matches = [cat for cat in cats if cat.ID == listener_id and together(cat)]
    records.require(len(matches) == 1, "The selected listener is no longer here")
    return tuple(matches)


@dataclass(frozen=True)
class Request:
    clan: object
    player: object
    runtime: object
    selected: frozenset
    clock: object
    cats: tuple
    expected: dict
    arc: str
    key: str
    observation: dict
    mode: str
    listener: object
    recipients: tuple
    locations: tuple


def _locations(world, speaker, recipients):
    return tuple(
        (cat.ID, residence(world, cat), available(cat))
        for cat in (speaker, *recipients)
    )


def _same_frame(game, request):
    clan = game.clan
    return (
        clan is request.clan
        and clan.your_cat is request.player
        and game._wilder_worlds_runtime is request.runtime
        and request.runtime.selected == request.selected
        and Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        == request.clock
    )


def capture(owner, game, arc, key, mode, *, listener_id=None, expected=None):
    if getattr(game, "_ww_weekly_turn_processing", False):
        raise BusyAction("Wait for the weekly turn to finish.")
    runtime = game._wilder_worlds_runtime
    records.require(
        "beneath-silverpelt" in runtime.selected, "Prophecies are not selected"
    )
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    cats = population(owner)
    state = records.read(cats, str(clan.name), clock.moon)
    records.require(
        expected is None or state == expected,
        "The journal changed. Review the observation again",
    )
    validate(state, clock.moon, tick=clock.tick)
    speaker = clan.your_cat
    records.require(owner.all_cats.get(speaker.ID) is speaker, "The observer changed")
    _, observation = source(state, arc, key, speaker.ID, clock.moon)
    records.require(
        observation.get("ww_tick") is None or observation["ww_tick"] <= clock.tick,
        "The observation belongs to a later week",
    )
    targets = audience(clan, cats, state, speaker, mode, listener_id)
    told = {
        ident
        for row in state.get(FIELD, [])
        if row["arc"] == arc and row["key"] == key and row["speaker"] == speaker.ID
        for ident in row["recipients"]
    }
    targets = tuple(c for c in targets if c.ID not in told)
    if not targets:
        return None
    return Request(
        clan,
        speaker,
        runtime,
        frozenset(runtime.selected),
        clock,
        cats,
        deepcopy(state),
        arc,
        key,
        deepcopy(observation),
        mode,
        listener_id,
        targets,
        _locations(clan, speaker, targets),
    )


def apply(owner, game, request, rng, *, get_saved, set_saved, inheritance=None):
    if getattr(game, "_ww_weekly_turn_processing", False):
        raise BusyAction("Wait for the weekly turn to finish.")
    if not isinstance(request, Request):
        raise StaleAction("Review the report before sharing it.")
    clan = game.clan
    if not _same_frame(game, request):
        raise StaleAction("The game changed. Review the audience again.")
    cats = population(owner)
    if len(cats) != len(request.cats) or any(
        a is not b for a, b in zip(cats, request.cats)
    ):
        raise StaleAction("The participants changed. Review the audience again.")
    if _locations(clan, request.player, request.recipients) != request.locations:
        raise StaleAction(
            "The participants moved or became unavailable. Review the audience again."
        )
    state = records.read(cats, str(clan.name), request.clock.moon)
    validate(state, request.clock.moon, tick=request.clock.tick)
    ident = identity(
        request.arc,
        request.key,
        request.player.ID,
        [c.ID for c in request.recipients],
        request.mode,
    )
    if any(row["id"] == ident for row in state.get(FIELD, [])):
        return False
    if state != request.expected:
        raise StaleAction("The journal changed. Review the observation again.")
    now = capture(
        owner,
        game,
        request.arc,
        request.key,
        request.mode,
        listener_id=request.listener,
        expected=state,
    )
    if (
        now is None
        or now.recipients != request.recipients
        or now.observation != request.observation
    ):
        raise StaleAction("The audience changed. Review the report again.")
    if inheritance is None:
        from scripts.cat_relations.inheritance import Inheritance

        inheritance = Inheritance
    from .journey_transaction import atomic

    speaker = request.player
    targets = request.recipients
    original = request.observation
    clock = request.clock
    row = dict(
        version=1,
        id=ident,
        arc=request.arc,
        key=request.key,
        speaker=speaker.ID,
        speaker_name=str(speaker.name),
        recipients=[c.ID for c in targets],
        recipient_names={c.ID: str(c.name) for c in targets},
        mode=request.mode,
        tick=clock.tick,
        description=original["description"],
        discovered_moon=original["moon"],
        discovered_tick=original.get("ww_tick"),
    )
    with atomic(
        owner,
        game,
        rng,
        inheritance=inheritance,
        get_saved=get_saved,
        set_saved=set_saved,
    ):
        row["responses"] = responses(speaker, targets, original)
        updated = deepcopy(state)
        updated.setdefault(FIELD, []).append(row)
        holders = [
            c
            for c in cats
            if (records.beginning(c).get(records.KEY) or {}).get("clan")
            == str(clan.name)
        ]
        holders = list({c.ID: c for c in [*holders, speaker, *targets]}.values())
        committed = records.store(
            cats,
            holders,
            updated,
            str(clan.name),
            clock.moon,
            expected_revision=state["revision"],
        )

        set_saved(False)
        records.require(
            _same_frame(game, request)
            and all(owner.all_cats.get(c.ID) is c for c in cats)
            and len(owner.all_cats) == len(cats)
            and _locations(clan, speaker, targets) == request.locations,
            "The report context changed",
        )
        return committed
