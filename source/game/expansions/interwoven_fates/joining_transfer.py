from copy import deepcopy
import random
from . import cross_clan_records as records, joining_state
from .joining_native import _event, _relation, receiving_leader, _credit_exchange
from .transfer_transaction import moving
from wilder_worlds_core.departure_rules import permitted, require


def _available(first, second):
    return all(
        not cat.dead and not cat.faded and not cat.status.is_outsider
        for cat in (first, second)
    )


def _move(cat, destination, owner, game):
    if cat.dead or str(cat.status.group_ID) == destination:
        return
    require(cat, game.clan)
    from scripts.cat.enums import CatRank, CatSocial

    rank = str(getattr(cat.status.rank, "value", cat.status.rank))
    if rank == "leader":
        raise ValueError("A Clan leader cannot transfer through joining trials")
    if rank == "deputy":
        origin = str(cat.status.group_ID)
        for observer in owner.all_cats.values():
            if (
                observer is cat
                or observer.dead
                or str(observer.status.group_ID) not in (origin, destination)
            ):
                continue
            relation = _relation(observer, cat)
            relation.respect = max(-100, relation.respect - 35)
    if rank == "deputy":
        cat.rank_change(CatRank.WARRIOR)
        if str(cat.status.rank) != "warrior":
            raise ValueError(
                "The deputy office was not relinquished. The approval has been kept."
            )
    if rank == "medicine cat" and str(cat.status.group_ID) == "1":
        game.clan.remove_med_cat(cat)
    cat.leave_clan(CatSocial.LONER, new_group_ID=destination, cat_age=cat.age)
    if str(cat.status.group_ID) != destination or cat.status.is_outsider:
        raise ValueError(
            "The transfer did not reach the receiving Clan. The approval has been kept."
        )
    if rank != "deputy" and str(cat.status.rank) != rank:
        raise ValueError(
            "The move did not retain the cat’s existing role and training. The approval has been kept."
        )
    from wilder_worlds_core.clan_relations import groups

    cat.clan = str(groups(game.clan)[destination].name)
    cat.name.status = cat.status.rank
    cat.in_camp = True
    game.clan.add_cat(cat)
    if destination == "1":
        owner.outside_cats.pop(cat.ID, None)
        if (
            str(cat.status.rank) == "medicine cat"
            and cat.ID not in game.clan.med_cat_list
        ):
            game.clan.new_medicine_cat(cat)
    else:
        owner.outside_cats[cat.ID] = cat


def family_kits(pair, incoming, owner):
    ids = pair.get("kit_ids", [])
    if not isinstance(ids, list) or any(not isinstance(value, str) for value in ids):
        raise ValueError("Saved joining family needs review")
    return [
        owner.all_cats[identifier]
        for identifier in dict.fromkeys(ids)
        if identifier in owner.all_cats
        and not owner.all_cats[identifier].dead
        and not owner.all_cats[identifier].faded
        and owner.all_cats[identifier].moons < 6
        and str(owner.all_cats[identifier].status.group_ID)
        == str(incoming.status.group_ID)
    ]


def preview(game, first, second, pair, owner):
    from .joining_arrival import prepare

    if pair.get("stage") == "ended":
        return None
    trial = pair["trials"]
    incoming = owner.all_cats.get(trial["incoming_id"])
    if incoming not in (first, second):
        raise ValueError("The joining applicant changed.")
    partner = second if incoming is first else first
    leader = receiving_leader(game, trial["destination"], owner)
    return prepare(
        game, pair, incoming, partner, leader, owner, family_kits(pair, incoming, owner)
    )


def finish(
    game,
    first,
    second,
    *,
    decline,
    expected_clan,
    expected_tick,
    expected_revision,
    rng=random,
    expected_arrival=None,
):
    return _finish(
        game,
        first,
        second,
        decline=decline,
        expected_clan=expected_clan,
        expected_tick=expected_tick,
        expected_revision=expected_revision,
        rng=rng,
        npc=False,
        expected_arrival=expected_arrival,
    )


def finish_npc(
    game, first, second, *, expected_clan, expected_tick, expected_revision, rng=random
):

    from scripts.cat.cats import Cat
    from .native import available, tick
    from .joining_transaction import atomic
    from . import npc_consent

    if not available(game):
        raise ValueError("Interwoven Fates is not selected")
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
        or type(expected_revision) is not int
    ):
        raise ValueError("The active game changed before NPC consent")
    if first is second or any(
        Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second)
    ):
        raise ValueError("The NPC joining pair changed")
    if game.clan.your_cat is first or game.clan.your_cat is second:
        raise ValueError("The player pair requires an explicit final choice")
    pair = records.find(first, second)
    if pair is None or pair.get("revision", 0) != expected_revision:
        raise ValueError("The saved NPC pair changed")
    if pair["stage"] == "ended":
        return dict(status="bond_ended")
    if not _available(first, second):
        return dict(status="participants_unavailable")
    with atomic(game, [first, second], rng=rng):
        result = npc_consent.choice(pair, game.clan.age, rng)
        if result["status"] != "chosen":
            return dict(status=result["status"])
        if result["new"]:
            pair = records.store(
                result["pair"], first, second, expected_revision=expected_revision
            )
    return _finish(
        game,
        first,
        second,
        decline=result["decline"],
        expected_clan=expected_clan,
        expected_tick=expected_tick,
        expected_revision=pair.get("revision", 0),
        rng=rng,
        npc=True,
    )


def _finish(
    game,
    first,
    second,
    *,
    decline,
    expected_clan,
    expected_tick,
    expected_revision,
    rng,
    npc,
    expected_arrival=None,
):
    from scripts.cat.cats import Cat
    from .native import available, tick

    if not available(game):
        raise ValueError("Interwoven Fates is not selected")
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
        or type(expected_revision) is not int
        or type(decline) is not bool
    ):
        raise ValueError("The active game changed. Reopen the final joining choice.")
    if first is second or any(
        Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second)
    ):
        raise ValueError("The joining pair changed")
    player_pair = game.clan.your_cat is first or game.clan.your_cat is second
    if not npc and not player_pair:
        raise ValueError("This entry point requires the player's own pair")
    if npc and player_pair:
        raise ValueError("The player pair requires an explicit final choice")
    pair = records.find(first, second)
    if pair is None or pair.get("revision", 0) != expected_revision:
        raise ValueError("The saved pair changed. Reopen the final joining choice.")
    if pair["stage"] == "ended":
        return dict(status="bond_ended")
    trial = joining_state._trial(pair, game.clan.age)
    if trial.get("complete"):
        return dict(status="complete")
    if not trial.get("approved"):
        return dict(status="approval_required")
    if not _available(first, second):
        return dict(status="participants_unavailable")
    if npc:
        from .npc_consent import choice, KEY

        if KEY not in trial:
            raise ValueError("NPC consent must be recorded before transfer")
        saved_choice = choice(pair, game.clan.age, rng)
        if saved_choice.get("new") or saved_choice.get("decline") is not decline:
            raise ValueError("NPC consent must be recorded before transfer")
    if type(trial.get("passes")) is not int or trial["passes"] != sum(
        task["passed"] for task in trial["tasks"]
    ):
        raise ValueError("Saved joining approval needs review")
    incoming = Cat.all_cats.get(trial["incoming_id"])
    if incoming is not first and incoming is not second:
        raise ValueError("The joining applicant is not a member of the pair")
    if incoming.status.is_leader:
        return dict(status="applicant_unavailable")
    if not permitted(incoming, game.clan):
        return dict(status="applicant_unavailable")
    destination = trial["destination"]
    groups = {str(cat.status.group_ID) for cat in (first, second)}
    origin = str(incoming.status.group_ID)
    if destination not in groups or origin == destination or len(groups) != 2:
        raise ValueError("The joining destination no longer matches the pair")
    destination_group = game.used_group_IDs.get(destination)
    if destination_group is None or not destination_group.is_any_clan_group():
        raise ValueError("The receiving Clan is unavailable")
    if destination == "1":
        label = str(getattr(game.clan, "displayname", None) or game.clan.name)
    else:
        matches = [
            str(clan.name)
            for clan in game.clan.all_other_clans
            if str(clan.group_ID) == destination
        ]
        if len(matches) != 1:
            raise ValueError("The receiving Clan records need review")
        label = matches[0]
    if not label.endswith("Clan"):
        label += "Clan"
    kits = family_kits(pair, incoming, Cat)
    leader = receiving_leader(game, destination, Cat)
    from . import joining_arrival

    plan = None
    partner = second if incoming is first else first
    if not decline:
        plan = joining_arrival.prepare(game, pair, incoming, partner, leader, Cat, kits)
        if plan is None:
            return dict(status="arrival_unavailable")
        if expected_arrival is not None and expected_arrival != plan:
            return dict(status="arrival_plan_changed")
    player_moved = not decline and incoming is game.clan.your_cat
    with (
        joining_arrival.receipt_savepoint(
            game,
            [first, second, leader, *kits]
            if leader is not None
            else [first, second, *kits],
        ),
        moving(game, Cat, rng=rng),
    ):
        updated = deepcopy(pair)
        trial = updated["trials"]
        trial["complete"] = True
        trial["declined_by_cat"] = decline
        if decline:
            updated["stay_separate"] = True
            text = f'“I want to be with you,” {incoming.name} tells {partner.name}. “But I can’t leave my Clan.”'
            _event(
                game,
                [first, second, leader],
                "cross_clan_transfer_declined_by_cat",
                text,
                dict(trials=deepcopy(trial["tasks"]), destination=destination),
            )
        else:
            from wilder_worlds_core.refuge_move import defer_mentors

            with defer_mentors([incoming, *kits]):
                _move(incoming, destination, Cat, game)
                for kit in kits:
                    _move(kit, destination, Cat, game)
            trial["arrival"] = deepcopy(plan)
            trial["admitting_leader_id"] = leader.ID
            updated["stage"] = "united"
            updated["transfer_moon"] = game.clan.age
            already_mates = second.ID in first.mate and first.ID in second.mate
            if not already_mates and not any(
                str(getattr(cat.status.rank, "value", cat.status.rank))
                in ("medicine cat", "medicine cat apprentice")
                for cat in (first, second)
            ):
                first.set_mate(second)
            greeting = "I’m glad you came." if leader is partner else "Welcome home."
            when = {"dawn": "At dawn", "daytime": "During the day", "dusk": "At dusk", "night": "At night"}[plan["period"]]
            if leader.ID != trial["leader_id"]:
                greeting = "I’ll honor my predecessor’s word. Welcome home."
            text = (
                f"{when}, {incoming.name} reaches {plan['location']['name']}. "
                f'{leader.name} steps forward. “{greeting}” '
                f"{incoming.name} joins {partner.name} in {label}."
            )
            if kits:
                text += (" One kit comes along." if len(kits) == 1 else f" {len(kits)} kits come along.")
            exchange = _credit_exchange(
                incoming,
                leader,
                text,
                {"trust": 2, "respect": 1},
                {"trust": 2, "respect": 1},
            )
            changes = {
                incoming.ID: dict(relationships={leader.ID: exchange[incoming.ID]}),
                leader.ID: dict(relationships={incoming.ID: exchange[leader.ID]}),
            }
            joining_arrival.record(game, plan, Cat, text, changes)
            _event(
                game,
                [Cat.all_cats[i] for i in plan["participants"]],
                "cross_clan_transfer_completed",
                text,
                dict(
                    from_group=origin,
                    destination=destination,
                    mate_id=partner.ID,
                    arrival=deepcopy(plan),
                    kit_ids=[cat.ID for cat in kits],
                    trials=deepcopy(trial["tasks"]),
                    relationship_changes=changes,
                ),
                clan_group=destination,
            )
        saved = records.store(
            updated, first, second, expected_revision=expected_revision
        )
        if not decline and (pile := game.clan.freshkill_pile) is not None:
            pile.update_total_amount()
            pile.amount_food_needed()
    if player_moved:
        game.last_list_forProfile = None
    return dict(
        status="declined" if decline else "joined",
        pair=saved,
        moved_kit_ids=[] if decline else [cat.ID for cat in kits],
        new_home=label if player_moved else None,
        message=text,
    )
