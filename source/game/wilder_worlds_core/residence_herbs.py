from collections import defaultdict
from copy import deepcopy
from functools import wraps
from contextlib import contextmanager, nullcontext
import json

from .residence_resources import (
    CLAN_GROUPS,
    HerbLog,
    PREFIX,
    JOURNEY_PREFIX,
    key,
    reviewed,
    patrol_scope,
    resource_scope,
)


def home_focus(function, game=None):

    @wraps(function)
    def focus(*args, **kwargs):
        with resource_scope(game, dict(category="clangen")):
            return function(*args, **kwargs)

    return focus


def rollover(stock, definitions):

    storage, collected = deepcopy(stock["storage"]), deepcopy(stock["collected"])
    for name in storage.keys() | collected.keys():
        if name not in definitions:
            raise ValueError("Stored residence herb definition needs review.")
        expiration = definitions[name].expiration
        if type(expiration) is not int or expiration < 1:
            raise ValueError("Stored residence herb expiration needs review.")
        storage.setdefault(name, []).insert(0, collected.get(name, 0))

        if storage[name] and storage[name][-1] == 0:
            storage[name].pop()
        if len(storage[name]) > expiration:
            storage[name].pop()
    return dict(storage=storage, collected={})


@contextmanager
def presentation(game, supply, visible):

    if visible:
        yield
        return
    events = getattr(game, "herb_events_list", None)
    saved = [
        (target, name, getattr(target, name))
        for target, name in (
            (game, "herb_events_list"),
            (supply, "log"),
            (supply, "in_need_of"),
            (supply, "required_herb_count"),
        )
        if hasattr(target, name)
    ]
    try:
        for target, name, value in saved:
            setattr(target, name, 0 if name == "required_herb_count" else [])
        yield
        if isinstance(events, HerbLog):
            events.extend(game.herb_events_list)
    finally:
        for target, name, value in saved:
            setattr(target, name, value)


def process_clinics(game, rows):

    rows = list(rows)
    supply = game.clan.herb_supply
    current = key(game)
    records = supply.combined_supply_dict
    reviewed(records, herbs=True)
    review_habitats = getattr(game, "_ww_review_herb_habitats", None)
    if review_habitats is not None:
        review_habitats()
    if not any(context["category"] == "clangen" for context, residents in rows):
        rows.insert(0, (dict(category="clangen"), []))
    plans = []
    for context, residents in rows:
        if context.get("residence", {}).get("group_type") == "household":
            continue
        with patrol_scope(context):
            identifier = key(game)
        journey = context.get("category") == "journey"
        local_presence = getattr(game, "_ww_medical_presence_scope", None)
        with (
            local_presence(residents)
            if journey and local_presence is not None
            else nullcontext()
        ):
            medics = [
                cat
                for cat in residents
                if str(cat.status.rank) in ("medicine cat", "medicine cat apprentice")
                and (journey or cat.in_camp)
                and not cat.not_working()
            ]
        plans.append((identifier, context, residents, medics))
    processed = {identifier for identifier, context, residents, medics in plans}

    proposed = {
        identifier: rollover(stock, supply.herb)
        for identifier, stock in records.items()
        if identifier.startswith((PREFIX, JOURNEY_PREFIX))
    }
    proposals = {
        identifier: stock
        for identifier, stock in proposed.items()
        if identifier not in processed
    }

    for identifier, context, residents, medics in sorted(
        plans, key=lambda row: row[0] == current
    ):
        local_presence = getattr(game, "_ww_medical_presence_scope", None)
        with (
            resource_scope(game, context),
            presentation(game, supply, identifier == current),
        ):
            with (
                local_presence(residents)
                if context.get("category") == "journey" and local_presence is not None
                else nullcontext()
            ):
                supply.handle_moon(
                    clan_size=len(residents), clan_cats=residents, med_cats=medics
                )
    for identifier, proposal in proposals.items():
        storage = supply._storage_groups.setdefault(identifier, defaultdict(list))
        collected = supply._collected_groups.setdefault(identifier, defaultdict(int))
        storage.clear()
        storage.update(proposal["storage"])
        collected.clear()


def monthly_clans(game, owner):

    from .medical_care import residents

    admission = getattr(game, "_ww_medical_store_admission", None)
    anchors = {}
    for cat in owner.all_cats.values():
        kind = str(cat.status.group)
        if (
            kind in CLAN_GROUPS
            and not cat.dead
            and not getattr(cat, "faded", False)
            and (admission is None or admission(cat))
        ):
            anchors.setdefault(cat.status.group_ID, cat)
    rows = []
    for group, cat in anchors.items():
        context = (
            dict(category="clangen")
            if group == "1"
            else dict(
                category="lifegen",
                residence=dict(kind="foreign", group=group, group_type="other_clan"),
            )
        )
        rows.append((context, residents(owner, game, cat)))
    process_clinics(game, rows)


def clinic_biome(game):
    clan = game.clan
    identifier = key(game)
    if identifier.startswith(PREFIX):
        group, _ = json.loads(identifier[len(PREFIX) :])
        neighbor = next(
            (other for other in clan.all_other_clans if str(other.group_ID) == group),
            None,
        )
        biome = getattr(neighbor, "biome", None)
        if biome:
            return biome
    return clan.override_biome or clan.biome


def current_clinic(game, owner):
    from .medical_care import residents

    player = game.clan.your_cat
    if (
        player is not None
        and not player.dead
        and str(player.status.group) in CLAN_GROUPS
    ):
        return residents(owner, game, player)
    return [cat for cat in owner.all_cats.values() if cat.status.alive_in_player_clan]


def clan_meds_cover(game, owner, amount_per_med):
    from scripts.conditions import amount_clanmembers_covered
    from .medical_care import presence_scope

    population = current_clinic(game, owner)
    with presence_scope(game, population):
        return amount_clanmembers_covered(
            population, amount_per_med, _ww_residence_bound=True
        ) >= len(population)
