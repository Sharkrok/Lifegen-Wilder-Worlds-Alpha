from collections import Counter
from html import escape
from .clan_relations import groups
from .hearing_jurisdiction import member

PREFIX = "clan_roster:"


def name(clan):
    text = str(getattr(clan, "displayname", None) or clan.name)
    return text if text.endswith("Clan") else text + "Clan"


def menu(world):
    clans = groups(world)
    names = {group: name(clan) for group, clan in clans.items()}
    counts = Counter(names.values())
    return {
        (label if counts[label] == 1 else f"{label} ({group})"): group
        for group, label in names.items()
    }


def group(key, world):
    if not isinstance(key, str) or not key.startswith(PREFIX):
        return None
    value = key[len(PREFIX) :]
    return value if value in groups(world) else None


def attach_groups(screen, game):
    scope = (game.clan, game.clan.your_cat)
    previous = getattr(screen, "_ww_clan_roster_scope", None)
    if previous is None or any(
        first is not second for first, second in zip(previous, scope)
    ):
        screen._ww_clan_roster_return = None
    screen._ww_clan_roster_scope = scope
    home = str(screen._ww_home_group)
    screen._ww_clan_roster_choices = {
        label: group for label, group in menu(game.clan).items() if group != home
    }
    original = tuple(screen.living_group_names)
    screen.living_group_names = (
        *original,
        *(label for label in screen._ww_clan_roster_choices if label not in original),
    )


def choice(screen, value, native):
    value = getattr(screen, "_ww_clan_roster_choices", {}).get(value)
    return PREFIX + value if value is not None else native


def dropdown_text(screen, key, native):
    if key == PREFIX + str(screen._ww_home_group):
        return "general.your_clan"
    return next(
        (
            label
            for label, value in screen._ww_clan_roster_choices.items()
            if PREFIX + value == key
        ),
        native,
    )


def members(owner, world, selected):
    if selected not in groups(world):
        return []
    rows = []
    for cat in owner.all_cats_list:
        if (
            cat.dead
            or cat.faded
            or cat.example
            or cat.moons < 0
            or not member(cat, selected)
        ):
            continue
        if any(
            callable(test := getattr(cat.status, method, None)) and test(selected)
            for method in ("is_lost", "is_exiled")
        ):
            continue
        rows.append(cat)
    return rows


def select(screen, key, game, owner):
    selected = group(key, game.clan)
    if selected is None:
        return False
    screen.current_group = key
    screen.death_status = "living"
    screen.full_cat_list = members(owner, game.clan, selected)
    return True


def restore(screen, key, game, owner):
    return select(
        screen, game.last_list_forProfile if key is None else key, game, owner
    )


def refresh(screen, game, owner):
    select(screen, screen.current_group, game, owner)


def sync_controls(screen):
    from scripts.game_structure.game.switches import (
        Switch,
        switch_get_value,
        switch_set_value,
    )

    screen.choose_group_dropdown.new_item_list(screen.living_group_names)
    screen.choose_group_dropdown.set_selected_list(
        [dropdown_text(screen, screen.current_group, "")]
    )
    screen.sort_by_dropdown.new_item_list(screen.living_filter_names)
    if switch_get_value(Switch.sort_type) == "death":
        switch_set_value(Switch.sort_type, "rank")
    sorting = "screens.list.filter_" + switch_get_value(Switch.sort_type)
    screen.sort_by_dropdown.set_selected_list([sorting])
    screen.sort_by_dropdown.disable_child(sorting)
    screen.sort_by_dropdown.parent_button.set_text(sorting)
    screen.cat_list_bar_elements["view_button"].set_text("screens.list.view_dead")
    screen.cat_list_bar_elements["view_button"].set_tooltip(
        "screens.list.view_dead_tooltip"
    )
    from integration.core_features.roster_ui import fit_group_labels

    fit_group_labels(screen)


def switch_view(screen, game, owner):
    if group(screen.current_group, game.clan) is not None:
        screen._ww_clan_roster_return = screen.current_group
        return False
    previous = getattr(screen, "_ww_clan_roster_return", None)
    if screen.death_status != "dead" or not select(screen, previous, game, owner):
        return False
    screen.current_page = 1
    sync_controls(screen)
    screen.update_cat_list(screen.cat_list_bar_elements["search_bar_entry"].get_text())
    screen.cat_list_bar_elements["view_button"].on_hovered()
    return True


def heading(screen, game):
    selected = group(screen.current_group, game.clan)
    if selected is None:
        return False
    import i18n

    clan = groups(game.clan)[selected]
    first, second = clan.temperament
    temper = (
        i18n.t("screens.leader_den." + first)
        + " & "
        + i18n.t("screens.leader_den." + second)
    )
    text = i18n.t("screens.list.temper", group=name(clan), temper=temper)
    screen.temper_message.set_text(escape(text))
    screen.temper_message.show()
    screen.set_bg(None)
    screen.update_heading_text(name(clan))
    return True
