from wilder_worlds_core.hearing_jurisdiction import member
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.clan_relations import change
from . import vengeance_clans as clans


def apply(row, phase, pairs):
    receipts = row.setdefault("social_receipts", {})
    if phase in receipts:
        return receipts[phase]
    changes = []
    for first, second, fields in pairs:
        if (
            first is None
            or second is None
            or first is second
            or first.dead
            or second.dead
        ):
            continue
        rel = first.relationships.get(second.ID)
        if rel is None:
            rel = first.create_one_relationship(second)
        before = {key: getattr(rel, key) for key in fields}
        for key, amount in fields.items():
            setattr(rel, key, getattr(rel, key) + amount)
        changes.append(
            dict(
                actor=first.ID,
                target=second.ID,
                actual={key: getattr(rel, key) - before[key] for key in fields},
            )
        )
    receipts[phase] = changes
    return changes


def response(row, petitioner, issuer):
    pairs = (
        [
            (petitioner, issuer, dict(trust=4, respect=3)),
            (issuer, petitioner, dict(respect=2)),
        ]
        if row["accepted"]
        else [(petitioner, issuer, dict(trust=-4, respect=-2))]
    )
    return apply(row, "response", pairs)


def battle(state, row, loyal, occupiers, game):
    if "battle" in row.get("social_receipts", {}):
        return
    helpers = [c for c in loyal if member(c, row["destination_group"])]
    locals = [c for c in loyal if clans.local(c, state)]
    pairs = [
        (first, second, dict(trust=2, respect=3))
        for home in locals
        for helper in helpers
        for first, second in ((home, helper), (helper, home))
    ]
    pairs += [
        (first, second, dict(like=-4, trust=-4))
        for helper in helpers
        for opponent in occupiers
        for first, second in ((helper, opponent), (opponent, helper))
    ]
    apply(row, "battle", pairs)
    row["relief_clan_relations_delta"] = change(
        game, state["home_group"], row["destination_group"], 10
    )


def savepoint(state, owner, game):

    graph = Graph()
    mappings = []
    seen = set()
    for row in state.get("aid_requests", ()):
        first = owner.all_cats.get(row["petitioner_id"])
        second = clans.officer(dict(home_group=row["destination_group"]), owner, game)
        for actor, other in ((first, second), (second, first)):
            if actor is None or other is None:
                continue
            if actor.ID not in seen:
                mappings.append((actor, actor.relationships))
                graph.visit(actor.relationships)
                seen.add(actor.ID)
            graph.object(actor.relationships.get(other.ID))
    return graph, mappings
