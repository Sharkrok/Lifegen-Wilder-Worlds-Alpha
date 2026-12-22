"""Player milestone narratives follow the player's own birthday, once."""


def senior_start():
    from scripts.game_structure import constants
    value = constants.CONFIG['cat_ages']['senior'][0]
    if type(value) is not int or value <= 12:
        raise ValueError('Senior milestone requires a reviewed native age table')
    return value


def birthday(game):
    return (not getattr(game,'_ww_weekly_turn_processing',False)
            or game.clan.your_cat.ID in game._ww_weekly_birthdays)


def advance(game,events):
    from scripts.cat.enums import CatRank
    from scripts.game_structure.game.switches import Switch,switch_get_value,switch_append_list_value
    cat=game.clan.your_cat
    if not cat.status.alive_in_your_cat_group or cat.moons<6:return
    due=birthday(game)
    senior=senior_start()
    if cat.status.is_outsider:
        if due and cat.moons in (6,12,senior):events.generate_outsider_age_ceremony()
        return
    if cat.moons==6 and due:
        events.generate_app_ceremony()
    elif cat.status.rank.is_any_apprentice_rank():return
    elif (cat.status.rank in (CatRank.WARRIOR,CatRank.MEDICINE_CAT,CatRank.MEDIATOR,CatRank.QUEEN)
          and not cat.w_done and not cat.status.is_shunned()):
        events.generate_ceremony()
    elif (not getattr(game,'_ww_weekly_loop_enabled',False) and due and cat.moons==senior-1 and cat.status.rank!=CatRank.ELDER
          and cat.status.alive_in_player_clan and not cat.status.is_shunned()):
        if 'retire' not in switch_get_value(Switch.windows_dict):
            switch_append_list_value(Switch.windows_dict,'retire')
    elif (due and cat.moons==senior and cat.status.rank==CatRank.ELDER
          and cat.status.alive_in_player_clan and not cat.status.is_shunned()):
        events.generate_elder_ceremony()
