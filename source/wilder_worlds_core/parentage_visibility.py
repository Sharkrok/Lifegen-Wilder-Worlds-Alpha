KEY = "ww_secret_litter"


def blood_ids(parent1, parent2, beginning):
    parents = tuple(value for value in (parent1, parent2) if value is not None)
    if not isinstance(beginning, dict):
        return ()
    if "brook_secret_birth" in beginning:
        return ()
    if KEY in beginning:
        row = beginning[KEY]
        if (
            not isinstance(row, dict)
            or type(row.get("version")) is not int
            or row["version"] != 1
            or type(row.get("known_to_clan")) is not bool
            or not isinstance(row.get("public_parent"), str)
            or not isinstance(row.get("other_parent"), str)
            or row["public_parent"] == row["other_parent"]
            or set(parents) != {row["public_parent"], row["other_parent"]}
        ):
            return ()
        return parents if row["known_to_clan"] else (row["public_parent"],)
    row = beginning.get("brook_cross_parentage")
    if "brook_cross_parentage" in beginning:
        if (
            not isinstance(row, dict)
            or type(row.get("known_to_clans")) is not bool
            or row.get("father_id") not in parents
        ):
            return ()
        if not row["known_to_clans"]:
            return tuple(value for value in parents if value != row["father_id"])
    if "ww_initial_family" in beginning:
        from .initial_parentage import public_ids

        known = public_ids(parent1, parent2, beginning)
        if known is not None:
            return known
    if "ww_birth_origin" in beginning:
        from .conception_sources import valid_birth

        birth = beginning["ww_birth_origin"]
        if not valid_birth(birth):
            return ()
        source = birth["conception"]["source"]
        if set(parents) != {source["mother"], source["other"]}:
            return ()
        return tuple(value for value in parents if value in birth["public"])
    if "ww_found_parentage" in beginning:
        from .found_parentage import valid

        row = beginning["ww_found_parentage"]
        if not valid(row) or set(parents) != set(row["parents"]):
            return ()
        return tuple(value for value in parents if value in row["public"])
    if "ww_starting_family" in beginning:
        from .starting_family_knowledge import public_ids

        return public_ids(parent1, parent2, beginning)
    return parents


def public_blood(cat):
    history = getattr(cat, "_history", None)
    if history is None:
        history = getattr(cat, "history", None)
    return blood_ids(
        getattr(cat, "parent1", None),
        getattr(cat, "parent2", None),
        getattr(history, "beginning", None) or {},
    )


def display_blood(cat, viewer=None):

    history = getattr(cat, "_history", None) or getattr(cat, "history", None)
    beginning = getattr(history, "beginning", None) or {}
    if not any(
        key in beginning
        for key in (
            "ww_birth_origin",
            "ww_found_parentage",
            "ww_family_reunions",
            "ww_starting_family",
        )
    ):
        return public_blood(cat)
    from .conception_sources import visible

    if viewer is None:
        from scripts.game_structure import game

        viewer = game.clan.your_cat
    known = visible(cat, viewer)
    if known is None and "ww_found_parentage" in beginning:
        from .conception_sources import concealed_elsewhere
        from .found_parentage import visible as found_visible

        if not concealed_elsewhere(cat):
            known = found_visible(cat, viewer)
    if known is None and "ww_starting_family" in beginning:
        from .conception_sources import concealed_elsewhere
        from .starting_family_knowledge import known_parents

        if not concealed_elsewhere(cat):
            known = known_parents(cat, viewer)
    from .family_reunions import known_parents

    edges = set(public_blood(cat) if known is None else known) | set(
        known_parents(cat, viewer)
    )
    return tuple(
        i
        for i in (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
        if i is not None and i in edges
    )


class HiddenAncestry(frozenset):
    def __new__(cls, hidden=(), *, partial=False):
        result = super().__new__(cls, hidden)
        result.partial = partial
        return result

    def __bool__(self):
        return bool(len(self) or self.partial)


def projection_masks(hidden, cats, *, partial=False):
    cats = tuple(cats)
    partial = partial or any(
        set(public_blood(cat))
        != {
            value
            for value in (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
            if value is not None
        }
        and str(cat.ID) not in hidden
        for cat in cats
    )
    partial = partial or any(
        "ww_starting_family"
        in (getattr(getattr(cat, "history", None), "beginning", None) or {})
        and set(display_blood(cat))
        != {
            value
            for value in (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
            if value is not None
        }
        and str(cat.ID) not in hidden
        for cat in cats
    )
    return HiddenAncestry(hidden, partial=partial)
