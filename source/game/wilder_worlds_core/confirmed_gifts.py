from collections import Counter
from functools import wraps
import random

from .life_events import brook_record_life
from .object_graph import Graph


def install(screen_class, game):
    if screen_class.__dict__.get("_ww_confirmed_gift_accounts", False):
        return
    native = screen_class.gift_acc

    @wraps(native)
    def give(screen, *args, **kwargs):
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )

        giver, recipient = game.clan.your_cat, screen.selected_cat
        item = screen.selected_accessory
        if giver is None or recipient is None or not isinstance(item, str):
            return native(screen, *args, **kwargs)
        state = getattr(game.clan, "_ww_journal", None)
        previous = (
            set(state.records) if state is not None and not state.error else set()
        )
        before = Counter(giver.pelt.inventory), Counter(recipient.pelt.inventory)
        graph = Graph()
        graph.object(game.clan)
        graph.object(state)
        graph.object(screen)
        for cat in (giver, recipient):
            graph.object(cat)
            graph.object(cat.pelt)
            graph.object(cat.history)
            graph.visit(getattr(cat, "relationships", {}))
            for relation in getattr(cat, "relationships", {}).values():
                graph.object(relation)
        stream, saved = random.getstate(), switch_get_value(Switch.saved_clan)
        try:
            result = native(screen, *args, **kwargs)
            finish = getattr(screen, "_ww_complete_gift_effects", None)
            effects = finish(result, before) if callable(finish) else None
            transferred = (
                before[0][item] - Counter(giver.pelt.inventory)[item] == 1
                and Counter(recipient.pelt.inventory)[item] - before[1][item] == 1
            )
            if not transferred:
                if effects is not None:
                    switch_set_value(Switch.saved_clan, False)
                return result
            state = getattr(game.clan, "_ww_journal", None)
            if state is not None and not state.error:
                actual = dict(
                    action="gift",
                    giver=str(giver.ID),
                    recipient=str(recipient.ID),
                    item=item,
                )
                rows = [
                    row
                    for uid, row in state.records.items()
                    if uid not in previous
                    and "gift_exchange" in row.get("types", ())
                    and row.get("interaction") == actual
                ]
                if len(rows) == 1:
                    row = rows[0]
                    from .clan_relations import groups

                    home = groups(game.clan).get(str(giver.status.group_ID), game.clan)
                    details = dict(
                        giver=str(giver.ID),
                        recipient=str(recipient.ID),
                        accessory=item,
                        confirmed_gift=row["uid"],
                    )
                    if effects is not None:
                        details["relationship_changes"] = effects["changes"]
                    brook_record_life(
                        [giver, recipient],
                        row["moon"],
                        home.name,
                        "Gift exchange",
                        row["text"],
                        details,
                        key="gift_exchange|" + row["uid"],
                        recipients=[str(giver.ID), str(recipient.ID)],
                        observers=[str(giver.ID), str(recipient.ID)],
                    )
            switch_set_value(Switch.saved_clan, False)
            return result
        except BaseException:
            graph.restore()
            random.setstate(stream)
            switch_set_value(Switch.saved_clan, saved)
            raise

    screen_class.gift_acc = give
    screen_class._ww_confirmed_gift_accounts = True
