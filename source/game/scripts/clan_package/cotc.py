from scripts.game_structure import game

def get_warring_clan():
    """
    returns enemy clan if a war is currently ongoing
    """
    return _ww_clan_wars.native_opponent(game.clan)

def get_other_clan(clan_name):
    """
    returns the clan object of given clan name
    """
    for clan in game.clan.all_other_clans:
        if clan.name == clan_name:
            return clan

def change_clan_relations(other_clan, difference):
    """
    will change the Clan's relation with other clans according to the difference parameter.
    """
    other_clan = other_clan
    y = game.clan.all_other_clans.index(other_clan)
    clan_relations = int(game.clan.all_other_clans[y].relations)
    clan_relations += difference
    if clan_relations > 30:
        clan_relations = 30
    elif clan_relations < 0:
        clan_relations = 0
    game.clan.all_other_clans[y].relations = clan_relations

def change_clan_reputation(difference):
    """
    will change the Clan's reputation with outsider cats according to the difference parameter.
    """
    game.clan.reputation += difference
    if game.clan.reputation < 0:
        game.clan.reputation = 0
    elif game.clan.reputation > 100:
        game.clan.reputation = 100
from wilder_worlds_core import clan_wars as _ww_clan_wars
