from . import vengeance_clans as vclans


def va_relation(first, second):
    if second.ID not in first.relationships:
        first.create_one_relationship(second)
    return first.relationships[second.ID]


def va_month(state, owner, game, rng, record):
    from scripts.cat.enums import CatRank, CatSocial

    moon = int(game.clan.age)
    if (
        state.get("pending_player_asylum")
        or state.get("pending_player_asylum_response")
        or state.get("pending_npc_asylum")
        or state.get("pending_player_influence")
        or state.get("pending_player_plot")
        or state.get("pending_player_extra")
    ):
        return False
    if (
        state["stage"] not in ("seeking_asylum", "infiltrating")
        or moon <= state["last_moon"]
    ):
        return False
    cat = owner.fetch_cat(state["villain_id"])
    if cat is None or cat.dead:
        state.update(stage="ended", last_moon=moon)
        return False

    def emit(kind, text, others=(), details=None):
        state["actions"].append(
            {
                "moon": moon,
                "kind": kind,
                "id": state["trial_key"] + ":" + str(moon) + ":" + kind,
            }
        )
        record(
            [cat, *others],
            moon,
            vclans.name(state, game),
            kind,
            text,
            dict(details or {}, private_to_conspirators=True),
        )

    if state["stage"] == "seeking_asylum":
        candidates = []
        for clan in vclans.destinations(state, game):
            group = vclans.group(clan, game)
            if moon - state.setdefault("asylum_refusals", {}).get(group, -100) < 3:
                continue
            leader = next(
                (
                    c
                    for c in owner.all_cats_list
                    if not c.dead
                    and str(c.status.group_ID) == group
                    and str(getattr(c.status.rank, "value", c.status.rank)) == "leader"
                ),
                None,
            )
            if leader:
                candidates.append((clan, leader))
        if not candidates:
            state["last_moon"] = moon
            return False
        clan, leader = rng.choice(candidates)
        if cat is game.clan.your_cat:
            from .vengeance_player_asylum import propose

            propose(state, cat, clan, leader, game, rng)
            return True
        return asylum_attempt(state, cat, clan, leader, owner, game, rng, record)
    group = state.get("foreign_group")
    if str(cat.status.group_ID) != group:
        state.update(stage="ended", last_moon=moon)
        return False
    officials = [
        c
        for c in owner.all_cats_list
        if c is not cat
        and not c.dead
        and str(c.status.group_ID) == group
        and str(getattr(c.status.rank, "value", c.status.rank)) in ("leader", "deputy")
    ]
    state["last_moon"] = moon
    if not officials:
        return False
    official = rng.choice(officials)
    if cat is game.clan.your_cat:
        from .vengeance_player_influence import propose

        propose(state, cat, official, game)
        return True
    return influence_attempt(state, cat, official, officials, owner, game, rng, record)


def asylum_attempt(
    state, cat, clan, leader, owner, game, rng, record, lie=None, answer=None
):
    from scripts.cat.enums import CatRank, CatSocial

    moon = int(game.clan.age)

    def emit(kind, text, others=(), details=None):
        state["actions"].append(
            {
                "moon": moon,
                "kind": kind,
                "id": state["trial_key"] + ":" + str(moon) + ":" + kind,
            }
        )
        record(
            [cat, *others],
            moon,
            vclans.name(state, game),
            kind,
            text,
            dict(details or {}, private_to_conspirators=True),
        )

    rel = va_relation(leader, cat)
    trait = str(leader.personality.trait).lower()
    chance = max(
        0.05,
        min(
            0.85,
            0.35
            + (rel.trust + rel.like) / 400
            + (
                0.15
                if trait in ("compassionate", "trusting", "kind")
                else -0.15
                if trait in ("strict", "cold", "righteous")
                else 0
            ),
        ),
    )
    if lie is None:
        lie = rng.choice(
            [
                "claims their old Clan framed them for opposing a cruel ruler",
                "claims they were exiled for protecting an innocent cat",
                "claims jealous officials invented the accusation to seize power",
                "claims the killing was self-defence and the witnesses were silenced",
            ]
        )
    if answer is None and leader is game.clan.your_cat:
        from .vengeance_asylum_handoff import propose_response

        propose_response(state, cat, clan, leader, game, lie)
        emit(
            "vengeance_asylum_plea",
            str(cat.name)
            + " "
            + lie
            + " and asks "
            + str(leader.name)
            + " for shelter.",
            [leader],
            {"lie": lie, "group": vclans.group(clan, game)},
        )
        return True
    if answer is not None and type(answer) is not bool:
        raise ValueError("The asylum answer needs review")
    accepted = rng.random() < chance if answer is None else answer
    state["last_moon"] = moon
    if not accepted:
        state["asylum_refusals"][vclans.group(clan, game)] = moon
        emit(
            "vengeance_asylum_refused",
            str(cat.name)
            + " "
            + lie
            + ", but "
            + str(leader.name)
            + " refuses to shelter them.",
            [leader],
            {"lie": lie, "group": vclans.group(clan, game), "accepted": False},
        )
        return True
    game._ww_vengeance_asylum_native_started = True
    cat.rank_change(CatRank.WARRIOR)
    vclans.join(cat, vclans.group(clan, game), owner, game)
    state.update(
        stage="infiltrating",
        foreign_group=vclans.group(clan, game),
        lie=lie,
        joined_moon=moon,
    )
    rel.trust += 4
    rel.like += 3
    emit(
        "vengeance_asylum_accepted",
        str(cat.name)
        + " "
        + lie
        + ". "
        + str(leader.name)
        + " admits them into "
        + str(clan.name)
        + "Clan as a warrior.",
        [leader],
        {"lie": lie, "group": vclans.group(clan, game), "accepted": True},
    )
    return True


def influence_attempt(
    state, cat, official, officials, owner, game, rng, record, romantic=None
):
    from scripts.cat.enums import CatRank

    moon = int(game.clan.age)
    group = state["foreign_group"]
    state["last_moon"] = moon

    def emit(kind, text, others=(), details=None):
        state["actions"].append(
            {
                "moon": moon,
                "kind": kind,
                "id": state["trial_key"] + ":" + str(moon) + ":" + kind,
            }
        )
        record(
            [cat, *others],
            moon,
            vclans.name(state, game),
            kind,
            text,
            dict(details or {}, private_to_conspirators=True),
        )

    rel = va_relation(official, cat)
    back = va_relation(cat, official)
    eligible = (
        cat.moons >= 15
        and official.moons >= 15
        and not cat.is_related(official, cousin_allowed=False)
        and abs(cat.moons - official.moons) <= 40
        and not cat.mate
        and not official.mate
    )
    if romantic is None:
        romantic = eligible and rng.random() < 0.2
    elif romantic and not eligible:
        raise ValueError("Courtship is no longer available")
    chance = max(0.1, min(0.8, 0.35 + (rel.like + rel.trust) / 400))
    if rng.random() < chance:
        rel.like += 3
        rel.trust += 2
        rel.respect += 2
        if romantic:
            rel.romance += 3
            back.romance += 2
        emit(
            "vengeance_influence",
            str(cat.name)
            + (
                " courts " + str(official.name) + " with carefully chosen compliments."
                if romantic
                else " wins "
                + str(official.name)
                + "'s confidence by volunteering for difficult duties."
            ),
            [official],
            {"group": group, "romantic": romantic, "accepted": True},
        )
    else:
        rel.trust -= 2
        emit(
            "vengeance_influence_rebuff",
            str(official.name)
            + " questions "
            + str(cat.name)
            + "'s motives and keeps their distance.",
            [official],
            {"group": group, "romantic": romantic, "accepted": False},
        )

    leader = next(
        (
            c
            for c in officials
            if str(getattr(c.status.rank, "value", c.status.rank)) == "leader"
        ),
        None,
    )
    deputies = [
        c
        for c in owner.all_cats_list
        if not c.dead
        and str(c.status.group_ID) == group
        and str(getattr(c.status.rank, "value", c.status.rank)) == "deputy"
    ]
    support = va_relation(leader, cat) if leader else None
    if (
        leader
        and not deputies
        and cat.moons >= 24
        and cat.experience >= 40
        and cat.former_apprentices
        and support.like >= 40
        and support.trust >= 40
        and support.respect >= 30
        and moon - state.get("joined_moon", moon) >= 3
    ):
        game._ww_vengeance_asylum_native_started = True
        vclans.deputy(cat, group, game)
        emit(
            "vengeance_foreign_deputy",
            str(leader.name)
            + " chooses "
            + str(cat.name)
            + " as deputy after their service and growing influence in the Clan.",
            [leader],
            {"group": group, "vacancy": True},
        )
    return True
