from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.hearing_jurisdiction import current_group, member, official
from wilder_worlds_core.services import rank
from . import records
from .calling import CallPlan, plan
from .eligibility import SILVERPELT
from .scheduling import monthly_offer

HISTORY = "brook_prophecy_history"
MARKER = "_ww_silverpelt_transaction"


def require(condition, message):
    if not condition:
        raise records.StateError(message)


def commit(
    owner,
    game,
    proposal,
    rng,
    *,
    selected,
    event_factory,
    get_saved,
    set_saved,
    turn_token=None,
):

    require(isinstance(proposal, CallPlan), "Review the prophecy plan again")
    selected = frozenset(selected)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    require(
        runtime is not None
        and runtime is proposal.runtime
        and runtime.selected == selected == proposal.selected
        and SILVERPELT in selected,
        "The selected prophecy runtime changed",
    )
    require(not getattr(game, MARKER, False), "A prophecy action is already running")
    from .turn_context import allowed

    require(allowed(game, turn_token), "Wait for the weekly turn to finish")
    clan = game.clan
    group = current_group(clan.your_cat, clan)

    def frame():
        require(
            game.clan is clan is proposal.world
            and clan.your_cat is proposal.player
            and getattr(clan, "leader", None) is proposal.leader
            and current_group(clan.your_cat, clan) == group
            and game._wilder_worlds_runtime is runtime
            and runtime.selected == selected,
            "The prophecy world or participants changed",
        )
        clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
        require(
            (clock.moon, getattr(clan, "_ww_weekly_clock", None)) == proposal.clock,
            "The prophecy clock changed",
        )
        return clock

    clock = frame()
    require(
        rng.getstate() == proposal.rng_before,
        "The random stream changed; review the prophecy again",
    )
    cats = list(owner.all_cats_list)
    registry = {str(cat.ID): cat for cat in cats}
    require(
        len(registry) == len(cats)
        and all(owner.all_cats.get(cat.ID) is cat for cat in cats),
        "Prophecy participant identities need review",
    )
    current = records.read(cats, str(clan.name), clock.moon)
    require(
        current["revision"] == proposal.expected_revision,
        "The prophecy revision changed",
    )
    if proposal.origin == "call":
        require(len(proposal.request) == 3, "The prophecy request needs review")
        ident, quest, context = proposal.request
        fresh = plan(
            owner,
            game,
            current,
            registry.get(ident),
            quest,
            context,
            rng,
            selected=selected,
        )
    elif proposal.origin == "lunar-offer":
        require(proposal.request == (), "The lunar offer request needs review")
        fresh = monthly_offer(owner, game, current, rng, selected=selected)
    elif proposal.origin == "interpretations":
        require(proposal.request == (), "The interpretation request needs review")
        from .interpretations import plan as interpretation_plan

        fresh = interpretation_plan(owner, game, current, rng, selected=selected)
    else:
        raise records.StateError("Unsupported prophecy action")
    require(
        fresh is not None
        and fresh.state == proposal.state
        and fresh.notices == proposal.notices
        and fresh.rng_after == proposal.rng_after,
        "The prophecy context or proposal changed",
    )

    active = proposal.state["active"] or {}
    holders = [clan.your_cat, registry.get(active.get("receiver"))]
    holders += [registry.get(ident) for ident in active.get("receivers", [])]
    if proposal.origin == "interpretations":
        from .interpretations import readers

        holders.extend(readers(owner, game))
        holders.extend(
            cat
            for cat in cats
            if (records.beginning(cat).get(records.KEY) or {}).get("clan")
            == str(clan.name)
        )
    else:
        from .availability import journey_group

        origin = journey_group(clan, active) if active else group
        holders.append(official(owner, clan, origin, "leader"))
        holders.extend(
            cat
            for cat in cats
            if member(cat, origin)
            and rank(cat) in ("medicine cat", "medicine cat apprentice")
        )
    holders = list({str(cat.ID): cat for cat in holders if cat is not None}.values())
    require(
        holders and all(registry.get(str(cat.ID)) is cat for cat in holders),
        "The prophecy holders changed",
    )
    targets = {str(cat.ID): cat for cat in holders}
    for row in proposal.notices:
        for ident in row["ids"]:
            require(ident in registry, "A prophecy witness is no longer registered")
            targets[ident] = registry[ident]
    snapshots = [(cat, cat.history, cat.history.beginning) for cat in targets.values()]
    require(
        len({id(history) for _, history, _ in snapshots}) == len(snapshots),
        "Shared history objects need review",
    )
    for cat, _, _ in snapshots:
        if any(str(cat.ID) in row["ids"] for row in proposal.notices):
            history = records.beginning(cat)
            require(
                isinstance(history.get(HISTORY, []), list),
                "The prophecy notice archive needs review",
            )
    feed = game.cur_events_list
    before_feed = list(feed)
    saved = get_saved()
    before_rng = rng.getstate()
    had_marker, marker = hasattr(game, MARKER), getattr(game, MARKER, None)
    setattr(game, MARKER, True)
    try:
        events = [
            event_factory(row["text"], ["misc"], list(row["ids"]))
            for row in proposal.notices
        ]
        require(
            all(
                event is not None
                and getattr(event, "text", None) == row["text"]
                and getattr(event, "types", None) == ["misc"]
                and getattr(event, "cats_involved", None) == row["ids"]
                for event, row in zip(events, proposal.notices)
            ),
            "The native prophecy event payload changed",
        )
        frame()
        require(
            game.cur_events_list is feed
            and len(feed) == len(before_feed)
            and all(a is b for a, b in zip(feed, before_feed))
            and rng.getstate() == before_rng,
            "The native event constructor changed the world",
        )
        for cat, history, beginning in snapshots:
            require(
                cat.history is history and history.beginning is beginning,
                "A prophecy history changed during preparation",
            )
        committed = records.store(
            cats,
            holders,
            proposal.state,
            str(clan.name),
            clock.moon,
            expected_revision=proposal.expected_revision,
        )

        for cat, history, _ in snapshots:
            additions = [
                deepcopy(row) for row in proposal.notices if str(cat.ID) in row["ids"]
            ]
            if additions:
                beginning = deepcopy(records.beginning(cat))
                beginning.setdefault(HISTORY, []).extend(additions)
                history.beginning = beginning
        frame()
        feed.extend(events)
        rng.setstate(proposal.rng_after)
        set_saved(False)
        frame()
        require(
            game.cur_events_list is feed,
            "The native event feed changed during publication",
        )
        return committed
    except BaseException as failure:
        errors = []
        for _, history, beginning in reversed(snapshots):
            try:
                history.beginning = beginning
            except BaseException as error:
                errors.append(error)
        try:
            feed[:] = before_feed
            if game.clan is clan:
                game.cur_events_list = feed
            rng.setstate(before_rng)
            set_saved(saved)
        except BaseException as error:
            errors.append(error)
        if errors:
            raise records.StateError(
                "Prophecy rollback failed; preserve this world for review"
            ) from failure
        raise
    finally:
        if had_marker:
            setattr(game, MARKER, marker)
        else:
            delattr(game, MARKER)
