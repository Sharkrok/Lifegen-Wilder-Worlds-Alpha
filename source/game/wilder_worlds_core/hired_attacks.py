from functools import wraps
from html import escape
import random

from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .object_graph import Graph
from .sneaking import history, present
from .twoleg_food import tick

INJURED = "gen_misc_hitmanfailedmurder1"
DEFENDED = "gen_misc_hitmanfailedmurder2"
EVENTS = frozenset((INJURED, DEFENDED))
RECEIPT = "ww_hired_attack_receipt"


def identifier(event, game):
    return f"hired_attack|{tick(game)}|{event.main_cat.ID}|{event.random_cat.ID}|{event.event_id}"


def prepare(event, owner, game):
    rogue = (
        event.new_cats[0][0]
        if len(event.new_cats) == 1 and len(event.new_cats[0]) == 1
        else None
    )
    if (
        rogue is None
        or owner.all_cats.get(rogue.ID) is not rogue
        or rogue.dead
        or rogue.faded
        or not rogue.status.is_outsider
        or str(rogue.status.social) != "rogue"
    ):
        raise Unavailable()
    actor, victim = event.main_cat, event.random_cat
    a, r, v = (escape(str(cat.name)) for cat in (actor, rogue, victim))
    if event.event_id == INJURED:
        attack = (
            f"{v} reports that {r}, a rogue, singled them out during a patrol. "
            f"{v} was bitten before the patrol drove {r} away."
        )
    else:
        attack = (
            f"{v} reports that {r}, a rogue, attacked them during a patrol. "
            f"Fighting for their life, {v} killed {r} in self-defense."
        )
        event.dead_cat_objects.append(rogue)
    contract = f"{a} hired {r} to kill {v}, but {v} survived the attempt."
    event._ww_hired_attack = dict(
        id=identifier(event, game),
        actor=actor.ID,
        attacker=rogue.ID,
        victim=victim.ID,
        group=current_group(victim, game.clan),
        tick=tick(game),
        event=event.event_id,
        kind="attempt",
        contract=contract,
        account=attack,
        hiring_known_to=[actor.ID, rogue.ID],
        hiring_public=False,
        bite_before="cat bite" in victim.injuries,
    )
    event.text = (
        contract + " " + attack if game.clan.your_cat in (actor, rogue) else attack
    )

    if event.event_id == DEFENDED:
        event.relationships = [
            *event.relationships,
            dict(
                cats_from=["r_c"],
                cats_to=["n_c:0"],
                mutual=False,
                values=["like"],
                amount=-20,
                log={"cats_from": attack},
            ),
        ]


def finish(event, displayed, owner, game):
    row = event._ww_hired_attack
    actor, rogue, victim = (
        owner.all_cats[row[key]] for key in ("actor", "attacker", "victim")
    )
    if event.event_id == DEFENDED:
        if not rogue.dead:
            raise ValueError(
                "The self-defense outcome did not resolve the actual attacker death"
            )
        rogue.history.add_death(
            "m_c died after attacking r_c, who fought back in self-defense.",
            other_cat=victim,
        )
    elif not row["bite_before"] and "cat bite" in victim.injuries:
        victim.history.add_possible_history(
            "cat bite",
            scar_text="m_c was scarred after being attacked by r_c.",
            death_text="m_c died in the aftermath of an attack by r_c.",
            other_cat=rogue,
        )
    private = dict(row, major_life_event=True)
    brook_record_life(
        [actor, rogue, victim],
        row["tick"] // 4,
        game.clan.name,
        "Private hired attack",
        row["contract"],
        private,
        key=row["id"],
        recipients=(actor.ID, rogue.ID),
    )
    public = dict(
        event=event.event_id,
        attacker=rogue.ID,
        victim=victim.ID,
        tick=row["tick"],
        group=row["group"],
        source="victim_account",
        major_life_event=True,
    )
    listeners = [victim, rogue]
    player = game.clan.your_cat
    if current_group(player, game.clan) == row["group"] and player not in listeners:
        listeners.append(player)
    brook_record_life(
        listeners,
        row["tick"] // 4,
        game.clan.name,
        "Survived rogue attack",
        row["account"],
        public,
        key=row["id"] + "|victim_account",
    )

    displayed.cats_involved[:] = [victim.ID, rogue.ID]
    if player in (actor, rogue) and actor.ID not in displayed.cats_involved:
        displayed.cats_involved.append(actor.ID)
    displayed._ww_event_unknown_fields = {
        **getattr(displayed, "_ww_event_unknown_fields", {}),
        RECEIPT: row["id"],
    }


class Unavailable(Exception):
    pass


def install(owner, game, cats):
    if owner.__dict__.get("_ww_hired_attacks", False):
        return
    native, native_cats = owner.execute_event, owner.handle_new_cats

    @wraps(native_cats)
    def cast(self, *args, **kwargs):
        result = native_cats(self, *args, **kwargs)
        if self.event_id in EVENTS:
            prepare(self, cats, game)
        return result

    @wraps(native)
    def execute(self, other_clan=None, *, injury_residence=None):
        if self.event_id not in EVENTS:
            return native(self, other_clan, injury_residence=injury_residence)
        actor, victim = self.main_cat, self.random_cat
        group = current_group(actor, game.clan)
        if (
            actor is victim
            or not present(actor, cats, game)
            or not present(victim, cats, game)
            or current_group(victim, game.clan) != group
            or any(
                row.get("key") == identifier(self, game)
                for row in history(actor).get("brook_life_events", ())
            )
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

        graph = Graph()
        graph.object(self)
        graph.object(game.clan)
        for cat in cats.all_cats.values():
            for value in (
                cat,
                cat.status,
                cat.history,
                cat.personality,
                cat.inheritance,
                *cat.relationships.values(),
            ):
                graph.object(value)
        flag = switch_get_value(Switch.saved_clan)
        attributes, relationships = self.new_cat_attributes, self.relationships

        self.new_cat_attributes = [
            [tag for tag in block if tag != "dead"] for block in attributes
        ]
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
            graph.restore()
            switch_set_value(Switch.saved_clan, flag)
            if not isinstance(error, Unavailable):
                raise
        finally:
            self.new_cat_attributes, self.relationships = attributes, relationships

    owner.handle_new_cats = cast
    owner.execute_event = execute
    owner._ww_hired_attacks = True
