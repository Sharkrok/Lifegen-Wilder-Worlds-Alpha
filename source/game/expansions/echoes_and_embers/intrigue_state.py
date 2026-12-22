from contextlib import contextmanager
from copy import deepcopy
import random

from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.hearing_jurisdiction import current_group, official
from wilder_worlds_core.object_graph import Graph
from wilder_worlds_core.services import history_beginning
from . import encounters, mentorship, spirit_loss

KEY = "ww_clan_intrigue"


def label(game, group):
    clan = groups(game.clan).get(group)
    mentorship.require(clan is not None, "The Clan is no longer available")
    return str(clan.name).removesuffix("Clan") + "Clan"


def read(owner, game):
    rows = [(cat.history.beginning or {}).get(KEY) for cat in owner.all_cats_list]
    rows = [row for row in rows if row is not None]
    if not rows:
        return dict(
            schema=1, revision=0, processed_moon=None, last_raid={}, territory={}
        )
    for row in rows:
        mentorship.require(
            isinstance(row, dict)
            and row.get("schema") == 1
            and type(row.get("revision")) is int
            and row["revision"] > 0
            and (
                row.get("processed_moon") is None
                or type(row["processed_moon"]) is int
                and 0 <= row["processed_moon"] <= game.clan.age
            )
            and isinstance(row.get("last_raid"), dict)
            and isinstance(row.get("territory"), dict),
            "The saved Clan raid history needs review",
        )
        for group, moon in row["last_raid"].items():
            mentorship.require(
                isinstance(group, str)
                and type(moon) is int
                and 0 <= moon <= game.clan.age,
                "The saved Clan raid dates need review",
            )
        for pair, plots in row["territory"].items():
            parts = pair.split("|")
            mentorship.require(
                len(parts) == 2
                and parts[0] < parts[1]
                and type(plots) is int
                and -3 <= plots <= 3,
                "The saved hunting boundaries need review",
            )
    newest = max(rows, key=lambda row: row["revision"])
    mentorship.require(
        all(row == newest for row in rows if row["revision"] == newest["revision"]),
        "The saved Clan raid records disagree",
    )
    return deepcopy(newest)


def _anchors(owner, game):
    anchors = [game.clan.your_cat, game.clan.instructor]
    anchors += [
        official(owner, game.clan, group, "leader") for group in groups(game.clan)
    ]
    return {cat.ID: cat for cat in anchors if cat is not None}.values()


def write(state, owner, game):
    state["revision"] += 1
    for cat in _anchors(owner, game):
        history_beginning(cat)[KEY] = deepcopy(state)


def emit(owner, game, cats, kind, text, details, *, record=None):
    from scripts.event_class import Single_Event
    from wilder_worlds_core.life_events import brook_record_life

    cats = list({cat.ID: cat for cat in cats if cat is not None}.values())
    group = details["clan_group"]
    (record or brook_record_life)(
        cats, game.clan.age, label(game, group), kind, text, details
    )
    if current_group(game.clan.your_cat, game.clan) in (
        group,
        details.get("opponent_group"),
    ):
        game.cur_events_list.append(
            Single_Event(text, ["other_clans", "relation"], [cat.ID for cat in cats])
        )


@contextmanager
def atomic(owner, game, rng, *, history_only=False):

    from scripts.cat_relations.inheritance import Inheritance
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    encounters.ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    cats = mentorship.population(owner)
    graph = Graph()
    if history_only:
        # Closing the moon replaces one entry per keeper. Preserve the old
        # entry and a possible None beginning, without copying every bond.
        for cat in _anchors(owner, game):
            graph.shallow(vars(cat.history))
            graph.shallow(cat.history.beginning)
    else:
        for value in [
            game,
            game.clan,
            *game.clan.all_other_clans,
            *cats,
            *(cat.history for cat in cats),
            *(cat.status for cat in cats),
            *(cat.name for cat in cats),
            *Inheritance.all_inheritances.values(),
            *(rel for cat in cats for rel in cat.relationships.values()),
            getattr(game.clan, "freshkill_pile", None),
        ]:
            graph.object(value)
    for name in ("all_cats", "all_cats_list", "outside_cats", "ordered_cat_list"):
        graph.visit(getattr(owner, name))
    graph.visit(Inheritance.all_inheritances)
    caches = {
        name: getattr(owner, name)
        for name in ("_living_clan_cache", "_living_clan_cache_len")
    }
    for value in caches.values():
        graph.visit(value)
    context = spirit_loss.frame(game)
    stream, native, saved = (
        rng.getstate(),
        random.getstate(),
        switch_get_value(Switch.saved_clan),
    )
    setattr(game, encounters.BUSY, True)
    try:
        yield
        mentorship.require(
            spirit_loss.frame(game) == context, "The Clan raid context changed"
        )
        mentorship.require(
            tuple(owner.all_cats_list) == cats, "A Clan raid must use existing cats"
        )
        switch_set_value(Switch.saved_clan, False)
    except BaseException:
        graph.restore()
        for name, value in caches.items():
            setattr(owner, name, value)
        rng.setstate(stream)
        random.setstate(native)
        switch_set_value(Switch.saved_clan, saved)
        raise
    finally:
        if hasattr(game, encounters.BUSY):
            delattr(game, encounters.BUSY)
