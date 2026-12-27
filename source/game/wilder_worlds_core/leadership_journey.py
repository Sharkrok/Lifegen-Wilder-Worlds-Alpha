from contextlib import contextmanager
import random

from integration.quarter_moon.clock import Calendar
from .clan_relations import FOUNDING_GROUP, groups
from .hearing_jurisdiction import current_group, member, official, shunned, case_group
from .services import optional_callback, rank
from .life_events import brook_record_life
from .object_graph import Graph
from .warrior_code import keeps

KEY = "brook_leadership_journey"
PLAN = "_ww_leadership_journeys"
PROMOTING = "_ww_leadership_promoting"


def tick(game):
    return Calendar.load(game.clan.age, game.clan._ww_weekly_clock).tick


def book(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning.setdefault(KEY, dict(schema=1))


def eligible(cat, group, game):
    if not member(cat, group) or shunned(cat, group):
        return False
    from .hearings import read
    from .probation_review import review

    row = read(cat, game.clan.age)
    return not (
        row
        and case_group(row) == group
        and row.get("decision") == "probation"
        and row["stage"] == "resolved"
        and review(row, game.clan.age, allow_legacy=True) != "completed"
    )


def vacant(owner, game, group):
    holder = official(owner, game.clan, group, "leader")
    if holder is not None and rank(holder) == "leader":
        return False
    return not any(
        member(cat, group) and rank(cat) == "leader" for cat in owner.all_cats.values()
    )


def ordinary_successor(cat, group, game):
    callback = optional_callback(game, "native.leadership.ordinary_successor")
    return callback(cat, group=group) if callback is not None else True


def permitted(game, cat):
    return not hasattr(game, PLAN) or getattr(game, PROMOTING, None) is cat


def council_choice(owner, group, game):
    """Each adult backs the candidate they most trust to speak for the Clan."""
    adults = [c for c in owner.all_cats.values() if member(c, group) and c.in_camp
              and c.moons >= 12 and not shunned(c, group)]
    choices = [c for c in adults if rank(c) in ("warrior", "deputy")
               and eligible(c, group, game) and available(c, group, game)
               and ordinary_successor(c, group, game)]
    if not choices:
        return None
    votes = {c.ID: 0 for c in choices}
    for voter in adults:
        best = None
        for cat in choices:
            if cat is voter:
                continue
            bond = voter.relationships.get(cat.ID)
            confidence = bond.trust * 2 + bond.respect + bond.like if bond else 0
            if confidence > 0:
                best = max(best or (), (confidence, cat.experience, cat.ID))
        if best:
            votes[best[-1]] += 1
    return max(choices, key=lambda c: (votes[c.ID], rank(c) == "deputy", c.experience, c.ID))


def begin(game, owner):

    plans = []
    for group in groups(game.clan):
        if group is None or not vacant(owner, game, group):
            continue
        actor = game.clan.your_cat
        request = (actor.history.beginning or {}).get(KEY, {})
        manual = (
            request.get("manual_request") is True
            and request.get("outcome")
            not in ("completed", "contact_deferred", "cancelled")
            and request.get("group") == group
            and current_group(actor, game.clan) == group
        )
        candidate = actor if manual else official(owner, game.clan, group, "deputy")
        if not manual and not keeps(game.clan, "successor"):
            candidate = council_choice(owner, group, game)
        if eligible(candidate, group, game) and ordinary_successor(
            candidate, group, game
        ):
            plans.append((group, candidate, manual))
    setattr(game, PLAN, plans)


def cleanup(game):
    for name in (PLAN, PROMOTING):
        if hasattr(game, name):
            delattr(game, name)


def available(cat, group, game):
    if (
        not member(cat, group)
        or shunned(cat, group)
        or cat.not_working()
        or not cat.in_camp
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return not (away is not None and away(cat))


def enemies(cat, owner, game, group):
    plot = optional_callback(game, "native.leadership.plotting_enemies")
    plotted = {str(c.ID) for c in plot(cat)} if plot is not None else set()
    result = []
    for other in owner.all_cats.values():
        if (
            other is cat
            or other.dead
            or other.faded
            or other.moons < 12
            or other.not_working()
        ):
            continue
        if str(other.status.group_ID) != group and not other.status.is_near(group):
            continue
        relation = other.relationships.get(cat.ID)
        if str(other.ID) in plotted or (
            relation and min(relation.like, relation.trust) <= -60
        ):
            result.append(other)
    return result


def change(first, second, amounts, text):
    relation = first.relationships.get(second.ID) or first.create_one_relationship(
        second
    )
    actual = {}
    for field, amount in amounts:
        before = getattr(relation, field)
        setattr(relation, field, max(-100, min(100, before + amount)))
        actual[field] = getattr(relation, field) - before
    relation.log.append(text)
    return actual


def notice(cat, game, text, involved, *, health=False, details=None):
    from scripts.event_class import Single_Event

    location = groups(game.clan)[str(cat.status.group_ID)].name
    brook_record_life(
        involved,
        game.clan.age,
        location,
        "leadership_journey",
        text,
        dict(details or {}, ww_tick=tick(game), clan_group=str(cat.status.group_ID)),
    )
    if str(cat.status.group_ID) == current_group(game.clan.your_cat, game.clan):
        game.cur_events_list.append(
            Single_Event(
                text,
                ["ceremony", "health"] if health else ["ceremony"],
                [c.ID for c in involved],
            )
        )


@contextmanager
def savepoint(
    owner,
    game,
    rng,
    *,
    participants=None,
    history_participants=None,
    journal_readonly=(),
    graph=None,
):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if graph is None:
        graph = Graph()
    from .read_queries import patrol_batch

    patrol = patrol_batch() is not None
    graph.object(game)
    # Neighboring Clans publish a replacement ledger via neighbor_life.write.
    # An automatic crew needs the original ledger back on failure, including
    # its top-level keys, without traversing every past event at each stop.
    graph.object(game.clan, shallow_fields=("_ww_neighbor_life",) if patrol else ())
    graph.visit(owner.all_cats)
    for name in ("all_cats_list", "ordered_cat_list"):
        if hasattr(owner, name):
            graph.visit(getattr(owner, name))
    journal = getattr(game.clan, "_ww_journal", None)
    graph.object(journal, shallow_fields=journal_readonly)
    registered = tuple(owner.all_cats.values())
    scoped = (
        registered
        if participants is None
        else tuple({id(cat): cat for cat in participants}.values())
    )
    if any(owner.all_cats.get(cat.ID) is not cat for cat in scoped):
        raise ValueError("The action participants are no longer registered.")
    history_cats = (
        registered if history_participants is None else tuple(history_participants)
    )
    if any(owner.all_cats.get(cat.ID) is not cat for cat in history_cats):
        raise ValueError("The action history holders are no longer registered.")
    automatic = patrol or getattr(game, "_ww_weekly_turn_processing", False)
    history_snapshot = graph.history if automatic else graph.object
    saved_histories = {id(cat) for cat in history_cats}
    for cat in history_cats:
        history_snapshot(cat.history)
    for cat in scoped:
        graph.object(cat)
        if id(cat) not in saved_histories:
            history_snapshot(cat.history)
        for name in (
            "status",
            "name",
            "pelt",
            "skills",
            "personality",
            "inheritance",
        ):
            graph.object(getattr(cat, name, None))

        skills = getattr(cat, "skills", None)
        for slot in ("primary", "secondary"):
            graph.object(getattr(skills, slot, None))
        for relation in cat.relationships.values():
            graph.object(relation)
    native_state, state = random.getstate(), rng.getstate()
    flags = [
        (key, switch_get_value(key)) for key in (Switch.saved_clan, Switch.new_leader)
    ]
    try:
        yield
        switch_set_value(Switch.saved_clan, False)
    except BaseException:
        graph.restore()
        random.setstate(native_state)
        rng.setstate(state)
        for key, value in flags:
            switch_set_value(key, value)
        raise


def request(cat, owner, game):

    if (
        cat is not game.clan.your_cat
        or not hasattr(game.clan, "_ww_weekly_clock")
        or getattr(game, PROMOTING, None) is cat
    ):
        return False
    group = current_group(cat, game.clan)
    if (
        group is None
        or not vacant(owner, game, group)
        or not eligible(cat, group, game)
        or not ordinary_successor(cat, group, game)
    ):
        return False
    with savepoint(owner, game, random):
        row = book(cat)
        if row.get("outcome") != "queued" or row.get("group") != group:
            row.update(
                group=group,
                outcome="queued",
                manual_request=True,
                requested_tick=tick(game),
            )
            notice(
                cat,
                game,
                "You prepare to make your leadership journey next week. A medicine cat will guide you when you are both fit to travel.",
                [cat],
                details=dict(outcome="queued"),
            )
    return True


def attempt(cat, group, owner, game, commit, *, rng=random):
    now = tick(game)
    if (cat.history.beginning or {}).get(KEY, {}).get("attempt_tick") == now:
        return False
    with savepoint(owner, game, rng):
        row = book(cat)
        row.update(group=group, attempt_tick=now)
        mc = cat is game.clan.your_cat
        if not available(cat, group, game):
            row["outcome"] = "waiting_for_recovery"
            text = (
                "You must be fit to travel before making your leadership journey. For now, the ceremony waits."
                if mc
                else f"{cat.name} must be fit to travel before making the leadership journey. The ceremony waits."
            )
            notice(
                cat,
                game,
                text,
                [cat],
                health=True,
                details=dict(outcome=row["outcome"]),
            )
            return False
        guides = [
            c
            for c in owner.all_cats.values()
            if c is not cat and rank(c) == "medicine cat" and available(c, group, game)
        ]
        escort = max(guides, key=lambda c: (c.experience, str(c.ID)), default=None)
        if escort is None:
            row["outcome"] = "waiting_for_escort"
            notice(
                cat,
                game,
                (
                    "You wait for a medicine cat to guide your leadership journey; no eligible escort is available."
                    if mc
                    else f"{cat.name} waits for a medicine cat to guide the leadership journey; no eligible escort is available."
                ),
                [cat],
                details=dict(outcome=row["outcome"]),
            )
            return False
        threats = enemies(cat, owner, game, group)
        chance = min(0.08, 0.005 + 0.012 * len(threats))
        row.update(escort_id=str(escort.ID), ambush_chance=chance)
        if rng.random() < chance:
            attacker = rng.choice(threats) if threats else None
            threat = str(attacker.name) if attacker is not None else "A predator"
            interrupted = (
                cat.experience + escort.experience
                < (attacker.experience if attacker else 60) * 1.1
                or rng.random() < 0.35
            )
            line = f"{threat} ambushes {cat.name} and {escort.name} on the leadership journey. "
            line += (
                f"{escort.name} helps the injured successor retreat; the ceremony must wait until they can travel safely."
                if interrupted
                else "Together they fight their way clear and continue toward the Moonpool."
            )
            involved = [cat, escort] + ([attacker] if attacker is not None else [])
            if attacker is not None:
                row["attacker_id"] = str(attacker.ID)
                for witness in (cat, escort):
                    change(
                        witness,
                        attacker,
                        (("like", -8), ("trust", -10), ("comfort", -5)),
                        line,
                    )
                change(attacker, cat, (("like", -2), ("trust", -2)), line)
            change(cat, escort, (("like", 5), ("trust", 5), ("respect", 3)), line)
            if interrupted:
                cat.get_injured("claw-wound", event_triggered=True)
                row["outcome"] = "interrupted"
                notice(
                    cat,
                    game,
                    line,
                    involved,
                    health=True,
                    details=dict(outcome="interrupted", escort_id=escort.ID),
                )
                return False
            notice(
                cat,
                game,
                line,
                involved,
                details=dict(outcome="escaped", escort_id=escort.ID),
            )
        trait = str(cat.personality.trait).lower()
        feelings = (
            "Every rustle makes you pause, and you are grateful for the steady sound of your escort beside you."
            if trait in ("nervous", "careful", "insecure", "cowardly")
            else "You keep your head high, but the weight of every cat who will depend on you makes this more than a triumph."
            if trait in ("bold", "ambitious", "arrogant", "confident")
            else "Pride and uncertainty travel beside you; you try to imagine how your decisions will shape the cats waiting at home."
        )
        text = (
            f"You leave camp beside {escort.name}, who guides you toward the Moonpool where all the Clans meet the ancestors. {feelings} When the path narrows, {escort.name} waits for you rather than pressing ahead. At last you settle beside the Moonpool, ready to accept the lives and responsibilities that will bind you to your Clan."
            if mc
            else f"{cat.name} leaves camp beside {escort.name} to make the leadership journey. The medicine cat guides the successor to the Moonpool to meet the ancestors."
        )
        row.update(outcome="arrived", journey_text=text)
        change(cat, escort, (("like", 5), ("trust", 5), ("respect", 3)), text)
        change(escort, cat, (("respect", 3), ("trust", 2)), text)
        notice(
            cat,
            game,
            text,
            [cat, escort],
            details=dict(outcome="arrived", escort_id=escort.ID),
        )
        previous = rank(cat)
        setattr(game, PROMOTING, cat)
        try:
            commit()
        finally:
            if hasattr(game, PROMOTING):
                delattr(game, PROMOTING)
        if rank(cat) != "leader" or not member(cat, group):
            raise ValueError(
                "The leadership ceremony did not appoint its waiting successor."
            )
        row = book(cat)
        if row.get("manual_request") is True:
            from .role_management import record_manual

            record_manual(cat, previous, game)
        deferred = bool(cat.history.beginning.get("brook_prophecy_pending_lives"))
        row.update(
            outcome="contact_deferred" if deferred else "completed", completed_tick=now
        )
        return True


def finish(game, events, owner):
    from scripts.cat.enums import CatRank
    from .role_management import _promote_leader

    plans = getattr(game, PLAN, ())
    for group, cat, manual in plans:
        if (
            not vacant(owner, game, group)
            or not eligible(cat, group, game)
            or not ordinary_successor(cat, group, game)
            or owner.all_cats.get(cat.ID) is not cat
        ):
            continue
        if manual:
            if cat is not game.clan.your_cat or current_group(cat, game.clan) != group:
                continue
        elif not keeps(game.clan, "successor"):
            if rank(cat) not in ("deputy", "warrior"):
                continue
        elif (
            official(owner, game.clan, group, "deputy") is not cat
            or rank(cat) != "deputy"
        ):
            continue
        commit = (
            (lambda: events.perform_ceremonies(cat))
            if group == FOUNDING_GROUP and not manual and rank(cat) == "deputy"
            else (lambda: _promote_leader(cat, group, owner, game))
        )
        if attempt(cat, group, owner, game, commit) and not manual and not keeps(game.clan, "successor"):
            text = ("The Clan chose you to lead. Even the cats who spoke against you are waiting to hear your first words."
                    if cat is game.clan.your_cat else
                    f"One voice after another spoke up for {cat.name}. The Clan has its chosen leader.")
            notice(cat, game, text, [cat], details=dict(outcome="council_choice"))
    leader = official(owner, game.clan, FOUNDING_GROUP, "leader")
    if leader is not None and rank(leader) == "leader":
        import i18n
        from scripts.events_module.text_adjust import event_text_adjust

        raw = i18n.t("defaults.warn_no_leader")
        warnings = {raw, event_text_adjust(owner, raw, clan=game.clan)}
        game.cur_events_list[:] = [
            event for event in game.cur_events_list if event.text not in warnings
        ]
