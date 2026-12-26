"""Private messages from the dead. Visitors never join a living roster."""

from random import Random
from integration.quarter_moon.clock import Calendar


MEMORY = "ww_spirit_visits"


def senses(cat):
    check = getattr(getattr(cat, "skills", None), "meets_skill_requirement", None)
    return bool(check and not cat.dead and not cat.faded and check("GHOST", 1))


def kin(cat):
    return {getattr(cat, "parent1", None), getattr(cat, "parent2", None),
            *(getattr(cat, "adoptive_parents", None) or ())} - {None, ""}


def message(spirit, player, clan, cats, gathering):
    """Only the victim can hint at a hidden murder, never identify the killer."""
    history = getattr(spirit, "history", None)
    for death in (getattr(history, "murder", None) or {}).get("is_victim", ()) or ():
        if not isinstance(death, dict):
            continue
        known = death.get("revealed")
        killer = cats.get(death.get("murderer"))
        if (isinstance(known, dict) and known.get("to_clan") is False
                and player.ID not in (known.get("aware_individuals") or ())
                and killer and killer is not player and not killer.dead
                and killer.status.group_ID == player.status.group_ID):
            return ("secret", "I knew the cat who killed me. You share a den or a meal with them, "
                    "and you’ve never had any reason to be afraid. Ask who saw me last. Ask twice.")
    lives = getattr(clan, "leader_lives", 0)
    if getattr(clan, "leader", None) and lives == 1:
        return ("warning", "I watched a star fall from the sky last night. Your leader has one life left. "
                "If there’s fighting, don’t let your leader stand alone.")
    if spirit.ID in kin(player):
        return ("family", "I thought I’d have to call your name. You picked me out of all these cats "
                "before I could open my mouth. You always did know where to find me.")
    if spirit.ID in (getattr(player, "former_mentor", None) or ()):
        return ("mentor", "I’ve seen you stop to listen before you set a paw down. I used to wonder "
                "if you’d ever learn that. Now it’s your turn to show someone else.")
    if gathering:
        return ("prophecy", "I dreamed of two cats drinking from the same pool. Each wore a different "
                "Clan’s scent. When the water runs low, remember who made room for you tonight.")
    if getattr(clan, "current_season", "") in ("Leaf-bare", "Leaf-fall"):
        return ("warning", "The frost has crept right through the brambles. Check the nests along "
                "the edge of the den. The oldest cats won’t always tell you they’re cold.")
    return ("omen", "I saw a feather caught in a thorn bush. A wren tried to tug it free, and a hawk "
            "came down without a sound. If you hear a warning cry on your next hunt, look up first.")


def visit(owner, game, report=None):
    """Roll once per week or Gathering without advancing the game's random stream."""
    clan = game.clan
    player = clan.your_cat
    if not senses(player) or (report is not None and not report.get("attended")):
        return None
    clock = Calendar.load(clan.age, getattr(clan, "_ww_weekly_clock", None))
    place = "gathering" if report is not None else "camp"
    key = str(report["id"]) if report is not None else str(clock.tick)
    rng = Random(f"{clan.name}|{player.ID}|{place}|{key}|spirit")
    if rng.randrange(8 if report is not None else 32):
        return None
    prior = (player.history.beginning or {}).get(MEMORY, {})
    if not isinstance(prior, dict) or prior.get(place) == key:
        return None
    if type(prior.get("tick")) is int and 0 <= clock.tick - prior["tick"] < 4:
        return None
    family = kin(player)
    contacts = family.union(player.mate or (), player.former_mentor or ())
    candidates = []
    for spirit in owner.all_cats.values():
        if (not spirit.dead or spirit.faded or spirit.example or spirit is player
                or str(spirit.status.group) not in ("starclan", "unknown_residence")):
            continue
        bond = player.relationships.get(spirit.ID)
        if not (spirit.ID in contacts or player.ID in kin(spirit) or family & kin(spirit)
                or getattr(bond, "like", 0) >= 25 or getattr(bond, "trust", 0) >= 25):
            continue
        if (getattr(spirit.history, "beginning", None) or {}).get("brook_soul_lost"):
            continue
        kind, line = message(spirit, player, clan, owner.all_cats, report is not None)
        if prior.get("line") != line:
            candidates.append((spirit, kind, line))
    if not candidates:
        return None
    secrets = [row for row in candidates if row[1] == "secret"]
    spirit, kind, line = rng.choice(secrets or candidates)
    return spirit, {**prior, place: key, "tick": clock.tick, "speaker": spirit.ID,
                    "kind": kind, "line": line}
