from functools import wraps
import json
from pathlib import Path

SETTING = "auto trial"


def resolve(saved, cats):

    if not isinstance(saved, dict):
        raise ValueError("Saved Clan settings need review")
    if SETTING in saved:
        if type(saved[SETTING]) is not bool:
            raise ValueError("Saved Auto-trial setting must be a boolean")
        return saved[SETTING]
    preferences = []
    for cat in cats:
        beginning = cat.history.beginning
        if beginning is None:
            continue
        if not isinstance(beginning, dict):
            raise ValueError("Saved applicant history needs review")
        pairs = beginning.get("brook_cross_pairs", {})
        if not isinstance(pairs, dict):
            raise ValueError("Saved joining-trial preferences need review")
        active = False
        for pair in pairs.values():
            if not isinstance(pair, dict):
                raise ValueError("Saved joining-trial record needs review")
            trial = pair.get("trials")
            if pair.get("stage") == "ended" or trial is None:
                continue
            if not isinstance(trial, dict):
                raise ValueError("Saved joining-trial plan needs review")
            if not trial.get("complete") and str(trial.get("incoming_id")) == str(
                cat.ID
            ):
                active = True
        if active and "brook_auto_trial" in beginning:
            value = beginning["brook_auto_trial"]
            if type(value) is not bool:
                raise ValueError(
                    "Saved applicant Auto-trial preference must be a boolean"
                )
            preferences.append(value)
    return all(preferences)


def _object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate saved Clan setting needs review")
        value[key] = item
    return value


def install():
    from scripts.game_structure.constants import DISPLAY_SETTINGS
    from scripts.clan_package import settings
    from scripts.clan_package.settings import clan_settings as owner

    if getattr(owner, "_ww_trial_setting_installed", False):
        return
    DISPLAY_SETTINGS["clan"]["relation"].setdefault(SETTING, True)
    owner.clan_settings.setdefault(SETTING, True)
    owner.setting_lists.setdefault(SETTING, [True, False])
    import i18n

    i18n.add_translation("settings." + SETTING, "Auto-trial", locale="en")
    i18n.add_translation(
        "settings." + SETTING + "_tooltip",
        "Automatically attempt an available joining trial on a later moon. Turn this off to choose each attempt yourself.",
        locale="en",
    )
    original = owner.load_clan_settings

    @wraps(original)
    def load():
        from scripts.game_structure import game
        from scripts.cat.cats import Cat
        from scripts.game_structure.game.switches import Switch, switch_get_value
        from scripts.housekeeping.datadir import get_save_dir
        from .native import available

        if not available(game):
            return original()
        clans = switch_get_value(Switch.clan_list)
        if (
            not clans
            or not getattr(game, "clan", None)
            or str(game.clan.name) != clans[0]
        ):
            raise ValueError("The active Clan changed before trial settings loaded")
        path = Path(get_save_dir()) / clans[0] / "clan_settings.json"
        saved = (
            json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_object)
            if path.is_file()
            else {}
        )
        value = resolve(saved, Cat.all_cats.values())
        result = original()
        owner.set_clan_setting(SETTING, value)
        if SETTING not in saved:
            owner.save_clan_settings()
        game.clan._ww_trial_settings_migrated = True
        return result

    owner.load_clan_settings = settings.load_clan_settings = load
    owner._ww_trial_setting_installed = True
