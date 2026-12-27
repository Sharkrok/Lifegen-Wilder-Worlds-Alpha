LABELS = {
    "faded": "Faded",
    "ancestors": "The Ancestors",
}
DARK_LABEL = "Place of No Stars"
NATIVE_GROUPS = {"starclan", "dark_forest", "unknown_residence"}
NATIVE_IDS = {"2": "starclan", "3": "unknown_residence", "4": "dark_forest"}


def group_key(group):
    if group == "tribe_endless_hunting":
        return "unknown_residence"
    return group


def residence(cat):
    if not cat.dead:
        return None
    data = cat.history.beginning or {}
    if data.get("brook_soul_lost") or cat.faded:
        return "faded"
    value = data.get("brook_spirit_residence")
    return value if isinstance(value, str) and value in LABELS else None


def roster_group(cat):
    if cat is None or not cat.dead:
        return None
    special = residence(cat)
    if special is not None:
        return special
    if cat.moons < 0:
        return None
    status = cat.status
    group = str(status.group)
    if group in NATIVE_GROUPS:
        return group
    return NATIVE_IDS.get(str(status.group_ID), "unknown_residence")


def dead_groups(original):
    return tuple(
        DARK_LABEL if value == "general.dark_forest" else value for value in original
    ) + tuple(LABELS.values())


def dropdown_text(group, default):
    group = group_key(group)
    return LABELS.get(group, DARK_LABEL if group == "dark_forest" else default)


def choice_key(value):
    if value == "Tribe of Endless Hunting":
        return "unknown_residence"
    if value == DARK_LABEL:
        return "dark_forest"
    return next(
        (key for key, label in LABELS.items() if label == value),
        value.replace("general.", ""),
    )


def select(screen, group, owner, player=None):
    group = group_key(group)
    screen.current_group = group
    screen.death_status = "dead"
    rows = [cat for cat in owner.all_cats_list if roster_group(cat) == group]
    if group in NATIVE_GROUPS and not getattr(screen, "_ww_show_ancestors", False):
        from wilder_worlds_core.starting_families import family_tree_only
        rows = [cat for cat in rows if not family_tree_only(cat, player)]
    screen.full_cat_list = rows


def restore_context(screen, game):
    group = group_key(game.last_list_forProfile)
    if group in LABELS or group != game.last_list_forProfile:
        screen.current_group = group
        screen.death_status = "dead"


def restore_list(screen, game, owner):
    group = group_key(game.last_list_forProfile)
    if group not in LABELS and group == game.last_list_forProfile:
        return False
    select(screen, group, owner, getattr(getattr(game, "clan", None), "your_cat", None))
    return True


def refresh(screen, owner, player=None):
    if screen.death_status != "dead":
        return
    group = group_key(screen.current_group)
    if group in LABELS or group in NATIVE_GROUPS:
        select(screen, group, owner, player)


def heading(screen):
    if screen.current_group not in LABELS:
        return False
    screen.temper_message.hide()
    screen.set_bg("unknown_residence")
    screen.update_heading_text(LABELS[screen.current_group])
    return True
