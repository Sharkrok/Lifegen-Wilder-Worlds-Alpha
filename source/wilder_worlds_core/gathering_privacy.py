from html import unescape
import re

KINDS = frozenset(
    ("mates", "separation", "relationship_revealed", "betrayal", "secret_relationship")
)
LEGACY = (
    r".+ have become mates\.",
    r".+ have separated after weeks of arguments\.",
    r"Word of .+ relationship has reached both camps\..*",
    r".+ confronts .+ about the hidden relationship\..*",
)


def private(fact):
    if fact.get("kind") in KINDS:
        return True
    text = unescape(re.sub("<[^>]*>", "", str(fact.get("text", "")))).strip()
    return any(re.fullmatch(pattern, text, re.S) for pattern in LEGACY)


def summary(report):

    hidden = {
        unescape(str(row.get("text", ""))).strip()
        for row in report.get("facts", ())
        if private(row)
    }
    text = report.get("summary", "")
    if not hidden:
        return text
    parts = re.split(r"(<br\s*/?>)", text, flags=re.I)
    return "".join(
        part
        for part in parts
        if unescape(re.sub("<[^>]*>", "", part)).strip() not in hidden
    )


def repair(report):

    hidden = [row for row in report.get("facts", ()) if private(row)]
    if not hidden:
        return False
    cleaned = summary(report)
    retained = report.setdefault("clan_private_facts", [])
    keys = {row["key"] for row in retained}
    retained.extend(row for row in hidden if row["key"] not in keys)
    report["facts"] = [row for row in report["facts"] if not private(row)]
    report["summary"] = cleaned
    return True
