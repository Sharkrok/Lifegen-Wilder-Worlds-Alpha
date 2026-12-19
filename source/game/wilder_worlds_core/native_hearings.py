def _become_kittypet(cat):
    from scripts.cat.enums import CatGroup

    cat.status.add_to_group(CatGroup.HOUSEHOLD_ID)


def decide(
    owner, game, identifier, action, *, expected_clan, expected_tick, event_factory, rng
):
    from scripts.cat.enums import CatRank
    from .hearing_decisions import decide as apply

    return apply(
        owner,
        game,
        identifier,
        action,
        expected_clan=expected_clan,
        expected_tick=expected_tick,
        event_factory=event_factory,
        rng=rng,
        rank_change=lambda cat, rank: cat.rank_change(CatRank(rank)),
        become_kittypet=_become_kittypet,
    )


def decide_background(
    owner, game, identifier, *, group, expected_clan, expected_tick, event_factory, rng
):
    from scripts.cat.enums import CatRank
    from .hearing_decisions import decide_background as apply

    return apply(
        owner,
        game,
        identifier,
        group=group,
        expected_clan=expected_clan,
        expected_tick=expected_tick,
        event_factory=event_factory,
        rng=rng,
        rank_change=lambda cat, rank: cat.rank_change(CatRank(rank)),
        become_kittypet=_become_kittypet,
    )


def after_turn(game):
    import random
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from .hearings import _tick
    from .hearing_progress import advance

    return advance(
        Cat,
        game,
        expected_clan=game.clan,
        expected_tick=_tick(game),
        event_factory=Single_Event,
        rng=random,
    )
