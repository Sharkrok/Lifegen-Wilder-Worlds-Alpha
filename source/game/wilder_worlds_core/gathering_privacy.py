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


COUGHS = frozenset(("whitecough", "greencough", "kittencough", "kitten cough"))
COUGH_NEWS = re.compile(r"\b(?:(?:white|green|kitten)[ -]?)?cough(?:s|ing)?\b", re.I)
FATAL = re.compile(r"\b(?:died|killed|death|dead|lost (?:a|their|his|her) life)\b", re.I)


def death_subjects(facts):
    return {
        str(fact["ids"][0])
        for fact in facts
        if str(fact.get("key", "")).startswith("death|") and fact.get("ids")
    }


def needs_speaker(fact, deaths):
    # The death itself is public. A second account of the attack can give
    # away the cause before the leader has even been asked.
    key = fact.get("key", "")
    if not isinstance(key, str):
        return False
    kind = key.partition("|")[0]
    if kind == "outbreak":
        parts = key.split("|")
        return len(parts) == 4 and parts[2].lower() in COUGHS
    if kind not in ("feed", "predator_attack"):
        return False
    text = unescape(str(fact.get("text", "")))
    if COUGH_NEWS.search(text):
        return True
    return bool(FATAL.search(text)) and any(
        str(identifier) in deaths for identifier in fact.get("ids", ())
    )


def visible_facts(report):
    deaths = death_subjects(report.get("facts", ()))
    for fact in report.get("facts", ()):
        if private(fact):
            continue
        # Older reports may have a second copy of a warning in the bulletin.
        # The speaker's decision is the one that counts.
        if "disclosures" in report and needs_speaker(fact, deaths):
            continue
        yield fact


def private(fact):
    if fact.get("kind") in KINDS:
        return True
    text = unescape(re.sub("<[^>]*>", "", str(fact.get("text", "")))).strip()
    return any(re.fullmatch(pattern, text, re.S) for pattern in LEGACY)


def summary(report):

    deaths = death_subjects(report.get("facts", ()))
    hidden = {
        unescape(str(row.get("text", ""))).strip()
        for row in report.get("facts", ())
        if private(row) or ("disclosures" in report and needs_speaker(row, deaths))
    }
    text = report.get("summary", "")
    if not hidden:
        return text
    blocks = []
    for block in re.split(r"<br\s*/?><br\s*/?>", text, flags=re.I):
        parts = re.split(r"<br\s*/?>", block, flags=re.I)
        kept = [
            part for part in parts
            if unescape(re.sub("<[^>]*>", "", part)).strip() not in hidden
        ]
        if len(kept) < len(parts) and kept and kept[-1].endswith(
            (" announces:", " delegates announce:", " news:")
        ):
            kept.pop()
        if kept:
            blocks.append("<br>".join(kept))
    return "<br><br>".join(blocks)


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
