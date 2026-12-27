from .hearing_jurisdiction import current_group, member


def back_screen(screen, game):
    from scripts.screens.enums import GameScreen

    dens = (GameScreen.LEADER_DEN, GameScreen.WARRIOR_DEN, GameScreen.MED_DEN)
    previous = game.last_screen_forupdate
    # Visiting another den replaces the shared previous-screen field. Returning
    # to that den would make its Back button send the player straight here again.
    if (previous is None or previous == screen.name or previous in dens
            or previous == GameScreen.PROFILE and game.last_screen_forProfile in dens):
        return GameScreen.CAMP
    return previous


def profile_den(cat, game):
    if not member(cat, current_group(game.clan.your_cat, game.clan)):
        return None
    from .medical_care import patient_tab
    from .services import physically_in_camp

    if patient_tab(cat) == "in_den" and physically_in_camp(game, cat):
        return "med_den"
    if cat.status.rank.is_any_medicine_rank():
        return "med_den"
    if cat.status.is_leader:
        return "leader_den"
    if str(cat.status.rank) in ("warrior", "deputy", "apprentice"):
        return "warriors_den"
    if getattr(cat, "in_camp", False) and str(cat.status.rank) not in ("mediator", "mediator apprentice"):
        return "camp_location"
    return None


def open_profile_den(screen, game, button):
    from scripts.screens.enums import GameScreen

    key = profile_den(screen.the_cat, game)
    if key is None or button is not screen.profile_elements.get(key):
        return
    destination = {
        "med_den": GameScreen.MED_DEN,
        "leader_den": GameScreen.LEADER_DEN,
        "warriors_den": GameScreen.WARRIOR_DEN,
        "camp_location": GameScreen.CAMP,
    }[key]
    roster_group = game.last_list_forProfile
    screen.change_screen(destination)
    if game.last_screen_forProfile == GameScreen.LIST:
        game.last_list_forProfile = roster_group


def remember_profile_visit(screen, game):
    from scripts.game_structure.game.switches import Switch, switch_get_value

    player = game.clan.your_cat
    screen._ww_den_profile_visit = (
        game.clan,
        player,
        player.status.group_ID,
        game.last_screen_forupdate,
        game.last_screen_forProfile,
        game.last_list_forProfile,
        switch_get_value(Switch.cat),
    )
    game.last_screen_forProfile = screen.name


def restore_profile_visit(screen, game):
    from scripts.game_structure.game.switches import Switch, switch_set_value
    from scripts.screens.enums import GameScreen

    previous = screen.__dict__.pop("_ww_den_profile_visit", None)
    if (
        previous is None
        or game.last_screen_forupdate != GameScreen.PROFILE
        or game.last_screen_forProfile != screen.name
    ):
        return False
    clan, player, group, origin, profile_origin, roster_group, cat_id = previous
    if (
        game.clan is not clan
        or clan.your_cat is not player
        or player.status.group_ID != group
    ):
        return False
    game.last_screen_forupdate = origin
    game.last_screen_forProfile = profile_origin
    if origin == GameScreen.PROFILE:
        game.last_list_forProfile = roster_group
        switch_set_value(Switch.cat, cat_id)
    return True
