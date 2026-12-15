from copy import deepcopy
from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups
from wilder_worlds_core.hearing_jurisdiction import (
    current_group,
    member,
    official,
    shunned,
)
from wilder_worlds_core.services import rank as pp_rank, skill_paths as pp_skill
from .catalog import templates

SILVERPELT = "beneath-silverpelt"
EMBERS = "echoes-and-embers"
INTERWOVEN = "interwoven-fates"


def qualified(cat):
    return bool(
        pp_skill(cat)
        & {"HEALER", "STAR", "OMEN", "DREAM", "CLAIRVOYANT", "PROPHET", "GHOST"}
    ) or str(cat.personality.trait).lower() in {
        "faithful",
        "wise",
        "empathetic",
        "compassionate",
        "gentle",
        "patient",
    }


def available(cat, group=FOUNDING_GROUP):
    return (
        member(cat, group)
        and cat.moons >= 6
        and not cat.joined_df
        and not shunned(cat, group)
        and not (cat.history.beginning or {}).get("brook_soul_lost")
    )


def receiver_valid(cat, group=FOUNDING_GROUP):
    return bool(
        cat
        and not cat.dead
        and not getattr(cat, "faded", False)
        and not cat.joined_df
        and not shunned(cat, cat.status.group_ID)
        and not (cat.history.beginning or {}).get("brook_soul_lost")
        and (
            member(cat, group)
            or (cat.status.alive_in_player_clan or cat.status.is_other_clancat)
            and pp_rank(cat) in ("medicine cat", "medicine cat apprentice")
        )
    )


def _threats(owner, game, group, clan):
    threats = []
    leader = official(owner, game.clan, group, "leader")
    for c in owner.all_cats_list:
        for key, v in (
            (c.history.beginning or {})
            .get("brook_vengeance", {})
            .get("campaigns", {})
            .items()
        ):
            if not c.dead and v.get("stage") in (
                "recruiting",
                "assault_ready",
                "seeking_asylum",
                "infiltrating",
                "awaiting_foreign_succession",
                "foreign_leader",
                "occupation",
                "assaulting",
            ):
                victim = owner.fetch_cat(
                    (v.get("pending_foreign_plot") or {}).get("victim")
                )
                if (
                    not victim
                    and v.get("stage") == "infiltrating"
                    and pp_rank(c) == "deputy"
                ):
                    victim = next(
                        (
                            other
                            for other in owner.all_cats_list
                            if not other.dead
                            and other.status.group_ID == c.status.group_ID
                            and pp_rank(other) == "leader"
                        ),
                        None,
                    )
                if (
                    not victim
                    and leader is not None
                    and str(leader.ID) in set(map(str, v.get("grudge_ids", [])))
                ):
                    victim = leader
                threats.append(
                    {
                        "kind": "vengeance",
                        "villain": str(c.ID),
                        "campaign": key,
                        "victim": str(victim.ID) if victim else None,
                        "leader_plot": bool(victim and pp_rank(victim) == "leader"),
                    }
                )
    wars = [
        (c.history.beginning or {}).get("brook_dark_war", {})
        for c in owner.all_cats_list
    ]
    wars = [w for w in wars if w.get("clan") == str(clan.name)]
    war = max(wars, key=lambda w: w.get("revision", 0), default={})
    if war.get("commander_id") and (
        war.get("campaign")
        or sum(1 for c in owner.all_cats_list if not c.dead and c.joined_df) >= 3
    ):
        threats.append(
            {
                "kind": "dark_war",
                "commander": str(war["commander_id"]),
                "last_battle": war.get("last_battle"),
            }
        )
    return threats


def contexts(owner, game, *, selected):
    if SILVERPELT not in selected:
        return []
    group = current_group(game.clan.your_cat, game.clan)
    if group is None:
        return []
    clans = groups(game.clan)
    clan = clans[group]
    home = [cat for cat in owner.all_cats_list if member(cat, group)]
    home_ids = {str(c.ID) for c in home}
    contexts = []
    seen = set()

    def add(family, key, ids, text, threat=None, target=None, source=None):
        ids = list(dict.fromkeys(str(i) for i in ids if i is not None))
        if not home_ids.intersection(ids) or (family, key) in seen:
            return
        seen.add((family, key))
        contexts.append(
            dict(
                family=family,
                key=key,
                ids=ids,
                evidence=text,
                threat=threat,
                target=target,
                source=source,
            )
        )

    for threat in _threats(owner, game, group, clan) if EMBERS in selected else []:
        if threat["kind"] == "vengeance":
            villain = owner.fetch_cat(threat["villain"])
            campaign = (
                (villain.history.beginning or {})
                .get("brook_vengeance", {})
                .get("campaigns", {})
                .get(threat["campaign"], {})
            )
            ids = list(map(str, campaign.get("grudge_ids", []))) + [
                threat.get("victim"),
                threat["villain"],
            ]
            add(
                "vengeance",
                "campaign|" + threat["villain"] + "|" + str(threat["campaign"]),
                ids,
                str(villain.name)
                + "'s recorded vengeance campaign threatens cats connected to this Clan.",
                threat,
            )
        else:
            ids = [threat["commander"]] + [str(c.ID) for c in home if c.joined_df]
            add(
                "dark_war",
                "war|" + threat["commander"],
                ids,
                "The Clan has a recorded Dark Forest commander and an emerging campaign.",
                threat,
            )
    for cat in home:
        if cat.illnesses:
            add(
                "healing",
                "illness|" + str(cat.ID) + "|" + "|".join(sorted(cat.illnesses)),
                [cat.ID],
                str(cat.name) + " is suffering from " + ", ".join(cat.illnesses) + ".",
                target=str(cat.ID),
            )
        for key, pair in (
            (cat.history.beginning or {}).get("brook_cross_pairs", {})
            if INTERWOVEN in selected
            else {}
        ).items():
            members = [owner.fetch_cat(i) for i in pair.get("cats", [])]
            if (
                len(members) != 2
                or any(not c or c.dead for c in members)
                or members[0].status.group_ID == members[1].status.group_ID
            ):
                continue
            relation = members[0].relationships.get(members[1].ID)
            if (
                not relation
                or min(
                    float(
                        getattr(
                            relation, "romance", getattr(relation, "romantic_love", 0)
                        )
                    ),
                    float(getattr(relation, "trust", 0)),
                )
                < 70
            ):
                continue
            if pair.get("stage") not in ("secret_mates", "mates") and not pair.get(
                "revealed"
            ):
                continue
            pair_groups = [current_group(cat, game.clan) for cat in members]
            if group not in pair_groups or None in pair_groups:
                continue
            neighbor = next(other for other in pair_groups if other != group)
            target = clans[neighbor]
            add(
                "diplomacy",
                "mates|" + str(key),
                [c.ID for c in members],
                " and ".join(str(c.name) for c in members)
                + " share a strong cross-Clan mate bond"
                + (
                    " that has been revealed."
                    if pair.get("revealed")
                    else " that remains secret."
                ),
                source=dict(
                    kind="cross_clan_bond",
                    pair_key=str(key),
                    groups=pair_groups,
                    neighbor=neighbor,
                    neighbor_name=str(target.name),
                ),
            )
        for event in (cat.history.beginning or {}).get("brook_life_events", []):
            text = str(event.get("text", ""))
            kind = str(event.get("kind", "")).lower()
            words = (kind + " " + text).lower()
            if str(event.get("clan")) != str(clan.name):
                continue
            if type(event.get("moon")) is not int or not 0 <= event["moon"] <= int(
                game.clan.age
            ):
                continue
            families = []
            if any(
                w in words
                for w in ("flood", "wildfire", "forest fire", "destroyed camp")
            ):
                families += ["exploration"]
            if any(w in words for w in ("drought", "poisoned water", "dried stream")):
                families += ["water"]
            if any(
                w in words
                for w in (
                    "starclan fell silent",
                    "lost contact with starclan",
                    "sacred place destroyed",
                )
            ):
                families += ["contact"]
            if any(
                w in words
                for w in (
                    "mountain alliance",
                    "tribe asked for help",
                    "mountain rescue",
                )
            ):
                families += ["mountain_aid"]
            for family in families:
                add(
                    family,
                    "history|"
                    + str(event.get("key", str(event.get("moon")) + "|" + text)),
                    [cat.ID, *event.get("involved", [])],
                    text,
                    source=dict(event),
                )
    for cat in owner.all_cats_list:
        if (
            not cat.dead
            and cat.status.is_outsider
            and cat.status.get_last_living_group() == group
            and not cat.status.is_exiled(group)
        ):
            kin = [
                c
                for c in home
                if str(cat.ID) in set(map(str, getattr(c, "mate", []) or []))
                or str(cat.ID)
                in (str(getattr(c, "parent1", None)), str(getattr(c, "parent2", None)))
            ]
            if kin:
                add(
                    "reunion",
                    "missing|" + str(cat.ID),
                    [cat.ID, *[c.ID for c in kin]],
                    str(cat.name)
                    + " is missing beyond the Clan, leaving close family behind.",
                    target=str(cat.ID),
                )
    if EMBERS in selected:
        pending = (game.clan.your_cat.history.beginning or {}).get(
            "brook_df_encounter", {}
        ).get("pending") or {}
        spirit = owner.fetch_cat(pending.get("star"))
        if spirit and not (spirit.history.beginning or {}).get("brook_soul_lost"):
            add(
                "spirit_rescue",
                "spirit|" + str(spirit.ID),
                [game.clan.your_cat.ID, spirit.ID],
                str(game.clan.your_cat.name)
                + " encountered "
                + str(spirit.name)
                + " trapped in the Dark Forest.",
                target=str(spirit.ID),
            )
    return deepcopy(contexts)


def candidates(owner, game, state, *, selected):

    admitted = contexts(owner, game, selected=selected)
    used = set(state.get("used_prophecies", []))
    used.update(a["quest"]["id"] for a in state.get("completed", []))
    allow_repeat = len(state.get("completed", [])) >= 300
    return [
        (q, c)
        for q in templates()
        for c in admitted
        if q["family"] == c["family"]
        and (q["id"] not in used or allow_repeat)
        and (q["id"] != "vengeance_2" or (c.get("threat") or {}).get("leader_plot"))
    ]
