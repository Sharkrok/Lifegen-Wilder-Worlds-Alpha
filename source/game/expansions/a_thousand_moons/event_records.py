from wilder_worlds_core.death_episodes import saved, token
from wilder_worlds_core.death_record_review import token_subject

FIELDS = frozenset(("ww_grief_recovery", "ww_grief_progression"))


def recognized(record, *, owner, historical_lookup=None):
    if not isinstance(record, dict):
        return set()
    present = FIELDS & record.keys()
    if len(present) != 1:
        return set()
    key = next(iter(present))
    row = record[key]
    if (
        not isinstance(row, dict)
        or set(row) != {"schema", "recipient", "cause", "episode"}
        or type(row.get("schema")) is not int
        or row["schema"] != 1
        or any(
            not isinstance(row.get(name), str) or not row[name]
            for name in ("recipient", "cause", "episode")
        )
        or row["recipient"] == row["cause"]
        or not isinstance(record.get("types"), (list, tuple))
        or "health" not in record["types"]
        or "birth_death" in record["types"]
        or not isinstance(record.get("cat_dict"), dict)
        or record["cat_dict"].get("m_c") != row["recipient"]
        or record["cat_dict"].get("ww_grief_cause") != row["cause"]
        or not isinstance(record.get("cats_involved"), (list, tuple))
        or any(not isinstance(value, str) for value in record["cats_involved"])
        or not {row["recipient"], row["cause"]} <= set(record["cats_involved"])
    ):
        return set()
    recipient = owner.all_cats.get(row["recipient"])
    cause = owner.all_cats.get(row["cause"])
    if historical_lookup is not None:
        try:
            if recipient is None:
                recipient = historical_lookup(row["recipient"])
            if cause is None:
                cause = historical_lookup(row["cause"])
        except (ValueError, TypeError, KeyError, OSError):
            return set()
    if recipient is None or cause is None or recipient is cause:
        return set()
    try:
        if token_subject(row["episode"]) != str(cause.ID):
            return set()
        serial = row["episode"].rpartition("@")[2]
        epoch = saved(cause)
        if serial.startswith("legacy:"):
            if (
                epoch is not None
                or getattr(cause, "revives", 0) != 0
                or token(cause) != row["episode"]
            ):
                return set()
        elif epoch is None or not 1 <= int(serial) <= epoch["serial"]:
            return set()
    except (ValueError, TypeError, KeyError):
        return set()
    return {key}


def recognized_for_game(record, game):
    if game is None or getattr(game, "cat_class", None) is None:
        return set()
    reader = None

    def historical(identifier):
        nonlocal reader
        from pathlib import Path
        from scripts.housekeeping.datadir import get_save_dir
        from wilder_worlds_core.historical_cats import HistoricalCats

        if reader is None:
            reader = HistoricalCats(Path(get_save_dir()) / game.clan.name)
        return reader.get(identifier)

    return recognized(record, owner=game.cat_class, historical_lookup=historical)
