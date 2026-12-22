from copy import deepcopy
import random
from . import cross_clan_records as records, cross_clan_disclosure as disclosure
from . import courtship, joining_trials, joining_state
from .joining_native import receiving_leader, _relation, _event, _credit_exchange
from .transfer_transaction import moving


def destinations(pair, first, second, moon):

    if type(moon) is not int or moon < 0:
        raise ValueError("Invalid joining-request moon")
    if pair["stage"] != "secret_mates" or first.dead or second.dead:
        return []
    trial = pair.get("trials")
    if trial is not None:
        trial = joining_state._trial(pair, moon)
        if not trial["complete"]:
            return []
    groups = [str(cat.status.group_ID) for cat in (first, second)]
    if len(set(groups)) != 2:
        return []
    cooldowns = pair.get("transfer_cooldowns", {})
    if not isinstance(cooldowns, dict) or any(
        not isinstance(key, str) or type(value) is not int or value < 0
        for key, value in cooldowns.items()
    ):
        raise ValueError("Saved joining-request cooldowns need review")
    choices = []
    for group in groups:
        incoming = first if str(first.status.group_ID) != group else second
        if not incoming.status.is_leader and moon >= cooldowns.get(
            incoming.ID + "|" + group, 0
        ):
            choices.append(group)
    return choices


def _context(
    game,
    first,
    second,
    expected_clan,
    expected_tick,
    expected_revision,
    *,
    player_pair=True,
    allow_new_bond=False,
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
    ):
        raise ValueError("The active game changed. Reopen the joining request.")
    if first is second or any(
        Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second)
    ):
        raise ValueError("The joining-request participants changed")
    has_player = game.clan.your_cat is first or game.clan.your_cat is second
    if player_pair and not has_player:
        raise ValueError("This joining-request entry requires the player's own pair")
    if not player_pair and has_player:
        raise ValueError("NPC joining requests cannot choose for the player")
    pair = records.find(first, second)
    if allow_new_bond and player_pair:
        pair = courtship.player_bond(pair, first, second, game.clan.age)
    if pair is None or pair.get("revision", 0) != expected_revision:
        raise ValueError("The saved pair changed. Reopen the joining request.")
    return Cat, pair


def request(
    game,
    first,
    second,
    destination,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    rng=random,
):
    return _request(
        game,
        first,
        second,
        destination,
        expected_clan=expected_clan,
        expected_tick=expected_tick,
        expected_revision=expected_revision,
        rng=rng,
        player_pair=True,
    )


def request_npc(
    game,
    first,
    second,
    destination,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    rng=random,
):
    return _request(
        game,
        first,
        second,
        destination,
        expected_clan=expected_clan,
        expected_tick=expected_tick,
        expected_revision=expected_revision,
        rng=rng,
        player_pair=False,
    )


def start_plan(pair, trial):
    previous = pair.get("trials")
    if previous is None or previous["incoming_id"] != trial["incoming_id"]:
        pair.pop("last_trial_attempt", None)
    pair["trials"] = trial


def _request(
    game,
    first,
    second,
    destination,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    rng,
    player_pair,
):
    owner, pair = _context(
        game,
        first,
        second,
        expected_clan,
        expected_tick,
        expected_revision,
        player_pair=player_pair,
        allow_new_bond=True,
    )
    if not isinstance(destination, str) or destination not in destinations(
        pair, first, second, game.clan.age
    ):
        return dict(status="request_unavailable")
    if (
        any(
            cat.dead or cat.faded or cat.status.is_outsider or cat.moons < 12
            for cat in (first, second)
        )
        or any(
            (cat.history.beginning or {}).get("brook_soul_lost")
            for cat in (first, second)
        )
        or not first.is_potential_mate(second, for_love_interest=True)
        or not second.is_potential_mate(first, for_love_interest=True)
    ):
        return dict(status="pair_ineligible")
    incoming = first if str(first.status.group_ID) != destination else second
    leader = receiving_leader(game, destination, owner)
    if (
        leader is None
        or leader.dead
        or leader.faded
        or not leader.status.is_leader
        or owner.all_cats.get(str(leader.ID)) is not leader
        or str(leader.status.group_ID) != destination
    ):
        return dict(status="leader_unavailable")
    with moving(game, owner, rng=rng):
        updated = disclosure.apply(pair, first, second, owner, game, announced=True)
        updated["stay_separate"] = False
        opinion = _relation(leader, incoming)
        trial = joining_trials.plan(
            destination,
            incoming.ID,
            leader.ID,
            game.clan.age,
            opinion.like,
            opinion.trust,
            rng,
        )
        start_plan(updated, trial)
        hostile = opinion.like <= -35 or opinion.trust <= -35
        welcoming = opinion.like >= 40 and opinion.trust >= 25
        label = (
            str(game.clan.name)
            if destination == "1"
            else next(
                (
                    str(clan.name)
                    for clan in game.clan.all_other_clans
                    if str(clan.group_ID) == destination
                ),
                "another",
            )
        )
        if not label.endswith("Clan"):
            label += "Clan"
        partner = second if incoming is first else first
        if leader is partner:
            introduction = f'“I want to join {label},” {incoming.name} tells {leader.name}. '
        else:
            introduction = f'{incoming.name} and {partner.name} ask to live together in {label}. '
        if hostile:
            welcome = "I have my doubts about you. Show me I’m wrong."
            applicant_changes, leader_changes = {"comfort": -3}, {"comfort": -2}
        elif welcoming:
            welcome = ("I’d love to have you here. You’ll still have to earn your place."
                       if leader is partner else "I was hoping you’d ask. Let’s see what you can do.")
            applicant_changes, leader_changes = (
                {"trust": 3, "comfort": 2},
                {"respect": 2},
            )
        else:
            welcome = "Before I say yes, I need to know the Clan can count on you."
            applicant_changes, leader_changes = {"respect": 1}, {"respect": 1}
        text = (
            introduction + f'{leader.name} replies, “{welcome}” '
            + f"{incoming.name} faces three trials.\n"
            + "\n".join(
                f"{number}. {task['title']} ({task['difficulty']})"
                for number, task in enumerate(trial["tasks"], 1)
            )
        )
        changes = _credit_exchange(
            incoming, leader, text, applicant_changes, leader_changes
        )
        _event(
            game,
            [first, second, leader],
            "cross_clan_joining_trials",
            text,
            dict(
                trials=deepcopy(trial),
                leader_hates_incoming=hostile,
                leader_likes_incoming=welcoming,
                leader_relationship_changes=changes,
            ),
        )
        saved = records.store(
            updated, first, second, expected_revision=expected_revision
        )
        return dict(status="requested", pair=saved, message=f"{leader.name} replies, “{welcome}”")


def withdraw(
    game, first, second, *, expected_clan, expected_tick, expected_revision, rng=random
):
    owner, pair = _context(
        game, first, second, expected_clan, expected_tick, expected_revision
    )
    if pair["stage"] == "ended":
        return dict(status="bond_ended")
    if pair.get("trials") is None:
        return dict(status="no_request")
    trial = joining_state._trial(pair, game.clan.age)
    if trial["complete"]:
        return dict(status="complete")
    with moving(game, owner, rng=rng):
        updated = deepcopy(pair)
        updated["trials"] = None
        updated["stay_separate"] = True
        _event(
            game,
            [first, second],
            "cross_clan_transfer_withdrawn",
            f"{first.name} and {second.name} withdraw their request to share a Clan.",
            dict(trials=deepcopy(trial)),
        )
        saved = records.store(
            updated, first, second, expected_revision=expected_revision
        )
        return dict(status="withdrawn", pair=saved)
