from expansions.echoes_of_the_clans import settings as _ww_echoes_settings
from wilder_worlds_core.settings_records import preserve, merged
_preserved_clan_settings = {}
_preserved_settings_clan = None
import os
from pathlib import Path
import ujson
from scripts.game_structure.game.save_load import safe_save
from scripts.game_structure.game.switches import Switch, switch_get_value
from scripts.housekeeping.datadir import get_save_dir
from ...game_structure.constants import DISPLAY_SETTINGS
from wilder_worlds_core import relationship_options as _ww_relationship_options
_ww_relationship_options.register(DISPLAY_SETTINGS)
from wilder_worlds_core import play_options as _ww_play_options
_ww_play_options.register(DISPLAY_SETTINGS)

def load_clan_settings():
    global _preserved_clan_settings, _preserved_settings_clan
    reset_loaded_clan_settings()
    _preserved_settings_clan = switch_get_value(Switch.clan_list)[0]
    if os.path.exists(get_save_dir() + f'/{switch_get_value(Switch.clan_list)[0]}/clan_settings.json'):
        with open(get_save_dir() + f'/{switch_get_value(Switch.clan_list)[0]}/clan_settings.json', 'r', encoding='utf-8') as write_file:
            _load_settings = ujson.loads(write_file.read())
        # creating a copy that we can iterate through while modifying the original dict
        _load_copy = _load_settings.copy()
        for key, value in _load_copy.items():
            # modifying outdated keys to utilize updated keys
            if key in _old_save_conversion:
                _load_settings[_old_save_conversion[key]] = value
                _load_settings.pop(key)
        # convert old clan focus saved settings into plain bools
        for key in clan_settings:
            if isinstance(_load_settings.get(key), list):
                _load_settings[key] = _load_copy.get(key.replace('_', ' '))[2]
        _preserved_clan_settings = preserve(_load_settings, clan_settings)
        # loading settings from converted dict
        for key, value in _load_settings.items():
            if key in clan_settings:
                clan_settings[key] = value
        _ww_echoes_settings.restore_den_choice(clan_settings, _load_settings)
    _ww_echoes_settings.validate(clan_settings)
    _ww_relationship_options.validate(clan_settings)
    from wilder_worlds_core import cosmetic_inventory as _ww_wardrobe_catalogue
    _ww_wardrobe_catalogue.reconcile_clan(bool(clan_settings.get('all accessories')))

# if settings files does not exist, default has been loaded by __init__
def save_clan_settings():
    target = switch_get_value(Switch.clan_name)
    if _preserved_clan_settings and _preserved_settings_clan != target:
        raise ValueError("Reload this Clan's settings before saving; the retained settings belong to another Clan.")
    path = Path(get_save_dir()) / target / 'clan_settings.json'
    retained = _preserved_clan_settings if _preserved_settings_clan == target else {}
    if path.is_file():
        raw = ujson.loads(path.read_text(encoding='utf-8'))
        for old, new in _old_save_conversion.items():
            if old in raw:
                raw[new] = raw.pop(old)
        retained = preserve(raw, clan_settings)
    safe_save(path, merged(clan_settings, retained))

def get_clan_setting(name: str, *, default=None):
    return clan_settings.get(name, default)

def set_clan_setting(name: str, value):
    if name in _clan_settings['other'].keys():
        raise ValueError(f"Use switch_clan_setting() to change setting '{name}'.")
    clan_settings[name] = value
    if name == 'all accessories':
        from wilder_worlds_core import cosmetic_inventory as _ww_wardrobe_catalogue
        _ww_wardrobe_catalogue.reconcile_clan(bool(clan_settings['all accessories']), mark_changed=True)

def switch_clan_setting(setting_name):
    """Call this function to change a setting given in the parameter by one to the right on it's list"""
    # Give the index that the list is currently at
    list_index = setting_lists[setting_name].index(clan_settings[setting_name])
    list_index = (list_index + 1) % len(setting_lists[setting_name])
    clan_settings[setting_name] = setting_lists[setting_name][list_index]
    if setting_name == 'all accessories':
        from wilder_worlds_core import cosmetic_inventory as _ww_wardrobe_catalogue
        _ww_wardrobe_catalogue.reconcile_clan(bool(clan_settings['all accessories']), mark_changed=True)

def reset_loaded_clan_settings():
    global clan_settings, _preserved_clan_settings, _preserved_settings_clan
    _preserved_clan_settings = {}
    _preserved_settings_clan = None
    clan_settings = {"clan name palette": {}}
    for _setting in all_settings:  # Add all the settings to the settings dictionary
        for setting_name, value in _setting.items():
            clan_settings[setting_name] = value
    for setting, values in _clan_settings['other'].items():
        clan_settings[setting] = values[0]
        setting_lists[setting] = values
    _ww_echoes_settings.defaults(clan_settings)
    _ww_relationship_options.defaults(clan_settings)
# Init Settings
clan_settings = {}
_clan_settings = DISPLAY_SETTINGS['clan']
with open('resources/clansettings_conversion.json', 'r', encoding='utf-8') as conversion_file:
    _old_save_conversion = ujson.loads(conversion_file.read())
all_settings = [_clan_settings['general'], _clan_settings['role'], _clan_settings['relation'], _clan_settings['freshkill_tactics'], _clan_settings['clan_focus']]
setting_lists = {key: [val, not val] if isinstance(val, bool) else [val[2], not val[2]] for category in all_settings for key, val in category.items()}
reset_loaded_clan_settings()

def preserved_clan_setting_fields():
    return frozenset(_preserved_clan_settings)
