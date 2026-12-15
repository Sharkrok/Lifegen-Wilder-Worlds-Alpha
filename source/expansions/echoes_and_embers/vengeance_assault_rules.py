from . import vengeance_clans as vclans


def brook_vengeance_casualty(cat, outcome, killer, game, action_id, record):
    from scripts.cat.cats import Cat
    from .vengeance_casualties import apply

    return apply(cat, outcome, killer, Cat, game, action_id, record)


def brook_vengeance_takeover(state, plan, owner, game, record):

    if (
        not plan
        or not plan.get("attacker_won")
        or plan.get("home_group") != state["home_group"]
    ):
        return False
    battle_key = f"{state['trial_key']}:{plan['moon']}:takeover"
    if battle_key in state.setdefault("applied_battles", []):
        return False
    fetch = lambda ident: owner.fetch_cat(str(ident))
    leader = fetch(plan["new_leader_id"])
    deputy = fetch(plan["new_deputy_id"])
    if (
        leader is None
        or deputy is None
        or leader is deputy
        or leader.dead
        or deputy.dead
    ):
        return False
    if min(leader.moons, deputy.moons) < 12:
        return False
    if (
        str(leader.ID) != state["villain_id"]
        or str(deputy.ID) not in state["recruit_ids"]
    ):
        return False
    for item in plan.get("casualties", []):
        if fetch(item["id"]) is None or item["outcome"] not in (
            "fatal",
            "severe_injury",
            "unhurt",
        ):
            return False
        if (
            str(item["id"]) in (str(leader.ID), str(deputy.ID))
            and item["outcome"] == "fatal"
        ):
            return False
    old_officials = {str(c.ID) for c in vclans.offices(state, owner, game) if c}
    for item in plan.get("ousted", []):
        if (
            fetch(item["id"]) is None
            or item["fate"] not in ("exile", "killed")
            or str(item["id"]) not in old_officials
            or str(item["id"]) in (str(leader.ID), str(deputy.ID))
        ):
            return False
    from scripts.cat.enums import CatRank

    for item in plan.get("casualties", []):
        brook_vengeance_casualty(
            fetch(item["id"]),
            item["outcome"],
            leader,
            game,
            battle_key + ":" + str(item["id"]),
            record,
        )
    for item in plan.get("ousted", []):
        cat = fetch(item["id"])
        key = battle_key + ":oust:" + str(cat.ID)
        if item["fate"] == "killed":
            result = brook_vengeance_casualty(cat, "fatal", leader, game, key, record)
            if not cat.dead:
                item["fate"] = "exile"
                cat.rank_change(CatRank.WARRIOR)
                cat.exile()
                record(
                    [cat, leader],
                    game.clan.age,
                    vclans.name(state, game),
                    "vengeance_exile",
                    f"{cat.name} escapes after reviving and is driven from the Clan.",
                    {"battle_key": battle_key, "survived_life_loss": True},
                )
        elif not (cat.history.beginning or {}).get(key):
            brook_vengeance_casualty(
                cat, "severe_injury", leader, game, key + ":injury", record
            )
            cat.rank_change(CatRank.WARRIOR)
            cat.exile()
            cat.history.beginning[key] = True
            record(
                [cat, leader],
                game.clan.age,
                vclans.name(state, game),
                "vengeance_exile",
                f"{leader.name} forcibly exiled {cat.name} after the overthrow.",
                {"battle_key": battle_key},
            )
    vclans.clear_offices(state, game)
    vclans.seize(
        state,
        leader,
        deputy,
        owner,
        game,
        participants=[
            item["id"] for item in plan["casualties"] if item["side"] == "attacker"
        ],
    )
    state.update(
        stage="occupation",
        occupation_moon=int(game.clan.age),
        installed_leader_id=str(leader.ID),
        installed_deputy_id=str(deputy.ID),
    )
    state["battles"].append(plan)
    state["applied_battles"].append(battle_key)
    from .vengeance_secrecy import initialize

    initialize(state, owner, game)
    record(
        [leader, deputy],
        game.clan.age,
        vclans.name(state, game),
        "vengeance_takeover",
        f"{leader.name} seizes leadership of {vclans.name(state, game)}Clan and installs {deputy.name} as deputy. "
        "The new ruler threatens retaliation against cats who reveal the takeover. No ancestral ceremony has granted the usurper additional lives.",
        {"battle_key": battle_key, "threatened_secrecy": True},
    )
    return True


def brook_vengeance_failed_assault(state, plan, owner, game, record):
    if not plan or plan.get("attacker_won"):
        return False
    key = f"{state['trial_key']}:{plan['moon']}:defeat"
    if key in state.setdefault("applied_battles", []):
        return False
    villain = owner.fetch_cat(state["villain_id"])
    cats = {str(c["id"]): owner.fetch_cat(str(c["id"])) for c in plan["casualties"]}
    if villain is None or any(c is None for c in cats.values()):
        return False
    defending = [
        cats[c["id"]]
        for c in plan["casualties"]
        if c["side"] == "defender" and not cats[c["id"]].dead
    ]
    if not defending:
        return False
    champion = max(defending, key=lambda c: float(c.experience))
    for casualty in plan["casualties"]:
        opponent = champion if casualty["side"] == "attacker" else villain
        brook_vengeance_casualty(
            cats[casualty["id"]],
            casualty["outcome"],
            opponent,
            game,
            key + ":" + casualty["id"],
            record,
        )
    state["battles"].append(plan)
    state["applied_battles"].append(key)
    state.update(stage="defeated", defeated_moon=int(game.clan.age))
    record(
        [villain, champion],
        game.clan.age,
        vclans.name(state, game),
        "vengeance_defeated",
        f"{champion.name} and the Clan repel {villain.name}'s attempted overthrow. "
        "The surviving attackers scatter; the wounded on both sides bear the cost.",
        {"battle_key": key, "participant_ids": list(cats)},
    )
    return True


def brook_vengeance_snapshot(cat):
    skills = getattr(cat, "skills", None)
    fighting = 0
    for skill in (getattr(skills, "primary", None), getattr(skills, "secondary", None)):
        if skill and "fight" in str(getattr(skill, "path", "")).lower():
            fighting = max(
                fighting, min(3, max(0, float(getattr(skill, "points", 0))) / 20)
            )
    conditions = len(getattr(cat, "injuries", {})) + len(getattr(cat, "illnesses", {}))
    return {
        "id": str(cat.ID),
        "dead": bool(cat.dead),
        "moons": int(cat.moons),
        "group": str(cat.status.group_ID),
        "social": str(getattr(cat.status.social, "value", cat.status.social)),
        "trait": str(cat.personality.trait).lower(),
        "experience": float(cat.experience),
        "fighting_skill": fighting,
        "health": max(0.2, 1 - 0.25 * conditions),
    }
