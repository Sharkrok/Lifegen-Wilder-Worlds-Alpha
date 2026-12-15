KEY = "show_hidden_genes"


def register(display):
    display["game"]["general"].setdefault(KEY, False)
    import i18n

    i18n.add_translation("settings." + KEY, "Show hidden genes", locale="en")
    i18n.add_translation(
        "settings." + KEY + "_tooltip",
        "Display saved hidden alleles and carrier traits in Gene information. Applies to all saves; gene generation stays automatic.",
        locale="en",
    )


def options():
    from scripts.game_structure.game.settings import (
        game_setting_get,
        game_setting_set,
        game_settings_save,
    )

    def change(value):
        if type(value) is not bool:
            raise ValueError("Gene visibility must be on or off.")
        game_setting_set(KEY, value)
        game_settings_save()

    return [
        dict(
            label="Show hidden genes (all saves)",
            description="Gene information is generated automatically. This option reveals hidden alleles and applies to all saves.",
            get=lambda: game_setting_get(KEY, default=False),
            set=change,
        )
    ]
