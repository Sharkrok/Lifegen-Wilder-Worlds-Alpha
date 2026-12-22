from copy import deepcopy
import random
from . import (
    cross_clan_records as records,
    cross_clan_disclosure as disclosure,
    cross_clan_witnesses as rules,
)
from .joining_trials import _draw
from .joining_native import _credit_exchange, _event
from .transfer_transaction import moving


def _prophecy_witness(witness, first, second, game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or "beneath-silverpelt" not in runtime.selected:
        return False
    from expansions.beneath_silverpelt.encounters import deliver

    return deliver(witness, None, [first, second])


def _save_knowledge(witness, key, knowledge):
    beginning = (
        deepcopy(witness.history.beginning)
        if witness.history.beginning is not None
        else {}
    )
    rules.mapping(witness)
    beginning.setdefault(rules.KEY, {})[key] = deepcopy(knowledge)
    witness.history.beginning = beginning


def _resolve(pair, witness, first, second, expose, owner, game, *, publish=True):
    knowledge = deepcopy(rules.mapping(witness).get(pair["key"]))
    rules.validate(knowledge, pair["key"], witness.ID, game.clan.age)
    if pair.get("witnesses", {}).get(witness.ID) != knowledge:
        raise ValueError("Witness knowledge disagrees with pair history")
    if knowledge["resolution"] != "pending":
        return pair, "already_decided"
    if pair["revealed"]:
        return pair, "already_revealed"
    knowledge.update(
        resolution="exposed" if expose else "kept_secret", decision_moon=game.clan.age
    )
    updated = deepcopy(pair)
    updated.setdefault("witnesses", {})[witness.ID] = deepcopy(knowledge)
    _save_knowledge(witness, pair["key"], knowledge)
    if expose:
        updated = disclosure.apply(updated, first, second, owner, game)
        text = f"“I saw {first.name} and {second.name} together,” {witness.name} tells the Clan."
    elif witness is game.clan.your_cat:
        text = f"You decide against telling the Clan what you saw between {first.name} and {second.name}."
    else:
        text = f"{witness.name} says nothing about seeing {first.name} and {second.name} together."
        if knowledge["relative_ids"]:
            text += " Family comes first."
    details = deepcopy(knowledge)
    if expose:
        details["relationship_changes"] = {
            cat.ID: _credit_exchange(
                cat, witness, text, {"trust": -6, "comfort": -2}, {"respect": -2}
            )
            for cat in (first, second)
        }
    if publish:
        _event(
            game,
            [first, second, witness],
            "cross_clan_witness_exposed"
            if expose
            else "cross_clan_witness_kept_secret",
            text,
            details,
        )
    return updated, "exposed" if expose else "kept_secret"


def apply_discovery(
    pair, first, second, owner, game, rng, *, candidates=None, following=False
):

    if pair["revealed"] or pair["stage"] not in ("secret_meetings", "secret_mates"):
        return None
    seen = pair.get("witnesses", {})
    if not isinstance(seen, dict):
        raise ValueError("Saved witness list needs review")
    from wilder_worlds_core import hideaways
    from wilder_worlds_core.hearing_jurisdiction import current_group

    place = pair.get("meeting_place")
    if place is not None:
        hideaways.validate_meeting(place, [first.ID, second.ID])
        from .native import tick

        if place.get("meeting_tick") != tick(game):
            place = None
    pool = owner.all_cats.values() if candidates is None else candidates
    candidates = [
        cat
        for cat in pool
        if owner.all_cats.get(cat.ID) is cat
        and cat.ID not in (first.ID, second.ID)
        and not cat.dead
        and not cat.faded
        and not cat.status.is_outsider
        and cat.moons >= 6
        and str(cat.status.group_ID)
        in (str(first.status.group_ID), str(second.status.group_ID))
        and not cat.not_working()
        and cat.ID not in seen
    ]
    if place is not None:
        from wilder_worlds_core.sneaking import present

        candidates = [
            cat
            for cat in candidates
            if current_group(cat, game.clan) == place["group"]
            and present(cat, owner, game)
        ]
    if not candidates:
        return None
    chance, _ = rules.risk(first, second)
    if _draw(rng) >= chance:
        return None
    witness = rng.choice(candidates)
    if not any(witness is cat for cat in candidates):
        raise ValueError("The witness selection changed")
    from html import escape

    location = f"at {escape(place['name'])}" if place is not None else "at the border"
    if witness is game.clan.your_cat:
        if following and place is None:
            text = (f"You follow {first.name} out of camp, keeping well back. "
                    f"At the border, {second.name} is waiting.")
        else:
            text = f"You spot {first.name} and {second.name} together {location}."
        text += " You duck out of sight. Do you tell the Clans what you saw?"
    elif following and place is None:
        text = (f"{witness.name} follows {first.name} out of camp. "
                f"From cover, {witness.name} sees {first.name} meet {second.name} {location}.")
    else:
        text = f"{witness.name} catches sight of {first.name} meeting {second.name} {location}."
    updated, knowledge = record_discovery(
        pair, first, second, witness, game, text, owner=owner, place=place
    )
    if place is not None:
        hideaways.remember_witness(place, witness, first, second, game, owner)
    status = "pending"
    if witness is not game.clan.your_cat:
        updated, status = _resolve(
            updated,
            witness,
            first,
            second,
            _draw(rng) >= knowledge["keep_secret_chance"],
            owner,
            game,
        )
    return dict(pair=updated, witness=witness.ID, status=status)


def record_discovery(
    pair, first, second, witness, game, text, *, owner=None, publish=True, place=None
):

    if pair["cats"] == [second.ID, first.ID]:
        first, second = second, first
    if pair["cats"] != [first.ID, second.ID]:
        raise ValueError("These cats don’t match the witnessed pair.")
    chance, modifiers = rules.risk(first, second)
    relatives = [
        cat.ID for cat in (first, second) if rules.close_relative(witness, cat)
    ]
    keep = rules.keep_chance(
        witness, first, second, relatives, lambda cat, other: getattr(cat, "relationships", {}).get(other.ID)
    )
    knowledge = dict(
        moon=game.clan.age,
        witness_id=witness.ID,
        chance=chance,
        trait_modifiers=modifiers,
        during_secret_meeting=True,
        cats=[first.ID, second.ID],
        pair_key=pair["key"],
        relative_ids=relatives,
        keep_secret_chance=keep,
        resolution="pending",
    )
    if place is not None:
        knowledge["meeting_place"] = deepcopy(place)
    rules.validate(knowledge, pair["key"], witness.ID, game.clan.age)
    updated = deepcopy(pair)
    updated["discovery"] = {key: deepcopy(knowledge[key]) for key in rules.BASE_KEYS}
    updated.setdefault("witnesses", {})[witness.ID] = deepcopy(knowledge)
    _save_knowledge(witness, pair["key"], knowledge)
    if publish:
        options = {} if place is None else {"clan_group": place["group"]}
        _event(
            game,
            [first, second, witness],
            "cross_clan_secret_meeting_discovered",
            text,
            deepcopy(knowledge),
            **options,
        )
        _prophecy_witness(witness, first, second, game)
    if first.ID in witness.mate or second.ID in witness.mate:
        if owner is None:
            owner = game.cat_class
        disclosure.react_to_bond(updated, first, second, owner, game, witness=witness)
    return updated, knowledge


def _context(game, first, second, expected_clan, expected_tick, expected_revision):
    from scripts.cat.cats import Cat
    from .native import available, tick

    if not available(game):
        raise ValueError("Interwoven Fates is not selected")
    if (
        game.clan is not expected_clan
        or type(expected_tick) is not int
        or tick(game) != expected_tick
        or type(expected_revision) is not int
    ):
        raise ValueError("The active game changed. Reopen witness choices.")
    if first is second or any(
        Cat.all_cats.get(str(cat.ID)) is not cat for cat in (first, second)
    ):
        raise ValueError("The witnessed participants changed")
    pair = records.find(first, second)
    if pair is None or pair.get("revision", 0) != expected_revision:
        raise ValueError("The witnessed bond changed. Reopen witness choices.")
    return Cat, pair


def discover(
    game, first, second, *, expected_clan, expected_tick, expected_revision, rng=random
):
    owner, pair = _context(
        game, first, second, expected_clan, expected_tick, expected_revision
    )
    if any(cat.dead or cat.faded for cat in (first, second)):
        return dict(status="participants_unavailable")
    with moving(game, owner, rng=rng):
        result = apply_discovery(pair, first, second, owner, game, rng)
        if result is None:
            return dict(status="not_discovered")
        result["pair"] = records.store(
            result["pair"], first, second, expected_revision=expected_revision
        )
        return result


def resolve(
    game,
    witness,
    key,
    expose,
    *,
    expected_clan,
    expected_tick,
    expected_revision,
    rng=random,
):
    from scripts.cat.cats import Cat

    if type(expose) is not bool:
        raise ValueError("Unsupported witness choice")
    if (
        game.clan.your_cat is not witness
        or Cat.all_cats.get(str(witness.ID)) is not witness
    ):
        raise ValueError(
            "Witness choices belong to the player who discovered this bond"
        )
    knowledge = rules.mapping(witness).get(key)
    if knowledge is None:
        return dict(status="no_knowledge")
    rules.validate(knowledge, key, witness.ID, game.clan.age)
    cats = [Cat.all_cats.get(identifier) for identifier in knowledge["cats"]]
    if any(cat is None for cat in cats):
        return dict(status="participants_unavailable")
    owner, pair = _context(game, *cats, expected_clan, expected_tick, expected_revision)
    if witness.dead or witness.faded:
        return dict(status="participants_unavailable")
    with moving(game, owner, rng=rng):
        updated, status = _resolve(pair, witness, *cats, expose, owner, game)
        if status in ("already_decided", "already_revealed"):
            return dict(status=status, pair=pair)
        saved = records.store(updated, *cats, expected_revision=expected_revision)
        message = (
            f"“I saw {cats[0].name} and {cats[1].name} together.” "
            "By the time you finish speaking, the whole clearing has gone quiet. "
            "Word reaches the other Clan, too."
            if expose else
            f"You decide against telling the Clan about {cats[0].name} and {cats[1].name}."
        )
        return dict(status=status, pair=saved, message=message)
