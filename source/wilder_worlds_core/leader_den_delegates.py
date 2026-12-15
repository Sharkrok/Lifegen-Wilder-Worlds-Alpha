from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
import random

from .affectionate_gifts import public_parents
from .death_episodes import (
    died_in_conflict,
    saved as death_episode,
    token as death_token,
)
from .hearing_jurisdiction import member, official, shunned
from .services import optional_callback, rank


FOREIGN_GRADUATION = "ww_foreign_warrior_graduation"
ANNOUNCED_DEATH_ROLES = frozenset(("recent dead Clanmate", "recent dead warrior"))
CLAN_DEATH_ROLES = ANNOUNCED_DEATH_ROLES | {"spirit", "fallen warrior"}
DEATH_ROLES = CLAN_DEATH_ROLES | {"dead parent", "dead mentor"}


@dataclass(frozen=True)
class Delegate:
    role: str
    slot: str
    reaction: str | None = None
    minimum: int = 1
    maximum: int = 1


@dataclass(frozen=True)
class Scene:
    text: str
    delegates: tuple[Delegate, ...]


_SCENES = {
    ("offend", "0011cd737f509c29eeb3"): Scene(
        "The Gathering hears of a prophecy from multi_cat. Before the account is finished, "
        "m_c interrupts to offer {PRONOUN/m_c/poss} own reading.",
        (Delegate("medicine cat", "multi_cats", "interruption", maximum=2),),
    ),
    ("offend", "7ff5f9c8f9276c268a60"): Scene(
        "At the Gathering, r_c reports that an injured Clanmate's broken bone has healed. "
        "m_c scoffs and tells multi_cat that the bone should have been broken again and set better.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "multi_cats", "medical_contempt", maximum=2),
        ),
    ),
    ("offend", "4807cb1e5ab89a474d5b"): Scene(
        "At the Gathering, the spirit of s_c asks m_c to carry a message to r_c. "
        "m_c dismisses the request, and s_c vanishes with a frustrated hiss.",
        (
            Delegate("leader", "random_cat"),
            Delegate("spirit", "stat_cat", "spectral_dismissal"),
        ),
    ),
    ("praise", "a112976fdc99a5e405a0"): Scene(
        "At the Gathering, r_c praises s_c for staying at a badly injured Clanmate's side. "
        "m_c catches s_c's eye and gives an approving nod.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "stat_cat", "recognition"),
        ),
    ),
    ("praise", "0b9b31be5b8c866c2a5c"): Scene(
        "r_c leads o_c_n's delegation to the Gathering while s_c recovers in camp. "
        "m_c wishes s_c a swift recovery, and r_c smiles.",
        (
            Delegate("deputy", "random_cat", "courtesy"),
            Delegate("resting leader", "stat_cat"),
        ),
    ),
    ("praise", "a60dc412fd54c1dd00e1"): Scene(
        "At the Gathering, m_c congratulates multi_cat on completing warrior training in o_c_n.",
        (Delegate("new warrior", "multi_cats", "praise", maximum=3),),
    ),
    ("praise", "fe10f195eb9fbd625ba0"): Scene(
        "m_c spends much of the Gathering chatting with s_c. Later, r_c announces that s_c has died. "
        "m_c looks over in surprise and catches a wink just before s_c vanishes in a glimmer of starlight.",
        (
            Delegate("leader", "random_cat"),
            Delegate("recent dead warrior", "stat_cat", "spectral_friendship"),
        ),
    ),
    ("praise", "ca0a25c5a807635fb206"): Scene(
        "r_c tells the Gathering about an omen received by multi_cat. "
        "m_c offers a literal reading, and the explanation gives o_c_n's delegation something new to consider.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "multi_cats", "new_perspective", maximum=2),
        ),
    ),
    ("praise", "7243204fbe331fe2d284"): Scene(
        "r_c brings a prophecy from multi_cat before the Gathering. "
        "m_c reads it literally, offering an interpretation that had escaped notice.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "multi_cats", "new_perspective", maximum=2),
        ),
    ),
    ("praise", "d17867263baf4c533981"): Scene(
        "r_c tells the Gathering about an omen received by multi_cat. "
        "m_c offers a literal reading. An exasperated answer makes it clear this has already been considered.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "multi_cats", "interruption", maximum=2),
        ),
    ),
    ("praise", "01daa8aa7a990ef3f30c"): Scene(
        "r_c brings a prophecy from multi_cat before the Gathering. "
        "m_c suggests reading it literally, only to learn that o_c_n's delegation has already tried that.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "multi_cats", "interruption", maximum=2),
        ),
    ),
    ("praise", "b2b9c72614ba65bf2944"): Scene(
        "At the Gathering, m_c discusses the threat in o_c_n's prophecy with multi_cat. "
        "After offering {PRONOUN/m_c/poss} interpretation, m_c urges r_c to act at once.",
        (
            Delegate("leader", "random_cat", "advice"),
            Delegate("medicine cat", "multi_cats", "new_perspective", maximum=2),
        ),
    ),
    ("provoke", "1bb034141568e355a936"): Scene(
        "r_c describes how a badly injured warrior was treated. "
        "m_c interrupts to tell multi_cat how {PRONOUN/m_c/subject} would have done it better.",
        (
            Delegate("leader", "random_cat"),
            Delegate("medicine cat", "multi_cats", "medical_contempt", maximum=2),
        ),
    ),
    ("provoke", "039f416499c1ea95afae"): Scene(
        "r_c announces that multi_cat completed warrior training in o_c_n. "
        "The Gathering cheers. m_c pointedly keeps quiet.",
        (
            Delegate("leader", "random_cat"),
            Delegate("new warrior", "multi_cats", maximum=3),
        ),
    ),
    ("provoke", "238f1b1eb38886f5fd4b"): Scene(
        "At the Gathering, m_c wrinkles {PRONOUN/m_c/poss} nose and asks why r_c stinks of lavender. "
        "r_c looks hurt. The scent reminds them of their late parent, s_c.",
        (
            Delegate("leader", "random_cat", "awkward_hurt"),
            Delegate("dead parent", "stat_cat"),
        ),
    ),
    ("provoke", "602ba22e84aa61ba6d2a"): Scene(
        "m_c catches the tense looks between r_c and s_c. In front of the Gathering, "
        "m_c asks if there is trouble in o_c_n's leadership.",
        (
            Delegate("leader", "random_cat", "public_shame"),
            Delegate("deputy", "stat_cat", "public_shame"),
        ),
    ),
    ("provoke", "229f02e163c037cf3202"): Scene(
        "r_c explains how they read a prophecy brought by multi_cat. m_c offers a different reading "
        "and demands a verdict from the healers, leaving o_c_n's delegation visibly uncomfortable.",
        (
            Delegate("leader", "random_cat", "public_shame"),
            Delegate("medicine cat", "multi_cats", "interruption", maximum=2),
        ),
    ),
    ("provoke", "4ce928963eb783a69808"): Scene(
        "Before the Gathering announcements, m_c tells multi_cat stories about c_n's exploits. "
        "The stories go over so well that r_c seems peeved.",
        (
            Delegate("leader", "random_cat", "irritation"),
            Delegate("apprentice", "multi_cats", "storytelling", maximum=3),
        ),
    ),
    ("antagonize", "a5aecabd6db92fe682df"): Scene(
        "At the Gathering, m_c calls out multi_cat by name and insults them, "
        "ignoring r_c throughout.",
        (
            Delegate("leader", "random_cat", "snub"),
            Delegate("warrior", "multi_cats", "insult", minimum=2, maximum=2),
        ),
    ),
    ("befriend", "e50d22a0e37adc1837aa"): Scene(
        "r_c announces that multi_cat completed warrior training in o_c_n. m_c leads c_n in cheering.",
        (
            Delegate("leader", "random_cat", "praise"),
            Delegate("new warrior", "multi_cats", "praise", maximum=3),
        ),
    ),
    ("befriend", "f02e9852caaa13ec618a"): Scene(
        "At the Gathering, m_c tells r_c that {PRONOUN/m_c/subject} can see s_c, r_c's late parent, "
        "beside them in spirit. r_c bows their head, too overcome to speak.",
        (
            Delegate("leader", "random_cat", "consolation"),
            Delegate("dead parent", "stat_cat"),
        ),
    ),
    ("antagonize", "0b91738b896bf2a58f47"): Scene(
        "At the Gathering, r_c faces off with m_c. m_c says nothing at all. "
        "Still, r_c shrinks away, certain for a heartbeat that the face of s_c, "
        "their late mentor, is hovering over m_c's shoulder.",
        (
            Delegate("leader", "random_cat", "menace"),
            Delegate("dead mentor", "stat_cat"),
        ),
    ),
    ("antagonize", "1e88722e99802138b453"): Scene(
        "When r_c announces the death of s_c at the Gathering, m_c threatens to send r_c "
        "to join their fallen Clanmate. r_c is rattled and enraged.",
        (
            Delegate("leader", "random_cat", "cruel_threat"),
            Delegate("recent dead Clanmate", "stat_cat"),
        ),
    ),
    ("antagonize", "d217c6ddc9b72938e365"): Scene(
        "At the Gathering, m_c and s_c trade complaints about o_c_n, right in front of r_c.",
        (
            Delegate("leader", "random_cat", "public_shame"),
            Delegate("other leader", "stat_cat", "shared_grievance"),
        ),
    ),
    ("appease", "f22c04ba3bc6ecf4ca19"): Scene(
        "At the Gathering, m_c dips {PRONOUN/m_c/poss} head to r_c, o_c_n's deputy, "
        "and to their medicine cat s_c. A little courtesy eases the tension.",
        (
            Delegate("deputy", "random_cat", "recognition"),
            Delegate("medicine cat", "stat_cat", "recognition"),
        ),
    ),
    ("appease", "81a3de4a31bc55d037e2"): Scene(
        "At the Gathering, m_c suggests herbs that might help o_c_n's wounded warriors. "
        "r_c scoffs, but the advice catches the attention of multi_cat.",
        (
            Delegate("leader", "random_cat", "irritation"),
            Delegate("medicine cat", "multi_cats", "new_perspective", maximum=2),
        ),
    ),
    ("appease", "e0dd50d461481e6fe837"): Scene(
        "r_c makes the usual accusations and threats. m_c turns to multi_cat and sharply asks "
        "if they want their kits to grow up in wartime. The question puts them on the spot, "
        "and r_c backs down, shamefaced.",
        (
            Delegate("leader", "random_cat", "chastened"),
            Delegate("parents", "multi_cats", "put_on_spot"),
        ),
    ),
    ("appease", "f35d021b53245ec91635"): Scene(
        "At the Gathering, m_c tells r_c that s_c, a warrior lost in the recent conflict, "
        "came to speak of peace. r_c admits that s_c appeared in their dreams, too.",
        (
            Delegate("leader", "random_cat", "shared_vision"),
            Delegate("fallen warrior", "stat_cat"),
        ),
    ),
    ("appease", "85d8a6ef8ea5b7ba9cfc"): Scene(
        "At the Gathering, m_c tells r_c that s_c, a warrior lost in the recent conflict, "
        "came to speak of peace. r_c is furious that m_c would presume to speak for s_c.",
        (
            Delegate("leader", "random_cat", "cruelty"),
            Delegate("fallen warrior", "stat_cat"),
        ),
    ),
}


def template_digest(event):
    return sha256(event["event_text"].encode("utf-8")).hexdigest()[:20]


def scene_for(event, digest):
    return _SCENES.get((event["interaction_type"], digest))


def present(cat, group, attendance):

    if not member(cat, group) or getattr(cat, "example", False):
        return False
    if attendance is not None:
        return str(cat.ID) in attendance.get(group, ())
    return (
        not cat.not_working()
        and not shunned(cat, group)
        and not cat.status.is_lost(group)
    )


def record_foreign_graduation(cat, moon):

    if cat.history.beginning is None:
        cat.history.beginning = {}
    cat.history.beginning[FOREIGN_GRADUATION] = {
        "group": str(cat.status.group_ID),
        "moon": moon,
    }


def _new_warrior(cat, group, moon):
    foreign = (cat.history.beginning or {}).get(FOREIGN_GRADUATION)
    if (
        isinstance(foreign, dict)
        and foreign.get("group") == group
        and type(foreign.get("moon")) is int
        and foreign["moon"] == moon
    ):
        return True
    ceremony = cat.history.app_ceremony
    history = cat.status.group_history
    return (
        isinstance(ceremony, dict)
        and type(ceremony.get("moon")) is int
        and ceremony["moon"] == moon
        and len(history) >= 2
        and str(history[-2]["group"]) == group
        and str(history[-2]["rank"]) == "apprentice"
    )


def _parent_pairs(kits, attendees):
    pairs = set()
    for kit in kits:
        parents = public_parents(kit) & attendees.keys()
        for first, second in combinations(sorted(parents), 2):
            if second in attendees[first].mate and first in attendees[second].mate:
                pairs.add((first, second))
    return [(attendees[first], attendees[second]) for first, second in sorted(pairs)]


def _death_moon(cat):
    record = death_episode(cat)
    if record is not None and "tick" in record:
        return record["tick"] // 4
    deaths = cat.history.died_by or ()
    return deaths[-1].get("moon") if deaths else None


def _known_spirits(
    owner, game, actor, roles, required, leader, target_group, meeting_moon
):
    death_provider = optional_callback(game, "gathering.diplomacy_deaths")
    knows_death = optional_callback(game, "gathering.diplomacy_knows_death")
    announcements = death_provider() if death_provider is not None else None
    parent_ids = (
        public_parents(leader)
        if leader is not None and "dead parent" in required
        else ()
    )
    mentor_ids = (
        leader.former_mentor if leader is not None and "dead mentor" in required else ()
    )
    clan_roles = required & CLAN_DEATH_ROLES
    for cat in owner.all_cats.values():
        if (
            not cat.dead
            or cat.faded
            or cat.example
            or not cat.status.group.is_afterlife()
        ):
            continue
        identifier = str(cat.ID)
        last_group = str(cat.status.get_last_living_group())
        target_member = last_group == target_group
        if not (
            target_member
            and clan_roles
            or identifier in parent_ids
            or identifier in mentor_ids
        ):
            continue
        moon = _death_moon(cat)
        if type(moon) is not int or not 0 <= moon <= meeting_moon:
            continue
        candidates = set()
        if identifier in parent_ids:
            candidates.add("dead parent")
        if identifier in mentor_ids:
            candidates.add("dead mentor")
        if target_member:
            candidates.add("spirit")
            warrior = str(cat.status.find_prior_clan_rank(target_group)) == "warrior"
            if moon == meeting_moon:
                candidates.add("recent dead Clanmate")
                if warrior:
                    candidates.add("recent dead warrior")
            if (
                "fallen warrior" in clan_roles
                and warrior
                and moon >= meeting_moon - 1
                and died_in_conflict(cat)
            ):
                candidates.add("fallen warrior")
        candidates.intersection_update(required)
        if not candidates:
            continue
        if (
            announcements is not None
            and (last_group, identifier, death_token(cat)) not in announcements
        ):
            candidates.difference_update(ANNOUNCED_DEATH_ROLES)
            if not candidates or knows_death is None or not knows_death(actor, cat):
                continue
        for role in candidates:
            roles[role].append(cat)


def pools(
    owner, game, actor, groups, source_group, target_group, leader, attendance, required
):
    world = game.clan
    meeting_moon = world.age - 1
    deputy = official(owner, world, target_group, "deputy")
    working_leader = present(leader, target_group, attendance)
    roles = {
        "leader": [leader] if working_leader else [],
        "deputy": [deputy] if present(deputy, target_group, attendance) else [],
        "resting leader": [leader]
        if leader is not None
        and not working_leader
        and (leader.illnesses or leader.injuries)
        and getattr(leader, "in_camp", True)
        else [],
        "other leader": [],
        "medicine cat": [],
        "apprentice": [],
        "warrior": [],
        "new warrior": [],
        "parents": [],
    }
    roles.update({role: [] for role in DEATH_ROLES})
    if required & DEATH_ROLES:
        _known_spirits(
            owner, game, actor, roles, required, leader, target_group, meeting_moon
        )
    for group in groups:
        if group not in (source_group, target_group):
            cat = official(owner, world, group, "leader")
            if present(cat, group, attendance):
                roles["other leader"].append(cat)
    attendees, young_kits = {}, []
    for cat in owner.all_cats.values():
        if cat.dead:
            continue
        role = rank(cat)
        if "parents" in required and role in ("newborn", "kitten"):
            if member(cat, target_group) and 0 <= cat.moons < 2 and cat.in_camp:
                young_kits.append(cat)
        if not present(cat, target_group, attendance):
            continue
        if role in ("medicine cat", "apprentice", "warrior"):
            roles[role].append(cat)
        if (
            "new warrior" in required
            and role == "warrior"
            and _new_warrior(cat, target_group, meeting_moon)
        ):
            roles["new warrior"].append(cat)
        if "parents" in required and cat is not leader:
            attendees[str(cat.ID)] = cat
    if young_kits:
        roles["parents"] = _parent_pairs(young_kits, attendees)
    return roles


def available(scene, roles):
    return all(
        len(roles[delegate.role]) >= delegate.minimum for delegate in scene.delegates
    )


def cast(scene, roles):
    options = {}
    participants = []
    for delegate in scene.delegates:
        pool = roles[delegate.role]
        if delegate.role == "parents":
            cats = list(random.choice(pool))
        else:
            count = min(len(pool), delegate.maximum)
            cats = pool if count == len(pool) else random.sample(pool, count)
        options[delegate.slot] = cats if delegate.slot == "multi_cats" else cats[0]
        if delegate.role != "resting leader":
            participants.extend((cat, delegate.reaction) for cat in cats)
    return options, participants
