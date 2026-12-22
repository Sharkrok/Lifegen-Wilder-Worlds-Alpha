from copy import deepcopy
import logging
import random

from wilder_worlds_core.hearing_jurisdiction import current_group
from wilder_worlds_core.services import optional_callback
from . import parentage_records as family, cross_clan_records as cross, courtship

KEY = "brook_outsider_mates"
CONTEXTS = (
    "find a quiet moment beyond the Clan’s scent marks to talk before parting",
    "trade news of their different lives, reluctant to end the conversation",
    "greet each other with a brush of their noses before settling down to talk",
    "linger over their goodbye, then take the separate paths home",
    "share a quiet conversation and make plans to meet again",
    "spend a little time together away from camp before going their separate ways",
)


def outsider(cat, world):
    groups = {"1", *(str(clan.group_ID) for clan in world.all_other_clans)}
    return cat.status.is_outsider and str(cat.status.group_ID) not in groups


def eligible(first, second, world):
    return (
        first is not second
        and current_group(first, world) is not None
        and not first.status.is_outsider
        and outsider(second, world)
        and not any(
            cat.dead or cat.faded or getattr(cat, "example", False)
            for cat in (first, second)
        )
        and min(first.moons, second.moons) >= 14
        and first.is_potential_mate(
            second, age_restriction=False, ignore_no_mates=True, _ww_external_pair=True
        )
        and second.is_potential_mate(
            first, age_restriction=False, ignore_no_mates=True, _ww_external_pair=True
        )
    )


def candidates(actor, registry, world, *, single_only, have_kits_only, same_sex_birth):
    return [
        cat
        for cat in registry
        if cat.ID not in actor.mate
        and eligible(actor, cat, world)
        and (not single_only or not cat.mate)
        and (not have_kits_only or same_sex_birth or cat.gender != actor.gender)
    ]


def manual_cross(first, second, world):
    groups = (current_group(first, world), current_group(second, world))
    return (
        None not in groups
        and groups[0] != groups[1]
        and min(first.moons, second.moons) >= 14
        and not first.faded
        and not second.faded
        and first.is_potential_mate(second, age_restriction=False, ignore_no_mates=True)
        and second.is_potential_mate(first, age_restriction=False, ignore_no_mates=True)
    )


def row(cat, partner, game):
    book = (cat.history.beginning or {}).get(KEY, {})
    if not isinstance(book, dict):
        raise ValueError("Saved outsider partnerships need review.")
    value = book.get(partner.ID)
    if value is None:
        return None
    if (
        not isinstance(value, dict)
        or {"schema", "version"} & value.keys()
        or type(value.get("since")) is not int
        or not 0 <= value["since"] <= game.clan.age
    ):
        raise ValueError("The saved outsider partnership date needs review.")
    for key in ("checked_moon", "ended_moon"):
        if key in value and (
            type(value[key]) is not int
            or not (0 if key == "checked_moon" else value["since"])
            <= value[key]
            <= game.clan.age
        ):
            raise ValueError("The saved outsider partnership chronology needs review.")
    for key in ("since_tick", "ended_tick"):
        if key in value and (
            type(value[key]) is not int
            or not value["since"] * 4 <= value[key] <= family.tick(game)
        ):
            raise ValueError("The saved outsider partnership week needs review.")
    if "revision" in value and (
        type(value["revision"]) is not int or value["revision"] < 0
    ):
        raise ValueError("The saved outsider partnership revision needs review.")
    if "status" in value and value["status"] not in ("active", "ended"):
        raise ValueError("The saved outsider partnership state needs review.")
    if "last_context" in value and (
        type(value["last_context"]) is not int
        or not 0 <= value["last_context"] < len(CONTEXTS)
    ):
        raise ValueError("The saved outsider meeting context needs review.")
    return deepcopy(value)


def paired_rows(first, second, game):
    rows = [row(first, second, game), row(second, first, game)]
    present = [value for value in rows if value is not None]
    for key in ("since", "revision", "status"):
        values = {value[key] for value in present if key in value}
        if len(values) > 1:
            raise ValueError("The saved outsider partnership copies disagree.")
    return rows


def write_rows(first, second, rows, changes):
    for cat, partner, value in ((first, second, rows[0]), (second, first, rows[1])):
        if cat.history.beginning is None:
            cat.history.beginning = {}
        book = cat.history.beginning.setdefault(KEY, {})
        book[partner.ID] = dict(value or {}, **changes)


def is_current(first, second):
    return second.ID in first.mate and first.ID in second.mate


def change(
    first,
    second,
    owner,
    game,
    *,
    expected_clan,
    expected_tick,
    expected_mated,
    rng=random,
):
    from .native import available

    if (
        not available(game)
        or game.clan is not expected_clan
        or type(expected_tick) is not int
        or family.tick(game) != expected_tick
        or any(owner.all_cats.get(cat.ID) is not cat for cat in (first, second))
        or current_group(first, game.clan) is None
        or first.dead
        or first.faded
        or type(expected_mated) is not bool
        or (second.ID in first.mate) != expected_mated
        or (first.ID in second.mate) != expected_mated
    ):
        raise ValueError("The mate choice changed. Reopen Choose Mate.")
    outside = outsider(second, game.clan)
    if not outside and (game.clan.your_cat is first or game.clan.your_cat is second):
        raise ValueError("Use Bond and trials for your own cross-Clan partnership.")
    if not expected_mated and not (
        eligible(first, second, game.clan)
        if outside
        else manual_cross(first, second, game.clan)
    ):
        raise ValueError("These cats are no longer eligible to become mates.")
    rows = paired_rows(first, second, game) if outside else None
    previous_rows = deepcopy(rows)
    pair = cross.find(first, second) if not outside else None
    if not expected_mated and pair is not None and pair.get("trials") is not None:
        raise ValueError(
            "This retained cross-Clan trial must be resolved before starting another partnership."
        )
    groups = (first.status.group_ID, second.status.group_ID)
    with family.atomic(owner, game, rng):
        if expected_mated:
            first.unset_mate(second, breakup=True)
        else:
            first.set_mate(second)
        if (
            (second.ID in first.mate) != (not expected_mated)
            or (first.ID in second.mate) != (not expected_mated)
            or (first.status.group_ID, second.status.group_ID) != groups
            or game.clan is not expected_clan
            or family.tick(game) != expected_tick
        ):
            raise ValueError(
                "The native mate change did not preserve the selected cats and their homes."
            )
        if outside:
            if expected_mated:
                since = next(
                    (value["since"] for value in rows if value is not None),
                    game.clan.age,
                )
                changes = dict(
                    since=since,
                    status="ended",
                    ended_moon=game.clan.age,
                    ended_tick=family.tick(game),
                )
            else:
                changes = dict(
                    since=game.clan.age, since_tick=family.tick(game), status="active"
                )
                rows = [
                    None
                    if value is None
                    else {
                        key: entry
                        for key, entry in value.items()
                        if key not in ("ended_moon", "ended_tick")
                    }
                    for value in rows
                ]
            changes["revision"] = (
                max(
                    (value.get("revision", 0) for value in rows if value is not None),
                    default=0,
                )
                + 1
            )
            write_rows(first, second, rows, changes)
        else:
            pair = pair or courtship.new_acquaintance(first, second, game.clan.age)
            pair["stage"] = "ended" if expected_mated else "secret_mates"
            if not expected_mated:
                pair["mates_since"] = game.clan.age
                if pair["revealed"]:
                    from .cross_clan_disclosure import react_to_bond

                    react_to_bond(pair, first, second, owner, game)
            pair = cross.store(pair, first, second, expected_revision=pair["revision"])
        verb = (
            "end their partnership"
            if expected_mated
            else "choose each other as mates while keeping their separate homes"
        )
        text = f"{family.name(first)} and {family.name(second)} {verb}."
        from .joining_native import _event

        _event(
            game,
            [first, second],
            "outsider_mate_ended"
            if expected_mated and outside
            else "outsider_mates"
            if outside
            else "cross_clan_manual_mate_ended"
            if expected_mated
            else "public_cross_clan_mates"
            if pair["revealed"]
            else "secret_cross_clan_mates",
            text,
            dict(
                private=True,
                previous_outsider_records=previous_rows,
                manual=True,
                ww_tick=family.tick(game),
            ),
            key=f"external_mate:{first.ID}|{second.ID}:{changes['revision'] if outside else pair['revision']}:{family.tick(game)}",
        )
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
    return "ended" if expected_mated else "mates"


def meeting_available(local, partner, owner, game):
    group = current_group(local, game.clan)
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        group is not None
        and outsider(partner, game.clan)
        and is_current(local, partner)
        and min(local.moons, partner.moons) >= 14
        and all(
            owner.all_cats.get(cat.ID) is cat
            and not cat.dead
            and not cat.faded
            and not cat.not_working()
            and (away is None or not away(cat))
            for cat in (local, partner)
        )
        and local.in_camp
        and not local.status.is_lost()
        and not local.status.is_shunned(group)
    )


def advance(owner, game, *, rng=random):
    from .native import available
    from .joining_native import _credit_exchange

    if not available(game):
        return []
    results = []
    for local in tuple(owner.all_cats.values()):
        if local.dead or local.faded or current_group(local, game.clan) is None:
            continue
        for identifier in tuple(local.mate):
            partner = owner.all_cats.get(identifier)
            if partner is None or not meeting_available(local, partner, owner, game):
                continue
            try:
                rows = paired_rows(local, partner, game)
                if any(
                    value is not None and value.get("checked_moon") == game.clan.age
                    for value in rows
                ):
                    continue
                with family.atomic(owner, game, rng):
                    changes = dict(
                        since=next(
                            (value["since"] for value in rows if value is not None),
                            game.clan.age,
                        ),
                        checked_moon=game.clan.age,
                        status="active",
                    )
                    if rng.random() >= 0.08:
                        write_rows(local, partner, rows, changes)
                        continue
                    previous = next(
                        (
                            value.get("last_context")
                            for value in rows
                            if value is not None and "last_context" in value
                        ),
                        None,
                    )
                    indices = [
                        index for index in range(len(CONTEXTS)) if index != previous
                    ]
                    context = rng.choice(indices)
                    if context not in indices:
                        raise ValueError("The outsider meeting context changed.")
                    changes["last_context"] = context
                    text = f"{family.name(local)} and their outsider mate, {family.name(partner)}, {CONTEXTS[context]}."
                    gains = dict(like=2, comfort=2, trust=1, romance=1)
                    effects = _credit_exchange(local, partner, text, gains, gains)
                    write_rows(local, partner, rows, changes)
                    from .joining_native import _event

                    _event(
                        game,
                        [local, partner],
                        "outsider_mate_meeting",
                        text,
                        dict(
                            relationship_changes=effects,
                            private=True,
                            ww_tick=family.tick(game),
                        ),
                    )
                    results.append(
                        dict(local=local.ID, partner=partner.ID, context=context)
                    )
            except (ValueError, TypeError, KeyError) as error:
                logging.getLogger(__name__).warning(
                    "Outsider partnership retained for review: %s", error
                )
    return results


def after_turn(game, *, rng=random):
    from scripts.cat.cats import Cat

    return advance(Cat, game, rng=rng)
