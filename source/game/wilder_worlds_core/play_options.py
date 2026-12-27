HOVER_NAMES = "gathering hover names"
PATROL_CONTROL = "mc patrol permissions"
AUTO_TRAIN = "auto train"
RANDOM_MENTORS = "random mentor assignment"


def register(display):
    import i18n

    from .clan_colors import ENABLED

    display["clan"].setdefault("other", {}).setdefault(AUTOSAVE_PERIOD, list(AUTOSAVE_LABELS))

    general = display["clan"]["general"]
    general.setdefault(HOVER_NAMES, False)
    i18n.add_translation("settings." + HOVER_NAMES, "Hover Names", locale="en")
    i18n.add_translation(
        "settings." + HOVER_NAMES + "_tooltip",
        "Show names and IDs above cats’ thoughts in camp and at Gatherings. Turn off to see just their thoughts.",
        locale="en",
    )
    general.setdefault("broader clan news", False)
    i18n.add_translation("settings.broader clan news", "Broader Clan news", locale="en")
    i18n.add_translation(
        "settings.broader clan news_tooltip",
        "Include everyday scenes from elsewhere in camp in Events. Your cat still only remembers what they witnessed or heard.",
        locale="en",
    )
    if "den labels" not in general or ENABLED not in general:
        settings = {"den labels": True, ENABLED: False, **general}
        general.clear()
        general.update(settings)
    i18n.t("screens.change_gender.heading", locale="en", name="")
    i18n.add_translation(
        "screens.change_gender.demo",
        "“Morning, m_c!”<br>"
        "{PRONOUN/m_c/subject/CAP} {VERB/m_c/are/is} here. I’ll sit with {PRONOUN/m_c/object}.<br>"
        "{PRONOUN/m_c/poss/CAP} nest is warm. That moss is {PRONOUN/m_c/inposs}. "
        "m_c gathered it by {PRONOUN/m_c/self}.<br>"
        "Family terms<br>{PRONOUN/m_c/parent}, {PRONOUN/m_c/sibling}",
        locale="en",
    )
    i18n.add_translation("settings.den labels", "Show den labels", locale="en")
    i18n.add_translation(
        "settings.den labels_tooltip",
        "Show the den buttons in camp. Turn this off for a clear view of camp.",
        locale="en",
    )
    i18n.add_translation("settings." + ENABLED, "Clan name colors", locale="en")
    i18n.add_translation(
        "settings." + ENABLED + "_tooltip",
        "Give each Clan its own color in events and on the Cats screen.",
        locale="en",
    )
    display["clan"]["clan_focus"].setdefault("mentor_practice", False)
    i18n.add_translation("settings.mentor_practice", "Mentor practice", locale="en")
    i18n.add_translation("settings.mentor_practice_tooltip",
                         "Give available NPC apprentices a little supervised practice with their own mentors this week. Player lessons remain under Clan Activities.",
                         locale="en")
    display["clan"]["role"].setdefault(PATROL_CONTROL, False)
    display["clan"]["role"].setdefault(AUTO_TRAIN, False)
    display["clan"]["role"].setdefault(RANDOM_MENTORS, False)
    i18n.add_translation("settings." + RANDOM_MENTORS, "Random mentor assignments", locale="en")
    i18n.add_translation(
        "settings." + RANDOM_MENTORS + "_tooltip",
        "Choose new mentors from all eligible cats. Existing assignments and a leader’s explicit ceremony plans stay in place.",
        locale="en",
    )
    display["clan"]["role"].setdefault("queen role", False)
    i18n.add_translation("settings.queen role", "Allow the Queen role", locale="en")
    i18n.add_translation(
        "settings.queen role_tooltip",
        "Allow cats to train as queens. Parents can care for kits either way. "
        "Cats who already started this path keep it.",
        locale="en",
    )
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


AUTOSAVE_PERIOD = "autosave weeks"
AUTOSAVE_LABELS = {4: "Every 4 weeks", 8: "Every 8 weeks", 20: "Every 5 moons"}


def autosave_period(value):
    return value if type(value) is int and value in AUTOSAVE_LABELS else 4


def autosave_due(moon):
    from scripts.clan_package.settings import get_clan_setting
    from integration.quarter_moon.clock import WEEKS_PER_MOON

    return moon * WEEKS_PER_MOON % autosave_period(get_clan_setting(AUTOSAVE_PERIOD)) == 0


def install_autosave(screen_type):
    import pygame_gui
    from scripts.clan_package.settings import get_clan_setting, switch_clan_setting
    from scripts.ui.scale import ui_scale_value
    from .feature_ui import button

    refresh = screen_type.refresh_checkboxes
    handle = screen_type.handle_event

    def caption():
        return AUTOSAVE_LABELS[autosave_period(get_clan_setting(AUTOSAVE_PERIOD))]

    def draw(screen):
        refresh(screen)
        if "autosave" not in screen.checkboxes:
            return
        label = screen.checkboxes_text["autosave"]
        label.set_text("Autosave")
        label.set_dimensions((ui_scale_value(150), label.relative_rect.height))
        screen.checkboxes["autosave"].set_tooltip("Save automatically at the chosen interval.")
        control = button(
            screen.checkboxes_text["container_" + screen.sub_menu],
            (397, 0, 208, 32), caption(), enabled=get_clan_setting("autosave"),
            tooltip="Click to switch between 4 weeks, 8 weeks and 5 moons.",
        )
        control.set_relative_position((ui_scale_value(397), label.relative_rect.y + ui_scale_value(3)))
        screen.checkboxes_text[AUTOSAVE_PERIOD] = control

    def respond(screen, event):
        control = screen.checkboxes_text.get(AUTOSAVE_PERIOD)
        if (control is not None and event.type == pygame_gui.UI_BUTTON_START_PRESS
                and event.ui_element is control):
            if get_clan_setting("autosave"):
                switch_clan_setting(AUTOSAVE_PERIOD)
                control.set_text(caption())
                screen.settings_changed = True
            return
        result = handle(screen, event)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            control = screen.checkboxes_text.get(AUTOSAVE_PERIOD)
            if control is not None:
                if get_clan_setting("autosave"):
                    control.enable()
                else:
                    control.disable()
        return result

    screen_type.refresh_checkboxes = draw
    screen_type.handle_event = respond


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


def sprite_tip(cat, thought, *, names=None):
    """Keep the original Clan preference so existing saves need no migration."""
    from html import escape

    if names is None:
        names = _enabled(HOVER_NAMES)
    words = str(thought or "").strip()
    if not names:
        return words or None
    title = f"<b>{escape(str(cat.name))}</b> (ID {escape(str(cat.ID))})"
    return title + "<br>" + words if words else title


def queens():
    return _enabled("queen role")


def allowed_rank(role):
    return getattr(role, "name", "") not in ("QUEEN", "QUEENS_APPRENTICE")


def pick(choice, ranks):
    return choice(ranks if queens() else [r for r in ranks if allowed_rank(r)])


def weighted(choices, ranks, weights):
    if queens():
        return choices(ranks, weights=weights)
    roles, odds = zip(*((r, w) for r, w in zip(ranks, weights) if allowed_rank(r)))
    return choices(roles, weights=odds)
