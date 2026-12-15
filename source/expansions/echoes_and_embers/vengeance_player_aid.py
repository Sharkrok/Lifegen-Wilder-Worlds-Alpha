from . import vengeance_clans as vclans
from copy import deepcopy
from dataclasses import dataclass
import json, random
from . import mentorship, spirit_loss, encounters, vengeance_origin, vengeance_assault


def propose(
    state,
    player,
    kind,
    destination,
    game,
    *,
    petitioner,
    request=None,
    loyal=(),
    occupiers=(),
):
    mentorship.require(
        player is game.clan.your_cat and not state.get("pending_player_aid"),
        "The aid opportunity changed",
    )
    plan = dict(
        kind=kind,
        player_id=player.ID,
        villain_id=state["villain_id"],
        trial_key=state["trial_key"],
        moon=game.clan.age,
        destination_group=vclans.group(destination, game),
        destination_name=str(destination.name),
        petitioner_id=petitioner.ID,
        request_moon=request["moon"] if request else None,
        loyal=[c.ID for c in loyal],
        occupiers=[c.ID for c in occupiers],
    )
    plan["id"] = (
        state["trial_key"]
        + ":player-aid:"
        + kind
        + ":"
        + str(game.clan.age)
        + ":"
        + plan["destination_group"]
        + ":"
        + petitioner.ID
    )
    if kind == "march":
        plan.update(
            force_id=request["force"]["id"],
            force_roster=list(request["force"]["roster"]),
        )
    state["pending_player_aid"] = plan


def token(game):
    from scripts.cat.cats import Cat

    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    player = clan.your_cat
    for villain in sorted(Cat.all_cats_list, key=lambda c: c.ID):
        registry = vengeance_origin.registry(villain, clan.age)
        if registry is None:
            continue
        for key, state in sorted(registry["campaigns"].items()):
            plan = state.get("pending_player_aid")
            if (
                state["stage"] == "occupation"
                and isinstance(plan, dict)
                and plan.get("player_id") == player.ID
            ):
                return (
                    id(clan),
                    id(player),
                    "player_aid",
                    key,
                    json.dumps(plan, sort_keys=True),
                    villain.ID,
                )
    return None


def is_opportunity(value):
    return value is not None and len(value) > 2 and value[2] == "player_aid"


def parties(state, owner, destination, game, request=None):
    allies = {state["villain_id"], *state["recruit_ids"]}
    group = vclans.group(destination, game)
    from wilder_worlds_core.services import optional_callback

    away = optional_callback(game, "native.camp.away_on_journey")
    available = lambda c: (
        not c.dead
        and not c.faded
        and not spirit_loss.lost(c)
        and c.in_camp
        and not c.not_working()
        and not (away and away(c))
    )
    from . import vengeance_relief_travel as force

    locals = [
        c
        for c in owner.all_cats_list
        if available(c)
        and force.fighter(c)
        and vclans.local(c, state)
        and c.ID not in allies
    ]
    helpers = (
        force.fighters(state, request, owner, game)
        if request is not None
        else [
            c
            for c in owner.all_cats_list
            if available(c) and force.fighter(c) and str(c.status.group_ID) == group
        ]
    )
    loyal = locals + helpers
    occupiers = [
        c
        for c in owner.all_cats_list
        if available(c) and c.ID in allies and vclans.local(c, state)
    ]
    return loyal, occupiers


def request_for(state, plan):
    rows = [
        r
        for r in state.get("aid_requests", [])
        if r["petitioner_id"] == plan["petitioner_id"]
        and r["destination_group"] == plan["destination_group"]
        and r["moon"] == plan["request_moon"]
    ]
    mentorship.require(len(rows) <= 1, "The aid request identity is duplicated")
    return rows[0] if rows else None


@dataclass(frozen=True)
class Request:
    context: tuple
    player: object
    villain: object
    trial_key: str
    plan: dict
    state: dict
    population: tuple
    stamps: tuple
    offices: tuple
    diplomacy: tuple
    eligible: bool


def capture(game, value):
    from scripts.cat.cats import Cat

    encounters.ensure(game)
    mentorship.require(
        is_opportunity(value) and token(game) == value, "The aid opportunity changed"
    )
    cats = mentorship.population(Cat)
    player = game.clan.your_cat
    villain = Cat.all_cats[value[5]]
    state = vengeance_assault.owned(villain, value[3], Cat, game)
    plan = state["pending_player_aid"]
    mentorship.require(
        plan.get("kind") in ("petition", "response", "march", "battle")
        and plan.get("villain_id") == villain.ID
        and plan.get("trial_key") == value[3]
        and type(plan.get("moon")) is int
        and state["started_moon"] <= plan["moon"] <= game.clan.age
        and isinstance(plan.get("destination_group"), str)
        and isinstance(plan.get("destination_name"), str)
        and isinstance(plan.get("petitioner_id"), str)
        and plan.get("id")
        == value[3]
        + ":player-aid:"
        + plan["kind"]
        + ":"
        + str(plan["moon"])
        + ":"
        + plan["destination_group"]
        + ":"
        + plan["petitioner_id"],
        "The saved aid opportunity needs review",
    )
    destinations = [
        c
        for c in vclans.destinations(state, game)
        if vclans.group(c, game) == plan["destination_group"]
    ]
    destination = destinations[0] if len(destinations) == 1 else None
    petitioner = Cat.all_cats.get(plan["petitioner_id"])
    eligible = bool(
        destination
        and str(destination.name) == plan["destination_name"]
        and vclans.officer(state, Cat, game) is villain
        and not villain.dead
        and not player.dead
        and not player.faded
        and not spirit_loss.lost(player)
    )
    if plan["kind"] == "petition":
        from .vengeance_aid_travel import can_depart

        eligible = (
            eligible
            and petitioner is player
            and can_depart(player, state, Cat, game)
            and player.moons >= 6
            and player.ID not in {state["villain_id"], *state["recruit_ids"]}
            and str(player.personality.trait).lower()
            in ("compassionate", "righteous", "loyal")
        )
        eligible = bool(
            eligible
            and not any(
                r["petitioner_id"] == player.ID for r in state.get("aid_requests", [])
            )
        )
    else:
        mentorship.require(
            type(plan.get("request_moon")) is int
            and state["started_moon"] <= plan["request_moon"] <= game.clan.age,
            "The aid request date needs review",
        )
        row = request_for(state, plan)
        officials = [
            c
            for c in cats
            if not c.dead
            and str(c.status.group_ID) == plan["destination_group"]
            and str(c.status.rank) == "leader"
        ]
        eligible = (
            eligible
            and petitioner is not None
            and not petitioner.dead
            and not petitioner.faded
            and not spirit_loss.lost(petitioner)
            and row is not None
            and row["stage"] == "pending"
        )
        from . import vengeance_aid_travel as travel
        from . import vengeance_relief_travel as force

        if plan["kind"] == "response":
            eligible = bool(
                eligible
                and officials == [player]
                and "accepted" not in row
                and travel.audience(state, row, Cat, game)
                and player.in_camp
                and not player.not_working()
            )
        elif plan["kind"] == "march":
            eligible = bool(
                eligible
                and row.get("accepted") is True
                and force.offer(state, row, player, Cat, game)
                and plan.get("force_id") == row["force"]["id"]
                and plan.get("force_roster") == row["force"]["roster"]
            )
        elif eligible:
            loyal, occupiers = parties(state, Cat, destination, game, request=row)
            mentorship.require(
                all(
                    isinstance(plan.get(k), list)
                    and all(isinstance(i, str) for i in plan[k])
                    and len(plan[k]) == len(set(plan[k]))
                    for k in ("loyal", "occupiers")
                ),
                "The saved relief force needs review",
            )
            eligible = bool(
                row.get("accepted") is True
                and travel.home(state, row, game)
                and force.ready(state, row, game)
                and player in loyal
                and {c.ID for c in loyal} == set(plan["loyal"])
                and {c.ID for c in occupiers} == set(plan["occupiers"])
                and loyal
                and occupiers
                and all(
                    not c.faded and not spirit_loss.lost(c)
                    for c in [*loyal, *occupiers]
                )
            )
    return Request(
        spirit_loss.frame(game),
        player,
        villain,
        value[3],
        deepcopy(plan),
        deepcopy(state),
        cats,
        tuple(encounters.actor_stamp(c, game) for c in cats),
        vclans.stamp(state, Cat, game),
        vclans.diplomacy(state, game),
        bool(eligible),
    )


def message(request, game):
    from scripts.cat.cats import Cat

    if not request.eligible:
        return "The circumstances of this aid decision have changed. Close this window and review the situation."
    plan = request.plan
    name = plan["destination_name"]
    name = name if name.endswith("Clan") else name + "Clan"
    if plan["kind"] == "petition":
        return (
            f"You could ask {name} for help overthrowing {request.villain.name}. Their leader may refuse, or send fighters whose battle could wound or kill cats on either side. "
            "No plea has been made. Asking means leaving camp to travel there, waiting for their leader, and making a separate return journey. Each leg takes at least one weekly skip; illness can delay you. You cannot patrol or take part in camp activities while away. Asking will not enlist you in the battle; you will choose that separately. Ask for help, leave this plea unasked, or close the window to decide later."
        )
    if plan["kind"] == "response":
        return (
            f"{Cat.fetch_cat(plan['petitioner_id']).name} asks you to send help against {request.villain.name}. "
            "You can commit your Clan to a relief force, or refuse. Refusing will worsen relations with the occupied Clan. Sending help will not automatically enlist you personally. Close the window to decide later."
        )
    if plan["kind"] == "march":
        row = request_for(request.state, plan)
        names = (
            ", ".join(str(Cat.all_cats[i].name) for i in row["force"]["roster"])
            or "no other ready fighters yet"
        )
        return (
            f"Your Clan is preparing a relief party: {names}. You can travel with them or remain in camp. "
            "Each journey takes at least one weekly skip. While away, you cannot patrol or take part in camp activities. "
            "You will choose whether to fight after the party arrives; fighting risks injury or death. Wounded survivors may need help returning home. Close the window to decide later."
        )
    return (
        f"{name} has agreed to send fighters against {request.villain.name}. You can join the relief force or sit this battle out. "
        "Joining risks injury or death and may lead to a leadership appointment after victory. Sitting out keeps you out of this battle and its new leadership selection; the other fighters may still proceed. No relief battle has begun. Close the window to decide later."
    )


def commit(request, choice, game, *, rng=random, record=None):
    from scripts.cat.cats import Cat
    from . import vengeance_aid as aid, vengeance_occupation as occupation

    mentorship.require(isinstance(request, Request), "Reopen the aid decision")
    kind = request.plan["kind"]
    allowed = {
        "petition": ("ask", "wait"),
        "response": ("send", "refuse"),
        "battle": ("join", "decline"),
        "march": ("join", "decline"),
    }
    mentorship.require(choice in allowed[kind], "Choose your aid response")
    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context
        and game.clan.your_cat is request.player,
        "The aid observer changed",
    )
    state = vengeance_assault.owned(request.villain, request.trial_key, Cat, game)
    if request.plan["id"] in state.get("player_aid_decisions", {}):
        return False
    value = token(game)
    mentorship.require(value is not None, "This aid decision is no longer pending")
    current = capture(game, value)
    mentorship.require(
        current.plan == request.plan
        and current.state == request.state
        and current.stamps == request.stamps
        and current.offices == request.offices
        and current.diplomacy == request.diplomacy
        and len(current.population) == len(request.population)
        and all(a is b for a, b in zip(current.population, request.population)),
        "The aid opportunity changed; reopen it",
    )
    mentorship.require(
        choice == "wait" or current.eligible, "This aid decision is no longer available"
    )

    def operation(state, owner, game, rng, callback):
        plan = request.plan
        del state["pending_player_aid"]
        if kind == "petition":
            if choice == "ask":
                from .vengeance_aid_travel import depart

                destination = next(
                    c
                    for c in vclans.destinations(state, game)
                    if vclans.group(c, game) == plan["destination_group"]
                )
                depart(state, request.player, destination, owner, game, callback)
            state["last_moon"] = game.clan.age
        elif kind == "response":
            row = request_for(state, plan)
            row["accepted"] = choice == "send"
            aid.rules.brook_vengeance_aid(
                state, owner, game, rng, callback, selected=row
            )
        elif kind == "march":
            from . import vengeance_relief_travel as force

            row = request_for(state, plan)
            force.choose(state, row, request.player, choice, owner, game)
            aid.rules.brook_vengeance_aid(
                state, owner, game, rng, callback, selected=row
            )
        else:
            row = request_for(state, plan)
            destination = next(
                c
                for c in vclans.destinations(state, game)
                if vclans.group(c, game) == plan["destination_group"]
            )
            official = owner.fetch_cat(row["reply_by"])
            loyal, occupiers = parties(state, owner, destination, game, request=row)
            if choice == "decline":
                if "battle" in row:
                    aid.validate_battle(
                        state, row, loyal, occupiers, official, owner, game
                    )
                    row.setdefault("superseded_battles", []).append(
                        dict(
                            battle=deepcopy(row["battle"]),
                            reason="player_sits_out",
                            player_id=request.player.ID,
                            moon=game.clan.age,
                        )
                    )
                    del row["battle"]
                loyal = [c for c in loyal if c is not request.player]
            from . import vengeance_relief_travel as force

            if (
                not loyal
                or not occupiers
                or force.commander(state, row, owner, game, allowed=loyal) is None
            ):
                row["stage"] = "cancelled"
                force.returning(state, row, game, reason="no_assisting_fighters")
            else:
                aid.rules.resolve_battle(
                    state,
                    row,
                    loyal,
                    occupiers,
                    owner.fetch_cat(plan["petitioner_id"]),
                    destination,
                    official,
                    request.villain,
                    owner,
                    game,
                    rng,
                    callback,
                )
            state = vengeance_assault.owned(
                request.villain, request.trial_key, owner, game
            )
        details = dict(
            id=plan["id"],
            player_id=request.player.ID,
            kind=kind,
            choice=choice,
            moon=game.clan.age,
            private_to_conspirators=True,
        )
        callback(
            [request.player],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_player_aid_choice",
            str(request.player.name)
            + " chooses their response to the proposed "
            + kind
            + ".",
            details,
        )
        state.setdefault("player_aid_decisions", {})[plan["id"]] = deepcopy(details)
        return True

    controller = occupation if kind == "petition" else aid
    return controller.run(
        request.villain, request.trial_key, Cat, game, rng, operation, record=record
    )
