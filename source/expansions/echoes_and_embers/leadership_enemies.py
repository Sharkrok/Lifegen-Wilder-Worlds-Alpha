from .vengeance_origin import registry
from .vengeance_pending import CLOSED_STAGES


def ordinary_deputy(owner, game, candidate, *, group):

    row = registry(candidate, game.clan.age)
    if row is None:
        return True
    return not any(
        state["stage"] not in CLOSED_STAGES
        and state.get("foreign_group") == group
        and state["stage"] == "infiltrating"
        for state in row["campaigns"].values()
    )


def ordinary_successor(owner, game, successor, *, group):

    row = registry(successor, game.clan.age)
    if row is None:
        return True
    for state in row["campaigns"].values():
        if state["stage"] in CLOSED_STAGES or state.get("foreign_group") != group:
            continue
        if state["stage"] in (
            "infiltrating",
            "foreign_deputy",
            "awaiting_foreign_succession",
        ):
            return False
        pending = state.get("pending_player_office") or (
            state.get("pending_npc_office") or {}
        ).get("proposal", {})
        if isinstance(pending, dict) and pending.get("kind") == "succession":
            return False
    return True


def plotting(owner, game, successor):
    result = []
    for cat in owner.all_cats.values():
        if cat is successor or cat.dead or cat.faded:
            continue
        row = registry(cat, game.clan.age)
        if row is not None and any(
            state["stage"] not in CLOSED_STAGES
            and str(successor.ID) in state["grudge_ids"]
            for state in row["campaigns"].values()
        ):
            result.append(cat)
    return result
