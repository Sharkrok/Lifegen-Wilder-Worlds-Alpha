def brook_dw_soul_loss(spirit, killer, owner, game, unknown_group, record):
    if spirit.history.beginning is None:
        spirit.history.beginning = {}
    spirit.history.beginning["brook_soul_lost"] = {
        "moon": game.clan.age,
        "killer_id": killer.ID,
        "previous_group": str(spirit.status.group_ID),
    }
    spirit.history.beginning["brook_dark_commander"] = False
    spirit.history.beginning["brook_dark_deputy"] = False
    spirit.joined_df = False
    spirit.graduated_df = False
    spirit.prevent_fading = True
    spirit.df_mentor = None
    spirit.df_apprentices = []
    for cat in owner.all_cats_list:
        cat.df_apprentices[:] = [i for i in cat.df_apprentices if i != spirit.ID]
        if cat.df_mentor == spirit.ID:
            cat.df_mentor = None
    for name in ("starclan", "dark_forest"):
        realm = getattr(game, name, None)
        if realm and spirit.ID in realm.influencing_cats:
            realm.adjust_facets_by_cat(spirit, do_removal=True)
    spirit.status.add_to_group(unknown_group)
    text = f"{spirit.name}'s spirit was destroyed by {killer.name} in the Dark Forest battle. Their soul is lost; only memories and their life history remain."
    spirit.history.add_death(text, other_cat=killer)
    record(
        [spirit, killer],
        game.clan.age,
        game.clan.name,
        "dark_forest_soul_lost",
        text,
        {
            "soul_lost": True,
            "archive_group": "Unknown Residence",
            "can_mentor": False,
            "can_lead": False,
        },
    )
    return text


def brook_dw_guides(owner, game, dark_group, star_group, record):

    for attr, group, group_id in (
        ("demon", dark_group, "4"),
        ("instructor", star_group, "2"),
    ):
        old = getattr(game.clan, attr, None)
        if old is None or not (old.history.beginning or {}).get("brook_soul_lost"):
            continue
        choices = [
            c
            for c in owner.all_cats_list
            if c.dead
            and not getattr(c, "faded", False)
            and c.status.group == group
            and not (c.history.beginning or {}).get("brook_soul_lost")
        ]
        replacement = max(choices, key=lambda c: float(c.experience), default=None)
        if replacement is None:
            from scripts.cat.enums import CatRank

            replacement = owner(
                status_dict={"rank": CatRank.WARRIOR, "group_ID": group_id}, moons=80
            )
            game.clan.add_cat(replacement)
        setattr(game.clan, attr, replacement)
        record(
            [old, replacement],
            game.clan.age,
            game.clan.name,
            "afterlife_guide_replaced",
            f"{replacement.name} takes over as afterlife guide after {old.name}'s soul was lost.",
            {
                "guide_role": attr,
                "previous_guide_id": old.ID,
                "replacement_id": replacement.ID,
            },
        )
