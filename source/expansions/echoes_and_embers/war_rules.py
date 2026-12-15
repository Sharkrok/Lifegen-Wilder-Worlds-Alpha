from .war_command import state as brook_dw_state
from .war_command_rules import (
    brook_dw_save,
    brook_dw_notice,
    brook_dw_commander,
    brook_dw_deputy,
)
from .war import kill as brook_dw_kill
from .encounters import (
    soul_loss as brook_dw_soul_loss,
    replace_guides as brook_dw_guides,
)
from .war_targets import Target, campaign_group
from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups


def available(cat):
    return not getattr(cat, "faded", False) and (
        not (cat.history.beginning or {}).get("brook_soul_lost")
    )


def brook_dw_aligned(cat):
    trait = str(cat.personality.trait).lower()
    return bool(
        cat.joined_df
        or trait
        in {
            "bloodthirsty",
            "cold",
            "vengeful",
            "cunning",
            "sneaky",
            "ambitious",
            "arrogant",
            "manipulative",
            "bullying",
        }
        or (cat.history.beginning or {})
        .get("brook_leader_child", {})
        .get("dark_hearted")
        or (
            getattr(cat.personality, "lawfulness", 8) <= 4
            and getattr(cat.personality, "aggression", 8) >= 11
        )
    )


def brook_dw_forces(owner, game, group=FOUNDING_GROUP):
    import math

    target = Target(game, group)
    clan = [c for c in owner.all_cats_list if available(c) and target.member(c)]
    officers = [c for c in target.officers(owner) if c is not None]
    attackers = [
        c
        for c in owner.all_cats_list
        if available(c)
        if not c.dead
        and c.joined_df
        and (c.moons >= 6)
        and (target.member(c) or brook_dw_global_officer(c))
        and (c not in officers)
        and (not c.status.is_outsider)
        and (not c.not_working())
    ]
    local = [c for c in attackers if target.member(c)]
    defenders = [
        c
        for c in clan
        if c.moons >= 6 and (not c.joined_df or c in officers) and (not c.not_working())
    ]
    required = max(8, math.ceil(len(clan) * 0.75))
    return (clan, attackers, local, defenders, required)


def brook_dw_global_officer(cat):
    data = cat.history.beginning or {}
    return not data.get("brook_soul_lost") and bool(
        data.get("brook_dark_commander") or data.get("brook_dark_deputy")
    )


def brook_dw_own_dead(cat, game, group=FOUNDING_GROUP):
    return str(cat.status.get_last_living_group()) == group


def brook_dw_injure(cat):
    if "broken bone" not in cat.injuries:
        cat.get_injured(
            "broken bone", event_triggered=True, lethal=False, severity="severe"
        )


def brook_dw_oust(cat, killer, game, rng, rank, record):
    if cat is None or cat.dead:
        return ""
    fate = rng.choices(
        ["killed", "exiled", "blinded", "demoted"], weights=[30, 30, 20, 20], k=1
    )[0]
    if fate == "killed":
        return brook_dw_kill(
            cat, killer, game, record, "The old command was overthrown."
        )
    if fate == "exiled":
        brook_dw_injure(cat)
        cat.rank_change(rank.WARRIOR)
        cat.exile()
        text = f"{cat.name} was severely injured, stripped of office and exiled by {killer.name}."
    elif fate == "blinded":
        cat.get_permanent_condition("blind", event_triggered=True)
        if "BOTHBLIND" not in cat.pelt.scars:
            cat.pelt.scars.append("BOTHBLIND")
        cat.pelt.rebuild_sprite = True
        cat.rank_change(rank.ELDER)
        text = f"{cat.name} was blinded in the fighting and forced to remain in the Clan as an elder under {killer.name}."
        cat.history.add_scar(text, other_cat=killer)
    else:
        cat.rank_change(rank.WARRIOR)
        text = f"{cat.name} was stripped of office and forced to serve as an ordinary warrior under {killer.name}."
    record(
        [cat, killer],
        game.clan.age,
        game.clan.name,
        "dark_forest_overthrow",
        text,
        {"outcome": fate},
    )
    return text


def brook_dw_reputation(owner, game, attackers, record, group=FOUNDING_GROUP):
    target_clan = Target(game, group)
    roster = [c for c in owner.all_cats_list if available(c) and target_clan.member(c)]
    rebels = {c.ID for c in attackers}
    changes = []
    for observer in roster:
        if brook_dw_aligned(observer):
            continue
        targets = []
        for target in roster:
            if target.ID == observer.ID:
                continue
            if target.ID not in observer.relationships:
                observer.create_one_relationship(target)
            relation = observer.relationships[target.ID]
            strong = target.ID in rebels
            delta = {
                "like": -20 if strong else -5,
                "trust": -25 if strong else -8,
                "respect": -15 if strong else -5,
            }
            actual = {}
            for key, value in delta.items():
                old = getattr(relation, key)
                setattr(relation, key, max(-100, old + value))
                actual[key] = getattr(relation, key) - old
            relation.log.append(
                "Distrust after the Dark Forest takeover"
                + (
                    " of an attacking conspirator."
                    if strong
                    else " spread through the Clan."
                )
                + " (high negative effect)"
            )
            targets.append(
                {"id": target.ID, "name": str(target.name), "actual_change": actual}
            )
        if targets:
            changes.append(
                {
                    "observer_id": observer.ID,
                    "observer_name": str(observer.name),
                    "targets": targets,
                }
            )
    for cat in roster:
        outgoing = next(
            (r["targets"] for r in changes if r["observer_id"] == cat.ID), []
        )
        incoming = [
            {
                "observer_id": r["observer_id"],
                "observer_name": r["observer_name"],
                "actual_change": t["actual_change"],
            }
            for r in changes
            for t in r["targets"]
            if t["id"] == cat.ID
        ]
        if not outgoing and (not incoming):
            continue
        text = f"After the Dark Forest takeover, mistrust spread through {cat.name}'s Clan."
        if outgoing:
            text += (
                " They lost trust in "
                + ", ".join((t["name"] for t in outgoing))
                + ", condemning attackers most strongly."
            )
        if incoming:
            text += (
                " "
                + ", ".join((r["observer_name"] for r in incoming))
                + " lost trust in them."
            )
        record(
            [cat],
            game.clan.age,
            game.clan.name,
            "dark_forest_takeover_mistrust",
            text,
            {
                "outgoing": outgoing,
                "incoming": incoming,
                "similar_minded_observer_exemption": brook_dw_aligned(cat),
            },
        )
    return {
        "observer_ids": [r["observer_id"] for r in changes],
        "affected_relationships": sum((len(r["targets"]) for r in changes)),
    }


def brook_dw_trigger_chance(commander):
    trait = str(commander.personality.trait).lower()
    chance = 0.01
    if trait in {"ambitious", "arrogant", "cunning", "bloodthirsty", "vengeful"}:
        chance += 0.015
    chance += min(1, max(0, float(commander.experience)) / 400) * 0.015
    chance += (
        min(5, len((commander.history.murder or {}).get("is_murderer", []))) * 0.004
    )
    if (
        getattr(commander.personality, "lawfulness", 8) <= 4
        and getattr(commander.personality, "aggression", 8) >= 11
    ):
        chance += 0.01
    return min(0.07, chance)


def brook_dw_battle(
    state,
    owner,
    game,
    rng,
    rank,
    record,
    dark_group="dark",
    unknown_group="4",
    star_group="star",
):
    group = campaign_group(state)
    target = Target(game, group)
    record = target.recorder(record)
    clan, attackers, local, defenders, required = brook_dw_forces(owner, game, group)
    commander = owner.fetch_cat(state["commander_id"])
    adults = [c for c in local if c.moons >= 12]
    if len(attackers) < required or len(adults) < 2 or len(defenders) < 2:
        brook_dw_notice(
            "The Dark Forest offensive disperses before battle; its living recruits can no longer sustain the attack.",
            [commander] + local,
            game,
            record,
            "dark_forest_campaign_aborted",
            {"required": required, "living_attackers": len(attackers)},
        )
        state["campaign"] = None
        return
    old_leader, old_deputy = target.officers(owner)
    spirits = [
        c
        for c in owner.all_cats_list
        if available(c)
        if c.dead
        and c.status.group == dark_group
        and (c.moons >= 6)
        and (not (c.history.beginning or {}).get("brook_soul_lost"))
        and (brook_dw_own_dead(c, game, group) or brook_dw_global_officer(c))
    ]
    import math

    star_patrol = []
    star_candidates = [
        c
        for c in owner.all_cats_list
        if available(c)
        if c.dead
        and c.status.group == star_group
        and (c.moons >= 6)
        and (not (c.history.beginning or {}).get("brook_soul_lost"))
        and brook_dw_own_dead(c, game, group)
    ]
    if (
        len(attackers) + len(spirits) >= math.ceil(1.5 * len(clan))
        and star_candidates
        and (rng.random() < 0.35)
    ):
        count = min(
            8,
            len(star_candidates),
            max(2, math.ceil((len(attackers) + len(spirits) - len(clan)) * 0.5)),
        )
        star_patrol = rng.sample(star_candidates, k=count)
        brook_dw_notice(
            "At the last moment, a StarClan patrol arrives to aid its living Clanmates: "
            + ", ".join((str(c.name) for c in star_patrol))
            + ".",
            star_patrol + defenders,
            game,
            record,
            "starclan_battle_intervention",
            {
                "intervention_chance": 0.35,
                "participant_ids": [c.ID for c in star_patrol],
            },
        )
    attack_power = sum((20 + min(100, float(c.experience)) for c in attackers)) + sum(
        ((20 + min(100, float(c.experience))) * 0.25 for c in spirits)
    )
    defense_power = sum((20 + min(100, float(c.experience)) for c in defenders)) + sum(
        (20 + min(100, float(c.experience)) for c in star_patrol)
    )
    chance = max(0.2, min(0.75, attack_power / (attack_power + defense_power)))
    dark_wins = rng.random() < chance
    details = {
        "target_group": group,
        "target_clan": target.name,
        "attacker_ids": [c.ID for c in attackers],
        "defender_ids": [c.ID for c in defenders],
        "local_attacker_ids": [c.ID for c in local],
        "dark_win_chance": chance,
        "outcome": "dark_forest" if dark_wins else "clan",
        "commander_id": commander.ID if commander else None,
        "cooldown_moons": 60,
    }
    narrative = []
    wounded = rng.sample(
        attackers + defenders, k=math.ceil(0.8 * len(attackers + defenders))
    )
    for cat in wounded:
        brook_dw_injure(cat)
        record(
            [cat],
            game.clan.age,
            game.clan.name,
            "dark_forest_battle_injury",
            f"{cat.name} suffered a severe broken bone while fighting in the Dark Forest battle.",
            {
                "injury": "broken bone",
                "severity": "severe",
                "side": "dark_forest" if cat in attackers else "clan",
            },
        )
    spirit_killer = max(defenders, key=lambda c: (float(c.experience), str(c.ID)))
    destroyed = rng.sample(spirits, k=math.ceil(0.85 * len(spirits)))
    for spirit in destroyed:
        narrative.append(
            brook_dw_soul_loss(
                spirit, spirit_killer, owner, game, unknown_group, record
            )
        )
    if state.get("commander_id") in {c.ID for c in destroyed}:
        state["commander_id"] = None
    if state.get("dark_deputy_id") in {c.ID for c in destroyed}:
        state["dark_deputy_id"] = None
    for spirit in spirits:
        if spirit in destroyed:
            continue
        if spirit.history.beginning is None:
            spirit.history.beginning = {}
        spirit.history.beginning["brook_spirit_battle_wounds"] = {
            "moon": game.clan.age,
            "severity": "severe",
        }
        record(
            [spirit],
            game.clan.age,
            game.clan.name,
            "dark_forest_spirit_wounded",
            f"{spirit.name} escaped the battle as a torn and weakened spirit.",
            {"severity": "severe", "soul_lost": False},
        )
    star_lost = rng.sample(
        star_patrol, k=math.ceil((0.65 if dark_wins else 0.4) * len(star_patrol))
    )
    star_killer = max(local, key=lambda c: float(c.experience))
    for spirit in star_lost:
        narrative.append(
            brook_dw_soul_loss(spirit, star_killer, owner, game, unknown_group, record)
        )
    for spirit in star_patrol:
        if spirit in star_lost:
            continue
        if spirit.history.beginning is None:
            spirit.history.beginning = {}
        spirit.history.beginning["brook_spirit_battle_wounds"] = {
            "moon": game.clan.age,
            "severity": "severe",
        }
        record(
            [spirit],
            game.clan.age,
            game.clan.name,
            "starclan_spirit_wounded",
            f"{spirit.name} returned to StarClan wounded after defending their living Clanmates.",
            {"severity": "severe", "soul_lost": False},
        )
    brook_dw_guides(owner, game, dark_group, star_group, record)
    details.update(
        {
            "spirit_participant_ids": [c.ID for c in spirits],
            "soul_lost_ids": [c.ID for c in destroyed],
            "injured_living_ids": [c.ID for c in wounded],
            "starclan_participant_ids": [c.ID for c in star_patrol],
            "starclan_soul_lost_ids": [c.ID for c in star_lost],
        }
    )
    if dark_wins:
        victor = max(adults, key=lambda c: (float(c.experience), str(c.ID)))
        deputy = max(
            (c for c in adults if c.ID != victor.ID),
            key=lambda c: (float(c.experience), str(c.ID)),
        )
        narrative.append(
            f"The Dark Forest invades {target.name}Clan and defeats its defenders. {victor.name}, the most experienced attacking Clanmate, seizes command."
        )
        for officer in (old_leader, old_deputy):
            if officer and officer not in (victor, deputy):
                narrative.append(
                    brook_dw_oust(officer, victor, game, rng, rank, record)
                )
        target.replace_officers(victor, deputy, owner, rank)
        narrative.append(
            f"{victor.name} takes the leadership and chooses fellow Dark Forest attacker {deputy.name} as deputy. The former deputy does not inherit the leadership."
        )
        details.update(
            {
                "new_leader_id": victor.ID,
                "new_deputy_id": deputy.ID,
                "former_leader_id": old_leader.ID if old_leader else None,
                "former_deputy_id": old_deputy.ID if old_deputy else None,
            }
        )
        details["reputation_changes"] = brook_dw_reputation(
            owner, game, attackers, record, group
        )
    else:
        narrative.append(
            f"{target.name}Clan repels the Dark Forest assault and exposes the Clanmates who fought against it."
        )
        killer = max(defenders, key=lambda c: (float(c.experience), str(c.ID)))
        punishments = []
        for rebel in local:
            if rng.random() < 0.25:
                narrative.append(
                    brook_dw_kill(
                        rebel,
                        killer,
                        game,
                        record,
                        "The invading force was defeated.",
                        murder=False,
                    )
                )
                punishments.append({"id": rebel.ID, "outcome": "killed"})
            else:
                brook_dw_injure(rebel)
                if rng.random() < 0.4:
                    rebel.exile()
                    outcome = "severely_injured_exiled"
                    line = f"{rebel.name} is severely injured and exiled for fighting against the Clan."
                else:
                    if not rebel.status.is_shunned():
                        rebel.status.shun_from_group(
                            group_ID=str(rebel.status.group_ID)
                        )
                    outcome = "severely_injured_shunned"
                    line = f"{rebel.name} is severely injured and shunned by the Clan they betrayed."
                narrative.append(line)
                punishments.append({"id": rebel.ID, "outcome": outcome})
                record(
                    [rebel, killer],
                    game.clan.age,
                    game.clan.name,
                    "dark_forest_defeated_attacker",
                    line,
                    {"outcome": outcome},
                )
        details["punishments"] = punishments
    state["last_battle"] = game.clan.age
    state["battles"].append({"moon": game.clan.age, **details})
    state["campaign"] = None
    if wounded:
        narrative.append(
            "Most living fighters were injured: "
            + ", ".join((str(c.name) for c in wounded))
            + "."
        )
    brook_dw_notice(
        " ".join(narrative),
        clan + attackers + spirits + star_patrol + [commander],
        game,
        record,
        "dark_forest_battle",
        details,
    )


def brook_dark_war_month(
    owner, game, rng, rank, dark_group, record, unknown_group="4", star_group="star"
):
    state = brook_dw_state(owner, game)
    moon = int(game.clan.age)
    if state.get("processed_moon") == moon:
        return
    state["processed_moon"] = moon
    commander = brook_dw_commander(state, owner, game, dark_group, record)
    if commander:
        brook_dw_deputy(state, commander, owner, game, dark_group, record)
    campaign = state.get("campaign")
    if campaign:
        group = campaign_group(state)
        if group not in groups(game.clan):
            brook_dw_notice(
                "The Dark Forest offensive disperses; its intended Clan is no longer present.",
                [commander],
                game,
                record,
                "dark_forest_campaign_aborted",
                {"target_group": group},
            )
            state["campaign"] = None
        elif moon >= campaign["battle_moon"]:
            brook_dw_battle(
                state,
                owner,
                game,
                rng,
                rank,
                record,
                dark_group,
                unknown_group,
                star_group,
            )
        else:
            target = Target(game, group)
            clan, attackers, local, defenders, required = brook_dw_forces(
                owner, game, group
            )
            brook_dw_notice(
                f"Scouts warn {target.name}Clan that the Dark Forest host is approaching. The defenders prepare for the coming battle.",
                clan + [commander],
                game,
                target.recorder(record),
                "dark_forest_war_warning",
                {
                    "battle_moon": campaign["battle_moon"],
                    "commander_id": commander.ID if commander else None,
                },
            )
    elif commander:
        recent = [
            v
            for v in (state.get("last_start"), state.get("last_battle"))
            if v is not None
        ]
        cooldown = not recent or moon - max(recent) >= 60
        chance = brook_dw_trigger_chance(commander)
        eligible = []
        if cooldown:
            for group in sorted(groups(game.clan)):
                target = Target(game, group)
                clan, attackers, local, defenders, required = brook_dw_forces(
                    owner, game, group
                )
                if (
                    not target.at_war()
                    and len(attackers) >= required
                    and len([c for c in local if c.moons >= 12]) >= 2
                    and len(defenders) >= 2
                ):
                    eligible.append(
                        (target, clan, attackers, local, defenders, required)
                    )
        if eligible and rng.random() < chance:
            target, clan, attackers, local, defenders, required = (
                eligible[0] if len(eligible) == 1 else rng.choice(eligible)
            )
            state["last_start"] = moon
            state["campaign"] = {
                "start_moon": moon,
                "battle_moon": moon + 2,
                "target_group": target.group,
            }
            brook_dw_notice(
                f"{commander.name} rallies the living followers of the Dark Forest. Their numbers rival {target.name}Clan; whispers warn of an assault in the coming moons.",
                clan + attackers + [commander],
                game,
                target.recorder(record),
                "dark_forest_mobilization",
                {
                    "living_attackers": len(attackers),
                    "clan_population": len(clan),
                    "required_attackers": required,
                    "battle_moon": moon + 2,
                    "cooldown_moons": 60,
                    "monthly_trigger_chance": chance,
                    "commander_experience": commander.experience,
                    "commander_trait": str(commander.personality.trait),
                },
            )
    brook_dw_save(state, owner, game)
