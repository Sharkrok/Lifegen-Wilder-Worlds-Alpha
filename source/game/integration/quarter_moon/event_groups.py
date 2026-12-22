from copy import copy
from html import escape
import re

from wilder_worlds_core.litter_news import joined_names
from wilder_worlds_core import name_mentions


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


_EFFECT = re.compile(r" \((?:(?:low|medium|high) )?(?:positive|negative|neutral) effect\)$")
_BEDDING = " with assigned duties around camp, tending the dens and clearing away old bedding."


def _story(event):
    # The relationship log still holds the full effect and its intensity.
    if ("relation" not in event.types or "interaction" not in event.types
            or not isinstance(event.text, str)):
        return event
    words = _EFFECT.sub("", event.text)
    if not words or words == event.text:
        return event
    view = copy(event)
    view.text = words
    return view


def _bedding_action(single):
    verb = "pulls" if single else "pull"
    lay = "lays" if single else "lay"
    return f" {verb} the old bedding out of the dens and {lay} down fresh moss."


def bedding_text(subjects, *, player=False):
    return joined_names(subjects) + _bedding_action(len(subjects) == 1 and not player)


def _camp_team(event, cats):
    fields = getattr(event, "_ww_event_unknown_fields", None)
    if (not isinstance(fields, dict) or fields.get("ww_outing_kind") != "camp"
            or set(fields) - {"ww_weekly_activity", "ww_outing_kind", "ww_event_origin"}
            or not isinstance(fields.get("ww_weekly_activity"), str)
            or tuple(event.types) != ("misc", "relation") or getattr(event, "cat_dict", None)
            or getattr(event, "_ww_hub_report_uid", None)):
        return None
    parts = fields["ww_weekly_activity"].split("|")
    if (len(parts) != 4 or parts[0] != "weekly_activity" or not parts[1].isascii() or not parts[1].isdecimal() or len(parts[1]) > 16
            or not parts[2] or parts[3] not in event.cats_involved):
        return None
    origin = getattr(event, "_ww_event_origin", fields.get("ww_event_origin"))
    work_tick = int(parts[1])
    if origin is not None and origin not in (
        {"tick": work_tick, "groups": [parts[2]]},
        {"tick": work_tick + 1, "groups": [parts[2]]},
    ):
        return None
    ids = event.cats_involved
    if not all(i in cats for i in ids) or len(set(ids)) != len(ids):
        return None
    names = [escape(str(cats[i].name)) for i in ids]
    if not isinstance(event.text, str):
        return None
    if event.text == bedding_text(names):
        return (parts[1], parts[2]), dict(zip(ids, names))
    ending = _bedding_action(len(ids) == 1)
    if event.text.endswith(ending):
        roster = event.text[:-len(ending)]
        saved = re.split(r", and | and |, ", roster)
        if (len(saved) == len(ids) and all(re.fullmatch(r"[\w’'-]+", name) for name in saved)
                and event.text == bedding_text(saved)):
            return (parts[1], parts[2]), dict(zip(ids, saved))
        return None
    # Never replace an extra line about a substitute mentor or a personal outcome.
    suffix = (" helps" if len(names) == 1 else " help") + _BEDDING
    if not isinstance(event.text, str) or not event.text.endswith(suffix):
        return None
    roster = event.text[:-len(suffix)]
    if roster != ", ".join(names):
        # An apprentice may earn a new name before the moon recap opens.
        # Keep each name at the time of the event, in its original ID order.
        names = roster.split(", ")
        if len(names) != len(ids) or not all(re.fullmatch(r"[\w’'-]+", name) for name in names):
            return None
    return (parts[1], parts[2]), dict(zip(ids, names))


def _camp_notices(events, cats, player):
    result, teams, blocks = [], {}, []
    for event in events:
        match = _camp_team(event, cats)
        if not match:
            result.append(event)
            continue
        key, names = match
        if key in teams:
            index, others = teams[key]
            if (len(set(names.values())) == len(names) and len(set(others.values())) == len(others)
                    and len(others) + len(names) <= 6 and others.keys().isdisjoint(names)
                    and set(others.values()).isdisjoint(names.values())):
                others.update(names)
                continue
        teams[key] = len(result), names
        blocks.append(teams[key])
        result.append(copy(event))
    # A second block may be needed for a big Clan or two cats with one name.
    for index, people in blocks:
        # Bind by ID before a namesake can take over a former apprentice name.
        subjects = ["You"] if player in people else []
        for uid, name in people.items():
            if uid == player:
                continue
            if name_mentions.available(cats[uid]):
                name = f'<a href="{name_mentions.target([uid])}">{name}</a>'
            subjects.append(name)
        result[index].text = bedding_text(subjects, player=player in people)
        result[index].cats_involved = list(people)
    return result


def group_visible(screen, game):
    # Apply filters first. A hidden event must never add a cat to a visible one.
    cats = getattr(getattr(game, "cat_class", None), "all_cats", {})
    player = getattr(getattr(getattr(game, "clan", None), "your_cat", None), "ID", None)
    for field in (*_FIELDS, "_ww_local_events"):
        entries = getattr(screen, field, None)
        if not entries:
            continue
        if field != "_ww_local_events":
            entries[:] = _camp_notices(grouped(entries, cats), cats, player)
        entries[:] = [_story(event) for event in entries]
