from copy import deepcopy

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.leader_lives import counter
from wilder_worlds_core.services import rank
from . import records
from .controller import HISTORY, require
from .eligibility import SILVERPELT
from .journeys import JourneyEngine
from .journey_transaction import atomic


def attempt_serial(cat):
    value = getattr(cat, "_ww_silverpelt_guard_serial", 0)
    require(
        type(value) is int and value >= 0, "The life protection attempt needs review"
    )
    return value


def eligible(cat, owner, game):

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or SILVERPELT not in runtime.selected:
        return None
    cats = list(owner.all_cats_list)
    require(
        len({str(c.ID) for c in cats}) == len(cats)
        and all(owner.all_cats.get(c.ID) is c for c in cats)
        and any(c is cat for c in cats),
        "The protected cat identity needs review",
    )
    clock = Calendar.load(game.clan.age, getattr(game.clan, "_ww_weekly_clock", None))
    state = records.read(cats, str(game.clan.name), clock.moon)
    engine = JourneyEngine(state, runtime.selected, game)
    if not engine.gift(cat, owner, game, "life_guard"):
        return None
    active = state["active"]
    require(
        all(
            active.get(field, 0) <= clock.tick
            for field in ("ww_stage_tick", "ww_started_tick")
        ),
        "The protected prophecy date is later than the current week",
    )
    if "a-thousand-moons" in runtime.selected:
        from expansions.a_thousand_moons.lifespan import at_cap

        if at_cap(cat.moons):
            return None
    lives = counter(cat, game)
    if lives.authority() is not None:
        remaining = lives.remaining
        require(
            type(remaining) is int and -9 <= remaining <= 9,
            "The protected leader life counter needs review",
        )
    return state


def protect(
    cat, owner, game, rng, *, event_factory, get_saved, set_saved, inheritance=None
):
    state = eligible(cat, owner, game)
    if state is None:
        return False
    clan, player, leader = (
        game.clan,
        game.clan.your_cat,
        getattr(game.clan, "leader", None),
    )
    runtime = game._wilder_worlds_runtime
    selected = runtime.selected
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    cats = list(owner.all_cats_list)
    registry = {str(c.ID): c for c in cats}

    def frame():
        require(
            game.clan is clan
            and clan.your_cat is player
            and getattr(clan, "leader", None) is leader
            and game._wilder_worlds_runtime is runtime
            and runtime.selected == selected
            and Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
            == clock
            and list(owner.all_cats_list) == cats
            and len(owner.all_cats) == len(registry)
            and all(owner.all_cats.get(c.ID) is c for c in cats),
            "The game changed during life protection",
        )

    if inheritance is None:
        from scripts.cat_relations.inheritance import Inheritance

        inheritance = Inheritance
    with atomic(
        owner,
        game,
        rng,
        inheritance=inheritance,
        get_saved=get_saved,
        set_saved=set_saved,
    ):
        cat._ww_silverpelt_guard_serial = attempt_serial(cat) + 1
        engine = JourneyEngine(state, selected, game)
        gift = engine.current["active"]["gift"]
        lives = counter(cat, game)
        life_changed = lives.authority() is not None and lives.remaining < 1
        if life_changed:
            lives.remaining = 1
        if gift["used"].get("revival") == clock.moon:
            if life_changed:
                set_saved(False)
            frame()
            return True
        gift["used"]["revival"] = clock.moon
        beginning = deepcopy(records.beginning(cat))
        beginning["brook_prophecy_returned"] = clock.moon
        cat.history.beginning = beginning
        for condition in [*cat.illnesses, *cat.injuries]:
            if condition != "pregnant":
                cat.history.remove_possible_history(condition)
        cat.illnesses.clear()
        for condition in list(cat.injuries):
            if condition != "pregnant":
                cat.injuries.pop(condition)
        cat.get_injured("shock", event_triggered=True)
        engine.notice(
            owner,
            game,
            engine.current,
            str(cat.name)
            + " falls still, but starlight catches their fading breath. They wake shaking: 'There is something I still have to do.' Their Clanmates gather in disbelief; the prophecy has called them back.",
            [cat],
            kind="prophecy_return",
        )
        cat.pelt.rebuild_sprite = True
        row = engine.notices[0]
        event = event_factory(row["text"], ["misc"], list(row["ids"]))
        require(
            getattr(event, "text", None) == row["text"]
            and getattr(event, "types", None) == ["misc"]
            and getattr(event, "cats_involved", None) == row["ids"],
            "The life protection notice changed",
        )
        frame()
        require(
            records.read(cats, str(clan.name), clock.moon) == state,
            "The prophecy changed during life protection",
        )
        active = engine.current["active"]
        holders = [player, leader, cat, registry.get(active.get("receiver"))]
        holders += [registry.get(ident) for ident in active.get("receivers", [])]
        holders += [
            c
            for c in cats
            if not c.dead
            and c.status.alive_in_player_clan
            and rank(c) in ("medicine cat", "medicine cat apprentice")
        ]
        holders = list({str(c.ID): c for c in holders if c is not None}.values())
        records.store(
            cats,
            holders,
            engine.current,
            str(clan.name),
            clock.moon,
            expected_revision=state["revision"],
        )
        beginning = deepcopy(records.beginning(cat))
        require(
            isinstance(beginning.get(HISTORY, []), list),
            "The life protection archive needs review",
        )
        beginning.setdefault(HISTORY, []).append(deepcopy(row))
        cat.history.beginning = beginning
        game.cur_events_list.append(event)
        set_saved(False)
        frame()
        return True
