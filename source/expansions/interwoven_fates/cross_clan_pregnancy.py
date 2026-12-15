from copy import deepcopy
from . import courtship
from . import cross_clan_records as records
from .joining_trials import _draw
from wilder_worlds_core.life_events import brook_record_life as _record

CONTEXT = "_ww_cross_conception"


def public_mating_pairs(roster, registry):

    pairs = {}
    for cat in roster:
        try:
            rows = records.mapping(cat)
        except records.PairError:
            continue
        for row in rows.values():
            if not isinstance(row, dict) or row.get("revealed") is not True:
                continue
            ids = row.get("cats")
            if (
                not isinstance(ids, list)
                or len(ids) != 2
                or not all(isinstance(i, str) for i in ids)
                or cat.ID not in ids
                or ids[0] == ids[1]
            ):
                continue
            key = tuple(sorted(ids))
            if key in pairs or any(i not in registry for i in key):
                continue
            try:
                known = records.find(*(registry[i] for i in key))
            except records.PairError:
                continue
            if (
                known is not None
                and known["stage"] in ("secret_mates", "united", "ended")
                and "mates_since" in known
            ):
                pairs[key] = known["stage"] != "ended" and all(
                    not registry[i].dead and not getattr(registry[i], "faded", False)
                    for i in key
                )
    return pairs


def allowed(first, second, clan):
    from scripts.game_structure import game
    from .native import available

    context = getattr(game, CONTEXT, None)
    return (
        available(game)
        and isinstance(context, tuple)
        and len(context) == 3
        and context[0] is first
        and context[1] is second
        and context[2] is clan
        and game.clan is clan
    )


def conceive(pair, first, second, owner, game, rng):

    from scripts.events_module.relationship.pregnancy_events import (
        Pregnancy_Events as pregnancy,
    )
    from scripts.clan_package.settings import get_clan_setting
    from integration.quarter_moon import pregnancy as weekly
    from .native import tick

    if pair["stage"] != "secret_mates" or {first.gender, second.gender} != {
        "male",
        "female",
    }:
        return False
    single = get_clan_setting("single parentage")
    affair = get_clan_setting("affair")
    if type(single) is not bool or type(affair) is not bool:
        raise ValueError("Unsupported conception settings")
    direct = second.ID in first.mate and first.ID in second.mate
    if (
        not direct
        and any(
            identifier != other.ID
            for cat, other in ((first, second), (second, first))
            for identifier in cat.mate
        )
        and not affair
    ):
        return False
    if not courtship.valid(first, second, romance=True):
        return False
    if not all(
        pregnancy.check_if_can_have_kits(cat, single, True, affair)
        for cat in (first, second)
    ):
        return False
    if any(cat.ID in game.clan.pregnancy_data for cat in (first, second)):
        return False
    if _draw(rng) >= 0.06:
        return False
    mother = first if first.gender == "female" else second
    father = second if mother is first else first
    if hasattr(game, CONTEXT):
        raise ValueError("A cross-Clan conception is already active")
    setattr(game, CONTEXT, (mother, father, game.clan))
    try:
        pregnancy.handle_zero_moon_pregnant(mother, father, game.clan)
    finally:
        delattr(game, CONTEXT)
    row = game.clan.pregnancy_data.get(mother.ID)
    if row is None:
        return False
    if row.get("second_parent") != father.ID:
        raise ValueError("Native conception changed parent identities")
    row[weekly.KEY] = weekly.state(row, tick(game))
    info = dict(
        mother_id=mother.ID,
        father_id=father.ID,
        mother_group=str(mother.status.group_ID),
        father_group=str(father.status.group_ID),
        known_to_clans=pair["revealed"],
        pair_key=pair["key"],
        kit_ids=[],
    )
    row["brook_cross_birth"] = deepcopy(info)
    label = (
        str(game.clan.name)
        if str(father.status.group_ID) == "1"
        else next(
            (
                str(clan.name)
                for clan in game.clan.all_other_clans
                if str(clan.group_ID) == str(father.status.group_ID)
            ),
            None,
        )
    )
    if label is None:
        raise ValueError("The second parent's Clan is unavailable")
    if not label.endswith("Clan"):
        label += "Clan"

    _record(
        [mother, father],
        game.clan.age,
        game.clan.name,
        "cross_clan_secret_pregnancy",
        f"{mother.name} is expecting kits with {father.name} of {label}. "
        + (
            "Both Clans know the parentage."
            if pair["revealed"]
            else "The other parent's identity is hidden from both Clans."
        ),
        deepcopy(info),
    )
    return True
