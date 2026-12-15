PATROL_CONTROL = "mc patrol permissions"


def register(display):
    import i18n

    display["clan"]["role"].setdefault(PATROL_CONTROL, False)
    i18n.add_translation(
        "settings." + PATROL_CONTROL, "MC has deputy/leader patrol permissions", locale="en"
    )
    i18n.add_translation(
        "settings." + PATROL_CONTROL + "_tooltip",
        "Send other cats out from Patrols, even as a kit. Your own duties still come first. "
        "Free warriors patrol at the end of the week.",
        locale="en",
    )


def manual_patrols():
    try:
        from scripts.clan_package.settings import get_clan_setting
    except ImportError:
        return False
    return get_clan_setting(PATROL_CONTROL, default=False) is True
