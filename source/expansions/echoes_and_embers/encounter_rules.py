from .realm_generation_rules import dfr_history, dfr_present


def dfr_strength(cat):
    score = 25 + min(120, float(cat.experience)) * 0.45
    for slot in ("primary", "secondary"):
        skill = getattr(getattr(cat, "skills", None), slot, None)
        path = str(getattr(getattr(skill, "path", None), "name", ""))
        if path == "FIGHTER":
            score += max(0, float(skill.tier)) * 24
        elif path in ("TACTICIAN", "RUNNER", "CLIMBER"):
            score += max(0, float(skill.tier)) * 6
    score += max(
        -5, min(8, (float(getattr(cat.personality, "aggression", 8)) - 8) * 0.8)
    )
    if not cat.dead and cat.not_working():
        score *= 0.6
    wounds = dfr_history(cat).get("brook_spirit_battle_wounds", {})
    from scripts.game_structure import game

    if wounds and int(game.clan.age) - int(wounds.get("moon", -100)) < 3:
        score *= 0.65
    return max(5, score)


def dfr_notice(game, cats, text, kind="dark_forest_encounter", details=None):
    from scripts.event_class import Single_Event
    from scripts.cat.cats import Cat

    cats = list({str(c.ID): c for c in cats if c}.values())
    for cat in cats:
        dfr_history(cat).setdefault("brook_df_realm_history", []).append(
            {
                "moon": int(game.clan.age),
                "kind": kind,
                "text": text,
                "details": details or {},
            }
        )
    game.cur_events_list.append(
        Single_Event(
            text,
            ["misc", "health"] if "wound" in text else ["misc"],
            [c.ID for c in cats],
        )
    )


def dfr_wound(cat, game):
    if cat.dead:
        dfr_history(cat)["brook_spirit_battle_wounds"] = {
            "moon": int(game.clan.age),
            "severity": "severe",
            "source": "dark_forest_encounter",
        }
    else:
        cat.get_injured(
            "broken bone", event_triggered=True, lethal=False, severity="severe"
        )


def dfr_resolve(game, owner, choice, rng):
    mc = game.clan.your_cat
    state = dfr_history(mc).get("brook_df_encounter", {})
    plan = state.get("pending")
    if not plan:
        return False

    state.pop("pending")
    state["last_resolved"] = int(game.clan.age)
    star = owner.fetch_cat(plan["star"])
    attackers = [owner.fetch_cat(i) for i in plan["attackers"]]
    attackers = [c for c in attackers if dfr_present(c) and c is not mc]
    from scripts.cat.enums import CatGroup

    if (
        not dfr_present(mc)
        or not star
        or not star.dead
        or star.status.group != CatGroup.STARCLAN
        or dfr_history(star).get("brook_soul_lost")
        or not attackers
    ):
        dfr_notice(
            game,
            [mc],
            "The clearing is empty when you reach it; the spirits have already moved on.",
        )
        return True
    if choice == "decline" and rng.random() < 0.5:
        dfr_notice(
            game,
            [mc],
            "You back away from the clearing before either side notices you. You do not learn how the confrontation ends.",
        )
        return True
    participating = choice == "proceed"
    side = attackers + ([mc] if participating else [])
    dark = sum(dfr_strength(c) for c in side)
    light = dfr_strength(star)
    chance = max(0.06, min(0.94, light / (light + dark)))
    star_wins = rng.random() < chance
    losers = side if star_wins else [star]
    winners = [star] if star_wins else side
    outcomes = []
    lost = []
    for loser in losers:
        if loser is mc:
            dfr_wound(mc, game)
            outcomes.append("You escape with a severe wound.")
            continue
        victor = max(winners, key=dfr_strength)
        lethal = max(
            0.04,
            min(
                0.32,
                0.04
                + 0.22
                * dfr_strength(victor)
                / (dfr_strength(victor) + dfr_strength(loser))
                + 0.02
                * sum(
                    1
                    for s in ("primary", "secondary")
                    if str(
                        getattr(
                            getattr(getattr(victor, "skills", None), s, None),
                            "path",
                            "",
                        )
                    ).endswith("FIGHTER")
                ),
            ),
        )
        if rng.random() < lethal:
            if loser.dead:
                from .encounters import soul_loss as dfr_soul_loss

                dfr_soul_loss(
                    loser,
                    victor,
                    owner,
                    game,
                    CatGroup.UNKNOWN_RESIDENCE_ID,
                    lambda *args: None,
                )
                outcomes.append(
                    str(loser.name)
                    + "'s spirit is destroyed and moves to Unknown Residence."
                )
            else:
                from .encounters import living_loss

                outcomes.append(living_loss(loser, victor, game))
            lost.append(str(loser.ID))
        else:
            dfr_wound(loser, game)
            outcomes.append(str(loser.name) + " escapes severely wounded.")
    if participating and not star_wins and rng.random() < 0.15:
        dfr_wound(mc, game)
        outcomes.append("You escape with a severe wound.")
    from .encounters import replace_guides as dfr_replace_guides

    dfr_replace_guides(
        owner, game, CatGroup.DARK_FOREST, CatGroup.STARCLAN, lambda *args: None
    )
    text = (
        (
            "You join the Dark Forest cats in their attack. "
            if participating
            else "You hide behind a fallen tree and witness the fight. "
        )
        + (
            "The StarClan cat fights back and overpowers the attackers. "
            if star_wins
            else "The attackers overwhelm the StarClan cat despite their resistance. "
        )
        + " ".join(outcomes)
    )
    dfr_notice(
        game,
        [mc, star] + attackers,
        text,
        details={
            "choice": choice,
            "star_wins": star_wins,
            "star_win_chance": chance,
            "soul_or_life_lost": lost,
            "mc_survived": True,
        },
    )
    state["outcome"] = text
    return True
