from copy import deepcopy
from functools import wraps
import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group
from .object_graph import Graph
from .sneaking import present

KEY = "ww_shared_adventures"
CONTEXT = "_ww_shared_adventure_context"
SCENES = frozenset(
    (
        "gen_misc_any_kitkit1",
        "gen_misc_multi_kitkit1",
        "gen_misc_any_apprentice1",
        "gen_misc_any_apprentice2",
        "gen_misc_any_apprentice3",
        "gen_misc_any_apprentice4",
        "multi_misc_multi_apprentice2",
        "dst_misc_any_apprentice1",
        "dst_misc_any_apprentice3",
    )
)
KITS = frozenset(("gen_misc_any_kitkit1", "gen_misc_multi_kitkit1"))
MESSAGE = "Their shared adventure brings them closer as friends."
GAINS = {"like": 5, "trust": 3, "comfort": 2}


def ledger(cat):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return None
    value = (beginning or {}).get(KEY, dict(schema=1, receipts={}))
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("receipts"), dict)
    ):
        return None
    return value


def context(event, owner, game):
    first, second = event.main_cat, event.random_cat
    if (
        first is second
        or not present(first, owner, game)
        or not present(second, owner, game)
        or current_group(first, game.clan) != current_group(second, game.clan)
    ):
        return None
    if event.event_id in KITS:
        if any(
            not 0 < cat.moons < 6 or str(cat.status.rank) != "kitten"
            for cat in (first, second)
        ):
            return None
    elif any(not 6 <= cat.moons < 12 for cat in (first, second)):
        return None
    if event.event_id == "gen_misc_any_apprentice4" and any(
        str(cat.status.rank) != "apprentice" for cat in (first, second)
    ):
        return None

    if any(
        getattr(event, field, None)
        for field in (
            "injury",
            "new_cat_attributes",
            "new_accessory",
            "new_gender",
            "outsider",
            "other_clan",
            "supplies",
            "future_event",
        )
    ):
        return None
    if any((getattr(event, role, None) or {}).get("dies") for role in ("m_c", "r_c")):
        return None
    tick = Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick
    cats = sorted((first.ID, second.ID))
    key = f"{tick}|{event.event_id}|" + "|".join(cats)
    books = [ledger(cat) for cat in (first, second)]
    if any(book is None for book in books):
        return None

    if any(key in book["receipts"] for book in books):
        return None
    return dict(
        clan=game.clan,
        tick=tick,
        group=current_group(first, game.clan),
        first=first,
        second=second,
        key=key,
        cats=cats,
        applied=False,
    )


def finish(event, published, owner, game):
    active = getattr(event, CONTEXT, None)
    if active is None or active["applied"]:
        return
    first, second = active["first"], active["second"]
    current = context(event, owner, game)
    if (
        current is None
        or any(
            current[field] != active[field]
            for field in ("clan", "tick", "group", "key")
        )
        or event.main_cat is not first
        or event.random_cat is not second
        or not {first.ID, second.ID} <= set(published.cats_involved)
    ):
        raise ValueError("The shared outing participants or occurrence changed.")
    changes = {}
    for actor, partner in ((first, second), (second, first)):
        relation = actor.relationships.get(partner.ID)
        if relation is None:
            actor.create_one_relationship(partner)
            relation = actor.relationships[partner.ID]
        actual = changes[actor.ID] = {}
        for field, amount in GAINS.items():
            before = getattr(relation, field)
            setattr(relation, field, min(100, before + amount))
            actual[field] = getattr(relation, field) - before
        relation.log.append(
            f"{first.name} and {second.name} grow closer after their shared outing."
        )
    published.text = str(published.text).rstrip() + " " + MESSAGE
    published._ww_event_unknown_fields = {
        **getattr(published, "_ww_event_unknown_fields", {}),
        KEY: active["key"],
    }
    row = dict(
        event=event.event_id,
        tick=active["tick"],
        cats=active["cats"],
        group=active["group"],
        changes=changes,
    )
    for cat in (first, second):
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning.setdefault(KEY, deepcopy(ledger(cat)))["receipts"][
            active["key"]
        ] = deepcopy(row)
    active["applied"] = True


def install(owner, game, cats):
    if owner.__dict__.get("_ww_shared_adventures", False):
        return
    native = owner.execute_event

    @wraps(native)
    def execute(self, *args, **kwargs):
        if self.event_id not in SCENES:
            return native(self, *args, **kwargs)
        if getattr(self, CONTEXT, None) is not None:
            raise ValueError("A shared outing is already resolving.")
        active = context(self, cats, game)
        if active is None:
            return None
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )

        graph = Graph()
        graph.object(self)
        graph.object(game.clan)
        for cat in cats.all_cats.values():
            graph.object(cat)
            graph.object(cat.history)
            for relation in cat.relationships.values():
                graph.object(relation)
        feed, herbs = game.cur_events_list, game.herb_events_list
        graph.visit(feed)
        graph.visit(herbs)
        flag, rng = switch_get_value(Switch.saved_clan), random.getstate()
        setattr(self, CONTEXT, active)
        try:
            result = native(self, *args, **kwargs)
            if active["applied"]:
                switch_set_value(Switch.saved_clan, False)
            return result
        except BaseException:
            graph.restore()
            game.cur_events_list, game.herb_events_list = feed, herbs
            random.setstate(rng)
            switch_set_value(Switch.saved_clan, flag)
            raise
        finally:
            self.__dict__.pop(CONTEXT, None)

    owner.execute_event = execute
    owner._ww_shared_adventures = True
