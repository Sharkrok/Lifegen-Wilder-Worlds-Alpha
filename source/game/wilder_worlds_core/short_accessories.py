from contextlib import nullcontext
from functools import wraps
from html import escape
import random

from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .object_graph import Graph
from .sneaking import history, present
from .twoleg_food import tick

RECEIPT = "ww_short_accessory_receipt"


def identifier(event, game):
    return f"short_accessory|{tick(game)}|{event.main_cat.ID}|{event.event_id}"


def record(event, displayed, owner, game):
    from scripts.events_module.text_adjust import event_text_adjust

    cat = event.main_cat
    item, added = event._ww_short_accessory_award
    source_group = current_group(cat, game.clan)
    from .collar_reprimands import finish as collar_reprimand

    collar = collar_reprimand(event, displayed, owner, game, item)
    label = event_text_adjust(owner, "acc_singular", main_cat=cat)
    name, label = escape(str(cat.name)), escape(str(label))
    text = (
        f"Added to {name}'s inventory: {label}."
        if added
        else f"{name} already has {label} in their inventory."
    )
    key = identifier(event, game)
    people = [
        cat,
        *(owner.all_cats[i] for i in displayed.cats_involved if i in owner.all_cats),
    ]
    details = dict(
        event=event.event_id,
        accessory=item,
        owner=cat.ID,
        added_to_inventory=added,
        ww_tick=tick(game),
        clan_group=source_group,
    )
    from .gift_participants import account_details

    details.update(account_details(event))
    from .accessory_talk import gift_reaction, gift_effect

    giver = gift_giver(event)
    if giver is not None and added:
        reaction = gift_reaction(giver, cat, item, game.clan.your_cat)
        gift_effect(giver, cat, reaction)
        details.update(giver=giver.ID, recipient=cat.ID, preference=reaction)
    if collar is not None:
        details["collar_reprimand"] = collar
    from .clan_relations import groups

    source_clan = groups(game.clan).get(source_group, game.clan)
    brook_record_life(
        people,
        tick(game) // 4,
        source_clan.name,
        "Accessory received",
        displayed.text + " " + text,
        details,
        key=key,
    )
    displayed._ww_event_unknown_fields = {
        **getattr(displayed, "_ww_event_unknown_fields", {}),
        RECEIPT: key,
    }
    displayed.text = displayed.text.rstrip() + "\n\n" + text


def gift_giver(event):
    from .close_gifts import SHORT_SCENES
    from .gift_participants import DONOR

    return getattr(event, DONOR, None) or (event.random_cat if event.event_id in SHORT_SCENES else None)


def install(owner, game, cats):
    if owner.__dict__.get("_ww_short_accessories", False):
        return
    native, native_accessory = owner.execute_event, owner.handle_accessories

    @wraps(native_accessory)
    def accessory(self):
        before = self.main_cat.pelt.accessory
        original = self.new_accessory
        giver = gift_giver(self)
        from .accessory_talk import familiar, gift_pool

        try:
            if giver is not None and giver is not game.clan.your_cat and familiar(giver, self.main_cat):
                from scripts.cat.pelts import Pelt
                from scripts.game_structure.game.settings import game_setting_get

                categories = Pelt.lifegen_acc_categories if game_setting_get("lifegen_sprite_changes") else Pelt.clangen_acc_categories
                candidates = [item for entry in original for item in categories.get(entry, (entry,))]
                self.new_accessory = gift_pool(giver, self.main_cat, candidates, game.clan.your_cat)
            result = native_accessory(self)
        finally:
            self.new_accessory = original
        if result is not False and self.main_cat.pelt.accessory != before:
            item = self.main_cat.pelt.accessory[-1]
            added = item not in self.main_cat.pelt.inventory
            if added:
                self.main_cat.pelt.inventory.append(item)
            self._ww_short_accessory_award = item, added
        return result

    @wraps(native)
    def execute(self, other_clan=None, *, injury_residence=None):
        if not self.new_accessory:
            return native(self, other_clan, injury_residence=injury_residence)
        cat = self.main_cat
        group = current_group(cat, game.clan)
        if not present(cat, cats, game) or any(
            row.get("key") == identifier(self, game)
            for row in history(cat).get("brook_life_events", ())
        ):
            return None
        if injury_residence is None and group != "1":
            from .clan_relations import groups
            from .resident_injuries import Residence

            injury_residence = Residence(game, cats, group, groups(game.clan))
        if injury_residence is not None and (
            injury_residence.game is not game or injury_residence.group != group
        ):
            return None
        from scripts.game_structure.game.switches import (
            Switch,
            switch_get_value,
            switch_set_value,
        )

        graph = Graph()
        graph.object(self)
        graph.object(game.clan)
        graph.visit(game.cur_events_list)
        graph.visit(game.herb_events_list)
        for resource in (
            getattr(game.clan, "freshkill_pile", None),
            getattr(game.clan, "herb_supply", None),
            *getattr(game.clan, "all_other_clans", ()),
        ):
            graph.object(resource)
        for person in cats.all_cats.values():
            for value in (
                person,
                person.status,
                person.history,
                person.pelt,
                person.name,
                *person.relationships.values(),
            ):
                graph.object(value)
        stream, saved = random.getstate(), switch_get_value(Switch.saved_clan)
        context = nullcontext()
        if self.new_cat_attributes:
            from .population_transaction import creating

            context = creating(cats, game, random)
        try:
            with context:
                self._ww_short_accessory_award = None
                before = {id(row) for row in game.cur_events_list}
                result = native(self, other_clan, injury_residence=injury_residence)
                produced = [
                    row for row in game.cur_events_list if id(row) not in before
                ]
                if produced and self._ww_short_accessory_award is not None:
                    record(self, produced[0], cats, game)
                    switch_set_value(Switch.saved_clan, False)
                return result
        except BaseException:
            graph.restore()
            random.setstate(stream)
            switch_set_value(Switch.saved_clan, saved)
            raise

    owner.handle_accessories = accessory
    owner.execute_event = execute
    owner._ww_short_accessories = True
