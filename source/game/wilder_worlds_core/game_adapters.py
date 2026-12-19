"""Game-facing call adapters. Callers still need porting from frozen wrappers.

Baseline callbacks must come from the matching unmodified game behavior, not
from an already-expanded wrapper chain. These adapters never patch game classes.
"""


def handle_herbs(runtime, outcome, patrol, baseline, available_herbs, rng):
    """Preserve the existing habitat reward filtering and restore outcome state.

`baseline` is a bound callback taking `patrol`. The real engine remains
responsible for inventory quantities, events and patrol effects.
"""
    capability = 'beyond-the-borders.habitat-herbs'
    if capability not in runtime.capabilities:
        return baseline(patrol)
    site = getattr(patrol, 'brook_selected_poi', None)
    if not site or not outcome.herbs:
        return baseline(patrol)
    pool = runtime.get(capability)(site, available_herbs)
    original = outcome.herbs
    selected = [herb for herb in original if herb in pool]
    if 'random_herbs' in original and pool:
        selected = list(dict.fromkeys(selected + rng.sample(pool, min(len(pool), rng.randint(1, 3)))))
    outcome.herbs = selected + (['many_herbs'] if 'many_herbs' in original and selected else [])
    try:
        return baseline(patrol)
    finally:
        outcome.herbs = original


def receiver_weight(runtime, cat, baseline):
    """Use the separated prophecy rule only when its provider is registered."""
    capability = 'beneath-silverpelt.receiver-weight'
    if capability not in runtime.capabilities:
        return baseline(cat)
    return runtime.get(capability)(cat)


def promotion(runtime, cat, new_rank, game, baseline):
    """An absent assessment expansion must not block native ceremonies.

    The extracted assessment provider preserves the saved once-per-moon gate.
    It must be explicitly registered with the game's cat and event adapters.
`baseline` is a zero-argument closure over the native promotion arguments.
"""
    capability = 'the-warriors-path.promotion-assessment'
    if capability in runtime.capabilities and not runtime.get(capability)(cat, new_rank, game):
        return False
    return baseline()
