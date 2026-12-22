
from functools import wraps
from html import escape
import pygame
import pygame_gui
from scripts.game_structure import game
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.elements.dropdown import UIDropDown
from scripts.ui.scale import ui_scale, ui_scale_offset
from .buttons import button
from .names import name_ideas

CATEGORIES=('Appearance','Family','Personality','Skills')


def current(window):
    from scripts.cat.cats import Cat
    return game.clan is window._ww_name_clan and Cat.all_cats.get(str(window.the_cat.ID)) is window.the_cat and not window.the_cat.faded


def ideas(window):
    from scripts.cat.cats import Cat
    from .family_visibility import display_edges
    return name_ideas(window.the_cat,Cat.all_cats,custom_suffix=window.specsuffic_hidden,
        category=window._ww_name_category,limit=6,hidden=display_edges(Cat.all_cats))


def paint(window,rows):
    from scripts.events_module.text_adjust import shorten_text_to_fit
    for widget in window._ww_name_ideas:widget.kill()
    window._ww_name_ideas={}
    for index,idea in enumerate(rows):
        label=shorten_text_to_fit(idea.name,164,16,font_type='clangen')
        if label != idea.name and idea.suffix:
            prefix = shorten_text_to_fit(idea.prefix, 105, 16, font_type='clangen')
            suffix = shorten_text_to_fit(idea.suffix, 53, 16, font_type='clangen')
            label = prefix + suffix
        tooltip=escape(idea.name)+'<br>'+escape(idea.reason)
        widget=button((15+index%2*190,235+index//2*40,180,30),label,window,tooltip)
        window._ww_name_ideas[widget]=idea
    message='Select an idea to fill the fields. Done confirms the name.'
    if getattr(window.the_cat.status, "is_former_clancat", False):
        if window.toggle_spec_block_on.visible:
            message = "To change the ending of your name, check Custom suffix. Select Done to confirm."
        elif window.toggle_spec_block_off.visible:
            message = "For a one-word name, leave the second box empty. Uncheck Custom suffix to go back to your Clan suffix."
    if not rows:
        message='No unused ideas in this category. Try another filter.'
        if window._ww_name_category=='Skills' and window.the_cat.moons<1:message='Skills are not known yet. Try another filter.'
    window._ww_name_help.set_text(message)


def refresh(window):
    if not current(window):
        paint(window,[]);window._ww_name_help.set_text('The selected cat changed. Reopen naming for the current cat.');return
    from integration.quarter_moon.acute_boundary import world_lock
    lock=world_lock(game)
    if not lock.acquire(blocking=False):
        window._ww_name_help.set_text('Wait for the current turn to finish, then request name ideas.');return
    try:
        if not current(window):
            paint(window,[]);window._ww_name_help.set_text('The selected cat changed. Reopen naming for the current cat.');return
        paint(window,ideas(window))
    finally:lock.release()


def suffix_field(window):
    entry = window.suffix_entry_box
    entry.placeholder_text = "" if entry.is_enabled else window._ww_clan_suffix
    entry.disabled_background_colour = pygame.Color("#d2c5a9")
    entry.disabled_text_colour = pygame.Color("#251c12")
    entry.rebuild()


def attach(window):
    if window.toggle_spec_block_on.visible or window.toggle_spec_block_off.visible:
        window._ww_clan_suffix = window.suffix_entry_box.placeholder_text
        window._ww_custom_label = pygame_gui.elements.UITextBox(
            "Custom suffix", ui_scale(pygame.Rect(274, 100, 112, 28)),
            object_id="#text_box_22_horizleft", manager=MANAGER, container=window,
        )
        window.name_changed.set_relative_position(ui_scale_offset((37, 100)))
        suffix_field(window)
    window._ww_name_clan=game.clan;window._ww_name_category='Appearance';window._ww_name_ideas={}
    window._ww_name_button=button((15,190,120,30),'Name ideas',window)
    filter_container = pygame_gui.core.UIContainer(
        ui_scale(pygame.Rect(145, 190, 230, 180)), manager=MANAGER, container=window, starting_height=4,
    )
    window._ww_name_filter = UIDropDown(
        pygame.Rect(0, 0, 230, 30), parent_text='Appearance', item_list=CATEGORIES,
        manager=MANAGER, container=filter_container, starting_selection=['Appearance'],
        parent_reflect_selection=True,
    )
    window._ww_name_help=pygame_gui.elements.UITextBox('',ui_scale(pygame.Rect(15,355,365,60)),
        object_id='#text_box_22_horizleft',manager=MANAGER,container=window)
    refresh(window)


def handle(window,event):
    if event.type!=pygame_gui.UI_BUTTON_START_PRESS:return False
    if event.ui_element is window._ww_name_button:refresh(window);return True
    if event.ui_element not in window._ww_name_ideas:return False
    if not current(window):refresh(window);return True
    from integration.quarter_moon.acute_boundary import world_lock
    lock=world_lock(game)
    if not lock.acquire(blocking=False):
        window._ww_name_help.set_text('Wait for the current turn to finish, then choose an idea.');return True
    try:
        if not current(window):refresh(window);return True
        idea=window._ww_name_ideas[event.ui_element];available=ideas(window)
        if idea not in available:
            paint(window,available);window._ww_name_help.set_text('The cat details changed. Choose a current suggestion.');return True
        window.prefix_entry_box.set_text(idea.prefix)
        if window.suffix_entry_box.is_enabled:window.suffix_entry_box.set_text(idea.suffix)
        window.name_changed.hide()
        window._ww_name_help.set_text('Fields filled. Done confirms this name.')
    finally:lock.release()
    return True


def state(cat):return (cat.name.prefix,cat.name.suffix,cat.name.specsuffix_hidden)


def draft_context(cat):
    return game.clan, game.clan.your_cat, game._wilder_worlds_runtime, cat


def capture_display_draft(profile):
    window = getattr(profile, '_ww_name_window', None)
    if window is None or not window.alive():
        return None
    from integration.quarter_moon.acute_boundary import world_lock

    lock = world_lock(game)
    if not lock.acquire(blocking=False):
        return None
    try:
        if not current(window):
            return None
        prefix, suffix = window.prefix_entry_box, window.suffix_entry_box
        capture = getattr(window, 'capture_name_draft_context', None)
        return dict(
            context=draft_context(window.the_cat), name=state(window.the_cat),
            prefix=prefix.get_text(), suffix=suffix.get_text(), custom_suffix=window.specsuffic_hidden,
            category=window._ww_name_category, expanded=window._ww_name_filter.is_open,
            focus='prefix' if prefix.is_focused else 'suffix' if suffix.is_focused else None,
            optional=capture() if capture is not None else None,
        )
    finally:
        lock.release()


def restore_display_draft(profile, draft):
    if draft is None:
        return
    from integration.quarter_moon.acute_boundary import world_lock
    from scripts.ui.windows.change_cat_name import ChangeCatNameWindow

    lock = world_lock(game)
    if not lock.acquire(blocking=False):
        return
    try:
        if (any(a is not b for a, b in zip(draft['context'], draft_context(profile.the_cat)))
                or state(profile.the_cat) != draft['name']):
            return
        if profile.open_tab != 'personal':
            profile.toggle_personal_tab()
        if not profile.change_name_button.is_enabled:
            return
        window = ChangeCatNameWindow(profile.the_cat)
        if window.specsuffic_hidden != draft['custom_suffix']:
            toggle = window.toggle_spec_block_on if draft['custom_suffix'] else window.toggle_spec_block_off
            window.process_event(pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS, ui_element=toggle))
        restore = getattr(window, 'restore_name_draft_context', None)
        if draft['optional'] is not None and (restore is None or not restore(draft['optional'])):
            window.kill()
            return
        category = draft['category']
        dropdown = window._ww_name_filter
        dropdown.disable_child(category)
        dropdown.parent_button.set_text(category)
        window._ww_name_category = category
        refresh(window)
        window.prefix_entry_box.set_text(draft['prefix'])
        if window.suffix_entry_box.is_enabled:
            window.suffix_entry_box.set_text(draft['suffix'])
        if draft['expanded']:
            dropdown.open()
        elif draft['focus'] is not None:
            entry = window.prefix_entry_box if draft['focus'] == 'prefix' else window.suffix_entry_box
            if entry.is_enabled:
                MANAGER.set_focus_set(entry)
        profile._ww_name_window = window
    finally:
        lock.release()


def profile_key(profile, event):
    window = getattr(profile, '_ww_name_window', None)
    if event.type != pygame.KEYDOWN or window is None or not window.alive():
        return False
    if event.key == pygame.K_ESCAPE:
        if window._ww_name_filter.is_open:
            window._ww_name_filter.close()
        else:
            window.process_event(pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS, ui_element=window.back_button))
    return True


def install(cls):
    if getattr(cls,'_ww_name_inspiration_installed',False):return
    original_init,original_event,original_update=cls.__init__,cls.process_event,cls.update
    @wraps(original_init)
    def init(window,*args,**kwargs):original_init(window,*args,**kwargs);attach(window)
    @wraps(original_update)
    def update(window, time_delta):
        original_update(window, time_delta)
        if window.alive() and window._ww_name_filter.selected_list:
            category = window._ww_name_filter.selected_list[0]
            if category != window._ww_name_category:
                window._ww_name_category = category
                refresh(window)

    @wraps(original_event)
    def event(window,event):
        if handle(window,event):return True
        if event.type==pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is window.back_button:


            if not current(window):window.kill();return True
            from integration.quarter_moon.acute_boundary import world_lock
            lock=world_lock(game)
            if not lock.acquire(blocking=False):window.kill();return True
            try:
                if not current(window):window.kill();return True
                return original_event(window,event)
            finally:lock.release()
        if event.type==pygame_gui.UI_BUTTON_START_PRESS and event.ui_element is window.done_button:
            if not current(window):refresh(window);return True
            from integration.quarter_moon.acute_boundary import world_lock
            lock=world_lock(game)
            if not lock.acquire(blocking=False):
                window._ww_name_help.set_text('Wait for the current turn to finish before confirming the name.');return True
            try:
                if not current(window):refresh(window);return True
                before=state(window.the_cat);result=original_event(window,event)
                if state(window.the_cat)!=before:
                    from scripts.game_structure.game.switches import Switch,switch_set_value
                    switch_set_value(Switch.saved_clan,False)
                refresh(window);return result
            finally:lock.release()
        result=original_event(window,event)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and event.ui_element in (
            window.toggle_spec_block_on, window.toggle_spec_block_off
        ):
            if hasattr(window, "_ww_clan_suffix"):
                suffix_field(window)
            refresh(window)
        return result
    cls.__init__,cls.process_event,cls.update=init,event,update;cls._ww_name_inspiration_installed=True
