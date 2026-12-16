PATROL_CONTROL = "mc patrol permissions"
AUTO_TRAIN = "auto train"


def register(display):
    import i18n

    from .clan_colors import ENABLED

    general = display["clan"]["general"]
    if ENABLED not in general:
        settings = {ENABLED: False, **general}
        general.clear()
        general.update(settings)
    i18n.add_translation("settings." + ENABLED, "Clan name colors", locale="en")
    i18n.add_translation(
        "settings." + ENABLED + "_tooltip",
        "Give each Clan its own color in events and on the Cats screen.",
        locale="en",
    )
    display["clan"]["role"].setdefault(PATROL_CONTROL, False)
    display["clan"]["role"].setdefault(AUTO_TRAIN, False)
    i18n.add_translation("settings." + AUTO_TRAIN, "Auto-train", locale="en")
    i18n.add_translation(
        "settings." + AUTO_TRAIN + "_tooltip",
        "Attend assigned lessons when you skip a week or moon. You can still go "
        "yourself before skipping. Assessments are up to you.",
        locale="en",
    )
    i18n.add_translation(
        "settings." + PATROL_CONTROL, "MC has deputy/leader patrol permissions", locale="en"
    )
    i18n.add_translation(
        "settings." + PATROL_CONTROL + "_tooltip",
        "Send other cats out from Patrols, even as a kit. Your own duties still come first. "
        "Free warriors patrol at the end of the week.",
        locale="en",
    )


def auto_train():
    return _enabled(AUTO_TRAIN)


def manual_patrols():
    return _enabled(PATROL_CONTROL)


def _enabled(setting):
    try:
        from scripts.clan_package.settings import get_clan_setting
    except ImportError:
        return False
    return get_clan_setting(setting, default=False) is True
