from copy import deepcopy
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core import clan_relations, clan_wars
from wilder_worlds_core.hearing_jurisdiction import member, official
from . import clan_raids as raids, intrigue_state as state, stolen_kits
from . import encounters, mentorship, spirit_loss


def run_raid(book, request, owner, game, rng=random):

    from scripts.game_structure.game.switches import Switch, switch_set_value

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    context, clan = spirit_loss.frame(game), game.clan
    setattr(game, encounters.BUSY, True)
    try:
        result = raids.execute(book, request, owner, game, rng)
        if request == book.get("pending_raid"):
            book.pop("pending_raid", None)
        state.write(book, owner, game)
        mentorship.require(
            spirit_loss.frame(game) == context, "The Clan raid context changed"
        )
        switch_set_value(Switch.saved_clan, False)
        return result
    except BaseException:
        setattr(game, encounters.FAILED, clan)
        raise
    finally:
        delattr(game, encounters.BUSY)


def recoveries(owner, game, rng):
    for cat in list(owner.all_cats_list):
        info = stolen_kits.origin(cat)
        if info is None:
            continue
        from . import envoys
        if envoys.hidden(info) and game.clan.age < info.get('next_attempt', info['theft_moon'] + 3):
            continue
        offer = stolen_kits.offer(cat, owner, game)
        if offer is None:
            if info.get("pending_recovery"):
                with state.atomic(owner, game, rng):
                    info.pop("pending_recovery")
            continue
        if info.get("pending_recovery") or game.clan.age < info.get(
            "next_attempt", info["theft_moon"] + 3
        ):
            continue
        rescuers = raids.roster(owner, game, info["origin_group"])
        guards = raids.roster(owner, game, info["captor_group"])
        if len(rescuers) < 2 or not guards:
            continue
        with state.atomic(owner, game, rng):
            if rng.random() >= 0.12:
                continue
            rescuers = rng.sample(rescuers, k=2)
            if envoys.hidden(info):
                envoys.discover(cat, rescuers, owner, game)
            guards = rng.sample(guards, k=min(2, len(guards)))
            attack, defense = raids.strength(rescuers), raids.strength(guards)
            chance = max(
                0.15,
                min(0.85, 0.5 + (attack - defense) / max(1, attack + defense) * 0.5),
            )
            success = rng.random() < chance
            token = f"{cat.ID}|{info['theft_moon']}|{len(info['attempts'])}"
            info["next_attempt"] = game.clan.age + 6
            if success and cat is game.clan.your_cat and offer["can_refuse"]:
                info["pending_recovery"] = dict(
                    moon=game.clan.age,
                    token=token,
                    rescuer_ids=[c.ID for c in rescuers],
                    success_chance=chance,
                    offer=deepcopy(offer),
                )
                state.emit(
                    owner,
                    game,
                    [cat, *rescuers],
                    "stolen_cat_recovery_choice",
                    f"{info['origin_name']} reaches {cat.name}, offering a return home. "
                    f"{cat.name} must decide whether to return or remain in {info['captor_name']}.",
                    dict(
                        clan_group=info["origin_group"],
                        opponent_group=info["captor_group"],
                        public=True,
                    ),
                )
            else:
                stolen_kits.recover(
                    cat,
                    owner,
                    game,
                    rng,
                    attempt=token,
                    rescuers=rescuers,
                    successful=success,
                )


def counterraid(book, pair, captor, victim, attackers, guards, won, owner, game, rng):
    from scripts.game_structure.game.switches import Switch, switch_set_value

    encounters.ensure(game)
    context, clan = spirit_loss.frame(game), game.clan
    setattr(game, encounters.BUSY, True)
    try:
        text = f"{state.label(game, victim)} fights to reclaim hunting ground from {state.label(game, captor)}. "
        text += (
            "The attackers regain a stretch of their former territory."
            if won
            else "The defenders hold the disputed boundary."
        )
        details = dict(
            clan_group=victim,
            opponent_group=captor,
            territory_recovered=won,
            public=True,
        )
        details["relationship_changes"] = raids.fighting(attackers, guards, text)
        details["attacker_casualties"] = raids.casualties(
            attackers, guards, owner, game, rng, details, False
        )
        details["defender_casualties"] = raids.casualties(
            guards, attackers, owner, game, rng, details, False
        )
        if won:
            book["territory"][pair] -= 1 if book["territory"][pair] > 0 else -1
        clan_relations.change(game, captor, victim, -30)
        state.emit(
            owner, game, [*attackers, *guards], "territory_counterraid", text, details
        )
        state.write(book, owner, game)
        mentorship.require(
            spirit_loss.frame(game) == context, "The counterraid context changed"
        )
        switch_set_value(Switch.saved_clan, False)
    except BaseException:
        setattr(game, encounters.FAILED, clan)
        raise
    finally:
        delattr(game, encounters.BUSY)


def territory(book, owner, game, rng):
    registered = clan_relations.groups(game.clan)
    for pair, amount in list(book["territory"].items()):
        first, second = pair.split("|")
        if not amount or not {first, second} <= registered.keys():
            continue
        captor, victim = (first, second) if amount > 0 else (second, first)

        guards, attackers = (
            raids.roster(owner, game, captor),
            raids.roster(owner, game, victim),
        )
        if guards and attackers and rng.random() < 0.035:
            guards, attackers = (
                rng.sample(guards, min(3, len(guards))),
                rng.sample(attackers, min(3, len(attackers))),
            )
            a, b = raids.strength(attackers), raids.strength(guards)
            won = rng.random() < max(
                0.15, min(0.85, 0.5 + (a - b) / max(1, a + b) * 0.5)
            )
            counterraid(
                book, pair, captor, victim, attackers, guards, won, owner, game, rng
            )
    totals = dict.fromkeys(registered, 0)
    for pair, amount in book["territory"].items():
        first, second = pair.split("|")
        if {first, second} <= registered.keys():
            totals[first] += amount
            totals[second] -= amount
    for group, net in totals.items():
        if not net:
            continue
        living = sum(member(cat, group) for cat in owner.all_cats_list)
        amount = round(net * max(1, living) * 0.15, 2)
        with state.atomic(owner, game, rng):
            actual = raids.prey(game, group, amount)
            leader = official(owner, game.clan, group, "leader")
            if leader is not None and actual:
                text = f"{state.label(game, group)}'s changed hunting boundaries "
                text += f"{'provide' if actual > 0 else 'cost'} {abs(actual):g} portions of prey this moon."
                state.emit(
                    owner,
                    game,
                    [leader],
                    "territory_monthly_yield",
                    text,
                    dict(
                        clan_group=group,
                        net_territory=net,
                        prey_change=actual,
                        public=True,
                    ),
                )


def advance(owner, game, rng=random):
    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    book = state.read(owner, game)
    if book["processed_moon"] == game.clan.age:
        return False
    recoveries(owner, game, rng)
    territory(book, owner, game, rng)
    for group in clan_relations.groups(game.clan):
        leader = official(owner, game.clan, group, "leader")
        if (
            leader is None
            or not raids.evil(leader)
            or not raids.working(leader, group, game)
            or game.clan.age - book["last_raid"].get(group, -100) < 6
            or len(raids.allies(leader, group, owner, game)) < 2
            or book.get("pending_raid", {}).get("clan_group") == group
        ):
            continue
        targets = [
            other
            for other in clan_relations.groups(game.clan)
            if other != group
            and clan_relations.score(game.clan, group, other) <= 17
            and raids.roster(owner, game, other)
        ]
        if not targets or rng.random() >= 0.025:
            continue
        masses = [
            9
            if clan_wars.at_war_with(game.clan, group, other)
            else 5
            if clan_relations.score(game.clan, group, other) < 7
            else 1
            for other in targets
        ]
        target = rng.choices(targets, weights=masses, k=1)[0]
        from . import envoys
        kinds = ["kits"] if leader is not game.clan.your_cat and envoys.can_plot(
            leader, group, target, book, owner, game) else []
        if raids.prey(game, target) > 0:
            kinds.append("prey")
        if raids.plots(book, group, target) < 3:
            kinds.append("territory")
        if not kinds:
            continue
        kind = rng.choice(kinds)
        if kind == "kits":
            crew = rng.sample(envoys.accomplices(leader, group, owner, game), 2)
            request = envoys.plot(leader, group, target, crew, rng.choice(tuple(envoys.COVERS)),
                                  book, owner, game, rng)
        else:
            request = raids.plan(leader, group, target, kind, owner, game, rng)
        if leader is game.clan.your_cat:
            with state.atomic(owner, game, rng):
                book["pending_raid"] = request
                state.write(book, owner, game)
        else:
            run_raid(book, request, owner, game, rng)
    from .envoys import send_messages
    send_messages(book, owner, game, rng)
    with state.atomic(owner, game, rng, history_only=True):
        book["processed_moon"] = game.clan.age
        pending = book.get("pending_raid")
        if (
            pending
            and official(owner, game.clan, pending["clan_group"], "leader")
            is not game.clan.your_cat
        ):
            book.pop("pending_raid")
        state.write(book, owner, game)
    return True


def after_turn(game):
    if mentorship.OWNER not in game._wilder_worlds_runtime.selected:
        return
    mentorship.require(
        getattr(game, "_ww_weekly_turn_processing", False),
        "Clan intrigue requires the native weekly scheduler",
    )
    if (
        Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)).week
        == 0
    ):
        from scripts.cat.cats import Cat

        try:
            advance(Cat, game)
        except BaseException:
            setattr(game, encounters.FAILED, game.clan)
            raise
