from contextlib import contextmanager
from .native_action_transaction import atomic
from .object_graph import Graph

CAT_FIELDS = (
    "mate",
    "previous_mates",
    "mentor",
    "former_mentor",
    "apprentice",
    "former_apprentices",
    "patrol_with_mentor",
    "thought",
    "inheritance",
    "backstory",
    "clan",
    "experience",
    "experience_level",
    "in_camp",
    "specsuffix_hidden",
)
CLAN_FIELDS = (
    "clan_cats",
    "deputy",
    "deputy_predecessors",
    "medicine_cat",
    "med_cat_list",
    "med_cat_number",
    "leader",
    "leader_predecessors",
    "pregnancy_data",
)


@contextmanager
def moving(game, owner, *, rng, participants=None):
    from scripts.cat_relations.inheritance import Inheritance

    # A first encounter can only change the two cats who meet. A later
    # meeting can involve witnesses, mates and kin, so keep the full default.
    cats = list(owner.all_cats.values()) if participants is None else list(participants)
    if participants is not None and any(owner.all_cats.get(cat.ID) is not cat for cat in cats):
        raise ValueError("The cats meeting at the border have changed.")

    histories = [cat.history for cat in cats]
    skills = [
        value
        for cat in cats
        for value in (
            getattr(cat, "skills", None),
            *(
                getattr(getattr(cat, "skills", None), name, None)
                for name in ("primary", "secondary")
            ),
        )
        if value is not None
    ]
    inheritance_registry = dict(Inheritance.all_inheritances)
    owned = {
        id(value): value
        for value in [
            *histories,
            *skills,
            *inheritance_registry.values(),
            *(cat.status for cat in cats),
            *(cat.name for cat in cats),
            *(cat.inheritance for cat in cats if cat.inheritance is not None),
        ]
    }
    graph = Graph()
    for value in owned.values():
        graph.object(value)
    cat_states = [
        (
            cat,
            {
                name: (hasattr(cat, name), getattr(cat, name, None))
                for name in CAT_FIELDS
            },
        )
        for cat in cats
    ]
    clan = game.clan
    clan_state = {
        name: (hasattr(clan, name), getattr(clan, name, None)) for name in CLAN_FIELDS
    }
    for _, state in cat_states:
        for existed, value in state.values():
            graph.visit(value)
    for existed, value in clan_state.values():
        graph.visit(value)
    registry, order, outside = (
        dict(owner.all_cats),
        list(owner.all_cats_list),
        dict(owner.outside_cats),
    )
    with atomic(game, cats, rng=rng, graph=graph):
        try:
            yield
            if owner.all_cats.keys() != registry.keys() or any(
                owner.all_cats[key] is not value for key, value in registry.items()
            ):
                raise ValueError("A joining transfer must not create or replace cats")
        except BaseException:
            graph.restore()
            for cat, state in cat_states:
                for name, (existed, value) in state.items():
                    if existed:
                        setattr(cat, name, value)
                    elif hasattr(cat, name):
                        delattr(cat, name)
            for name, (existed, value) in clan_state.items():
                if existed:
                    setattr(clan, name, value)
                elif hasattr(clan, name):
                    delattr(clan, name)
            owner.all_cats.clear()
            owner.all_cats.update(registry)
            owner.all_cats_list[:] = order
            owner.outside_cats.clear()
            owner.outside_cats.update(outside)
            Inheritance.all_inheritances.clear()
            Inheritance.all_inheritances.update(inheritance_registry)
            raise
