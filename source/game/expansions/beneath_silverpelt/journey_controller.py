from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, member, official
from . import records
from .availability import journey_group
from .catalog import templates
from .controller import HISTORY, require
from .eligibility import SILVERPELT, INTERWOVEN, EMBERS, receiver_valid
from .journeys import JourneyEngine
from .journey_transaction import atomic


def run(
    owner,
    game,
    expected,
    rng,
    *,
    selected,
    event_factory,
    get_saved,
    set_saved,
    action=None,
    party_ids=None,
    target_id=None,
    inheritance=None,
    turn_token=None,
    observer_id=None,
    subject_ids=None,
):

    selected = frozenset(selected)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    require(
        runtime is not None and runtime.selected == selected and SILVERPELT in selected,
        "The selected prophecy runtime changed",
    )
    from .turn_context import allowed

    require(allowed(game, turn_token), "Wait for the weekly turn to finish")
    clan, player, leader = (
        game.clan,
        game.clan.your_cat,
        getattr(game.clan, "leader", None),
    )
    player_group = current_group(player, clan)
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    if action is None and not clock.moon_boundary:
        return False
    cats = list(owner.all_cats_list)
    registry = {str(cat.ID): cat for cat in cats}
    require(
        len(registry) == len(cats) == len(owner.all_cats)
        and all(owner.all_cats.get(cat.ID) is cat for cat in cats),
        "Prophecy participant identities need review",
    )
    state = records.read(cats, str(clan.name), clock.moon)
    require(state == expected, "The journey changed; review the choice again")
    active = state["active"]
    if active is None or action is None and state["processed_moon"] == clock.moon:
        return False
    for row in [active, *state["completed"]]:
        require(
            all(
                row.get(field, 0) <= clock.tick
                for field in ("ww_stage_tick", "ww_started_tick")
            ),
            "The journey date is later than the current week",
        )
    require(
        active["quest"]["id"] in {q["id"] for q in templates()},
        "Unsupported saved prophecy template",
    )
    family = active["quest"]["family"]
    group = journey_group(clan, active)
    if family in ("vengeance", "dark_war", "spirit_rescue") and EMBERS not in selected:
        return False
    if family == "diplomacy" and INTERWOVEN not in selected:
        return False
    if action is not None:
        require(
            isinstance(action, str)
            and action
            in (
                "healer",
                "warrior",
                "decline",
                "accept",
                "cautious",
                "press",
                "careful",
                "return",
                "dream",
                "encounter",
            ),
            "Unsupported prophecy choice",
        )
        if action in ("healer", "warrior", "accept", "cautious") and (
            group is None or not receiver_valid(registry.get(active["receiver"]), group)
        ):
            return False
    if party_ids is not None:
        require(
            isinstance(party_ids, (tuple, list))
            and all(isinstance(v, str) and v in registry for v in party_ids)
            and len(party_ids) == len(set(party_ids)),
            "The requested party changed",
        )
    require(
        target_id is None
        if action != "dream"
        else isinstance(target_id, str) and bool(target_id),
        "The dream target needs review",
    )
    require(
        action != "dream" or party_ids is None,
        "A dream does not select a journey party",
    )
    if action == "encounter":
        require(
            isinstance(observer_id, str)
            and observer_id in registry
            and isinstance(subject_ids, (tuple, list))
            and bool(subject_ids)
            and all(
                isinstance(ident, str) and ident in registry and ident != observer_id
                for ident in subject_ids
            )
            and len(subject_ids) == len(set(subject_ids))
            and party_ids is None
            and target_id is None,
            "The witnessed conversation participants changed",
        )
        from .event_presence import pool

        participants = [
            registry[observer_id],
            *[registry[ident] for ident in subject_ids],
        ]
        present = pool(participants, registry[observer_id], owner, game)
        require(
            len(present) == len(participants),
            "The witnessed conversation is no longer together",
        )
    else:
        require(
            observer_id is None and subject_ids is None,
            "Only an encounter selects witnesses",
        )
    if inheritance is None:
        from scripts.cat_relations.inheritance import Inheritance

        inheritance = Inheritance
    frame_clock = deepcopy(getattr(clan, "_ww_weekly_clock", None))

    def frame():
        require(
            game.clan is clan
            and clan.your_cat is player
            and getattr(clan, "leader", None) is leader
            and current_group(player, clan) == player_group
            and game._wilder_worlds_runtime is runtime
            and runtime.selected == selected
            and clan.age == clock.moon
            and getattr(clan, "_ww_weekly_clock", None) == frame_clock,
            "The game changed during the journey action",
        )
        require(
            len(owner.all_cats) == len(registry)
            and all(owner.all_cats.get(cat.ID) is cat for cat in cats),
            "The journey population changed",
        )

    with atomic(
        owner,
        game,
        rng,
        inheritance=inheritance,
        get_saved=get_saved,
        set_saved=set_saved,
    ):
        engine = JourneyEngine(state, selected, game)
        if action in ("accept", "cautious") and party_ids is not None:
            admitted = engine.party(owner, game, engine.current, requested=party_ids)
            if {cat.ID for cat in admitted} != set(party_ids):
                return False
        if action == "encounter":
            engine.encounter(
                registry[observer_id],
                [registry[ident] for ident in subject_ids],
                owner,
                game,
                rng,
            )
        elif action is None:
            engine.month(owner, game, rng)
        elif action == "dream":
            if not engine.dream(owner, game, target_id, rng):
                return False
        elif not engine.choose(owner, game, action, rng, party_ids=party_ids):
            return False
        if not engine.changed or action == "encounter" and engine.current == state:
            return False
        frame()
        updated = engine.current
        if updated["active"] and (
            (updated["active"].get("stage"), updated["active"].get("stage_moon"))
            != (active.get("stage"), active.get("stage_moon"))
        ):
            updated["active"]["ww_stage_tick"] = clock.tick
        resource_transition = getattr(game, "_ww_journey_resource_transition", None)
        resource_refresh = (
            resource_transition(state, updated, clock)
            if resource_transition is not None
            else None
        )
        require(
            resource_refresh is None or callable(resource_refresh),
            "Journey resource refresh needs review",
        )
        records.validate(updated, str(clan.name), clock.moon)
        events = [
            event_factory(row["text"], ["misc"], list(row["ids"]))
            for row in engine.notices
        ]
        require(
            all(
                getattr(event, "text", None) == row["text"]
                and getattr(event, "types", None) == ["misc"]
                and getattr(event, "cats_involved", None) == row["ids"]
                for event, row in zip(events, engine.notices)
            ),
            "The native journey event payload changed",
        )
        frame()
        now_active = updated["active"] or active
        holders = [
            player,
            official(owner, clan, group, "leader"),
            registry.get(now_active.get("receiver")),
        ]
        holders += [registry.get(ident) for ident in now_active.get("receivers", [])]
        holders += [
            cat
            for cat in cats
            if member(cat, group)
            and str(getattr(cat.status.rank, "value", cat.status.rank))
            in ("medicine cat", "medicine cat apprentice")
        ]
        holders += [
            cat
            for cat in cats
            if (records.beginning(cat).get(records.KEY) or {}).get("clan")
            == str(clan.name)
        ]
        holders = list(
            {str(cat.ID): cat for cat in holders if cat is not None}.values()
        )
        require(
            all(registry.get(str(cat.ID)) is cat for cat in holders),
            "The journey holders changed",
        )
        committed = records.store(
            cats,
            holders,
            updated,
            str(clan.name),
            clock.moon,
            expected_revision=state["revision"],
        )
        if resource_refresh is not None:
            resource_refresh()
        for cat in cats:
            additions = [
                deepcopy(row) for row in engine.notices if str(cat.ID) in row["ids"]
            ]
            if additions:
                history = deepcopy(records.beginning(cat))
                require(
                    isinstance(history.get(HISTORY, []), list),
                    "The journey notice archive needs review",
                )
                history.setdefault(HISTORY, []).extend(additions)
                cat.history.beginning = history
        game.cur_events_list.extend(events)
        set_saved(False)
        frame()
        return committed
