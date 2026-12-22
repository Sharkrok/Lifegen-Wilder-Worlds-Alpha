from copy import deepcopy
from functools import wraps
from html import escape, unescape
import random
from types import SimpleNamespace

from . import outsider_greetings as greetings, twoleg_food as shared
from .hearing_jurisdiction import current_group, member
from .sneaking import history, present
from . import prey_sharing

KEY = "ww_outsider_encounters"
EVENT_KEY = "ww_outsider_encounter_receipt"


BLOCKED_PLAY = frozenset(("multi_misc_any_scandalous_kittypet3",))
EVENTS = {
    prey_sharing.EVENT: ("kittypet", "{a} shares prey with {b}, a kittypet."),
    "multi_misc_any_scandalous_kittypet3": (
        "kittypet",
        "{a} plays with {b}, a kittypet, beyond the border.",
    ),
    "multi_misc_any_scandalous_kittypet4": (
        "kittypet",
        "{a} chases {b}, a kittypet, off the territory.",
    ),
    "multi_misc_any_scandalous_kittypet5": (
        "kittypet",
        "{a} has a serious conversation with {b}, a kittypet.",
    ),
    "gen_misc_any_scandalous_loner1": (
        "loner",
        "{a} argues with {b}, a loner. Their exchange nearly becomes a fight.",
    ),
    "gen_misc_any_scandalous_loner3": (
        "loner",
        "{a} talks calmly with {b}, a loner, before they go their separate ways.",
    ),
    "gen_misc_any_scandalous_rogue3": (
        "rogue",
        "{a} chases {b}, a rogue, off the territory.",
    ),
    "gen_misc_any_medicinecatscandolous2": (
        "loner",
        "{a} talks with {b}, a traveling loner healer, at the border.",
    ),
}


def allowed(event):
    return event.event_id not in BLOCKED_PLAY


def ledger(cat):
    book = history(cat)
    if book is None:
        return None
    value = book.get(KEY, dict(schema=1, encounters={}))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("encounters"), dict)
    ):
        return None
    for key, row in value["encounters"].items():
        if (
            not isinstance(row, dict)
            or row.get("id") != key
            or row.get("event") not in EVENTS
            or row.get("status") not in ("pending", "kept", "reported")
            or any(
                not isinstance(row.get(field), str)
                for field in ("actor", "partner", "witness", "group", "text", "opening")
            )
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or not isinstance(row.get("communal"), list)
            or row.get("event") == prey_sharing.EVENT
            and not prey_sharing.valid(row)
        ):
            return None
    return value


def pending(game, owner):
    witness = game.clan.your_cat
    book = ledger(witness) if present(witness, owner, game) else None
    if book is not None:
        for row in sorted(
            book["encounters"].values(), key=lambda r: (r["tick"], r["id"])
        ):
            actor = owner.all_cats.get(row["actor"])
            if (
                row["status"] == "pending"
                and row["witness"] == witness.ID
                and row["tick"] <= shared.tick(game)
                and present(actor, owner, game)
                and row["partner"] in owner.all_cats
                and current_group(witness, game.clan)
                == row["group"]
                == current_group(actor, game.clan)
            ):
                return row, actor
    return None


def observers(actor, partner, owner, game):
    return [
        cat
        for cat in shared.witnesses(actor, owner, game)
        if cat is not partner and ledger(cat) is not None
    ]


def prepare(event, owner, game):

    partner = (
        event.new_cats[0][0]
        if len(event.new_cats) == 1 and len(event.new_cats[0]) == 1
        else None
    )
    kind, template = EVENTS[event.event_id]
    if (
        not greetings.available(partner, owner, game)
        or not greetings.nearby_outsider(
            partner, current_group(event.main_cat, game.clan), kind
        )
    ):
        raise Unavailable()
    actor = event.main_cat
    communal = [
        deepcopy(block)
        for block in event.relationships
        if "clan" in block.get("cats_from", ())
    ]
    direct = [
        deepcopy(block)
        for block in event.relationships
        if "clan" not in block.get("cats_from", ())
    ]
    pool = observers(actor, partner, owner, game) if communal else []
    witness = random.choice(pool) if pool else None
    opening = template.format(a=escape(str(actor.name)), b=escape(str(partner.name)))
    if witness is not None:
        opening = f"{escape(str(witness.name))} comes across the encounter. " + opening
        if event.event_id == "multi_misc_any_scandalous_kittypet5":
            opening += f" {escape(str(partner.name))} runs away when {escape(str(witness.name))} approaches."
    for block in direct:
        block["log"] = {"cats_from": opening}
    event.relationships = direct
    event.text = opening
    event._ww_outsider_encounter = dict(
        id=f"outside_encounter|{shared.tick(game)}|{actor.ID}|{event.event_id}",
        event=event.event_id,
        actor=actor.ID,
        partner=partner.ID,
        witness=witness.ID if witness else None,
        group=current_group(actor, game.clan),
        tick=shared.tick(game),
        opening=opening,
        status="pending" if witness else "unwitnessed",
        text=opening,
        communal=communal,
    )
    if event.event_id == prey_sharing.EVENT:
        prey_sharing.prepare(event, event._ww_outsider_encounter, owner, game)


def remember(row, owner, game):
    from .life_events import brook_record_life

    cats = [
        owner.all_cats[i]
        for i in (row["actor"], row["partner"], row["witness"])
        if i is not None
    ]
    for cat in cats:
        existing = next(
            (
                e
                for e in (history(cat) or {}).get("brook_life_events", ())
                if e.get("key") == row["id"]
            ),
            None,
        )
        if existing is not None:
            existing["text"], existing["details"] = row["text"], deepcopy(row)
    from .clan_relations import groups

    clan = groups(game.clan).get(row["group"])
    if clan is None:
        raise ValueError("The encounter lost its actual Clan.")
    brook_record_life(
        cats,
        row["tick"] // 4,
        clan.name,
        "Outsider encounter",
        row["text"],
        row,
        key=row["id"],
    )


def resolve(row, actor, partner, witness, owner, game, report):
    if row["event"] == prey_sharing.EVENT:
        return prey_sharing.resolve(row, actor, partner, witness, owner, game, report)
    row.update(status="reported" if report else "kept", decision_tick=shared.tick(game))
    name = escape(str(witness.name))
    row["text"] = row["opening"] + (
        f" {name} tells the Clan what happened."
        if report
        else f" {name} keeps the encounter to themself."
    )
    if report:
        from scripts.events_module.consequences import unpack_rel_block

        blocks = deepcopy(row["communal"])
        for block in blocks:
            block["log"] = {"cats_from": row["text"]}
        scene = SimpleNamespace(main_cat=actor, random_cat=None, new_cats=[[partner]])
        audience = [
            cat
            for cat in owner.all_cats.values()
            if member(cat, row["group"]) and present(cat, owner, game)
        ]
        row["audience"] = [cat.ID for cat in audience]
        changes = unpack_rel_block(owner, blocks, scene, clan_members=audience)
        row["changes"] = {
            getattr(cat, "ID", str(cat)): text for cat, text in changes.items()
        }
    elif any(block["amount"] < 0 for block in row["communal"]):
        row["changes"] = {
            f"{a.ID}|{b.ID}": shared._change(
                a, b, (("like", 3), ("trust", 3)), row["text"]
            )
            for cat in (actor, partner)
            for a, b in ((cat, witness), (witness, cat))
        }
    else:
        row["changes"] = {}
    remember(row, owner, game)


def finish(event, displayed, owner, game):
    if event.event_id == prey_sharing.EVENT:
        return prey_sharing.finish(event, displayed, owner, game)
    row = event._ww_outsider_encounter
    actor, partner = owner.all_cats[row["actor"]], owner.all_cats[row["partner"]]
    witness = owner.all_cats.get(row["witness"])
    if witness is not None:
        saved = ledger(witness)
        if saved is None:
            raise Unavailable()
        witness.history.beginning = history(witness) or {}
        witness.history.beginning.setdefault(KEY, deepcopy(saved))["encounters"][
            row["id"]
        ] = row
        row["text"] += (
            f" {escape(str(witness.name))} has yet to decide whether to tell the Clan."
        )
        if witness is not game.clan.your_cat:
            close = any(
                getattr(witness.relationships.get(cat.ID), "like", 0) >= 60
                for cat in (actor, partner)
            )
            relative = any(
                greetings.family(witness, cat, owner) for cat in (actor, partner)
            )
            resolve(
                row,
                actor,
                partner,
                witness,
                owner,
                game,
                random.random() >= (0.95 if relative else 0.75 if close else 0.35),
            )
        if witness.ID not in displayed.cats_involved:
            displayed.cats_involved.append(witness.ID)
    row["extra"] = event.additional_event_text
    remember(row, owner, game)
    displayed.text = row["text"] + (" " + row["extra"] if row["extra"] else "")
    displayed._ww_event_unknown_fields = {
        **getattr(displayed, "_ww_event_unknown_fields", {}),
        EVENT_KEY: row["id"],
    }
    limit_audience(displayed, row, game)


def limit_audience(displayed, row, game):
    viewer = game.clan.your_cat
    if viewer.ID not in (row["actor"], row["partner"], row.get("witness")) and not (
        row["status"] == "reported" and viewer.ID in row.get("audience", ())
    ):
        game.cur_events_list[:] = [
            event for event in game.cur_events_list if event is not displayed
        ]


def answer(game, owner, *, clan, witness, identifier, report):
    if (
        type(report) is not bool
        or game.clan is not clan
        or game.clan.your_cat is not witness
    ):
        return False
    current = pending(game, owner)
    if current is None or current[0]["id"] != identifier:
        return False
    row, actor = current
    if row["event"] == prey_sharing.EVENT:
        return prey_sharing.answer(game, owner, row, actor, report=report)
    partner = owner.all_cats[row["partner"]]
    old = next(
        (
            e
            for e in game.cur_events_list
            if getattr(e, "_ww_event_unknown_fields", {}).get(EVENT_KEY) == identifier
        ),
        None,
    )
    from .object_graph import Graph
    from .remembrance import replace_short_narrative

    notice_state = Graph()
    if old is not None:
        notice_state.object(old)
    old_text = old.text if old is not None else None

    def commit():
        resolve(row, actor, partner, witness, owner, game, report)
        text = row["text"] + (" " + row.get("extra", "") if row.get("extra") else "")
        if old is not None:
            replace_short_narrative(old, text)
        else:
            from scripts.event_class import Single_Event

            displayed = Single_Event(
                text, ["relation", "misc"], [actor.ID, partner.ID, witness.ID]
            )
            displayed._ww_event_unknown_fields = {EVENT_KEY: identifier}
            game.cur_events_list.append(displayed)
        return True

    from .accessory_milestones import atomic

    try:
        return atomic(game, list(owner.all_cats.values()), commit)
    except BaseException:
        notice_state.restore()
        if old is not None:
            old.text = old_text
        raise


def question(row, actor):
    if row["event"] == prey_sharing.EVENT:
        return prey_sharing.question(row, actor)
    return (
        unescape(row["opening"])
        + "\n\nWill you keep the encounter quiet or tell the Clan what happened?"
    )


def button_labels(row):
    return (
        prey_sharing.button_labels(row)
        if row["event"] == prey_sharing.EVENT
        else ("Keep quiet", "Report to Clan")
    )


def refresh(screen, game, *, force=False):
    import sys
    from .twoleg_food_ui import refresh as show

    return show(
        screen,
        game,
        force=force,
        backend=sys.modules[__name__],
        attribute="outsider",
        question=question,
    )


class Unavailable(Exception):
    pass


def install(owner, game, cats):
    if owner.__dict__.get("_ww_outsider_encounters", False):
        return
    native, native_cats = owner.execute_event, owner.handle_new_cats

    @wraps(native_cats)
    def cast(self, *args, **kwargs):
        if not allowed(self):
            return None
        chosen = (
            prey_sharing.partner(self, cats, game)
            if self.event_id == prey_sharing.EVENT
            else None
        )
        if chosen is None:
            result = native_cats(self, *args, **kwargs)
        else:
            if "misc" not in self.types:
                self.types.append("misc")
            self.new_cats.append([chosen])
            self.all_involved_cat_ids.append(chosen.ID)
            result = None
        if self.event_id in EVENTS:
            prepare(self, cats, game)
        return result

    @wraps(native)
    def execute(self, other_clan=None, *, injury_residence=None):
        if not allowed(self):
            return None
        if self.event_id not in EVENTS:
            return native(self, other_clan, injury_residence=injury_residence)
        actor = self.main_cat
        if self.event_id == prey_sharing.EVENT and not prey_sharing.available(
            actor, cats, game
        ):
            return None
        group = current_group(actor, game.clan)
        marker = (
            f"outside_encounter|{shared.tick(game)}|{actor.ID}|{self.event_id}"
            if actor
            else None
        )
        if not present(actor, cats, game) or any(
            e.get("key") == marker for e in history(actor).get("brook_life_events", ())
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
        from .population_transaction import creating
        from .resident_den_outsiders import FIELD

        clan = game.clan
        rep, had_records = clan.reputation, hasattr(clan, FIELD)
        local_rep = deepcopy(getattr(clan, FIELD, None))
        saved = switch_get_value(Switch.saved_clan)
        statuses = [
            (cat.status, deepcopy(vars(cat.status))) for cat in cats.all_cats.values()
        ]
        event_state = deepcopy(
            vars(self), {id(cat): cat for cat in cats.all_cats.values()}
        )
        original_relationships = self.relationships
        original_outsider = self.outsider
        prey_state = (
            prey_sharing.snapshot(self, cats, game)
            if self.event_id == prey_sharing.EVENT
            else None
        )
        try:
            with creating(cats, game, random):
                before = {id(row) for row in game.cur_events_list}
                result = native(self, other_clan, injury_residence=injury_residence)
                produced = [
                    row for row in game.cur_events_list if id(row) not in before
                ]
                if produced:
                    finish(self, produced[-1], cats, game)
                    switch_set_value(Switch.saved_clan, False)
                return result
        except BaseException as error:
            if prey_state is not None:
                prey_state.restore()
            for status, fields in statuses:
                vars(status).clear()
                vars(status).update(fields)
            clan.reputation = rep
            if had_records:
                setattr(clan, FIELD, local_rep)
            elif hasattr(clan, FIELD):
                delattr(clan, FIELD)
            vars(self).clear()
            vars(self).update(event_state)
            switch_set_value(Switch.saved_clan, saved)
            if not isinstance(error, Unavailable):
                raise
        finally:
            self.relationships = original_relationships
            self.outsider = original_outsider

    owner.handle_new_cats = cast
    owner.execute_event = execute
    owner._ww_outsider_encounters = True
