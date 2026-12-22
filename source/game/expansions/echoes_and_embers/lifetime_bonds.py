from contextlib import contextmanager
from copy import deepcopy
import random
import logging

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.life_events import brook_record_life

BOOK = "brook_lifetime_bonds"
PARTNER = "brook_afterlife_partner"
CHECKED = "brook_afterlife_checked"
FIELDS = ("romance", "like", "trust", "comfort")
DYING = set()


def clock(game):
    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))


def book(cat, *, create=False):
    history = cat.history
    if history.beginning is None:
        if not create:
            return {}
        history.beginning = {}
    if BOOK not in history.beginning:
        if create:
            history.beginning[BOOK] = {}
        else:
            return {}
    value = history.beginning[BOOK]
    return value if isinstance(value, dict) else None


def entry(cat, partner):
    values = book(cat)
    value = values.get(partner.ID) if values is not None else None
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or type(value.get("weeks_together")) is not int
        or value["weeks_together"] < 0
    ):
        return None
    return value


def feelings(cat, partner):
    rel = cat.relationships.get(partner.ID)
    return {name: getattr(rel, name) for name in FIELDS} if rel is not None else {}


def touch(first, second, game):
    if (
        not getattr(game, "clan", None)
        or first is None
        or second is None
        or getattr(game.clan, "_ww_weekly_clock", None) is None
        or first is second
        or first.dead
        or second.dead
    ):
        return
    now = clock(game).tick
    for cat, partner in ((first, second), (second, first)):
        values = book(cat, create=True)
        if values is None or partner.ID in values and entry(cat, partner) is None:
            continue
        value = values.setdefault(
            partner.ID,
            dict(
                schema=1,
                weeks_together=0,
                active_since_tick=None,
                observed_since_tick=now,
            ),
        )
        if value.get("active_since_tick") is None:
            value.update(active_since_tick=now, last_started_tick=now)
        value.update(feelings=feelings(cat, partner), end_reason=None)


def close(first, second, game, reason, *, memory=None):
    now = clock(game).tick
    for cat, partner in ((first, second), (second, first)):
        value = entry(cat, partner)
        if value is None or value.get("end_reason") == "death" and reason == "death":
            continue
        started = value.get("active_since_tick")
        if started is not None:
            if type(started) is not int or started > now:
                continue
            value["weeks_together"] += now - started
        value.update(
            active_since_tick=None,
            end_reason=reason,
            ended_tick=now,
            feelings=deepcopy(
                memory[cat.ID]
                if memory is not None and cat.ID in memory
                else feelings(cat, partner)
            ),
        )


def partners(cat, owner, game):
    ids = set(cat.mate)
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is not None and "interwoven-fates" in runtime.selected:
        from expansions.interwoven_fates import cross_clan_records as records

        try:
            for row in records.mapping(cat).values():
                if isinstance(row, dict) and row.get("stage") == "secret_mates":
                    others = [owner.all_cats.get(i) for i in row["cats"] if i != cat.ID]
                    for other in others:
                        if other is not None:
                            actual = records.find(cat, other)
                            if actual is not None and actual["stage"] == "secret_mates":
                                ids.add(other.ID)
        except (ValueError, KeyError, TypeError):
            logging.getLogger(__name__).warning(
                "Retained courtship records were not used as lifetime-bond evidence for %s",
                cat.ID,
            )
    return [owner.all_cats[i] for i in sorted(ids) if i in owner.all_cats]


def set_mate(cat, partner, game, native):
    result = native(partner)
    if partner is not None and partner.ID in cat.mate and cat.ID in partner.mate:
        touch(cat, partner, game)
    return result


def unset_mate(cat, partner, game, native, *args, **kwargs):
    remember = (
        getattr(game, "clan", None)
        and getattr(game.clan, "_ww_weekly_clock", None) is not None
        and partner is not None
        and not cat.dead
        and not partner.dead
        and cat.ID not in DYING
        and partner.ID not in DYING
        and partner.ID in cat.mate
        and cat.ID in partner.mate
    )
    if remember:
        touch(cat, partner, game)
        memory = {cat.ID: feelings(cat, partner), partner.ID: feelings(partner, cat)}
    result = native(partner, *args, **kwargs)
    if remember and (partner.ID not in cat.mate or cat.ID not in partner.mate):
        close(cat, partner, game, "breakup", memory=memory)
    return result


def die(cat, owner, game, native, *args, **kwargs):
    if (
        cat.dead
        or not getattr(game, "clan", None)
        or cat.ID in DYING
        or getattr(game.clan, "_ww_weekly_clock", None) is None
    ):
        return native(*args, **kwargs)
    pairs = partners(cat, owner, game)
    memories = {}
    for partner in pairs:
        touch(cat, partner, game)
        memories[partner.ID] = {
            cat.ID: feelings(cat, partner),
            partner.ID: feelings(partner, cat),
        }
    DYING.add(cat.ID)
    try:
        result = native(*args, **kwargs)
    finally:
        DYING.remove(cat.ID)
    if cat.dead:
        for partner in pairs:
            close(cat, partner, game, "death", memory=memories[partner.ID])
    return result


def same_afterlife(first, second):
    if (
        first is None
        or second is None
        or first is second
        or not first.dead
        or not second.dead
    ):
        return False
    for cat in (first, second):
        data = cat.history.beginning or {}
        if (
            cat.faded
            or getattr(cat, "no_mates", False)
            or data.get("brook_soul_lost")
            or data.get("brook_spirit_residence") == "faded"
        ):
            return False
    return str(first.status.group_ID) == str(second.status.group_ID) and str(
        first.status.group_ID
    ) in ("2", "4")


def score(first, second):
    own, other = entry(first, second), entry(second, first)
    for cat, partner, value in ((first, second, own), (second, first, other)):
        values = book(cat)
        if values is None or partner.ID in values and value is None:
            return None
    if any(
        value is not None and value.get("end_reason") == "breakup"
        for value in (own, other)
    ):
        return None
    memories = []
    for cat, partner, value in ((first, second, own), (second, first, other)):
        memory = value.get("feelings") if value else feelings(cat, partner)
        if (
            not isinstance(memory, dict)
            or memory.get("romance", 0) < 70
            or memory.get("like", 0) < 60
            or memory.get("trust", 0) < 50
        ):
            return None
        memories.append(dict(memory))
    weeks = min(
        own["weeks_together"] if own else 0, other["weeks_together"] if other else 0
    )
    love = (
        sum(
            m["romance"] * 0.55
            + m["like"] * 0.20
            + m["trust"] * 0.15
            + m.get("comfort", 0) * 0.10
            for m in memories
        )
        / 2
    )
    return dict(
        weight=(love / 100) ** 6 * (1 + min(480, weeks) / 960),
        love=love,
        weeks_together=weeks,
        moons_together=weeks / 4,
        feelings=memories,
    )


def current_partner(cat, lookup):
    other = lookup.get((cat.history.beginning or {}).get(PARTNER))
    return (
        other
        if same_afterlife(cat, other)
        and (other.history.beginning or {}).get(PARTNER) == cat.ID
        else None
    )


def can_replace(cat, other, value, lookup):
    current = current_partner(cat, lookup)
    if current is other:
        return False
    if current is None:
        return True
    prior = score(cat, current)
    return prior is not None and value["weight"] > prior["weight"] * 1.10


@contextmanager
def transaction(cats, game, rng):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    roster = list(cats)
    memo = {id(cat): cat for cat in roster}
    snapshots = [
        (
            cat,
            cat.history.beginning,
            deepcopy(cat.history.beginning),
            cat.mate,
            list(cat.mate),
            cat.previous_mates,
            list(cat.previous_mates),
            dict(cat.relationships),
            {
                key: (rel.mate, len(rel.log), feelings(cat, rel.cat_to))
                for key, rel in cat.relationships.items()
            },
            deepcopy(cat.inheritance.__dict__, memo)
            if cat.inheritance is not None
            else None,
        )
        for cat in roster
    ]
    events, prior_events = game.cur_events_list, list(game.cur_events_list)
    stream = rng.getstate()
    saved = switch_get_value(Switch.saved_clan)
    try:
        yield
    except BaseException:
        for (
            cat,
            history,
            value,
            mates,
            mate_ids,
            previous,
            previous_ids,
            rels,
            states,
            inheritance,
        ) in snapshots:
            if isinstance(history, dict):
                history.clear()
                history.update(value)
            cat.history.beginning = history
            mates[:] = mate_ids
            cat.mate = mates
            previous[:] = previous_ids
            cat.previous_mates = previous
            cat.relationships.clear()
            cat.relationships.update(rels)
            for key, (mated, length, values) in states.items():
                rel = rels[key]
                rel.mate = mated
                del rel.log[length:]
                for name, amount in values.items():
                    setattr(rel, name, amount)
            if inheritance is not None:
                cat.inheritance.__dict__.clear()
                cat.inheritance.__dict__.update(inheritance)
        events[:] = prior_events
        game.cur_events_list = events
        rng.setstate(stream)
        switch_set_value(Switch.saved_clan, saved)
        raise


def reunite(first, second, value, owner, game, chance):
    from scripts.event_class import Single_Event

    former = []
    for cat, partner in ((first, second), (second, first)):
        old = current_partner(cat, owner.all_cats)
        if old is not None and old is not partner:
            former.append(old)
        for identifier in list(cat.mate):
            other = owner.all_cats.get(identifier)
            if other is not None and other.dead and other is not partner:
                cat.unset_mate(other)
                for one, two in ((cat, other), (other, cat)):
                    relation = one.relationships.get(two.ID)
                    if relation is not None:
                        relation.mate = False
                if (other.history.beginning or {}).get(PARTNER) == cat.ID:
                    other.history.beginning.pop(PARTNER, None)
        cat.history.beginning = cat.history.beginning or {}
        cat.history.beginning[PARTNER] = partner.ID
    first.set_mate(second)
    changes = {}
    place = "StarClan" if str(first.status.group_ID) == "2" else "the Dark Forest"
    text = (
        f"“Did you save me a place?” {first.name} asks. "
        f"{second.name} shifts over, just enough for two. "
        f"Here in {place}, they’re mates again."
    )
    if former:
        names = " and ".join(str(cat.name) for cat in former)
        text += f" It means saying goodbye to {names}."
    for cat, partner in ((first, second), (second, first)):
        rel = cat.relationships.get(partner.ID) or cat.create_one_relationship(partner)
        rel.mate = True
        actual = changes[cat.ID] = {}
        for name, amount in (("romance", 5), ("like", 3), ("trust", 3), ("comfort", 5)):
            before = getattr(rel, name)
            setattr(rel, name, before + amount)
            actual[name] = getattr(rel, name) - before
        rel.log.append(text)
    details = dict(
        value,
        chance=chance,
        afterlife_group=str(first.status.group_ID),
        duration_observed_since_update=True,
        alternative_former_mates_considered=True,
        previous_afterlife_partner_ids=[cat.ID for cat in former],
        relationship_changes=changes,
        ww_tick=clock(game).tick,
        private=True,
    )
    player = game.clan.your_cat
    present = player in (first, second) or same_afterlife(player, first)
    cast = [first, second, *former]
    if present and player not in cast:
        cast.append(player)
    brook_record_life(
        cast,
        game.clan.age,
        game.clan.name,
        "afterlife_mates_reunited",
        text,
        details,
        key=f"afterlife-reunion:{first.ID}:{second.ID}:{clock(game).tick}",
        observers=[cat.ID for cat in cast],
    )
    if present:
        game.cur_events_list.append(
            Single_Event(
                text,
                ["relation", "birth_death"],
                [first.ID, second.ID, *[cat.ID for cat in former]],
            )
        )


def monthly(owner, game, *, rng=random):
    now = clock(game)
    candidates = {}
    for cat in owner.all_cats.values():
        if not cat.dead or (cat.history.beginning or {}).get(CHECKED) == now.moon:
            continue
        values = book(cat)
        ids = set(cat.mate) | set(cat.previous_mates) | set(values or {})
        for identifier in sorted(ids):
            other = owner.all_cats.get(identifier)
            if (
                not same_afterlife(cat, other)
                or (other.history.beginning or {}).get(CHECKED) == now.moon
            ):
                continue
            value = score(cat, other)
            if (
                value is not None
                and can_replace(cat, other, value, owner.all_cats)
                and can_replace(other, cat, value, owner.all_cats)
            ):
                key = tuple(sorted((cat.ID, other.ID)))
                candidates[key] = (*[owner.all_cats[i] for i in key], value)
    if not candidates:
        return 0
    count = 0
    with transaction(owner.all_cats.values(), game, rng):
        remaining = [candidates[key] for key in sorted(candidates)]
        attempted = set()
        while remaining:
            weights = [row[2]["weight"] for row in remaining]
            point = rng.random() * sum(weights)
            index = len(remaining) - 1
            for i, weight in enumerate(weights):
                point -= weight
                if point <= 0:
                    index = i
                    break
            first, second, value = remaining.pop(index)
            if first.ID in attempted or second.ID in attempted:
                continue
            attempted.update((first.ID, second.ID))
            for cat in (first, second):
                cat.history.beginning = cat.history.beginning or {}
                cat.history.beginning[CHECKED] = now.moon
            chance = min(0.40, 0.18 + min(480, value["weeks_together"]) / 2400)
            if rng.random() < chance:
                reunite(first, second, value, owner, game, chance)
                count += 1
    return count


def after_turn(game):
    from scripts.cat.cats import Cat

    for cat in tuple(Cat.all_cats.values()):
        if cat.dead or cat.faded:
            continue
        current = partners(cat, Cat, game)
        for other in current:
            touch(cat, other, game)
        for identifier, value in list((book(cat) or {}).items()):
            other = Cat.all_cats.get(identifier)
            if (
                other is not None
                and not other.dead
                and other not in current
                and isinstance(value, dict)
                and value.get("active_since_tick") is not None
            ):
                close(cat, other, game, "breakup")
    if clock(game).moon_boundary:
        monthly(Cat, game)
