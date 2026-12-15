"""Link explicit newly generated thought references to their actual saved actors."""
from contextvars import ContextVar
from functools import wraps
from html.parser import HTMLParser
from urllib.parse import unquote
from .dialogue_integrity import mark_mentions, unmark_mentions
_OWNER = ContextVar('ww_thought_link_owner', default=None)

def registered(cat, registry):
    return cat is not None and registry.get(str(getattr(cat, 'ID', None))) is cat

def install_cat(module):
    if getattr(module, '_ww_explicit_thought_links', False):
        return
    native_thought = module.Cat.get_new_thought
    native_format = module.event_text_adjust

    @wraps(native_format)
    def text(Cat, text, *args, **kwargs):
        owner = _OWNER.get()
        if owner is None or kwargs.get('main_cat') is not owner or (not isinstance(text, str)) or (not registered(owner, Cat.all_cats)):
            return native_format(Cat, text, *args, **kwargs)
        other = kwargs.get('random_cat')
        if not registered(other, Cat.all_cats) or getattr(other, 'faded', False):
            return native_format(Cat, text, *args, **kwargs)
        marked, mentions = mark_mentions(text, {'r_c': other})
        if not mentions:
            return native_format(Cat, text, *args, **kwargs)
        formatted = native_format(Cat, marked, *args, **kwargs)
        plain, linked, allowed = unmark_mentions(formatted, mentions)
        return linked if allowed else plain

    @wraps(native_thought)
    def thought(self, *args, **kwargs):
        token = _OWNER.set(self if registered(self, module.Cat.all_cats) else None)
        try:
            return native_thought(self, *args, **kwargs)
        finally:
            _OWNER.reset(token)
    module.event_text_adjust = text
    module.Cat.get_new_thought = thought
    module._ww_explicit_thought_links = True

class VisibleLinks(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.current = None
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        if tag.lower() == 'a':
            href = dict(attrs).get('href', '')
            self.current = unquote(href[6:]) if href.startswith('cat://') else None

    def handle_data(self, data):
        if self.current is not None and data.strip():
            self.ids.add(self.current)

    def handle_endtag(self, tag):
        if tag.lower() == 'a':
            self.current = None

def visible_ids(value):
    parser = VisibleLinks()
    parser.feed(str(value))
    parser.close()
    return parser.ids

def install_profile(owner, game):
    if getattr(owner, '_ww_explicit_thought_links', False):
        return
    native_handle, native_exit = (owner.handle_event, owner.exit_screen)

    def navigation(self):
        state = getattr(self, '_ww_thought_navigation', None)
        if not isinstance(state, tuple) or len(state) != 2 or state[0] is not game.clan:
            state = (game.clan, [])
            self._ww_thought_navigation = state
        if state[1] and str(self.the_cat.ID) != state[1][-1][1]:
            state[1].clear()
        return state[1]

    def open_cat(self, cat):
        import pygame, pygame_gui
        self.next_cat = str(cat.ID)
        return native_handle(self, pygame.event.Event(pygame_gui.UI_BUTTON_START_PRESS, {'ui_element': self.next_cat_button}))

    @wraps(native_handle)
    def handle(self, event):
        import pygame_gui
        from scripts.cat.cats import Cat
        from scripts.game_structure.game.switches import Switch, switch_get_value
        from scripts.screens.enums import GameScreen
        if switch_get_value(Switch.cur_screen) != GameScreen.PROFILE or switch_get_value(Switch.window_open):
            return native_handle(self, event)
        if event.type == pygame_gui.UI_TEXT_BOX_LINK_CLICKED:
            element = getattr(self, 'profile_elements', {}).get('cat_thought')
            if getattr(event, 'ui_element', None) is not element:
                return native_handle(self, event)
            target = getattr(event, 'link_target', '')
            if not isinstance(target, str) or not target.startswith('cat://'):
                return native_handle(self, event)
            identifier = unquote(target[6:])
            cat = Cat.all_cats.get(identifier)
            if element is None or not element.alive() or (not element.visible) or (identifier not in visible_ids(element.html_text)) or (not registered(cat, Cat.all_cats)) or (cat is self.the_cat) or getattr(cat, 'faded', False) or (cat.moons < 0):
                return None
            history = navigation(self)
            history.append((str(self.the_cat.ID), identifier))
            return open_cat(self, cat)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS and getattr(event, 'ui_element', None) is self.back_button:
            history = navigation(self)
            if history:
                origin, destination = history.pop()
                cat = Cat.all_cats.get(origin)
                if registered(cat, Cat.all_cats) and (not getattr(cat, 'faded', False)) and (cat.moons >= 0):
                    return open_cat(self, cat)
                history.clear()
        return native_handle(self, event)

    @wraps(native_exit)
    def exit(self, *args, **kwargs):
        self._ww_thought_navigation = None
        return native_exit(self, *args, **kwargs)
    owner.handle_event, owner.exit_screen = (handle, exit)
    owner._ww_explicit_thought_links = True
