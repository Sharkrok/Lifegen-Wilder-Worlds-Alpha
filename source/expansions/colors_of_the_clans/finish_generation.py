import hashlib, random


def assign(cat, game, owner, *, rng=None):
    from expansions.colors_of_the_clans import coat_effects as effects

    if effects.KEY in (cat.history.beginning or {}):
        return False
    colour = str(cat.pelt.colour)
    if colour == "WHITE" or getattr(cat.pelt, "white_patches", None) == "FULLWHITE":
        return False
    seed = (
        "finish-v1|"
        + str(getattr(getattr(game, "clan", None), "name", "new-clan"))
        + "|"
        + str(cat.ID)
        + "|"
        + str(cat.pelt.name)
        + "|"
        + colour
    )
    rng = (
        rng
        if rng is not None
        else random.Random(
            int.from_bytes(hashlib.sha256(seed.encode()).digest()[:16], "big")
        )
    )
    parents = []
    for identifier in (cat.parent1, cat.parent2):
        parent = owner.all_cats.get(str(identifier)) if identifier is not None else None
        record = effects.record_for(parent) if parent else None
        if (
            record
            and record.get("finish", "none") != "none"
            and not (
                record["finish"].startswith("golden")
                and colour
                in ("GINGER", "CREAM", "PALEGINGER", "DARKGINGER", "SIENNA", "GOLDEN")
            )
        ):
            parents.append(record["finish"])
    if parents and rng.random() < 0.5:
        finish = rng.choice(parents)
    elif rng.random() < 1 / 16:
        agouti = cat.pelt.name not in ("SingleColour", "TwoColour")
        choices = (
            ["silver_tabby", "silver_shaded", "silver_shell"] if agouti else ["smoke"]
        )
        if agouti and colour not in (
            "GINGER",
            "CREAM",
            "PALEGINGER",
            "DARKGINGER",
            "SIENNA",
            "GOLDEN",
        ):
            choices += ["golden_shaded", "golden_shell"]
        finish = rng.choice(choices)
    else:
        finish = "none"
    effects.set_finish(cat, finish)
    record = cat.history.beginning[effects.KEY]
    record["origin"] = "new-cat-coat-presentation"
    record["generation_model"] = "cosmetic-finish-v1"
    record["parent_finishes"] = parents
    cat.pelt.rebuild_sprite = True
    return True


def enabled(game):
    return "colors-of-the-clans" in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    )


def detached(cat, game, owner, *, identity, parent1, parent2):

    from copy import copy, deepcopy

    view = copy(cat)
    view.pelt = deepcopy(cat.pelt)
    history = copy(cat.history)
    history.beginning = {}
    if hasattr(view, "_history"):
        view._history = history
    else:
        view.history = history
    view.ID = identity
    view.parent1 = parent1
    view.parent2 = parent2
    view._sprite = None
    if enabled(game):
        assign(view, game, owner)
    return view
