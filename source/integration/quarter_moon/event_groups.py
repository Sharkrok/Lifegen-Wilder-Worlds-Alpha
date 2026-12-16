from copy import copy
import re


# Only combine subjects when the rest of the sentence can stay the same.
_PREDICATES = {
    "is": "are",
    "has": "have",
    "was": "were",
    "feels": "feel",
    "recovers": "recover",
    "catches": "catch",
    "suffers": "suffer",
    "needs": "need",
    "returns": "return",
}
_PERSONAL = re.compile(r"\b(he|she|his|her|their|them|they|it|its|a|an|one|another|each|alone)\b", re.I)
_FIELDS = (
    "all_events", "relation_events", "health_events", "other_clans_events", "misc_events",
)


def _notice(event, cats):
    text = getattr(event, "text", None)
    if (
        not isinstance(text, str) or not text.strip() or "<" in text or "{" in text
        or getattr(event, "cat_dict", None)
        or getattr(event, "_ww_event_unknown_fields", None)
        or getattr(event, "_ww_hub_report_uid", None)
    ):
        return None
    types = tuple(event.types)
    if not types or not set(types) <= {"misc", "health", "relation", "other_clans"}:
        return None
    ids = tuple(event.cats_involved)
    if len(ids) == 1 and "health" in types and ids[0] in cats:
        name = str(cats[ids[0]].name)
        if name and text.startswith(name + " "):
            verb, _, rest = text[len(name) + 1:].partition(" ")
            if (
                verb in _PREDICATES and re.fullmatch(r"[^.!?]+[.]", rest)
                and not _PERSONAL.search(rest)
            ):
                return (types, verb, rest), name
    return (types, text, ids), None


def grouped(events, cats):
    result = []
    groups = {}
    for event in events:
        notice = _notice(event, cats)
        if notice is None:
            result.append(event)
            continue
        key, name = notice
        if key not in groups:
            groups[key] = len(result), {}, 0
            result.append(event)
        index, names, count = groups[key]
        if name is not None:
            identifier = event.cats_involved[0]
            if identifier not in names and (len(names) >= 5 or name in names.values()):
                result.append(event)
                continue
            names[identifier] = name
        groups[key] = index, names, count + 1

    for (_, verb, rest), (index, names, count) in groups.items():
        if count < 2:
            continue
        # The Journal, choices and cat histories still use the original events.
        entry = result[index] = copy(result[index])
        if len(names) > 1:
            subjects = list(names.values())
            subject = ", ".join(subjects[:-1]) + " and " + subjects[-1]
            entry.text = f"{subject} {_PREDICATES[verb]} {rest}"
            entry.cats_involved = list(names)
        if count > max(1, len(names)):
            entry.text += f" ({count} times)" if len(names) <= 1 else f" ({count} reports)"
    return result


def group_visible(screen, game):
    # Apply filters first. A hidden event must never add a cat to a visible one.
    cats = getattr(getattr(game, "cat_class", None), "all_cats", {})
    for field in _FIELDS:
        entries = getattr(screen, field, None)
        if entries and len(entries) > 1:
            entries[:] = grouped(entries, cats)
