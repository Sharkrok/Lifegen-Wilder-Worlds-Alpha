from collections import defaultdict
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from wilder_worlds_core.residence_resources import clan_store_key
from .journey_stock import empty, move, return_all, review
from .residence_resources import journey_key, resource_scope, key

TRAVEL = frozenset(("outward", "trial", "returning"))


def install(owner, game):
    if (
        not {"beyond-the-borders", "beneath-silverpelt"}
        <= game._wilder_worlds_runtime.selected
    ):
        raise ValueError("Journey resources require both selected owners")
    names = (
        "_ww_journey_resource_context",
        "_ww_journey_resource_member",
        "_ww_journey_feeding_rows",
        "_ww_journey_store_bound",
        "_ww_journey_resource_transition",
        "_ww_journey_auto_hunt",
        "_ww_journey_membership_scope",
    )
    if any(hasattr(game, name) for name in names):
        raise ValueError("Journey resource routing already installed")
    from expansions.beneath_silverpelt.availability import (
        food_presence,
        journey_group,
        remains_with_party,
        read_presence,
    )

    food_membership = ContextVar("ww_journey_food_membership", default=None)
    food_state = ContextVar("ww_journey_food_state", default=None)

    def state():
        clan = getattr(game, "clan", None)
        return read_presence(owner, game) if clan is not None else None

    def members(arc):
        result = []
        for identifier in arc["party"]:
            cat = owner.all_cats.get(identifier)
            if cat is None or cat.ID != identifier:
                raise ValueError("Journey resource party identity needs review")
            if remains_with_party(cat, game.clan, arc):
                result.append(cat)
        return result

    def context(arc):
        return dict(
            category="journey",
            members=members(arc),
            residence=dict(
                kind="journey", group=None, clan=str(game.clan.name), arc=arc["id"]
            ),
        )

    def active(current=None):
        if current is None:
            current = food_state.get()
            if current is None:
                current = state()
        arc = current["active"] if current else None
        if arc is None or arc["stage"] not in TRAVEL:
            return None
        receipt = arc.get("ww_resources")
        if receipt is None or receipt["disposition"] != "away":
            raise ValueError("Journey supplies need a departure receipt")
        if not set(arc["party"]) <= set(receipt["party"]):
            raise ValueError("Journey supplies cannot admit an unprovisioned companion")
        check_stores(receipt["key"])
        return arc

    def check_stores(identifier):
        supply = game.clan.herb_supply
        pile = game.clan.freshkill_pile
        if (
            identifier not in supply._storage_groups
            or identifier not in supply._collected_groups
            or pile is not None
            and identifier not in pile.pile
        ):
            raise ValueError(
                "The journey supply store is missing; preserve the save for review"
            )
        prey = pile.pile[identifier] if pile is not None else empty()[0]
        review(prey, herbs(identifier))

    def herbs(identifier):
        supply = game.clan.herb_supply
        return dict(
            storage=dict(supply._storage_groups.get(identifier, {})),
            collected=dict(supply._collected_groups.get(identifier, {})),
        )

    def write_herbs(identifier, value):
        supply = game.clan.herb_supply
        storage = supply._storage_groups.setdefault(identifier, defaultdict(list))
        collected = supply._collected_groups.setdefault(identifier, defaultdict(int))
        storage.clear()
        storage.update(deepcopy(value["storage"]))
        collected.clear()
        collected.update(value["collected"])

    def route(cat):
        if (
            cat is None
            or cat.dead
            or getattr(cat, "faded", False)
            or owner.all_cats.get(cat.ID) is not cat
        ):
            return None
        arc = active()
        return (
            context(arc)
            if arc is not None
            and str(cat.ID) in arc["party"]
            and remains_with_party(cat, game.clan, arc)
            else None
        )

    def membership(current=None):
        arc = active(current)
        identifier = (
            journey_key(str(game.clan.name), arc["id"]) if arc is not None else None
        )
        return identifier, tuple(
            cat.status for cat in members(arc)
        ) if arc is not None else ()

    @contextmanager
    def membership_scope():

        if food_membership.get() is not None:
            yield
            return
        with food_presence(owner, game) as current:
            state_token = food_state.set(current)
            try:
                token = food_membership.set(membership(current))
                try:
                    yield
                finally:
                    food_membership.reset(token)
            finally:
                food_state.reset(state_token)

    def member(status, identifier):
        selected = food_membership.get()
        journey, travelers = membership() if selected is None else selected
        traveling = any(current is status for current in travelers)
        if identifier.startswith("ww_journey_"):
            return journey is not None and identifier == journey and traveling
        if traveling:
            return False
        return None

    def feeding(rows):
        arc = active()
        if arc is None:
            return rows
        travelers = members(arc)
        ids = {cat.ID for cat in travelers}
        result = []
        for origin, residents in rows:
            kept = [cat for cat in residents if cat.ID not in ids]
            if kept:
                result.append((origin, kept))
        if travelers:
            result.append((context(arc), travelers))
        return result

    def bound(patient):
        origin = route(patient)
        return origin is not None and key(game) == journey_key(
            str(game.clan.name), origin["residence"]["arc"]
        )

    def transition(before, after, clock):
        old = before["active"]
        new = after["active"]
        if old is None:
            return
        same = new is not None and new["id"] == old["id"]
        arrived = same and old["stage"] in TRAVEL and new["stage"] not in TRAVEL
        closed = not same and old["stage"] in TRAVEL
        departed = same and old["stage"] == "preparing" and new["stage"] == "outward"
        if not (departed or arrived or closed):
            return
        supply = game.clan.herb_supply
        pile = game.clan.freshkill_pile
        home = clan_store_key(journey_group(game.clan, old))
        identifier = journey_key(str(game.clan.name), old["id"])
        if departed:
            if (
                old.get("ww_resources") is not None
                or identifier in supply._storage_groups
                or pile is not None
                and identifier in pile.pile
            ):
                raise ValueError("Journey departure already has stock or a receipt")
            party = members(new)
            if len(party) < 2:
                raise ValueError("Journey departure requires its admitted companions")
            source_prey = (
                pile.pile.get(home, empty()[0]) if pile is not None else empty()[0]
            )

            if pile is not None:
                pile.pile[identifier] = empty()[0]
                with resource_scope(game, context(new)):
                    need = pile.amount_food_needed()
            else:
                need = 0
            request = {name: len(party) for name in supply.base_herb_list}
            plan = move(source_prey, herbs(home), *empty(), prey=need, herbs=request)
            if pile is not None:
                pile.pile.setdefault(home, {}).clear()
                pile.pile[home].update(plan.source_prey)
                pile.pile[identifier].update(plan.destination_prey)
            write_herbs(home, plan.source_herbs)
            write_herbs(identifier, plan.destination_herbs)
            zero_prey, zero_herbs = empty()
            new["ww_resources"] = dict(
                version=1,
                key=identifier,
                party=[cat.ID for cat in party],
                departure_tick=clock.tick,
                disposition="away",
                settled_tick=None,
                packed_prey=plan.moved_prey,
                packed_herbs=plan.moved_herbs,
                returned_prey=zero_prey,
                returned_herbs=zero_herbs,
            )
        else:
            receipt = deepcopy(old.get("ww_resources"))
            if receipt is None or receipt["disposition"] != "away":
                raise ValueError("Journey settlement needs its departure receipt")
            check_stores(identifier)
            survivors = members(old)
            if survivors:
                plan = return_all(
                    pile.pile[identifier] if pile is not None else empty()[0],
                    herbs(identifier),
                    pile.pile.get(home, empty()[0]) if pile is not None else empty()[0],
                    herbs(home),
                )
                if pile is not None:
                    for target, values in (
                        (identifier, plan.source_prey),
                        (home, plan.destination_prey),
                    ):
                        pile.pile.setdefault(target, {}).clear()
                        pile.pile[target].update(values)
                write_herbs(identifier, plan.source_herbs)
                write_herbs(home, plan.destination_herbs)
                receipt.update(
                    disposition="returned",
                    returned_prey=plan.moved_prey,
                    returned_herbs=plan.moved_herbs,
                )
            else:
                receipt["disposition"] = "lost"
            receipt["settled_tick"] = clock.tick
            destination = (
                new
                if same
                else next(row for row in after["completed"] if row["id"] == old["id"])
            )
            destination["ww_resources"] = receipt

        def refresh():
            if pile is not None:
                pile.update_total_amount()
                pile.amount_food_needed()

        return refresh

    def hunt(prey_config, randint, ranks):
        arc = active()
        pile = game.clan.freshkill_pile
        if (
            arc is None
            or pile is None
            or game.clan.game_mode not in ("expanded", "cruel season")
        ):
            return
        travelers = members(arc)
        amount = 0
        with game._ww_medical_presence_scope(travelers):
            for cat in travelers:
                if (
                    cat.status.rank
                    not in (ranks.WARRIOR, ranks.APPRENTICE, ranks.LEADER, ranks.DEPUTY)
                    or cat.not_working()
                ):
                    continue
                limits = prey_config[
                    "auto_apprentice_prey"
                    if cat.status.rank == ranks.APPRENTICE
                    else "auto_warrior_prey"
                ]
                amount += randint(*limits)
        if amount:
            with resource_scope(game, context(arc)):
                pile.add_freshkill(amount, apply_outsider_yield=False)

    for name, value in zip(
        names, (route, member, feeding, bound, transition, hunt, membership_scope)
    ):
        setattr(game, name, value)
