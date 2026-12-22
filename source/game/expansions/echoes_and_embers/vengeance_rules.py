REVENGE_TRAITS = frozenset(
    ("vengeful", "bloodthirsty", "cold", "ambitious", "manipulative")
)
LIES = (
    "claims the former Clan framed them for opposing a cruel ruler",
    "claims their exile was punishment for protecting an innocent cat",
    "claims jealous officials invented the murder accusation to seize power",
    "claims the killing was self-defence and the witnesses were silenced",
)


def vengeance_start(accused, trial, grudges, moon, rng, home_group="1"):

    if (
        trial.get("stage") != "resolved"
        or trial.get("decision") != "exile"
        or accused.get("dead")
        or accused.get("trait") not in REVENGE_TRAITS
    ):
        return None
    targets = sorted(
        {
            str(i)
            for i, like in grudges.items()
            if like <= -60 and str(i) != str(accused["id"])
        }
    )
    if len(targets) < 2:
        return None
    return {
        "version": 1,
        "villain_id": str(accused["id"]),
        "home_group": str(home_group),
        "trial_key": trial["crime_key"],
        "started_moon": int(moon),
        "stage": ("recruiting" if rng.random() < 0.5 else "seeking_asylum")
        if rng.random() < 0.35
        else "abandoned",
        "grudge_ids": targets,
        "recruit_ids": [],
        "last_moon": int(moon),
        "actions": [],
        "battles": [],
        "occupation_moon": None,
        "first_gathering_reported": False,
        "lie": None,
    }


def vengeance_recruits(roster, clan_groups, villain_id):

    groups = {str(i) for i in clan_groups}
    return [
        c
        for c in roster
        if not c.get("dead")
        and c.get("moons", 0) >= 12
        and str(c["id"]) != str(villain_id)
        and str(c.get("group")) not in groups
        and c.get("social") in ("rogue", "loner")
        and c.get("trait") in REVENGE_TRAITS
    ]


def vengeance_strength(fighters, leader_id=None):
    total = 0.0
    for cat in fighters:
        if cat.get("dead") or cat.get("moons", 0) < 6:
            continue
        experience = max(0, min(400, cat.get("experience", 0)))
        skill = max(0, min(3, cat.get("fighting_skill", 0)))
        health = max(0.15, min(1, cat.get("health", 1)))
        age = 0.55 if cat["moons"] < 12 else 0.7 if cat["moons"] >= 120 else 1
        power = (1 + experience / 80 + skill) * health * age
        if str(cat["id"]) == str(leader_id):
            power *= 1.6
        total += power
    return total


def vengeance_battle(attackers, defenders, rng, attack_leader=None, defend_leader=None):

    a = vengeance_strength(attackers, attack_leader)
    d = vengeance_strength(defenders, defend_leader)
    probability = max(0.03, min(0.97, a / (a + d))) if a + d else 0
    won = bool(a and rng.random() < probability)
    size = len(attackers) + len(defenders)
    mortality = min(0.20, 0.025 + size * 0.002)
    casualties = []
    for side, cats in (("attacker", attackers), ("defender", defenders)):
        for cat in cats:
            if cat.get("dead"):
                continue
            roll = rng.random()

            official = str(cat["id"]) in (str(attack_leader), str(defend_leader))
            outcome = (
                "fatal"
                if roll < mortality and not official
                else "severe_injury"
                if roll < 0.85
                else "unhurt"
            )
            casualties.append({"id": str(cat["id"]), "side": side, "outcome": outcome})
    return {
        "attacker_won": won,
        "probability": probability,
        "attack_strength": a,
        "defence_strength": d,
        "casualties": casualties,
    }


def vengeance_flee_chance(occupation_moon, moon):
    return max(0.015, 0.28 * (0.88 ** max(0, moon - occupation_moon)))


def vengeance_companions(fugitive, roster, consents):

    wanted = set(map(str, fugitive.get("mate_ids", [])))
    wanted.update(map(str, fugitive.get("close_sibling_ids", [])))
    if 6 <= fugitive.get("moons", 0) < 12:
        wanted.update(map(str, fugitive.get("parent_ids", [])))
    kits = set(map(str, fugitive.get("kit_ids", [])))
    result = []
    for cat in roster:
        ident = str(cat["id"])
        if cat.get("dead") or str(cat.get("group")) != str(fugitive.get("group")):
            continue
        if ident in kits and cat.get("moons", 0) < 6:
            result.append(ident)
        elif ident in wanted and consents.get(ident, False):
            result.append(ident)
    return sorted(set(result))


def vengeance_assault_plan(
    state, attackers, defenders, leader_id, deputy_id, moon, rng
):

    alive = {str(c["id"]): c for c in attackers if not c.get("dead")}
    if state["villain_id"] not in alive or len(alive) < 2:
        return None
    result = vengeance_battle(attackers, defenders, rng, state["villain_id"], leader_id)
    result.update(
        moon=int(moon), villain_id=state["villain_id"], home_group=state["home_group"]
    )
    if result["attacker_won"]:
        allies = [c for i, c in alive.items() if i != state["villain_id"]]
        deputy = max(allies, key=lambda c: vengeance_strength([c]))
        result["new_leader_id"] = state["villain_id"]
        result["new_deputy_id"] = str(deputy["id"])
        result["ousted"] = [
            {"id": str(i), "fate": rng.choice(("exile", "killed"))}
            for i in (leader_id, deputy_id)
            if i is not None
        ]
        protected = {result["new_leader_id"], result["new_deputy_id"]}
        ousted = {c["id"] for c in result["ousted"]}
        for c in result["casualties"]:
            if c["id"] in protected and c["outcome"] == "fatal":
                c["outcome"] = "severe_injury"
        result["casualties"] = [
            c for c in result["casualties"] if c["id"] not in ousted
        ]
    return result


def vengeance_gathering_reveal(state, villain_name, foreign_clan, home_clan):
    if state.get("stage") != "foreign_leader" or state.get("first_gathering_reported"):
        return None
    response = (
        "challenging the account that won the other Clan's trust."
        if state.get("lie")
        else "demanding to know why the other Clan entrusted leadership to the convicted murderer."
    )
    return (
        f"{home_clan} reacts with shock and anger when {villain_name} speaks as "
        f"{foreign_clan}'s new leader. Their delegates name the murder verdict and "
        "exile, " + response
    )


def vengeance_aid_plan(state, petitioner_id, destination_group, accepted, moon):

    return {
        "id": f"vengeance:aid:{state['villain_id']}:{petitioner_id}:{destination_group}:{moon}",
        "petitioner_id": str(petitioner_id),
        "home_group": state["home_group"],
        "destination_group": str(destination_group),
        "accepted": bool(accepted),
        "kind": "liberation_battle" if accepted else "diplomatic_refusal",
        "home_disdain_delta": 0 if accepted else -30,
        "moon": int(moon),
    }


def vengeance_advance(state, moon, world, rng, apply):

    if moon <= state["last_moon"] or state["stage"] in (
        "abandoned",
        "defeated",
        "ended",
    ):
        return False
    stage = state["stage"]
    payload = {}
    kind = None
    next_stage = stage
    if not world.get("villain_alive", False):
        kind = "end_campaign"
        next_stage = "ended"
    elif stage == "recruiting":
        candidates = [
            c
            for c in vengeance_recruits(
                world["roster"], world["clan_groups"], state["villain_id"]
            )
            if str(c["id"]) not in state["recruit_ids"]
        ]
        if candidates:
            kind = "recruit"
            payload = {"id": str(rng.choice(candidates)["id"])}
        if len(state["recruit_ids"]) >= max(
            5, int(world.get("home_fighters", 10) * 0.7)
        ):
            kind = "prepare_assault"
            payload = {}
            next_stage = "assault_ready"
    elif stage == "seeking_asylum" and world.get("asylum_group"):
        kind = "request_asylum"
        payload = {"group": str(world["asylum_group"]), "lie": rng.choice(LIES)}
        next_stage = "infiltrating"
    elif stage == "infiltrating":
        kind = "pursue_influence"
        payload = {"group": state.get("foreign_group")}
    elif stage == "occupation":
        kind = "occupation_pressure"
        payload = {"flee_chance": vengeance_flee_chance(state["occupation_moon"], moon)}
    if kind is None:
        state["last_moon"] = int(moon)
        return False
    action_id = f"vengeance:{state['villain_id']}:{state['trial_key']}:{moon}:{kind}"
    if not apply(action_id, kind, payload):
        return False
    state["actions"].append(
        {"id": action_id, "moon": int(moon), "kind": kind, "payload": payload}
    )
    if kind == "recruit":
        state["recruit_ids"].append(payload["id"])
    if kind == "request_asylum":
        state.update(foreign_group=payload["group"], lie=payload["lie"])
    state.update(stage=next_stage, last_moon=int(moon))
    return True
