LABELS = {
    "faded": "Faded",
    "tribe_endless_hunting": "Tribe of Endless Hunting",
    "ancestors": "The Ancestors",
}
DARK_LABEL = "Place of No Stars"


def residence(cat):
    if not cat.dead:
        return None
    data = cat.history.beginning or {}
    if data.get("brook_soul_lost") or cat.faded:
        return "faded"
    value = data.get("brook_spirit_residence")
    return value if isinstance(value, str) and value in LABELS else None


def dead_groups(original):
    return tuple(
        DARK_LABEL if value == "general.dark_forest" else value for value in original
    ) + tuple(LABELS.values())


def dropdown_text(group, default):
    return LABELS.get(group, DARK_LABEL if group == "dark_forest" else default)


def choice_key(value):
    if value == DARK_LABEL:
        return "dark_forest"
    return next(
        (key for key, label in LABELS.items() if label == value),
        value.replace("general.", ""),
    )


def select(screen, group, owner):
    screen.current_group = group
    screen.death_status = "dead"
    screen.full_cat_list = [
        cat for cat in owner.all_cats_list if cat.dead and residence(cat) == group
    ]


def restore_context(screen, game):
    if game.last_list_forProfile in LABELS:
        screen.current_group = game.last_list_forProfile
        screen.death_status = "dead"


def restore_list(screen, game, owner):
    if game.last_list_forProfile not in LABELS:
        return False
    select(screen, game.last_list_forProfile, owner)
    return True


def refresh(screen, owner):
    if screen.death_status != "dead":
        return
    if screen.current_group in LABELS:
        select(screen, screen.current_group, owner)
    else:
        screen.full_cat_list = [
            cat for cat in screen.full_cat_list if residence(cat) is None
        ]


def heading(screen):
    if screen.current_group not in LABELS:
        return False
    screen.temper_message.hide()
    screen.set_bg("unknown_residence")
    screen.update_heading_text(LABELS[screen.current_group])
    return True
