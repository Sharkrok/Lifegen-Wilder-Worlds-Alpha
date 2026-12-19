from copy import deepcopy
from dataclasses import dataclass
import random
from integration.quarter_moon.clock import Calendar
from .mentorship_rules import brook_dark_candidates, brook_dark_change

OWNER = "echoes-and-embers"
MARKER = "_ww_embers_mentor_change"


def require(value, message):
    if not value:
        raise ValueError(message)


def present(cat, dark_group):
    return (
        cat is not None
        and not getattr(cat, "faded", False)
        and not (cat.history.beginning or {}).get("brook_soul_lost")
        and (cat.status.group == dark_group if cat.dead else cat.joined_df)
    )


def population(owner):
    cats = tuple(owner.all_cats_list)
    require(
        len(cats) == len(owner.all_cats) == len({str(cat.ID) for cat in cats})
        and all(owner.all_cats.get(cat.ID) is cat for cat in cats),
        "Dark Forest participant identities need review",
    )
    return cats


def links(cats):
    rows = []
    for cat in cats:
        apprentices = cat.df_apprentices
        require(
            isinstance(apprentices, list)
            and all(isinstance(key, str) for key in apprentices)
            and len(apprentices) == len(set(apprentices)),
            "Dark Forest apprentice links need review",
        )
        require(
            cat.df_mentor is None or isinstance(cat.df_mentor, str),
            "Dark Forest mentor link needs review",
        )
        rows.append((cat.df_mentor, tuple(apprentices)))
    return tuple(rows)


def candidates(cat, owner, game, dark_group):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    if runtime is None or OWNER not in runtime.selected:
        return []
    cats = population(owner)
    require(
        any(value is cat for value in cats), "The Dark Forest trainee identity changed"
    )
    if not present(cat, dark_group) or cat.dead:
        return []
    return [
        mentor
        for mentor in brook_dark_candidates(cat, cats, dark_group)
        if present(mentor, dark_group)
    ]


@dataclass(frozen=True)
class Request:
    clan: object
    player: object
    runtime: object
    selected: frozenset
    clock: object
    cats: tuple
    links: tuple
    trainee: object
    mentor: object
    dark_group: object


def capture(cat, mentor, owner, game, dark_group):
    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    require(
        not getattr(game, MARKER, False),
        "A Dark Forest mentor change is already running",
    )
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    require(
        runtime is not None and OWNER in runtime.selected,
        "Echoes and Embers is not selected",
    )
    cats = population(owner)
    require(
        any(value is mentor for value in cats),
        "The Dark Forest mentor identity changed",
    )
    require(
        mentor in candidates(cat, owner, game, dark_group),
        "This Dark Forest mentor is unavailable",
    )
    clan = game.clan
    return Request(
        clan,
        clan.your_cat,
        runtime,
        frozenset(runtime.selected),
        Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None)),
        cats,
        links(cats),
        cat,
        mentor,
        dark_group,
    )


def commit(request, owner, game, *, record, get_saved, set_saved):
    require(isinstance(request, Request), "Choose the Dark Forest mentor again")
    require(
        not getattr(game, "_ww_weekly_turn_processing", False),
        "Wait for the weekly turn to finish",
    )
    require(
        not getattr(game, MARKER, False),
        "A Dark Forest mentor change is already running",
    )

    def frame():
        require(
            game.clan is request.clan
            and game.clan.your_cat is request.player
            and game._wilder_worlds_runtime is request.runtime
            and request.runtime.selected == request.selected
            and OWNER in request.selected
            and Calendar.load(
                game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
            )
            == request.clock,
            "The Dark Forest mentor context changed",
        )
        cats = population(owner)
        require(
            len(cats) == len(request.cats)
            and all(a is b for a, b in zip(cats, request.cats)),
            "The Dark Forest population changed",
        )

    frame()
    require(
        links(request.cats) == request.links,
        "Dark Forest mentor links changed; choose again",
    )
    cat, mentor = request.trainee, request.mentor
    require(
        mentor in candidates(cat, owner, game, request.dark_group),
        "This Dark Forest mentor is no longer available",
    )
    if cat.df_mentor == mentor.ID:
        return False
    old = next((value for value in request.cats if value.ID == cat.df_mentor), None)
    participants = list(
        {value.ID: value for value in (cat, old, mentor) if value is not None}.values()
    )
    snapshots = [
        (
            value,
            value.df_mentor,
            value.df_apprentices,
            list(value.df_apprentices),
            value.history.beginning,
            deepcopy(value.history.beginning),
        )
        for value in participants
    ]
    saved = get_saved()
    stream = random.getstate()
    marker_existed = hasattr(game, MARKER)
    marker = getattr(game, MARKER, None)
    setattr(game, MARKER, True)
    try:
        if not brook_dark_change(
            cat, mentor, request.cats, request.dark_group, game.clan, record
        ):
            return False
        frame()
        set_saved(False)
        frame()
        return True
    except BaseException as failure:
        for value, previous, original, members, history, backup in snapshots:
            value.df_mentor = previous
            original[:] = members
            value.df_apprentices = original
            if isinstance(history, dict):
                history.clear()
                history.update(backup)
            value.history.beginning = history
        random.setstate(stream)
        if game.clan is request.clan:
            try:
                set_saved(saved)
            except BaseException:
                raise RuntimeError(
                    "Dark Forest mentor rollback needs review"
                ) from failure
        raise
    finally:
        if marker_existed:
            setattr(game, MARKER, marker)
        else:
            delattr(game, MARKER)
