from .hearings import read
from .probation_review import review as review_probation


def eligible(cat, current_moon):
    if cat is None or cat.dead or not cat.status.alive_in_player_clan:
        return False
    shunned = getattr(cat.status, "is_shunned", False)
    if shunned() if callable(shunned) else shunned:
        return False
    row = read(cat, current_moon)
    if row and row.get("decision") == "probation" and row["stage"] == "resolved":
        status = review_probation(row, current_moon, allow_legacy=True)
        return status == "completed"
    return True


def can_succeed(game, cat):
    from .leadership_journey import permitted

    if not permitted(game, cat):
        return False
    if cat is None or cat is not game.clan.deputy:
        return False
    rank = str(getattr(cat.status.rank, "value", cat.status.rank))
    if rank != "deputy" or not eligible(cat, game.clan.age):
        return False
    leader = game.clan.leader
    return (
        leader is None
        or leader.dead
        or not leader.status.alive_in_player_clan
        or str(getattr(leader.status.rank, "value", leader.status.rank)) != "leader"
    )
