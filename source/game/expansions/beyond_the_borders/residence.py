REALM_PATROL_TAGS = {
    "starclan": "sc_lifegen",
    "dark_forest": "df_lifegen",
    "unknown_residence": "ur_lifegen",
}
OUTSIDE = frozenset(("rogue_group", "loner_group", "household", ""))


def history_only(cat):
    if getattr(cat, "faded", False):
        return True
    if not cat.dead:
        return False

    data = getattr(getattr(cat, "history", None), "beginning", None) or {}
    return isinstance(data, dict) and bool(
        data.get("brook_soul_lost") or data.get("brook_spirit_residence") == "faded"
    )


def independent(residence):
    return (
        residence.get("kind") == "outside"
        and "group" in residence
        and residence["group"] is None
        and residence.get("group_type") == ""
    )


def meeting_clans(residence, cat):

    return [
        key
        for key in residence["nearby"]
        if key not in residence["exiled"]
        and cat.status.is_near(key)
        and not cat.status.is_exiled(key)
    ]


def read(owner, game):
    player = game.clan.your_cat
    if (
        player is None
        or not isinstance(getattr(player, "ID", None), str)
        or owner.all_cats.get(player.ID) is not player
        or history_only(player)
    ):
        raise ValueError(
            "The current player residence needs a registered, unfaded cat."
        )
    group = player.status.group
    identifier = player.status.group_ID
    if identifier is not None and (not isinstance(identifier, str) or not identifier):
        raise ValueError("The player residence group identity needs review.")
    if group:
        if game.used_group_IDs.get(identifier) != group:
            raise ValueError("The player residence group registry changed.")
    elif identifier is not None:
        raise ValueError("The player residence group is unknown.")
    if group in REALM_PATROL_TAGS:
        if not player.dead:
            raise ValueError("A living player cannot use an afterlife residence.")
        kind = "realm"
    elif player.dead:
        raise ValueError("The dead player needs an actual afterlife residence.")
    elif group == "player_clan":
        if identifier != "1":
            raise ValueError("The home Clan identity needs review.")
        kind = "home"
    elif group == "other_clan":
        matches = [
            clan
            for clan in game.clan.all_other_clans
            if str(clan.group_ID) == identifier
        ]
        if len(matches) != 1:
            raise ValueError("The player needs a unique current neighboring Clan.")
        kind = "foreign"
    elif group in OUTSIDE and player.status.is_outsider:
        kind = "outside"
    else:
        raise ValueError("The player residence type needs review.")

    groups = ["1"] + [str(clan.group_ID) for clan in game.clan.all_other_clans]
    if len(set(groups)) != len(groups):
        raise ValueError("Residence geography needs unique Clan identities.")
    nearby = [key for key in groups if player.status.is_near(key)]
    exiled = [key for key in groups if player.status.is_exiled(key)]
    return dict(
        player=player.ID,
        kind=kind,
        group=identifier,
        group_type=str(group),
        nearby=nearby,
        exiled=exiled,
    )
