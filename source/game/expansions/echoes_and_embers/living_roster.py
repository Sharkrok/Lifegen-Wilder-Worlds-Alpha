KEY = "living_dark_forest"
LABEL = "Living Dark Forest"


def groups(original):
    return tuple(original) if LABEL in original else (*original, LABEL)


def choice_key(value, native):
    return KEY if value == LABEL else native(value)


def dropdown_text(group, native):
    return LABEL if group == KEY else native


def followers(owner):
    return [
        cat
        for cat in owner.all_cats_list
        if cat.joined_df
        and not cat.dead
        and not cat.faded
        and not cat.example
        and cat.moons >= 0
        and not (cat.history.beginning or {}).get("brook_soul_lost")
    ]


def select(screen, owner):
    screen.current_group = KEY
    screen.death_status = "living"
    screen.full_cat_list = followers(owner)


def restore(screen, group, game, owner):
    if (game.last_list_forProfile if group is None else group) != KEY:
        return False
    select(screen, owner)
    return True


def refresh(screen, owner):
    if screen.current_group == KEY:
        select(screen, owner)


def sync_controls(screen):

    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    living = screen.death_status == "living"
    screen.choose_group_dropdown.new_item_list(
        screen.living_group_names if living else screen.dead_group_names
    )
    screen.choose_group_dropdown.set_selected_list(
        [LABEL if living else "Place of No Stars"]
    )
    screen.sort_by_dropdown.new_item_list(
        screen.living_filter_names if living else screen.dead_filter_names
    )
    if living and switch_get_value(Switch.sort_type) == "death":
        switch_set_value(Switch.sort_type, "rank")
    sort = "screens.list.filter_" + switch_get_value(Switch.sort_type)
    screen.sort_by_dropdown.set_selected_list([sort])
    screen.sort_by_dropdown.disable_child(sort)
    screen.sort_by_dropdown.parent_button.set_text(sort)
    button = screen.cat_list_bar_elements["view_button"]
    button.set_text("screens.list.view_dead" if living else "screens.list.view_living")
    button.set_tooltip(
        "screens.list.view_dead_tooltip"
        if living
        else "screens.list.view_living_tooltip"
    )
    from integration.core_features.roster_ui import fit_group_labels

    fit_group_labels(screen)


def switch_view(screen, owner):
    if screen.current_group not in (KEY, "dark_forest"):
        return False
    screen.current_page = 1
    if screen.current_group == KEY:
        screen.get_df_cats()
    else:
        select(screen, owner)
    sync_controls(screen)
    screen.update_cat_list(screen.cat_list_bar_elements["search_bar_entry"].get_text())
    screen.cat_list_bar_elements["view_button"].on_hovered()
    return True


def heading(screen):
    if screen.current_group != KEY:
        return False
    screen.temper_message.hide()
    screen.set_bg(None)
    screen.update_heading_text("Living Dark Forest followers")
    return True
