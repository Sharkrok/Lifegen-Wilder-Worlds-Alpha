"""Retained realm generation functions; original source/provenance kept privately."""


def dfr_history(cat):
    if cat.history.beginning is None:
        cat.history.beginning = {}
    return cat.history.beginning


def dfr_present(cat):
    from scripts.cat.enums import CatGroup

    return bool(
        cat
        and not getattr(cat, "faded", False)
        and not dfr_history(cat).get("brook_soul_lost")
        and (
            (cat.dead and cat.status.group == CatGroup.DARK_FOREST)
            or (not cat.dead and cat.joined_df)
        )
    )


def dfr_join_chance(cat):

    trait = str(cat.personality.trait).lower()
    faith = float(
        cat.get_effective_faith() if hasattr(cat, "get_effective_faith") else cat.faith
    )
    if cat.no_faith or (str(cat.lock_faith) == "starclan" and faith >= 8):
        return 0.0
    value = 0.0015
    value *= (
        2.5
        if trait
        in (
            "ambitious",
            "vengeful",
            "bloodthirsty",
            "cunning",
            "sneaky",
            "cold",
            "manipulative",
        )
        else 0.35
        if trait
        in ("loyal", "righteous", "responsible", "compassionate", "gentle", "faithful")
        else 1
    )
    value *= max(0.15, min(3, 1 - faith * 0.15))
    value *= max(
        0.35,
        min(
            2,
            1
            + (float(getattr(cat.personality, "aggression", 8)) - 8) * 0.06
            + (8 - float(getattr(cat.personality, "lawfulness", 8))) * 0.06,
        ),
    )
    if (cat.history.beginning or {}).get("brook_leader_child", {}).get("dark_hearted"):
        value *= 2
    return min(0.02, value)


def dfr_month(owner, game, rng):
    mc = game.clan.your_cat
    state = dfr_history(mc).setdefault("brook_df_encounter", {})
    if state.get("processed_moon") == int(game.clan.age):
        return
    state["processed_moon"] = int(game.clan.age)
    groups = {"1", *[str(c.group_ID) for c in game.clan.all_other_clans]}
    for cat in owner.all_cats_list:
        if (
            cat is mc
            or cat.dead
            or cat.joined_df
            or cat.moons < 6
            or str(cat.status.group_ID) not in groups
            or getattr(cat, "faded", False)
            or dfr_history(cat).get("brook_soul_lost")
            or cat.not_working()
        ):
            continue
        if rng.random() < dfr_join_chance(cat):
            cat.join_df()
            dfr_history(cat)["brook_df_voluntary_join"] = {
                "moon": int(game.clan.age),
                "group": str(cat.status.group_ID),
            }

            dfr_history(cat).setdefault("brook_df_realm_history", []).append(
                {
                    "moon": int(game.clan.age),
                    "kind": "voluntary_join",
                    "text": str(cat.name) + " chose to train in the Dark Forest.",
                }
            )
    if (
        not dfr_present(mc)
        or (not mc.dead and mc.not_working())
        or state.get("pending")
        or int(game.clan.age) - int(state.get("last_resolved", -100)) < 12
    ):
        return
    if rng.random() >= 1 / 80:
        return
    from scripts.cat.enums import CatGroup

    stars = [
        c
        for c in owner.all_cats_list
        if c.dead
        and c.status.group == CatGroup.STARCLAN
        and c.moons >= 12
        and not getattr(c, "faded", False)
        and not dfr_history(c).get("brook_soul_lost")
    ]
    dark = [
        c
        for c in owner.all_cats_list
        if c is not mc and c.moons >= 12 and dfr_present(c)
    ]
    if not stars or not dark:
        return
    star = rng.choice(stars)
    attackers = rng.sample(dark, min(len(dark), rng.choice([1, 1, 2])))
    reason = rng.choice(
        [
            "followed a familiar cry across the border and lost the path back",
            "strayed beyond the border while searching for a missing apprentice",
            "was drawn off the safe path by a false trail of starlight",
            "entered to guide a lost spirit home, only to be cornered",
        ]
    )
    state["pending"] = {
        "moon": int(game.clan.age),
        "star": str(star.ID),
        "attackers": [str(c.ID) for c in attackers],
        "reason": reason,
    }
