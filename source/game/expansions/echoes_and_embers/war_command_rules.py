"""Retained Dark Forest command succession rules; provenance retained privately."""


def brook_dw_state(owner, game):

    holders = [
        c
        for c in owner.all_cats_list
        if (c.history.beginning or {}).get("brook_dark_war", {}).get("clan")
        == str(game.clan.name)
    ]

    if holders:
        holder = max(
            holders,
            key=lambda c: int(c.history.beginning["brook_dark_war"].get("revision", 0)),
        )

        import copy

        state = copy.deepcopy(holder.history.beginning["brook_dark_war"])

    else:
        state = {
            "clan": str(game.clan.name),
            "revision": 0,
            "commander_id": None,
            "last_start": None,
            "last_battle": None,
            "campaign": None,
            "battles": [],
        }

    return state


def brook_dw_save(state, owner, game):

    import copy

    state["revision"] += 1

    keep = [
        game.clan.your_cat,
        owner.fetch_cat(state.get("commander_id")),
        owner.fetch_cat(state.get("dark_deputy_id")),
        game.clan.leader,
    ]

    for cat in keep:
        if cat is None:
            continue

        if cat.history.beginning is None:
            cat.history.beginning = {}

        cat.history.beginning["brook_dark_war"] = copy.deepcopy(state)


def record_of_crimes(cat):
    """One victim counts once, including a leader who lost several lives."""
    from wilder_worlds_core.afterlife_deeds import COUNT

    victims, leaders = set(), set()
    for row in (cat.history.murder or {}).get("is_murderer", ()) or ():
        if (not isinstance(row, dict) or row.get("attempted")
                or row.get("kind") in {"attempt", "claim", "report", "accusation", "rumor", "rumour", "allegation"}
                or any(row.get(flag) for flag in ("allegation", "alleged", "rumor", "rumour", "false_accusation"))
                or not all(row.get(flag, True) is True for flag in ("confirmed", "success", "completed"))):
            continue
        victim = row.get("victim")
        if type(victim) not in (int, str) or not str(victim).strip() or str(victim) == str(cat.ID):
            continue
        key = str(victim)
        target = getattr(cat, "all_cats", {}).get(key)
        if target is not None and not target.dead and getattr(target.status, "is_leader", False):
            continue
        victims.add(key)
        if row.get("leader_victim") or (target and getattr(target.status, "is_leader", False)):
            leaders.add(key)
    attacks = (cat.history.beginning or {}).get(COUNT, 0)
    other = max(0, attacks - len(victims)) if type(attacks) is int else 0
    return len(victims), len(leaders), other


def brook_dw_command_score(cat):
    kills, leaders, other = record_of_crimes(cat)
    return float(cat.experience) + 150 * kills + 100 * leaders + 15 * min(other, 10)


def brook_dw_notice(text, cats, game, record, kind, details=None):

    from scripts.event_class import Single_Event

    cats = list({c.ID: c for c in cats if c is not None}.values())

    from wilder_worlds_core.df_meetings import clock
    from . import forest_news

    private = kind in (forest_news.COMMAND, forest_news.DEPUTY, "dark_forest_deputy_vacant",
                       "dark_forest_campaign_aborted", "dark_forest_mobilization")
    if private:
        details = dict(details or {}, forest_tick=clock(game).tick)
    record(cats, game.clan.age, game.clan.name, kind, text, details or {})

    event = Single_Event(text, ["other_clans", "misc"], [c.ID for c in cats])
    if private:
        forest_news.publish(game, event)
        return
    if kind == "dark_forest_battle":
        from wilder_worlds_core.death_episodes import token

        living_fighters = set((details or {}).get("attacker_ids", ())) | set(
            (details or {}).get("defender_ids", ())
        )
        living_fighters.update(
            (details or {}).get(key) for key in ("former_leader_id", "former_deputy_id")
        )
        event._ww_event_unknown_fields = {
            "ww_battle_deaths": [
                {"id": c.ID, "episode": token(c)}
                for c in cats
                if c.ID in living_fighters and c.dead
            ]
        }
    game.cur_events_list.append(event)


def command_candidates(owner, game, dark_group, incumbent, *, inherited=False):

    guides = (game.clan.instructor, game.clan.demon)
    return [
        cat
        for cat in owner.all_cats_list
        if not (
            cat.faded
            or cat.example
            or (cat.history.beginning or {}).get("brook_soul_lost")
        )
        and cat.moons >= 12
        and (cat is incumbent or not any(cat is guide for guide in guides))
        and (
            cat.dead
            and cat.status.group == dark_group
            and (not inherited or cat.dead_for > game.clan.age)
            or not inherited
            and not cat.dead
            and cat.joined_df
            and cat.graduated_df
        )
    ]


def brook_dw_commander(state, owner, game, dark_group, record, *, inherited=False):

    old = owner.fetch_cat(state.get("commander_id"))
    eligible = command_candidates(owner, game, dark_group, old, inherited=inherited)

    spirits = [c for c in eligible if c.dead]

    max_crimes = max(
        (record_of_crimes(c)[0] for c in spirits),
        default=0,
    )

    max_score = max((brook_dw_command_score(c) for c in spirits), default=0)

    eligible = [
        c
        for c in eligible
        if c.dead
        or (
            record_of_crimes(c)[0]
            >= max(5, max_crimes * 3 + 3)
            and brook_dw_command_score(c) >= max(1000, max_score * 2)
        )
    ]

    best = max(
        eligible,
        key=lambda c: (brook_dw_command_score(c), float(c.experience), str(c.ID)),
        default=None,
    )

    chosen = (
        old
        if old in eligible
        and (
            best is None
            or brook_dw_command_score(best) <= brook_dw_command_score(old) * 1.20
        )
        else best
    )

    if chosen is old:
        return chosen

    if old and old.history.beginning is not None:
        old.history.beginning["brook_dark_commander"] = False

    state["commander_id"] = chosen.ID if chosen else None

    if chosen:
        if chosen.history.beginning is None:
            chosen.history.beginning = {}

        chosen.history.beginning["brook_dark_commander"] = True

    if chosen and not inherited:
        crimes = record_of_crimes(chosen)[0]

        text = (
            f"{chosen.name} assumes command of the Dark Forest, respected for their battle experience"
            + (" and feared for their recorded crimes." if crimes else ".")
        )

        brook_dw_notice(
            text,
            [chosen, old],
            game,
            record,
            "dark_forest_commander",
            {
                "experience": chosen.experience,
                "recorded_murders": crimes,
                "selection_score": brook_dw_command_score(chosen),
                "previous_commander_id": old.ID if old else None,
            },
        )

    return chosen


def brook_dw_deputy(
    state, commander, owner, game, dark_group, record, *, inherited=False
):

    old = owner.fetch_cat(state.get("dark_deputy_id"))
    eligible = [
        cat
        for cat in command_candidates(owner, game, dark_group, old, inherited=inherited)
        if cat is not commander
    ]

    qualified = {"warrior", "deputy", "leader"}

    eligible = [
        c
        for c in eligible
        if qualified
        & {
            str(getattr(r, "value", r))
            for r in [
                getattr(c.status, "rank", ""),
                *getattr(c.status, "all_ranks", {}).keys(),
            ]
        }
    ]

    chosen = max(
        eligible, key=lambda c: (brook_dw_command_score(c), str(c.ID)), default=None
    )

    if old is chosen:
        return chosen

    if old and old.history.beginning is not None:
        old.history.beginning["brook_dark_deputy"] = False

    state["dark_deputy_id"] = chosen.ID if chosen else None

    if chosen:
        if chosen.history.beginning is None:
            chosen.history.beginning = {}

        chosen.history.beginning["brook_dark_deputy"] = True

    if chosen and not inherited:
        brook_dw_notice(
            f"{chosen.name} is recognized as deputy to the Dark Forest commander {commander.name}.",
            [chosen, commander, old],
            game,
            record,
            "dark_forest_deputy",
            {
                "commander_id": commander.ID,
                "previous_deputy_id": old.ID if old else None,
            },
        )

    return chosen
