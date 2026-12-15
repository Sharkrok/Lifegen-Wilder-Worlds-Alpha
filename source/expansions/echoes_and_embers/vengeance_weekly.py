import random
from integration.quarter_moon.clock import Calendar
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault
from . import vengeance_clans as vclans, vengeance_aid_travel as travel

MARKER = "_ww_vengeance_turn_clan"
TERMINAL = frozenset(("abandoned", "ended", "defeated", "exposed", "liberated"))


def ensure_idle(game):
    if getattr(game, MARKER, None) is not None:
        raise RuntimeError(
            "Wait for the vengeance turn to finish before saving or advancing."
        )


def stories(owner, game):
    result = []
    for cat in list(mentorship.population(owner)):
        registry = vengeance_origin.registry(cat, game.clan.age)
        if registry is not None:
            result.extend(
                (cat, key)
                for key, state in sorted(registry["campaigns"].items())
                if state["stage"] not in TERMINAL
                or state.get("pending_escape_choices")
                or travel.active(state)
                or any(
                    k.startswith("pending_player_") or k.startswith("pending_npc_")
                    for k in state
                )
            )
    return result


def prepare_foreign(items, owner, game, rng):
    from wilder_worlds_core.population_transaction import creating
    from wilder_worlds_core.foreign_population_native import pick

    plans = []
    for cat, key in items:
        state = vengeance_assault.owned(cat, key, owner, game)
        if cat.dead or cat.faded or spirit_loss.lost(cat):
            continue

        if (
            state["stage"] == "seeking_asylum"
            and not state.get("pending_player_asylum")
            and not state.get("pending_npc_asylum")
            and state["last_moon"] < game.clan.age
        ):
            plans.extend((cat, clan) for clan in vclans.destinations(state, game))
        elif state["stage"] == "occupation":
            destinations = {
                r["destination_group"]
                for r in state.get("aid_requests", [])
                if r.get("stage") == "pending"
            }
            if state["last_moon"] < game.clan.age and not state.get(
                "pending_player_aid"
            ):
                destinations.update(
                    vclans.group(c, game) for c in vclans.destinations(state, game)
                )
            plans.extend(
                (cat, clan)
                for clan in vclans.destinations(state, game)
                if vclans.group(clan, game) in destinations
            )
    if not plans:
        return
    with creating(owner, game, rng) as lease:
        for actor, clan in plans:
            if clan is not game.clan:
                pick(actor, clan, "leader", 1, owner, game, rng, transaction=lease)


def register_new(owner, game, rng):
    from wilder_worlds_core import hearings

    changed = False
    for cat in list(mentorship.population(owner)):
        if cat.dead or cat.faded or spirit_loss.lost(cat):
            continue
        trial = hearings.read(cat, game.clan.age)
        if (
            trial is None
            or trial.get("stage") != "resolved"
            or trial.get("decision") != "exile"
        ):
            continue
        from wilder_worlds_core.hearing_jurisdiction import case_group, member

        if member(cat, case_group(trial)):
            continue
        registry = vengeance_origin.registry(cat, game.clan.age)
        if (
            registry is not None
            and trial.get("crime_key") in registry["checked_trials"]
        ):
            continue
        vengeance_origin.register(cat, owner, game, rng)
        changed = True
    return changed


def advance(owner, game, rng=random):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from . import vengeance_pending as pending, vengeance_pending_order as order
    from . import (
        vengeance_direct as direct,
        vengeance_foreign as foreign,
        vengeance_occupation as occupation,
        vengeance_aid as aid,
        vengeance_extra as extra,
    )

    ensure_idle(game)
    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    context = spirit_loss.frame(game)
    clan = game.clan
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    setattr(game, MARKER, clan)
    try:
        changed = register_new(owner, game, rng)
        items = []
        for actor, key in stories(owner, game):
            state = vengeance_assault.owned(actor, key, owner, game)
            processed = state.get("controller_tick")
            mentorship.require(
                processed is None
                or type(processed) is int
                and 0 <= processed <= clock.tick,
                "The saved vengeance controller date needs review",
            )
            if processed != clock.tick:
                items.append((actor, key))
        from . import vengeance_aid_travel as travel
        from .vengeance_succession import story_history

        for actor, key in items:
            state = vengeance_assault.owned(actor, key, owner, game)
            with story_history(actor):
                travel.advance(state, owner, game, vclans.publisher(state, game))
        reviewed = [
            (actor, key, pending.reconcile(actor, key, owner, game))
            for actor, key in items
        ]
        if clock.week == 0:
            prepare_foreign(
                [
                    (actor, key)
                    for actor, key, review in reviewed
                    if not review["changed"] and not review["issues"]
                ],
                owner,
                game,
                rng,
            )
        for actor, key, review in reviewed:
            state = vengeance_assault.owned(actor, key, owner, game)
            if review["issues"]:
                state["controller_hold"] = dict(issues=review["issues"], moon=clan.age)
            elif not review["changed"]:
                state.pop("controller_hold", None)
                admitted = order.dispatch(actor, key, owner, game, rng)
                from .vengeance_succession import ready

                if admitted is None and ready(state, game):
                    foreign.advance(actor, key, owner, game, rng)
                    admitted = True
                if (
                    admitted is None
                    and state["stage"] == "occupation"
                    and any(
                        r.get("stage") == "pending"
                        for r in state.get("aid_requests", [])
                    )
                ):
                    aid.advance(actor, key, owner, game, rng)
                    admitted = True
                if (
                    admitted is None
                    and clock.week == 0
                    and state.get("controller_lunar_moon") != clan.age
                ):
                    stage = state["stage"]
                    if stage in ("recruiting", "assault_ready"):
                        direct.advance(actor, key, owner, game, rng)
                    elif stage in (
                        "seeking_asylum",
                        "infiltrating",
                        "awaiting_foreign_succession",
                        "foreign_leader",
                    ):
                        foreign.advance(actor, key, owner, game, rng)
                    elif stage == "occupation":
                        if any(
                            r.get("stage") == "pending"
                            for r in state.get("aid_requests", [])
                        ):
                            aid.advance(actor, key, owner, game, rng)
                        else:
                            occupation.advance(actor, key, owner, game, rng)
                    state = vengeance_assault.owned(actor, key, owner, game)
                    if state["stage"] not in TERMINAL:
                        extra.advance(actor, key, owner, game, rng)
                    state = vengeance_assault.owned(actor, key, owner, game)
                    state["controller_lunar_moon"] = clan.age
            state = vengeance_assault.owned(actor, key, owner, game)
            state["controller_tick"] = clock.tick
            changed = True
        mentorship.require(
            spirit_loss.frame(game) == context, "The vengeance weekly context changed"
        )
        if changed:
            switch_set_value(Switch.saved_clan, False)
        return changed
    except BaseException:
        setattr(game, encounters.FAILED, clan)
        raise
    finally:
        delattr(game, MARKER)


def after_turn(game):
    if mentorship.OWNER not in game._wilder_worlds_runtime.selected:
        return
    mentorship.require(
        getattr(game, "_ww_weekly_turn_processing", False),
        "Vengeance requires the native weekly scheduler",
    )
    from scripts.cat.cats import Cat

    advance(Cat, game)
