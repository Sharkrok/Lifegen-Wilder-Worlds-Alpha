"""Name the outside party only when a scene binds it to a specific Clan."""
import re


def clan_reference(text, other):
    if not other or not isinstance(text, str) or not any(w in text for w in ("Clan", "enemy", "hostile", "rival")):
        return text
    raw = other if isinstance(other, str) else getattr(other, "name", None)
    if not isinstance(raw, str) or not raw.strip() or raw in ("Unknown", "Outsiders", "Unknown Clan", "None"):
        return text
    name = raw if raw.endswith("Clan") else raw + "Clan"
    # Keep general questions, unidentified scents and speculation intact.
    if re.search(r"\b(?:unknown|unidentified|perhaps|might|could|whether|suspect|whichever|any)\b", text, re.I):
        return text
    text = re.sub(r"\b(?:an enemy|a hostile|a rival|a warring|the enemy|the hostile) Clan\b",
                  lambda _: name, text)
    text = re.sub(r"\b(an enemy|a rival|a hostile) (warrior|apprentice|patrol)\b",
                  lambda m: ("an " if name[0].lower() in "aeiou" else "a ") + name + " " + m[2], text)
    return re.sub(r"\b(from|with|against|by|into|raided|attacked) (another|a neighbou?ring) Clan\b",
                  lambda m: m[1] + " " + name, text)


def patrol_loss(text, report):
    """A known border incident can name the Clan without sharing a witness's story."""
    from html import escape

    neighbor = report.get("neighbor")
    if not isinstance(neighbor, dict) or not isinstance(neighbor.get("name"), str):
        return text
    name = escape(neighbor["name"].removesuffix("Clan")) + "Clan"
    if "was killed in a border ambush by a hostile Clan." in text:
        territory = report.get("territory", "").partition(" - ")[0]
        direction = {"West border": "western", "East border": "eastern",
                     "North border": "northern", "South border": "southern"}.get(territory)
        location = f" on the {direction} border" if direction else " at the border"
        return text.replace("was killed in a border ambush by a hostile Clan.",
                            f"was killed when {name} ambushed the patrol{location}.")
    return clan_reference(text, name)
