from copy import deepcopy
from . import coat_effects as effects

FIELDS = (
    "name",
    "colour",
    "length",
    "tortie_base",
    "tortie_colour",
    "tortie_pattern",
    "tortie_marking",
    "white_patches",
    "points",
    "vitiligo",
    "reverse",
)


def snapshot(cat):
    return {key: deepcopy(getattr(cat.pelt, key, None)) for key in FIELDS}


def prepare(cat, finish):
    if finish not in effects.FINISHES:
        raise ValueError("Unsupported coat finish")
    beginning = cat.history.beginning or {}
    before = deepcopy(beginning.get(effects.KEY))
    if before is not None:
        effects.validate(before)
    after = (
        deepcopy(before) if before is not None else dict(schema=1, model=effects.MODEL)
    )
    after["finish"] = finish
    effects.validate(after)
    return dict(cat=str(cat.ID), before=before, appearance=snapshot(cat), after=after)


def commit(cat, draft, cats):
    if (
        cats.get(str(cat.ID)) is not cat
        or draft["cat"] != str(cat.ID)
        or getattr(cat, "faded", False)
    ):
        raise ValueError("The original loaded cat is no longer available")
    current = (cat.history.beginning or {}).get(effects.KEY)
    if current != draft["before"] or snapshot(cat) != draft["appearance"]:
        raise ValueError("The coat changed; reopen the finish preview")
    expected = prepare(cat, draft["after"]["finish"])
    if expected != draft:
        raise ValueError("Finish preview changed")
    effects.set_finish(cat, draft["after"]["finish"])
    cat.pelt.rebuild_sprite = True
    return deepcopy(draft["after"])
