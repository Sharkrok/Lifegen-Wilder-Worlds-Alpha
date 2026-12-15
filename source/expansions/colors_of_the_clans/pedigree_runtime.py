from pathlib import Path
from uuid import uuid4
import json
import re
from expansions.colors_of_the_clans import pedigree_review as model
from wilder_worlds_core import save_transaction


def direct(path):
    path = Path(path).absolute()
    if path.resolve() != path or any(
        parent.is_symlink() or getattr(parent, "is_junction", lambda: False)()
        for parent in (path, *path.parents)
    ):
        raise ValueError("Linked family-gene recovery paths require review")
    return path


def record_path(path):
    path = direct(path)
    if path.parent.name != "ww-genetics-recovery" or not re.fullmatch(
        r"[0-9a-f]{32}\.json", path.name
    ):
        raise ValueError("Unsupported family-gene recovery filename")
    return save_transaction.checked(path.parent, path.name)


def read(path):
    path = record_path(path)
    if not path.is_file() or path.stat().st_size > 32_000_000:
        raise ValueError("Unsupported family-gene recovery file")

    def pairs(rows):
        result = {}
        for key, value in rows:
            if key in result:
                raise ValueError("Duplicate family-gene recovery field")
            result[key] = value
        return result

    def invalid(value):
        raise ValueError("Invalid family-gene recovery number")

    record = json.loads(
        path.read_bytes().decode("utf-8-sig"),
        object_pairs_hook=pairs,
        parse_constant=invalid,
    )
    return model.validate_recovery(record)


def cats():
    from scripts.cat.cats import Cat

    return [
        c
        for c in Cat.all_cats.values()
        if not getattr(c, "faded", False) and not getattr(c, "example", False)
    ]


def clock(game):
    from integration.quarter_moon.clock import Calendar

    return Calendar.load(
        game.clan.age, getattr(game.clan, "_ww_weekly_clock", None)
    ).tick


def enabled(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    return (
        not getattr(getattr(game, "clan", None), "_ww_campaign", None)
        and runtime is not None
        and "colors-of-the-clans.plan-family-migration" in runtime.capabilities
    )


def folder(game):
    from scripts.housekeeping.datadir import get_save_dir

    root = direct(get_save_dir())
    name = game.clan.name
    if not isinstance(name, str) or not re.fullmatch(r"[\w -]{1,80}", name):
        raise ValueError("Invalid save identity")
    return save_transaction.checked(root, name + "/ww-genetics-recovery")


def write(path, record):
    path = record_path(path)
    model.validate_recovery(record)

    if (
        len((json.dumps(record, allow_nan=False, indent=2) + "\n").encode("utf-8"))
        > 32_000_000
    ):
        raise ValueError("Family-gene recovery exceeds the supported size")
    path.parent.mkdir(parents=True, exist_ok=True)
    save_transaction.write_json(path, record)


def review(game):
    if not enabled(game):
        raise ValueError("Colors of the Clans is not enabled in this build.")
    return dict(
        clan=game.clan, preview=model.review(cats(), game.clan.name, clock(game))
    )


def apply(game, prepared):
    if game.clan is not prepared["clan"] or not enabled(game):
        raise ValueError(
            "The loaded Clan or enabled features changed. Reopen Genetics."
        )
    path = folder(game) / (uuid4().hex + ".json")
    result = model.apply(
        prepared["preview"],
        cats(),
        game.clan.name,
        clock(game),
        lambda value: write(path, value),
    )
    if result is not None:
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.saved_clan, False)
    return path if result is not None else None


def recoveries(game):
    path = folder(game)
    if not path.exists():
        return []
    rows = []
    for file in path.glob("*.json"):
        try:
            record = read(file)
            if model.recovery_ready(record, cats(), game.clan.name):
                rows.append((file, record))
        except (OSError, ValueError, TypeError, KeyError):
            continue
    return sorted(rows, key=lambda row: row[0].stat().st_mtime_ns, reverse=True)


def restore(game, path):
    path = record_path(path)
    if path.parent != folder(game):
        raise ValueError("Invalid recovery copy")
    if not enabled(game):
        raise ValueError("Colors of the Clans is not enabled.")
    record = read(path)
    model.restore(record, cats(), game.clan.name, lambda value: write(path, value))
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)
