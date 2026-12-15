import random
from math import isfinite

from .hearing_jurisdiction import current_group, shunned
from .services import optional_callback, rank


SCENES = {
    "nursery": (
        "{a} and {b} take turns in a nursery game, growing more comfortable together.",
        "{a} interrupts {b}’s turn in a nursery game. They part feeling irritated.",
    ),
    "family": (
        "{a} settles beside {b} for quiet company. Both relax a little before returning to their routines.",
        "{a} asks {b} for company, but the conversation feels strained and ends quickly.",
    ),
    "mentor": (
        "{a} asks {b} a question about training. {b} listens and takes time to explain, putting {a} at ease.",
        "{a} asks {b} a question about training. {b} answers impatiently, and {a} withdraws from the conversation.",
    ),
    "company": (
        "{a} and {b} exchange a few friendly words in camp and find themselves lingering together.",
        "{a} and {b} struggle to find common ground during a conversation in camp and part on a cool note.",
    ),
}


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
    text = SCENES[context][0 if warm else 1].format(a=first.name, b=second.name)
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


def advance(world, tick, rosters, native, owner, game, emit):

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
            if cat is not game.clan.your_cat and available(cat, owner, game, present)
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
