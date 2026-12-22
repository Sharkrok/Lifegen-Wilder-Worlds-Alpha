SUPPORTED_LOCALES = {"en"}
ENGLISH = {
    "weekly_flea_care": "m_c receives flea treatment and fresh bedding.",
    "weeks_elapsed": {"one": "1 week", "many": "%{count} weeks"},
    "weekly_age_suffix": ", %{weeks}",
    "weekly_calendar": "%{season} | %{age}%{fraction}",
    "weekly_player_age": "Your age: %{age}%{fraction}",
    "weekly_permanent_elapsed": "has had this condition for %{weeks}",
    "acute_recovery_caption": "%{condition} recovery",
    "weekly_turn_button": "Advance One Week",
    "weekly_no_events": "Nothing interesting happened this week.",
    "weekly_mediator_cant_work": "This mediator can't work this week. ",
    "weekly_mediator_worked": "This mediator has already worked this week. ",
    "weekly_pair_mediated": "This pair has already been mediated this week. ",
    "weekly_patrol_small_harvest": "The harvest counts toward the next full bundle.",
}


def require_supported():
    import i18n

    locale = i18n.config.get("locale")
    if locale not in SUPPORTED_LOCALES:
        raise ValueError(
            "Weekly dialogue and units have not been reviewed for locale: "
            + str(locale)
        )
