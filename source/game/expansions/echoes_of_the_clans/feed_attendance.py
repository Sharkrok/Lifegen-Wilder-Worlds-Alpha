from .state import read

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
        and row.get("mc_id", game.clan.your_cat.ID) == game.clan.your_cat.ID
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
