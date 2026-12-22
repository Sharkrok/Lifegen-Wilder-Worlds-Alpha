from contextlib import contextmanager
from copy import deepcopy
import random

from integration.quarter_moon.clock import Calendar
from .hearing_jurisdiction import current_group, member, official
from .life_events import brook_record_life
from .object_graph import Graph
from .services import optional_callback, rank

KEY = "ww_leader_families"
CHILD = "brook_leader_child"
SELF_SERVING = frozenset(
    (
        "bloodthirsty",
        "cunning",
        "sneaky",
        "ambitious",
        "shameless",
        "arrogant",
        "cold",
        "vengeful",
        "manipulative",
        "bullying",
        "bossy",
        "smug",
        "secretive",
    )
)
PRINCIPLED = frozenset(
    ("righteous", "responsible", "compassionate", "gentle", "empathetic", "wise")
)


def clock(game):
    return Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))


def parent_index(owner, game):
    from integration.core_features.family_records import private_births
    from .affectionate_gifts import public_parents

    births, uncertain = private_births(game)
    hidden = set(owner.all_cats) if uncertain else {row.kit for row in births}
    return {
        str(cat.ID): {
            str(parent)
            for parent in (
                set(getattr(cat, "adoptive_parents", ()) or ())
                if str(cat.ID) in hidden
                else public_parents(cat)
            )
        }
        for cat in owner.all_cats.values()
    }


def connection(leader, candidate, parents):
    a, b = str(leader.ID), str(candidate.ID)
    if a == b:
        return None
    pa, pb = parents.get(a, set()), parents.get(b, set())
    if a in pb:
        return (
            "adoptive child"
            if a in getattr(candidate, "adoptive_parents", ())
            else "child"
        )
    if b in pa:
        return "parent"
    if pa & pb:
        return "sibling"
    ga = set().union(*(parents.get(parent, set()) for parent in pa)) if pa else set()
    gb = set().union(*(parents.get(parent, set()) for parent in pb)) if pb else set()
    if a in gb:
        return "grandchild"
    if b in ga:
        return "grandparent"
    if pa & gb:
        return "niece or nephew"
    if pb & ga:
        return "aunt or uncle"
    if ga & gb:
        return "cousin"
    if b in getattr(leader, "mate", ()) and a in getattr(candidate, "mate", ()):
        return "mate"
    return None


def weight(leader, candidate, kinship):
    if kinship is None:
        return 1.0
    relation = leader.relationships.get(str(candidate.ID))
    if relation is not None and min(relation.like, relation.trust) < -30:
        return 1.0
    close = kinship in ("child", "adoptive child", "parent", "sibling", "mate")
    trait = str(leader.personality.trait).lower()
    value = (
        (2.0 if close else 1.5)
        if trait in SELF_SERVING
        else (1.15 if close else 1.05)
        if trait in PRINCIPLED
        else (1.5 if close else 1.2)
    )
    if relation is not None and min(relation.like, relation.trust) >= 60:
        value += 0.25
    return min(2.5, value)


def selection_context(game, candidates, group="1", *, owner=None, parents=None):
    world = game.clan
    if owner is None:
        leader = getattr(world, "leader", None) if group == "1" else None
        if group == "1" and leader is None:
            return None
        from scripts.cat.cats import Cat

        owner = Cat
    leader = official(owner, world, group, "leader")
    if leader is None or rank(leader) != "leader":
        return None
    parents = parent_index(owner, game) if parents is None else parents
    kinships = {str(cat.ID): connection(leader, cat, parents) for cat in candidates}
    return dict(
        leader=leader,
        group=group,
        clan=world,
        tick=clock(game).tick,
        candidates=tuple(candidates),
        kinships=kinships,
        family_weights={
            str(cat.ID): weight(leader, cat, kinships[str(cat.ID)])
            for cat in candidates
        },
    )


def ledger(game):
    from integration.core_features import journal

    value = getattr(game.clan, "_ww_journal", None) or journal.load(
        game, from_save=False
    )
    if value.error or value.save_error:
        raise ValueError("The family history journal needs review.")
    return value


def read(state):
    value = state.extra.get(KEY, dict(schema=1, processed_moon=None, appointments=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("appointments"), list)
    ):
        raise ValueError("The saved leader-family history needs review.")
    return deepcopy(value)


@contextmanager
def transaction(state, game, rng, *, get_saved=None, set_saved=None):
    extra, dirty = state.extra, state.dirty
    feed, old_feed = game.cur_events_list, list(game.cur_events_list)
    moment, native_moment = rng.getstate(), random.getstate()
    saved = get_saved() if get_saved else None
    touched = {}
    relations = Graph()

    def touch(cat):
        if cat.ID in touched:
            return
        relations.relationships(cat)
        touched[cat.ID] = (
            cat,
            cat.history.beginning,
            deepcopy(vars(cat.personality)),
        )
        cat.history.beginning = (
            deepcopy(cat.history.beginning) if cat.history.beginning is not None else {}
        )

    try:
        yield touch
        if game.cur_events_list is not feed:
            raise ValueError("The family event feed changed during the turn.")
        state.dirty = True
        if set_saved:
            set_saved(False)
    except BaseException:
        state.extra, state.dirty = extra, dirty
        for cat, history, personality in touched.values():
            cat.history.beginning = history
            vars(cat.personality).clear()
            vars(cat.personality).update(personality)
        relations.restore()
        feed[:] = old_feed
        game.cur_events_list = feed
        rng.setstate(moment)
        random.setstate(native_moment)
        if set_saved:
            set_saved(saved)
        raise


def present(cat, group, game):
    away = optional_callback(game, "native.camp.away_on_journey")
    return (
        member(cat, group)
        and cat.in_camp
        and not cat.status.is_lost(group)
        and not cat.not_working()
        and (away is None or not away(cat))
    )


def observed(game, group):
    return present(game.clan.your_cat, group, game)


def record(
    cats, game, now, kind, text, details, touch, *, key, private=False, witnesses=None
):
    unique = {str(cat.ID): cat for cat in cats}
    group = current_group(cats[0], game.clan)
    recipients = (
        {str(cat.ID) for cat in witnesses} if witnesses is not None else set(unique)
    )
    if not private and observed(game, group):
        unique[str(game.clan.your_cat.ID)] = game.clan.your_cat
        recipients.add(str(game.clan.your_cat.ID))
    if private:
        recipients = {str(cats[0].ID)}
    for ident in recipients:
        touch(unique[ident])
    from .clan_relations import groups

    location = groups(game.clan)[group].name
    brook_record_life(
        unique.values(),
        now.moon,
        location,
        kind,
        text,
        dict(details, ww_tick=now.tick, private=private),
        key=key,
        recipients=recipients,
    )


def change(one, two, values, text, touch):
    touch(one)
    touch(two)
    if str(two.ID) not in one.relationships:
        one.create_one_relationship(two)
    relation = one.relationships[str(two.ID)]
    actual = {}
    for field, amount in values.items():
        before = getattr(relation, field)
        setattr(relation, field, max(-100, min(100, before + amount)))
        actual[field] = getattr(relation, field) - before
    relation.log.append(text)
    return actual


def comparison(child, speaker, parent):
    from dialogue.voices import disposition, temperament

    if speaker is parent:
        remark = "At your age I used to do exactly the same thing."
    elif disposition(speaker, child) == "hostile":
        remark = f"Think you’ll get nine lives just for being {parent.name}’s kit?"
    elif speaker.moons < 6:
        remark = f"You walk just like {parent.name}! Does that mean you get to be leader next?"
    elif disposition(speaker, child) in ("friendly", "close", "devoted"):
        remark = f"You flick your ears just like {parent.name} when you’re thinking."
    else:
        remark = f"You sound more like {parent.name} every day."

    if child.moons < 6:
        response = "I don’t walk like that!" if speaker is not parent and speaker.moons < 6 else "I’m me!"
    elif disposition(child, speaker) == "hostile":
        response = "Say that again and see what happens."
    elif temperament(child) == "quiet":
        response = "Does anyone ever see me?"
    elif temperament(child) == "wry":
        response = "Funny. I could’ve sworn I had a name of my own."
    else:
        response = "Would you stop comparing us? Just once?"
    return f"“{remark}” {speaker.name} says. {child.name}’s ears flatten. “{response}”"


def resentment_chance(child, parent):
    relation = child.relationships.get(str(parent.ID))
    chance = 0.025 + (
        0.05 if str(child.personality.trait).lower() in SELF_SERVING else 0
    )
    if relation is not None:
        if min(relation.like, relation.trust) < 0:
            chance += 0.04
        elif min(relation.like, relation.trust) >= 60:
            chance -= 0.015
    return max(0.005, min(0.15, chance))


def childhood(owner, game, rng, parent, children, group, now, touch):
    notices, involved = [], {}
    royal = {str(cat.ID) for cat in children}
    roster = [cat for cat in owner.all_cats.values() if present(cat, group, game)]
    for child in children:
        touch(child)
        marker = child.history.beginning.setdefault(CHILD, {})
        if not isinstance(marker, dict):
            raise ValueError("A saved leader-child history needs review.")
        marker.update(parent=str(parent.ID), group=group)
        peers = [
            cat
            for cat in roster
            if str(cat.ID) not in royal
            and 1 <= cat.moons < 12
            and abs(cat.moons - child.moons) <= 3
        ]
        interested = [
            cat
            for cat in peers
            if getattr(cat.relationships.get(child.ID), "like", 0) >= -20
            and getattr(cat.relationships.get(parent.ID), "respect", 0) >= 0
        ]
        if interested and rng.random() < 0.35:
            peer = rng.choice(interested)
            text = (f"{peer.name} edges closer to {child.name}. "
                    f"“When {parent.name} calls a meeting, do you ever know what it’s about before the rest of us?”")
            actual = change(peer, child, {"respect": 4}, text, touch)
            marker["awe_events"] = marker.get("awe_events", 0) + 1
            record(
                [child, peer, parent],
                game,
                now,
                "Leader-child peer awe",
                text,
                dict(
                    parent=str(parent.ID), peer=str(peer.ID), relationship_change=actual
                ),
                touch,
                key=f"leader-awe|{group}|{parent.ID}|{child.ID}|{now.tick}",
                witnesses=[
                    child,
                    peer,
                    *([parent] if present(parent, group, game) else []),
                ],
            )
            if observed(game, group):
                notices.append(text)
                involved.update((cat.ID, cat) for cat in (child, peer, parent))
        if marker.get("dark_hearted") or rng.random() >= resentment_chance(
            child, parent
        ):
            continue
        speakers = [
            cat
            for cat in roster
            if cat is not child and cat is not parent and cat.moons >= 1
        ]
        speaker = rng.choice(peers or speakers) if peers or speakers else parent
        public = comparison(child, speaker, parent)
        private = (
            f"Long after the others have gone, {child.name} is still thinking about {parent.name}. "
            "If the leader were gone, would anyone finally notice whose pawprints these are?"
        )
        changes = change(
            child, parent, dict(respect=-5, trust=-3, comfort=-4), private, touch
        )
        before = dict(
            aggression=child.personality.aggression,
            lawfulness=child.personality.lawfulness,
        )
        child.personality.aggression += 1
        child.personality.lawfulness -= 1
        after = dict(
            aggression=child.personality.aggression,
            lawfulness=child.personality.lawfulness,
        )
        marker.update(
            dark_hearted=True, disdain_moon=now.moon, comparison_speaker=str(speaker.ID)
        )
        record(
            [child, speaker, parent],
            game,
            now,
            "Leader-parent comparisons",
            public,
            dict(parent=str(parent.ID), speaker=str(speaker.ID)),
            touch,
            key=f"leader-comparison|{parent.ID}|{child.ID}|{now.tick}",
            witnesses=[
                child,
                speaker,
                *([parent] if present(parent, group, game) else []),
            ],
        )
        record(
            [child, parent, speaker],
            game,
            now,
            "Leader-parent resentment",
            private,
            dict(
                parent=str(parent.ID),
                dark_hearted=True,
                before=before,
                after=after,
                relationship_change=changes,
                major_life_event=True,
            ),
            touch,
            private=True,
            key=f"leader-resentment|{parent.ID}|{child.ID}|{now.tick}",
        )
        if observed(game, group):
            notices.append(public)
            if game.clan.your_cat is child:
                notices.append(private)
            involved.update((cat.ID, cat) for cat in (child, speaker, parent))
    return notices, involved


def advance(owner, game, rng, *, event_factory, get_saved=None, set_saved=None):
    now = clock(game)
    if not now.moon_boundary:
        return False
    state = ledger(game)
    with state.lock:
        value = read(state)
        if value["processed_moon"] == now.moon:
            return False
        parents = parent_index(owner, game)
        groups = {
            group
            for cat in owner.all_cats.values()
            if (group := current_group(cat, game.clan)) is not None
        }
        with transaction(
            state, game, rng, get_saved=get_saved, set_saved=set_saved
        ) as touch:
            leaders = [
                parent
                for group in sorted(groups)
                if (parent := official(owner, game.clan, group, "leader")) is not None
                and rank(parent) == "leader"
            ]
            families = {}
            for child in owner.all_cats.values():
                home = current_group(child, game.clan)
                if (
                    not 1 <= child.moons < 12
                    or home is None
                    or not present(child, home, game)
                ):
                    continue
                known = [
                    parent
                    for parent in leaders
                    if str(parent.ID) in parents.get(str(child.ID), ())
                ]

                known.sort(key=lambda parent: current_group(parent, game.clan) != home)
                if known:
                    families.setdefault((home, str(known[0].ID)), []).append(child)
            for (group, ident), children in families.items():
                parent = owner.all_cats[ident]
                notices, involved = childhood(
                    owner, game, rng, parent, children, group, now, touch
                )
                if notices:
                    game.cur_events_list.append(
                        event_factory(
                            " ".join(notices), ["relation", "misc"], list(involved)
                        )
                    )
            value["processed_moon"] = now.moon
            state.extra = dict(state.extra, **{KEY: value})
    return True


def appointment(
    owner,
    game,
    proof,
    *,
    event_factory,
    rng,
    get_saved=None,
    set_saved=None,
    announcement=None,
):
    context, chosen = proof.get("family"), proof["chosen"]
    if (
        context is None
        or context["clan"] is not game.clan
        or context["tick"] != clock(game).tick
        or chosen is not official(owner, game.clan, context["group"], "deputy")
        or rank(chosen) != "deputy"
        or context["leader"]
        is not official(owner, game.clan, context["group"], "leader")
    ):
        return False
    kinship = context["kinships"].get(str(chosen.ID))
    if (
        kinship is None
        or context["family_weights"][str(chosen.ID)] <= 1
        or not any(kind is None for kind in context["kinships"].values())
    ):
        return False
    now = clock(game)
    leader, group = context["leader"], context["group"]
    uid = f"family-deputy|{group}|{leader.ID}|{chosen.ID}|{now.tick}"
    state = ledger(game)
    with state.lock:
        value = read(state)
        if any(row.get("id") == uid for row in value["appointments"]):
            return False
        text = (
            f"{leader.name} appoints their {kinship}, {chosen.name}, as deputy. "
            "Their family bond weighs in the decision, although other qualified warriors were considered."
        )
        amended = None
        with transaction(
            state, game, rng, get_saved=get_saved, set_saved=set_saved
        ) as touch:
            row = dict(
                id=uid,
                leader=str(leader.ID),
                deputy=str(chosen.ID),
                group=group,
                tick=now.tick,
                kinship=kinship,
                weights=dict(proof["weights"]),
                candidates=[str(cat.ID) for cat in context["candidates"]],
            )
            value["appointments"].append(row)
            record(
                [chosen, leader],
                game,
                now,
                "Family-favored deputy appointment",
                text,
                dict(row, major_life_event=True),
                touch,
                key=uid,
            )
            if observed(game, group):
                if announcement is None:
                    game.cur_events_list.append(
                        event_factory(
                            text, ["ceremony", "relation"], [leader.ID, chosen.ID]
                        )
                    )
                else:
                    note = (
                        f"{chosen.name} is {leader.name}’s {kinship}; their family bond weighs in "
                        "the choice, although other qualified warriors were considered."
                    )
                    amended = str(announcement.text).rstrip() + " " + note
            state.extra = dict(state.extra, **{KEY: value})
        if amended is not None:
            announcement.text = amended
    return True


def deputy_check(game, owner, rng, native):
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if current_group(game.clan.your_cat, game.clan) != "1":
        return None
    from .leadership_journey import savepoint
    from .deputy_appointments import vacancy

    if not vacancy(owner, game, "1"):
        return native()
    with savepoint(owner, game, rng):
        before, world = game.clan.deputy, game.clan
        feed_start = len(game.cur_events_list)
        previous = getattr(game, "_ww_deputy_choice", None)
        had_choice = hasattr(game, "_ww_deputy_choice")
        game._ww_deputy_choice = None
        try:
            result = native()
            proof = game._ww_deputy_choice
            if (
                game.clan is world
                and world.deputy is not before
                and proof is not None
                and proof["chosen"] is world.deputy
            ):
                if member(before, "1") and rank(before) == "deputy":
                    from scripts.cat.enums import CatRank

                    before.rank_change(CatRank.WARRIOR, resort=True)
                appointment(
                    owner,
                    game,
                    proof,
                    event_factory=Single_Event,
                    rng=rng,
                    get_saved=lambda: switch_get_value(Switch.saved_clan),
                    set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
                    announcement=game.cur_events_list[-1]
                    if len(game.cur_events_list) > feed_start
                    else None,
                )
                from .leadership_discussion import record as record_decision

                record_decision(
                    owner,
                    game,
                    official(owner, world, "1", "leader"),
                    world.deputy,
                    proof["weights"],
                    mentored=bool(
                        world.deputy.apprentice or world.deputy.former_apprentices
                    ),
                    selection=proof,
                    announcement=game.cur_events_list[-1]
                    if len(game.cur_events_list) > feed_start
                    else None,
                )
            return result
        finally:
            if had_choice:
                game._ww_deputy_choice = previous
            elif hasattr(game, "_ww_deputy_choice"):
                delattr(game, "_ww_deputy_choice")


def after_turn(game):
    from scripts.cat.cats import Cat
    from scripts.event_class import Single_Event
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    return advance(
        Cat,
        game,
        random,
        event_factory=Single_Event,
        get_saved=lambda: switch_get_value(Switch.saved_clan),
        set_saved=lambda value: switch_set_value(Switch.saved_clan, value),
    )
