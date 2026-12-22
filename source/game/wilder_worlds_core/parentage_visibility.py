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


def _knows_litter(cat, viewer, info):
    mother, father = info.get("mother_id"), info.get("father_id")
    kits = info.get("kit_ids")
    child = getattr(cat, "ID", None)
    if (
        not isinstance(mother, str) or not isinstance(father, str) or mother == father
        or not mother or not father or child in (mother, father)
        or info.get("pair_key") != "|".join(sorted((mother, father)))
        or not isinstance(kits, list) or child not in kits
        or not all(isinstance(key, str) and key and key not in (mother, father) for key in kits)
        or len(set(kits)) != len(kits)
        or (getattr(cat, "parent1", None), getattr(cat, "parent2", None))
        not in ((mother, father), (father, mother))
    ):
        return False
    if getattr(viewer, "ID", None) == mother:
        return True
    if getattr(viewer, "ID", None) != father:
        return False
    history = getattr(viewer, "_history", None) or getattr(viewer, "history", None)
    beginning = getattr(history, "beginning", None)
    talks = beginning.get("ww_family_talks") if isinstance(beginning, dict) else None
    if not isinstance(talks, dict):
        return False
    known = talks.get("confirmed_litters", {})
    if isinstance(known, dict) and known.get(kits[0]) == {
        "mother": mother, "father": father, "kits": kits
    }:
        return True
    past = talks.get("litters")
    story = past.get(mother) if isinstance(past, dict) else None
    return (
        isinstance(story, dict) and story.get("actor") == father
        and story.get("mother") == story.get("partner") == mother
        and type(story.get("born")) is int and story["born"] >= 0
        and story.get("kits") == kits and story.get("shared") is True
        and story.get("reunion") is False
    )


def display_blood(cat, viewer=None, *, masked=False):
    known = () if masked else _known_blood(cat, viewer)
    history = getattr(cat, "_history", None) or getattr(cat, "history", None)
    if "ww_family_meetings" not in (getattr(history, "beginning", None) or {}):
        return known
    from .parent_encounters import confirmed

    if viewer is None:
        from scripts.game_structure import game

        viewer = game.clan.your_cat
    private = confirmed(cat, viewer)
    if not private:
        return known
    return tuple(pid for pid in (cat.parent1, cat.parent2) if pid in known or pid in private)


def _known_blood(cat, viewer=None):

    history = getattr(cat, "_history", None) or getattr(cat, "history", None)
    beginning = getattr(history, "beginning", None) or {}
    cross = beginning.get("brook_cross_parentage") if isinstance(beginning, dict) else None
    if (isinstance(cross, dict) and cross.get("known_to_clans") is False
            and not any(key in beginning for key in ("brook_secret_birth", KEY, "ww_parentage_cover"))):
        if viewer is None:
            from scripts.game_structure import game

            viewer = getattr(game.clan, "your_cat", None)
        if _knows_litter(cat, viewer, cross):
            return (cat.parent1, cat.parent2)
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


def include_known_siblings(view, cat):
    from scripts.game_structure import game
    from scripts.cat_relations.inheritance import RelationType
    from .family_reunions import known_siblings
    from .found_parentage import row_for

    viewer = game.clan.your_cat
    if viewer is None:
        return view
    siblings = set(known_siblings(cat, viewer))
    litter = row_for(cat)
    littermates = set()
    if litter and viewer.ID in litter['members'] and cat.ID in litter['members']:
        littermates.update(litter['members'])
        siblings.update(littermates)
    siblings.discard(cat.ID)
    for identifier in sorted(siblings):
        if identifier in view.siblings or view.cat.fetch_cat(identifier) is None:
            continue
        view.siblings[identifier] = {
            'type': RelationType.RELATED,
            'additional': ['litter mates'] if identifier in littermates else [],
        }
        if identifier not in view.all_involved:
            view.all_involved.append(identifier)
        if identifier not in view.all_but_cousins:
            view.all_but_cousins.append(identifier)
    return view


class RelationshipFamilyView:
    def __init__(self):
        from scripts.cat.cats import Cat
        from scripts.game_structure import game
        from integration.core_features.family_visibility import DisplayGraph, display_edges
        from integration.core_features.family_records import save_root

        self.owner = Cat
        hidden = display_edges(Cat.all_cats)
        self.graph = DisplayGraph(Cat.all_cats, hidden, save_root(game)) if hidden else None
        self.inheritances = {}

    def query(self, source, kind, target, *args):
        if self.graph is None:
            return getattr(source, kind)(target, *args)
        projected = self.graph.resolve(source.ID)
        other = self.graph.resolve(target.ID)
        if projected is None or other is None:
            return False
        if source.ID not in self.inheritances:
            self.inheritances[source.ID] = include_known_siblings(self.graph.inheritance(source.ID), source)
        projected.inheritance = self.inheritances[source.ID]
        return getattr(self.owner, kind)(projected, other, *args)
