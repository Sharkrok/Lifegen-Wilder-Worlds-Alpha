from . import vengeance_clans as vclans


def vfp_declare_war(state, cat, game, record):
    from scripts.cat.enums import CatRank
    from wilder_worlds_core import clan_wars

    foreign = vclans.clans(game).get(str(cat.status.group_ID))
    if not foreign or cat.dead or cat.status.rank != CatRank.LEADER:
        return False
    declared = state.get("war_declaration_moon") is not None
    if not declared:
        state["war_declaration_moon"] = int(game.clan.age)
        from wilder_worlds_core import clan_relations

        clan_relations.change(game, state["home_group"], str(cat.status.group_ID), -30)
        record(
            [cat],
            game.clan.age,
            vclans.name(state, game),
            "vengeance_foreign_war",
            str(cat.name)
            + " declares war on "
            + str(vclans.name(state, game))
            + "Clan, turning the strength of their adopted Clan against the home that exiled them.",
            {"foreign_group": str(cat.status.group_ID), "declared_war": True},
        )
    if state.get("war_activation_moon") is None and vclans.declare(
        state, str(cat.status.group_ID), game
    ):
        state["war_activation_moon"] = int(game.clan.age)
        state["war_pending"] = False
    elif state.get("war_activation_moon") is None:
        state["war_pending"] = True
    return not declared


def vfp_month(state, owner, game, rng, record, native):
    if (
        state.get("pending_player_influence")
        or state.get("pending_player_plot")
        or state.get("pending_player_office")
        or state.get("pending_player_extra")
    ):
        return False
    from scripts.cat.enums import CatRank

    moon = int(game.clan.age)
    cat = owner.fetch_cat(state["villain_id"])
    if cat is None or cat.dead:
        return native(state, owner, game, rng, record)
    group = state.get("foreign_group")
    if not group or str(cat.status.group_ID) != group:
        return native(state, owner, game, rng, record)
    from .vengeance_succession import ready, resume

    if ready(state, game):
        return resume(state, cat, owner, game, record, rng=rng)
    if state["stage"] == "foreign_leader":
        if cat is game.clan.your_cat and state.get("war_declaration_moon") is None:
            if state.get("player_office_deferred_moon") == moon:
                return False
            from .vengeance_player_office import propose

            propose(state, cat, "war", game)
            return True
        return vfp_declare_war(state, cat, game, record)
    if moon <= state["last_moon"]:
        return False
    officials = [
        c for c in owner.all_cats_list if not c.dead and str(c.status.group_ID) == group
    ]
    leader = next((c for c in officials if c.status.rank == CatRank.LEADER), None)
    deputy = next((c for c in officials if c.status.rank == CatRank.DEPUTY), None)
    if state["stage"] == "awaiting_foreign_succession":
        state["last_moon"] = moon
        if leader:
            state["stage"] = "infiltrating"
            return False
        if deputy is not cat:
            state["stage"] = "infiltrating"
            return False
        if cat is game.clan.your_cat:
            from .vengeance_player_office import propose

            propose(state, cat, "succession", game)
            return True
        return succeed(state, cat, owner, game, record, rng=rng)
    if state["stage"] != "infiltrating":
        return native(state, owner, game, rng, record)

    if not leader and deputy is cat:
        state.update(stage="awaiting_foreign_succession", last_moon=moon)
        return True
    target = leader if deputy is cat else deputy
    support = leader.relationships.get(cat.ID) if leader else None
    qualified = cat.status.rank == CatRank.DEPUTY or (
        cat.status.rank == CatRank.WARRIOR
        and cat.moons >= 24
        and cat.experience >= 40
        and bool(cat.former_apprentices)
        and support
        and support.like >= 40
        and support.trust >= 40
        and support.respect >= 30
    )
    if (
        not target
        or not qualified
        or cat.not_working()
        or moon - state.get("joined_moon", moon) < 3
        or moon - state.get("plot_attempt_moon", -100) < 3
        or ("pending_foreign_plot" not in state and rng.random() >= 0.15)
    ):
        return native(state, owner, game, rng, record)
    if cat is game.clan.your_cat:
        from .vengeance_player_plot import propose

        propose(state, cat, target, game)
        return True
    return resolve_plot(state, cat, leader, deputy, officials, owner, game, rng, record)


def resolve_plot(state, cat, leader, deputy, officials, owner, game, rng, record):
    moon = int(game.clan.age)
    group = state["foreign_group"]
    target = leader if deputy is cat else deputy
    plan = state.get("pending_foreign_plot")
    if plan is None:
        chance = max(0.15, min(0.75, 0.4 + (cat.experience - target.experience) / 300))
        discover = (
            0.24
            if str(cat.personality.trait).lower()
            in ("bold", "impulsive", "arrogant", "obnoxious")
            else 0.12
        )
        plan = {
            "id": state["trial_key"] + ":foreign_plot:" + str(moon),
            "victim": str(target.ID),
            "success": rng.random() < chance,
            "discovered": rng.random() < discover,
            "moon": moon,
        }
        state["pending_foreign_plot"] = plan
    target = owner.fetch_cat(plan["victim"])
    if target is None or target.dead:
        state.pop("pending_foreign_plot", None)
        state["last_moon"] = moon
        return False
    if target.history.beginning is None:
        target.history.beginning = {}
    ledger = target.history.beginning.setdefault("brook_foreign_plot_results", {})
    if plan["id"] not in ledger:
        from .vengeance_foreign import apply_plot

        apply_plot(target, cat, plan, owner, game)
    ledger = target.history.beginning["brook_foreign_plot_results"]
    result = ledger[plan["id"]]
    state["plot_attempt_moon"] = moon
    state["plot_victim"] = str(target.ID)
    state["last_moon"] = moon
    text = (
        str(cat.name)
        + " secretly ambushes "
        + str(target.name)
        + ". "
        + (
            "The victim dies."
            if result["dead"]
            else "The leader survives after losing a life."
            if plan["success"]
            else "The attempt fails, and the intended victim escapes."
        )
    )
    if plan["discovered"]:
        text += " Their adopted Clan discovers the plot and drives the conspirator into exile."
        for observer in officials:
            if observer is cat:
                continue
            if cat.ID not in observer.relationships:
                observer.create_one_relationship(cat)
            rel = observer.relationships[cat.ID]
            rel.trust -= 50
            rel.like -= 40
        game._ww_vengeance_foreign_native_started = True
        cat.exile()
        state["stage"] = "exposed"
    elif result["dead"] and target is leader and deputy is cat:
        state["stage"] = "awaiting_foreign_succession"
    state["actions"].append(dict(plan, kind="foreign_assassination", result=result))
    record(
        [cat, target],
        moon,
        vclans.name(state, game),
        "vengeance_foreign_plot",
        text,
        dict(
            plan,
            result=result,
            foreign_group=group,
            private_to_conspirators=not plan["discovered"],
        ),
    )
    state.pop("pending_foreign_plot", None)
    return True


def succeed(state, cat, owner, game, record, *, declare=True, rng=None):
    from .vengeance_succession import approve, resume
    import random

    approve(state, cat, game, declare=declare)
    return resume(state, cat, owner, game, record, rng=random if rng is None else rng)
