from copy import deepcopy

KEY = "brook_cross_pairs"
STAGES = frozenset(("friends", "secret_meetings", "secret_mates", "united", "ended"))
KNOWN = frozenset(
    (
        "cats",
        "custody_checked",
        "custody_destination",
        "discovery",
        "groups",
        "key",
        "kit_ids",
        "last_meeting_context",
        "last_meeting_moon",
        "meeting_place",
        "last_trial_attempt",
        "mate_reactions",
        "mates_since",
        "meetings",
        "processed_moon",
        "revealed",
        "revealed_moon",
        "revision",
        "since",
        "stage",
        "stay_separate",
        "transfer_cooldowns",
        "transfer_moon",
        "trials",
        "witnesses",
        "ww_npc_request",
        "ww_cross_births",
        "ww_weekly_meeting",
        "ww_npc_weekly_contact",
        "ww_border_visit_invitation",
        "ww_meeting_kind",
        "ww_platonic_meetings",
        "ww_mate_anniversary",
        "ww_mate_tradition",
        "ww_mate_discovery_end",
    )
)


class PairError(ValueError):
    pass


def pair_key(first, second):
    identifiers = [str(first.ID), str(second.ID)]
    if len(set(identifiers)) != 2 or any(
        not value or "|" in value for value in identifiers
    ):
        raise PairError("Cross-Clan records need two distinct cat identities.")
    return "|".join(sorted(identifiers))


def mapping(cat):
    beginning = cat.history.beginning
    if beginning is None:
        return {}
    if not isinstance(beginning, dict):
        raise PairError("The retained cross-Clan history needs review.")
    value = beginning.get(KEY, {})
    if not isinstance(value, dict):
        raise PairError("The retained cross-Clan record map needs review.")
    return value


def validate(record, first, second):
    key = pair_key(first, second)
    if (
        not isinstance(record, dict)
        or record.get("key") != key
        or not isinstance(record.get("cats"), list)
        or len(record["cats"]) != 2
        or any(not isinstance(value, str) for value in record["cats"])
        or set(record["cats"]) != {str(first.ID), str(second.ID)}
        or not isinstance(record.get("groups"), list)
        or len(record["groups"]) != 2
        or any(not isinstance(value, str) or not value for value in record["groups"])
        or not isinstance(record.get("stage"), str)
        or record["stage"] not in STAGES
        or type(record.get("since")) is not int
        or record["since"] < 0
        or type(record.get("revision", 0)) is not int
        or record.get("revision", 0) < 0
        or type(record.get("revealed")) is not bool
    ):
        raise PairError("Unsupported cross-Clan pair data was preserved.")
    if (record["revealed"] or "revealed_moon" in record) and (
        type(record.get("revealed_moon")) is not int or record["revealed_moon"] < 0
    ):
        raise PairError("The recorded disclosure date needs review.")
    if not isinstance(record.get("mate_reactions", {}), dict):
        raise PairError("The recorded mate reactions need review.")
    if "meeting_place" in record:
        from wilder_worlds_core.hideaways import validate_meeting

        validate_meeting(record["meeting_place"], record["cats"])
    return record


def find(first, second):
    key = pair_key(first, second)
    rows = [mapping(cat)[key] for cat in (first, second) if key in mapping(cat)]
    for row in rows:
        validate(row, first, second)
    if not rows:
        return None
    result = deepcopy(max(rows, key=lambda row: row.get("revision", 0)))
    if any(row["revealed"] for row in rows):
        result["revealed"] = True
        result["revealed_moon"] = min(
            row["revealed_moon"] for row in rows if row["revealed"]
        )
    reactions = {}
    for row in rows:
        for name, value in row.get("mate_reactions", {}).items():
            if name in reactions and reactions[name] != value:
                raise PairError(
                    "Conflicting mate reactions need review; neither copy was changed."
                )
            reactions[name] = deepcopy(value)
        for name, value in row.items():
            if name not in KNOWN:
                if name in result and result[name] != value:
                    raise PairError("Conflicting unknown pair fields need review.")
                result[name] = deepcopy(value)
    result["mate_reactions"] = reactions
    # Older alpha versions saved the label used to present the meeting. The
    # actual stage is authoritative, and the next preview derives a fresh label.
    result.pop("ww_meeting_kind", None)
    return result


def store(record, first, second, *, expected_revision):

    current = find(first, second)
    revision = (current or {}).get("revision", 0)
    if type(expected_revision) is not int or expected_revision != revision:
        raise PairError("The cross-Clan pair changed. Review the choice again.")
    updated = deepcopy(record)
    validate(updated, first, second)
    updated.pop("ww_meeting_kind", None)
    if updated.get("revision", 0) != expected_revision:
        raise PairError("The proposed cross-Clan record is stale.")
    if current:
        for name, value in current.items():
            if name not in KNOWN:
                if name in updated and updated[name] != value:
                    raise PairError("The choice would replace an unknown pair field.")
                updated[name] = deepcopy(value)
        if current["revealed"]:
            updated["revealed"] = True
            updated["revealed_moon"] = min(
                current["revealed_moon"],
                updated.get("revealed_moon", current["revealed_moon"]),
            )
        reactions = deepcopy(current.get("mate_reactions", {}))
        for name, value in updated.get("mate_reactions", {}).items():
            if name in reactions and reactions[name] != value:
                raise PairError("The choice would replace a recorded mate reaction.")
            reactions[name] = deepcopy(value)
        if reactions:
            updated["mate_reactions"] = reactions
    updated["revision"] = revision + 1
    previous = [deepcopy(cat.history.beginning) for cat in (first, second)]
    try:
        for cat in (first, second):
            beginning = (
                deepcopy(cat.history.beginning)
                if cat.history.beginning is not None
                else {}
            )
            beginning.setdefault(KEY, {})[updated["key"]] = deepcopy(updated)
            cat.history.beginning = beginning
    except Exception:
        for cat, old in zip((first, second), previous):
            cat.history.beginning = old
        raise
    return deepcopy(updated)
