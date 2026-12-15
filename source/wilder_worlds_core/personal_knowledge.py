from copy import deepcopy

KEY = "brook_personal_knowledge"


DISCOVERY_KINDS = frozenset(
    (
        "Dark Forest encounter",
        "leadership_life_memory",
        "cruel_leader_disapproval",
        "Patrol change motive",
        "Caught sneaking with a motive",
        "Caught a cat sneaking out",
        "Leader-parent resentment",
        "Leader-parent comparisons",
        "Leader-child peer awe",
        "Sheltered outsider bond",
        "Private hired attack",
    )
)


def noteworthy(kind, details=None):

    if isinstance(kind, str) and kind in DISCOVERY_KINDS:
        return True
    marker = details.get("knowledge_note") if isinstance(details, dict) else None
    return (
        isinstance(marker, dict)
        and type(marker.get("schema")) is int
        and marker["schema"] == 1
        and marker.get("kind") in ("secret", "disposition", "significant_witness")
    )


def learn(cat, topics, moon, source, details, *, preserve_history=False):
    beginning = cat.history.beginning
    if beginning is not None and not isinstance(beginning, dict):
        return False
    topics = tuple(topics)
    current = (beginning or {}).get(KEY, {})
    if (
        not isinstance(current, dict)
        or type(current.get("version", 1)) is not int
        or current.get("version", 1) != 1
        or not isinstance(current.get("known", {}), dict)
    ):
        return False
    pending = False
    for topic in topics:
        row = current.get("known", {}).get(topic)
        if row is not None and (
            not isinstance(row, dict) or not isinstance(row.get("sources"), dict)
        ):
            return False
        if row is None or source not in row["sources"]:
            pending = True
    if not pending:
        return False
    book = dict(beginning or {}) if preserve_history else deepcopy(beginning or {})
    value = deepcopy(book.get(KEY, {})) if preserve_history else book.get(KEY, {})
    if (
        not isinstance(value, dict)
        or type(value.get("version", 1)) is not int
        or value.get("version", 1) != 1
        or not isinstance(value.get("known", {}), dict)
    ):
        return False
    value.setdefault("known", {})
    for topic in topics:
        row = value["known"].get(topic)
        if row is not None and (
            not isinstance(row, dict) or not isinstance(row.get("sources"), dict)
        ):
            return False
    changed = False
    for topic in topics:
        row = value["known"].setdefault(topic, dict(learned_moon=moon, sources={}))
        if source not in row["sources"]:
            row["sources"][source] = deepcopy(details)
            changed = True
    if changed:
        value["version"] = 1
        book[KEY] = value
        if preserve_history and beginning is not None:
            beginning[KEY] = value
        else:
            cat.history.beginning = book
    return changed
