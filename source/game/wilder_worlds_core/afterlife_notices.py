from functools import wraps
from html import escape
import re
import sys

from .clan_relations import FOUNDING_GROUP, groups
from .player_clan import flavor_group


REALMS = {"2": "StarClan", "4": "the Dark Forest"}
ROLLCALL = re.compile(
    r"\A((?:This|The) past moon, .+? )"
    r"((?:has|have) taken .+? place in (?:StarClan|the Dark Forest))\."
)
CLAIM = re.compile(
    r"\b(travelled to|traveled to|place in|joined) (StarClan|the Dark Forest)\b"
)
UNCERTAIN = re.compile(
    r"\b(not|never|might|could|would|wishes?|hopes?|whether|if)\b|n['’]t\b", re.I
)


def destination(cat):
    return (
        REALMS.get(str(cat.status.group_ID)) if cat is not None and cat.dead else None
    )


def last_clan(cat, world):
    previous = cat.status.get_last_living_group()
    return str(previous) if str(previous) in groups(world) else None


def local_death(cat, game):
    world = getattr(game, "clan", None)
    if world is None or not cat.dead:
        return False
    group = last_clan(cat, world)
    return group is not None and group == flavor_group(world)[0]


def install_cats(owner, game):

    if owner.__dict__.get("_ww_resident_mourning", False):
        return
    native = owner.die

    @wraps(native)
    def die(cat, body=True, grief_allowed=True):
        was_dead = cat.dead
        result = native(cat, body, grief_allowed)
        world = getattr(game, "clan", None)
        if (not was_dead and cat.dead and getattr(world, "your_cat", None) is cat
                and owner.all_cats.get(str(cat.ID)) is cat):
            from scripts.event_class import Single_Event
            from .spirit_crossing import arrive
            arrive(game, Single_Event)
        if (
            was_dead
            or not cat.dead
            or not grief_allowed
            or world is None
            or owner.all_cats.get(str(cat.ID)) is not cat
        ):
            return result
        group = last_clan(cat, world)
        if group is None:
            return result
        if group != FOUNDING_GROUP:
            changed = []
            try:
                if not owner.__dict__.get("_ww_death_knowledge", False):
                    for recipient in owner.all_cats.values():
                        if (
                            cat.ID in recipient.relationships
                            and str(recipient.status.group_ID) != group
                        ):
                            original = recipient.relationships
                            view = dict(original)
                            view.pop(cat.ID)
                            changed.append((recipient, original))
                            recipient.relationships = view
                cat.grief(body)
            finally:
                for recipient, original in changed:
                    recipient.relationships = original
        if local_death(cat, game):
            if cat not in game.dead_cats_to_grieve:
                game.dead_cats_to_grieve.append(cat)
            if body:
                from .event_records import announce_death

                announce_death(game, cat, group)
        else:
            game.dead_cats_to_grieve[:] = [
                cause for cause in game.dead_cats_to_grieve if cause is not cat
            ]
        return result

    owner.die = die
    owner._ww_resident_mourning = True


def bind_clan(text, cats):

    module = sys.modules.get("scripts.game_structure")
    world = getattr(getattr(module, "game", None), "clan", None)
    if world is None or not all(
        callable(getattr(cat.status, "get_last_living_group", None)) for cat in cats
    ):
        return text
    subjects = {last_clan(cat, world) for cat in cats}
    if len(subjects) != 1 or None in subjects:
        return text
    import i18n

    clan = groups(world)[subjects.pop()]
    name = escape(i18n.t("general.clan", name=str(clan.name)))
    return re.sub(r"(?<!\w)c_n(?!\w)", lambda match: name, text)


def _weekly_notice(text, match, cats, claim):
    # The vigil decides who stays, and sometimes there's no body to bury.
    # Only shorten the stock announcement that assumes a funeral took place.
    if not text.endswith(" final resting place.") or "circle of mourners" not in text:
        return None
    single = len(cats) == 1
    if single and not text.startswith("This past moon, m_c has taken {PRONOUN/m_c/poss}"):
        return None
    if not single and not text.startswith("The past moon, "):
        return None
    names = escape(str(cats[0].name)) if single else match.group(1).split(", ", 1)[1].rstrip()
    if " taken " in claim:
        verb = "has" if single else "have"
        claim = f"{verb} joined {claim.split(' place in ', 1)[1]}"
    clan = bind_clan("c_n", cats)
    if clan == "c_n":
        clan = "The Clan"
    loss = "a Clanmate" if single else "their Clanmates"
    return f"{names} {claim}. {clan} mourns the loss of {loss}."


def is_rollcall(text):
    return isinstance(text, str) and (
        bool(ROLLCALL.match(text))
        or text.endswith((" mourns the loss of a Clanmate.", " mourns the loss of their Clanmates."))
        and any(part in text for part in (" joined StarClan.", " joined the Dark Forest.", " passed on."))
    )


def rollcall(text, cats):

    cats = tuple(cats)
    match = ROLLCALL.match(text) if isinstance(text, str) else None
    if not match or not cats or any(cat is None or not cat.dead for cat in cats):
        return text
    realms = {destination(cat) for cat in cats}
    claim = match.group(2)
    if len(realms) == 1 and None not in realms:
        claim = re.sub(r"(?:StarClan|the Dark Forest)$", realms.pop(), claim)
    else:
        claim = ("has" if claim.startswith("has ") else "have") + " passed on"
    notice = _weekly_notice(text, match, cats, claim)
    if notice is not None:
        return notice
    return bind_clan(text[: match.start(2)] + claim + text[match.end(2) :], cats)


def repair(events, owner):

    for event in events:
        if "birth_death" not in event.types or not isinstance(event.text, str):
            continue
        identifiers = list(dict.fromkeys(event.cats_involved))
        cats = [owner.all_cats.get(str(identifier)) for identifier in identifiers]
        original = event.text
        if ROLLCALL.match(original):
            event.text = rollcall(original, cats)
        elif (
            len(cats) == 1
            and destination(cats[0]) is not None
            and not UNCERTAIN.search(original)
        ):
            event.text = CLAIM.sub(
                lambda match: match.group(1) + " " + destination(cats[0]), original
            )
