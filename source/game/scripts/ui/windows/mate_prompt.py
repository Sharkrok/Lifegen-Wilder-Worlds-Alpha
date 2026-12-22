from html import escape
import pygame
import pygame_gui
from scripts.events_module.text_adjust import shorten_text_to_fit
from scripts.game_structure import game
from scripts.game_structure.game.settings import game_setting_get
from scripts.ui.elements.surface_image_button import UISurfaceImageButton
from scripts.ui.elements.text_box_tweaked import UITextBoxTweaked
from scripts.ui.generate_button import get_button_dict, ButtonStyles
from scripts.ui.windows.window_base_class import GameWindow
from scripts.game_structure.game.switches import Switch, switch_get_value, switch_set_value
from scripts.ui.scale import ui_scale, ui_scale_value

class _ConfessionMessage(UITextBoxTweaked):

    def __init__(self, text, rect, *, container):
        self.dialog = container
        super().__init__(text, rect, line_spacing=1, object_id='#text_box_30_horizcenter', container=container)

    def while_hovering(self, time_delta, mouse_pos):
        existing = self.tool_tip
        super().while_hovering(time_delta, mouse_pos)
        tip = self.tool_tip
        if tip is None or tip is existing:
            return
        bounds = tip.get_abs_rect().copy()
        frame = self.dialog.box.get_abs_rect()
        area = self.ui_manager.get_root_container().get_rect()
        gap = ui_scale_value(6)
        bounds.bottom = frame.top - gap
        if not area.contains(bounds):
            bounds.top = frame.bottom + gap
        if area.contains(bounds):
            tip.set_position(bounds.topleft)

class MateWindow(GameWindow):

    def __init__(self, last_screen):
        super().__init__(ui_scale(pygame.Rect((250, 200), (300, 150))))
        self.set_blocking(True)
        switch_set_value(Switch.window_open, True)
        self.clan_name = str(game.clan.name + 'Clan')
        self.last_screen = last_screen
        self.mate = switch_get_value(Switch.new_mate)
        name = str(self.mate.name)
        label = shorten_text_to_fit(name, 210, 16)
        self.pick_path_message = _ConfessionMessage(f'{escape(label)} confesses their feelings to you.', ui_scale(pygame.Rect((20, 20), (260, -1))), container=self)
        if label != name:
            self.pick_path_message.set_tooltip(escape(name), wrap_width=ui_scale_value(320))
        self.begin_anew_button = UISurfaceImageButton(ui_scale(pygame.Rect((55, 95), (80, 30))), 'accept', get_button_dict(ButtonStyles.SQUOVAL, (80, 30)), object_id='@buttonstyles_squoval', container=self)
        self.mediator_button = UISurfaceImageButton(ui_scale(pygame.Rect((160, 95), (80, 30))), 'reject', get_button_dict(ButtonStyles.SQUOVAL, (80, 30)), object_id='@buttonstyles_squoval', container=self)
        self.begin_anew_button.enable()
        self.mediator_button.enable()
        from wilder_worlds_core.mate_declaration_ui import bind
        bind(self, game)

    def kill(self):
        if self.alive():
            switch_set_value(Switch.window_open, False)
        super().kill()

    def process_event(self, event):
        from wilder_worlds_core.mate_declaration_ui import process
        if process(self, event, game):
            return True
        if not self.alive():
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and game_setting_get('keybinds'):
            self.kill()
            return True
        super().process_event(event)
        if event.type == pygame_gui.UI_BUTTON_START_PRESS:
            try:
                if event.ui_element == self.begin_anew_button:
                    game.last_screen_forupdate = None
                    # game.switch_screens = True                    
                    self.begin_anew_button.kill()
                    self.pick_path_message.kill()
                    self.mediator_button.kill()
                    self.kill()
                    game.clan.your_cat.set_mate(self.mate)
                    switch_set_value(Switch.accept, True)
                elif event.ui_element == self.mediator_button:
                    game.last_screen_forupdate = None
                    # game.switch_screens = True
                    self.begin_anew_button.kill()
                    self.pick_path_message.kill()
                    self.mediator_button.kill()
                    self.kill()
                    self.mate.relationships[game.clan.your_cat.ID].romance = 0
                    game.clan.your_cat.relationships[self.mate.ID].comfort -= 10
                    switch_set_value(Switch.reject, True)
            except:
                print('error with mate screen')
