from . import courtship, cross_clan_records as records
from .courtship_native import apply_promise
from .joining_native import _credit_exchange


def accept(game, proposer, player, *, check=False):
    if (
        player is not game.clan.your_cat
        or not courtship.valid(proposer, player, romance=True)
        or min(proposer.moons, player.moons) < 14
    ):
        if check:
            return False
        raise ValueError("This cross-Clan declaration is no longer available.")
    pair = records.find(proposer, player) or courtship.new_acquaintance(
        proposer, player, game.clan.age
    )
    if (
        pair["stage"] not in ("friends", "secret_meetings")
        or pair.get("trials") is not None
    ):
        if check:
            return False
        raise ValueError("The cross-Clan bond has changed. Reopen its choices.")
    if check:
        return True

    gains = dict(romance=20, comfort=20, trust=10)
    _credit_exchange(
        proposer,
        player,
        f"{player.name} accepts {proposer.name}'s declaration.",
        gains,
        gains,
    )
    updated = apply_promise(pair, proposer, player, game)
    return records.store(
        updated, proposer, player, expected_revision=pair.get("revision", 0)
    )
