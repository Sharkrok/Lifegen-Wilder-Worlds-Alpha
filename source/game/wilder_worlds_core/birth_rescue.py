from copy import deepcopy
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from . import kit_care
from .population_transaction import creating
from .services import history_beginning

KEY = "ww_newborn_rescue"
SOURCE = "ww_player_birth_source"


def _create(owner, game):
    from scripts.cat.enums import CatRank, CatSocial
    from scripts.events_module.consequences import create_new_cat

    actor = game.clan.your_cat
    group = actor.status.group_ID
    clan = actor.status.group.is_any_clan_group()
    social = CatSocial.LONER if clan or group is None else actor.status.social
    rank = CatRank.ROGUE if social == CatSocial.ROGUE else CatRank.LONER
    (carer,) = create_new_cat(
        owner,
        moons=random.randint(24, 100),
        gender="female",
        original_social=social,
        original_group=None if clan else group,
        rank=rank,
        outside=True,
        backstory="loner1" if social == CatSocial.LONER else "rogue1",
    )
    carer.create_inheritance_new_cat()
    if clan:
        if group == "1":
            carer.add_to_clan()
        else:
            from .resident_den_outsiders import resident_clan, welcome

            welcome(carer, group, resident_clan(game.clan, group), game.clan, owner)
        carer.name.status = carer.status.rank
        carer.create_relationships_new_cat()
    return carer


def carer_for(kit, owner):

    row = (getattr(kit.history, "beginning", None) or {}).get(KEY)
    if row is None:
        return None
    if (
        not isinstance(row, dict)
        or row.get("schema") != 1
        or type(row.get("tick")) is not int
        or row["tick"] < 0
        or not isinstance(row.get("carer"), str)
        or not isinstance(row.get("kits"), list)
        or kit.ID not in row["kits"]
        or row.get("group") is not None
        and not isinstance(row["group"], str)
    ):
        raise ValueError(
            "The saved newborn rescue needs review. Its original record has been preserved."
        )
    return (
        owner.all_cats.get(row["carer"])
        if row["group"] == kit.status.group_ID
        else None
    )


def complete(owner, game, *, factory, change):

    actor = game.clan.your_cat
    beginning = history_beginning(actor)
    source = beginning.get(SOURCE)
    if (
        not isinstance(source, dict)
        or source.get("schema") != 1
        or not isinstance(source.get("kind"), str)
    ):
        raise ValueError("The newborn event is missing its actual birth source.")
    news = beginning["ww_litter_news"]
    kits = [owner.all_cats[i] for i in news["members"]]
    if (
        actor not in kits
        or any(
            kit.moons != 0 or kit.status.group_ID != actor.status.group_ID
            for kit in kits
        )
        or any(KEY in history_beginning(kit) for kit in kits)
    ):
        raise ValueError(
            "The initial newborn rescue cannot be repeated or applied to another litter."
        )
    selected = [row for row in kit_care.plans(owner, game) if row[0] in kits]
    needs_rescue = any(row["kind"] == "unavailable" for _, _, row, _ in selected)
    if not needs_rescue and source["kind"] != "birth_alone":
        return

    with creating(owner, game, random):
        if needs_rescue or any(row["kind"] == "communal" for _, _, row, _ in selected):
            away = kit_care.optional_callback(game, "native.camp.away_on_journey")
            carer = (_create(owner, game) if needs_rescue
                     else kit_care._backup(actor, owner.all_cats.values(), away))
            if (
                owner.all_cats.get(carer.ID) is not carer
                or carer.moons < 12
                or not kit_care.nearby(carer, actor)
            ):
                raise ValueError(
                    "The newborn rescuer did not arrive safely in the actual home."
                )
            row = dict(
                schema=1,
                tick=Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick,
                group=actor.status.group_ID,
                carer=carer.ID,
                kits=[kit.ID for kit in kits],
            )
            for kit in kits:
                history_beginning(kit)[KEY] = deepcopy(row)
            history_beginning(carer).setdefault(KEY, []).append(deepcopy(row))
        # The opening scene already shows this litter finding care.
        kit_care.advance(
            owner, game, factory=factory, change=change, introduced={kit.ID for kit in kits}
        )
        care = kit_care.read(actor)[-1]
        if care["kind"] == "unavailable":
            raise ValueError("The initial newborn still has no available care.")
        event = game.cur_events_list[0]
        if care["kind"] == "housefolk":
            text = (
                "Something soft brushes your cheek. Your housefolk tuck the blanket "
                "under your chin. Warm milk dribbles down your whiskers."
            )
            involved = [kit.ID for kit in kits]
        else:
            carer = owner.all_cats[care["carer"]]
            name = escape(str(carer.name))
            if needs_rescue:
                text = (
                    f"You mew until your throat hurts. A paw scuffs the ground nearby. "
                    f"“There you are.” {name} lifts you by the scruff. For a few heartbeats "
                    "your paws dangle in the air. Then there’s soft bedding under you "
                    "and a warm belly to press against."
                )
            else:
                text = (
                    f"The nest rocks as {name} climbs in. You nose your way through "
                    "soft fur until you find a warm spot. Your paws begin to knead."
                )
            involved = [carer.ID, *(kit.ID for kit in kits)]
        if len(kits) > 1:
            from .litter_news import joined_names

            siblings = joined_names(
                [escape(str(kit.name)) for kit in kits if kit is not actor]
            )
            if len(kits) == 2:
                text += f" Your littermate {siblings} squirms against your side."
            else:
                text += f" Your littermates are a warm heap beside you. {siblings} wriggle closer."

        event.text = text
        event.cats_involved = involved
        event._ww_event_unknown_fields = {
            **getattr(event, "_ww_event_unknown_fields", {}),
            KEY: dict(
                source=source["kind"],
                carer=care["carer"],
                kits=[kit.ID for kit in kits],
                kind=care["kind"],
                introduced=needs_rescue,
            ),
        }
