from wilder_worlds_core.litter_news import joined_names
from .war_command import state as brook_dw_state
from .war_command_rules import (
    brook_dw_save,
    brook_dw_notice,
    brook_dw_commander,
    record_of_crimes,
    brook_dw_command_score,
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


def host(owner, game, dark_group):
    """Compare the whole host with the combined population before committing a force."""
    import math
    from wilder_worlds_core.hearing_jurisdiction import current_group

    living = recruits = 0
    spirits = []
    for cat in owner.all_cats_list:
        if getattr(cat, "example", False) or not available(cat):
            continue
        if cat.dead:
            if cat.status.group == dark_group and cat.moons >= 6:
                spirits.append(cat)
        elif current_group(cat, game.clan):
            living += 1
            if cat.joined_df and cat.moons >= 6 and not cat.not_working():
                recruits += 1
    return living, recruits, spirits, max(8, math.ceil(living * 0.75))


def brook_dw_forces(owner, game, group=FOUNDING_GROUP):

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
    required = 2  # A local force must be able to fill both offices.
    return (clan, attackers, local, defenders, required)


def successors(target, owner):
    from wilder_worlds_core.services import rank

    officers = target.officers(owner)
    pool = [cat for cat in owner.all_cats_list
            if available(cat) and target.member(cat) and cat not in officers
            and cat.moons >= 12 and not getattr(cat, "example", False)
            and not cat.status.is_exiled(target.group) and not cat.status.is_lost(target.group)
            and rank(cat) in ("warrior", "mediator", "medicine cat", "queen", "elder")]
    return sorted(pool, key=lambda c: (bool(c.joined_df), record_of_crimes(c)[0],
                                      brook_dw_command_score(c), str(c.ID)), reverse=True)


def choose_successors(pool, plan, commander):
    picks = {}
    if commander and plan.get("ordered_by") == commander.ID:
        picks = {c.ID: c for c in pool}
    leader = picks.get(plan.get("leader")) or pool[0]
    deputy = picks.get(plan.get("deputy"))
    if deputy is None or deputy is leader:
        deputy = next(c for c in pool if c is not leader)
    return leader, deputy


def can_march(target, local, defenders, pool):
    return (not target.at_war() and len(pool) >= 2 and bool(defenders)
            and sum(c.moons >= 12 for c in local) >= 2)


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
        text = f"{cat.name} was blinded in the fighting and forced to remain in the Clan as an elder."
        cat.history.add_scar(text, other_cat=killer)
    else:
        cat.rank_change(rank.WARRIOR)
        text = f"{cat.name} was stripped of office and forced to serve as an ordinary warrior."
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
        min(5, record_of_crimes(commander)[0]) * 0.004
    )
    if (
        getattr(commander.personality, "lawfulness", 8) <= 4
        and getattr(commander.personality, "aggression", 8) >= 11
    ):
        chance += 0.01
    return min(0.07, chance)


def battle_sample(fighters, rate, rng):
    """Roll for the fractional casualty instead of always rounding a small force up."""
    expected = len(fighters) * rate
    count = int(expected)
    fraction = expected - count
    if fraction and rng.random() < fraction:
        count += 1
    return rng.sample(fighters, k=count)


def battle_wounds(wounded, rng):
    """Keep serious injuries possible even in a small skirmish."""
    for cat in wounded:
        roll = rng.random()
        if roll < 0.25:
            yield cat, "broken bone", "severe", "broke a bone"
        elif roll < 0.60:
            yield cat, "sprain", "major", "suffered a sprain"
        else:
            yield cat, "bruises", "minor", "escaped with bruises"


def battle_names(cats):
    return joined_names([str(cat.name) for cat in cats])


def spirit_report(killer, lost):
    names = battle_names(lost)
    fate = "Their spirit fades" if len(lost) == 1 else "Their spirits fade"
    return f"{killer.name} strikes down {names} in the fighting. {fate} forever."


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
    pool = successors(target, owner)
    population, recruits, army, threshold = host(owner, game, dark_group)
    if (not commander or not can_march(target, local, defenders, pool)
            or len(army) + recruits < threshold):
        brook_dw_notice(
            "The Dark Forest offensive falls apart before its forces can strike.",
            [commander] + local,
            game,
            record,
            "dark_forest_campaign_aborted",
            {"required": threshold, "living_attackers": recruits, "spirits": len(army)},
        )
        state["campaign"] = None
        return
    old_leader, old_deputy = target.officers(owner)
    # Commit a detachment. Other spirits remain available for later campaigns.
    spirits = [c for c in army if brook_dw_own_dead(c, game, group) or brook_dw_global_officer(c)]
    reserves = [c for c in army if c not in spirits]
    if reserves:
        spirits.extend(rng.sample(reserves, k=min(len(reserves), len(clan))))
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
        (recruits + len(army) >= math.ceil(1.5 * population)
         or len(attackers) + len(spirits) >= math.ceil(1.5 * len(clan)))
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
    wounded = battle_sample(attackers + defenders, 0.8, rng)
    injuries = {}
    for cat, injury, severity, description in battle_wounds(wounded, rng):
        if injury not in cat.injuries:
            cat.get_injured(injury, event_triggered=True, lethal=False, severity=severity)
        injuries.setdefault(description, []).append(cat)
        record(
            [cat],
            game.clan.age,
            game.clan.name,
            "dark_forest_battle_injury",
            f"{cat.name} {description} in the Dark Forest battle.",
            {
                "injury": injury,
                "severity": severity,
                "side": "dark_forest" if cat in attackers else "clan",
            },
        )
    spirit_killer = max(defenders, key=lambda c: (float(c.experience), str(c.ID)))
    destroyed = battle_sample(spirits, 0.85, rng)
    for spirit in destroyed:
        brook_dw_soul_loss(spirit, spirit_killer, owner, game, unknown_group, record)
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
    star_lost = battle_sample(star_patrol, 0.65 if dark_wins else 0.4, rng)
    star_killer = max(local, key=lambda c: float(c.experience))
    for spirit in star_lost:
        brook_dw_soul_loss(spirit, star_killer, owner, game, unknown_group, record)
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
    # Keep the full history and genealogy, including when the commander was the player.
    for lost in destroyed + star_lost:
        lost.set_faded()
        lost._ww_battle_faded = True
    details.update(
        {
            "spirit_participant_ids": [c.ID for c in spirits],
            "soul_lost_ids": [c.ID for c in destroyed],
            "starclan_participant_ids": [c.ID for c in star_patrol],
            "starclan_soul_lost_ids": [c.ID for c in star_lost],
        }
    )
    if dark_wins:
        victor, deputy = choose_successors(pool, state["campaign"], commander)
        narrative.append(
            f"The Dark Forest breaks through {target.name}Clan’s last line of defence."
        )
        from wilder_worlds_core.leader_lives import counter

        fallen_officers = []
        for officer in (old_leader, old_deputy):
            if officer and officer not in (victor, deputy):
                multiple_lives = officer.status.is_leader and counter(officer, game).remaining > 1
                account = brook_dw_oust(officer, local[0], game, rng, rank, record)
                # An officer who lost several lives has a separate account of the attack.
                if officer.dead and not multiple_lives:
                    fallen_officers.append(officer)
                else:
                    narrative.append(account)
        if fallen_officers:
            narrative.append(f"{local[0].name} kills {battle_names(fallen_officers)} in the fight to seize power.")
        target.replace_officers(victor, deputy, owner, rank)
        narrative.append(
            f"Under {commander.name}’s orders, {victor.name} takes the leadership and {deputy.name} becomes deputy."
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
        killed, exiled, shunned = [], [], []
        for rebel in local:
            if rng.random() < 0.25:
                brook_dw_kill(rebel, killer, game, record, "The invading force was defeated.", murder=False)
                killed.append(rebel)
                punishments.append({"id": rebel.ID, "outcome": "killed"})
            else:
                brook_dw_injure(rebel)
                if rng.random() < 0.4:
                    exiled.append(rebel)
                    rebel.exile()
                    outcome = "severely_injured_exiled"
                    line = f"{rebel.name} is severely injured and exiled for fighting against the Clan."
                else:
                    shunned.append(rebel)
                    if not rebel.status.is_shunned():
                        rebel.status.shun_from_group(
                            group_ID=str(rebel.status.group_ID)
                        )
                    outcome = "severely_injured_shunned"
                    line = f"{rebel.name} is severely injured and shunned by the Clan they betrayed."
                if rebel not in wounded:
                    wounded.append(rebel)
                punishments.append({"id": rebel.ID, "outcome": outcome})
                record(
                    [rebel, killer],
                    game.clan.age,
                    game.clan.name,
                    "dark_forest_defeated_attacker",
                    line,
                    {"outcome": outcome},
                )
        if killed:
            narrative.append(f"{killer.name} kills {battle_names(killed)} as the invaders retreat.")
        for cats, action in ((exiled, "exiles"), (shunned, "shuns")):
            if cats:
                narrative.append(f"The Clan {action} {battle_names(cats)} for their betrayal.")
        details["punishments"] = punishments
    details["injured_living_ids"] = [c.ID for c in wounded]
    state["last_battle"] = game.clan.age
    state["battles"].append({"moon": game.clan.age, **details})
    state["campaign"] = None
    # Group within this battle and cause only. Each cat keeps its own history above.
    for killer, lost in ((spirit_killer, destroyed), (star_killer, star_lost)):
        if lost:
            narrative.append(spirit_report(killer, lost))
    for description, cats in injuries.items():
        survivors = [cat for cat in cats if not cat.dead]
        if survivors:
            narrative.append(f"{battle_names(survivors)} {description}.")
    brook_dw_notice(
        "<br>".join(narrative),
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
    elif commander and commander is not game.clan.your_cat:
        recent = [
            v
            for v in (state.get("last_start"), state.get("last_battle"))
            if v is not None
        ]
        cooldown = not recent or moon - max(recent) >= 60
        chance = brook_dw_trigger_chance(commander)
        eligible = []
        _, recruits, army, threshold = host(owner, game, dark_group)
        if cooldown and recruits + len(army) >= threshold:
            for group in sorted(groups(game.clan)):
                target = Target(game, group)
                clan, attackers, local, defenders, required = brook_dw_forces(
                    owner, game, group
                )
                if can_march(target, local, defenders, successors(target, owner)):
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
                    "required_attackers": threshold,
                    "total_recruits": recruits,
                    "total_spirits": len(army),
                    "battle_moon": moon + 2,
                    "cooldown_moons": 60,
                    "monthly_trigger_chance": chance,
                    "commander_experience": commander.experience,
                    "commander_trait": str(commander.personality.trait),
                },
            )
    brook_dw_save(state, owner, game)
