from math import isfinite

SPECIES = {
    "fox",
    "coyote",
    "badger",
    "dog",
    "wolf",
    "maned wolf",
    "bear",
    "snake",
    "wolverine",
    "owl",
    "stoat",
    "hyena",
    "boar",
    "rat",
    "rat king",
    "raptor",
    "eagle",
    "hawk",
    "buzzard",
    "raccoon",
    "weasel",
    "seal",
    "crab",
    "wildcat",
    "other predator",
}
STATUSES = {
    "confirmed eliminated",
    "injured; may still be nearby",
    "driven away; survival not ruled out",
    "at large; not confirmed eliminated; remain alert",
}
TOPICS = {
    "predator",
    "hazard",
    "health",
    "territory",
    "resources",
    "outsiders",
    "training",
    "diplomacy",
}


def require(condition, field):
    if not condition:
        raise ValueError(field)


def text(value):
    return isinstance(value, str) and bool(value)


def json_value(value):
    if value is None or type(value) in (str, bool, int):
        return True
    if type(value) is float:
        return isfinite(value)
    if isinstance(value, list):
        return all(json_value(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and json_value(v) for k, v in value.items())
    return False


def review(value, current_moon):
    patrols = value.get("patrol_reports", [])
    agreements = value.get("agreements", [])
    require(isinstance(patrols, list), "patrol_reports")
    require(isinstance(agreements, list), "agreements")
    identities = set()
    evidence = {}
    for row in patrols:
        require(
            isinstance(row, dict) and not any(k in row for k in ("schema", "version")),
            "patrol_reports.version",
        )
        require(
            all(
                text(row.get(k))
                for k in ("id", "clan", "territory", "season", "patrol_id", "outcome")
            ),
            "patrol_reports.text",
        )
        require(row["id"] not in identities, "patrol_reports.duplicate_id")
        identities.add(row["id"])
        require(
            type(row.get("moon")) is int and 0 <= row["moon"] <= current_moon,
            "patrol_reports.moon",
        )
        require(isinstance(row.get("consequences"), str), "patrol_reports.consequences")
        require(
            all(type(row.get(k)) is bool for k in ("success", "antagonized", "public")),
            "patrol_reports.flags",
        )
        require(
            "reportable" not in row or type(row["reportable"]) is bool,
            "patrol_reports.reportable",
        )
        if "patrol_types" in row:
            kinds = row["patrol_types"]
            require(
                isinstance(kinds, list)
                and bool(kinds)
                and all(
                    isinstance(kind, str)
                    and kind
                    in ("hunting", "border", "training", "med", "herb_gathering")
                    for kind in kinds
                )
                and len(kinds) == len(set(kinds))
                and row.get("path") in ("proceed", "antag", "decline"),
                "patrol_reports.patrol_types",
            )
        if "border_site" in row or "border_kind" in row:
            require(
                text(row.get("border_site")) and row.get("border_kind") in ("outer", "inner", "clan"),
                "patrol_reports.border_site",
            )
        if "border_group" in row:
            require(
                text(row["border_group"])
                and row["border_group"] != row.get("group")
                and "border" in row.get("patrol_types", ()),
                "patrol_reports.border_group",
            )
        if "boundary" in row:
            from .border_findings import valid_boundary

            require(valid_boundary(row), "patrol_reports.boundary")
        participants = row.get("participants")
        require(
            isinstance(participants, list)
            and all(
                isinstance(p, dict) and text(p.get("id")) and text(p.get("name"))
                for p in participants
            ),
            "patrol_reports.participants",
        )
        ids = [p["id"] for p in participants]
        require(len(ids) == len(set(ids)), "patrol_reports.participants.duplicate")
        require(
            row.get("leader_id") is None or row["leader_id"] in ids,
            "patrol_reports.leader_id",
        )
        topics = row.get("topics")
        require(
            isinstance(topics, list)
            and all(isinstance(t, str) and t in TOPICS for t in topics)
            and len(topics) == len(set(topics)),
            "patrol_reports.topics",
        )
        require(
            isinstance(row.get("effects"), dict) and json_value(row["effects"]),
            "patrol_reports.effects",
        )
        if "gathered" in row["effects"]:
            from wilder_worlds_core.patrol_evidence import valid_harvest

            require(
                row.get("public") is True and row.get("path") == "proceed"
                and "public_outcome" not in row
                and valid_harvest(row["effects"]["gathered"]),
                "patrol_reports.effects.gathered",
            )
        stamp = row.get("reported_at")
        require(
            stamp is None
            or type(stamp) is int
            and row["moon"] <= stamp <= current_moon
            and row["public"],
            "patrol_reports.reported_at",
        )
        threats = row.get("threats")
        require(isinstance(threats, list), "patrol_reports.threats")
        seen = set()
        for threat in threats:
            require(
                isinstance(threat, dict)
                and isinstance(threat.get("species"), str)
                and threat["species"] in SPECIES
                and isinstance(threat.get("status"), str)
                and threat["status"] in STATUSES
                and not any(k in threat for k in ("schema", "version")),
                "patrol_reports.threats",
            )
            require(threat["species"] not in seen, "patrol_reports.threats.duplicate")
            seen.add(threat["species"])
            evidence[row["id"] + "|" + threat["species"]] = (row, threat)
    keys = set()
    for row in agreements:
        require(
            isinstance(row, dict) and not any(k in row for k in ("schema", "version")),
            "agreements.version",
        )
        key = row.get("key")
        require(text(key) and key not in keys, "agreements.key")
        keys.add(key)
        require(key in evidence, "agreements.missing_patrol_evidence")
        patrol, threat = evidence[key]
        require(
            patrol["public"]
            and patrol["reported_at"] is not None
            and threat["status"] != "confirmed eliminated",
            "agreements.unresolved_public_evidence",
        )
        require(
            row.get("species") == threat["species"]
            and row.get("territory") == patrol["territory"],
            "agreements.source",
        )
        require(
            type(row.get("since")) is int
            and row["since"] == patrol["reported_at"]
            and type(row.get("until")) is int
            and row["until"] == row["since"] + 3,
            "agreements.dates",
        )
        groups = row.get("groups")
        require(
            isinstance(groups, list)
            and all(text(g) for g in groups)
            and "1" in groups
            and len(set(groups)) == len(groups),
            "agreements.groups",
        )
        # Original report dates and group identities establish provenance. Do
        # not extend an expired agreement or infer that a patrol happened.
        require(
            any(
                report.get("moon") == row["since"]
                and isinstance(report.get("labels"), dict)
                and set(report["labels"]) == set(groups)
                for report in value.get("reports", [])
            ),
            "agreements.missing_gathering_evidence",
        )
