from copy import deepcopy
from dataclasses import dataclass
import json
import random

from . import encounters, intrigue_state as state, mentorship, spirit_loss, stolen_kits


def token(game):
    clan = getattr(game, "clan", None)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if clan is None or runtime is None or mentorship.OWNER not in runtime.selected:
        return None
    player = clan.your_cat
    info = stolen_kits.origin(player)
    plan = (
        info.get("pending_recovery")
        if info and not player.dead and not info["recovered"]
        else None
    )
    if plan is not None:
        return (
            id(clan),
            id(player),
            "stolen_recovery",
            json.dumps(plan, sort_keys=True),
        )
    if str(player.status.rank) != "leader":
        return None
    book = state.read(game.cat_class, game)
    plan = book.get("pending_raid")
    if plan is not None and plan.get("leader_id") == player.ID and not player.dead:
        return (id(clan), id(player), "clan_raid", json.dumps(plan, sort_keys=True))
    return None


def is_choice(value):
    return (
        value is not None
        and len(value) > 2
        and value[2] in ("stolen_recovery", "clan_raid")
    )


@dataclass(frozen=True)
class Request:
    context: tuple
    value: tuple
    plan: dict
    eligible: bool
    stamp: object


def capture(game, value):
    from scripts.cat.cats import Cat
    from wilder_worlds_core.hearing_jurisdiction import member, official
    from . import clan_raids as raids

    encounters.ensure(game)
    mentorship.require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    mentorship.require(
        is_choice(value) and token(game) == value, "The Clan decision changed"
    )
    plan = json.loads(value[3])
    cat = game.clan.your_cat
    if value[2] == "stolen_recovery":
        view = stolen_kits.offer(cat, Cat, game)
        eligible = view is not None
        stamp = encounters.actor_stamp(cat, game), view
    else:
        members = tuple(
            Cat.all_cats.get(key)
            for key in plan["patrol_ids"] + plan["defender_ids"] + plan["kit_ids"]
        )
        eligible = (
            official(Cat, game.clan, plan["clan_group"], "leader") is cat
            and all(
                raids.working(Cat.all_cats.get(key), plan["clan_group"], game)
                for key in plan["patrol_ids"]
            )
            and all(
                raids.working(Cat.all_cats.get(key), plan["opponent_group"], game)
                for key in plan["defender_ids"]
            )
            and all(
                Cat.all_cats.get(key) in raids.kits(Cat, plan["opponent_group"])
                for key in plan["kit_ids"]
            )
        )
        stamp = tuple(encounters.actor_stamp(member, game) for member in members)
    return Request(spirit_loss.frame(game), value, plan, bool(eligible), stamp)


def message(request, game):
    from scripts.cat.cats import Cat

    if not request.eligible:
        return "The cats involved are no longer available. Close this window to review the situation, or call off the raid."
    if request.value[2] == "stolen_recovery":
        info = stolen_kits.origin(game.clan.your_cat)
        return (
            f"Cats from {info['origin_name']} have reached you. They want to bring you home after you were stolen as a kit "
            f"and raised in {info['captor_name']}. You can return to {info['origin_name']} or choose to remain in "
            f"{info['captor_name']}. Each recovered cat makes their own choice. Closing this window leaves your choice open."
        )
    plan = request.plan
    names = ", ".join(str(Cat.all_cats[key].name) for key in plan["patrol_ids"])
    aim = dict(
        kits="abduct kits and raise them in your Clan",
        prey="steal prey",
        territory="seize hunting ground",
    )[plan["kind"]]
    text = f"Your proposed patrol is {names}. The plan is to attack {state.label(game, plan['opponent_group'])} to {aim}. "
    return text + (
        "The other Clan will become hostile. Fighting can injure or kill cats on either side. "
        "Clanmates who oppose the raid will lose trust in you and the raiders. "
        "No raid has begun. You can lead it, call it off, or close this window to decide later."
    )


def commit(request, choice, game):
    from scripts.cat.cats import Cat
    from . import clan_intrigue

    mentorship.require(
        isinstance(request, Request) and choice in ("stay", "return", "raid", "cancel"),
        "Choose a Clan response again",
    )
    mentorship.require(
        spirit_loss.frame(game) == request.context, "The Clan decision context changed"
    )
    current = capture(game, request.value)
    mentorship.require(
        current.stamp == request.stamp and current.plan == request.plan,
        "The Clan decision changed; open it again",
    )
    if request.value[2] == "stolen_recovery":
        mentorship.require(
            choice in ("stay", "return") and request.eligible,
            "This recovery choice is no longer available",
        )
        with state.atomic(Cat, game, random):
            rescuers = [Cat.all_cats.get(key) for key in request.plan["rescuer_ids"]]
            return stolen_kits.recover(
                game.clan.your_cat,
                Cat,
                game,
                random,
                attempt=request.plan["token"],
                rescuers=rescuers,
                decision=choice,
            )
    mentorship.require(
        choice in ("raid", "cancel"), "Choose whether to lead or cancel this raid"
    )
    book = state.read(Cat, game)
    mentorship.require(
        book.get("pending_raid") == request.plan, "The proposed raid changed"
    )
    if choice == "cancel":
        with state.atomic(Cat, game, random):
            book.pop("pending_raid")
            book["last_raid"][request.plan["clan_group"]] = game.clan.age
            state.write(book, Cat, game)
        return "cancelled"
    mentorship.require(request.eligible, "The raiding party is no longer available")
    return clan_intrigue.run_raid(book, request.plan, Cat, game)
