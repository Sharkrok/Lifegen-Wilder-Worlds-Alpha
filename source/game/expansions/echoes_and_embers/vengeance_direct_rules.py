from . import vengeance_clans as vclans
from .vengeance_rules import vengeance_recruits, vengeance_assault_plan
from .vengeance_assault_rules import brook_vengeance_snapshot


def brook_vengeance_takeover(state, plan, owner, game, record):
    return resolve_assault(state, owner, game, record)


def brook_vengeance_failed_assault(state, plan, owner, game, record):
    return resolve_assault(state, owner, game, record)


def resolve_assault(state, owner, game, record):
    from . import vengeance_assault

    villain = owner.fetch_cat(state["villain_id"])
    request = vengeance_assault.capture(villain, state["trial_key"], owner, game)
    if request is None:
        return False
    game._ww_vengeance_direct_native_started = True
    return vengeance_assault.commit(request, owner, game, record=record)


def brook_vengeance_campaign_month(state, owner, game, rng, record, *, find=None):

    moon = int(game.clan.age)
    if (
        state.get("pending_player_recruitment")
        or state.get("pending_player_recruiter")
        or state.get("pending_player_extra")
        or state.get("pending_player_assault")
    ):
        return False
    if moon <= state["last_moon"]:
        return False
    villain = owner.fetch_cat(state["villain_id"])
    if villain is None or villain.dead:
        state.update(stage="ended", last_moon=moon)
        return False
    roster = [c for c in owner.all_cats_list if not c.dead and vclans.on_site(c, game)]
    groups = {"1", *[str(c.group_ID) for c in game.clan.all_other_clans]}
    snapshot = {str(c.ID): brook_vengeance_snapshot(c) for c in roster}
    if state["stage"] == "recruiting":
        eligible = {
            c["id"]
            for c in vengeance_recruits(list(snapshot.values()), groups, villain.ID)
        }
        state["recruit_ids"] = [i for i in state["recruit_ids"] if i in eligible]
        defenders = [c for c in roster if vclans.local(c, state) and c.moons >= 6]
        needed = max(5, int(len(defenders) * 0.7))
        if len(state["recruit_ids"]) >= needed:
            state.update(stage="assault_ready", last_moon=moon)
            return True
        from .vengeance_recruitment import refusals, propose

        candidates = sorted(
            eligible - set(state["recruit_ids"]) - set(refusals(state, moon))
        )
        if not candidates and find and defenders and villain in roster and villain.status.is_outsider:
            count = state.get("trail_contacts", 0)
            if type(count) is not int or count < 0:
                raise ValueError("The number of outsiders approached needs review.")
            if count < 2 * needed:
                recruit = find()
                state["trail_contacts"] = count + 1
                if vengeance_recruits([brook_vengeance_snapshot(recruit)], groups, villain.ID):
                    candidates.append(recruit.ID)
        if candidates:
            recruit_id = rng.choice(candidates)
            recruit = owner.fetch_cat(recruit_id)
            if villain is game.clan.your_cat:
                from .vengeance_player_recruiter import propose as player_propose

                player_propose(state, villain, recruit, game)
                return True
            if propose(state, villain, recruit, game):
                return False
            recruit_attempt(state, villain, recruit, game, record)
        state["last_moon"] = moon
        return bool(candidates)
    if state["stage"] == "assault_ready":
        attackers = [
            snapshot[i]
            for i in [state["villain_id"], *state["recruit_ids"]]
            if i in snapshot
            and (i == state["villain_id"] or snapshot[i]["group"] not in groups)
        ]
        defenders = [
            c
            for c in snapshot.values()
            if c["group"] == state["home_group"] and c["moons"] >= 6
        ]
        if len(attackers) < 2 or not defenders:
            state.update(stage="defeated", last_moon=moon)
            return False
        if any(c["id"] == game.clan.your_cat.ID for c in attackers):
            from .vengeance_player_assault import propose

            propose(state, villain, attackers, defenders, game)
            return True
        return assault_step(state, attackers, defenders, owner, game, rng, record)
    return False


def recruit_attempt(state, villain, recruit, game, record):
    moon = int(game.clan.age)
    recruit_id = recruit.ID
    state["recruit_ids"].append(recruit_id)
    state["actions"].append({"moon": moon, "kind": "recruit", "id": recruit_id})
    accounts = (
        f"{villain.name} promises {recruit.name} a place in camp and a say in how the Clan is run.",
        f"“And when the fighting’s over?” {recruit.name} asks. “A warm nest,” {villain.name} promises. “And no one to drive you out.”",
        f"{recruit.name} agrees to fight for {villain.name} in exchange for a share of the hunting grounds.",
        f"“You’ll want someone to watch your back,” {recruit.name} says. {villain.name} makes room beside the others.",
    )
    record(
        [villain, recruit],
        moon,
        vclans.name(state, game),
        "vengeance_recruitment",
        accounts[(len(state["recruit_ids"]) - 1) % len(accounts)],
        {
            "campaign_trial": state["trial_key"],
            "recruit_id": recruit_id,
            "private_to_conspirators": True,
        },
    )


def assault_step(state, attackers, defenders, owner, game, rng, record):
    moon = int(game.clan.age)
    plan = state.get("pending_battle")
    if plan is None:
        leader, deputy = vclans.offices(state, owner, game)
        plan = vengeance_assault_plan(
            state,
            attackers,
            defenders,
            str(leader.ID) if leader else None,
            str(deputy.ID) if deputy else None,
            moon,
            rng,
        )
        state["pending_battle"] = plan
    if plan is None:
        return False
    apply = (
        brook_vengeance_takeover
        if plan["attacker_won"]
        else brook_vengeance_failed_assault
    )
    if not apply(state, plan, owner, game, record):
        return False
    state.pop("pending_battle", None)
    state["last_moon"] = moon
    return True
