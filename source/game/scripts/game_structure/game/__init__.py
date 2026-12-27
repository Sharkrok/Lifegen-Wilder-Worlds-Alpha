from typing import Optional, TYPE_CHECKING, Any
import pygame
import ujson
from scripts.event_class import Single_Event
from scripts.housekeeping.datadir import get_save_dir
from scripts.game_structure import constants
from scripts.game_structure.screen_settings import toggle_fullscreen
from . import save_load, settings, switches
from .save_load import safe_save
from .settings import game_setting_get
from .switches import switch_get_value, Switch
from ...screens.enums import GameScreen
from ...cat.enums import CatGroup
pygame.init()
if TYPE_CHECKING:
    from scripts.clan import Clan, Afterlife
event_editing = False
max_name_length = 10
mediated = []  # Keep track of which couples have been mediated this moon.
just_died = []  # keeps track of which cats died this moon via die()
# LG
told_story = []  # keeps track of who has been told a story by the elders this moon
# ---
dead_cats_to_grieve = []
# keeps track of the cats who died and need a clan grieving message
cur_events_list = []
ceremony_events_list = []
birth_death_events_list = []
relation_events_list = []
health_events_list = []
other_clans_events_list = []
misc_events_list = []
herb_events_list = []
freshkill_event_list = []
# Keeping track of various last screen for various purposes
last_screen_forupdate = GameScreen.START
last_screen_forProfile = GameScreen.LIST
last_list_forProfile = None
choose_cats = {}
"cat_buttons = {\n    'cat0': None,\n    'cat1': None,\n    'cat2': None,\n    'cat3': None,\n    'cat4': None,\n    'cat5': None,\n    'cat6': None,\n    'cat7': None,\n    'cat8': None,\n    'cat9': None,\n    'cat10': None,\n    'cat11': None\n}"
patrol_cats = {}
updated_afterlife_cats = set()
patrolled = []
# LG
dated_cats = []
# ---
# LG
used_group_IDs: dict = {CatGroup.PLAYER_CLAN_ID: CatGroup.PLAYER_CLAN, CatGroup.STARCLAN_ID: CatGroup.STARCLAN, CatGroup.UNKNOWN_RESIDENCE_ID: CatGroup.UNKNOWN_RESIDENCE, CatGroup.DARK_FOREST_ID: CatGroup.DARK_FOREST, CatGroup.ROGUE_GROUP_ID: CatGroup.ROGUE_GROUP, CatGroup.LONER_GROUP_ID: CatGroup.LONER_GROUP, CatGroup.HOUSEHOLD_ID: CatGroup.HOUSEHOLD}
'Int IDs already in use. Key is the group ID, value is the group type.'
# store changing parts of the game that the user can toggle with buttons
all_screens = {}
debug_settings = {'showcoords': False, 'showbounds': False, 'visualdebugmode': False, 'showfps': False}
# CLAN
clan: Optional['Clan'] = None
starclan: Optional['Afterlife'] = None
dark_forest: Optional['Afterlife'] = None
cat_class = None
rpc = None
is_close_menu_open = False
current_screen = GameScreen.START
clicked = False
keyspressed = []
switch_screens = False
'\nTo give us the deprecation warnings/errors\n'

def __getattr__(attr):
    import warnings
    if attr == 'config':
        warnings.warn('Use constants.CONFIG instead', DeprecationWarning, 2)
        return constants.CONFIG
    elif attr == 'switches':
        # unfortunately there's no way to let this one fix itself, so we have to CTD.
        warnings.warn('Use get_switch(), set_switch(), or helpers instead', DeprecationWarning, 2)
        raise Exception('game.switches has been deprecated; use get_switch(), set_switch(), or helpers instead. Unrecoverable.')
    elif attr == 'settings':
        warnings.warn('Use get_game_setting() and set_game_setting() or helpers instead. WILL CRASH if you try and use this anyway.', DeprecationWarning, 2)
        raise Exception('game.settings has been deprecated, use get_game_setting() and set_game_setting() or helpers instead. Unrecoverable.')
    else:
        raise AttributeError(f"module '{__name__}' object has no attribute '{attr}'")
'\nDEPRECATED: use constants.CONFIG instead\n'
config: Any
'\nDEPRECATED: use get_switch(), set_switch(), or helpers instead - WILL CRASH if you try and use this anyway\n'
switches: Any
'\nDEPRECATED: use get_game_setting() and set_game_setting() or helpers instead.\nWILL CRASH if you try and use this anyway.\n'
settings: Any

def update_game():
    global current_screen, switch_screens, clicked, keyspressed
    from integration.quarter_moon.acute_boundary import settle
    import sys
    settle(sys.modules[__name__])
    if current_screen != switch_get_value(Switch.cur_screen):
        from scripts.game_structure import game
        from expansions.interwoven_fates.mate_picker import leaving_screen
        leaving_screen(game, GameScreen.CHOOSE_MATE)
        current_screen = switch_get_value(Switch.cur_screen)
        switch_screens = True
    clicked = False
    keyspressed = []

def save_events():
    """
    Save current events list to events.json
    """
    from expansions.echoes_and_embers.vengeance_weekly import ensure_idle as _ww_vengeance_idle
    from scripts.game_structure import game as _ww_vengeance_game
    _ww_vengeance_idle(_ww_vengeance_game)
    from expansions.echoes_and_embers.encounters import ensure as _ww_embers_encounter_check
    from scripts.game_structure import game as _ww_embers_game
    _ww_embers_encounter_check(_ww_embers_game)
    from pathlib import Path
    from wilder_worlds_core.event_records import prepare, ARCHIVE
    folder = Path(get_save_dir()) / clan.name
    events_list, archive = prepare(folder, cur_events_list, clan, field_review=_ww_event_review(__import__('sys').modules[__name__]))
    if archive is not None:
        safe_save(str(folder / ARCHIVE), archive)
    safe_save(str(folder / 'events.json'), events_list)
    from integration.core_features.journal import save as save_journal
    save_journal(__import__('sys').modules[__name__])

def add_faded_offspring_to_faded_cat(parent, offspring):
    """In order to siblings to work correctly, and not to lose relation info on fading, we have to keep track of
    both active and faded cat's faded offpsring. This will add a faded offspring to a faded parents file.
    """
    global clan
    path = f'{get_save_dir()}/{clan.name}/faded_cats/{parent}.json'
    try:
        with open(path, 'r', encoding='utf-8') as read_file:
            cat_info = ujson.loads(read_file.read())
    except:
        print('ERROR: loading faded cat')
        return False
    cat_info.setdefault('faded_offspring', []).append(offspring)
    safe_save(path, cat_info)
    return True

def load_events():
    """
    Load events from events.json and place into game.cur_events_list.
    """
    global clan
    from pathlib import Path
    from wilder_worlds_core.event_records import read_rows, loaded
    folder = Path(get_save_dir()) / clan.name
    events_list = read_rows(folder)
    objects = [Single_Event.from_dict(row, cat_class) for row in events_list]
    loaded(folder, events_list, objects, clan, field_review=_ww_event_review(__import__('sys').modules[__name__]))
    cur_events_list[:] = [event for event in objects if event is not None]
    from integration.core_features.journal import activate
    activate(__import__('sys').modules[__name__])
    from scripts.cat.cats import Cat
    from wilder_worlds_core.relationship_options import initialize_population
    initialize_population(clan, Cat.all_cats, clan._ww_journal)
    from wilder_worlds_core.injury_history import restore_punishments
    restore_punishments(Cat, clan.age)

def get_config_value(*args, war_subject=None):
    """Fetches a value from the config dictionary. Pass each key as a
    separate argument, in the same order you would access the dictionary.
    This function will apply war modifiers if the clan is currently at war."""
    global clan
    war_effected = {('death_related', 'leader_death_chance'): ('death_related', 'war_death_modifier_leader'), ('death_related', 'classic_death_chance'): ('death_related', 'war_death_modifier'), ('death_related', 'expanded_death_chance'): ('death_related', 'war_death_modifier'), ('death_related', 'cruel season_death_chance'): ('death_related', 'war_death_modifier'), ('condition_related', 'classic_injury_chance'): ('condition_related', 'war_injury_modifier'), ('condition_related', 'expanded_injury_chance'): ('condition_related', 'war_injury_modifier'), ('condition_related', 'cruel season_injury_chance'): ('condition_related', 'war_injury_modifier')}
    # Get Value
    config_value = constants.CONFIG
    for key in args:
        config_value = config_value[key]
    # Apply war if needed
    if clan is not None and args in war_effected:
        from wilder_worlds_core.clan_wars import FOUNDING_GROUP, active
        from wilder_worlds_core.hearing_jurisdiction import current_group
        group = FOUNDING_GROUP if war_subject is None else current_group(war_subject, clan)
        war = active(clan, group, native_trend=switch_get_value(Switch.war_rel_change_type))
        # if the war was positively affected this moon, we don't apply war modifier
        # this way we only see increased death/injury when the war is going badly or is neutral
        if war is not None and war.trend != 'rel_up':
            # Grabs the modifier
            mod = constants.CONFIG
            for key in war_effected[args]:
                mod = mod[key]
            config_value -= mod
    return config_value

def get_free_group_ID(group_type: CatGroup) -> str:
    """
    Find the next free group ID, adds it to the used_group_ID dict, and then returns the ID.
    :param group_type: The CatGroup that the new group will be considered.
    """
    new_ID = str(int(list(used_group_IDs.keys())[-1]) + 1)
    used_group_IDs.update({new_ID: group_type})
    return new_ID

def reset_used_group_IDs():
    for ID, group_type in used_group_IDs.copy().items():
        # LG
        if group_type not in (CatGroup.PLAYER_CLAN, CatGroup.STARCLAN, CatGroup.DARK_FOREST, CatGroup.UNKNOWN_RESIDENCE, CatGroup.ROGUE_GROUP, CatGroup.LONER_GROUP, CatGroup.HOUSEHOLD):
            used_group_IDs.pop(ID)
pygame.display.set_icon(pygame.image.load("resources/images/icon.png"))
pygame.display.set_caption('Lifegen Wilder Worlds')
toggle_fullscreen(fullscreen=game_setting_get('fullscreen'), show_confirm_dialog=False, ingame_switch=False)
from integration.clean_bootstrap import install as _ww_install
_ww_install(__import__('sys').modules[__name__], selected=['beyond-the-borders', 'interwoven-fates', 'echoes-of-the-clans', 'a-thousand-moons', 'the-warriors-path', 'echoes-and-embers', 'beneath-silverpelt'])
from integration.quarter_moon.production import install_game as _ww_core_weekly_game
_ww_core_weekly_game(__import__('sys').modules[__name__], {'schema': 1, 'mode': 'weekly', 'revision': 'Core-private-weekly-20261026', 'legacy_proof_sha256': '97cdc7ab7fecf24d4c2b051f2ca344478a0f9f562ef7eae594deeec6c657846f', 'excluded_inventory_items': [8, 9]})
from wilder_worlds_core.event_records import review_for_game as _ww_event_review
