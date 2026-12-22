
from functools import wraps
from html import escape
import pygame
import pygame_gui
from scripts.game_structure.screen_settings import MANAGER
from scripts.ui.scale import ui_scale, ui_scale_value
from scripts.ui.windows.window_base_class import GameWindow
from .family_ui import button
from . import menu_artwork as artwork


def refresh(screen, *, reset=True):
    from scripts.game_structure import constants
    from scripts.game_structure.game.settings import game_setting_get
    if reset:
        screen.brook_menu_bag = []
    path = screen.choose_random_menu('resources/menus')
    background = pygame.image.load(path).convert()
    if game_setting_get('dark mode'):
        background.fill(constants.CONFIG['theme']['fullscreen_background']['dark']['mainmenu_tint'],
                        background.get_rect(), pygame.BLEND_MULT)
    screen.add_bgs({'mainmenu_bg': background})
    screen.set_bg('mainmenu_bg')


class ArtworkWindow(GameWindow):
    def __init__(self, owner):
        super().__init__(ui_scale(pygame.Rect(180, 205, 440, 290)))
        self.owner = owner
        files = artwork.os.listdir('resources/menus')
        self.available = set(artwork.installed_collections(files))
        requested = getattr(owner, '_ww_menu_collections', None) or artwork.load_preferences()
        self.selected = set(artwork.active_collections(files, requested))
        self.widgets = []
        self.actions = {}
        self.status = ''
        self.draw()

    def text(self, rect, value, theme='#text_box_26_horizcenter'):
        element = pygame_gui.elements.UITextBox(escape(value), ui_scale(pygame.Rect(rect)),
            manager=MANAGER, container=self, object_id=theme)
        element.text_horiz_alignment = 'center'
        element.rebuild()
        self.widgets.append(element)
        return element

    def draw(self):
        for element in self.widgets:
            element.kill()
        self.widgets = []
        self.actions = {}
        self.text((25, 15, 390, 38), 'Slideshow artwork', '#text_box_40_horizcenter')
        self.text((25, 55, 390, 38), 'Choose the collections to show.', '#text_box_30_horizcenter')
        for index, (key, label) in enumerate(artwork.COLLECTIONS):
            state = (': On' if key in self.selected else ': Off') if key in self.available else ': Not installed'
            element = button((65, 102 + index * 40, 310, 30),
                             label + state, self)
            self.widgets.append(element)
            if key in self.available:
                self.actions[element] = key
            else:
                element.disable()
        self.text((25, 184, 390, 40), self.status or
                  ('No slideshow artwork is installed.' if not self.available else
                   '' if self.selected else 'Select at least one collection.'))
        self.cancel = button((65, 235, 140, 30), 'Cancel', self)
        self.apply = button((235, 235, 140, 30), 'Apply', self)
        self.widgets.extend((self.cancel, self.apply))
        if not self.selected:
            self.apply.disable()

    def process_event(self, event):
        result = super().process_event(event)
        if not self.alive():
            return result
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            target = event.ui_element
            if target in self.actions:
                key = self.actions[target]
                self.selected.symmetric_difference_update({key})
                self.status = ''
                self.draw()
                return True
            if target is self.cancel:
                self.kill()
                return True
            if target is self.apply and self.selected:
                try:
                    artwork.save_preferences(self.selected)
                except OSError:
                    self.status = 'Could not save. Please try again.'
                    self.draw()
                    return True
                self.owner._ww_menu_collections = artwork.normalize(self.selected)
                refresh(self.owner)
                self.kill()
                return True
        return result

    def kill(self):
        if getattr(self, 'owner', None) is not None:
            self.owner._ww_menu_artwork_window = None
        super().kill()


def ensure_button(screen):
    if len(artwork.COLLECTIONS) < 2:
        control = getattr(screen, '_ww_menu_artwork_button', None)
        if control is not None and control.alive():
            control.kill()
        screen._ww_menu_artwork_button = None
        return
    from scripts.screens.Screens import Screens
    from scripts.ui.elements.surface_image_button import UISurfaceImageButton
    from scripts.ui.generate_button import get_button_dict, ButtonStyles
    sound = Screens.menu_buttons.get('mute_button') or Screens.menu_buttons.get('unmute_button')
    if sound is None or not sound.alive():
        return
    width, height = ui_scale_value(56), ui_scale_value(34)
    rect = pygame.Rect(sound.rect.left - ui_scale_value(8) - width,
                       sound.rect.centery - height // 2, width, height)

    origin = MANAGER.get_root_container().rect.topleft
    rect.move_ip(-origin[0], -origin[1])
    control = getattr(screen, '_ww_menu_artwork_button', None)
    if control is None or not control.alive() or control.rect.size != rect.size:
        if control is not None and control.alive():
            control.kill()
        control = UISurfaceImageButton(rect, 'Art', get_button_dict(ButtonStyles.SQUOVAL, (56, 34)),
            manager=MANAGER, object_id='@buttonstyles_squoval',
            tool_tip_text='Choose slideshow artwork')
        screen._ww_menu_artwork_button = control
    else:
        control.set_relative_position(rect.topleft)

    warning = getattr(screen, 'warning_label_background', None)
    if warning is not None and warning.alive() and warning.rect.colliderect(control.rect):
        shift = warning.rect.right - control.rect.left + ui_scale_value(8)
        for element in (warning, getattr(screen, 'warning_label', None)):
            if element is not None and element.alive():
                x, y = element.relative_rect.topleft
                element.set_relative_position((x - shift, y))


def install(owner):
    if getattr(owner, '_ww_menu_artwork_installed', False):
        return
    from .menu_framing import install as install_framing
    install_framing(owner)
    owner.choose_random_menu = artwork.choose_menu
    original_enter, original_use = owner.screen_switches, owner.on_use
    original_event, original_exit = owner.handle_event, owner.exit_screen

    @wraps(original_enter)
    def enter(screen, *args, **kwargs):
        screen._ww_menu_collections = artwork.load_preferences()
        result = original_enter(screen, *args, **kwargs)
        ensure_button(screen)
        return result

    @wraps(original_use)
    def use(screen, *args, **kwargs):
        result = original_use(screen, *args, **kwargs)
        ensure_button(screen)
        window = getattr(screen, '_ww_menu_artwork_window', None)
        if (not (window is not None and window.alive())
                and artwork.time.monotonic() >= getattr(screen, 'brook_menu_next', float('inf'))):
            refresh(screen, reset=False)
        return result

    @wraps(original_event)
    def event(screen, item, *args, **kwargs):
        window = getattr(screen, '_ww_menu_artwork_window', None)
        if window is not None and window.alive():
            return None
        if item.type == pygame_gui.UI_BUTTON_START_PRESS and item.ui_element is getattr(screen, '_ww_menu_artwork_button', None):
            screen._ww_menu_artwork_window = ArtworkWindow(screen)
            return None
        return original_event(screen, item, *args, **kwargs)

    @wraps(original_exit)
    def leave(screen, *args, **kwargs):
        for name in ('_ww_menu_artwork_window', '_ww_menu_artwork_button'):
            element = getattr(screen, name, None)
            if element is not None and element.alive():
                element.kill()
            setattr(screen, name, None)
        return original_exit(screen, *args, **kwargs)

    owner.screen_switches, owner.on_use = enter, use
    owner.handle_event, owner.exit_screen = event, leave
    owner._ww_menu_artwork_installed = True
