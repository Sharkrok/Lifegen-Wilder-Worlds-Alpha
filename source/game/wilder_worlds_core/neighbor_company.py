import random
from math import isfinite

from .hearing_jurisdiction import current_group, shunned
from .services import optional_callback, rank


SCENES = {
    "nursery": (
        ("{a} rolls a moss ball over to {b}. It comes back with a feather stuck in it.",
         "{a} hides under the bedding. {b} searches everywhere except the lump with a tail."),
        ("{a} pounces on {b}'s tail once too often. The game ends with a hiss.",
         "{b} won't give the moss ball back. {a} stomps off to make another one."),
    ),
    "family": (
        ("{a} curls up beside {b}. Neither stirs when the rest of camp wakes up.",
         "{b} picks a burr out of {a}'s fur and smooths the tuft back down."),
        ("{a} tries to squeeze in beside {b}, who gets up and moves away.",
         "{b} fusses over a tuft of fur until {a} pulls away, ears flat."),
    ),
    "mentor": (
        ('"Show me again?" {a} asks. {b} slows down so {a} can follow each pawstep.',
         '{b} asks how the lesson went. "I think I could do it on my own now," {a} says.'),
        ('"You said to ask if I got stuck," {a} mutters when {b} sighs at another question.',
         '"I know what I did wrong." {a} turns away before {b} can finish explaining.'),
    ),
    "company": (
        ("{a} makes room in a sunny spot for {b}. Soon both are purring.",
         "{b} has to stop halfway through a story because {a} is laughing too hard to hear the rest."),
        ('"I was talking to you." {a} flicks an ear, but {b} keeps walking.',
         "{a} tries to join in. {b} falls silent until {a} leaves."),
    ),
}


def scene(first, second, context, warm, tick):
    # Vary the story without spending another roll from the weekly simulation.
    pair = SCENES[context][0 if warm else 1]
    offset = sum(map(ord, str(first.ID) + str(second.ID)))
    text = pair[(tick + offset) % len(pair)]
    if context == "company" and min(first.moons, second.moons) < 6:
        text = SCENES["family"][0 if warm else 1][tick % 2]
    if context == "company" and warm and first.moons >= 6:
        past = getattr(first, "backstory", "") or ""
        if isinstance(past, str) and past.startswith("kittypet") and tick % 3 == 0:
            text = '{a} tells {b} about sleeping beside a warm Twoleg hearth. "I still miss that in leaf-bare."'
    return text.format(a=first.name, b=second.name)


def valid_event(row):
    people = row.get("cats")
    changes = row.get("relationship_changes")
    return (
        isinstance(people, list)
        and len(people) == 2
        and people[0] != people[1]
        and row.get("witnesses") == people
        and len(row["clans"]) == 1
        and isinstance(row.get("context"), str)
        and row["context"] in SCENES
        and row.get("public") is False
        and isinstance(changes, dict)
        and set(changes) == set(people)
        and all(
            isinstance(delta, dict)
            and set(delta) == {"like", "trust", "comfort"}
            and all(
                type(amount) in (int, float)
                and isfinite(amount)
                and -200 <= amount <= 200
                for amount in delta.values()
            )
            for delta in changes.values()
        )
    )


def available(cat, owner, game, present):
    from .recovery_moments import contagious

    group = current_group(cat, game.clan)
    return (
        group is not None
        and cat.moons >= 1
        and present(cat)
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
        and not shunned(cat, group)
        and not cat.not_working()
        and not contagious(cat)
    )


def parent_ids(cat):
    return {
        str(identifier) for identifier in cat.get_parents() if identifier is not None
    }


def family_pair(roster, rng):

    if len(roster) < 2:
        return None
    kits = [cat for cat in roster if 1 <= cat.moons < 6 and rank(cat) == "kitten"]
    first = rng.choice(kits or roster)
    parents = parent_ids(first)
    family = [
        cat
        for cat in roster
        if cat is not first
        and (
            str(cat.ID) in parents
            or str(first.ID) in parent_ids(cat)
            or parents.intersection(parent_ids(cat))
        )
    ]
    if family:
        second = rng.choice(family)
        return (
            first,
            second,
            "nursery" if first in kits and second in kits else "family",
        )
    if first in kits:
        peers = [cat for cat in kits if cat is not first]
        if peers:
            return first, rng.choice(peers), "nursery"
    return None


def mentor_pair(roster, rng):
    people = {str(cat.ID): cat for cat in roster}
    pupils = [
        cat
        for cat in roster
        if cat.status.rank.is_any_apprentice_rank()
        and str(cat.mentor) in people
        and people[str(cat.mentor)] is not cat
    ]
    if not pupils:
        return None
    pupil = rng.choice(pupils)
    return pupil, people[str(pupil.mentor)], "mentor"


def company_pair(roster, rng):
    if len(roster) < 2:
        return None
    first = rng.choice(roster)
    others = [cat for cat in roster if cat is not first]
    weights = []
    for cat in others:
        relation = first.relationships.get(cat.ID)
        affinity = relation.like + relation.trust if relation is not None else 0
        weights.append(1 + max(0, affinity) / 20)
    return first, rng.choices(others, weights=weights, k=1)[0], "company"


def feeling(first, second, native):
    relations = (native.relation(first, second), native.relation(second, first))
    affinity = sum(relation.like + relation.trust for relation in relations) / 4
    traits = [str(cat.personality.trait) for cat in (first, second)]
    patient = sum(
        trait in ("compassionate", "patient", "kind", "empathetic", "loving")
        for trait in traits
    )
    abrasive = sum(
        trait in ("abrasive", "cold", "bloodthirsty", "arrogant") for trait in traits
    )
    return relations, max(
        0.15, min(0.92, 0.70 + affinity / 400 + 0.04 * (patient - abrasive))
    )


def contact(world, tick, first, second, context, native, rng, emit):
    from integration.quarter_moon.rewards import apply

    relations, chance = feeling(first, second, native)
    warm = rng.random() < chance
    text = scene(first, second, context, warm, tick)
    effects = (
        (("like", 3), ("trust", 2), ("comfort", 3))
        if warm
        else (("like", -2), ("trust", -1), ("comfort", -2))
    )
    changes = {}
    for actor, relation in zip((first, second), relations):
        actual = {}
        for field, amount in effects:
            before = getattr(relation, field)
            apply(native.game, relation, field, amount)
            actual[field] = getattr(relation, field) - before
        relation.log.append(text)
        changes[str(actor.ID)] = actual
    event = emit(
        world, tick, "clan_company", [str(first.status.group_ID)], [first, second], text
    )
    event.update(
        context=context,
        relationship_changes=changes,
        witnesses=[str(first.ID), str(second.ID)],
    )


def advance(world, tick, rosters, native, owner, game, emit, *, occupied=()):

    home = current_group(game.clan.your_cat, game.clan)
    provider = optional_callback(game, "native.camp.physical-presence")
    if provider is not None:
        present = provider()
    else:
        away = optional_callback(game, "native.camp.away_on_journey")
        present = lambda cat: (
            owner.all_cats.get(cat.ID) is cat
            and not cat.dead
            and not cat.faded
            and cat.in_camp
            and not (away is not None and away(cat))
        )
    for group in sorted(rosters):
        if group == home:
            continue
        roster = [
            cat
            for cat in rosters[group]
            if cat is not game.clan.your_cat and cat.ID not in occupied and available(cat, owner, game, present)
        ]
        rng = random.Random(
            world["save_id"] + ":camp-company:" + str(tick) + ":" + group
        )
        plans = [family_pair(roster, rng), mentor_pair(roster, rng)]
        adults = [cat for cat in roster if cat.moons >= 12]
        plans.append(company_pair(adults, rng))
        seen = set()
        for plan in plans:
            if plan is None:
                continue
            first, second, context = plan
            pair = tuple(sorted((str(first.ID), str(second.ID))))
            if pair in seen:
                continue
            seen.add(pair)
            contact(world, tick, first, second, context, native, rng, emit)
