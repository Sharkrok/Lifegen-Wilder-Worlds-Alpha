SEASONAL = "seasonal gatherings"
QUEUE = "lead_den_clan_event"
ACTIONS = frozenset(("befriend", "provoke"))


def register_ui(display, setting_lists):

    previous = display["clan"]["general"].pop("auto gathering", False)
    display["clan"]["relation"].setdefault("auto gathering", previous)
    setting_lists.setdefault("auto gathering", [False, True])
    display["clan"]["relation"].setdefault(SEASONAL, False)
    setting_lists.setdefault(SEASONAL, [False, True])
    import i18n

    i18n.add_translation("settings." + SEASONAL, "Gather once a season", locale="en")
    i18n.add_translation(
        "settings." + SEASONAL + "_tooltip",
        "Hold a Gathering at the end of each season (every three moons). "
        "Turn this off to gather every moon. A visit already underway will continue.",
        locale="en",
    )

    i18n.add_translation("settings.auto gathering", "Auto-Gathering", locale="en")
    i18n.add_translation(
        "settings.auto gathering_tooltip",
        "Attend selected Gatherings automatically, with choices guided by your character’s personality. "
        "Reports still appear in Events. Hearings that need your decision remain manual.",
        locale="en",
    )


def gathering_choice(value):
    if (
        isinstance(value, dict)
        and not {"schema", "version"} & value.keys()
        and isinstance(value.get("interaction_type"), str)
        and value["interaction_type"] in ACTIONS
        and isinstance(value.get("other_clan"), str)
        and value["other_clan"]
    ):
        return value
    return None


def restore_den_choice(settings, saved):
    if selected() and (choice := gathering_choice(saved.get(QUEUE))) is not None:
        settings[QUEUE] = choice


def selected():
    from scripts.game_structure import game

    return "echoes-of-the-clans" in getattr(game, "_wilder_worlds_build", {}).get(
        "expansions", []
    )


def defaults(settings):
    if selected():
        settings.setdefault("auto gathering", False)
        settings.setdefault(SEASONAL, False)


def validate(settings):
    if selected() and any(
        type(settings.get(key, False)) is not bool for key in ("auto gathering", SEASONAL)
    ):
        raise ValueError("The saved Gathering preference needs a boolean choice")


def added_manual_preference(path, save_id, key, value):

    return (
        path == save_id + "/clan_settings.json"
        and key in ("auto gathering", SEASONAL)
        and value is False
        and selected()
    )
