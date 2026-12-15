
from functools import partial, wraps

import pygame
import pygame_gui

from scripts.game_structure import game
from scripts.game_structure.game.settings import game_setting_get
from scripts.game_structure.screen_settings import MANAGER
from .buttons import button


def capture_review(window):
    from .interaction_repair_history_ui import RepairHistory
    from .journal_ui import reading_position
    from .native_interaction_repair_ui import RepairConfirm
    from .review_ui import ChangeList, FullRecord

    if isinstance(window, FullRecord):
        build = partial(FullRecord, title=window.title, current=None, saved=None,
                        rendered_pages=window.pages)
        entry = window.page_entry
        caret = entry.edit_position if entry.is_focused else None
        return build, restore_reader, (window.page, reading_position(window.body), entry.get_text(), caret)
    if isinstance(window, ChangeList):
        build = partial(ChangeList, changes=window.changes, heading=window.title,
                        before_label=window.before_label, after_label=window.after_label,
                        empty_text=window.empty_text, format_title=window.format_title,
                        format_value=window.format_value)
        return build, restore_changes, (window.page, window.selected, reading_position(window.body))
    if isinstance(window, RepairHistory):
        return partial(RepairHistory, cat_id=window.cat_id), restore_history, (window.page, window.selected)
    if isinstance(window, RepairConfirm):
        return partial(RepairConfirm, proposal=window.proposal), restore_confirmation, (window.message.html_text,)
    return None


def restore_reader(window, page, position, draft, caret):
    from .journal_ui import restore_reading_position

    window.page = page
    window.draw_page()
    restore_reading_position(window.body, position)
    window.page_entry.set_text(draft)
    if caret is not None:
        MANAGER.set_focus_set(window.page_entry)
        window.page_entry.edit_position = min(caret, len(draft))


def restore_changes(window, page, selected, position):
    from .journal_ui import restore_reading_position

    window.page, window.selected = page, selected
    window.draw()
    restore_reading_position(window.body, position)


def restore_history(window, page, selected):
    window.page, window.selected = page, selected
    window.draw()


def restore_confirmation(window, message):
    window.message.set_text(message)


def capture_display(screen):
    check = getattr(screen, '_ww_interaction_window', None)
    if check is None or not check.alive():
        return None
    stack = []
    child = getattr(check, '_ww_review', None)
    while child is not None and child.alive():
        snapshot = capture_review(child)
        if snapshot is None:
            break
        stack.append(snapshot)
        child = getattr(child, '_ww_review', None)
    return game.clan, screen.the_cat, check.display_state(), stack


def restore_display(screen, state):
    if state is None:
        return
    clan, cat, snapshot, stack = state
    if game.clan is not clan or screen.the_cat is not cat or cat.dead or cat.faded:
        return
    if screen.open_tab != 'personal':
        screen.toggle_personal_tab()
    from .interaction_check_ui import InteractionCheck

    window = screen._ww_interaction_window = InteractionCheck(screen, resume=snapshot)
    for build, restore, data in stack:
        window._ww_review = child = build(window)
        restore(child, *data)
        window = child


def close(screen):
    for name in ('_ww_interaction_window','_ww_interaction_entry'):
        widget=getattr(screen,name,None)
        if widget is not None:widget.kill();setattr(screen,name,None)


def install(cls):
    if cls.__dict__.get('_ww_relationship_profile_installed',False):return
    original_toggle=cls.toggle_personal_tab
    @wraps(original_toggle)
    def toggle(screen,*args,**kwargs):
        result=original_toggle(screen,*args,**kwargs)
        if screen.open_tab=='personal':
            screen._ww_interaction_entry=button((580,457,165,30),'Relationship check',tooltip='Review missing relationship data. Changes require confirmation.')
            if screen.the_cat.dead or screen.the_cat.faded:screen._ww_interaction_entry.disable()
        return result
    cls.toggle_personal_tab=toggle
    original_handle=cls.handle_event
    @wraps(original_handle)
    def handle(screen,event):
        window = getattr(screen, '_ww_interaction_window', None)
        if window is not None and window.alive():
            if (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
                    and game_setting_get('keybinds')):
                child = getattr(window, '_ww_review', None)
                while child is not None and child.alive():
                    window = child
                    child = getattr(window, '_ww_review', None)
                window.kill()
            return True
        entry=getattr(screen,'_ww_interaction_entry',None)
        if event.type==pygame_gui.UI_BUTTON_START_PRESS and entry is not None and event.ui_element is entry and entry.is_enabled:
            from .interaction_check_ui import InteractionCheck
            screen._ww_interaction_window=InteractionCheck(screen);return True
        return original_handle(screen,event)
    cls.handle_event=handle
    original_close=cls.close_current_tab
    @wraps(original_close)
    def close_tab(screen,*args,**kwargs):
        close(screen);return original_close(screen,*args,**kwargs)
    cls.close_current_tab=close_tab
    original_exit=cls.exit_screen
    @wraps(original_exit)
    def leave(screen,*args,**kwargs):
        close(screen);return original_exit(screen,*args,**kwargs)
    cls.exit_screen=leave
    native_prepare = getattr(cls, 'display_change_prepare_rebuild', None)
    native_rebuild = getattr(cls, 'display_change_rebuild', None)
    if native_prepare is not None and native_rebuild is not None:
        def prepare(screen, state):
            native_prepare(screen, state)
            state['ww_relationship_check'] = capture_display(screen)

        def rebuild(screen, state):
            native_rebuild(screen, state)
            restore_display(screen, state.get('ww_relationship_check'))

        cls.display_change_prepare_rebuild = prepare
        cls.display_change_rebuild = rebuild
    cls._ww_relationship_profile_installed=True
