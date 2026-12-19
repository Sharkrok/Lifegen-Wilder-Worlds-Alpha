from copy import deepcopy
import random
from . import mentorship, spirit_loss
from . import vengeance_origin_rules as rules
from . import vengeance_clans as clans

KEY = "brook_vengeance"
MARKER = "_ww_embers_vengeance_origin"


def registry(cat, current):
    beginning = cat.history.beginning
    mentorship.require(
        beginning is None or isinstance(beginning, dict),
        "Vengeance history needs review",
    )
    if beginning is None or KEY not in beginning:
        return None
    row = beginning[KEY]
    mentorship.require(
        isinstance(row, dict)
        and isinstance(row.get("checked_trials"), list)
        and isinstance(row.get("campaigns"), dict),
        "Vengeance registry needs review",
    )
    checked = row["checked_trials"]
    mentorship.require(
        all(isinstance(key, str) and key for key in checked)
        and len(checked) == len(set(checked)),
        "Vengeance checked trials need review",
    )
    for key, state in row["campaigns"].items():
        mentorship.require(
            key in checked
            and isinstance(state, dict)
            and type(state.get("version")) is int
            and state["version"] == 1
            and state.get("villain_id") == str(cat.ID)
            and state.get("trial_key") == key
            and isinstance(state.get("home_group"), str)
            and bool(state["home_group"])
            and isinstance(state.get("stage"), str),
            "Vengeance story identity needs review",
        )
        for field in ("started_moon", "last_moon"):
            mentorship.require(
                type(state.get(field)) is int and 0 <= state[field] <= current,
                "Vengeance story date needs review",
            )
        mentorship.require(
            state["last_moon"] >= state["started_moon"],
            "Vengeance story chronology needs review",
        )
        for field in ("grudge_ids", "recruit_ids"):
            ids = state.get(field)
            mentorship.require(
                isinstance(ids, list)
                and all(isinstance(i, str) and i for i in ids)
                and len(ids) == len(set(ids))
                and str(cat.ID) not in ids,
                "Vengeance participants need review",
            )
        mentorship.require(
            isinstance(state.get("actions"), list)
            and isinstance(state.get("battles"), list),
            "Vengeance story receipts need review",
        )
    return row


def register(cat, owner, game, rng=random):
    from wilder_worlds_core import hearings
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from .encounters import ensure

    ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.require(
        not getattr(game, MARKER, False), "Vengeance origin is already resolving"
    )
    cats = mentorship.population(owner)
    mentorship.require(
        owner.all_cats.get(getattr(cat, "ID", None)) is cat,
        "The vengeance origin identity changed",
    )
    existing = registry(cat, game.clan.age)
    trial = hearings.read(cat, game.clan.age)
    from wilder_worlds_core.hearing_jurisdiction import case_group, member, registered

    if (
        trial is None
        or trial.get("stage") != "resolved"
        or trial.get("decision") != "exile"
        or member(cat, case_group(trial))
    ):
        return None
    mentorship.require(
        registered(game.clan, case_group(trial)),
        "The exile hearing Clan is unavailable",
    )
    mentorship.require(
        type(trial.get("decision_moon")) is int
        and 0 <= trial["decision_moon"] <= game.clan.age,
        "The vengeance exile date needs review",
    )
    if not cat.dead:
        key = hearings._crime_key(
            cat, game.clan.age, require_shunned=False, group=case_group(trial)
        )
        mentorship.require(
            bool(key) and key == trial["crime_key"],
            "The vengeance verdict evidence changed",
        )
    fresh = existing is None or trial.get("crime_key") not in existing["checked_trials"]
    context = spirit_loss.frame(game)
    original = cat.history.beginning
    backup = deepcopy(original)
    native_rng = random.getstate()
    source_rng = rng.getstate()
    flag = switch_get_value(Switch.saved_clan)
    setattr(game, MARKER, True)
    try:
        result = rules.brook_vengeance_register(cat, owner, game, rng)
        from .vengeance_player_origin import propose

        if fresh:
            propose(cat, result, game)
        registry(cat, game.clan.age)
        actual = mentorship.population(owner)
        mentorship.require(
            spirit_loss.frame(game) == context
            and len(actual) == len(cats)
            and all(a is b for a, b in zip(actual, cats)),
            "The vengeance origin context changed",
        )
        if cat.history.beginning != backup:
            switch_set_value(Switch.saved_clan, False)
        return deepcopy(result)
    except BaseException:
        if isinstance(original, dict):
            original.clear()
            original.update(backup)
        cat.history.beginning = original
        rng.setstate(source_rng)
        random.setstate(native_rng)
        if spirit_loss.frame(game) == context:
            switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, MARKER)
