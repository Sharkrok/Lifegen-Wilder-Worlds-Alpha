from copy import deepcopy
from dataclasses import dataclass
import random
from . import mentorship, spirit_loss, encounters, vengeance_assault
from . import vengeance_escape_rules as rules
from . import vengeance_clans as vclans


def state(villain, trial_key, owner, game):
    value = vengeance_assault.owned(villain, trial_key, owner, game)
    mentorship.require(
        value["stage"] == "occupation"
        and vclans.officer(value, owner, game) is villain
        and not villain.dead,
        "The vengeance occupation is no longer active",
    )
    return value


def participants(plan, owner, game, *, group):
    mentorship.require(
        isinstance(plan, dict)
        and type(plan.get("moon")) is int
        and 0 <= plan["moon"] <= game.clan.age
        and isinstance(plan.get("fugitive_id"), str)
        and isinstance(plan.get("companion_ids"), list)
        and not plan.get("player_approved"),
        "The saved escape choice needs review",
    )
    ids = [plan["fugitive_id"], *plan["companion_ids"]]
    mentorship.require(
        all(isinstance(key, str) for key in ids) and len(ids) == len(set(ids)),
        "The escape participant list needs review",
    )
    cats = tuple(owner.fetch_cat(key) for key in ids)
    mentorship.require(
        all(
            cat is not None
            and not cat.dead
            and not cat.faded
            and not spirit_loss.lost(cat)
            and vclans.member(cat, group)
            and vclans.on_site(cat, game)
            and cat is not vclans.officer(dict(home_group=group), owner, game)
            for cat in cats
        ),
        "An escape participant is no longer available",
    )
    return cats


@dataclass(frozen=True)
class Request:
    context: tuple
    villain: object
    trial_key: str
    key: str
    plan: dict
    cats: tuple
    stamps: tuple
    deputy: object


def capture(villain, trial_key, key, owner, game):
    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    value = state(villain, trial_key, owner, game)
    pending = value.get("pending_escape_choices", {})
    mentorship.require(
        isinstance(pending, dict), "The pending escape choices need review"
    )
    if key not in pending:
        return None
    plan = pending[key]
    from .vengeance_escape_lifecycle import inspect

    fresh, reason = inspect(value, key, plan, owner, game)

    comparison = (
        dict(plan, control_id=fresh["control_id"])
        if fresh is not None and "control_id" not in plan
        else plan
    )
    mentorship.require(
        fresh is not None and reason is None and fresh == comparison,
        "The escape family or controlling character changed; review the choice",
    )
    cats = participants(plan, owner, game, group=value["home_group"])
    mentorship.require(
        key == "escape:" + plan["fugitive_id"] + ":" + str(plan["moon"]),
        "The escape choice identity changed",
    )
    return Request(
        spirit_loss.frame(game),
        villain,
        trial_key,
        key,
        deepcopy(plan),
        cats,
        tuple(encounters.actor_stamp(cat, game) for cat in cats),
        vclans.officer(value, owner, game, "deputy"),
    )


def prepare(fugitive, villain, trial_key, owner, game, rng=random):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.population(owner)
    value = state(villain, trial_key, owner, game)
    mentorship.require(
        owner.all_cats.get(getattr(fugitive, "ID", None)) is fugitive
        and not fugitive.dead
        and fugitive.moons >= 6
        and vclans.local(fugitive, value)
        and vclans.on_site(fugitive, game)
        and fugitive is not villain,
        "The escaping cat is unavailable",
    )
    key = "escape:" + str(fugitive.ID) + ":" + str(game.clan.age)
    if key in value.get("applied_escapes", []):
        return None
    if key in value.get("deferred_escape_choices", {}):
        return None
    if key in value.get("pending_escape_choices", {}):
        return capture(villain, trial_key, key, owner, game)
    original = villain.history.beginning
    backup = deepcopy(original)
    source_rng = rng.getstate()
    native_rng = random.getstate()
    flag = switch_get_value(Switch.saved_clan)
    context = spirit_loss.frame(game)
    try:
        plan = rules.brook_vengeance_escape_plan(
            fugitive, owner, game, rng, group=value["home_group"]
        )
        if plan is None:
            value.setdefault("deferred_escape_choices", {})[key] = dict(
                moon=game.clan.age, reason="dependent_care_unavailable"
            )
            switch_set_value(Switch.saved_clan, False)
            return None

        plan["companion_ids"] = [
            key for key in plan["companion_ids"] if key != villain.ID
        ]
        participants(plan, owner, game, group=value["home_group"])
        plan.update(
            control_id=game.clan.your_cat.ID
            if game.clan.your_cat.ID in [plan["fugitive_id"], *plan["companion_ids"]]
            else None,
            revision=0,
        )
        value.setdefault("pending_escape_choices", {})[key] = plan
        mentorship.require(
            spirit_loss.frame(game) == context, "The escape planning context changed"
        )
        switch_set_value(Switch.saved_clan, False)
        return capture(villain, trial_key, key, owner, game)
    except BaseException:
        if isinstance(original, dict):
            original.clear()
            original.update(backup)
        villain.history.beginning = original
        rng.setstate(source_rng)
        random.setstate(native_rng)
        if spirit_loss.frame(game) == context:
            switch_set_value(Switch.saved_clan, flag)
        raise


def departure_error(request, owner, game):
    from wilder_worlds_core.refuge_move import night_error
    from .vengeance_aid_travel import fit

    for cat in request.cats:
        if not fit(cat, game):
            return f"{cat.name} is too unwell to travel. Your family can wait."
    return night_error(owner, game, request.cats, purpose="escape")


def commit(request, decision, owner, game, *, record=None):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from wilder_worlds_core import allegiance, refuge_move

    encounters.ensure(game)
    mentorship.require(
        isinstance(request, Request) and decision in ("leave", "remain"),
        "Choose the escape response again",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context,
        "The escape observer/context changed",
    )
    current = capture(request.villain, request.trial_key, request.key, owner, game)
    if current is None:
        return False
    mentorship.require(
        current.plan == request.plan
        and current.stamps == request.stamps
        and current.deputy is request.deputy
        and len(current.cats) == len(request.cats)
        and all(a is b for a, b in zip(current.cats, request.cats)),
        "The escape group changed; reopen its choice",
    )
    value = state(request.villain, request.trial_key, owner, game)
    if decision == "remain":
        mentorship.require(
            game.clan.your_cat in request.cats,
            "Only a participant can decline this family escape",
        )
        del value["pending_escape_choices"][request.key]
        switch_set_value(Switch.saved_clan, False)
        return True
    if reason := departure_error(current, owner, game):
        if game.clan.your_cat in request.cats:
            raise ValueError(reason)
        return False

    party = request.cats
    journey = dict(
        tick=allegiance.tick(game), origin=value["home_group"],
        participants=[cat.ID for cat in party],
        names={cat.ID: str(cat.name) for cat in party},
        location=dict(name="Outside Clan territory", group=None),
    )
    setattr(game, encounters.BUSY, True)
    try:
        with refuge_move.transaction(game, owner, party, rng=random):
            plan = dict(request.plan, player_approved=game.clan.your_cat in party,
                        departed_tick=journey["tick"], period="night")
            with refuge_move.defer_mentors(party):
                moved = rules.brook_vengeance_escape(
                    value, plan, owner, game, vclans.publisher(value, game, record)
                )
            mentorship.require(
                moved and all(cat.status.is_outsider for cat in party),
                "The whole family must leave together.",
            )
            refuge_move.record(
                party[0], party, {"id": request.trial_key + "|" + request.key},
                journey, "Left the occupied Clan under cover of night to live as loners.",
                {}, game,
            )
            del value["pending_escape_choices"][request.key]
            mentorship.require(
                spirit_loss.frame(game) == request.context,
                "The family escape context changed",
            )
            switch_set_value(Switch.saved_clan, False)
        return True
    finally:
        delattr(game, encounters.BUSY)
