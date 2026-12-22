from wilder_worlds_core.services import optional_callback
from .attendance import _lost
from .state import living_player_group, player_group, read

IDENTITY = "gathering_report_id"
INSTRUCTION = "Select a Clan symbol below to see its attending cats and their roles."


def identity(event):
    fields = getattr(event, "_ww_event_unknown_fields", {})
    if not isinstance(fields, dict):
        raise ValueError("The saved Gathering event identity needs review.")
    active, saved = getattr(event, IDENTITY, None), fields.get(IDENTITY)
    if any(
        value is not None and (not isinstance(value, str) or not value)
        for value in (active, saved)
    ):
        raise ValueError("The saved Gathering event identity needs review.")
    if active is not None and saved is not None and active != saved:
        raise ValueError("The saved Gathering event identities disagree.")
    return active if active is not None else saved


def tag(event, identifier):
    if not isinstance(identifier, str) or not identifier:
        raise ValueError("A Gathering report identity is required.")
    prior = identity(event)
    if prior is not None and prior != identifier:
        raise ValueError("This event belongs to another Gathering.")
    fields = dict(getattr(event, "_ww_event_unknown_fields", {}))
    fields[IDENTITY] = identifier
    event._ww_event_unknown_fields = fields
    event.gathering_report_id = identifier


def matches(event, identifier, texts):
    existing = identity(event)
    return (
        existing == identifier
        if existing is not None
        else getattr(event, "text", None) in texts
    )


def attendance(report):

    delegates = report.get("delegations")
    if not isinstance(delegates, dict) or not delegates:
        raise ValueError("The saved Gathering delegation needs review.")
    for key in ("attendance", "labels", "logos"):
        if not isinstance(report.get(key), dict) or set(report[key]) != set(delegates):
            raise ValueError("The saved Gathering attendance needs review.")
    seen = set()
    for group, ids in delegates.items():
        rows = report["attendance"][group]
        if (
            not isinstance(group, str)
            or not group
            or not isinstance(ids, list)
            or not isinstance(rows, list)
            or not isinstance(report["labels"][group], str)
            or not report["labels"][group]
            or report["logos"][group] is not None
            and not isinstance(report["logos"][group], str)
        ):
            raise ValueError("The saved Gathering Clan identity needs review.")
        if (
            any(
                not isinstance(row, dict)
                or any(
                    not isinstance(row.get(key), str) or not row[key]
                    for key in ("id", "name", "role")
                )
                for row in rows
            )
            or [row["id"] for row in rows] != ids
            or len(set(ids)) != len(ids)
            or seen.intersection(ids)
        ):
            raise ValueError("The saved Gathering attendance and delegates disagree.")
        seen.update(ids)
    return report["attendance"]


def heard_exchanges(game, report):
    player = game.clan.your_cat
    if (not player or report.get("mc_id", player.ID) != player.ID
            or not report.get("attended")
            or player.ID not in report.get("delegations", {}).get(player_group(report), ())):
        return
    for exchange in report.get("social", ()):
        if (player.ID in exchange.get("ids", ()) or player.ID in exchange.get("witnesses", ())
                or exchange in report.get("diplomatic_outcomes", ())):
            if isinstance(exchange.get("heard"), str) and exchange not in report.get("diplomatic_outcomes", ()):
                yield dict(exchange, text=exchange["heard"])
            else:
                yield exchange


def returning_cat(game, owner, report):
    from dialogue.voices import disposition, temperament

    viewer = game.clan.your_cat
    group = player_group(report)
    away = optional_callback(game, "native.camp.away_on_journey")
    choices = []
    for key in report["delegations"].get(group, ()):
        cat = owner.all_cats.get(key)
        if (cat is None or cat.ID == viewer.ID or cat.dead
                or getattr(cat, "faded", False) or getattr(cat, "example", False)
                or not getattr(cat, "in_camp", True) or str(cat.status.group_ID) != group
                or getattr(cat.status, "is_outsider", False) or _lost(cat, group)
                or away and away(cat)):
            continue
        feeling = disposition(cat, viewer)
        close = feeling in ("friendly", "close", "devoted")
        distant = feeling in ("guarded", "hostile")
        voice = "guarded" if distant else "close" if close else temperament(cat)
        choices.append((2 if close else 0 if distant else 1, key, voice))
    if choices:
        _, speaker, voice = max(choices, key=lambda choice: choice[0])
        return speaker, voice
    return None


def can_hear(game, report):
    player = game.clan.your_cat
    if player is None or report.get("mc_id", player.ID) != player.ID:
        return False
    group = player_group(report)
    delegates = report.get("delegations", {}).get(group, ())
    if report.get("attended") and player.ID in delegates:
        return True
    if not group or not delegates:
        return False
    if report.get("delivered") and "heard_return" in report:
        return report["heard_return"] is True
    if living_player_group(game) != group or not getattr(player, "in_camp", True):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return not _lost(player, group) and not (away and away(player))


def report_for_event(game, event, *, reports=None):
    if reports is None:
        value = read(game)
        reports = value.get("reports", []) if value else []
    identifier = identity(event)
    ready = [
        row
        for row in reports
        if row.get("flow_version") == 2
        and row.get("resolved")
        and row.get("delivered")
        and not row.get("superseded")
        and row["delivery_moon"] <= game.clan.age
        and can_hear(game, row)
    ]
    if identifier is not None:
        matches = [row for row in ready if row["id"] == identifier]
    else:
        ids = getattr(event, "cats_involved", None)
        matches = [
            row
            for row in ready
            if isinstance(ids, list)
            and ids
            and isinstance(row.get("feed_text"), str)
            and row["feed_text"] == event.text
            and set(ids) == {i for group in row["delegations"].values() for i in group}
        ]
    if len(matches) != 1:
        return None
    attendance(matches[0])
    return matches[0]
