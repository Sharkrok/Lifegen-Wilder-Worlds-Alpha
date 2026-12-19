from copy import deepcopy
from wilder_worlds_core.record_copy import copy_records
import random
from . import mentorship, spirit_loss
from . import war_command_rules as rules

MARKER = "_ww_embers_war_command"
KEY = "brook_dark_war"


def state(owner, game):
    cats = mentorship.population(owner)
    rows = []
    for cat in cats:
        beginning = cat.history.beginning
        mentorship.require(
            beginning is None or isinstance(beginning, dict),
            "Dark Forest history needs review",
        )
        if beginning is None or KEY not in beginning:
            continue
        row = beginning[KEY]
        mentorship.require(
            isinstance(row, dict) and isinstance(row.get("clan"), str),
            "Dark Forest command state needs review",
        )
        if row["clan"] != str(game.clan.name):
            continue
        mentorship.require(
            type(row.get("revision")) is int and row["revision"] >= 0,
            "Dark Forest command revision needs review",
        )
        for key in ("commander_id", "dark_deputy_id"):
            mentorship.require(
                row.get(key) is None or isinstance(row[key], str),
                "Dark Forest officer identity needs review",
            )
        for key in ("last_start", "last_battle", "processed_moon"):
            value = row.get(key)
            mentorship.require(
                value is None or type(value) is int and 0 <= value <= game.clan.age,
                "Dark Forest war date needs review",
            )
        mentorship.require(
            isinstance(row.get("battles"), list)
            and (row.get("campaign") is None or isinstance(row["campaign"], dict)),
            "Dark Forest war records need review",
        )
        rows.append(row)
    if rows:
        revision = max(row["revision"] for row in rows)
        highest = [row for row in rows if row["revision"] == revision]
        mentorship.require(
            all(row == highest[0] for row in highest),
            "Conflicting Dark Forest command records need review",
        )
        return deepcopy(highest[0])
    return rules.brook_dw_state(owner, game)


def advance(owner, game, record=None):
    return _update(owner, game, record, inherited=False)


def initialize(owner, game):

    if game.clan.clan_age != "established":
        return False
    return _update(owner, game, None, inherited=True)


def _update(owner, game, record, *, inherited):
    from scripts.cat.enums import CatGroup
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )
    from wilder_worlds_core.life_events import brook_record_life
    from .encounters import ensure

    ensure(game)
    mentorship.require(
        mentorship.OWNER in game._wilder_worlds_runtime.selected,
        "Echoes and Embers is unavailable",
    )
    mentorship.require(
        not getattr(game, MARKER, False), "Dark Forest command is already resolving"
    )
    cats = mentorship.population(owner)
    player = game.clan.your_cat
    mentorship.require(
        any(cat is player for cat in cats), "Dark Forest command observer changed"
    )
    context = spirit_loss.frame(game)
    current = state(owner, game)
    if inherited and current["revision"] != 0:
        return False
    before = deepcopy(current)
    snapshots = [
        (cat, cat.history.beginning, copy_records(cat.history.beginning)) for cat in cats
    ]
    events = game.cur_events_list
    contents = list(events)
    flag = switch_get_value(Switch.saved_clan)
    rng = random.getstate()
    record = brook_record_life if record is None else record
    setattr(game, MARKER, True)
    try:
        commander = rules.brook_dw_commander(
            current, owner, game, CatGroup.DARK_FOREST, record, inherited=inherited
        )
        if commander:
            rules.brook_dw_deputy(
                current,
                commander,
                owner,
                game,
                CatGroup.DARK_FOREST,
                record,
                inherited=inherited,
            )
        elif current.get("dark_deputy_id"):
            deputy = owner.fetch_cat(current["dark_deputy_id"])
            if deputy and deputy.history.beginning is not None:
                deputy.history.beginning["brook_dark_deputy"] = False
            current["dark_deputy_id"] = None
            rules.brook_dw_notice(
                "The Dark Forest deputy stands down while no eligible commander remains.",
                [deputy],
                game,
                record,
                "dark_forest_deputy_vacant",
            )

        changed = current != before
        if changed:
            rules.brook_dw_save(current, owner, game)
            switch_set_value(Switch.saved_clan, False)
        actual = mentorship.population(owner)
        mentorship.require(
            spirit_loss.frame(game) == context
            and len(actual) == len(cats)
            and all(a is b for a, b in zip(actual, cats)),
            "Dark Forest command context changed",
        )
        return changed
    except BaseException:
        for cat, original, backup in snapshots:
            if isinstance(original, dict):
                original.clear()
                original.update(backup)
            cat.history.beginning = original
        events[:] = contents
        game.cur_events_list = events
        random.setstate(rng)
        if spirit_loss.frame(game) == context:
            switch_set_value(Switch.saved_clan, flag)
        raise
    finally:
        delattr(game, MARKER)
