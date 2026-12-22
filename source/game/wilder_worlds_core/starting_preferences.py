from copy import deepcopy
from .relationship_options import ENABLED, MULTIPLIER, STRENGTHS

FIELD = "_ww_starting_play_preferences"


def defaults():
    return {ENABLED: False, MULTIPLIER: 2}


def checked(value):
    if (
        not isinstance(value, dict)
        or set(value) != {ENABLED, MULTIPLIER}
        or type(value[ENABLED]) is not bool
        or type(value[MULTIPLIER]) is not int
        or value[MULTIPLIER] not in STRENGTHS
    ):
        raise ValueError("Choose a supported starting relationship setting.")
    return deepcopy(value)


def bind(clan, value):
    setattr(clan, FIELD, checked(value))


def apply(clan, set_setting=None):
    value = getattr(clan, FIELD, None)
    if value is None:
        return False
    value = checked(value)
    if set_setting is None:
        from scripts.clan_package.settings import set_clan_setting

        set_setting = set_clan_setting
    for key, setting in value.items():
        set_setting(key, setting)
    delattr(clan, FIELD)
    return True


def additional(game):
    runtime = getattr(game, "_wilder_worlds_runtime", None)
    capability = "colors-of-the-clans.starting-options"
    return (
        runtime.get(capability)()
        if runtime is not None and capability in runtime.capabilities
        else []
    )
