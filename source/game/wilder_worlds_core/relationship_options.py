ENABLED = "easier relationships"
MULTIPLIER = "easier relationships multiplier"
STRENGTHS = (2, 3, 5)


def changed():
    from scripts.game_structure.game.switches import Switch, switch_set_value

    switch_set_value(Switch.saved_clan, False)


def register(display):
    display["clan"]["relation"].setdefault(ENABLED, False)
    import i18n

    for key, value in {
        ENABLED: "Easier relationships",
        ENABLED
        + "_tooltip": "Choose 2x, 3x or 5x positive relationship gains using the slider. Negative losses are unchanged. Existing relationships are preserved.",
        "easier_relationships_multiplier": "%{multiplier}×",
    }.items():
        i18n.add_translation("settings." + key, value, locale="en")


def defaults(settings):
    settings.setdefault("ww cat names", {})
    settings.setdefault(ENABLED, False)
    settings.setdefault(MULTIPLIER, 2)


def validate(settings):
    defaults(settings)
    if type(settings[MULTIPLIER]) is not int or settings[MULTIPLIER] not in STRENGTHS:
        settings[MULTIPLIER] = 2
