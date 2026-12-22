from copy import deepcopy
from functools import wraps
from html import escape
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.clan_relations import groups
from wilder_worlds_core.death_episodes import token
from wilder_worlds_core.death_record_review import token_subject
from wilder_worlds_core.object_graph import Graph

KEY = "ww_death_vigils"


def clock(game):
    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def require(valid):
    if not valid:
        raise ValueError("The saved Clan vigil needs review")


def review(value, identifier, now=None):
    require(
        isinstance(value, dict)
        and type(value.get("schema")) is int
        and value["schema"] == 1
        and isinstance(value.get("vigils"), list)
    )
    seen = set()
    for row in value["vigils"]:
        require(
            isinstance(row, dict)
            and isinstance(row.get("episode"), str)
            and token_subject(row["episode"]) == identifier
            and row["episode"] not in seen
            and isinstance(row.get("group"), str)
            and bool(row["group"])
            and isinstance(row.get("name"), str)
            and bool(row["name"])
            and type(row.get("tick")) is int
            and row["tick"] >= 0
            and (now is None or row["tick"] <= now)
            and type(row.get("body")) is bool
            and row.get("state") in ("pending", "completed", "cancelled")
        )
        seen.add(row["episode"])
        if row["state"] == "completed":
            require(
                type(row.get("published_tick")) is int
                and row["published_tick"] >= row["tick"]
                and (now is None or row["published_tick"] <= now)
                and isinstance(row.get("reputation"), dict)
                and row["reputation"].get("standing")
                in ("beloved", "despised", "mixed")
            )
            for field in ("mourners", "burial_helpers", "named", "participants"):
                require(
                    isinstance(row.get(field), list)
                    and all(isinstance(i, str) and bool(i) for i in row[field])
                    and len(set(row[field])) == len(row[field])
                )
            require(
                len(row["named"]) <= 5
                and set(row["mourners"] + row["burial_helpers"])
                <= set(row["participants"])
                and set(row["named"]) <= set(row["participants"])
                and identifier in row["participants"]
                and identifier not in row["mourners"] + row["burial_helpers"]
            )
            require(isinstance(row.get("shared_comfort"), list))
            for pair in row["shared_comfort"]:
                require(
                    isinstance(pair, dict)
                    and isinstance(pair.get("cats"), list)
                    and len(pair["cats"]) == 2
                    and len(set(pair["cats"])) == 2
                    and set(pair["cats"]) <= set(row["mourners"])
                    and isinstance(pair.get("changes"), list)
                    and len(pair["changes"]) == 2
                )
                require(
                    all(
                        valid_comfort(changes)
                        for changes in pair["changes"]
                    )
                )
    return value


def read(cat, now=None):
    root = cat.history.beginning
    require(root is None or isinstance(root, dict))
    value = (root or {}).get(KEY, dict(schema=1, vigils=[]))
    return deepcopy(review(value, str(cat.ID), now))


def store(cat, value, now):
    review(value, str(cat.ID), now)
    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[KEY] = value


def present(cat, group):
    return (
        not cat.dead
        and not cat.faded
        and str(cat.status.group_ID) == group
        and not cat.status.is_lost(group)
        and not cat.status.is_exiled(group)
    )


def install(owner, game):
    if owner.__dict__.get("_ww_death_vigils", False):
        raise RuntimeError("Clan death vigils are already installed")
    from wilder_worlds_core.services import register_optional_callbacks
    from . import passed_down

    register_optional_callbacks(game, {"native.remembrance.lessons": lambda: passed_down})
    native = owner.die

    @wraps(native)
    def die(cause, body=True, grief_allowed=True):
        world = getattr(game, "clan", None)
        plan = None
        if (
            world is not None
            and owner.all_cats.get(str(cause.ID)) is cause
            and not cause.dead
        ):
            group = str(cause.status.group_ID)
            if group in groups(world) and present(cause, group):
                now = clock(game)
                book = read(cause, now)
                plan = (
                    book,
                    dict(
                        group=group,
                        tick=now,
                        name=str(cause.name),
                        body=bool(body),
                        state="pending",
                    ),
                )
        result = native(cause, body=body, grief_allowed=grief_allowed)

        if plan is not None and cause.dead and game.clan is world:
            book, row = plan
            row["episode"] = token(cause)
            if not any(old["episode"] == row["episode"] for old in book["vigils"]):
                book["vigils"].append(row)
                store(cause, book, clock(game))
        return result

    owner.die = die
    owner._ww_death_vigils = True


def names(cats, *, others=False):
    parts = [escape(str(cat.name)) for cat in cats]
    if others:
        parts.append("other close Clanmates")
    return (
        ""
        if not parts
        else parts[0]
        if len(parts) == 1
        else ", ".join(parts[:-1]) + " and " + parts[-1]
    )


def plan_vigil(cause, row, roster, *, story=None):

    opinions = [
        (cat, cat.relationships.get(cause.ID)) for cat in roster if cat is not cause
    ]
    close = [
        cat
        for cat, rel in opinions
        if rel is not None
        and max(rel.like, rel.romance, rel.comfort) >= 70
        and rel.like > -20
        and rel.trust >= 0
    ]
    loved = sum(rel is not None and rel.like >= 60 for cat, rel in opinions)
    hated = sum(rel is not None and rel.like <= -40 for cat, rel in opinions)
    total = max(1, len(opinions))
    standing = (
        "beloved"
        if loved / total >= 0.5
        else "despised"
        if hated / total >= 0.5
        else "mixed"
    )
    close.sort(
        key=lambda cat: (
            max(
                cat.relationships[cause.ID].like,
                cat.relationships[cause.ID].romance,
                cat.relationships[cause.ID].comfort,
            ),
            str(cat.ID),
        ),
        reverse=True,
    )
    cap = 5 if standing == "beloved" else 3
    shown = list(close[:cap])
    deceased = escape(row["name"])
    place = "beside " if row["body"] else "in memory of "
    if not close:
        text = (
            f"No one comes to sit vigil for {deceased}. The old quarrels are still too raw."
            if standing == "despised"
            else f"By moonhigh, the clearing is empty. No one stays to keep vigil for {deceased}."
        )
    elif len(close) == 1:
        watcher = names(shown)
        text = f"{watcher} keeps vigil alone {place}{deceased}. "
        if standing == "despised":
            text += f'“I know what they thought of you,” {watcher} whispers. “I still miss you.”'
        elif row["body"]:
            text += "Every so often, a stray whisker stirs in the breeze."
        else:
            text += f"Once, in the dark, {watcher} calls out. No answer comes."
    else:
        subject = names(shown, others=len(close) > cap)
        text = f"{subject} keep vigil {place}{deceased}. "
        if standing == "beloved":
            text += "One memory leads to another. By the time the sky starts to pale, they’ve laughed as much as they’ve cried."
        elif standing == "despised":
            text += "Few in camp will speak kindly of the dead tonight. Here, at least, the good stories get told."
        else:
            text += "For a long time, the only sound is the wind. Then someone starts to tell a story."
    if story and shown:
        text += story(shown)
    helpers = []
    if row["body"]:
        capable = [cat for cat in roster if cat.moons >= 12 and not cat.not_working()]
        elders = [
            cat
            for cat in capable
            if str(cat.status.rank) == "elder"
            and (
                cat in close
                or getattr(cat.relationships.get(cause.ID), "like", 0) >= 20
            )
        ]
        willing = elders + [
            cat for cat in capable if cat in close and cat not in elders
        ]
        helpers = willing[:2]
        official = False
        if not helpers:
            for rank in ("medicine cat", "leader", "deputy"):
                candidate = next(
                    (cat for cat in capable if str(cat.status.rank) == rank), None
                )
                if candidate is not None:
                    helpers = [candidate]
                    official = True
                    break
        for cat in helpers:
            if cat not in shown and len(shown) < cap:
                shown.append(cat)
        label = names(helpers) if helpers and all(cat in shown for cat in helpers) else (
            "a Clanmate" if len(helpers) == 1 else "two Clanmates"
        )
        if official:
            text += f" At dawn, {label} steps forward. “I’ll see to the burial.”"
        elif helpers:
            verb = "finds" if len(helpers) == 1 else "find"
            if len(helpers) == len(close) and all(cat in close for cat in helpers):
                label = "they"
                verb = "find"
            text += f" At dawn, {label} {verb} a quiet place to bury {deceased}."
        else:
            text += " For now, the burial must wait."
    else:
        text = f"{deceased}’s body could not be recovered. " + text
    return (
        text,
        close,
        helpers,
        shown,
        dict(
            standing=standing,
            liked_by=loved,
            disliked_by=hated,
            roster_size=len(opinions),
        ),
    )


def valid_comfort(changes):
    return (
        isinstance(changes, dict)
        and set(changes) == {"like", "trust", "comfort"}
        and all(type(delta) in (int, float) and 0 <= delta <= 200 for delta in changes.values())
    )


def comfort_changes(rel, log, graph):
    graph.object(rel)
    changes = {}
    for field in ("like", "trust", "comfort"):
        before = getattr(rel, field)
        checkpoint = Graph()
        checkpoint.object(rel)
        setattr(rel, field, before + 1)
        after = getattr(rel, field)
        if after < before:
            checkpoint.restore()
            after = before
        changes[field] = after - before
    rel.log.append(log)
    return changes


def comfort(cats, cause, rng, graph):

    available = list(cats)
    rng.shuffle(available)
    receipts = []

    for first, second in zip(available[::2], available[1::2]):
        directed = [
            first.relationships.get(second.ID),
            second.relationships.get(first.ID),
        ]
        if (
            any(rel is None or rel.like < -20 or rel.trust < 0 for rel in directed)
            or rng.random() >= 1 / 3
        ):
            continue
        changes = []
        log = (
            f"{names([first])} leaned against {names([second])} during "
            f"{escape(cause)}’s vigil. They stayed that way until dawn."
        )
        for rel in directed:
            changes.append(comfort_changes(rel, log, graph))
        receipts.append(dict(cats=[str(first.ID), str(second.ID)], changes=changes))
    return receipts


def flush(owner, game, event_factory, rng):
    now = clock(game)
    pending = []
    for cause in owner.all_cats.values():
        if KEY not in (cause.history.beginning or {}):
            continue
        book = read(cause, now)
        if any(row["state"] == "pending" for row in book["vigils"]):
            pending.append((cause, book))
    if not pending:
        return []
    rosters = {
        group: [cat for cat in owner.all_cats.values() if present(cat, group)]
        for group in groups(game.clan)
    }
    viewer = game.clan.your_cat
    viewer_group = (
        str(viewer.status.group_ID) if viewer is not None and not viewer.dead else None
    )
    events = game.cur_events_list
    graph = Graph()
    graph.visit(events)
    for cause, book in pending:
        graph.object(cause.history)
    stream = rng.getstate()
    published = []
    try:
        for cause, book in pending:
            for row in book["vigils"]:
                if row["state"] != "pending":
                    continue
                if (
                    not cause.dead
                    or token(cause) != row["episode"]
                    or row["group"] not in rosters
                ):
                    row["state"] = "cancelled"
                    continue
                def story(watchers):
                    from .passed_down import vigil_story

                    return vigil_story(cause, row, watchers, owner, game)

                text, mourners, helpers, shown, reputation = plan_vigil(
                    cause, row, rosters[row["group"]],
                    story=story if row["group"] == viewer_group else None,
                )
                participants = list(
                    dict.fromkeys(
                        [str(cause.ID)] + [str(cat.ID) for cat in mourners + helpers]
                    )
                )
                shared = comfort(mourners, row["name"], rng, graph)
                row.update(
                    state="completed",
                    published_tick=now,
                    reputation=reputation,
                    mourners=[str(cat.ID) for cat in mourners],
                    burial_helpers=[str(cat.ID) for cat in helpers],
                    named=[str(cat.ID) for cat in shown],
                    participants=participants,
                    shared_comfort=shared,
                )
                if row["group"] == viewer_group:
                    event = event_factory(
                        text, ["birth_death", "relation"], participants
                    )
                    events.append(event)
                    published.append(event)
            store(cause, book, now)
        return published
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        raise
