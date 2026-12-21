from types import SimpleNamespace

from . import personal_feed as feed
from .df_meetings import audience


READERS = "ww_event_readers"


def _gathering(event, row, clan):
    try:
        from expansions.echoes_of_the_clans import feed_attendance
    except ImportError:
        return []
    viewer = clan.your_cat
    if viewer is None:
        return []
    try:
        report = feed_attendance.report_for_event(SimpleNamespace(clan=clan), event)
        if not report:
            return []
        account = feed.gathering(event, report, viewer, feed_attendance.player_group(report))
    except ValueError:
        return []
    if account is None:
        return []
    row["text"] = account.text
    delegate = getattr(account, "_ww_returning_delegate", None)
    if delegate:
        speaker, name = delegate
        row["actors"].setdefault(speaker, {"name": name})
        if speaker not in row["cats"]:
            row["cats"].append(speaker)
    return [str(viewer.ID)]


def _readers(event, clan):
    fields = getattr(event, "_ww_event_unknown_fields", None) or {}
    if not isinstance(fields, dict):
        return []
    viewer = clan.your_cat
    if "ww_forest_viewer" not in fields:
        forest = audience(event, viewer)
        if forest is not None:
            return [str(viewer.ID)] if forest else []
    memory = getattr(event, "_ww_short_remembrance", None)
    if memory is not None:
        if not isinstance(memory, dict) or not isinstance(memory.get("actor"), str):
            return []
        actor = memory["actor"]
        return [actor] if feed.for_viewer(event, SimpleNamespace(ID=actor)) is not None else []
    for key in (feed.ATTENDANCE, feed.BIRTH_ATTENDANCE, "ww_grief_witnesses"):
        if key in fields:
            candidates = fields[key]
            if not feed.valid_attendance(candidates):
                return []
            break
    else:
        candidates = list(event.cats_involved or ())
        for key in ("ww_forest_viewer", "ww_faith_viewer", "ww_weather_viewer"):
            if key in fields:
                candidates.append(fields[key])
    return sorted({uid for uid in candidates if isinstance(uid, str) and uid
                   and feed.witnessed(event, SimpleNamespace(ID=uid))})


def remember(event, row, clan):
    from .leader_event_privacy import FIELD, PRIVATE

    if FIELD in row or PRIVATE in row:
        return
    roles = getattr(event, "cat_dict", None) or {}
    player = roles.get("y_c")
    if player is not None:
        row["roles"]["y_c"] = str(getattr(player, "ID", player))
    fields = getattr(event, "_ww_event_unknown_fields", None) or {}
    if ("gathering" in row["types"] or getattr(event, "gathering_report_id", None)
            or "gathering_report_id" in fields
            or row["text"].startswith("The delegates return from the full-moon Gathering.")):
        row[READERS] = _gathering(event, row, clan)
    elif row["types"] and all(kind.isdecimal() for kind in row["types"]):
        row[READERS] = row["types"][:] if len(row["types"]) == 1 else []
    else:
        row[READERS] = _readers(event, clan)


def can_read(row, viewer):
    from .leader_event_privacy import FIELD, PRIVATE

    if row.get("category") != "Event" or FIELD in row or PRIVATE in row:
        return True
    if viewer is None:
        return False
    actor = str(viewer.ID)
    kinds = row.get("types", ())
    if READERS in row:
        readers = row[READERS]
        if not feed.valid_attendance(readers) or actor not in readers:
            return False
        if "relation" not in kinds:
            return True
        from .relationship_accounts import decision_owner

        owner = decision_owner(kinds, row.get("text"), row.get("roles", {}))
        if owner is not None:
            return actor == owner
        if "interaction" not in kinds or len(readers) < 2:
            return True
    if kinds and all(kind.isdecimal() for kind in kinds):
        return list(kinds) == [actor]
    if "ww_faith_viewer" in row:
        return actor == row["ww_faith_viewer"]
    ids = row.get("cats", ())
    if actor not in ids or row["text"].startswith("The delegates return from the full-moon Gathering."):
        return False
    names = row.get("actors", {})
    roles = {role: SimpleNamespace(ID=uid, name=names.get(uid, {}).get("name"))
             for role, uid in row.get("roles", {}).items() if role != "y_c"}
    if READERS in row:
        from .relationship_occasions import earlier_thought

        owner = earlier_thought(row["text"], roles, shared_log=True)
        return owner is None or actor == owner
    event = SimpleNamespace(text=row["text"], types=kinds, cats_involved=ids, cat_dict=roles,
                            _ww_event_unknown_fields=row)
    if audience(event, None) is not None:
        return False
    if not roles and "alert" in kinds:
        return len(ids) == 1 and row.get("roles", {}).get("y_c", actor) == actor
    return feed.witnessed(event, viewer)
