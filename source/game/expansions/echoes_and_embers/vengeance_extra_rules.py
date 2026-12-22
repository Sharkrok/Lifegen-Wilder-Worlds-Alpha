from . import vengeance_clans as vclans


def vex_month(state, owner, game, rng, record):
    moon = int(game.clan.age)
    if state["stage"] not in (
        "recruiting",
        "seeking_asylum",
        "infiltrating",
        "foreign_leader",
    ):
        return False
    cat = owner.fetch_cat(state["villain_id"])
    if not cat or cat.dead or vclans.local(cat, state) or cat.not_working():
        return False
    if moon - state.get("extra_act_moon", state.get("started_moon", moon)) < 8:
        return False
    if rng.random() >= 0.08:
        return False
    locals = [
        c
        for c in owner.all_cats_list
        if not c.dead
        and vclans.local(c, state)
        and vclans.on_site(c, game)
        and c.moons >= 12
    ]
    targets = [c for c in locals if str(c.ID) in state["grudge_ids"]]
    supply, stored, collected = vclans.herb_bins(state, game)
    stock = {
        herb: sum(stored.get(herb, [])) + collected.get(herb, 0)
        for herb in supply.base_herb_list
    }
    herbs = [h for h, n in stock.items() if n >= 2]
    kinds = (["supplies"] if herbs else []) + (
        ["rumour"] if targets and len(locals) > 1 else []
    )
    if not kinds:
        return False
    kind = rng.choice(kinds)
    if cat is game.clan.your_cat:
        from .vengeance_player_extra import propose

        propose(state, cat, kind, locals, targets, herbs, stock, game, rng)
        return True
    return perform(state, cat, kind, locals, targets, stock, owner, game, rng, record)


def perform(
    state, cat, kind, locals, targets, stock, owner, game, rng, record, selection=None
):
    moon = int(game.clan.age)
    supply, stored, collected = vclans.herb_bins(state, game)
    herbs = [h for h, n in stock.items() if n >= 2]
    row = {"moon": moon, "kind": kind, "actor": str(cat.ID)}
    state["extra_act_moon"] = moon
    if kind == "supplies":
        herb = selection["herb"] if selection is not None else rng.choice(herbs)
        amount = (
            selection["amount"]
            if selection is not None
            else min(stock[herb], rng.randint(1, 3))
        )
        witness = rng.choice(locals) if locals else None
        caught = bool(
            witness
            and rng.random()
            < max(0.1, min(0.65, 0.25 + (witness.experience - cat.experience) / 300))
        )
        row.update(
            herb=herb,
            amount=amount,
            witness=str(witness.ID) if witness else None,
            caught=caught,
        )
        if caught:
            if cat.ID not in witness.relationships:
                witness.create_one_relationship(cat)
            witness.relationships[cat.ID].trust -= 8
            text = (
                str(witness.name)
                + " catches "
                + str(cat.name)
                + " trying to steal "
                + herb
                + " from the medicine stores and drives them away. The herbs are recovered."
            )
        else:
            remaining = amount
            for age, count in enumerate(stored.get(herb, [])):
                taken = min(count, remaining)
                stored[herb][age] -= taken
                remaining -= taken
                if not remaining:
                    break
            if remaining:
                collected[herb] -= remaining
            stash = state.setdefault("stolen_herbs", {})
            stash[herb] = stash.get(herb, 0) + amount
            text = (
                "The medicine den discovers that "
                + str(amount)
                + " bundles of "
                + herb
                + " are missing. No one saw who took them."
            )
            record(
                [cat],
                moon,
                vclans.name(state, game),
                "vengeance_hidden_supply_theft",
                str(cat.name)
                + " secretly steals "
                + str(amount)
                + " bundles of "
                + herb
                + " from their former Clan.",
                dict(row, private_to_conspirators=True),
            )
        record(
            [cat, witness] if caught else [],
            moon,
            vclans.name(state, game),
            "vengeance_supply_theft",
            text,
            dict(row, private_to_conspirators=False, culprit_public=caught),
        )
    else:
        target = (
            owner.fetch_cat(selection["target"])
            if selection is not None
            else rng.choice(targets)
        )
        listeners = [c for c in locals if c is not target]
        listener = (
            owner.fetch_cat(selection["listener"])
            if selection is not None
            else rng.choice(listeners)
        )
        if target.ID not in listener.relationships:
            listener.create_one_relationship(target)
        rel = listener.relationships[target.ID]
        source = listener.relationships.get(cat.ID)
        chance = max(
            0.03, min(0.55, 0.2 + (getattr(source, "trust", 0) - rel.trust) / 300)
        )
        believed = rng.random() < chance
        if believed:
            rel.trust -= 4
            rel.like -= 3
        row.update(target=str(target.ID), listener=str(listener.ID), believed=believed)
        text = (
            str(cat.name)
            + " tries to turn "
            + str(listener.name)
            + " against "
            + str(target.name)
            + " by spreading an unsubstantiated story about disloyalty. "
            + (
                str(listener.name) + " grows more wary of " + str(target.name) + "."
                if believed
                else str(listener.name)
                + " refuses to judge a Clanmate on an exile's word."
            )
        )
        record(
            [cat, listener],
            moon,
            vclans.name(state, game),
            "vengeance_divisive_rumour",
            text,
            dict(row, private_to_conspirators=True, allegation_proven=False),
        )
    state.setdefault("extra_acts", []).append(row)
    return True
