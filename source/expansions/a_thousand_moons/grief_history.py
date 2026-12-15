from copy import deepcopy
from functools import wraps
from integration.quarter_moon.clock import Calendar
from wilder_worlds_core.death_record_review import token_subject
from wilder_worlds_core.death_episodes import grief_token

KEY = "ww_grief_episodes"
WINDOW_WEEKS = 24


def review(rows, *, current_tick=None):
    if not isinstance(rows, list):
        raise ValueError("Grief history must be a saved list")
    occurrences = set()
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("cause"), str)
            or not row["cause"]
            or row.get("name") is not None
            and not isinstance(row["name"], str)
            or type(row.get("tick")) is not int
            or row["tick"] < 0
            or current_tick is not None
            and row["tick"] > current_tick
            or row.get("severity") not in ("minor", "major", "severe")
        ):
            raise ValueError("Saved grief history needs review")
        if "prefix" in row and (
            not isinstance(row["prefix"], str)
            or not row["prefix"]
            or not isinstance(row.get("name"), str)
            or not row["name"].startswith(row["prefix"])
        ):
            raise ValueError("Saved remembrance name parts need review")
        if "schema" not in row:
            if any(
                key in row for key in ("episode", "occurrence", "moon_start", "kind")
            ):
                raise ValueError("Partial modern grief history needs review")
            continue
        if (
            type(row["schema"]) is not int
            or row["schema"] != 1
            or type(row.get("occurrence")) is not int
            or row["occurrence"] < 1
            or row["occurrence"] in occurrences
            or type(row.get("moon_start")) is not int
            or not 0 <= row["moon_start"] <= row["tick"] // 4
            or token_subject(row.get("episode")) != row["cause"]
        ):
            raise ValueError("Unsupported or contradictory grief history")
        if "kind" in row and row["kind"] != "additional_loss":
            raise ValueError("Unsupported grief history kind")
        serial = row["episode"].rpartition("@")[2]
        if not serial.startswith("legacy:") and int(serial) < 1:
            raise ValueError("Invalid grief history death identity")
        occurrences.add(row["occurrence"])
        if "known_by" in row:
            people = row["known_by"]
            if (
                not isinstance(people, list)
                or any(not isinstance(i, str) or not i for i in people)
                or len(set(people)) != len(people)
            ):
                raise ValueError("Grief history knowledge needs review")


def recent_count(cat, current_tick, *, owner, known_episode, known_loss=None):
    rows = (cat.history.beginning or {}).get(KEY, [])
    review(rows, current_tick=current_tick)
    losses = set()
    for row in rows:
        if (
            row.get("schema") != 1
            or not 0 <= current_tick - row["tick"] <= WINDOW_WEEKS
        ):
            continue
        if known_loss is not None:
            if known_loss(cat, row):
                losses.add(row["episode"])
            continue
        cause = owner.all_cats.get(row["cause"])
        if cause is not None and known_episode(cat, cause, row["episode"]):
            losses.add(row["episode"])
    return len(losses)


def install(owner, game, *, known_episode=None):
    if owner.__dict__.get("_ww_lifespan_grief_history", False):
        raise RuntimeError("Grief onset history already installed")
    native = owner.get_ill

    @wraps(native)
    def acquire(cat, name, *args, **kwargs):
        if name != "grief stricken" or getattr(game, "clan", None) is None:
            return native(cat, name, *args, **kwargs)
        current = Calendar.load(
            game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
        ).tick
        beginning = cat.history.beginning
        if beginning is not None and not isinstance(beginning, dict):
            raise ValueError("Saved history needs review before grief onset")
        rows = (beginning or {}).get(KEY, [])
        review(rows, current_tick=current)
        before = cat.illnesses.get(name)
        result = native(cat, name, *args, **kwargs)
        record = cat.illnesses.get(name)
        if record is None:
            return result
        additional = before is not None
        if additional:
            cause = kwargs.get("grief_cat", args[3] if len(args) > 3 else None)
            severity = kwargs.get("severity", args[2] if len(args) > 2 else "default")
            episode = grief_token(name, cause, owner)
            if (
                cat.dead
                or owner.all_cats.get(str(cat.ID)) is not cat
                or record is not before
                or episode is None
                or severity not in ("minor", "major", "severe")
                or episode == record.get("ww_grief_episode")
                or any(
                    row.get("schema") == 1 and row["episode"] == episode for row in rows
                )
                or known_episode is not None
                and not known_episode(cat, cause, episode)
            ):
                return result
            moon_start = current // 4
        else:
            cause = owner.all_cats.get(str(record.get("grief_cat")))
            episode = record.get("ww_grief_episode")
            severity = record["severity"]
            moon_start = record["moon_start"]
        if cause is None or episode is None:
            return result
        occurrence = (
            max((r["occurrence"] for r in rows if r.get("schema") == 1), default=0) + 1
        )
        row = dict(
            schema=1,
            occurrence=occurrence,
            cause=str(cause.ID),
            name=str(cause.name),
            episode=episode,
            tick=current,
            moon_start=moon_start,
            severity=severity,
        )
        if additional:
            row["kind"] = "additional_loss"
        prefix = getattr(cause.name, "prefix", None)
        if isinstance(prefix, str) and prefix and str(cause.name).startswith(prefix):
            row["prefix"] = prefix
        if known_episode is not None:
            people = {str(cat.ID): cat}
            viewer = getattr(game.clan, "your_cat", None)
            if viewer is not None:
                people[str(viewer.ID)] = viewer
            row["known_by"] = sorted(
                identifier
                for identifier, person in people.items()
                if known_episode(person, cause, episode)
            )
        updated = [*deepcopy(rows), row]
        review(updated, current_tick=current)
        if cat.history.beginning is None:
            cat.history.beginning = {}
        cat.history.beginning[KEY] = updated
        return result

    owner.get_ill = acquire
    owner._ww_lifespan_grief_history = True
