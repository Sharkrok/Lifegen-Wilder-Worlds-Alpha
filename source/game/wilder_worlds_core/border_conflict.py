"""Clashes during the days between playable patrols. No extra player actions."""
from contextlib import contextmanager
from html import escape
from itertools import combinations
from random import Random

from . import clan_relations, clan_wars
from .hearing_jurisdiction import current_group
from .services import history_beginning, rank
from .warrior_code import keeps


@contextmanager
def patrol_stakes(world, event):
    """Weight existing fight outcomes, keeping their skill checks and casualty limits."""
    # These encounters are patrol against patrol. Other hostile border events
    # include dogs, mishaps, betrayals and entire patrols walking into traps.
    if (getattr(event, "patrol_id", "") not in (
            "gen_bord_otherclan_hostile1", "gen_bord_otherclan_hostile2", "gen_bord_otherclan_hostile3")
            or keeps(world, "mercy")):
        yield
        return
    saved = []
    try:
        for outcome in event.fail_outcomes:
            if outcome.dead_cats == ["r_c"] and outcome.frequency == 3:
                saved.append((outcome, outcome.frequency, outcome.weight))
                outcome.frequency = 4
                outcome.weight *= 2
        yield
    finally:
        for outcome, frequency, weight in saved:
            outcome.frequency, outcome.weight = frequency, weight


def raid_risk(world, reckless):
    if keeps(world, "mercy"):
        return .08 if reckless else .02
    return .31 if reckless else .17


def pressure(world, standing, war, now):
    """Distant allies rarely clash. A bare scent line is easier to dispute."""
    if not war and standing >= 23:
        return 0
    chance = .30 if war else .13 if standing < 8 else .037 if standing < 17 else .014
    if not keeps(world, "border"):
        chance *= 1.55
    if not keeps(world, "trespass"):
        chance *= 1.25 if keeps(world, "border") else 1.6
    if not keeps(world, "loyalty"):
        chance *= .8
    if now % 4 == 0:
        chance *= .55 if keeps(world, "truce") else 1.4
    return min(.50, chance)


def lethal_risk(world, fighter, opponent, war, avenging):
    if keeps(world, "mercy"):
        risk = .052 if war else .016
    else:
        risk = .43 if war else .29
    aggression = fighter.personality.aggression
    risk *= 1.35 if aggression >= 12 else .6 if aggression <= 5 else 1
    if avenging:
        risk *= 1.5
    bond = fighter.relationships.get(opponent.ID)
    if bond and bond.like >= 40:
        risk *= .4 if keeps(world, "loyalty") else .1
    return min(.74, risk)


def ready(cat, game):
    if (cat is game.clan.your_cat or rank(cat) != "warrior" or cat.moons < 12
            or cat.dead or cat.faded or not cat.in_camp or cat.not_working()
            or cat.injuries or cat.illnesses):
        return False
    duty = (cat.history.beginning or {}).get("brook_tick_duty", {})
    if duty.get("status") == "active":
        return False
    group = str(cat.status.group_ID)
    if cat.status.is_shunned(group) or cat.status.is_lost(group) or cat.status.is_exiled(group):
        return False
    callbacks = getattr(game, "_ww_optional_callbacks", {})
    return not any(check(cat) for name, check in callbacks.items()
                   if name == "native.camp.away_on_journey" or name.startswith("native.camp.absence."))


def grudge(cat, rival, now):
    loss = (cat.history.beginning or {}).get("ww_border_loss")
    return bool(loss and loss["rival"] == rival and 0 < now - loss["tick"] <= 12)


def report(game, factory, current, text, first, second, cats, *, death=False):
    if current not in (first, second):
        return
    kinds = ["other_clans", "birth_death" if death else "relation"]
    game.cur_events_list.append(factory(text, kinds, [c.ID for c in cats]))


def remember(observer, target, text, trust, respect):
    bond = observer.relationships.get(target.ID) or observer.create_one_relationship(target)
    bond.trust = min(100, max(-100, bond.trust + trust))
    bond.respect = min(100, max(-100, bond.respect + respect))
    bond.log.append(text)


def resolve(game, factory, clans, current, first, second, attackers, defenders, war, now, rng):
    world = game.clan
    fighter, friend = attackers
    target, witness = defenders
    origin, rival = (escape(str(clans[g].name).removesuffix("Clan") + "Clan") for g in (first, second))
    a, b, c, d = [escape(str(cat.name)) for cat in (fighter, friend, target, witness)]
    revenge = grudge(fighter, second, now)
    cause = rng.choice(("over a scent mark on the wrong side of the trail",
                        "when both patrols laid claim to the same mouse",
                        "after a chase spilled across the border"))
    if revenge:
        cause = "on the stretch of border where a patrolmate died"
    participants = [fighter, friend, target, witness]
    if rng.random() < lethal_risk(world, fighter, target, war, revenge):
        loss = f"{a} of {origin} killed {c} of {rival} in a border skirmish {cause}."
        target.history.add_death(loss, other_cat=fighter)
        target.die()
        if not target.dead:
            # A rescue or a protected life has its own report.
            return
        history_beginning(witness)["ww_border_loss"] = dict(rival=first, victim=target.ID, tick=now)
        mercy = keeps(world, "mercy")
        dismayed = mercy or friend.personality.aggression < 9
        remember(witness, fighter, loss, -45, -24)
        remember(friend, fighter, loss, -12 if dismayed else 4, -16 if dismayed else 8)
        clan_relations.change(game, first, second, -4 if mercy else -2)
        if current == first:
            answer = rng.choice(("We could have driven them back. Why did you keep fighting?",
                                 "What do I tell the apprentices when they ask what happened?")) if dismayed else (
                                 "They’ll think twice before crossing here again.")
            text = f"{loss} Back in camp, {b} turns to {a}. “{answer}”"
        else:
            text = loss + rng.choice((
                f" {d} refuses to leave {c}’s side, even when fresh paws come to help carry the body.",
                f" “I was only a tail-length away,” {d} keeps saying. “I was right there.”",
                f" {d} tears a tuft of {origin} fur from between their claws. “I’ll know that scent again.”"))
        report(game, factory, current, text, first, second, participants, death=True)
        return

    if rng.random() < (.46 if keeps(world, "mercy") else .69):
        target.get_injured("claw-wound", event_triggered=True, lethal=False, severity="major")
        text = f"{a} of {origin} fought {c} of {rival} {cause}."
        if "claw-wound" in target.injuries:
            text += f" {d} helped {c} home with a deep claw wound."
        remember(witness, fighter, text, -10, -4)
        remember(target, witness, text, 6, 4)
        clan_relations.change(game, first, second, -1)
    else:
        text = rng.choice((
            f"{a} of {origin} pinned {c} of {rival} {cause}. When {c} went limp, {a} stepped back and let them run.",
            f"{a} of {origin} and {c} of {rival} clashed {cause}. “Enough!” {b} called. Both patrols backed away.",
            f"{d} broke up a fight between {a} of {origin} and {c} of {rival} {cause}. Both sides got home without a scratch."))
        remember(target, fighter, text, 2, 5)
        if keeps(world, "mercy"):
            clan_relations.change(game, first, second, 1)
    report(game, factory, current, text, first, second, participants)


def borders(game, factory, clans, residents, now):
    world = game.clan
    current = current_group(world.your_cat, world)
    rng = Random(f"boundary|{world.name}|{now}")
    pairs = list(combinations(sorted(clans), 2))
    rng.shuffle(pairs)
    fought = set()
    for first, second in pairs:
        if first in fought or second in fought:
            continue
        war = clan_wars.at_war_with(world, first, second)
        chance = pressure(world, clan_relations.score(world, first, second), war, now)
        if rng.random() >= chance:
            continue
        crews = [[c for c in residents[g] if ready(c, game)] for g in (first, second)]
        # Small Clans cannot lose their last few hunters in background fighting.
        if min(map(len, crews)) < 4:
            continue
        if rng.random() < .5:
            first, second = second, first
            crews.reverse()
        attackers, defenders = [rng.sample(crew, 2) for crew in crews]
        if any(grudge(cat, first, now) for cat in defenders) and not any(
                grudge(cat, second, now) for cat in attackers):
            attackers, defenders = defenders, attackers
            first, second = second, first
        if grudge(attackers[1], second, now):
            attackers.reverse()
        resolve(game, factory, clans, current, first, second, attackers, defenders, war, now, rng)
        fought.update((first, second))
