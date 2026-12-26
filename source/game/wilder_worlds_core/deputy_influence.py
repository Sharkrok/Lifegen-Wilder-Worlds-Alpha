from math import isfinite
from .services import optional_callback


def choose(candidates, game, rng, *, group="1"):
    from .leader_family import selection_context

    family = selection_context(game, candidates, group)
    callback = optional_callback(game, "native.leadership.deputy_weight")
    weights = [
        float(callback(cat, group=group)) if callback is not None else 1.0
        for cat in candidates
    ]
    if family is not None:
        weights = [
            value * family["family_weights"][str(cat.ID)]
            for cat, value in zip(candidates, weights)
        ]
    from .forest_plot import bid_weight
    from .hearing_jurisdiction import official

    owner = getattr(game, "cat_class", None)
    if owner is not None:
        leader = official(owner, game.clan, group, "leader")
        weights = [weight * bid_weight(cat, leader, group, game.clan.age)
                   for cat, weight in zip(candidates, weights)]
    if any(not isfinite(value) or value <= 0 for value in weights):
        raise ValueError("Deputy selection weights must be positive and finite")

    chosen = (
        rng.choice(candidates)
        if len(set(weights)) <= 1
        else rng.choices(candidates, weights=weights, k=1)[0]
    )
    game._ww_deputy_choice = dict(
        chosen=chosen,
        family=family,
        weights={str(cat.ID): value for cat, value in zip(candidates, weights)},
    )
    return chosen
