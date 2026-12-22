from html import escape

from . import courtship, native
from .joining_ui import JoiningWindow
from wilder_worlds_core.clan_roster import menu as clan_menu
from wilder_worlds_core.hearing_jurisdiction import member, current_group


ALL_CLANS = "All other Clans"


def clan_choices(actor, clan):
    home = str(actor.status.group_ID)
    return {
        ALL_CLANS: None,
        **{label: group for label, group in clan_menu(clan).items() if group != home},
    }


def candidates(
    actor, registry, clan, *, single_only, have_kits_only, same_sex_birth, group=None
):
    from .outsider_mates import manual_cross

    foreign_groups = {
        "1",
        *(str(neighbor.group_ID) for neighbor in clan.all_other_clans),
    }
    foreign_groups.discard(str(actor.status.group_ID))
    return [
        cat
        for cat in registry
        if str(cat.status.group_ID) in foreign_groups
        and cat.ID not in actor.mate
        and (group is None or str(cat.status.group_ID) == group)
        and not getattr(cat, "example", False)
        and member(cat, str(cat.status.group_ID))
        and not any(
            callable(test := getattr(cat.status, method, None))
            and test(str(cat.status.group_ID))
            for method in ("is_lost", "is_exiled")
        )
        and min(actor.moons, cat.moons) >= 14
        and (
            courtship.valid(actor, cat, romance=True)
            if getattr(clan, "your_cat", None) in (actor, cat)
            else manual_cross(actor, cat, clan)
        )
        and (not single_only or not cat.mate)
        and (not have_kits_only or same_sex_birth or actor.gender != cat.gender)
    ]


def leaving_screen(game, key):
    picker = game.all_screens.get(key)
    frame = getattr(picker, "list_frame_image", None)
    if frame is None or not frame.alive():
        return
    if game.current_screen == key:
        game.last_screen_forupdate = key
        return
    picker.exit_screen()
    if game.last_screen_forupdate == key:
        game.last_screen_forupdate = game.current_screen


def install(owner):
    from functools import wraps
    import pygame
    import pygame_gui
    from scripts.cat.cats import Cat
    from scripts.clan_package.settings import get_clan_setting
    from scripts.game_structure import game
    from scripts.game_structure.game.settings import game_setting_get
    from scripts.game_structure import screen_settings
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import ButtonStyles, get_button_dict
    from scripts.ui.scale import ui_scale, ui_scale_offset
    from scripts.ui.elements.dropdown import UIDropDown

    native_candidates = owner.get_valid_mates
    native_draw_tabs = owner.draw_tab_button
    native_switch_tab = owner.switch_tab
    native_update_page = owner.update_potential_mates_container_page
    native_update_selected = owner.update_selected_cat
    native_draw_affection = owner.draw_compatible_line_affection
    native_handle = owner.handle_event
    native_on_use = owner.on_use
    native_exit = owner.exit_screen
    native_save = owner.display_change_save
    native_load = owner.display_change_load
    native_change = owner.change_mate

    def allowed(screen):
        actor = screen.the_cat
        return (
            native.available(game)
            and actor is not None
            and not actor.dead
            and not actor.faded
            and current_group(actor, game.clan) is not None
            and not actor.status.is_outsider
        )

    def kind(screen):
        from .outsider_mates import outsider

        selected = screen.selected_cat
        if not allowed(screen) or selected is None or selected.faded:
            return None
        if outsider(selected, game.clan):
            return "outsider"
        if selected_foreign(screen) is not None:
            return "cross_clan"
        return None

    def player_bond(screen):
        return kind(screen) == "cross_clan" and game.clan.your_cat in (
            screen.the_cat,
            screen.selected_cat,
        )

    def open_bond(screen):
        target = screen.selected_cat
        if screen.the_cat is not game.clan.your_cat:
            from scripts.game_structure.game.switches import Switch, switch_set_value

            target = screen.the_cat
            switch_set_value(Switch.cat, game.clan.your_cat.ID)
            screen.update_current_cat_info()
            screen.selected_cat = target
            screen.update_selected_cat()
        screen._ww_mate_bond_window = JoiningWindow(target)

    def action_context(screen):
        from .parentage_records import tick

        screen._ww_external_mate_context = (
            game.clan,
            screen.the_cat,
            screen.selected_cat,
            tick(game),
            screen.selected_cat.ID in screen.the_cat.mate,
        )

    def layout(screen, external):
        value = getattr(screen, "_ww_mate_tab_layout", None)
        if value is None or value[0] is not screen.list_frame_image:
            widgets = (
                screen.list_frame_image,
                screen.potential_container,
                screen.mates_container,
                screen.offspring_container,
            )
            value = screen._ww_mate_tab_layout = (
                screen.list_frame_image,
                [(widget, widget.relative_rect.topleft) for widget in widgets],
            )
        offset = ui_scale_offset((0, 34 if external else 0))[1]
        for widget, (x, y) in value[1]:
            widget.set_relative_position((x, y + offset))

    def clan_labels():
        labels = {"1": str(game.clan.displayname or game.clan.name)}
        labels.update(
            (str(clan.group_ID), str(clan.name)) for clan in game.clan.all_other_clans
        )
        return {
            group: label if label.endswith("Clan") else label + "Clan"
            for group, label in labels.items()
        }

    def filter_context(screen):
        actor = screen.the_cat
        scope = (game.clan, actor, str(actor.status.group_ID))
        previous = getattr(screen, "_ww_mate_clan_scope", None)
        if (
            previous is None
            or previous[0] is not scope[0]
            or previous[1] is not actor
            or previous[2] != scope[2]
        ):
            screen._ww_mate_clan_filter = None
        screen._ww_mate_clan_scope = scope
        choices = clan_choices(actor, game.clan)
        if getattr(screen, "_ww_mate_clan_filter", None) not in choices.values():
            screen._ww_mate_clan_filter = None
        return choices

    def drop_filter(screen):
        dropdown = getattr(screen, "_ww_mate_clan_dropdown", None)
        if dropdown is not None:
            dropdown.kill()
            screen._ww_mate_clan_dropdown = None

    def show_filter(screen):
        dropdown = getattr(screen, "_ww_mate_clan_dropdown", None)
        if dropdown is not None:
            if allowed(screen) and screen.open_tab == "cross_clan":
                dropdown.show()
            else:
                dropdown.hide()

    def draw_filter(screen):
        drop_filter(screen)
        if not allowed(screen):
            screen._ww_mate_clan_scope = None
            return
        choices = filter_context(screen)
        selected = next(
            label
            for label, group in choices.items()
            if group == screen._ww_mate_clan_filter
        )
        dropdown = screen._ww_mate_clan_dropdown = UIDropDown(
            pygame.Rect((0, 314), (200, 34)),
            parent_text=selected,
            item_list=list(choices),
            manager=screen_settings.MANAGER,
            parent_reflect_selection=True,
            starting_selection=[selected],
            starting_height=8,
        )
        dropdown.set_relative_position(ui_scale_offset((95, 314)))
        show_filter(screen)

    def read_filter(screen):
        dropdown = getattr(screen, "_ww_mate_clan_dropdown", None)
        if (
            dropdown is None
            or not allowed(screen)
            or screen.open_tab != "cross_clan"
            or not dropdown.selected_list
        ):
            return
        choices = filter_context(screen)
        selected = dropdown.selected_list[0]
        if selected not in choices or choices[selected] == screen._ww_mate_clan_filter:
            return
        screen._ww_mate_clan_filter = choices[selected]
        screen.potential_mates_page = 0
        screen.selected_cat = None
        screen.update_selected_cat()
        screen.update_potential_mates_container()

    def selected_foreign(screen):
        selected = screen.selected_cat
        if not allowed(screen) or selected is None or selected.dead or selected.faded:
            return None
        if selected.status.group_ID != screen.the_cat.status.group_ID:
            return clan_labels().get(str(selected.status.group_ID))
        return None

    @wraps(native_candidates)
    def valid_mates(screen):
        if not allowed(screen) or screen.open_tab not in ("cross_clan", "outsider"):
            return native_candidates(screen)
        from .event_visibility import known_mates

        options = dict(
            single_only=False,
            have_kits_only=screen.have_kits_only,
            same_sex_birth=get_clan_setting("same sex birth"),
        )
        if screen.open_tab == "outsider":
            from .outsider_mates import candidates as outsiders

            eligible = outsiders(screen.the_cat, Cat.all_cats_list, game.clan, **options)
        else:
            eligible = candidates(
                screen.the_cat, Cat.all_cats_list, game.clan,
                group=getattr(screen, "_ww_mate_clan_filter", None), **options,
            )
        if screen.single_only:
            return [cat for cat in eligible if not known_mates(cat)]
        return eligible

    @wraps(native_draw_tabs)
    def draw_tabs(screen):
        if not allowed(screen):
            drop_filter(screen)
            screen._ww_mate_clan_scope = None
            if screen.open_tab in ("cross_clan", "outsider"):
                screen.open_tab = "potential"
            layout(screen, False)
            return native_draw_tabs(screen)
        layout(screen, True)
        native_draw_tabs(screen)
        size = (195, 39)
        previous = None
        for key, label in (
            ("cross_clan", "Cross-Clan mates"),
            ("outsider", "Outsider mates"),
        ):
            rect = ui_scale(pygame.Rect((0, 0), size))
            rect.bottomleft = ui_scale_offset((100 if previous is None else 7, -31))
            anchors = {"bottom": "bottom", "bottom_target": screen.list_frame_image}
            if previous is not None:
                anchors["left_target"] = previous
            button = screen.tab_buttons[key] = UISurfaceImageButton(
                rect,
                label,
                get_button_dict(ButtonStyles.HORIZONTAL_TAB, size),
                object_id="@buttonstyles_horizontal_tab",
                starting_height=2,
                anchors=anchors,
            )
            if screen.open_tab == key:
                button.disable()
            previous = button
        draw_filter(screen)

    @wraps(native_switch_tab)
    def switch_tab(screen):
        native_switch_tab(screen)
        for key in ("cross_clan", "outsider"):
            if (button := screen.tab_buttons.get(key)) is None:
                continue
            if screen.open_tab == key:
                screen.tab_buttons["potential"].enable()
                button.disable()
            else:
                button.enable()
        show_filter(screen)

    @wraps(native_update_page)
    def update_page(screen):
        native_update_page(screen)
        labels = clan_labels()
        for sprite in screen.potential_mates_buttons.values():
            cat = sprite.return_cat_object()
            label = labels.get(str(cat.status.group_ID))
            if label and cat.status.group_ID != screen.the_cat.status.group_ID:
                sprite.button.set_tooltip(escape(f"{cat.name} ({label})"))

    @wraps(native_update_selected)
    def update_selected(screen):
        native_update_selected(screen)
        if (label := selected_foreign(screen)) is not None:
            info = screen.selected_cat_elements["info"]
            info.set_text(info.html_text + "<br>" + escape(label))
            if player_bond(screen):
                screen.toggle_mate.set_text("Bond and trials")
                screen.toggle_mate.set_tooltip(
                    escape(
                        f"Cross-Clan choices for {screen.selected_cat.name} of {label}."
                    )
                )
        if kind(screen) is not None and not player_bond(screen):
            from .outsider_mates import paired_rows
            from .cross_clan_records import find

            try:
                if kind(screen) == "outsider":
                    paired_rows(screen.the_cat, screen.selected_cat, game)
                else:
                    pair = find(screen.the_cat, screen.selected_cat)
                    if (
                        screen.selected_cat.ID not in screen.the_cat.mate
                        and pair is not None
                        and pair.get("trials") is not None
                    ):
                        raise ValueError(
                            "This retained trial must be resolved before starting another partnership."
                        )
            except (ValueError, TypeError, KeyError) as error:
                screen.toggle_mate.disable()
                screen.toggle_mate.set_tooltip(str(error))

    @wraps(native_draw_affection)
    def draw_affection(screen):
        return native_draw_affection(screen, create_relationships=kind(screen) is None)

    @wraps(native_change)
    def change_mate(screen):
        context = getattr(screen, "_ww_external_mate_context", None)
        screen._ww_external_mate_context = None
        if context is None and kind(screen) is None:
            return native_change(screen)
        from .outsider_mates import change

        if (
            context is None
            or context[1] is not screen.the_cat
            or context[2] is not screen.selected_cat
        ):
            raise ValueError(
                "Reopen Choose Mate before changing this external partnership."
            )
        clan, first, second, tick, mated = context
        return change(
            first,
            second,
            Cat,
            game,
            expected_clan=clan,
            expected_tick=tick,
            expected_mated=mated,
        )

    def finish_bond_window(screen):
        popup = getattr(screen, "_ww_mate_bond_window", None)
        if popup is None or popup.window.alive():
            return
        screen._ww_mate_bond_window = None
        if popup.transferred:
            mate = popup.target
            screen.open_tab = "mates" if mate.ID in screen.the_cat.mate else "potential"
            screen.update_both()
            if screen.open_tab == "mates":
                screen.selected_cat = mate
                screen.update_selected_cat()
            screen.switch_tab()
        elif (
            game_setting_get("keybinds")
            and screen.selected_cat is popup.target
            and screen.toggle_mate.is_enabled
            and selected_foreign(screen) is not None
        ):
            screen_settings.MANAGER.set_focus_set(screen.toggle_mate)

    @wraps(native_handle)
    def handle(screen, event):
        finish_bond_window(screen)
        popup = getattr(screen, "_ww_mate_bond_window", None)
        if popup is not None and popup.window.alive():
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_ESCAPE
                and game_setting_get("keybinds")
            ):
                popup.close()
            else:
                popup.handle(event)
            finish_bond_window(screen)
            return
        if (
            event.type == pygame.KEYDOWN
            and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
            and game_setting_get("keybinds")
            and screen.toggle_mate.is_focused
            and screen.toggle_mate.is_enabled
            and kind(screen) is not None
        ):
            if player_bond(screen):
                open_bond(screen)
            else:
                action_context(screen)
                native_handle(
                    screen,
                    pygame.event.Event(
                        pygame_gui.UI_BUTTON_START_PRESS, ui_element=screen.toggle_mate
                    ),
                )
            return
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            tab = next(
                (
                    key
                    for key, button in screen.tab_buttons.items()
                    if button is event.ui_element and button.is_enabled
                ),
                None,
            )
            if (
                tab in ("cross_clan", "outsider")
                and allowed(screen)
                or screen.open_tab in ("cross_clan", "outsider")
                and tab is not None
            ):
                screen.open_tab = tab
                screen.potential_mates_page = 0
                screen.selected_cat = None
                screen.update_selected_cat()
                screen.update_potential_mates_container()
                screen.switch_tab()
                return
            if (
                event.ui_element is screen.toggle_mate
                and screen.toggle_mate.is_enabled
                and kind(screen) is not None
            ):
                if player_bond(screen):
                    open_bond(screen)
                    return
                action_context(screen)
            if screen.open_tab in ("cross_clan", "outsider") and event.ui_element in (
                screen.checkboxes.get("single_only"),
                screen.checkboxes.get("have_kits_only"),
            ):
                native_handle(screen, event)
                if screen.selected_cat is not None and not any(
                    screen.selected_cat in page for page in screen.all_potential_mates
                ):
                    screen.selected_cat = None
                    screen.update_selected_cat()
                return
        return native_handle(screen, event)

    @wraps(native_on_use)
    def on_use(screen):
        finish_bond_window(screen)
        result = native_on_use(screen)
        popup = getattr(screen, "_ww_mate_bond_window", None)
        if popup is None or not popup.window.alive():
            read_filter(screen)
        return result

    @wraps(native_exit)
    def exit_screen(screen):
        drop_filter(screen)
        screen._ww_external_mate_context = None
        screen._ww_mate_tab_layout = None
        popup = getattr(screen, "_ww_mate_bond_window", None)
        if popup is not None:
            popup.close()
            screen._ww_mate_bond_window = None
        return native_exit(screen)

    @wraps(native_save)
    def display_save(screen):
        finish_bond_window(screen)
        state = native_save(screen)
        state["ww_mate_clan_filter"] = getattr(screen, "_ww_mate_clan_filter", None)
        popup = getattr(screen, "_ww_mate_bond_window", None)
        if popup is not None and popup.admit_frame():
            state["ww_mate_bond_display"] = popup, popup.capture_display()
        elif (
            game_setting_get("keybinds")
            and screen.toggle_mate.is_focused
            and selected_foreign(screen) is not None
        ):
            state["ww_mate_bond_focus"] = screen.selected_cat
        return state

    @wraps(native_load)
    def display_load(screen, state):
        saved = state.get("ww_mate_bond_display")
        focused = state.get("ww_mate_bond_focus")
        actor = state.get("the_cat")
        if actor is not None:
            screen._ww_mate_clan_scope = (game.clan, actor, str(actor.status.group_ID))
            screen._ww_mate_clan_filter = state.get("ww_mate_clan_filter")
        native_load(
            screen,
            {
                key: value
                for key, value in state.items()
                if key
                not in (
                    "ww_mate_bond_display",
                    "ww_mate_bond_focus",
                    "ww_mate_clan_filter",
                )
            },
        )
        if saved is not None:
            popup, view = saved
            if screen.selected_cat is popup.target and popup.context_is_current():
                screen._ww_mate_bond_window = JoiningWindow(
                    screen.selected_cat, resume=view
                )
        elif (
            focused is screen.selected_cat
            and game_setting_get("keybinds")
            and screen.toggle_mate.is_enabled
            and selected_foreign(screen) is not None
        ):
            screen_settings.MANAGER.set_focus_set(screen.toggle_mate)

    owner.get_valid_mates = valid_mates
    owner.draw_tab_button = draw_tabs
    owner.switch_tab = switch_tab
    owner.update_potential_mates_container_page = update_page
    owner.update_selected_cat = update_selected
    owner.draw_compatible_line_affection = draw_affection
    owner.change_mate = change_mate
    owner.handle_event = handle
    owner.on_use = on_use
    owner.exit_screen = exit_screen
    owner.display_change_save = display_save
    owner.display_change_load = display_load
