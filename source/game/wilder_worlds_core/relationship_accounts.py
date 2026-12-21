import re

from .social_residence import MOVING_ON


_ARGUMENT = re.compile(
    r'(?P<mates>[^<.!?,:“”"\n]+? and [^<.!?,:“”"\n]+?) have been arguing with each other [^<.!?\n]+\. '
    r"[^<.!?\n]+Clan is secretly relieved when they announce that they(?:'|’|&#x27;)re no longer mates\."
    r"(?=$|<br>|\s+-\s+)"
)
_LETTING_GO = re.compile(r"[^<.!?\n]+ will always love (?P<mate>[^<.!?\n]+), but has decided to move on\.")


def decision_owner(types, text, roles):
    if MOVING_ON not in types and not (
        "relation" in types and isinstance(text, str) and _LETTING_GO.fullmatch(text)
    ):
        return None
    first, second = roles.get("m_c"), roles.get("r_c")
    actor = getattr(first, "ID", first)
    partner = getattr(second, "ID", second)
    if not actor or not partner or actor == partner:
        return ""
    return str(actor)


def account(text):
    if not isinstance(text, str):
        return text
    if "secretly relieved" in text:
        match = _ARGUMENT.match(text)
        if match:
            return f"After another argument, {match['mates']} tell the Clan they’re no longer mates." + text[match.end():]
    if text.endswith("decided to move on."):
        match = _LETTING_GO.fullmatch(text)
        if match:
            return f"You still love {match['mate']}. You’re ready to let go of the life you’d planned together."
    return text


def thought_owner(entry, roles):
    from .relationship_occasions import earlier_thought

    if not isinstance(entry, str):
        return None
    story = entry.partition(" - ")[0].partition(" (")[0]
    return earlier_thought(story, roles, shared_log=True)


def shared_history(first, second, *edges):
    roles = {"m_c": first, "r_c": second}
    return any(
        isinstance(line, str) and line.strip() and thought_owner(line, roles) is None
        for edge in edges for line in (getattr(edge, "log", None) or ())
    )


def _parting(entry, roles):
    if _ARGUMENT.match(entry):
        return True
    if "mates" not in entry:
        return False
    from html import escape
    from .social_replies import BREAKUP_STORIES, BORDER_STORIES

    names = [escape(str(getattr(cat, "name", ""))) for cat in roles.values()]
    return any(
        entry.startswith(template.format(one=one, two=two))
        for collection in (BREAKUP_STORIES, BORDER_STORIES)
        for template in collection.values()
        for one, two in (names, names[::-1])
    )


def visible_relationship_log(relationship, viewer, lines=None):
    roles = {"m_c": relationship.cat_from, "r_c": relationship.cat_to}
    reader = str(viewer.ID) if viewer is not None else None
    involved = reader in {str(cat.ID) for cat in roles.values()}
    result = []
    for entry in relationship.log if lines is None else lines:
        if not isinstance(entry, str):
            continue
        owner = thought_owner(entry, roles)
        if owner is not None and owner != reader:
            continue
        if not involved and _parting(entry, roles):
            continue
        result.append(account(entry))
    return result
