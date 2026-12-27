

from html import escape

import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale, ui_scale_value
from scripts.ui.theme import get_text_box_theme

from .buttons import button
from .roster_search import matches, recorded


def status_theme(screen):
    if screen.death_status == 'dead':
        return '#text_box_30_horizcenter_light'
    return get_text_box_theme('#text_box_22_horizcenter')


def view(screen):
    return dict(
        clan=game.clan, player=game.clan.your_cat, group=screen.current_group,
        query=screen.cat_list_bar_elements['search_bar_entry'].get_text(),
        page=screen.current_page, all_cats=screen._ww_search_all,
        ancestors=getattr(screen, '_ww_show_ancestors', False),
        # Snapshot the entire filtered order before the list widgets are torn down.
        results=tuple((cat.ID, cat.status.group_ID, cat.dead) for cat in screen.current_listed_cats)
                if not screen._ww_search_all else (),
    )


def display_view(screen):
    state = view(screen)
    entry = screen.cat_list_bar_elements['search_bar_entry']
    state['search_caret'] = entry.edit_position if entry.is_focused else None
    state['open_menus'] = tuple(
        name for name in ('choose_group_dropdown', 'sort_by_dropdown')
        if getattr(screen, name).is_open
    )
    return state


def restore_view(display_view):
    state = display_view
    if state is None:
        state = getattr(game, '_ww_roster_profile_view', None)
        game._ww_roster_profile_view = None
        if state is None or game.last_list_forProfile != state['group']:
            return None
    if state['clan'] is game.clan and state['player'] is game.clan.your_cat:
        return state
    return None


def attach(screen, state):
    fit_group_labels(screen)
    entry = screen.cat_list_bar_elements['search_bar_entry']
    screen._ww_search_all = getattr(screen, '_ww_search_all', False)
    screen._ww_show_ancestors = bool(state and state.get('ancestors'))
    screen._ww_ancestors = button((438, 100, 165, 30), 'Show ancestors', screen.list_screen_container)
    screen._ww_ancestors.set_tooltip('Include family members who died before your story began.')
    if state is not None and state['group'] == screen.current_group:
        screen._ww_search_all = state['all_cats']
        screen.current_page = state['page']
        entry.set_text(state['query'])
    query = entry.get_text()
    screen.previous_search_text = query
    screen._ww_search_scope = button((610, 100, 165, 30), 'Search all cats', screen.list_screen_container)
    screen._ww_search_status_is_dead = screen.death_status == 'dead'
    screen._ww_search_status = pygame_gui.elements.UITextBox(
        '', ui_scale(pygame.Rect(100, 640, 600, 35)), object_id=status_theme(screen),
        manager=MANAGER, container=screen.list_screen_container,
    )
    entry.set_tooltip('Search names or exact cat IDs. Use #123 or id:123 for ID only. Enter opens one exact match.')
    screen.update_cat_list(query)
    if state is not None and state['group'] == screen.current_group:
        caret = state.get('search_caret')
        if caret is not None:
            MANAGER.set_focus_set(entry)
            entry.edit_position = min(caret, len(query))
        for name in state.get('open_menus', ()):
            menu = getattr(screen, name)
            if menu.parent_button.is_enabled:
                menu.open()


def fit_group_labels(screen):
    from scripts.events_module.text_adjust import shorten_text_to_fit

    menu = screen.choose_group_dropdown
    for option in ('general.your_clan', 'general.your_group'):
        row = menu.child_button_dicts.get(option)
        if row is None:
            continue
        label = row.text
        font = MANAGER.get_theme().get_font(row.combined_element_ids)
        width = menu.child_dimensions[0] - 20
        if font.size(label)[0] > ui_scale_value(width):
            row.set_text(shorten_text_to_fit(label, width, 16, font_type='clangen'))
            row.set_tooltip(escape(label), wrap_width=ui_scale_value(320))


def candidates(screen):
    if not getattr(screen, '_ww_search_all', False):
        return screen.full_cat_list

    from scripts.cat.cats import Cat

    from wilder_worlds_core.starting_families import family_tree_only

    rows = recorded(Cat.all_cats_list)
    if not screen._ww_show_ancestors:
        rows = [c for c in rows if not family_tree_only(c, game.clan.your_cat)]
    Cat.sort_cats(rows)
    return rows


def refresh(screen):
    scope = getattr(screen, '_ww_search_scope', None)
    if scope is None or not scope.alive():
        return
    all_cats = screen._ww_search_all
    scope.set_text('Search this group' if all_cats else 'Search all cats')
    ancestors = screen._ww_ancestors
    if all_cats or screen.current_group in ('unknown_residence', 'starclan', 'dark_forest'):
        ancestors.set_text('Hide ancestors' if screen._ww_show_ancestors else 'Show ancestors')
        ancestors.show()
    else:
        ancestors.hide()
    if all_cats:
        screen.choose_group_dropdown.close()
        screen.update_heading_text('All recorded cats')
        screen.temper_message.hide()

    for widget in (screen.choose_group_dropdown.parent_button, screen.cat_list_bar_elements['view_button']):
        widget.disable() if all_cats else widget.enable()

    status = screen._ww_search_status
    dead = screen.death_status == 'dead'
    if dead != screen._ww_search_status_is_dead:
        status.change_object_id(status_theme(screen))
        screen._ww_search_status_is_dead = dead
    label = 'all recorded cats' if all_cats else 'this group'
    count = len(screen.current_listed_cats)
    noun = 'match' if count == 1 else 'matches'
    status.set_text(f'{count} {noun} in {label}.')
    for widget in screen.cat_display.cat_sprites.values():
        cat = widget.return_cat_object()
        if cat is None:
            from scripts.cat.cats import Cat
            cat = Cat.all_cats.get(widget.return_cat_id())
        if cat is not None and not getattr(widget.button, '_ww_name_links', None):
            widget.button.set_tooltip(escape(f'{cat.name} | ID {cat.ID}'))


def _map_event(screen, event):
    if event.type not in (pygame_gui.UI_BUTTON_START_PRESS, pygame_gui.UI_BUTTON_PRESSED):
        return False

    from scripts.screens import Screens as navigation

    handler = getattr(navigation, 'loc_handle', None)
    target = navigation.Screens.menu_buttons.get('dens')
    if target is not None and event.ui_element is target and callable(handler):
        return handler(screen, event, game)
    return False


def handle(screen, event):
    if _map_event(screen, event):
        return True

    display = getattr(screen, 'cat_display', None)
    if event.type == pygame_gui.UI_BUTTON_PRESSED and display is not None and event.ui_element in display.cat_sprites.values():
        game._ww_roster_profile_view = view(screen)

    if event.type == pygame_gui.UI_BUTTON_PRESSED and event.ui_element is screen._ww_ancestors:
        screen._ww_show_ancestors = not screen._ww_show_ancestors
        screen.current_page = 1
        screen.update_cat_list(screen.cat_list_bar_elements['search_bar_entry'].get_text())
        return True

    if event.type == pygame_gui.UI_BUTTON_PRESSED and event.ui_element is getattr(screen, '_ww_search_scope', None):
        screen._ww_search_all = not screen._ww_search_all
        screen.current_page = 1
        screen.update_cat_list(screen.cat_list_bar_elements['search_bar_entry'].get_text())
        return True

    entry = screen.cat_list_bar_elements['search_bar_entry']
    if event.type == pygame_gui.UI_TEXT_ENTRY_FINISHED and event.ui_element is entry:
        query = entry.get_text()
        screen.update_cat_list(query)
        rows = [cat for cat in screen.current_listed_cats if matches(cat, query, exact=True)]
        if len(rows) == 1:
            from scripts.game_structure.game.switches import Switch, switch_set_value
            from scripts.screens.enums import GameScreen

            game._ww_roster_profile_view = view(screen)
            switch_set_value(Switch.cat, rows[0].ID)
            game.last_list_forProfile = screen.current_group
            screen.change_screen(GameScreen.PROFILE)
        return True
    return False
