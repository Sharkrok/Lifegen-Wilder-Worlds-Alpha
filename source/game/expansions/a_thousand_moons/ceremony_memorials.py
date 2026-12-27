from copy import deepcopy
from functools import wraps
from html import escape
import random

from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.death_episodes import token
from wilder_worlds_core.death_record_review import token_subject
from wilder_worlds_core.early_training import pupil
from wilder_worlds_core.object_graph import Graph

KEY = "ww_training_memorials"


def clock(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def require(valid):
    if not valid:
        raise ValueError(
            "The saved warrior-name memories need review; existing records were kept."
        )


def part(value, *, empty=False):
    return (
        isinstance(value, str)
        and (bool(value.strip()) or empty and value == "")
        and not any(ord(character) < 32 for character in value)
    )


def decode(value, cat, now):
    require(
        isinstance(cat, str)
        and bool(cat)
        and (now is None or type(now) is int and now >= 0)
    )
    if value is None:
        return dict(schema=1, cat=cat, losses=[], ceremony=None)
    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and value.get("cat") == cat
        and isinstance(value.get("losses"), list)
    )
    seen = set()
    for row in value["losses"]:
        require(
            isinstance(row, dict)
            and type(row.get("schema")) is int
            and row["schema"] == 1
            and isinstance(row.get("cause"), str)
            and row["cause"] != cat
            and isinstance(row.get("episode"), str)
            and row["episode"] not in seen
            and token_subject(row["episode"]) == row["cause"]
            and type(row.get("tick")) is int
            and row["tick"] >= 0
            and (now is None or row["tick"] <= now)
            and type(row.get("apprentice_age")) is int
            and (row["apprentice_age"] >= 24
                 or 16 <= row["apprentice_age"] < 24 and row.get("early") is True)
            and row.get("tie") in ("family", "love interest", "best friend")
            and part(row.get("prefix"))
            and part(row.get("suffix"), empty=True)
            and row.get("name") == row["prefix"] + row["suffix"]
        )
        seen.add(row["episode"])
        if "known_by" in row:
            people = row["known_by"]
            require(
                isinstance(people, list)
                and all(isinstance(value, str) and value for value in people)
                and len(people) == len(set(people))
            )
    previous = value.get("past_ceremonies", [])
    require(isinstance(previous, list))
    for ceremony in [
        *previous,
        *([value["ceremony"]] if value.get("ceremony") is not None else []),
    ]:
        require(
            isinstance(ceremony, dict)
            and ceremony.get("state") in ("pending", "resolved")
            and type(ceremony.get("tick")) is int
            and ceremony["tick"] >= 0
            and (now is None or ceremony["tick"] <= now)
            and part(ceremony.get("prefix"))
            and part(ceremony.get("default_suffix"), empty=True)
            and type(ceremony.get("published")) is bool
        )
        selected = ceremony.get("selected")
        require(
            selected is None
            or isinstance(selected, dict)
            and selected.get("episode") in seen
            and selected.get("part") in ("prefix", "suffix")
        )
        require(
            ceremony["state"] == "resolved"
            or selected is None
            and not ceremony["published"]
        )
    require(all(ceremony["state"] == "resolved" for ceremony in previous))
    return deepcopy(value)


def read(cat, now):
    root = cat.history.beginning
    require(root is None or isinstance(root, dict))
    return decode((root or {}).get(KEY), str(cat.ID), now)


def store(cat, value, now):
    checked = decode(value, str(cat.ID), now)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = checked


def close_tie(apprentice, cause):
    relation = apprentice.relationships.get(cause.ID)
    if relation is None:
        return None
    like, trust = relation.like, relation.trust
    if like >= 60 and trust >= 20 and apprentice.is_related(cause, False):
        return "family"
    if like >= 50 and trust >= 10 and relation.romance >= 50:
        return "love interest"
    if like >= 80 and trust >= 40 and relation.comfort >= 40:
        return "best friend"
    return None


def dedication(cat, game, owner):
    from wilder_worlds_core.warrior_vigils import read as vigil_record

    try:
        vigil = vigil_record(cat, game)
        book = read(cat, clock(game))
        naming = book["ceremony"]
        if (not naming or naming["state"] != "resolved" or not naming["published"]
                or not naming.get("selected") or not vigil or vigil["state"] != "completed"
                or naming["tick"] != vigil["appointed_tick"]
                or naming.get("named_prefix") != cat.name.prefix
                or naming.get("named_suffix") != cat.name.suffix
                or str(cat.name) != cat.name.prefix + cat.name.suffix):
            return None
        selected = naming["selected"]
        for option in options(cat, game, owner):
            if (option["episode"] == selected["episode"] and option["part"] == selected["part"]
                    and option["suffix"] == naming["named_suffix"]):
                return option["name"]
    except ValueError:
        return None


def install_deaths(owner, game):
    if owner.__dict__.get("_ww_training_memorial_deaths", False):
        raise RuntimeError("Warrior-name death memories are already installed")
    from wilder_worlds_core.services import register_optional_callbacks

    register_optional_callbacks(game, {
        "native.remembrance.dedication": lambda cat: dedication(cat, game, owner),
    })
    native = owner.die

    @wraps(native)
    def die(cause, *args, **kwargs):
        prepared = []
        world = getattr(game, "clan", None)
        if (
            world is not None
            and not cause.dead
            and owner.all_cats.get(cause.ID) is cause
        ):
            now = clock(game)
            prefix, name = getattr(cause.name, "prefix", None), str(cause.name)
            if part(prefix) and name.startswith(prefix):
                suffix = name[len(prefix) :]
                for cat in owner.all_cats.values():
                    if (
                        cat is cause
                        or cat.dead
                        or cat.faded
                        or str(cat.status.rank) != "apprentice"
                    ):
                        continue
                    tie = close_tie(cat, cause)
                    if tie is None:
                        continue
                    age = Calendar.load(
                        cat.moons, getattr(cat, "_ww_weekly_age", None)
                    ).tick
                    # Keep the ceremony evidence even after graduation or a code change.
                    if age < 24 and not pupil(cat):
                        continue
                    book = read(cat, now)
                    prepared.append(
                        (
                            cat,
                            book,
                            dict(
                                schema=1,
                                cause=cause.ID,
                                name=name,
                                prefix=prefix,
                                suffix=suffix,
                                tick=now,
                                apprentice_age=age,
                                tie=tie,
                                **({"early": True} if age < 24 else {}),
                            ),
                        )
                    )
        result = native(cause, *args, **kwargs)

        if not cause.dead or game.clan is not world:
            return result
        for cat, book, row in prepared:
            row["episode"] = token(cause)
            row["known_by"] = [cat.ID] if known(cat, row, owner, game) else []
            if not any(old["episode"] == row["episode"] for old in book["losses"]):
                book["losses"].append(row)
                store(cat, book, clock(game))
        return result

    owner.die = die
    owner._ww_training_memorial_deaths = True


def known(cat, row, owner, game):
    selected = game._wilder_worlds_runtime.selected
    if "echoes-of-the-clans" in selected:
        from expansions.echoes_of_the_clans.death_news import known_memory

        return known_memory(cat, row, owner, game)
    return True


def options(cat, game, owner):
    book = read(cat, clock(game))
    result, seen = [], set()
    for row in sorted(book["losses"], key=lambda item: item["tick"], reverse=True):
        cause = owner.all_cats.get(row["cause"])
        if cause is not None and (not cause.dead or token(cause) != row["episode"]):
            continue
        if not known(cat, row, owner, game):
            continue
        for field in ("prefix", "suffix"):
            original = row[field]
            if not original:
                continue
            suffix = original[0].lower() + original[1:]
            if suffix.casefold() in seen:
                continue
            seen.add(suffix.casefold())
            result.append(
                dict(
                    episode=row["episode"],
                    part=field,
                    suffix=suffix,
                    cause=row["cause"],
                    name=row["name"],
                    tie=row["tie"],
                )
            )
    return result


def after_rank(cat, previous, promoted, game, owner, *, rng=random):
    if str(previous) != "apprentice" or str(promoted) != "warrior":
        return
    choices = options(cat, game, owner)
    if not choices:
        return
    now = clock(game)
    book = read(cat, now)
    if book["ceremony"] is not None:
        require(book["ceremony"]["state"] == "resolved")
        book.setdefault("past_ceremonies", []).append(deepcopy(book["ceremony"]))
    player = cat is game.clan.your_cat
    choice = None if player else rng.choice([None, *choices])
    book["ceremony"] = dict(
        state="pending" if player else "resolved",
        tick=now,
        prefix=cat.name.prefix,
        default_suffix=cat.name.suffix,
        selected=None,
        published=False,
    )
    if choice is not None:
        cat.change_name(new_prefix=cat.name.prefix, new_suffix=choice["suffix"])
        book["ceremony"]["selected"] = {
            field: choice[field] for field in ("episode", "part")
        }
    store(cat, book, now)


def pending(cat, game):
    if (
        cat is None
        or cat.dead
        or cat.faded
        or str(cat.status.rank) != "warrior"
        or cat.w_done
    ):
        return False
    ceremony = read(cat, clock(game))["ceremony"]
    return ceremony is not None and ceremony["state"] == "pending"


def annotate(event, cat, game, owner):
    player = game.clan.your_cat
    if (str(cat.status.rank) == "apprentice" and player is not None
            and getattr(cat, "mentor", None) == player.ID):
        from .passed_down import choices

        hint = " To pass on a lesson, open your profile and choose History, Cat records, then Clan stories."
        if not event.text.endswith(hint) and next(choices(cat, owner, game, ceremony=True), None):
            event.text += hint
    if str(cat.status.rank) != "warrior":
        return event
    book = read(cat, clock(game))
    ceremony = book["ceremony"]
    if ceremony is None or ceremony["state"] != "resolved" or ceremony["published"]:
        return event
    if ceremony["selected"] is None:
        ceremony["published"] = True
        store(cat, book, clock(game))
        return event
    selection = ceremony["selected"]
    (row,) = [row for row in book["losses"] if row["episode"] == selection["episode"]]
    text = (
        f" You chose your suffix in memory of {escape(row['name'])}, whom you lost during your apprenticeship."
        if cat is game.clan.your_cat
        else f" {escape(str(cat.name))} chose a suffix in memory of {escape(row['name'])}, lost during their apprenticeship."
    )
    event.text += text
    if row["cause"] not in event.cats_involved:
        event.cats_involved.append(row["cause"])
    ceremony["published"] = True
    store(cat, book, clock(game))
    return event


def confirm(cat, choice, game, owner, publish):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    if cat is not game.clan.your_cat or not pending(cat, game):
        return False
    book = read(cat, clock(game))
    ceremony = book["ceremony"]
    selected = None
    if choice is not None:
        selected = next(
            (
                row
                for row in options(cat, game, owner)
                if (row["episode"], row["part"]) == choice
            ),
            None,
        )
        if selected is None:
            return False
    graph = Graph()
    for value in (cat, cat.history, cat.name, getattr(game.clan, "_ww_journal", None)):
        graph.object(value)
    graph.visit(game.cur_events_list)
    rng_state = random.getstate()
    saved = switch_get_value(Switch.saved_clan)
    try:
        prefix = cat.name.prefix
        suffix = cat.name.suffix if selected is None else selected["suffix"]
        cat.change_name(new_prefix=prefix, new_suffix=suffix)
        ceremony.update(
            state="resolved",
            selected=None
            if selected is None
            else {field: selected[field] for field in ("episode", "part")},
        )
        ceremony.update(named_prefix=prefix, named_suffix=suffix)
        store(cat, book, clock(game))
        publish()
        require(cat.w_done)
        committed = read(cat, clock(game))
        committed["ceremony"]["published"] = True
        store(cat, committed, clock(game))
        switch_set_value(Switch.saved_clan, False)
        return True
    except BaseException:
        graph.restore()
        random.setstate(rng_state)
        switch_set_value(Switch.saved_clan, saved)
        raise
