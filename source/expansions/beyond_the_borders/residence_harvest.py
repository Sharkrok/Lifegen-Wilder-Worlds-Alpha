from contextlib import contextmanager
from contextvars import ContextVar

from .herbs import habitat_herbs

_HABITAT = ContextVar("ww_native_herb_habitat", default=None)


def sites(maps, owner, game, collector, base):
    from wilder_worlds_core.medical_care import residents

    residents(owner, game, collector)
    group = str(collector.status.group)
    if group == "household" or collector.dead or getattr(collector, "faded", False):
        return []
    scope = dict(
        version=1,
        world=str(game.clan.name),
        kind="foreign" if group == "other_clan" else "outside",
        group=collector.status.group_ID,
        group_type=group,
        wanderer=collector.ID if collector.status.group_ID is None else None,
    )

    state = (
        maps.home.read()
        if group == "player_clan" and collector.status.group_ID == "1"
        else maps.ledger()["maps"].get(maps.identity(scope))
    )
    if state is None:
        return []
    result = []
    from .residence_ecology import resident_known

    for site in state["sites"].values():
        if site.get("available") is not True or not (
            site.get("discovered") is True or resident_known(state, site)
        ):
            continue
        biome = site["biome"].casefold()
        if biome in ("unknown", "afterlife"):
            continue
        pool = habitat_herbs(site, base)
        if pool:
            result.append((site, pool))
    return sorted(result, key=lambda row: row[0]["id"])


@contextmanager
def habitat(game, site, herbs):
    token = _HABITAT.set((game, site["biome"], frozenset(herbs)))
    try:
        yield
    finally:
        _HABITAT.reset(token)


def biome(game):
    context = _HABITAT.get()
    if context is None:
        return game.clan.override_biome or game.clan.biome
    if context[0] is not game:
        raise ValueError("Herb habitat belongs to another world.")
    return context[1]


def pool(supply, herbs):
    context = _HABITAT.get()
    return (
        [herb for herb in herbs if herb in context[2]] if context is not None else herbs
    )
