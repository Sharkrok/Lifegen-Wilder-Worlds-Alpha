from copy import deepcopy
from wilder_worlds_core.record_copy import copy_records
import random
from . import clan_wars
from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .life_events import brook_record_life
from .services import optional_callback

KEY = "ww_rescue_rewards"
BUSY = "_ww_rescue_reward_busy"

LASTING_GAIN = 3 * 25


def available(cat):
    return (
        cat is not None
        and not cat.dead
        and not cat.faded
        and not (cat.history.beginning or {}).get("brook_soul_lost")
    )


def resentment_text(observer, rescuer):
    return (
        f"{observer.name} resents {rescuer.name} for sparing a cat from the enemy Clan."
    )


def enemy_resentment(rescuer, saved, cats, game, rng):

    group = current_group(rescuer, game.clan)
    war = clan_wars.active(game.clan, group)
    if war is None or current_group(saved, game.clan) != war.opponent:
        return [], ""
    away = optional_callback(game, "native.camp.away_on_journey")
    reactions = []
    names = []
    for observer in cats:
        if (
            observer is rescuer
            or not available(observer)
            or observer.moons < 6
            or current_group(observer, game.clan) != group
            or observer.status.is_lost(group)
            or (away is not None and away(observer))
        ):
            continue
        if str(observer.personality.trait).lower() not in (
            "bloodthirsty",
            "cold",
            "vengeful",
            "sneaky",
            "arrogant",
        ):
            continue
        if rng.random() >= 0.80:
            continue
        if rescuer.ID not in observer.relationships:
            observer.create_one_relationship(rescuer)
        rel = observer.relationships[rescuer.ID]
        changes = {}
        for field, bounds in (
            ("like", (15, 25)),
            ("trust", (20, 30)),
            ("respect", (10, 20)),
        ):
            before = getattr(rel, field)
            setattr(rel, field, before - rng.randint(*bounds))
            changes[field] = getattr(rel, field) - before
        reactions.append(
            dict(observer=observer.ID, enemy_group=war.opponent, changes=changes)
        )
        names.append(str(observer.name))
    text = (
        (
            ", ".join(names)
            + (" resents " if len(names) == 1 else " resent ")
            + str(rescuer.name)
            + " for sparing a cat from the enemy Clan."
        )
        if names
        else ""
    )
    return reactions, text


def apply(receipt, pairs, owner, game, rng=random, *, record=None, witnesses=()):
    import i18n
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if not isinstance(receipt, str) or not receipt or len(receipt) > 200:
        raise ValueError("Rescue occurrence identity needs review")
    cats = tuple(owner.all_cats_list)
    if len(cats) != len(owner.all_cats) or any(
        owner.all_cats.get(c.ID) is not c for c in cats
    ):
        raise ValueError("Rescue population identities changed")
    if getattr(game, BUSY, False):
        raise ValueError("A rescue reward is already resolving")
    distinct = []
    seen = set()
    for first, second in pairs:
        if any(
            owner.all_cats.get(getattr(c, "ID", None)) is not c for c in (first, second)
        ):
            raise ValueError("Rescue participants changed")
        if first is second or not available(first) or not available(second):
            continue
        key = tuple(sorted((first.ID, second.ID)))
        if key not in seen:
            seen.add(key)
            distinct.append((first, second))
    if not distinct:
        return dict(applied=False, text="", pairs=[])
    witness_ids = set(witnesses)
    present = tuple(cat for cat in cats if cat.ID in witness_ids)
    identity = [[a.ID, b.ID] for a, b in distinct]
    participants = {c.ID: c for pair in distinct for c in pair}
    prior = []
    for cat in participants.values():
        ledger = (cat.history.beginning or {}).get(KEY, {})
        if not isinstance(ledger, dict):
            raise ValueError("Saved rescue receipts need review")
        if receipt in ledger:
            prior.append(ledger[receipt])
    if prior:
        if (
            len(prior) != len(participants)
            or any(row != prior[0] for row in prior)
            or prior[0].get("pairs") != identity
        ):
            raise ValueError("Saved rescue receipts conflict")
        return dict(prior[0], applied=False)
    histories = [(c, c.history.beginning, copy_records(c.history.beginning)) for c in cats]
    mappings = [(c, c.relationships, dict(c.relationships)) for c in cats]
    rels = {id(rel): rel for c in cats for rel in c.relationships.values()}
    memo = {id(c): c for c in cats}
    memo.update(rels)
    states = [(rel, deepcopy(vars(rel), memo)) for rel in rels.values()]
    events, before_events = game.cur_events_list, list(game.cur_events_list)
    native = random.getstate()
    supplied = rng.getstate()
    flag = switch_get_value(Switch.saved_clan)
    clan = game.clan
    clock = deepcopy(getattr(clan, "_ww_weekly_clock", None))
    war = deepcopy(clan.war)
    runtime = game._wilder_worlds_runtime
    neighbor_wars = deepcopy(getattr(clan, clan_wars.FIELD, None))
    residence = groups(clan)
    setattr(game, BUSY, True)
    try:
        text = []
        outcomes = []
        heroes = set()
        for first, second in distinct:
            lasting = rng.random() < 0.35
            for actor, other in ((first, second), (second, first)):
                if other.ID not in actor.relationships:
                    actor.create_one_relationship(other)
                rel = actor.relationships[other.ID]
                for field, amount in (
                    {
                        "like": LASTING_GAIN,
                        "trust": LASTING_GAIN,
                        "comfort": LASTING_GAIN,
                    }
                    if lasting
                    else {"like": 8, "trust": 6, "comfort": 4}
                ).items():
                    setattr(rel, field, min(100, getattr(rel, field, 0) + amount))
            line = f"{first.name} and {second.name} " + (
                "form a lasting bond after the rescue."
                if lasting
                else "grow closer after surviving the danger together."
            )
            capability = "interwoven-fates.rescue-bond"
            if capability in runtime.capabilities:
                line += runtime.get(capability)(first, second, game, lasting, rng)
            bond_text = line
            for actor, other in ((first, second), (second, first)):
                log = i18n.t(
                    "relationships.age_postscript",
                    text=line,
                    name=str(actor.name),
                    count=actor.moons,
                )
                actor.relationships[other.ID].log.append(log)
            observers = []
            if (
                str(first.status.group_ID) == str(second.status.group_ID)
                and first.ID not in heroes
            ):
                heroes.add(first.ID)
                for observer in present:
                    if (
                        not available(observer)
                        or observer.ID in (first.ID, second.ID)
                        or str(observer.status.group_ID) != str(first.status.group_ID)
                    ):
                        continue
                    if first.ID not in observer.relationships:
                        observer.create_one_relationship(first)
                    rel = observer.relationships[first.ID]
                    rel.respect = min(100, rel.respect + 2)
                    rel.log.append(f"{observer.name} saw {first.name} rescue {second.name}.")
                    observers.append(observer.ID)
            reactions, reaction_text = enemy_resentment(first, second, present, game, rng)
            if reaction_text:
                line += " " + reaction_text
                for reaction in reactions:
                    observer = owner.all_cats[reaction["observer"]]
                    note = resentment_text(observer, first)
                    log = i18n.t(
                        "relationships.age_postscript",
                        text=note,
                        name=str(observer.name),
                        count=observer.moons,
                    )
                    observer.relationships[first.ID].log.append(log)
            details = dict(
                receipt=receipt,
                rescuer=first.ID,
                rescued=second.ID,
                lasting=lasting,
                respect_observers=observers,
                enemy_resentment=reactions,
                bond_text=bond_text,
            )
            location = residence.get(current_group(first, clan), clan).name
            (record or brook_record_life)(
                [first, second],
                clan.age,
                location,
                "rescue",
                line,
                details,
                key=receipt + ":" + first.ID + ":" + second.ID,
            )
            text.append(line)
            outcomes.append(details)
        if (
            game.clan is not clan
            or game._wilder_worlds_runtime is not runtime
            or getattr(clan, "_ww_weekly_clock", None) != clock
            or clan.war != war
            or getattr(clan, clan_wars.FIELD, None) != neighbor_wars
        ):
            raise ValueError("The rescue context changed")
        result = dict(
            version=1,
            pairs=identity,
            moon=clan.age,
            text=" ".join(text),
            outcomes=outcomes,
        )
        for cat in participants.values():
            if cat.history.beginning is None:
                cat.history.beginning = {}
            cat.history.beginning.setdefault(KEY, {})[receipt] = deepcopy(result)
        switch_set_value(Switch.saved_clan, False)
        return dict(result, applied=True)
    except BaseException:
        for rel, state in states:
            vars(rel).clear()
            vars(rel).update(state)
        for cat, original, mapping in mappings:
            original.clear()
            original.update(mapping)
            cat.relationships = original
        for cat, original, before in histories:
            if isinstance(original, dict):
                original.clear()
                original.update(before)
            cat.history.beginning = original
        events[:] = before_events
        game.cur_events_list = events
        random.setstate(native)
        rng.setstate(supplied)
        if game.clan is clan:
            switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, BUSY)
