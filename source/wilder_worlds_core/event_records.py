from pathlib import Path
from copy import deepcopy
from collections import Counter
import hashlib, json

KNOWN = frozenset(("text", "types", "cats_involved", "cat_dict"))
ARCHIVE = "ww-event-records.json"


def review_for_game(game):

    runtime = getattr(game, "_wilder_worlds_runtime", None)
    providers = []
    if runtime is not None:
        for owner in sorted(runtime.selected):
            key = owner + ".event-fields"
            if key in runtime.capabilities:
                providers.append(runtime.get(key))

    def review(raw):
        accepted = set()
        for provider in providers:
            values = provider(raw)
            if (
                not isinstance(values, (set, frozenset))
                or not values <= set(raw) - KNOWN
            ):
                raise ValueError(
                    "Owned event field reviewer returned an invalid result"
                )
            accepted.update(values)
        return accepted

    return review


def unrecognized(raw, field_review):
    # An unfamiliar field can belong to an expansion or a newer save format.
    # Keep the original row available rather than dropping data we cannot read.
    return set(raw) - KNOWN - (field_review(raw) if field_review is not None else set())


def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return deepcopy(default)
    except (OSError, UnicodeError, ValueError) as error:
        raise RuntimeError(
            "Saved event data needs review before saving this Clan."
        ) from error


def read_rows(folder):
    rows = read_json(Path(folder) / "events.json", [])
    if not isinstance(rows, list):
        raise RuntimeError("Saved event feed needs review before saving this Clan.")
    return rows


def read_archive(folder):
    path = Path(folder) / ARCHIVE
    value = read_json(path, {"schema": 1, "records": {}})
    if (
        not isinstance(value, dict)
        or type(value.get("schema")) is not int
        or value["schema"] != 1
        or not isinstance(value.get("records"), dict)
    ):
        raise RuntimeError("Saved event archive needs review before saving this Clan.")
    if any(
        not isinstance(row, dict) or "payload" not in row
        for row in value["records"].values()
    ):
        raise RuntimeError(
            "Saved event archive records need review before saving this Clan."
        )
    return value


def context(clan):
    clock = getattr(clan, "_ww_weekly_clock", None)
    return {
        "clan": clan.name,
        "observed_moon": clan.age,
        "observed_week": clock.get("week") if isinstance(clock, dict) else None,
    }


def collect(rows, events, clan, *, field_review=None):
    if len(rows) != len(events):
        raise RuntimeError("Event preservation needs one result per source row.")
    counts = Counter()
    result = {}
    observed = context(clan)
    for raw, event in zip(rows, events):
        reasons = []
        if event is None:
            reasons.append("unsupported-record")
        elif isinstance(raw, dict):
            if unrecognized(raw, field_review):
                reasons.append("unrecognized-fields")
            if getattr(event, "_ww_unresolved_cat_dict", None):
                reasons.append("unresolved-participants")
        if not reasons:
            continue
        encoded = json.dumps(
            raw, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        counts[encoded] += 1
        key = json.dumps(
            [observed, encoded, counts[encoded]],
            sort_keys=True,
            ensure_ascii=False,
            separators=(",", ":"),
        )
        uid = hashlib.sha256(key.encode("utf-8")).hexdigest()
        result[uid] = {
            "payload": deepcopy(raw),
            "observed": deepcopy(observed),
            "reasons": reasons,
        }
    return result


def loaded(folder, rows, events, clan, *, field_review=None):
    read_archive(folder)
    pending = deepcopy(getattr(clan, "_ww_event_pending_records", {}))
    pending.update(collect(rows, events, clan, field_review=field_review))
    clan._ww_event_pending_records = pending


def prepare(folder, events, clan, *, field_review=None):
    read_rows(folder)
    archive = read_archive(folder)
    rows = [event.to_dict() for event in events]
    archive["records"].update(deepcopy(getattr(clan, "_ww_event_pending_records", {})))
    archive["records"].update(collect(rows, events, clan, field_review=field_review))
    return rows, archive if archive["records"] or (
        Path(folder) / ARCHIVE
    ).exists() else None


def preflight(folder):
    read_rows(folder)
    read_archive(folder)


def unsupported_fields(folder, cat_ids, *, field_review=None):
    result = []
    from .historical_cats import HistoricalCats

    historical = HistoricalCats(folder)

    def known(identifier):
        if str(identifier) in cat_ids:
            return True
        try:
            return historical.get(identifier) is not None
        except (ValueError, TypeError, KeyError, OSError):
            return False

    def inspect(raw, prefix):
        if (
            not isinstance(raw, dict)
            or "text" not in raw
            or not isinstance(raw["text"], (str, list))
            or (
                isinstance(raw["text"], list)
                and any(not isinstance(part, str) for part in raw["text"])
            )
        ):
            result.append(prefix + ".unsupported-record")
            return
        result.extend(
            prefix + "." + str(key) for key in sorted(unrecognized(raw, field_review))
        )
        bindings = raw.get("cat_dict") or {}
        if isinstance(bindings, dict):
            result.extend(
                prefix + ".cat_dict." + str(role)
                for role, key in bindings.items()
                if not known(key)
            )

    for index, raw in enumerate(read_rows(folder)):
        inspect(raw, "events." + str(index))
    archive = read_archive(folder)
    result.extend(
        "archive." + key for key in sorted(set(archive) - {"schema", "records"})
    )
    for key, row in archive["records"].items():
        prefix = "archive." + key[:12]
        result.extend(
            prefix + "." + str(name)
            for name in sorted(set(row) - {"payload", "observed", "reasons"})
        )
        observed = row.get("observed")
        reasons = row.get("reasons")
        if (
            len(key) != 64
            or any(c not in "0123456789abcdef" for c in key)
            or not isinstance(observed, dict)
            or set(observed) != {"clan", "observed_moon", "observed_week"}
            or not isinstance(observed.get("clan"), str)
            or not observed["clan"]
            or type(observed.get("observed_moon")) is not int
            or observed["observed_moon"] < 0
            or observed.get("observed_week") is not None
            and (
                type(observed["observed_week"]) is not int
                or not 0 <= observed["observed_week"] < 4
            )
            or not isinstance(reasons, list)
            or not reasons
            or any(
                reason
                not in (
                    "unsupported-record",
                    "unrecognized-fields",
                    "unresolved-participants",
                )
                for reason in reasons
            )
        ):
            result.append(prefix + ".unsupported-envelope")
        inspect(row["payload"], prefix)
    return sorted(set(result))
